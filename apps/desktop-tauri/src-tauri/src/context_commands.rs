//! Minimal Context record IPC (T10).
//!
//! Thin layer over `ContextService`: strict input DTOs, enum error codes, and
//! output DTOs without text, tokens, keys or paths. No command accepts a URL,
//! an identity, a token or a delivery state. The service is configured only
//! from Rust (sign-in, T24a; DPAPI key provider, T07b); until then every
//! command answers `not-configured`.
use crate::context_delivery::{BackupPayload, DeliveryState, ProjectSnapshot};
use crate::context_journal::{DispatchPhase, JournalError, RecoveryAction};
use crate::context_policy::{Next, Stop, UserAction};
use crate::context_service::{ContextService, RecordStatus, ServiceError};
use crate::secrets::NativeSecretStore;
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Emitter, State};

pub const RECORD_EVENT: &str = "vox-agent://context-record";

/// Tauri state: empty until Rust configures a service for a verified session.
/// `drivers` holds the records that already have a polling task, so each
/// record has at most one, sleeps included.
#[derive(Default)]
pub struct ContextState {
    service: Mutex<Option<Arc<ContextService<NativeSecretStore>>>>,
    drivers: Arc<Mutex<HashSet<String>>>,
}

impl ContextState {
    pub fn configure(&self, service: ContextService<NativeSecretStore>) {
        *self.service.lock().unwrap_or_else(|p| p.into_inner()) = Some(Arc::new(service));
    }
    fn service(&self) -> Result<Arc<ContextService<NativeSecretStore>>, CommandError> {
        self.service
            .lock()
            .unwrap_or_else(|p| p.into_inner())
            .clone()
            .ok_or(CommandError::NotConfigured)
    }
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct ProjectInput {
    pub id: String,
    pub repository: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct SubmitRecordInput {
    /// Client draft id; reused when the user retries the same draft.
    pub event_id: String,
    pub target_id: String,
    pub text: String,
    pub project: Option<ProjectInput>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "kebab-case")]
pub enum CommandError {
    NotConfigured,
    NotSignedIn,
    Unverified,
    InvalidInput,
    JournalUnavailable,
    Busy,
    NotFound,
    QuotaExceeded,
    Conflict,
    Tombstoned,
    VerifyOnly,
    Internal,
}

impl From<ServiceError> for CommandError {
    fn from(error: ServiceError) -> Self {
        match error {
            ServiceError::NotSignedIn | ServiceError::WrongEndpoint => CommandError::NotSignedIn,
            ServiceError::DestinationNotAllowed => CommandError::InvalidInput,
            ServiceError::Unverified => CommandError::Unverified,
            ServiceError::JournalUnavailable => CommandError::JournalUnavailable,
            ServiceError::Busy => CommandError::Busy,
            ServiceError::NotFound => CommandError::NotFound,
            ServiceError::Journal(JournalError::QuotaExceeded(_)) | ServiceError::Capacity => {
                CommandError::QuotaExceeded
            }
            ServiceError::Journal(JournalError::Conflict) => CommandError::Conflict,
            ServiceError::Journal(JournalError::Tombstoned) => CommandError::Tombstoned,
            ServiceError::Journal(JournalError::VerifyOnly) => CommandError::VerifyOnly,
            ServiceError::Journal(JournalError::InvalidInput) => CommandError::InvalidInput,
            ServiceError::Journal(JournalError::KeyUnavailable) => CommandError::JournalUnavailable,
            _ => CommandError::Internal,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct RecordDto {
    pub event_id: String,
    pub phase: &'static str,
    pub server_state: Option<&'static str>,
    pub action: &'static str,
    /// What happens next, as a label (`poll`, `user-sign-in`, `stop-final`, ...).
    pub next: Option<&'static str>,
}

pub fn next_label(next: &Next) -> &'static str {
    match next {
        Next::PollAfter(_) => "poll",
        Next::ResendAfter(_) => "resend",
        Next::PollAndAsk(_, action) => match action {
            UserAction::SignIn => "poll-ask-sign-in",
            UserAction::AdministratorRecovery => "poll-ask-administrator-recovery",
            UserAction::CheckDelivery => "poll-ask-check-delivery",
        },
        Next::WaitForUser(action) => match action {
            UserAction::SignIn => "user-sign-in",
            UserAction::AdministratorRecovery => "user-administrator-recovery",
            UserAction::CheckDelivery => "user-check-delivery",
        },
        Next::Stop(stop) => match stop {
            Stop::Final => "stop-final",
            Stop::Conflict => "stop-conflict",
            Stop::PermissionDenied => "stop-permission-denied",
            Stop::ProjectInvalid => "stop-project-invalid",
            Stop::InvalidInput => "stop-invalid-input",
            Stop::TooLarge => "stop-too-large",
            Stop::ServerAddressInvalid => "stop-server-address-invalid",
        },
    }
}

fn phase_label(phase: DispatchPhase) -> &'static str {
    match phase {
        DispatchPhase::Reserved => "reserved",
        DispatchPhase::Dispatching => "dispatching",
        DispatchPhase::Accepted => "accepted",
        DispatchPhase::Restored => "restored",
    }
}

fn state_label(state: DeliveryState) -> &'static str {
    match state {
        DeliveryState::Unknown => "local-unknown",
        DeliveryState::ServerUnknown => "unknown",
        DeliveryState::Pending => "pending",
        DeliveryState::Sending => "sending",
        DeliveryState::Delivered => "delivered",
        DeliveryState::Blocked => "blocked",
        DeliveryState::Rejected => "rejected",
        DeliveryState::Conflict => "conflict",
    }
}

fn action_label(action: RecoveryAction) -> &'static str {
    match action {
        RecoveryAction::MayPost => "may-post",
        RecoveryAction::ReadBackOnly => "read-back-only",
        RecoveryAction::Poll => "poll",
        RecoveryAction::Final => "final",
        RecoveryAction::Quarantine => "quarantine",
    }
}

pub fn record_dto(event_id: &str, status: &RecordStatus, next: Option<&Next>) -> RecordDto {
    RecordDto {
        event_id: event_id.to_string(),
        phase: phase_label(status.phase),
        server_state: status.server_state.map(state_label),
        action: action_label(status.action),
        next: next.map(next_label),
    }
}

/// Validate an IPC submission into a frozen payload.
pub fn parse_submission(input: SubmitRecordInput) -> Result<BackupPayload, CommandError> {
    let project = input
        .project
        .map(|p| ProjectSnapshot::new(p.id, p.repository))
        .transpose()
        .map_err(|_| CommandError::InvalidInput)?;
    BackupPayload::new(input.event_id, input.target_id, input.text, project)
        .map_err(|_| CommandError::InvalidInput)
}

/// Step a record until it stops, waits for the user, or fails; the caller
/// registered it in `drivers` and it is removed here when the task ends.
async fn drive(
    app: AppHandle,
    service: Arc<ContextService<NativeSecretStore>>,
    drivers: Arc<Mutex<HashSet<String>>>,
    event_id: String,
) {
    loop {
        let next = service.step(&event_id).await;
        if let Ok(status) = service.status(&event_id) {
            let dto = record_dto(&event_id, &status, next.as_ref().ok());
            let _ = app.emit_to("main", RECORD_EVENT, dto);
        }
        match next {
            Ok(Next::PollAfter(after) | Next::ResendAfter(after) | Next::PollAndAsk(after, _)) => {
                tokio::time::sleep(after).await;
            }
            _ => break,
        }
    }
    drivers
        .lock()
        .unwrap_or_else(|p| p.into_inner())
        .remove(&event_id);
}

#[tauri::command]
pub async fn context_submit_record(
    app: AppHandle,
    state: State<'_, ContextState>,
    input: SubmitRecordInput,
) -> Result<RecordDto, CommandError> {
    let payload = parse_submission(input)?;
    let service = state.service()?;
    service.reserve(&payload)?;
    let event_id = payload.event_id().to_string();
    let status = service.status(&event_id)?;
    let fresh = state
        .drivers
        .lock()
        .unwrap_or_else(|p| p.into_inner())
        .insert(event_id.clone());
    if fresh {
        let drivers = state.drivers.clone();
        tauri::async_runtime::spawn(drive(app, service, drivers, event_id.clone()));
    }
    Ok(record_dto(&event_id, &status, None))
}

#[tauri::command]
pub fn context_record_status(
    state: State<'_, ContextState>,
    event_id: String,
) -> Result<RecordDto, CommandError> {
    if event_id.is_empty() || event_id.len() > 128 {
        return Err(CommandError::InvalidInput);
    }
    let status = state.service()?.status(&event_id)?;
    Ok(record_dto(&event_id, &status, None))
}

#[tauri::command]
pub fn context_list_records(
    state: State<'_, ContextState>,
) -> Result<Vec<RecordDto>, CommandError> {
    let service = state.service()?;
    service
        .list()?
        .into_iter()
        .map(|(event_id, _)| Ok(record_dto(&event_id, &service.status(&event_id)?, None)))
        .collect()
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SessionSummaryDto {
    /// False until Rust configures the service (sign-in and key provider).
    pub configured: bool,
    pub signed_in: bool,
    pub destinations: Vec<String>,
}

/// What the Context panel may show about the session: no identity details,
/// no token, only whether records can be made and to which destinations.
#[tauri::command]
pub fn context_session_summary(state: State<'_, ContextState>) -> SessionSummaryDto {
    match state.service() {
        Ok(service) => SessionSummaryDto {
            configured: true,
            signed_in: service.signed_in(),
            destinations: service
                .destinations()
                .iter()
                .map(|d| d.as_str().to_string())
                .collect(),
        },
        Err(_) => SessionSummaryDto {
            configured: false,
            signed_in: false,
            destinations: Vec::new(),
        },
    }
}

/// Read-only re-check of one record; never sends it.
#[tauri::command]
pub async fn context_check_record(
    state: State<'_, ContextState>,
    event_id: String,
) -> Result<RecordDto, CommandError> {
    if event_id.is_empty() || event_id.len() > 128 {
        return Err(CommandError::InvalidInput);
    }
    let service = state.service()?;
    let next = service.check(&event_id).await?;
    let status = service.status(&event_id)?;
    Ok(record_dto(&event_id, &status, next.as_ref()))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct QuotaDto {
    pub active_records: u64,
    pub active_bytes: u64,
    pub max_active_records: u64,
    pub max_active_bytes: u64,
}

#[tauri::command]
pub fn context_quota(state: State<'_, ContextState>) -> Result<QuotaDto, CommandError> {
    let report = state.service()?.quota()?;
    Ok(QuotaDto {
        active_records: report.active_records,
        active_bytes: report.active_bytes,
        max_active_records: report.limits.max_active_records_per_owner,
        max_active_bytes: report.limits.max_active_bytes_per_owner,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn input(json: &str) -> Result<SubmitRecordInput, serde_json::Error> {
        serde_json::from_str(json)
    }

    #[test]
    fn submissions_reject_unknown_fields_including_urls_identities_and_states() {
        for extra in [
            r#""endpoint":"https://evil.example""#,
            r#""actor":"bob""#,
            r#""token":"x""#,
            r#""status":"delivered""#,
        ] {
            let json = format!(r#"{{"eventId":"e1","targetId":"team","text":"x",{extra}}}"#);
            assert!(input(&json).is_err(), "{extra}");
        }
    }

    #[test]
    fn submissions_are_validated_into_frozen_payloads() {
        let ok = input(r#"{"eventId":"e1","targetId":"team","text":"x","project":{"id":"p1","repository":"studio/repo"}}"#).unwrap();
        assert_eq!(
            parse_submission(ok)
                .unwrap()
                .project()
                .unwrap()
                .repository(),
            "studio/repo"
        );
        for bad in [
            r#"{"eventId":"../e","targetId":"team","text":"x"}"#,
            r#"{"eventId":"e1","targetId":"team","text":""}"#,
            r#"{"eventId":"e1","targetId":"team","text":"x","project":{"id":"p1","repository":"../repo"}}"#,
        ] {
            assert_eq!(
                parse_submission(input(bad).unwrap()).err(),
                Some(CommandError::InvalidInput),
                "{bad}"
            );
        }
    }

    #[test]
    fn dtos_carry_only_labels_and_errors_only_codes() {
        let dto = record_dto(
            "e1",
            &RecordStatus {
                phase: DispatchPhase::Accepted,
                server_state: Some(DeliveryState::Delivered),
                action: RecoveryAction::Final,
            },
            Some(&Next::PollAndAsk(
                std::time::Duration::from_secs(600),
                UserAction::CheckDelivery,
            )),
        );
        let json = serde_json::to_string(&dto).unwrap();
        assert_eq!(
            json,
            r#"{"eventId":"e1","phase":"accepted","serverState":"delivered","action":"final","next":"poll-ask-check-delivery"}"#
        );
        assert_eq!(
            serde_json::to_string(&CommandError::NotConfigured).unwrap(),
            r#""not-configured""#
        );
        assert_eq!(
            CommandError::from(ServiceError::Journal(JournalError::Corrupt)),
            CommandError::Internal
        );
    }

    #[test]
    fn an_unconfigured_state_answers_not_configured() {
        assert_eq!(
            ContextState::default().service().err(),
            Some(CommandError::NotConfigured)
        );
    }
}

//! Feishu conversation IPC (T25-ui). Main window only (capabilities/main.json).
//!
//! The WebView passes a conversation id, text, a timeline generation or an
//! eventId; the owner, the token and every state come from Rust. Only
//! conversations of the owner's last discovery can be opened, and only
//! writable ones can be sent to (see `ConversationDesk`). Driving events carry
//! only the eventId; the page reads the entry back.

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Emitter, Runtime, State};

use crate::context_commands::ContextState;
use crate::context_conversation_desk::{DeskError, EntryDto, TimelineDto};

pub const OUTBOX_EVENT: &str = "vox-agent://context-outbox";

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct OutboxHint {
    event_id: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct OpenInput {
    pub conversation_id: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct MoreInput {
    pub conversation_id: String,
    pub generation: u64,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct SendInput {
    pub conversation_id: String,
    pub text: String,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct EventInput {
    pub event_id: String,
}

fn bounded(value: &str, max: usize) -> Result<(), DeskError> {
    if value.is_empty() || value.len() > max {
        return Err(DeskError::InvalidInput);
    }
    Ok(())
}

fn spawn_drive<R: Runtime>(
    app: AppHandle<R>,
    context: &ContextState,
    event: String,
) -> Result<(), DeskError> {
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    let desk = context.account.desk().clone();
    if !desk.claim(&*service, &event)? {
        return Ok(());
    }
    tauri::async_runtime::spawn(async move {
        let endpoint = service.endpoint().clone();
        desk.drive(&*service, &endpoint, &event, |event_id| {
            let _ = app.emit_to(
                "main",
                OUTBOX_EVENT,
                OutboxHint {
                    event_id: event_id.to_string(),
                },
            );
        })
        .await;
    });
    Ok(())
}

#[tauri::command]
pub async fn context_conversation_open(
    context: State<'_, ContextState>,
    input: OpenInput,
) -> Result<TimelineDto, DeskError> {
    bounded(&input.conversation_id, 128)?;
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    let endpoint = service.endpoint().clone();
    context
        .account
        .desk()
        .open(&*service, &endpoint, &input.conversation_id)
        .await
}

#[tauri::command]
pub async fn context_conversation_more(
    context: State<'_, ContextState>,
    input: MoreInput,
) -> Result<TimelineDto, DeskError> {
    bounded(&input.conversation_id, 128)?;
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    let endpoint = service.endpoint().clone();
    context
        .account
        .desk()
        .more(
            &*service,
            &endpoint,
            &input.conversation_id,
            input.generation,
        )
        .await
}

#[tauri::command]
pub fn context_conversation_close(context: State<'_, ContextState>) {
    context.account.desk().close();
}

#[tauri::command]
pub fn context_conversation_send<R: Runtime>(
    app: AppHandle<R>,
    context: State<'_, ContextState>,
    input: SendInput,
) -> Result<EntryDto, DeskError> {
    bounded(&input.conversation_id, 128)?;
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    let entry = context
        .account
        .desk()
        .send(&*service, &input.conversation_id, &input.text)?;
    spawn_drive(app, &context, entry.event_id.clone())?;
    Ok(entry)
}

/// Resend the same request (not confirmed, blocked) or check the receipt
/// again (accepted). Never a new eventId.
#[tauri::command]
pub fn context_conversation_retry<R: Runtime>(
    app: AppHandle<R>,
    context: State<'_, ContextState>,
    input: EventInput,
) -> Result<(), DeskError> {
    bounded(&input.event_id, 128)?;
    spawn_drive(app, &context, input.event_id)
}

#[tauri::command]
pub fn context_conversation_outbox(
    context: State<'_, ContextState>,
    input: OpenInput,
) -> Result<Vec<EntryDto>, DeskError> {
    bounded(&input.conversation_id, 128)?;
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    context
        .account
        .desk()
        .outbox(&*service, &input.conversation_id)
}

#[tauri::command]
pub fn context_conversation_dismiss(
    context: State<'_, ContextState>,
    input: EventInput,
) -> Result<(), DeskError> {
    bounded(&input.event_id, 128)?;
    let service = context.current_service().ok_or(DeskError::NotSignedIn)?;
    context.account.desk().dismiss(&*service, &input.event_id)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn inputs_reject_unknown_fields_such_as_owners_tokens_and_states() {
        for json in [
            r#"{"conversationId":"fc_x","owner":"bob"}"#,
            r#"{"conversationId":"fc_x","text":"hi","token":"t"}"#,
            r#"{"eventId":"e1","state":"final"}"#,
        ] {
            assert!(serde_json::from_str::<OpenInput>(json).is_err(), "{json}");
            assert!(serde_json::from_str::<SendInput>(json).is_err(), "{json}");
            assert!(serde_json::from_str::<EventInput>(json).is_err(), "{json}");
        }
        assert!(serde_json::from_str::<MoreInput>(
            r#"{"conversationId":"fc_x","generation":true}"#
        )
        .is_err());
    }

    #[test]
    fn errors_serialize_as_codes() {
        assert_eq!(
            serde_json::to_string(&DeskError::NotAllowed).unwrap(),
            r#"{"error":"not_allowed"}"#
        );
        assert_eq!(
            serde_json::to_string(&DeskError::History(
                crate::context_conversation::HistoryError::ReadLimit
            ))
            .unwrap(),
            r#"{"error":"history","detail":"read_limit"}"#
        );
    }
}

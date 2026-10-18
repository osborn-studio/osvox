//! Bounded cloud Context wire adapter. No credentials or network side effects.
use crate::context_delivery::{BackupPayload, DeliveryState};
use serde::{Deserialize, Serialize};

#[derive(Debug, PartialEq, Eq)]
pub enum WireError {
    InvalidEndpoint,
    InvalidReceipt,
    TooLarge,
    Encoding,
}

pub struct ContextEndpoint(reqwest::Url);
impl ContextEndpoint {
    pub fn parse(value: &str) -> Result<Self, WireError> {
        let mut url = reqwest::Url::parse(value).map_err(|_| WireError::InvalidEndpoint)?;
        let host = url.host_str().ok_or(WireError::InvalidEndpoint)?;
        let loopback = matches!(host, "127.0.0.1" | "[::1]" | "::1");
        if !url.username().is_empty()
            || url.password().is_some()
            || url.query().is_some()
            || url.fragment().is_some()
            || url.path() != "/"
            || !(url.scheme() == "https" || (url.scheme() == "http" && loopback))
        {
            return Err(WireError::InvalidEndpoint);
        }
        url.set_path("/");
        Ok(Self(url))
    }
    pub fn submission_url(&self) -> reqwest::Url {
        self.0.join("v1/input-backups").expect("fixed relative URL")
    }
    pub(crate) fn readback_url(&self, payload: &BackupPayload) -> reqwest::Url {
        // BackupPayload constructor bounds this identifier to ASCII letters/digits/_/-.
        self.0
            .join(&format!("v1/input-backups/{}", payload.event_id()))
            .expect("validated relative URL")
    }
    /// All requests made with this client reject redirects, including same-origin ones.
    pub fn transport_client(&self) -> Result<reqwest::Client, WireError> {
        reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .no_proxy()
            .retry(reqwest::retry::never())
            .connect_timeout(std::time::Duration::from_secs(5))
            .timeout(std::time::Duration::from_secs(20))
            .build()
            .map_err(|_| WireError::InvalidEndpoint)
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct BackupRequest<'a> {
    event_id: &'a str,
    target_id: &'a str,
    text: &'a str,
    #[serde(skip_serializing_if = "Option::is_none")]
    project_id: Option<&'a str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    repo_source: Option<&'a str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    repository: Option<&'a str>,
}

pub fn encode_submission(payload: &BackupPayload) -> Result<Vec<u8>, WireError> {
    let project = payload.project();
    serde_json::to_vec(&BackupRequest {
        event_id: payload.event_id(),
        target_id: payload.target_id(),
        text: payload.text(),
        project_id: project.map(|p| p.id()),
        repo_source: project.map(|_| "manual"),
        repository: project.map(|p| p.repository()),
    })
    .map_err(|_| WireError::Encoding)
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Receipt {
    event_id: String,
    status: String,
    message_id: Option<String>,
    attribution: Option<Attribution>,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Attribution {
    version: u32,
    project_id: String,
    repository_id: String,
}

/// Content-validated receipt bound to a frozen request. Not an authentication proof;
/// the future transport must also enforce HTTP status and session-lease authority.
/// Its private fields prevent bypassing decoding with a raw state.
/// The following positive example checks the same imports and constructor used
/// by the compile-fail example, and demonstrates the public decoding boundary.
/// ```
/// use vox_agent_desktop_tauri_lib::context_wire::decode_receipt;
/// use vox_agent_desktop_tauri_lib::context_delivery::{DeliveryState, BackupPayload};
/// let payload = BackupPayload::new("e".into(), "t".into(), "synthetic".into(), None).unwrap();
/// let receipt = decode_receipt(br#"{"eventId":"e","status":"pending"}"#, &payload).unwrap();
/// assert_eq!(receipt.state(), DeliveryState::Pending);
/// ```
/// ```compile_fail
/// use vox_agent_desktop_tauri_lib::context_wire::VerifiedReceipt;
/// use vox_agent_desktop_tauri_lib::context_delivery::{DeliveryState, BackupPayload};
/// let payload = BackupPayload::new("e".into(), "t".into(), "synthetic".into(), None).unwrap();
/// let _ = VerifiedReceipt { state: DeliveryState::Delivered, payload };
/// ```
pub struct VerifiedReceipt {
    state: DeliveryState,
    payload: BackupPayload,
}
impl VerifiedReceipt {
    pub(crate) fn matches(&self, payload: &BackupPayload) -> bool {
        &self.payload == payload
    }
    pub fn state(&self) -> DeliveryState {
        self.state
    }
}

pub fn decode_receipt(bytes: &[u8], payload: &BackupPayload) -> Result<VerifiedReceipt, WireError> {
    if bytes.len() > 16_384 {
        return Err(WireError::TooLarge);
    }
    let r: Receipt = serde_json::from_slice(bytes).map_err(|_| WireError::InvalidReceipt)?;
    if r.event_id != payload.event_id() {
        return Err(WireError::InvalidReceipt);
    }
    match (payload.project(), r.attribution) {
        (None, None) => (),
        (Some(project), Some(a))
            if a.version == 1
                && a.project_id == project.id()
                && a.repository_id == project.repository() => {}
        _ => return Err(WireError::InvalidReceipt),
    }
    let state = match r.status.as_str() {
        "pending" => DeliveryState::Pending,
        "sending" => DeliveryState::Sending,
        "delivered"
            if r.message_id
                .as_ref()
                .is_some_and(|v| !v.is_empty() && v.len() <= 256) =>
        {
            DeliveryState::Delivered
        }
        "unknown" => DeliveryState::ServerUnknown,
        "blocked" => DeliveryState::Blocked,
        "rejected" => DeliveryState::Rejected,
        _ => return Err(WireError::InvalidReceipt),
    };
    Ok(VerifiedReceipt {
        state,
        payload: payload.clone(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::context_delivery::ProjectSnapshot;
    fn payload(project: bool) -> BackupPayload {
        BackupPayload::new(
            "event-1".into(),
            "team".into(),
            "synthetic context".into(),
            project.then(|| ProjectSnapshot::new("p1".into(), "studio/repo".into()).unwrap()),
        )
        .unwrap()
    }
    #[test]
    fn cloud_fixture_matches_serialized_requests_and_receipts() {
        let fixture: serde_json::Value = serde_json::from_str(include_str!(
            "../../test/fixtures/context-backup-wire-v1.json"
        ))
        .unwrap();
        assert_eq!(fixture["version"], 1);
        for case in fixture["cases"].as_array().unwrap() {
            let p = payload(case["request"].get("projectId").is_some());
            let actual: serde_json::Value =
                serde_json::from_slice(&encode_submission(&p).unwrap()).unwrap();
            assert_eq!(actual, case["request"]);
            let receipt = serde_json::to_vec(&case["receipt"]).unwrap();
            assert!(decode_receipt(&receipt, &p).is_ok());
        }
    }
    #[test]
    fn all_server_fixture_states_decode_and_conflict_is_not_a_receipt() {
        let fixture: serde_json::Value =
            serde_json::from_str(include_str!("../../test/fixtures/context-catalog-v1.json"))
                .unwrap();
        let p = BackupPayload::new(
            "state-wire".into(),
            "archive".into(),
            "synthetic".into(),
            None,
        )
        .unwrap();
        for (name, expected) in [
            ("pending", DeliveryState::Pending),
            ("sending", DeliveryState::Sending),
            ("unknown", DeliveryState::ServerUnknown),
            ("delivered", DeliveryState::Delivered),
            ("blocked", DeliveryState::Blocked),
            ("rejected", DeliveryState::Rejected),
        ] {
            let bytes = serde_json::to_vec(&fixture["receipts"][name]).unwrap();
            assert_eq!(decode_receipt(&bytes, &p).unwrap().state(), expected);
        }
        assert!(decode_receipt(br#"{"eventId":"state-wire","status":"conflict"}"#, &p).is_err());
    }
    #[test]
    fn emits_only_server_fields_and_frozen_project_attribution() {
        let raw = encode_submission(&payload(true)).unwrap();
        let v: serde_json::Value = serde_json::from_slice(&raw).unwrap();
        assert_eq!(
            v,
            serde_json::json!({"eventId":"event-1","targetId":"team","text":"synthetic context","projectId":"p1","repoSource":"manual","repository":"studio/repo"})
        );
        let raw = encode_submission(&payload(false)).unwrap();
        let v: serde_json::Value = serde_json::from_slice(&raw).unwrap();
        assert_eq!(v.as_object().unwrap().len(), 3);
    }
    #[test]
    fn only_matching_project_and_delivered_message_can_confirm() {
        let valid = br#"{"eventId":"event-1","status":"delivered","messageId":"om_synthetic","attribution":{"version":1,"projectId":"p1","repositoryId":"studio/repo"}}"#;
        assert_eq!(
            decode_receipt(valid, &payload(true)).unwrap().state(),
            DeliveryState::Delivered
        );
        assert!(decode_receipt(valid, &payload(false)).is_err());
        assert!(decode_receipt(
            br#"{"eventId":"event-1","status":"delivered","messageId":null}"#,
            &payload(false)
        )
        .is_err());
    }
    #[test]
    fn malformed_cross_event_and_oversized_receipts_fail_closed() {
        assert!(decode_receipt(
            br#"{"eventId":"event-2","status":"pending"}"#,
            &payload(false)
        )
        .is_err());
        assert!(decode_receipt(br#"{"eventId":"event-1","status":"pending","attribution":{"version":true,"projectId":"p1","repositoryId":"studio/repo"}}"#, &payload(true)).is_err());
        assert!(matches!(
            decode_receipt(&vec![b' '; 16_385], &payload(false)),
            Err(WireError::TooLarge)
        ));
    }
    #[test]
    fn remote_plain_http_credentials_paths_and_queries_are_rejected() {
        for v in [
            "http://example.com",
            "https://u:p@example.com",
            "https://example.com/path",
            "https://example.com?secret=x",
            "https://example.com#fragment",
        ] {
            assert!(ContextEndpoint::parse(v).is_err());
        }
        assert_eq!(
            ContextEndpoint::parse("https://example.com")
                .unwrap()
                .submission_url()
                .as_str(),
            "https://example.com/v1/input-backups"
        );
        assert!(ContextEndpoint::parse("http://127.0.0.1:1234").is_ok());
        assert!(ContextEndpoint::parse("http://[::1]:1234").is_ok());
    }
}

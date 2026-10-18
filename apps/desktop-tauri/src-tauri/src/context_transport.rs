//! Bounded HTTP candidate. No retries, credential-store reads or state mutation.
//! The future session adapter must qualify endpoint/identity and validate the
//! lease again before applying replies. This module is not mounted in Tauri IPC.
use crate::context_delivery::{BackupPayload, ContextDeliveryOwner, ReceiptLease, SubmissionLease};
use crate::context_wire::{decode_receipt, encode_submission, ContextEndpoint, VerifiedReceipt};
use reqwest::header::{HeaderValue, AUTHORIZATION};

const RESPONSE_LIMIT: usize = 16_384;

#[derive(Debug, PartialEq, Eq)]
pub enum TransportError {
    InvalidCredential,
    StaleAuthority,
    AlreadyDispatched,
    Unauthenticated,
    Forbidden,
    Conflict,
    DraftTooLarge,
    InvalidInput,
    Disabled,
    NotFound,
    Redirect,
    TooLarge,
    Timeout,
    Unavailable,
    InvalidResponse,
}

// Deliberately no Debug: the token never enters error strings or URL parameters.
pub struct ContextTransport {
    endpoint: ContextEndpoint,
    client: reqwest::Client,
}
impl ContextTransport {
    pub fn new(endpoint: ContextEndpoint) -> Result<Self, TransportError> {
        let client = endpoint
            .transport_client()
            .map_err(|_| TransportError::Unavailable)?;
        Ok(Self { endpoint, client })
    }
    /// A borrowed lease retains the exact source on every error, including 413.
    /// This is in-memory source preservation, not persistent UI draft recovery.
    pub async fn submit(
        &self,
        owner: &ContextDeliveryOwner,
        lease: &SubmissionLease,
        token: &str,
    ) -> Result<VerifiedReceipt, TransportError> {
        owner
            .validate_submission_lease(lease)
            .map_err(|_| TransportError::StaleAuthority)?;
        let body = encode_submission(lease.payload()).map_err(|_| TransportError::InvalidInput)?;
        let request = self
            .client
            .post(self.endpoint.submission_url())
            .header(AUTHORIZATION, authorization(token)?)
            .header("Content-Type", "application/json")
            .body(body);
        // Seal the dispatch capability before awaiting any network operation.
        if !lease.mark_dispatched() {
            return Err(TransportError::AlreadyDispatched);
        }
        self.exchange(request, 202, lease.payload()).await
    }
    /// GET capability cannot initiate submission; payload comes from the lease.
    pub async fn readback(
        &self,
        owner: &ContextDeliveryOwner,
        lease: &ReceiptLease,
        token: &str,
    ) -> Result<VerifiedReceipt, TransportError> {
        owner
            .validate_readback_lease(lease)
            .map_err(|_| TransportError::StaleAuthority)?;
        let request = self
            .client
            .get(self.endpoint.readback_url(lease.payload()))
            .header(AUTHORIZATION, authorization(token)?);
        self.exchange(request, 200, lease.payload()).await
    }
    async fn exchange(
        &self,
        request: reqwest::RequestBuilder,
        success: u16,
        payload: &BackupPayload,
    ) -> Result<VerifiedReceipt, TransportError> {
        let mut response = request.send().await.map_err(network_error)?;
        let status = response.status().as_u16();
        // Permission failures invalidate authority regardless of server prose.
        if status == 401 {
            return Err(TransportError::Unauthenticated);
        }
        if status == 403 {
            return Err(TransportError::Forbidden);
        }
        if (300..400).contains(&status) {
            return Err(TransportError::Redirect);
        }
        if response
            .content_length()
            .is_some_and(|n| n > RESPONSE_LIMIT as u64)
        {
            return Err(TransportError::TooLarge);
        }
        let mut bytes = Vec::new();
        while let Some(chunk) = response.chunk().await.map_err(network_error)? {
            if chunk.len() > RESPONSE_LIMIT - bytes.len() {
                return Err(TransportError::TooLarge);
            }
            bytes.extend_from_slice(&chunk);
        }
        if status == success {
            return decode_receipt(&bytes, payload).map_err(|_| TransportError::InvalidResponse);
        }
        Err(classify(status, &bytes, success))
    }
}

fn authorization(token: &str) -> Result<HeaderValue, TransportError> {
    if token.is_empty()
        || token.len() > 4096
        || !token
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"_-.".contains(&b))
    {
        return Err(TransportError::InvalidCredential);
    }
    let mut header = HeaderValue::from_str(&format!("Bearer {token}"))
        .map_err(|_| TransportError::InvalidCredential)?;
    header.set_sensitive(true);
    Ok(header)
}
fn network_error(error: reqwest::Error) -> TransportError {
    if error.is_timeout() {
        TransportError::Timeout
    } else {
        TransportError::Unavailable
    }
}
fn classify(status: u16, bytes: &[u8], success: u16) -> TransportError {
    // Read only a small fixed enum; never retain/log server-provided prose.
    let value: serde_json::Value = match serde_json::from_slice(bytes) {
        Ok(v) => v,
        Err(_) => return TransportError::InvalidResponse,
    };
    let detail = value
        .get("detail")
        .and_then(|v| v.as_str())
        .filter(|v| v.len() <= 128);
    match (status, detail) {
        (401, Some("SESSION_EXPIRED" | "Invalid or missing authentication credential")) => {
            TransportError::Unauthenticated
        }
        (403, Some("TARGET_DENIED" | "PROJECT_DENIED" | "ACCOUNT_DISABLED")) => {
            TransportError::Forbidden
        }
        (409, Some("EVENT_PAYLOAD_CONFLICT")) if success == 202 => TransportError::Conflict,
        (413, Some("RENDERED_MESSAGE_TOO_LARGE")) if success == 202 => {
            TransportError::DraftTooLarge
        }
        (422, Some("INVALID_BACKUP_INPUT" | "INVALID_PROJECT_ATTRIBUTION")) => {
            TransportError::InvalidInput
        }
        (503, Some("BACKUP_DISABLED")) => TransportError::Disabled,
        (404, Some("BACKUP_NOT_FOUND")) if success == 200 => TransportError::NotFound,
        _ => TransportError::InvalidResponse,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::context_delivery::{DeliveryError, DeliveryState};
    use std::io::{Read, Write};
    use std::net::TcpListener;
    use std::sync::{Arc, Mutex};
    use std::thread;
    use std::time::{Duration, Instant};

    fn lease() -> (ContextDeliveryOwner, SubmissionLease) {
        let mut owner = ContextDeliveryOwner::new(3);
        owner
            .set_authenticated_scope(Some("synthetic-account".into()))
            .unwrap();
        let lease = owner
            .reserve_submission(
                BackupPayload::new(
                    "event-1".into(),
                    "team".into(),
                    "synthetic original".into(),
                    None,
                )
                .unwrap(),
            )
            .unwrap();
        (owner, lease)
    }
    fn response(status: u16, body: &[u8]) -> Vec<u8> {
        let mut bytes = format!(
            "HTTP/1.1 {status} Synthetic\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
            body.len()
        )
        .into_bytes();
        bytes.extend_from_slice(body);
        bytes
    }
    fn server(
        bytes: Vec<u8>,
        delay: Duration,
    ) -> (
        ContextTransport,
        Arc<Mutex<Vec<u8>>>,
        thread::JoinHandle<()>,
    ) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        listener.set_nonblocking(true).unwrap();
        let captured = Arc::new(Mutex::new(Vec::new()));
        let output = captured.clone();
        let worker = thread::spawn(move || {
            let deadline = Instant::now() + Duration::from_secs(2);
            let (mut socket, _) = loop {
                match listener.accept() {
                    Ok(socket) => break socket,
                    Err(e)
                        if e.kind() == std::io::ErrorKind::WouldBlock
                            && Instant::now() < deadline =>
                    {
                        thread::sleep(Duration::from_millis(2))
                    }
                    Err(e) => panic!("synthetic server accept failed: {e}"),
                }
            };
            socket
                .set_read_timeout(Some(Duration::from_secs(2)))
                .unwrap();
            let mut raw = Vec::new();
            let mut chunk = [0; 4096];
            loop {
                let n = socket.read(&mut chunk).unwrap();
                if n == 0 {
                    break;
                }
                raw.extend_from_slice(&chunk[..n]);
                if let Some(end) = raw.windows(4).position(|s| s == b"\r\n\r\n") {
                    let header = String::from_utf8_lossy(&raw[..end]);
                    let length = header
                        .lines()
                        .find_map(|l| {
                            l.to_ascii_lowercase()
                                .strip_prefix("content-length:")
                                .and_then(|v| v.trim().parse::<usize>().ok())
                        })
                        .unwrap_or(0);
                    if raw.len() >= end + 4 + length {
                        break;
                    }
                }
                assert!(raw.len() <= 32768);
            }
            *output.lock().unwrap() = raw;
            thread::sleep(delay);
            let _ = socket.write_all(&bytes);
            thread::sleep(Duration::from_millis(100));
            assert!(
                matches!(listener.accept(), Err(e) if e.kind() == std::io::ErrorKind::WouldBlock),
                "a second network request reached the synthetic server"
            );
        });
        (
            ContextTransport::new(ContextEndpoint::parse(&format!("http://{address}")).unwrap())
                .unwrap(),
            captured,
            worker,
        )
    }
    fn receipt() -> &'static [u8] {
        br#"{"eventId":"event-1","status":"pending","messageId":null}"#
    }

    #[tokio::test]
    async fn actual_post_get_paths_headers_and_receipt_capabilities() {
        let (mut owner, post) = lease();
        let (transport, raw, worker) = server(response(202, receipt()), Duration::ZERO);
        let accepted = transport
            .submit(&owner, &post, "synthetic-token")
            .await
            .unwrap();
        worker.join().unwrap();
        let request = String::from_utf8(raw.lock().unwrap().clone()).unwrap();
        assert!(request.starts_with("POST /v1/input-backups HTTP/1.1\r\n"));
        assert!(request
            .to_ascii_lowercase()
            .contains("authorization: bearer synthetic-token"));
        let body = request.split("\r\n\r\n").nth(1).unwrap();
        assert_eq!(
            serde_json::from_str::<serde_json::Value>(body).unwrap(),
            serde_json::json!({"eventId":"event-1","targetId":"team","text":"synthetic original"})
        );
        owner.apply_acceptance(post, accepted).unwrap();
        let poll = owner.reserve_readback("event-1").unwrap();
        let (transport, raw, worker) = server(response(200, receipt()), Duration::ZERO);
        let observed = transport
            .readback(&owner, &poll, "synthetic-token")
            .await
            .unwrap();
        worker.join().unwrap();
        assert!(String::from_utf8_lossy(&raw.lock().unwrap())
            .starts_with("GET /v1/input-backups/event-1 HTTP/1.1\r\n"));
        owner.apply_readback(poll, observed).unwrap();
        assert_eq!(owner.state("event-1"), Some(DeliveryState::Pending));
    }
    #[tokio::test]
    async fn chunked_stream_limit_not_only_declared_length() {
        let (owner, post) = lease();
        let data = vec![b'x'; RESPONSE_LIMIT + 1];
        let mut wire = format!("HTTP/1.1 202 Synthetic\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n{:x}\r\n", data.len()).into_bytes();
        wire.extend(data);
        wire.extend(b"\r\n0\r\n\r\n");
        let (transport, _, worker) = server(wire, Duration::ZERO);
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::TooLarge)
        ));
        worker.join().unwrap();
        let (owner, post) = lease();
        let (transport, _, worker) = server(
            b"HTTP/1.1 202 Synthetic\r\nContent-Length: 16385\r\nConnection: close\r\n\r\n"
                .to_vec(),
            Duration::ZERO,
        );
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::TooLarge)
        ));
        worker.join().unwrap();
    }
    #[tokio::test]
    async fn small_chunked_success_and_lying_length_fail_closed() {
        let (owner, post) = lease();
        let mut chunked =
            b"HTTP/1.1 202 Synthetic\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
                .to_vec();
        for part in receipt().chunks(5) {
            chunked.extend(format!("{:x}\r\n", part.len()).as_bytes());
            chunked.extend(part);
            chunked.extend(b"\r\n");
        }
        chunked.extend(b"0\r\n\r\n");
        let (transport, _, worker) = server(chunked, Duration::ZERO);
        assert!(transport.submit(&owner, &post, "synthetic").await.is_ok());
        worker.join().unwrap();
        let (owner, post) = lease();
        let (transport, _, worker) = server(b"HTTP/1.1 202 Synthetic\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{\"eventId\":\"event-1\",\"status\":\"pending\"}".to_vec(), Duration::ZERO);
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::InvalidResponse)
        ));
        worker.join().unwrap();
    }
    #[tokio::test]
    async fn redirects_errors_and_413_never_discard_original_or_repost() {
        for (status, body, expected) in [
            (
                401,
                "untrusted arbitrary prose",
                TransportError::Unauthenticated,
            ),
            (403, "untrusted arbitrary prose", TransportError::Forbidden),
            (
                409,
                r#"{"detail":"EVENT_PAYLOAD_CONFLICT"}"#,
                TransportError::Conflict,
            ),
            (
                413,
                r#"{"detail":"RENDERED_MESSAGE_TOO_LARGE"}"#,
                TransportError::DraftTooLarge,
            ),
            (
                422,
                r#"{"detail":"INVALID_BACKUP_INPUT"}"#,
                TransportError::InvalidInput,
            ),
            (
                503,
                r#"{"detail":"BACKUP_DISABLED"}"#,
                TransportError::Disabled,
            ),
            (
                200,
                r#"{"eventId":"event-1","status":"delivered","messageId":"om_bad"}"#,
                TransportError::InvalidResponse,
            ),
            (
                409,
                r#"{"detail":"secret arbitrary body"}"#,
                TransportError::InvalidResponse,
            ),
        ] {
            let (owner, post) = lease();
            let (transport, _, worker) = server(response(status, body.as_bytes()), Duration::ZERO);
            assert!(
                matches!(transport.submit(&owner, &post, "synthetic").await, Err(e) if e == expected)
            );
            worker.join().unwrap();
            assert_eq!(post.payload().text(), "synthetic original");
            assert_eq!(owner.state("event-1"), Some(DeliveryState::Unconfirmed));
        }
        let (owner, post) = lease();
        let (transport, _, worker) = server(b"HTTP/1.1 302 Synthetic\r\nLocation: http://127.0.0.1:1/never\r\nContent-Length: 0\r\n\r\n".to_vec(), Duration::ZERO);
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::Redirect)
        ));
        worker.join().unwrap();
    }
    #[tokio::test]
    async fn late_wrong_event_and_account_generation_never_advance() {
        let (owner, post) = lease();
        let (transport, _, worker) = server(
            response(202, br#"{"eventId":"other","status":"pending"}"#),
            Duration::ZERO,
        );
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::InvalidResponse)
        ));
        worker.join().unwrap();
        let (mut owner, post) = lease();
        let (transport, _, worker) = server(response(202, receipt()), Duration::ZERO);
        let observed = transport.submit(&owner, &post, "synthetic").await.unwrap();
        worker.join().unwrap();
        owner.set_authenticated_scope(None).unwrap();
        owner
            .set_authenticated_scope(Some("synthetic-account".into()))
            .unwrap();
        assert_eq!(
            owner.apply_acceptance(post, observed),
            Err(DeliveryError::StaleLease)
        );
    }
    #[tokio::test]
    async fn stale_post_and_get_leases_fail_before_any_network_request() {
        let (mut owner, post) = lease();
        let poll = owner.reserve_readback("event-1").unwrap();
        owner.set_authenticated_scope(None).unwrap();
        let transport =
            ContextTransport::new(ContextEndpoint::parse("http://127.0.0.1:1").unwrap()).unwrap();
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::StaleAuthority)
        ));
        assert!(matches!(
            transport.readback(&owner, &poll, "synthetic").await,
            Err(TransportError::StaleAuthority)
        ));
    }
    #[tokio::test]
    async fn a_submission_lease_cannot_emit_a_second_post() {
        let (owner, post) = lease();
        let (transport, _, worker) = server(
            response(413, br#"{"detail":"RENDERED_MESSAGE_TOO_LARGE"}"#),
            Duration::ZERO,
        );
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::DraftTooLarge)
        ));
        worker.join().unwrap();
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::AlreadyDispatched)
        ));
        assert_eq!(post.payload().text(), "synthetic original");
    }
    #[tokio::test]
    async fn concurrent_and_cancelled_submissions_cannot_reemit_post() {
        let (owner, post) = lease();
        let (transport, raw, worker) = server(response(202, receipt()), Duration::ZERO);
        let (one, two) = tokio::join!(
            transport.submit(&owner, &post, "synthetic"),
            transport.submit(&owner, &post, "synthetic")
        );
        assert!(matches!(
            (&one, &two),
            (Ok(_), Err(TransportError::AlreadyDispatched))
                | (Err(TransportError::AlreadyDispatched), Ok(_))
        ));
        worker.join().unwrap();
        assert!(String::from_utf8_lossy(&raw.lock().unwrap())
            .starts_with("POST /v1/input-backups HTTP/1.1"));
        let (owner, post) = lease();
        let (transport, raw, worker) = server(response(202, receipt()), Duration::from_millis(200));
        assert!(tokio::time::timeout(
            Duration::from_millis(50),
            transport.submit(&owner, &post, "synthetic")
        )
        .await
        .is_err());
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::AlreadyDispatched)
        ));
        worker.join().unwrap();
        assert!(String::from_utf8_lossy(&raw.lock().unwrap())
            .starts_with("POST /v1/input-backups HTTP/1.1"));
        assert_eq!(post.payload().text(), "synthetic original");
    }
    #[tokio::test]
    async fn get_not_found_does_not_grant_another_post() {
        let (owner, post) = lease();
        let poll = owner.reserve_readback("event-1").unwrap();
        let (transport, raw, worker) = server(
            response(404, br#"{"detail":"BACKUP_NOT_FOUND"}"#),
            Duration::ZERO,
        );
        assert!(matches!(
            transport.readback(&owner, &poll, "synthetic").await,
            Err(TransportError::NotFound)
        ));
        worker.join().unwrap();
        assert!(String::from_utf8_lossy(&raw.lock().unwrap())
            .starts_with("GET /v1/input-backups/event-1 HTTP/1.1"));
        assert_eq!(post.payload().text(), "synthetic original");
        assert_eq!(owner.state("event-1"), Some(DeliveryState::Unconfirmed));
    }
    #[tokio::test]
    async fn real_total_request_timeout_is_bounded() {
        let (owner, post) = lease();
        let (transport, _, worker) = server(response(202, receipt()), Duration::from_secs(21));
        let start = Instant::now();
        assert!(matches!(
            transport.submit(&owner, &post, "synthetic").await,
            Err(TransportError::Timeout)
        ));
        assert!(
            start.elapsed() >= Duration::from_secs(19) && start.elapsed() < Duration::from_secs(24)
        );
        worker.join().unwrap();
    }
    #[test]
    fn credential_and_error_details_are_bounded_and_non_echoing() {
        assert!(authorization("bad\r\nheader").is_err());
        assert!(authorization(&"a".repeat(4097)).is_err());
        assert_eq!(
            classify(409, &vec![b'x'; 129], 202),
            TransportError::InvalidResponse
        );
        let value = authorization("synthetic-secret").unwrap();
        assert!(value.is_sensitive());
        assert!(!format!("{:?}", value).contains("synthetic-secret"));
    }
}

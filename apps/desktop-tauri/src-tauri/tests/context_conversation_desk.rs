//! T25-ui: the conversation desk behind the timeline and composer IPC, over a
//! mock server answering with the committed real-service fixture.
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::Duration;

use serde_json::Value;
use vox_agent_desktop_tauri_lib::context_conversation::{HistoryError, OutboxError, SendStatus};
use vox_agent_desktop_tauri_lib::context_conversation_desk::{ConversationDesk, DeskError};
use vox_agent_desktop_tauri_lib::context_private_service::{PrivateServiceError, PrivateSession};
use vox_agent_desktop_tauri_lib::context_wire::ContextEndpoint;
use zeroize::Zeroizing;

const TOKEN: &str = "vox_sso_0123456789abcdefghijklmnopqrstuvwxyzAB";
const OWNER: &str = "scope-owner";
const OTHER: &str = "scope-other";
const ACTOR: &str = "feishu-0123456789abcdef0123456789abcdef";
const DM: &str = "fc_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
const GROUP: &str = "fc_BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB";
const REVISION: &str = "0123456789abcdef0123456789abcdef";
const CURSOR: &str = "cursor_0123456789abcdefghijklmnopqrstuv";

fn case(name: &str) -> Value {
    let text = std::fs::read_to_string(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../test/fixtures/context-extended-wire-v1.json"
    ))
    .unwrap()
    .replace("<id-2>", ACTOR)
    .replace("<id-3>", DM)
    .replace("<id-4>", GROUP)
    .replace("<epoch-ms>", "1760000000000")
    .replace("<revision>", REVISION)
    .replace("<cursor>", CURSOR);
    let fixture: Value = serde_json::from_str(&text).unwrap();
    fixture["conversations"]["http_cases"]
        .as_array()
        .unwrap()
        .iter()
        .find(|c| c["name"] == name)
        .unwrap_or_else(|| panic!("fixture case {name}"))
        .clone()
}

fn body(name: &str) -> Vec<u8> {
    serde_json::to_vec(&case(name)["response"]["body"]).unwrap()
}

fn answer(name: &str, event: &str) -> Vec<u8> {
    let mut value = case(name)["response"]["body"].clone();
    value["eventId"] = event.into();
    serde_json::to_vec(&value).unwrap()
}

fn sent_receipt(event: &str) -> Vec<u8> {
    serde_json::to_vec(&serde_json::json!({
        "eventId": event, "conversationId": DM, "status": "sent",
        "reason": "DELIVERED", "final": true, "messageId": "om_sent",
    }))
    .unwrap()
}

// ------------------------------------------------------------ fakes

struct Session {
    owner: Mutex<String>,
    signed_in: Mutex<bool>,
}

impl Session {
    fn new() -> Self {
        Self {
            owner: Mutex::new(OWNER.into()),
            signed_in: Mutex::new(true),
        }
    }
    fn switch(&self, owner: &str) {
        *self.owner.lock().unwrap() = owner.into();
    }
}

impl PrivateSession for Session {
    type Lease = String;
    fn current(&self) -> Result<(String, String, Zeroizing<String>), PrivateServiceError> {
        if !*self.signed_in.lock().unwrap() {
            return Err(PrivateServiceError::NotSignedIn);
        }
        let owner = self.owner.lock().unwrap().clone();
        Ok((owner.clone(), owner, Zeroizing::new(TOKEN.into())))
    }
    fn still_current(&self, lease: &String) -> bool {
        *self.owner.lock().unwrap() == *lease
    }
}

/// A discovery for OWNER, made now and recorded at once.
fn allow(
    desk: &ConversationDesk,
    session: &Session,
    conversations: impl IntoIterator<Item = (String, bool)>,
) -> bool {
    desk.allow(
        session,
        &OWNER.to_string(),
        OWNER,
        desk.begin_discovery(),
        conversations,
    )
}

fn desk() -> Arc<ConversationDesk> {
    Arc::new(ConversationDesk::new(|_| Duration::ZERO))
}

// ------------------------------------------------------------ mock server

struct Route {
    line: String,
    status: String,
    body: String,
    pause: Option<(
        tokio::sync::oneshot::Sender<()>,
        std::sync::mpsc::Receiver<()>,
    )>,
}

fn route(line: &str, status: &str, body: Vec<u8>) -> Route {
    Route {
        line: line.to_string(),
        status: status.to_string(),
        body: String::from_utf8(body).unwrap(),
        pause: None,
    }
}

// The server signals that it received the request and waits for the test
// before replying. No scheduler or network speed assumptions on Windows.
fn paused(
    mut route: Route,
) -> (
    Route,
    tokio::sync::oneshot::Receiver<()>,
    std::sync::mpsc::Sender<()>,
) {
    let (signal, received) = tokio::sync::oneshot::channel();
    let (resume, wait) = std::sync::mpsc::channel();
    route.pause = Some((signal, wait));
    (route, received, resume)
}

fn read_request(stream: &mut TcpStream) -> (String, String) {
    stream
        .set_read_timeout(Some(Duration::from_secs(5)))
        .unwrap();
    let mut data = Vec::new();
    let mut buffer = [0u8; 4096];
    loop {
        let n = stream.read(&mut buffer).unwrap_or(0);
        if n == 0 {
            break;
        }
        data.extend_from_slice(&buffer[..n]);
        let text = String::from_utf8_lossy(&data).to_string();
        if let Some(end) = text.find("\r\n\r\n") {
            let length = text[..end]
                .lines()
                .find_map(|l| {
                    l.to_ascii_lowercase()
                        .strip_prefix("content-length:")
                        .map(|v| v.trim().parse::<usize>().unwrap())
                })
                .unwrap_or(0);
            if data.len() >= end + 4 + length {
                return (
                    text.lines().next().unwrap().to_string(),
                    text[end + 4..].to_string(),
                );
            }
        }
    }
    (String::new(), String::new())
}

#[derive(Default)]
struct Seen {
    lines: Vec<String>,
    bodies: Vec<String>,
}

/// Each route answers once, in order of first match; requests are served
/// concurrently so a slow route never holds up the next one.
fn server(routes: Vec<Route>) -> (ContextEndpoint, Arc<Mutex<Seen>>) {
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let origin = format!("http://{}", listener.local_addr().unwrap());
    let seen = Arc::new(Mutex::new(Seen::default()));
    let record = seen.clone();
    let routes = Arc::new(Mutex::new(routes));
    thread::spawn(move || {
        for stream in listener.incoming() {
            let Ok(mut stream) = stream else { return };
            let record = record.clone();
            let routes = routes.clone();
            thread::spawn(move || {
                let (line, body) = read_request(&mut stream);
                {
                    let mut seen = record.lock().unwrap();
                    seen.lines.push(line.clone());
                    seen.bodies.push(body);
                }
                let found = {
                    let mut routes = routes.lock().unwrap();
                    let index = routes.iter().position(|r| line.starts_with(&r.line));
                    index.map(|i| routes.remove(i))
                };
                let (status, body, pause) = match found {
                    Some(r) => (r.status, r.body, r.pause),
                    None => (
                        "404 Not Found".into(),
                        r#"{"detail":"NOT_FOUND"}"#.into(),
                        None,
                    ),
                };
                if let Some((signal, wait)) = pause {
                    let _ = signal.send(());
                    let _ = wait.recv_timeout(Duration::from_secs(10));
                }
                let _ = write!(
                    stream,
                    "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
            });
        }
    });
    (ContextEndpoint::parse(&origin).unwrap(), seen)
}

fn messages(conversation: &str) -> String {
    format!("GET /v1/conversations/{conversation}/messages?pageSize=50")
}

// ------------------------------------------------------------ timeline

#[tokio::test(flavor = "multi_thread")]
async fn only_discovered_conversations_open_and_pages_follow_the_cursor() {
    let (endpoint, seen) = server(vec![
        route(
            &format!("{} ", messages(GROUP)),
            "200 OK",
            body("history_own_first_page"),
        ),
        route(
            &format!("{}&cursor={CURSOR} ", messages(GROUP)),
            "200 OK",
            body("history_own_next_page"),
        ),
    ]);
    let session = Session::new();
    let desk = desk();
    assert_eq!(
        desk.open(&session, &endpoint, GROUP).await.err(),
        Some(DeskError::NotAllowed),
        "nothing opens before a discovery listed it"
    );
    allow(&desk, &session, [(GROUP.to_string(), false)]);
    assert_eq!(
        desk.open(&session, &endpoint, DM).await.err(),
        Some(DeskError::NotAllowed)
    );

    let first = desk.open(&session, &endpoint, GROUP).await.unwrap();
    assert_eq!(first.coverage, Some("own_submissions_only"));
    assert_eq!(first.items.len(), 1);
    assert_eq!(first.items[0].event_id.as_deref(), Some("conv-3"));
    assert!(!first.complete);

    assert_eq!(
        desk.more(&session, &endpoint, GROUP, first.generation + 1)
            .await
            .err(),
        Some(DeskError::NotOpen),
        "a generation the page never saw is refused"
    );
    let second = desk
        .more(&session, &endpoint, GROUP, first.generation)
        .await
        .unwrap();
    assert_eq!(second.generation, first.generation);
    assert_eq!(second.items.len(), 2);
    assert!(second.complete);
    // A complete timeline makes no further request.
    let again = desk
        .more(&session, &endpoint, GROUP, first.generation)
        .await
        .unwrap();
    assert_eq!(again.items.len(), 2);
    assert_eq!(seen.lock().unwrap().lines.len(), 2);

    desk.close();
    assert_eq!(
        desk.more(&session, &endpoint, GROUP, first.generation)
            .await
            .err(),
        Some(DeskError::NotOpen)
    );
    let json = serde_json::to_string(&second).unwrap();
    for forbidden in [TOKEN, ACTOR, "authorId", OWNER] {
        assert!(!json.contains(forbidden), "{forbidden}");
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn a_consumed_cursor_restarts_from_the_newest_page_with_a_new_generation() {
    let (endpoint, _) = server(vec![
        route(
            &format!("{} ", messages(GROUP)),
            "200 OK",
            body("history_own_first_page"),
        ),
        route(
            &format!("{}&cursor=", messages(GROUP)),
            "409 Conflict",
            body("history_cursor_consumed"),
        ),
        route(
            &format!("{} ", messages(GROUP)),
            "200 OK",
            body("history_own_first_page"),
        ),
    ]);
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(GROUP.to_string(), false)]);
    let first = desk.open(&session, &endpoint, GROUP).await.unwrap();
    let restarted = desk
        .more(&session, &endpoint, GROUP, first.generation)
        .await
        .unwrap();
    assert_eq!(
        restarted.items.len(),
        1,
        "loaded again from the newest page"
    );
    assert_ne!(restarted.generation, first.generation);
    assert_eq!(
        desk.more(&session, &endpoint, GROUP, first.generation)
            .await
            .err(),
        Some(DeskError::NotOpen),
        "the old generation is gone"
    );
}

#[tokio::test(flavor = "multi_thread")]
async fn refusals_are_reported_and_the_page_can_be_asked_again() {
    let (endpoint, _) = server(vec![
        route(
            &format!("{} ", messages(GROUP)),
            "403 Forbidden",
            br#"{"detail":"CONVERSATION_DENIED"}"#.to_vec(),
        ),
        route(
            &format!("{} ", messages(GROUP)),
            "200 OK",
            body("history_own_first_page"),
        ),
    ]);
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(GROUP.to_string(), false)]);
    assert_eq!(
        desk.open(&session, &endpoint, GROUP).await.err(),
        Some(DeskError::History(HistoryError::NotPermitted))
    );
    assert_eq!(
        desk.open(&session, &endpoint, GROUP)
            .await
            .unwrap()
            .items
            .len(),
        1
    );
}

#[tokio::test(flavor = "multi_thread")]
async fn a_late_page_after_a_clear_a_reopen_or_an_owner_change_is_never_shown() {
    let page = || {
        route(
            &format!("{} ", messages(GROUP)),
            "200 OK",
            body("history_own_first_page"),
        )
    };
    let (first, received, resume) = paused(page());
    let (endpoint, _) = server(vec![first, page()]);
    let session = Arc::new(Session::new());
    let desk = desk();
    allow(&desk, &session, [(GROUP.to_string(), false)]);

    // Reopened while the first page is in flight: the late page is stale and
    // the new traversal is untouched.
    let late = {
        let (desk, session, endpoint) = (desk.clone(), session.clone(), endpoint.clone());
        tokio::spawn(async move { desk.open(&*session, &endpoint, GROUP).await })
    };
    tokio::time::timeout(Duration::from_secs(10), received)
        .await
        .unwrap()
        .unwrap();
    let fresh = desk.open(&*session, &endpoint, GROUP).await.unwrap();
    resume.send(()).unwrap();
    assert_eq!(late.await.unwrap().err(), Some(DeskError::Stale));
    assert_eq!(fresh.items.len(), 1);

    // Cleared (sign-out) while a page is in flight.
    let (first, received, resume) = paused(page());
    let (endpoint, _) = server(vec![first]);
    allow(&desk, &session, [(GROUP.to_string(), false)]);
    let late = {
        let (desk, session, endpoint) = (desk.clone(), session.clone(), endpoint.clone());
        tokio::spawn(async move { desk.open(&*session, &endpoint, GROUP).await })
    };
    tokio::time::timeout(Duration::from_secs(10), received)
        .await
        .unwrap()
        .unwrap();
    desk.clear();
    resume.send(()).unwrap();
    assert_eq!(late.await.unwrap().err(), Some(DeskError::Stale));
    assert_eq!(
        desk.open(&*session, &endpoint, GROUP).await.err(),
        Some(DeskError::NotAllowed),
        "the discovery list went with the clear"
    );

    // Another owner signs in while a page is in flight.
    let (first, received, resume) = paused(page());
    let (endpoint, _) = server(vec![first]);
    allow(&desk, &session, [(GROUP.to_string(), false)]);
    let late = {
        let (desk, session, endpoint) = (desk.clone(), session.clone(), endpoint.clone());
        tokio::spawn(async move { desk.open(&*session, &endpoint, GROUP).await })
    };
    tokio::time::timeout(Duration::from_secs(10), received)
        .await
        .unwrap()
        .unwrap();
    session.switch(OTHER);
    resume.send(()).unwrap();
    assert_eq!(late.await.unwrap().err(), Some(DeskError::Stale));
    assert_eq!(
        desk.open(&*session, &endpoint, GROUP).await.err(),
        Some(DeskError::NotAllowed),
        "the other owner inherits nothing"
    );
}

// ------------------------------------------------------------ sending

#[tokio::test(flavor = "multi_thread")]
async fn sending_needs_a_writable_listed_conversation_and_drives_to_sent() {
    let session = Session::new();
    let desk = desk();
    assert_eq!(
        desk.send(&session, DM, "hello").err(),
        Some(DeskError::NotAllowed)
    );
    allow(
        &desk,
        &session,
        [(GROUP.to_string(), false), (DM.to_string(), true)],
    );
    assert_eq!(
        desk.send(&session, GROUP, "hello").err(),
        Some(DeskError::NotAllowed),
        "view-only conversations take no text"
    );
    assert_eq!(
        desk.send(&session, DM, "   ").err(),
        Some(DeskError::Outbox(OutboxError::InvalidText))
    );
    let entry = desk.send(&session, DM, "synthetic message").unwrap();
    assert_eq!(entry.state, "queued");
    let event = entry.event_id.clone();

    let (endpoint, seen) = server(vec![
        route(
            &format!("POST /v1/conversations/{DM}/messages "),
            "202 Accepted",
            answer("send_accepted", &event),
        ),
        route(
            &format!("GET /v1/conversations/{DM}/receipts/{event} "),
            "200 OK",
            sent_receipt(&event),
        ),
    ]);
    assert!(desk.claim(&session, &event).unwrap());
    assert!(
        !desk.claim(&session, &event).unwrap(),
        "one drive at a time"
    );
    assert_eq!(
        desk.dismiss(&session, &event).err(),
        Some(DeskError::Outbox(OutboxError::NotAllowed)),
        "never dismissed while driven"
    );
    let notified = Mutex::new(0);
    desk.drive(&session, &endpoint, &event, |e| {
        assert_eq!(e, event);
        *notified.lock().unwrap() += 1;
    })
    .await;
    assert!(*notified.lock().unwrap() >= 3);

    let entries = desk.outbox(&session, DM).unwrap();
    assert_eq!(entries.len(), 1);
    assert_eq!(
        (entries[0].state, entries[0].status, entries[0].driving),
        ("final", Some(SendStatus::Sent), false)
    );
    assert!(desk.outbox(&session, GROUP).unwrap().is_empty());
    assert!(
        !desk.claim(&session, &event).unwrap(),
        "nothing left to drive"
    );
    let sent: Value = serde_json::from_str(&seen.lock().unwrap().bodies[0]).unwrap();
    assert_eq!(
        sent,
        serde_json::json!({"eventId": event, "text": "synthetic message"})
    );
    desk.dismiss(&session, &event).unwrap();
    assert!(desk.outbox(&session, DM).unwrap().is_empty());
}

#[tokio::test(flavor = "multi_thread")]
async fn an_unconfirmed_send_is_retried_with_the_same_request() {
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(DM.to_string(), true)]);
    let event = desk
        .send(&session, DM, "synthetic message")
        .unwrap()
        .event_id;
    let post = format!("POST /v1/conversations/{DM}/messages ");
    let (endpoint, seen) = server(vec![
        route(
            &post,
            "503 Service Unavailable",
            br#"{"detail":"OVERLOADED"}"#.to_vec(),
        ),
        route(&post, "202 Accepted", answer("send_replay", &event)),
        route(
            &format!("GET /v1/conversations/{DM}/receipts/{event} "),
            "200 OK",
            sent_receipt(&event),
        ),
    ]);
    assert!(desk.claim(&session, &event).unwrap());
    desk.drive(&session, &endpoint, &event, |_| {}).await;
    assert_eq!(desk.outbox(&session, DM).unwrap()[0].state, "not_confirmed");

    assert!(desk.claim(&session, &event).unwrap(), "retry is allowed");
    desk.drive(&session, &endpoint, &event, |_| {}).await;
    let entry = &desk.outbox(&session, DM).unwrap()[0];
    assert_eq!(
        (entry.state, entry.status),
        ("final", Some(SendStatus::Sent))
    );
    let seen = seen.lock().unwrap();
    assert_eq!(seen.bodies[0], seen.bodies[1], "same eventId and text");
}

#[tokio::test(flavor = "multi_thread")]
async fn a_late_reply_after_sign_out_or_an_owner_change_is_dropped() {
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(DM.to_string(), true)]);
    let event = desk
        .send(&session, DM, "synthetic message")
        .unwrap()
        .event_id;
    let (post, received, resume) = paused(route(
        &format!("POST /v1/conversations/{DM}/messages "),
        "202 Accepted",
        answer("send_accepted", &event),
    ));
    let (endpoint, _) = server(vec![post]);
    assert!(desk.claim(&session, &event).unwrap());
    let driving = desk.drive(&session, &endpoint, &event, |_| {});
    let clearing = async {
        tokio::time::timeout(Duration::from_secs(10), received)
            .await
            .unwrap()
            .unwrap();
        desk.clear();
        resume.send(()).unwrap();
    };
    tokio::join!(driving, clearing);
    assert!(desk.outbox(&session, DM).unwrap().is_empty());
    assert_eq!(
        desk.send(&session, DM, "again").err(),
        Some(DeskError::NotAllowed),
        "sign-out took the discovery list too"
    );

    // Owner change: the other owner sees nothing of the first one.
    allow(&desk, &session, [(DM.to_string(), true)]);
    desk.send(&session, DM, "first owner's text").unwrap();
    session.switch(OTHER);
    assert!(desk.outbox(&session, DM).unwrap().is_empty());
    assert_eq!(
        desk.send(&session, DM, "x").err(),
        Some(DeskError::NotAllowed)
    );
    session.switch(OWNER);
    assert!(
        desk.outbox(&session, DM).unwrap().is_empty(),
        "switching back restores nothing"
    );
}

#[tokio::test(flavor = "multi_thread")]
async fn nothing_works_without_a_session() {
    let session = Session::new();
    *session.signed_in.lock().unwrap() = false;
    let desk = desk();
    let (endpoint, _) = server(vec![]);
    assert_eq!(
        desk.open(&session, &endpoint, DM).await.err(),
        Some(DeskError::NotSignedIn)
    );
    assert_eq!(
        desk.send(&session, DM, "x").err(),
        Some(DeskError::NotSignedIn)
    );
    assert_eq!(
        desk.outbox(&session, DM).err(),
        Some(DeskError::NotSignedIn)
    );
}

#[tokio::test(flavor = "multi_thread")]
async fn the_retry_limit_is_reported_instead_of_ending_silently() {
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(DM.to_string(), true)]);
    let event = desk
        .send(&session, DM, "synthetic message")
        .unwrap()
        .event_id;
    let post = format!("POST /v1/conversations/{DM}/messages ");
    let busy = || {
        route(
            &post,
            "503 Service Unavailable",
            br#"{"detail":"OVERLOADED"}"#.to_vec(),
        )
    };
    let (endpoint, seen) = server((0..5).map(|_| busy()).collect());
    for _ in 0..5 {
        assert!(desk.claim(&session, &event).unwrap());
        desk.drive(&session, &endpoint, &event, |_| {}).await;
    }
    assert_eq!(
        desk.claim(&session, &event).err(),
        Some(DeskError::Outbox(OutboxError::RetryLimit))
    );
    assert_eq!(seen.lock().unwrap().lines.len(), 5);
    assert_eq!(desk.outbox(&session, DM).unwrap()[0].state, "not_confirmed");
}

#[tokio::test(flavor = "multi_thread")]
async fn a_discovery_that_lost_a_race_with_sign_out_is_not_recorded() {
    let session = Session::new();
    let desk = desk();
    // Started before a clear (sign-out): refused even with a current lease.
    let started = desk.begin_discovery();
    desk.clear();
    assert!(!desk.allow(
        &session,
        &OWNER.to_string(),
        OWNER,
        started,
        [(DM.to_string(), true)]
    ));
    assert_eq!(
        desk.send(&session, DM, "x").err(),
        Some(DeskError::NotAllowed)
    );
    // Made under a lease that is no longer current (the account ended).
    session.switch(OTHER);
    assert!(!desk.allow(
        &session,
        &OWNER.to_string(),
        OWNER,
        desk.begin_discovery(),
        [(DM.to_string(), true)]
    ));
    session.switch(OWNER);
    assert_eq!(
        desk.send(&session, DM, "x").err(),
        Some(DeskError::NotAllowed),
        "nothing of the refused listing was kept"
    );
    assert!(allow(&desk, &session, [(DM.to_string(), true)]));
    assert!(desk.send(&session, DM, "x").is_ok());
}

#[tokio::test(flavor = "multi_thread")]
async fn a_resend_needs_the_conversation_to_be_listed_and_writable_now() {
    let session = Session::new();
    let desk = desk();
    allow(&desk, &session, [(DM.to_string(), true)]);
    let event = desk
        .send(&session, DM, "synthetic message")
        .unwrap()
        .event_id;
    let post = format!("POST /v1/conversations/{DM}/messages ");
    let (endpoint, seen) = server(vec![route(
        &post,
        "503 Service Unavailable",
        br#"{"detail":"OVERLOADED"}"#.to_vec(),
    )]);
    assert!(desk.claim(&session, &event).unwrap());
    desk.drive(&session, &endpoint, &event, |_| {}).await;
    assert_eq!(desk.outbox(&session, DM).unwrap()[0].state, "not_confirmed");

    // An older writable listing cannot overwrite the later read-only result.
    let older = desk.begin_discovery();
    assert!(allow(&desk, &session, [(DM.to_string(), false)]));
    assert!(!desk.allow(
        &session,
        &OWNER.to_string(),
        OWNER,
        older,
        [(DM.into(), true)]
    ));
    assert_eq!(
        desk.claim(&session, &event).err(),
        Some(DeskError::NotAllowed)
    );
    // Test both changes between the retry claim and the background POST.
    for updated in [vec![(DM.to_string(), false)], vec![]] {
        assert!(allow(&desk, &session, [(DM.to_string(), true)]));
        assert!(desk.claim(&session, &event).unwrap());
        assert!(allow(&desk, &session, updated));
        desk.drive(&session, &endpoint, &event, |_| {}).await;
        assert_eq!(
            desk.claim(&session, &event).err(),
            Some(DeskError::NotAllowed)
        );
    }
    assert_eq!(
        seen.lock().unwrap().lines.len(),
        1,
        "only the first POST left"
    );
    let entry = &desk.outbox(&session, DM).unwrap()[0];
    assert_eq!((entry.state, entry.driving), ("not_confirmed", false));
}

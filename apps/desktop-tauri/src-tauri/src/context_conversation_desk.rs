//! Feishu conversation timeline and text sending for the page (T25-ui).
//!
//! The desk binds the T25 core (`HistoryPager`, `Outbox`) to the verified
//! session:
//!
//! * Only conversations the last discovery of this owner listed can be
//!   opened, and only `text_send` ones can be written to. The WebView passes
//!   a conversation id and text, never an owner, a token or a state.
//! * One open timeline at a time. Every page is fetched under a session lease
//!   and applied only if the owner, the lease and the desk epoch are unchanged;
//!   a page of an earlier traversal never mixes into a newer one.
//! * Sends go through the outbox: the eventId and text are fixed before the
//!   first POST, retries resend the same request, and a reply for an entry the
//!   user dismissed or an owner who signed out is dropped.
//! * `clear` (sign-out, account end) drops the owner, the open timeline, the
//!   discovery list and every outbox entry; `close` drops only the timeline.
use std::collections::{HashMap, HashSet};
use std::sync::{Mutex, MutexGuard};
use std::time::Duration;

use serde::Serialize;

use crate::context_conversation::{
    fetch_history, get_receipt, post_text, AuthorKind, EntryState, HistoryError, HistoryItem,
    HistoryPager, ItemSource, MemoryOutboxStore, Outbox, OutboxEntry, OutboxError, PagerEvent,
    SendStatus, MAX_PAGE_SIZE, MAX_POSTS,
};
use crate::context_private_service::PrivateSession;
use crate::context_wire::ContextEndpoint;

/// Restarts followed automatically for one page request (a changed policy
/// revision or a consumed cursor); more than this is shown as an error.
const MAX_RESTARTS: usize = 2;
/// Receipt polls per drive; afterwards the entry stays "accepted" and the
/// user can check again.
const MAX_POLLS: u32 = 30;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case", tag = "error", content = "detail")]
pub enum DeskError {
    NotSignedIn,
    /// Not listed by this owner's last discovery, or not writable.
    NotAllowed,
    /// No open timeline for this conversation and generation.
    NotOpen,
    /// The account or the view changed while the request ran; nothing applied.
    Stale,
    InvalidInput,
    History(HistoryError),
    Outbox(OutboxError),
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct ItemDto {
    pub key: String,
    pub event_id: Option<String>,
    pub source: ItemSource,
    /// `None` for deleted messages and placeholders.
    pub text: Option<String>,
    pub created_at_ms: u64,
    pub deleted: bool,
    pub updated: bool,
    pub placeholder: bool,
    pub author_kind: AuthorKind,
    pub author_name: Option<String>,
    pub status: Option<SendStatus>,
}

impl ItemDto {
    fn from_item(item: &HistoryItem) -> Self {
        Self {
            key: item.key(),
            event_id: item.event_id.clone(),
            source: item.source,
            text: item.text.clone(),
            created_at_ms: item.created_at_ms,
            deleted: item.deleted,
            updated: item.updated,
            placeholder: item.placeholder,
            author_kind: item.author_kind,
            author_name: item.author_name.clone(),
            status: item.status,
        }
    }
}

/// The open timeline, newest first, as far as it is loaded.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TimelineDto {
    pub conversation_id: String,
    pub generation: u64,
    /// `HistoryMode::coverage()`; `None` before the first page arrived.
    pub coverage: Option<&'static str>,
    pub complete: bool,
    pub items: Vec<ItemDto>,
}

/// One outbox entry. `text` is the user's own unsent or sent text.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct EntryDto {
    pub event_id: String,
    pub conversation_id: String,
    pub text: String,
    /// `queued`, `posting`, `not_confirmed`, `accepted`, `final`, `conflict`,
    /// `rejected` or `blocked`.
    pub state: &'static str,
    /// The receipt status for `accepted` and `final`.
    pub status: Option<SendStatus>,
    /// A drive (POST or receipt polling) is running for it.
    pub driving: bool,
}

fn entry_dto(entry: &OutboxEntry, driving: bool) -> EntryDto {
    let (state, status) = match &entry.state {
        EntryState::Queued => ("queued", None),
        EntryState::Posting => ("posting", None),
        EntryState::NotConfirmed(_) => ("not_confirmed", None),
        EntryState::Accepted(r) => ("accepted", Some(r.status)),
        EntryState::Final(r) => ("final", Some(r.status)),
        EntryState::Conflict => ("conflict", None),
        EntryState::Rejected(_) => ("rejected", None),
        EntryState::Blocked(_) => ("blocked", None),
    };
    EntryDto {
        event_id: entry.event_id.clone(),
        conversation_id: entry.conversation_id.clone(),
        text: entry.text.as_str().to_string(),
        state,
        status,
        driving,
    }
}

struct Inner {
    owner: Option<String>,
    /// Conversation id -> writable, from this owner's last discovery.
    allowed: HashMap<String, bool>,
    pager: Option<HistoryPager>,
    /// Identifies the open traversal: advanced by every open, close, restart
    /// and reset, so a page requested for an earlier one is never applied.
    view: u64,
    outbox: Outbox<MemoryOutboxStore>,
    driving: HashSet<String>,
    /// Advanced by every clear and owner change.
    epoch: u64,
    discovery: u64,
}

impl Inner {
    /// Bind to `owner`; a different owner starts from nothing.
    fn bind(&mut self, owner: &str) {
        if self.owner.as_deref() == Some(owner) {
            return;
        }
        self.reset();
        self.owner = Some(owner.to_string());
    }

    fn reset(&mut self) {
        self.owner = None;
        self.allowed.clear();
        self.pager = None;
        self.view += 1;
        self.outbox.retain_owner(None);
        self.driving.clear();
        self.epoch += 1;
        self.discovery += 1;
    }

    fn timeline(&self) -> Option<TimelineDto> {
        let pager = self.pager.as_ref()?;
        Some(TimelineDto {
            conversation_id: pager.conversation().to_string(),
            generation: self.view,
            coverage: pager.mode().map(|m| m.coverage()),
            complete: pager.complete(),
            items: pager.items().iter().map(ItemDto::from_item).collect(),
        })
    }
}

pub struct ConversationDesk {
    inner: Mutex<Inner>,
    poll_delay: fn(u32) -> Duration,
}

impl Default for ConversationDesk {
    fn default() -> Self {
        Self::new(|attempt| Duration::from_secs(u64::from(attempt.min(4)) * 2 + 1))
    }
}

impl ConversationDesk {
    /// `poll_delay(n)` is the wait before the n-th receipt poll (from 0).
    pub fn new(poll_delay: fn(u32) -> Duration) -> Self {
        Self {
            inner: Mutex::new(Inner {
                owner: None,
                allowed: HashMap::new(),
                pager: None,
                view: 0,
                outbox: Outbox::new(MemoryOutboxStore::default()),
                driving: HashSet::new(),
                epoch: 0,
                discovery: 0,
            }),
            poll_delay,
        }
    }

    fn lock(&self) -> MutexGuard<'_, Inner> {
        self.inner.lock().unwrap_or_else(|p| p.into_inner())
    }

    /// Sign-out or account end: nothing of the owner stays.
    pub fn clear(&self) {
        self.lock().reset();
    }

    /// The timeline is no longer shown; the outbox stays.
    pub fn close(&self) {
        let mut inner = self.lock();
        inner.pager = None;
        inner.view += 1;
    }

    /// Only the newest refresh can publish, even if earlier responses arrive
    /// later. Refreshing alone does not invalidate in-flight sends or pages.
    pub fn begin_discovery(&self) -> u64 {
        let mut inner = self.lock();
        inner.discovery += 1;
        inner.discovery
    }

    /// The account holds its slot lock through the lease check and publication.
    pub fn allow<P: PrivateSession>(
        &self,
        session: &P,
        lease: &P::Lease,
        owner: &str,
        ticket: u64,
        conversations: impl IntoIterator<Item = (String, bool)>,
    ) -> bool {
        let mut inner = self.lock();
        if inner.discovery != ticket || !session.still_current(lease) {
            return false;
        }
        inner.bind(owner);
        inner.allowed = conversations.into_iter().collect();
        // A conversation no longer listed is closed.
        if inner
            .pager
            .as_ref()
            .is_some_and(|p| !inner.allowed.contains_key(p.conversation()))
        {
            inner.pager = None;
            inner.view += 1;
        }
        true
    }

    fn owner_of<P: PrivateSession>(
        &self,
        session: &P,
    ) -> Result<(P::Lease, String, zeroize::Zeroizing<String>), DeskError> {
        session.current().map_err(|_| DeskError::NotSignedIn)
    }

    /// Open `conversation` from its newest message.
    pub async fn open<P: PrivateSession>(
        &self,
        session: &P,
        endpoint: &ContextEndpoint,
        conversation: &str,
    ) -> Result<TimelineDto, DeskError> {
        let (lease, owner, _) = self.owner_of(session)?;
        let generation = {
            let mut inner = self.lock();
            if !session.still_current(&lease) {
                return Err(DeskError::Stale);
            }
            inner.bind(&owner);
            if !inner.allowed.contains_key(conversation) {
                return Err(DeskError::NotAllowed);
            }
            inner.pager = Some(HistoryPager::new(conversation));
            inner.view += 1;
            inner.view
        };
        self.load(session, endpoint, conversation, generation).await
    }

    /// Load the next (older) page of the open timeline.
    pub async fn more<P: PrivateSession>(
        &self,
        session: &P,
        endpoint: &ContextEndpoint,
        conversation: &str,
        generation: u64,
    ) -> Result<TimelineDto, DeskError> {
        self.load(session, endpoint, conversation, generation).await
    }

    async fn load<P: PrivateSession>(
        &self,
        session: &P,
        endpoint: &ContextEndpoint,
        conversation: &str,
        generation: u64,
    ) -> Result<TimelineDto, DeskError> {
        let mut restarts = 0;
        let mut view = generation;
        loop {
            let (lease, owner, token) = self.owner_of(session)?;
            let (request, epoch) = {
                let mut inner = self.lock();
                if inner.owner.as_deref() != Some(owner.as_str()) {
                    return Err(DeskError::Stale);
                }
                if inner.view != view {
                    return Err(DeskError::NotOpen);
                }
                let epoch = inner.epoch;
                let Some(pager) = inner
                    .pager
                    .as_mut()
                    .filter(|p| p.conversation() == conversation)
                else {
                    return Err(DeskError::NotOpen);
                };
                match pager.next_request() {
                    Some(request) => (request, epoch),
                    // Complete, or another load is in flight.
                    None => return inner.timeline().ok_or(DeskError::NotOpen),
                }
            };
            let result = fetch_history(
                endpoint,
                &token,
                conversation,
                request.cursor.as_deref(),
                MAX_PAGE_SIZE,
            )
            .await;
            let mut inner = self.lock();
            let same = inner.epoch == epoch
                && inner.owner.as_deref() == Some(owner.as_str())
                && session.still_current(&lease);
            if inner.view != view {
                return Err(DeskError::Stale);
            }
            let Some(pager) = inner
                .pager
                .as_mut()
                .filter(|p| p.conversation() == conversation)
            else {
                return Err(DeskError::Stale);
            };
            if !same {
                // Nothing of this reply is shown; the request is over.
                let _ = pager.apply(&request, Err(HistoryError::Network));
                return Err(DeskError::Stale);
            }
            match pager.apply(&request, result) {
                PagerEvent::Appended(_) => return inner.timeline().ok_or(DeskError::NotOpen),
                PagerEvent::Restarted if restarts < MAX_RESTARTS => {
                    restarts += 1;
                    inner.view += 1;
                    view = inner.view;
                }
                PagerEvent::Restarted => {
                    inner.view += 1;
                    return Err(DeskError::History(HistoryError::Restart));
                }
                PagerEvent::Stale => return Err(DeskError::Stale),
                PagerEvent::Failed(error) => {
                    // The request is over: the same page may be asked again.
                    return Err(DeskError::History(error));
                }
            }
        }
    }

    /// Queue `text` for `conversation`. The caller then drives the entry.
    pub fn send<P: PrivateSession>(
        &self,
        session: &P,
        conversation: &str,
        text: &str,
    ) -> Result<EntryDto, DeskError> {
        let (lease, owner, _) = self.owner_of(session)?;
        let mut inner = self.lock();
        if !session.still_current(&lease) {
            return Err(DeskError::Stale);
        }
        inner.bind(&owner);
        if inner.allowed.get(conversation) != Some(&true) {
            return Err(DeskError::NotAllowed);
        }
        let event = inner
            .outbox
            .enqueue(&owner, conversation, text)
            .map_err(DeskError::Outbox)?;
        let entry = inner.outbox.entry(&owner, &event).ok_or(DeskError::Stale)?;
        Ok(entry_dto(entry, false))
    }

    /// Claim the drive of `event`; false when one already runs or nothing can
    /// be done for it now.
    pub fn claim<P: PrivateSession>(&self, session: &P, event: &str) -> Result<bool, DeskError> {
        let (_, owner, _) = self.owner_of(session)?;
        let mut inner = self.lock();
        if inner.owner.as_deref() != Some(owner.as_str()) {
            return Err(DeskError::Stale);
        }
        let entry = inner
            .outbox
            .entry(&owner, event)
            .ok_or(DeskError::Outbox(OutboxError::NotFound))?;
        let posts = matches!(
            entry.state,
            EntryState::Queued | EntryState::NotConfirmed(_) | EntryState::Blocked(_)
        );
        // A (re)send needs the conversation to be listed and writable now.
        if posts && inner.allowed.get(&entry.conversation_id) != Some(&true) {
            return Err(DeskError::NotAllowed);
        }
        if posts && entry.posts >= MAX_POSTS {
            return Err(DeskError::Outbox(OutboxError::RetryLimit));
        }
        let drivable = posts || matches!(entry.state, EntryState::Accepted(_));
        Ok(drivable && inner.driving.insert(event.to_string()))
    }

    /// POST (when allowed) and poll the receipt until it is final, the polls
    /// run out, or the owner changes. `notify` runs after every change. The
    /// caller claimed the drive first.
    pub async fn drive<P: PrivateSession>(
        &self,
        session: &P,
        endpoint: &ContextEndpoint,
        event: &str,
        notify: impl Fn(&str),
    ) {
        let result = self.drive_inner(session, endpoint, event, &notify).await;
        self.lock().driving.remove(event);
        if result.is_some() {
            notify(event);
        }
    }

    async fn drive_inner<P: PrivateSession>(
        &self,
        session: &P,
        endpoint: &ContextEndpoint,
        event: &str,
        notify: &impl Fn(&str),
    ) -> Option<()> {
        let (lease, owner, token) = session.current().ok()?;
        let epoch = {
            let inner = self.lock();
            (inner.owner.as_deref() == Some(owner.as_str())).then_some(inner.epoch)?
        };
        let current = |inner: &Inner| {
            inner.epoch == epoch
                && inner.owner.as_deref() == Some(owner.as_str())
                && session.still_current(&lease)
        };
        // Notify the claim before rechecking permissions. No callback or await
        // separates the POST decision from dispatch.
        notify(event);
        let request = {
            let mut inner = self.lock();
            if !current(&inner) {
                return None;
            }
            let entry = inner.outbox.entry(&owner, event)?;
            let posting = matches!(
                entry.state,
                EntryState::Queued | EntryState::NotConfirmed(_) | EntryState::Blocked(_)
            );
            // Checked again where the POST is committed: the list may have
            // changed since the claim.
            if posting && inner.allowed.get(&entry.conversation_id) != Some(&true) {
                return Some(());
            }
            if posting {
                // Saved as Posting before the request leaves.
                Some(inner.outbox.begin_post(&owner, event).ok()?)
            } else {
                None
            }
        };
        if let Some(request) = request {
            let reply = post_text(endpoint, &token, &request).await;
            let mut inner = self.lock();
            if !current(&inner) {
                return None;
            }
            // A failed save is reported by the core; memory follows the reply.
            let _ = inner.outbox.finish_post(&owner, event, reply);
            drop(inner);
            notify(event);
        }
        for attempt in 0..MAX_POLLS {
            let conversation = {
                let inner = self.lock();
                if !current(&inner) {
                    return None;
                }
                match inner.outbox.poll_target(&owner, event) {
                    Some(conversation) => conversation,
                    None => return Some(()),
                }
            };
            tokio::time::sleep((self.poll_delay)(attempt)).await;
            if !current(&self.lock()) {
                return None;
            }
            let reply = get_receipt(endpoint, &token, &conversation, event).await;
            let mut inner = self.lock();
            if !current(&inner) {
                return None;
            }
            if let Ok(crate::context_conversation::Applied::Updated) =
                inner.outbox.finish_poll(&owner, event, reply)
            {
                drop(inner);
                notify(event);
            }
        }
        Some(())
    }

    /// The outbox entries of `conversation` for the current owner.
    pub fn outbox<P: PrivateSession>(
        &self,
        session: &P,
        conversation: &str,
    ) -> Result<Vec<EntryDto>, DeskError> {
        let (_, owner, _) = self.owner_of(session)?;
        let inner = self.lock();
        if inner.owner.as_deref() != Some(owner.as_str()) {
            return Ok(Vec::new());
        }
        Ok(inner
            .outbox
            .entries(&owner, conversation)
            .into_iter()
            .map(|e| entry_dto(e, inner.driving.contains(&e.event_id)))
            .collect())
    }

    /// Remove an entry from the list; never while it is being driven.
    pub fn dismiss<P: PrivateSession>(&self, session: &P, event: &str) -> Result<(), DeskError> {
        let (_, owner, _) = self.owner_of(session)?;
        let mut inner = self.lock();
        if inner.owner.as_deref() != Some(owner.as_str()) {
            return Err(DeskError::Stale);
        }
        if inner.driving.contains(event) {
            return Err(DeskError::Outbox(OutboxError::NotAllowed));
        }
        inner
            .outbox
            .dismiss(&owner, event)
            .map_err(DeskError::Outbox)
    }
}

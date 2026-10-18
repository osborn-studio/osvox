//! Context submission ownership core. No HTTP, credential, persistence or UI adapter yet.
//! A future adapter must persist the reservation before performing a POST.
use crate::context_wire::VerifiedReceipt;
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicBool, Ordering};

#[derive(Clone, PartialEq, Eq)]
pub struct ProjectSnapshot {
    id: String,
    repository: String,
}

fn identifier(value: &str, max: usize) -> bool {
    !value.is_empty()
        && value.len() <= max
        && value
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || c == b'_' || c == b'-')
}

impl ProjectSnapshot {
    pub fn new(id: String, repository: String) -> Result<Self, DeliveryError> {
        let parts: Vec<_> = repository.split('/').collect();
        let valid_segment = |s: &str| {
            s.as_bytes().first().is_some_and(u8::is_ascii_alphanumeric)
                && s.bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b"_.-".contains(&c))
        };
        if !identifier(&id, 80)
            || repository.len() > 200
            || parts.len() != 2
            || !parts.iter().all(|s| valid_segment(s))
        {
            return Err(DeliveryError::InvalidInput);
        }
        Ok(Self { id, repository })
    }
    pub fn id(&self) -> &str {
        &self.id
    }
    pub fn repository(&self) -> &str {
        &self.repository
    }
}

// Do not derive Debug/Serialize: raw text and owner identifiers stay out of logs/WebView.
#[derive(Clone, PartialEq, Eq)]
pub struct BackupPayload {
    event_id: String,
    target_id: String,
    text: String,
    project: Option<ProjectSnapshot>,
}

impl BackupPayload {
    pub fn new(
        event_id: String,
        target_id: String,
        text: String,
        project: Option<ProjectSnapshot>,
    ) -> Result<Self, DeliveryError> {
        if !identifier(&event_id, 128)
            || target_id.is_empty()
            || target_id.len() > 80
            || text.trim().is_empty()
            || text.len() > 8192
        {
            return Err(DeliveryError::InvalidInput);
        }
        Ok(Self {
            event_id,
            target_id,
            text,
            project,
        })
    }
    pub fn event_id(&self) -> &str {
        &self.event_id
    }
    pub fn target_id(&self) -> &str {
        &self.target_id
    }
    pub fn text(&self) -> &str {
        &self.text
    }
    pub fn project(&self) -> Option<&ProjectSnapshot> {
        self.project.as_ref()
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeliveryState {
    /// Locally reserved; no matching server receipt has been observed.
    Unconfirmed,
    /// Server accepted the event but cannot confirm delivery outcome.
    ServerUnknown,
    Pending,
    Sending,
    Delivered,
    Blocked,
    Rejected,
    Conflict,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeliveryError {
    InvalidInput,
    NoOwner,
    AlreadyReserved,
    Conflict,
    Capacity,
    StaleLease,
    InvalidReceipt,
    /// A well-formed delayed observation cannot replace a terminal outcome.
    StaleReceipt,
}

// No actor ID from a mutation body: this key must come from a trusted Rust auth owner,
// binding canonical endpoint, authenticated account, target and credential scope.
struct OwnedRecord {
    payload: BackupPayload,
    state: DeliveryState,
}

pub struct SubmissionLease {
    dispatched: AtomicBool,
    generation: u64,
    owner: String,
    payload: BackupPayload,
}
impl SubmissionLease {
    pub(crate) fn mark_dispatched(&self) -> bool {
        self.dispatched
            .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
            .is_ok()
    }
    pub fn payload(&self) -> &BackupPayload {
        &self.payload
    }
}
pub struct ReceiptLease {
    generation: u64,
    owner: String,
    payload: BackupPayload,
}
impl ReceiptLease {
    pub fn event_id(&self) -> &str {
        self.payload.event_id()
    }
    pub fn payload(&self) -> &BackupPayload {
        &self.payload
    }
}

pub struct ContextDeliveryOwner {
    owner: Option<String>,
    generation: u64,
    records: BTreeMap<(String, String), OwnedRecord>,
    capacity: usize,
}
impl ContextDeliveryOwner {
    pub fn new(capacity: usize) -> Self {
        Self {
            owner: None,
            generation: 0,
            records: BTreeMap::new(),
            capacity: capacity.min(5000),
        }
    }
    pub fn set_authenticated_scope(&mut self, scope: Option<String>) -> Result<(), DeliveryError> {
        if scope
            .as_ref()
            .is_some_and(|s| s.is_empty() || s.len() > 1024)
        {
            return Err(DeliveryError::InvalidInput);
        }
        // Even A->B->A invalidates leases issued before logout/refresh.
        self.generation = self
            .generation
            .checked_add(1)
            .ok_or(DeliveryError::Capacity)?;
        self.owner = scope;
        Ok(())
    }
    pub fn reserve_submission(
        &mut self,
        payload: BackupPayload,
    ) -> Result<SubmissionLease, DeliveryError> {
        let owner = self.owner.clone().ok_or(DeliveryError::NoOwner)?;
        let key = (owner.clone(), payload.event_id.clone());
        if let Some(record) = self.records.get(&key) {
            return Err(if record.payload == payload {
                DeliveryError::AlreadyReserved
            } else {
                DeliveryError::Conflict
            });
        }
        if self.records.len() >= self.capacity {
            return Err(DeliveryError::Capacity);
        }
        // Unknown BEFORE dispatch. Timeout, dropped response or process exit must not cause a second POST.
        self.records.insert(
            key,
            OwnedRecord {
                payload: payload.clone(),
                state: DeliveryState::Unconfirmed,
            },
        );
        Ok(SubmissionLease {
            dispatched: AtomicBool::new(false),
            generation: self.generation,
            owner,
            payload,
        })
    }
    fn check_owner(&self, owner: &str, generation: u64) -> Result<(), DeliveryError> {
        if self.owner.as_deref() != Some(owner) || self.generation != generation {
            Err(DeliveryError::StaleLease)
        } else {
            Ok(())
        }
    }
    pub(crate) fn validate_submission_lease(
        &self,
        lease: &SubmissionLease,
    ) -> Result<(), DeliveryError> {
        self.check_owner(&lease.owner, lease.generation)?;
        if self
            .records
            .get(&(lease.owner.clone(), lease.payload.event_id.clone()))
            .is_some_and(|record| record.payload == lease.payload)
        {
            Ok(())
        } else {
            Err(DeliveryError::InvalidReceipt)
        }
    }
    pub(crate) fn validate_readback_lease(
        &self,
        lease: &ReceiptLease,
    ) -> Result<(), DeliveryError> {
        self.check_owner(&lease.owner, lease.generation)?;
        if self
            .records
            .get(&(lease.owner.clone(), lease.payload.event_id.clone()))
            .is_some_and(|record| record.payload == lease.payload)
        {
            Ok(())
        } else {
            Err(DeliveryError::InvalidReceipt)
        }
    }
    /// 202 means accepted by the backup service, not delivered to Feishu.
    pub fn apply_acceptance(
        &mut self,
        lease: SubmissionLease,
        receipt: VerifiedReceipt,
    ) -> Result<(), DeliveryError> {
        self.check_owner(&lease.owner, lease.generation)?;
        if !receipt.matches(&lease.payload) {
            return Err(DeliveryError::InvalidReceipt);
        }
        let record = self
            .records
            .get_mut(&(lease.owner, lease.payload.event_id.clone()))
            .ok_or(DeliveryError::InvalidReceipt)?;
        if record.payload != lease.payload {
            return Err(DeliveryError::Conflict);
        }
        if record.state == DeliveryState::Unconfirmed {
            record.state = receipt.state();
        }
        Ok(())
    }
    /// Readback capability is distinct from submission; it never authorizes another POST.
    pub fn reserve_readback(&self, event_id: &str) -> Result<ReceiptLease, DeliveryError> {
        let owner = self.owner.clone().ok_or(DeliveryError::NoOwner)?;
        if !self
            .records
            .contains_key(&(owner.clone(), event_id.to_string()))
        {
            return Err(DeliveryError::InvalidReceipt);
        }
        Ok(ReceiptLease {
            generation: self.generation,
            owner: owner.clone(),
            payload: self.records[&(owner.clone(), event_id.to_string())]
                .payload
                .clone(),
        })
    }
    pub fn apply_readback(
        &mut self,
        lease: ReceiptLease,
        receipt: VerifiedReceipt,
    ) -> Result<(), DeliveryError> {
        self.check_owner(&lease.owner, lease.generation)?;
        if !receipt.matches(&lease.payload) {
            return Err(DeliveryError::InvalidReceipt);
        }
        let record = self
            .records
            .get_mut(&(lease.owner, lease.payload.event_id.clone()))
            .ok_or(DeliveryError::InvalidReceipt)?;
        if record.payload != lease.payload {
            return Err(DeliveryError::InvalidReceipt);
        }
        let state = receipt.state();
        // Delayed polls cannot regress a terminal result.
        if matches!(
            record.state,
            DeliveryState::Delivered
                | DeliveryState::Conflict
                | DeliveryState::Rejected
                | DeliveryState::Blocked
        ) && record.state != state
        {
            return Err(DeliveryError::StaleReceipt);
        }
        record.state = state;
        Ok(())
    }
    pub fn state(&self, event_id: &str) -> Option<DeliveryState> {
        self.owner
            .as_ref()
            .and_then(|owner| self.records.get(&(owner.clone(), event_id.to_string())))
            .map(|r| r.state)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn payload(id: &str, text: &str) -> BackupPayload {
        BackupPayload::new(id.into(), "team".into(), text.into(), None).unwrap()
    }
    fn receipt(event: &str, state: DeliveryState) -> VerifiedReceipt {
        let status = match state {
            DeliveryState::Pending => "pending",
            DeliveryState::Sending => "sending",
            DeliveryState::Delivered => "delivered",
            DeliveryState::ServerUnknown => "unknown",
            DeliveryState::Blocked => "blocked",
            DeliveryState::Rejected => "rejected",
            _ => panic!("not a server receipt state"),
        };
        let bytes = serde_json::to_vec(&serde_json::json!({"eventId":event,"status":status,"messageId":if state == DeliveryState::Delivered { Some("om_test") } else { None }})).unwrap();
        crate::context_wire::decode_receipt(&bytes, &payload(event, "hello")).unwrap()
    }
    fn owner() -> ContextDeliveryOwner {
        let mut o = ContextDeliveryOwner::new(4);
        o.set_authenticated_scope(Some("account-A".into())).unwrap();
        o
    }
    #[test]
    fn text_preflight_uses_utf8_byte_boundaries() {
        for text in ["x".repeat(8192), format!("{}xx", "语".repeat(2730))] {
            assert_eq!(text.len(), 8192);
            assert!(BackupPayload::new("byte-boundary".into(), "team".into(), text, None).is_ok());
        }
        for text in ["x".repeat(8193), "语".repeat(2731), "😀".repeat(2049)] {
            assert!(matches!(
                BackupPayload::new("over-boundary".into(), "team".into(), text, None),
                Err(DeliveryError::InvalidInput)
            ));
        }
    }
    #[test]
    fn ambiguous_submission_cannot_be_reposted() {
        let mut o = owner();
        let _lease = o.reserve_submission(payload("event-1", "hello")).unwrap();
        assert_eq!(o.state("event-1"), Some(DeliveryState::Unconfirmed));
        assert!(matches!(
            o.reserve_submission(payload("event-1", "hello")),
            Err(DeliveryError::AlreadyReserved)
        ));
    }
    #[test]
    fn event_id_cannot_change_content() {
        let mut o = owner();
        o.reserve_submission(payload("event-1", "hello")).unwrap();
        assert!(matches!(
            o.reserve_submission(payload("event-1", "different")),
            Err(DeliveryError::Conflict)
        ));
    }
    #[test]
    fn accepted_is_not_delivered() {
        let mut o = owner();
        let l = o.reserve_submission(payload("event-1", "hello")).unwrap();
        o.apply_acceptance(l, receipt("event-1", DeliveryState::Pending))
            .unwrap();
        assert_eq!(o.state("event-1"), Some(DeliveryState::Pending));
    }
    #[test]
    fn late_acceptance_cannot_regress_delivered_readback() {
        let mut o = owner();
        let post = o.reserve_submission(payload("event-1", "hello")).unwrap();
        let poll = o.reserve_readback("event-1").unwrap();
        o.apply_readback(poll, receipt("event-1", DeliveryState::Delivered))
            .unwrap();
        o.apply_acceptance(post, receipt("event-1", DeliveryState::Pending))
            .unwrap();
        assert_eq!(o.state("event-1"), Some(DeliveryState::Delivered));
    }
    #[test]
    fn server_unknown_is_readable_and_late_acceptance_does_not_reset_it() {
        let mut o = owner();
        let post = o.reserve_submission(payload("event-1", "hello")).unwrap();
        assert_eq!(o.state("event-1"), Some(DeliveryState::Unconfirmed));
        let poll = o.reserve_readback("event-1").unwrap();
        o.apply_readback(poll, receipt("event-1", DeliveryState::ServerUnknown))
            .unwrap();
        o.apply_acceptance(post, receipt("event-1", DeliveryState::Pending))
            .unwrap();
        assert_eq!(o.state("event-1"), Some(DeliveryState::ServerUnknown));
        assert!(matches!(
            o.reserve_submission(payload("event-1", "hello")),
            Err(DeliveryError::AlreadyReserved)
        ));
    }
    #[test]
    fn blocked_never_regresses_on_late_pending_sending_or_unknown() {
        for late in [
            DeliveryState::Pending,
            DeliveryState::Sending,
            DeliveryState::ServerUnknown,
        ] {
            let mut o = owner();
            let post = o.reserve_submission(payload("event-1", "hello")).unwrap();
            let first = o.reserve_readback("event-1").unwrap();
            let stale = o.reserve_readback("event-1").unwrap();
            o.apply_readback(first, receipt("event-1", DeliveryState::Blocked))
                .unwrap();
            assert_eq!(
                o.apply_readback(stale, receipt("event-1", late)),
                Err(DeliveryError::StaleReceipt)
            );
            o.apply_acceptance(post, receipt("event-1", DeliveryState::Pending))
                .unwrap();
            assert_eq!(o.state("event-1"), Some(DeliveryState::Blocked));
        }
    }
    #[test]
    fn every_terminal_state_rejects_late_nonterminal_observations() {
        for terminal in [
            DeliveryState::Delivered,
            DeliveryState::Rejected,
            DeliveryState::Blocked,
        ] {
            for late in [
                DeliveryState::Pending,
                DeliveryState::Sending,
                DeliveryState::ServerUnknown,
            ] {
                let mut o = owner();
                o.reserve_submission(payload("event-1", "hello")).unwrap();
                let first = o.reserve_readback("event-1").unwrap();
                let stale = o.reserve_readback("event-1").unwrap();
                o.apply_readback(first, receipt("event-1", terminal))
                    .unwrap();
                assert_eq!(
                    o.apply_readback(stale, receipt("event-1", late)),
                    Err(DeliveryError::StaleReceipt)
                );
                assert_eq!(o.state("event-1"), Some(terminal));
            }
        }
    }
    #[test]
    fn unordered_nonterminal_receipts_do_not_claim_monotonic_progress() {
        let mut o = owner();
        o.reserve_submission(payload("event-1", "hello")).unwrap();
        for state in [
            DeliveryState::Sending,
            DeliveryState::Pending,
            DeliveryState::ServerUnknown,
            DeliveryState::Pending,
        ] {
            let lease = o.reserve_readback("event-1").unwrap();
            o.apply_readback(lease, receipt("event-1", state)).unwrap();
            assert_eq!(o.state("event-1"), Some(state));
        }
    }
    #[test]
    fn receipts_are_bound_to_full_frozen_payload_not_only_event_id() {
        for other in [
            BackupPayload::new(
                "event-1".into(),
                "other-target".into(),
                "hello".into(),
                None,
            )
            .unwrap(),
            payload("event-1", "changed text"),
            BackupPayload::new(
                "event-1".into(),
                "team".into(),
                "hello".into(),
                Some(ProjectSnapshot::new("other".into(), "studio/repo".into()).unwrap()),
            )
            .unwrap(),
        ] {
            let attribution = other.project().map(|p| serde_json::json!({"version":1,"projectId":p.id(),"repositoryId":p.repository()}));
            let bytes = serde_json::to_vec(&serde_json::json!({"eventId":"event-1","status":"pending","attribution":attribution})).unwrap();
            let mut o = owner();
            let post = o.reserve_submission(payload("event-1", "hello")).unwrap();
            let poll = o.reserve_readback("event-1").unwrap();
            let wrong = crate::context_wire::decode_receipt(&bytes, &other).unwrap();
            assert_eq!(
                o.apply_acceptance(post, wrong),
                Err(DeliveryError::InvalidReceipt)
            );
            let wrong = crate::context_wire::decode_receipt(&bytes, &other).unwrap();
            assert_eq!(
                o.apply_readback(poll, wrong),
                Err(DeliveryError::InvalidReceipt)
            );
            assert_eq!(o.state("event-1"), Some(DeliveryState::Unconfirmed));
        }
    }
    #[test]
    fn account_switch_rejects_old_post_response() {
        let mut o = owner();
        let l = o.reserve_submission(payload("event-1", "hello")).unwrap();
        o.set_authenticated_scope(Some("account-B".into())).unwrap();
        assert_eq!(
            o.apply_acceptance(l, receipt("event-1", DeliveryState::Pending)),
            Err(DeliveryError::StaleLease)
        );
        assert_eq!(o.state("event-1"), None);
    }
    #[test]
    fn returning_to_same_account_still_rejects_old_poll() {
        let mut o = owner();
        o.reserve_submission(payload("event-1", "hello")).unwrap();
        let l = o.reserve_readback("event-1").unwrap();
        o.set_authenticated_scope(None).unwrap();
        o.set_authenticated_scope(Some("account-A".into())).unwrap();
        assert_eq!(
            o.apply_readback(l, receipt("event-1", DeliveryState::Delivered)),
            Err(DeliveryError::StaleLease)
        );
    }
    #[test]
    fn delivered_never_regresses_on_delayed_pending_poll() {
        let mut o = owner();
        o.reserve_submission(payload("event-1", "hello")).unwrap();
        let first = o.reserve_readback("event-1").unwrap();
        let stale = o.reserve_readback("event-1").unwrap();
        o.apply_readback(first, receipt("event-1", DeliveryState::Delivered))
            .unwrap();
        assert_eq!(
            o.apply_readback(stale, receipt("event-1", DeliveryState::Pending)),
            Err(DeliveryError::StaleReceipt)
        );
    }
    #[test]
    fn readback_mismatched_event_does_not_mutate_state() {
        let mut o = owner();
        o.reserve_submission(payload("event-1", "hello")).unwrap();
        let l = o.reserve_readback("event-1").unwrap();
        assert_eq!(
            o.apply_readback(l, receipt("event-2", DeliveryState::Delivered)),
            Err(DeliveryError::InvalidReceipt)
        );
        assert_eq!(o.state("event-1"), Some(DeliveryState::Unconfirmed));
    }
    #[test]
    fn snapshot_frozen_in_lease_and_payload_change_conflicts() {
        let mut o = owner();
        let original = ProjectSnapshot::new("project-1".into(), "studio/repo".into()).unwrap();
        let p = BackupPayload::new(
            "event-1".into(),
            "team".into(),
            "hello".into(),
            Some(original.clone()),
        )
        .unwrap();
        let l = o.reserve_submission(p).unwrap();
        assert!(l.payload().project() == Some(&original));
        let changed =
            BackupPayload::new("event-1".into(), "team".into(), "hello".into(), None).unwrap();
        assert!(matches!(
            o.reserve_submission(changed),
            Err(DeliveryError::Conflict)
        ));
    }
    #[test]
    fn bounded_queue_and_utf8_text_reject_overflow() {
        let mut o = ContextDeliveryOwner::new(0);
        o.set_authenticated_scope(Some("A".into())).unwrap();
        assert!(matches!(
            o.reserve_submission(payload("e", "hello")),
            Err(DeliveryError::Capacity)
        ));
        assert!(BackupPayload::new("e".into(), "team".into(), "中".repeat(3000), None).is_err());
    }
    #[test]
    fn absent_account_invalid_id_and_repository_fail_closed() {
        assert!(matches!(
            ContextDeliveryOwner::new(4).reserve_submission(payload("e", "hello")),
            Err(DeliveryError::NoOwner)
        ));
        assert!(
            BackupPayload::new("../event".into(), "team".into(), "hello".into(), None).is_err()
        );
        assert!(ProjectSnapshot::new("p".into(), "../repo".into()).is_err());
    }
}

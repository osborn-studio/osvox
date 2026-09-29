# Phase 5 — authorized conversation reading

Continue from `aa8190c` in the existing SSD worktree using finite local osstack Loop
Engineering and tool-less Claude Opus 5.5 review. No deployment or real tenant calls.

Implement service GET `/v1/conversations/{id}/messages`: canonical Feishu identity,
issued conversation ownership, current membership and deny policy on every request,
including pagination. DM uses only the atomically persisted principal-scoped binding.
Without a DM binding, return own service submissions without calling message history.
Unshared groups return only this principal's original Vox submissions, never upstream
body, root, quote or thread content. Shared group reads require an active audited Vox
policy; conservatively return messages created on/after its effective time, checking
each item locally as well as API parameters. An edited/replied-to old message does
not acquire new authorization. Policy revocation or replacement invalidates cursors
and in-flight results. This policy is independent of Feishu history visibility.

Use bounded context-owned paging state, scoped to identity/org/conversation/query and
full authorization revision, with expiry. Raw upstream tokens are never authorization.
Recheck canonical identity and policy after upstream calls before returning any body.
Use existing shared client/token/rate/response/deadline controls. Strictly parse one
history page (max 50), validate chat/IDs/timestamps/flags; unsupported rich/forwarded/
nested content becomes an inert placeholder, not an opportunity to expand unchecked
objects. No thread expansion endpoint is introduced in this text-only phase.

Native memory-only timeline has strict production AccountClient parsing and own
transport. Merge by stable message/event identifiers, preserve authoritative edit and
withdrawal state over original send text, page older messages without relying on time
uniqueness, and reread the latest page every five seconds only for the selected visible
window. Hidden/closed windows stop polling and clear memory; account/origin/selection/
generation changes reject late results. Clear stale body after authorization failure.
Surface own-only versus shared-policy reading and the older-message consistency limit.
No HistoryRecord, generic sync, backup, Agent or implicit polish/voice path.

Tests must include real production fake-effect request paths: cross-user DM, forged and
stale cursors, expiry, policy/membership changes during requests, leave/rejoin example,
old roots/quotes, same-millisecond pages, concurrent insertion, edits/deletions, malformed
upstream data, no-store, account/origin/selection changes, overlapping/late responses,
hidden-window cancellation, send/read dedup and no persistence of upstream content.
Capture red/green evidence; include permanent tests and verifier scripts in the repo.
Run full Python, affected native harnesses, normal host Swift build, lint and independent
Claude audit. Known baseline README assertion remains unchanged; CLT lacks XCTest.
Record actual GUI/live limitations and stop after local Phase 5 commit for the next go.

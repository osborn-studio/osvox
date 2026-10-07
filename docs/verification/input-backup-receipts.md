# Per-input Feishu delivery receipt increment — 2026-10-06

## Delivered code

InputBackupClient persists per-event scoped receipts before removing acknowledged
queue entries. Number conflicts retain the original locally and never become
automatically acknowledged from a status-only response. UI renders a status below each Open Context Flow input and offers
an explicit GET-only Check status action. Background passes query pending/sending
only, at most 20 events per pass with rotation; unknown/blocked/rejected require
explicit reconciliation. Delivered receipts are not queried again. Same account
renewal recognizes verified legacy scope; other actor/origin/target scopes remain
hidden. Configure changes and actor changes discard late GET responses.

Receipt files contain event IDs, salted scope hashes, keyed HMAC-SHA256 content digest and status;
no transcript text or credential. Pending and receipt staging files start at 0600 and are synced
before atomic rename. Timeline scopes are computed once per render, not once per row. Persisted receipt precedes queue acknowledgement, allowing
restart to clear already accepted items without POST. Invalid HTTP202 bodies are
tracked conservatively as unknown and preserved for reconciliation. Server POST
idempotency remains necessary for timeouts, crashes before receipt save, and disk
write failures; a query cannot prove a timed-out POST never reached the server.

Operational limit: 5,000 receipt entries and 4MB, without automatic deletion.
Capacity is checked before enqueue and before POST; full storage retains the
input/draft. Receipt archival/export is pending, not an unlimited history claim.
Only this increment's new submitted records gain tracking; previously removed
queue entries do not have provenance and are not guessed or automatically resent.

## Verification

- Production Swift client harness passed existing queue/security checks and
  receipt durability, crash acknowledgement recovery, actor change during GET,
  wrong-event response, unknown no-resend, explicit reconciliation, verified
  legacy scope, payload conflict, 0600 metadata and quota rejection before POST.
- Additional rotation check: two 20-query passes cover all 25 synthetic events.
- Full macOS debug build SDK26.5 passed; CLT linker search-path warnings remain.
- Ruff and git diff --check passed.
- osstack task_6037dd38 / run_4c9167c4-aea2-444a-a509-ee4debcdb53d records
  client harness and full macOS build. Final task_6995af82 / run_5a6a0535-6b34-4df4-b3bd-132e3b477fbf
  reran all receipt fixtures and full macOS debug build after source repairs.
  Loop Commit 5be2eb8 is the pre-commit baseline, not the resulting change SHA.
- Client harness added as blocking macOS CI step; new remote CI pending.
- Actual Claude CLI2.1.291 Sonnet audit completed: modelUsage canonicalModel
  claude-sonnet-5-5, provider firstParty. Capacity, permission-write and legacy
  findings corrected; abnormal acceptance now conservatively tracked. Unknown
  automatic polling removed. Delivered state is terminal; explicit authorized
  GET may restore blocked/unknown to pending after administrator reconciliation,
  so those states are not artificially made terminal. The initial 45-second follow-up
  timed out and was not counted. A 180-second-budget follow-up completed in 72.9s,
  confirmed prior fixes and found queue starvation, renewal pause and rendering costs.
  These were repaired: retained blocked/rejected items do not consume the bounded
  batch window; generation is captured before renewal; enqueue uses one credential
  snapshot; UI obtains a batch status map. Explicit checks are visibly disabled
  with help during an active poll. Pending persistence now shares the private
  synced atomic path; content digest uses HMAC with the private scope salt.
  Regression verifies 20 blocked records followed by one deliverable record,
  pause during renewal, and atomic rename failure without losing original text.
  The next targeted audit confirmed those repairs but found item HTTP4xx starvation
  and subsequently that 409 unknown could lose the divergent local copy. 400/413/422
  now persist rejected receipts and continue; 409 has a local-only conflict state,
  excluded from POST and status-only reconciliation. Digest mismatch also becomes
  a retained conflict rather than blocking later entries. VoiceOver child controls
  use accessibility containment; audible acceptance remains pending. Regression
  verifies two passes retain poison input, allow later valid input and never repost.
  No plain-digest receipt version was shipped/installed: only temporary harness
  files existed, so no user format migration was performed.

## Remaining acceptance gates

T03 remains IN_PROGRESS: installed GUI/VoiceOver, approved real-message canary,
server/client restart end-to-end, transport/storage fault fixtures and migration
of historical entries still require further acceptance. No production service,
installed app, employee messages or user history changed. PR82 and other PRs
remain subject to the existing mobile security gate and human approval.

## Deferred operational limits and CI provenance

The nondeleting 5,000-receipt cap is deliberate fail-closed behavior, not a
complete retention policy. Archival/export with a durable dedupe ledger is
pending; blindly pruning delivered receipts would permit older events to resend.
Pending/sending records may be polled indefinitely at a bounded rate; an age-based
local polling pause and explicit resume policy is pending. These are technical
debt, not accepted as unlimited team-scale operation.

Previous CI run 37321726463 was for baseline 5be2eb82d2be21f4c271e53c27e870f1fa3bb236,
not this new receipt code. Its mobile job 111802209330 passed the brace-depth/RSA
regression at 2026-10-05T14:05:14Z and failed npm audit at 14:05:16Z: braces
GHSA-vfj7-8cjw-p6xm and node-forge GHSA-86w9-cpqp-85rv, plus moderate uuid
GHSA-w5hq-g745-h8pq. The 23 entries (16 high/7 moderate) include propagated
dependency findings. Audit gate remains unchanged.

Additional independent server verification: 68 tests in tests/test_feishu_backup.py and tests/test_backup_runtime.py pass, including idempotency, actor isolation and fingerprint conflict. This is local fixture testing, not a live Feishu call.

Final Sonnet5.5 targeted conflict review completed (firstParty CLI2.1.291) and
returned no blocker for the 409 repair. It did not rerun tests or cover the whole
application. Its suggested conflict write-back guard was added so an in-flight
GET cannot overwrite a newly detected local conflict. Decode rejects local
receipts; conflict retention has no automatic deletion/reconciliation exit.
Final osstack task_3a7cb985 / run recorded in CONFLICT-STATE.md passed actual
client harness and macOS debug build; the final one-line write-back guard was
retested independently afterward. Raw-digest receipt format was never installed
or shipped. Installed GUI/VoiceOver and approved live acceptance are not run.

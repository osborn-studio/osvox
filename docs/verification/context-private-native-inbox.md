# Native private Context inbox and actual derivative invalidation

## Delivered scope

Open Context Flow mounts a collapsed native private inbox. It is an actual
consumer of the default-off private backend, not an unused API. Mounting does not
read the network or enable the server flag. The user explicitly loads/searches
personal sources, creates an unassigned private input, edits a selected source
with its original project, or reviews and confirms owner withdrawal inline.
No action calls an Agent/model/Feishu, enqueues a backup or writes general chat
history. Team service/credential currently reuse the configured backup client;
a separate login-only configuration path is not delivered.

Recent sources use a seven-day creation-time window, plus a five-minute
client-clock allowance, body-only literal text search and tags. Up to five
20-item pages load explicitly; empty continuation works and partial/omitted
coverage is shown. Repeated cursors/IDs, unexpected fields, terminal text,
wrong evidence/visibility/version, invalid metadata and out-of-window records
fail closed. Imported tags named verification never prove verified code.

The input editor and temporary draft are explicitly volatile. Closing/collapsing,
leaving, changing account/service and page replacement clear state; leaving the
foreground clears visible text immediately. This privacy behavior is stated
before editing. Later increments added explicitly saved encrypted derivative
drafts (context-private-drafts.md) and a dedicated durable original submitted
request store (context-private-requests.md). Unknown requests survive restart;
offline staging keeps text hidden and fresh owner/nonce proof is required for
confirmation or explicit original retry. Typed-but-unsubmitted input remains
volatile. Do not call this complete durable personal capture.
TextEditor system copy remains possible; copied text cannot be revoked.

## Real revision gate and failure semantics

Creating a draft first POSTs the exact loaded IDs/revisions to the authorized
reference-check endpoint. False, malformed, permission/network failure or scope
change clears derivative and loaded sources. While a draft is visible/foreground,
its fixed reference set is rechecked every30 seconds; editing/withdrawal/load
and foreground departure invalidate it immediately. `draftEpoch` prevents an
already-running check from resurrecting an invalidated draft. This is bounded
snapshot revalidation, not atomic publication or push revocation; no export or
publication action exists. Draft user edits survive successful rechecks.

Before any mutation I/O, immutable original path/method/body/event/revision and
scope are now encrypted and flushed to the independent request store before
HTTP (as well as pinned in memory). Persistence failure sends nothing. Unknown/timeout/invalid acknowledgements prohibit
new mutations. A filtered/empty reload **does not clear uncertainty**. Only an
explicit original-request retry is allowed, with the same pinned event/body;
identity/config changes prevent transport and no automatic retries occur.
Create replay is event-idempotent. New edits/withdrawals carry a distinct mutation
nonce and immutable historical receipt, so committed PUT recovery does not rely
on today's matching text or replay over later revisions. Historical proof is
not authorization for a current citation. Conflicting/newer/corrupt/key-loss
outcomes still fail closed and need unfinished non-destructive operator recovery.
Response acknowledgements check event, ID, revision, exact text/tags, preserved
project/repository, original creation time and revision-time ordering.

Permission-read failures clear old editor text, but retain only a minimal owner
withdrawal reference (ID/event/revision/timestamps). It remains possible to
withdraw after project permission revocation or while original text is empty.
Withdrawal does not erase old revisions/WAL/backup copies.

The client restricts paths/methods to private operations, forbids injected URL
queries/path traversal and limits bodies128KiB/responses4MB. Identity is pinned
before credential renewal and rechecked after await/I/O; generation changes
suppress stale state. Requests never enter the delivery queue. Existing transport
is ephemeral, redirect-denying and bounded; transport failures are treated as
unknown, not proof of non-delivery.

## Verification and remaining gates

Production Swift DTO/state/client are compiled into a synthetic executable with
injected responses and Keychain stubs. Cases include actual save/edit/withdraw
methods/bodies, source-query filters, false reference gate after user edits,
draft epoch/foreground races, reload-not-proof, explicit same-event retry,
minimal withdrawal after revoked source reads, stale generations, identity
change, invalid metadata/terminal leakage, empty/repeated pagination, Unicode
and forbidden client paths. Full macOS SDK26.5 build and unchanged production
weekly/backup harnesses are run through osstack; exact final evidence below.
The private harness is also added to native CI.

No live service flag, production configuration, installed app, real tenant or
user data changed. GUI is locked/not executed; compilation and accessible labels
are **not GUI/VoiceOver acceptance**. P01/P02 remain IN_PROGRESS: unsubmitted
input durability, retention/archive browsing/key recovery, project choice for new private
input, complete retention
and quota recovery, code evidence, explicit sharing/publication, enabled-cloud
multi-member/two-Mac, actual GUI/VoiceOver and release remain separate tasks.


Limits/repair notes: input edits over8192 scalars are rejected with an inline
notice and old text retained; draft edits/creation cap at300K scalars. Private
search text and tag are cleared on foreground departure too. Local validation
errors without a pinned pending request do not enter unknown-write lockout.
Filtered successful loads intentionally retain a previous minimal withdrawal
reference with a warning; discarding it because a grant hides a record would
remove the owner's revocation-safe withdrawal path. Original revision CAS
prevents withdrawing a subsequently revised record. Explicit warned discard
clears only local memory, never the server record or saved request ciphertext.
The encrypted unknown request still prevents replacement by a different request
until reconciled or explicitly archived through the later reviewed archive/undo
workflow (context-private-archive.md). Key loss/corruption recovery stays open.

The actual server emits200 and preserves eventId verbatim. Lowercase UUIDs are
a defensive normalization, not evidence of a server canonicalization bug.
No automatic transport/application retry is configured; a transparent OS/network
reconnect cannot be asserted impossible, hence CAS/event replay and unknown
outcomes remain mandatory.


Final repair details: source failure paths reset all paging/cursor/coverage state,
not just rows. Failed periodic source checks hide unsaved editing in a volatile recovery record.
Saving is paused. Existing-source edits restore only after a fresh authenticated
GET matches the original ID/event/revision; changed/revoked/withdrawn sources
cannot restore stale edits. New unassigned typed text restores after a successful
authenticated own-list read. Closing/account replacement discards the recovery;
starting a new input explicitly discards it. These limits are disclosed. Query/search/input TextEditor
identities rebuild on replacement or foreground clearing to avoid restoring
stale view undo history; actual undo/system-text-service behavior is unverified.
writeInFlight guards original requests through suspend/reset, so an explicit
retry cannot race the original transport. Too-large draft construction fails
before reference HTTP, keeps sources and shows a dedicated notice.


Final evidence: osstack task_b97a5371 / run_837cf69c-f9ef-40fa-a8db-4c35764ab9b9
passed the three production Swift harnesses, full SDK26.5 build,129 affected
Python cases, Ruff and diff checks. Later native-only fixes are covered by
osstack task_300568cd / run_e097f445-1639-4619-86cc-514ca3d6a935, which reran all three native
harnesses and full build/Ruff/diff against the recovery code; a final narrow native harness/build also verifies explicit originalScope and immutable timestamp hardening. Unchanged
Python tests were not repeatedly recounted as additional coverage. The model
reviews are static, with later scoped recovery review separately recorded.
Mac GUI inventory explicitly returned locked this turn; no interactive GUI,
Cmd-Z or audible VoiceOver claim is made.

Five completed native static audit JSONs have actual sole modelUsage and
canonicalModel claude-sonnet-5-5, is_error=false and substantive verdicts. Initial
and follow-up reports found concrete defects; repairs and audit snapshot scope
are tracked in context-project-audits/private-native-disposition.md. No request
or audit result is counted as an executed GUI/undo test.

Final explicit recovery scope/timestamp hardening: osstack task_8a72a9ec / run_93cc72f0-f50c-4b01-95c5-e3317fba57ff, real private state/client harness, full SDK26.5 build and Ruff/diff passed. Final generic error copy distinguishes source invalidation from recovery/unknown writes.


Current submitted-request verification supersedes the old volatile pending-write
limitation above: osstack task_f493beae/run_382c6ecb-e639-4cff-aeec-3132de86ea19
passed 52 Python cases, production private/store and backup-client synthetic
harnesses, full build and Ruff/diff. See context-private-requests.md for exact
scope, static audit disposition and residual gates. No GUI/Keychain pass added.


Later explicit authenticated-original archive/undo and typed HTTP diagnostics are
implemented in context-private-archive.md. This supersedes the absence of an
abandon escape path for valid decryptable pending records. Corrupt/missing-key
operator recovery, full historic browsing and retention remain unfinished; there
is no automatic archive, purge or non-commit classification.

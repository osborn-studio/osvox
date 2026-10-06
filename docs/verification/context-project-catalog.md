# P00 increment: authenticated project catalog and submission attribution

Implemented in the backup service, not a disconnected utility. RuntimeSettings
accepts an optional projects catalog (default empty); authenticated clients can
GET /v1/context-projects with version 1 and only their organization's explicitly
permitted projects. Response has no-store and exposes no member lists. New
submission fields projectId and repoSource=manual require authorized catalog
membership. Unknown and other-organization projects share PROJECT_DENIED.
This metadata never grants agent execution permissions.

Request fingerprint remains client-field based. The canonical resolved repository
slug is saved separately as resolvedRepository in the immutable original payload.
Replaying the same authenticated event after catalog rename/revocation returns
its existing receipt without rewriting attribution. Changed request text or
project conflicts. Worker authorization checks the saved project snapshot and
current project membership before each delivery; revocation/changed repository
blocks the queued event. Existing target/account policy checks remain.

No-project v1 request fingerprints and payloads are byte-for-byte unchanged.
Legacy repository is still unverified data for compatibility: it is not used
by the project catalog or execution, and the worker only reads resolvedRepository
for selected projects. Declared catalog repositories must be owner/repo slugs,
never paths, URLs, credentials or worktree locations. Catalog membership is an
immutable tuple; duplicate project IDs within an organization fail config
validation before runtime resources open. Unknown operator-provided member IDs
remain invisible; provisioning/validation UI is not implemented.

Validation: 140 local tests across backup, runtime, login, renewal and conversation
authorization passed, plus targeted Ruff and diff checks. New coverage includes
foreign/missing projects, spoofed paths/IDE source, immutable members, duplicate
configuration, frozen snapshot, legacy fingerprint, catalog-change replay, and
worker revocation. osstack task_033572e2 verified the initial implementation;
final task_267fb82c verifies repairs. Evidence in build/context-projects/*STATE.md.
Actual Sonnet5.5 CLI2.1.291 firstParty static review found replay/snapshot coupling,
list mutability and late duplicate checks; repaired and reverified. Legacy-field
validation is deliberately not tightened retroactively: its trust remains
unverified and it is never consumed as approved attribution. AuthService rejects
inactive members; existing authorization test suite is separate from model review.

P00 remains IN_PROGRESS. Client selector/recent choices and input-time draft
freeze are implemented in the increment below. Git/worktree/IDE resolution,
operator provisioning and actual team acceptance remain. No production configuration,
service, installed app or Feishu messages were changed. This is not the full
repository-to-weekly-report knowledge loop.

Audit disposition: second actual Sonnet5.5 firstParty review completed. Its
conditional legacy-shape blocker is disproved by baseline 68c5205 input_backup.py:
repository already existed with default None, and canonical fingerprint used
model_dump(), therefore repository:null MUST remain. The regression pins that
exact old four-field canonical/fingerprint; dropping it would break compatibility.
Malformed/missing attribution now returns per-job denial (not a service-wide
worker exception), with four poison-row fixtures. FeishuLoginService.authenticate
also checks active status/org; project listing adds an explicit current-account
check. No pre-repair project snapshot format was shipped or deployed. Selected
rows missing a resolved snapshot fail closed and require operator reconciliation;
no automatic requeue or mutation is added. Final task_0923cdf4 reruns repaired
source. These are static model reviews plus separate executable tests, not
a model-executed security test or a whole-product audit.


## Client increment (2026-10-06, local verification)

Open Context Flow has an accessible inline project picker with name/repository
labels, refresh and conservative unknown attribution. Only authenticated catalog
entries are selectable. Recent choice is scoped by account and service origin;
only explicit selection writes the preference, not catalog resets. First typed
input or microphone-start action freezes an optional project snapshot, account
identity and salted credential/destination scope. Emptying the draft releases it.
Conversation switches restore that conversation's draft binding; another actor
cannot enqueue an old actor's draft. Catalog GET validates version, size, IDs,
labels, repository slugs and actor scope before installing any response.

Submission includes projectId/repoSource=manual/repository only when selected;
no model inference, local paths or Git discovery runs. Digest includes the frozen
snapshot. Attributed pending records use version2 envelope storage so an older
client fails closed instead of silently dropping project fields. Legacy arrays
remain readable, and originals remain on rejected/conflicting submission.
Project-specific 403 PROJECT_DENIED skips only that record; TARGET_DENIED and
other authentication/policy failures stop the pass. Async Polish send checks its
composer generation and captured conversation/account before sending; a changed
text or disappeared composer cannot submit the replacement conversation's input.

Executable Swift harness covers catalog validation, trailing-newline rejection,
actor changes, frozen unknown/selected input, credential-bound enqueue, v2
restart/downgrade behavior, project mismatch, project denial vs target denial,
and existing queue/receipt crash/retry behavior. Full macOS debug build passes
with CLT SDK26.5 (existing linker search-path warnings). The separate140 server,
login/renewal and conversation authorization tests pass. Initial osstack client
harness task task_1a96ff7c passed; final task_a641fc0f / run_62656e42-bd94-4bc6-9778-bac8157d4c6b passed both harness and full compile after repairs. State baseline007e5b6 denotes pre-commit source, not a new feature commit.

Actual firstParty Sonnet5.5 CLI2.1.291 static review identified project-denial
starvation, async composer send race, recent-choice reset, same-name ambiguity,
credential identity drift and downgrade metadata loss; fixes and executable
regressions above address these. Review is static, not model-run tests.
Receipt project echo/capability negotiation is a remaining protocol hardening
item: the current strict server rejects unknown project fields on rollback
rather than silently accepting them; do not claim cross-version deployments
fully verified. No production service/config, installed app, genuine microphone,
audible VoiceOver, second Mac, Feishu message or user history was changed.

Final bounded Sonnet recheck exceeded160seconds and was terminated without a
review result. It is not counted as passing. Independent full compile, harness,
140 server regressions, Ruff and diff checks are the executable evidence; the
first completed static review and its addressed findings remain the model audit.
A repeated compile exposed SwiftUI expression-complexity in the long lifecycle
modifier chain; splitting lifecycleView/body resolved it without changing events.
The pause-during-POST regression caught an overstrict generation guard: a confirmed
response for the same actor can still be stored after pausing, while the next
POST is prevented. Actor changes are still checked after the response.

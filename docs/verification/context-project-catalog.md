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


## Post-fix review closure and local Git/operator continuation

The previous timeout was replaced by completed, separately scoped queue/composer
and final targeted Sonnet5.5 reviews. Exact canonical modelUsage and per-finding
closure are committed in context-project-audits/. They validate repaired code;
the original static audit is not substituted for a post-fix result. Remaining
conditional source checks are resolved in disposition.md with concrete harness
coverage and runtime guard locations, or explicitly remain release gates.

Additional repairs: legacy pending re-enqueue deduplicates across verified token
renewal; event/message newline validation matches the entire identifier; accepted
POST during actor change persists only under its original scope and prevents
repost when that actor returns. Account/catalog credentials are captured before
and checked after directory fetch. Frozen project labels remain consistent when
config/catalog becomes unavailable; all displayed choices include unique ID.

Read-only local Git/worktree inspection is connected to the group project UI.
It suggests matching authorized catalog projects but never automatically assigns
one, sends a local path/branch/remote URL, fetches, or executes repository hooks.
Real temporary Git fixtures cover nested directories, renamed/multiple remotes,
linked and detached worktrees, submodules, non-Git/missing directories and unsafe
URL forms. Operator Context catalog preflight validates declared active members
against an explicitly supplied read-only database; no permission/config writes.
See context-project-operator-guide.md for the exact offline command and gates.

Final executable evidence:153 affected Python tests (13 preflight plus140 server)
pass; production Swift queue and Git inspection harnesses pass; full macOS CLT
SDK26.5 debug build, targeted Ruff and diff checks pass. osstack task_089a3e06
records final repaired-source acceptance; precommit baseline21cda2f is not a
claim that the new changes were already committed. Git fixture CI is now included
in the Swift job. Installed-app GUI, audible VoiceOver, real mic, remote IDE
integration, production project provisioning, receipt echo and retained-queue
recovery remain open. No formal release or production/Feishu call was made.

## Receipt attribution echo and local original review increment

Server replies for selected projects now include version1 attribution(projectId,
repositoryId) from the original resolved snapshot; legacy valid unattributed
reply shape stays unchanged. Invalid/nested stored data yields only a fixed
invalid marker. Selected new store records require a validated manual snapshot;
replay remains before current snapshot checks. Worker corruption is per-job denial.

Client POST/GET verifies exact echo against its frozen project. Missing/wrong/
boolean/unsupported version is unknown, not success, and never autoPOSTed again.
Explicit matching GET can confirm delivery, including after restart. Legacy
project receipts missing metadata are rebuilt only from event/scope/HMAC-matching
original pending data, and still require explicit GET; otherwise remain unknown.
Conflict/rejected/blocked states remain intact. No catalog-based guessing.

A group action loads a bounded current actor/origin/target retained-original
snapshot. Copy revalidates current scope/state/content; other-account, changed
config and terminal records cannot be copied through an old cached row. No
retries, target migration, deletion or raw-text upload is triggered. Text
selection is disabled to keep copy on the guarded action. Preview does not query
Keychain per render or row; the explicit action and copy perform the scope check.

Final independent executable evidence:160 affected Python tests, production
Swift harness, full macOS debug compile, native synthetic review fixture build,
Ruff and diff pass. osstack task_a77672a6 / run_7dbc58f8-3c13-4845-8bec-c5bd3a879216 is recorded in
build/context-projects/ECHO-ACCEPTANCE-STATE.md (use exact run ID there).
Actual effective completed Sonnet5.5 protocol, recovery and final diff reviews
plus modelUsage and condition closure are in context-project-audits/echo-*.

GUI interaction/AX/scroll/clipboard are **NOT EXECUTED**: CUA returned Mac locked.
Fixture compilation is not GUI or VoiceOver acceptance. After unlock, the
assistant can perform synthetic GUI/AX checks; human mic, second-device/member,
signing credentials and production authorization remain separate final gates.
No real Feishu calls, user-data deletion, live permissions or production deployment.
Missing-original/unverified-old-scope recovery and archive/pagination remain debt.

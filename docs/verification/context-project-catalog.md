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

P00 remains IN_PROGRESS. Client project selector/recent choices, input-time
snapshot freeze, voice-switch guard, Git/worktree/IDE resolution, operator
provisioning and actual team acceptance remain. No production configuration,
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

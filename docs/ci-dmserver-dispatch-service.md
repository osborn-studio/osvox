# dmserver dispatcher service — staged activation

The durable single-slot controller handles osvox main-push Python 3.11/3.12
checks and the separately approved wiki Linux namespace. PR checks continue on hosted Ubuntu; Windows, Swift and release
jobs are unchanged. The repository variable `OSVOX_LINUX_ISOLATED_RUNNERS` defaults
to unset, so merging does not activate self-hosted routing.

The controller rechecks repository identity, event, exact workflow SHA-256,
run/attempt/job/head, matrix version and labels before obtaining a JIT runner.
It writes registration intent before the external API call. Unknown outcomes hold
the global local journal slot; no automatic retry or paid fallback is performed.
Reconciliation requires a terminal GitHub job, owned-runner absence and fresh
nonce-bound remote evidence of no process/workspace. dmserver's existing global
VM flock also serializes this service with the separately owned wiki runtime.

## Installed local service (not production enabled)

LaunchAgent: `~/Library/LaunchAgents/com.osborn.osvox-linux-dispatch.plist`.
User-owned program directory: `~/.local/share/osvox-ci/service-v1`.
Durable journal/config/evidence: `~/.local/share/osvox-ci/runtime` (0700).
Configuration: `controller/dispatch-admission.json` with `routing_approved: false`
and `workflow_sha256: null` until activation. Existing forced SSH endpoints use
`~/.local/share/osvox-ci/runtime/ssh/config`; only the two forced-runtime SSH keys
and pinned known_hosts were copied into this 0700 local directory on the same
Mac mini. Admin SSH identity is excluded; keys never leave the controller.
No system password is stored. LaunchAgent runs while this user's login session
is available; logged-out startup and host reboot are not qualified.

On 2026-10-12 Asia/Shanghai, 47 controller tests and Ruff passed. The installed
service was killed during disabled operation and launchd restarted it under a new
PID with zero pending leases and routing still disabled. Separately, real Actions
canaries verified worker SIGKILL quarantine and serial osvox→wiki handoff;
wiki's full backend passed 2,736 tests in its disposable KVM guest. These scopes
must not be conflated with production service active-job recovery.

## Activation gates

1. Review and merge this PR with normal approval/check requirements retained.
2. Approve the merged workflow's exact SHA-256 in the private controller config.
3. Restrict runner group 4 to the osvox repository and only
   `osborn-studio/osvox/.github/workflows/test-engine.yml@refs/heads/main`
   (`restricted_to_workflows: true`). The controller rechecks both policies before
   every JIT registration; labels alone are not authorization.
4. Verify GitHub and forced SSH access from the actual launchd execution context.
5. Run a bounded real job using this installed service, including in-flight service
   death/restart, cancellation, and independent final reconciliation.
6. Only then set `routing_approved: true` and the repository variable to `true`.
   Start with main pushes only and observe three real runs before widening scope.

Wiki admission is implemented as a separate fixed namespace in the same service;
its workflow approval and runtime qualification remain activation requirements. Mac image download and Swift isolation
are also not implied by Linux qualification. No budget settings are changed.

## Rollback

Set the repository variable false/unset for NEW jobs. Disable controller admission
but allow reconciliation of any pending lease. Cancel affected queued runs and
rerun only within authorized hosted budget; do not bypass checks. Never discard
an unresolved journal or revoke a busy runner to force slot reuse. To stop the
local service after reconciliation, use `launchctl bootout gui/$(id -u)/com.osborn.osvox-linux-dispatch`.

## Opus audit and additional evidence (2026-10-12)

The supplied-source critical-module review returned actual
`claude-opus-5-5`, canonical model identical, provider `firstParty`.
It found a high-severity missing workflow restriction. Readback confirmed group 4
was repository-selected but `restricted_to_workflows: false`; routing remains
disabled. This patch checks group policy before registration. A separate durable
launch intent now distinguishes registrations never launched from uncertain
started leases. Started leases require the exact GitHub runner ID and name;
missing assignment remains quarantined for operator investigation, including
cancellation before assignment after launch intent. Never-launched registrations
may reconcile terminal unassigned jobs with null/zero runner ID after all cleanup
proofs pass. The low-priority remote proof lease-binding suggestion remains
hardening debt: the trusted endpoint proves namespace-wide quiescence under the
shared capacity lock, not individual lease provenance.

Installed launchd service recovery passed on canary run 38154097706 attempt 2:
SIGKILL PID 18391, restarted PID 18710, job success, journal resolved, runner 77
absent, guest destroyed. osstack evidence task `task_7fefeb42` passed. This evidence
predates the audit hardening and does not validate the new launch state or
restricted production group policy; activation still requires those gates.
The full local suite on 89252a1 passed 2,320 tests with 7 skips. Audit hardening
has 60 focused dispatcher tests. The 180-second full-diff Opus timeout is retained
as incomplete, not approval; the completed critical-module audit is not a whole
repository audit.

The remediation re-review returned actual `claude-opus-5-5` / `firstParty` and
approved the code-level remediation, with operational gates still blocking
activation. A service-level test additionally proves launch intent is durable at
SSH handoff and remains quarantined on an SSH exception. Full remediation suite:
2,332 passed, 7 skipped; one PytestUnraisableExceptionWarning from asynchronous
subprocess cleanup was retained. The additional handoff test passed separately.
The workflow has one Python matrix with distinct version labels, no reusable
routed workflow, and `cancel-in-progress: true`. Cancellation before runner
assignment after launch intent deliberately requires operator reconciliation;
that availability tradeoff must be exercised before production activation.

## Wiki namespace and shared capacity

The same LaunchAgent now discovers `backend-suite`, `web-admission` and
`journal-native` from `osborn-studio/osborn-wiki/.github/workflows/ci.yml`.
Only main push events are admitted. Pull requests, manual dispatches and other
branches must retain hosted Ubuntu; `verify` and `windows-distribution` retain
hosted Windows. No existing test commands or check names are removed.

Wiki uses group 5, repository ID 1375922457, the forced SSH identity
`wiki-dmserver-runtime-ci`, and the remote root `/var/lib/osborn-wiki-ci`.
Group 5 must select only wiki and restrict the exact main workflow before any
JIT registration. The seven labels must match exactly, including run ID,
attempt and `wiki-job-<job-name>`. Its 2,400-second remote lease covers the
30-minute backend job plus guest setup and teardown; osvox retains 1,500 seconds.

`controller/wiki-admission.json` has independent `routing_approved` and
`workflow_sha256` fields. Missing configuration is disabled. Neither merging
this code nor deploying it enables routing. Both namespaces share the existing
`controller/service.lock`, `controller/service.sqlite` and dmserver capacity
flock. Never start a second wiki controller with a separate journal. Each poll
admits at most one lease and alternates namespace priority; unresolved leases
quarantine both repositories. Recovery still runs with both admissions disabled.

Stage and audit immutable controller modules from the merged commit before
switching the LaunchAgent entrypoint. With no pending leases and both admissions
disabled, verify the new PID, deployed hashes and DISABLED state. Qualify actual
wiki jobs, restart/cancel cleanup and ext4 native journal tests before enabling
continuous routing. Prior osvox recovery evidence does not qualify changed wiki
admission automatically. Keep the old immutable version available for rollback;
do not switch versions while a lease is unresolved.

For activation, pin the reviewed merged wiki workflow bytes in its private config,
restrict group 5, then enable the matching wiki repository routing flag only for
qualified jobs. If a workflow changes, disable the flag before merging it and
reapprove the new hash; otherwise queued self-hosted jobs correctly fail closed.
For rollback, disable the wiki flag for future jobs, disable wiki admission,
cancel affected queued jobs, and rerun on hosted Ubuntu after reconciliation.
Do not change the osvox config, budget, required checks or release workflows.

Config parsing errors disable only the affected namespace and are recorded in
`config_errors`; they do not stop the other repository's admission or recovery.
Discovery filters GitHub queries to main pushes, with local validation retained.
Approved workflow triggers must not include tag pushes: `head_branch` alone is
not a full ref, so the pinned workflow trigger and exact runner-group head ref
are both required. The wiki workflow permits main/master branches, no tags;
local admission rejects master. Do not approve a hash that expands those events.

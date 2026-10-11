# dmserver dispatcher service — staged activation

This change adds a durable, single-slot controller for osvox main-push Python
3.11/3.12 checks. PR checks continue on hosted Ubuntu; Windows, Swift and release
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
3. Verify GitHub and forced SSH access from the actual launchd execution context.
4. Run a bounded real job using this installed service, including in-flight service
   death/restart, cancellation, and independent final reconciliation.
5. Only then set `routing_approved: true` and the repository variable to `true`.
   Start with main pushes only and observe three real runs before widening scope.

The wiki production route is not included: its exact workflow approval and
admission adapter remain separate work. Mac image download and Swift isolation
are also not implied by Linux qualification. No budget settings are changed.

## Rollback

Set the repository variable false/unset for NEW jobs. Disable controller admission
but allow reconciliation of any pending lease. Cancel affected queued runs and
rerun only within authorized hosted budget; do not bypass checks. Never discard
an unresolved journal or revoke a busy runner to force slot reuse. To stop the
local service after reconciliation, use `launchctl bootout gui/$(id -u)/com.osborn.osvox-linux-dispatch`.

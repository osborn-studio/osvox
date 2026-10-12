# Staged isolated macOS Swift routing

The existing `Verify / swift-build` check and every build/test/verification command
are retained. `OSVOX_MACOS_ISOLATED_RUNNERS` defaults off. Only main push jobs may
use the private macOS runner; PRs continue on hosted macOS. Windows, Linux jobs,
release workflows, approval rules and budgets are unchanged by this patch.

## Evidence and remaining activation gates

Real GitHub qualification run 38187331771 used main 154a028, a fresh 4-vCPU/6-GiB
Tart VM, Xcode 26.5 and Swift 6.3.2. It passed 265 XCTest cases, Release compilation
and all model/ASR/backup/Context checks. The VM was destroyed and JIT runner 83
was independently confirmed absent. This proves one-job execution, not persistent
production scheduling. Host reboot/logged-out scheduling and Studio priority are
not qualified. The hosted image may use a newer Xcode; this is not toolchain parity.

The pinned image contains Python 3.14.7. The non-login runner otherwise selected
Xcode Python 3.9, which lacks `hashlib.file_digest`. An isolated comparison reproduced
that failure and passed with Homebrew Python. The workflow asserts the exact
interpreter and selects it without downloading dependencies or weakening guards.
Opus 5.5 approved the canary controller remediation and Python fix separately.

Before setting the macOS flag true:

1. Deploy and audit a durable dispatcher that accepts only repository ID 1203204847,
   main push, this exact approved workflow SHA-256, job `swift-build`, and all six
   labels including run ID and attempt. Reject PRs, tags and stale attempts.
2. Restrict group 3 (`osvox-macos-isolated`) to osvox and precisely
   `osborn-studio/osvox/.github/workflows/test-engine.yml@refs/heads/main`.
   Labels alone do not authorize a job. Pin checkout, image, runner and controller.
3. Retain the validated Softnet private/host/Tailscale network exclusions, no host
   shares or credentials, a single Mac VM lock, and fresh VM teardown per job.
4. Exercise service-owned success, crash/restart, cancellation, registration ambiguity
   quarantine and final independent VM/runner cleanup. The controller must wait
   longer than the 20-minute workflow bound. Never replay an uncertain lease.
5. Confirm the live controller and recovery state BEFORE setting the flag true;
   then independently read back both settings. A queued job is not bounded by its
   execution timeout, so do not enable routing without a live dispatcher. Mac Studio remains
   out of scope until its public key and isolation qualify.

## Coordinated merge and rollback

This file shares a workflow blob with the already enabled Linux dispatcher.
**Before merging this PR, disable the Linux repository routing flag for NEW jobs.**
Let existing Linux leases finish; do not cancel Windows or other jobs. After merge,
review and approve the new full workflow hash in the Linux admission configuration,
then restore its flag. The merge-triggered Python jobs during this short flag-off
window run on hosted Ubuntu under normal CI; do not trigger additional runs.
Compute the approval hash from the actual merge commit, not merely the PR head. Otherwise the intentionally strict hash check quarantines
new self-hosted jobs. Do not accept arbitrary workflow hashes automatically.

For macOS rollback, set the macOS flag false first, disable new local admission,
and retain reconciliation for pending leases. Existing queued labels do not change:
resolve/cancel only identified affected work and use a separately authorized hosted
retry if needed. Never remove required checks or approvals, mutate budgets, or
silently perform paid fallback. Keep signed releases on their existing workflow.

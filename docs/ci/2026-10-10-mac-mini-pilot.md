# osvox macOS isolated runner pilot

Status: infrastructure prepared; **not activated**. This document does not claim
that VM isolation, GitHub cancellation, or Python/Swift equivalence has passed.

## Verified host and authorization

The operator authorized configuring isolated runners on the Mac mini and migrating
only Verify's Python 3.11/3.12 and Swift jobs after qualification. The host is a
Mac16,10 Apple M4 with 10 CPU cores and 16 GB RAM, running macOS 27.0.1. The
external AIMATE_WORK volume has approximately 1.8 TiB available. Initial concurrency
is one guest, four virtual CPUs, 6 GiB RAM. Host memory/load must be checked again
before enabling service operation.

Existing Vox backup, Brain backup pull, database export, Hermes, PostgreSQL and
Tailscale services remain untouched. Their presence means the host is not a
blank CI machine. No personal home, Keychain, backup disk or SSH directory may be
mounted in a guest. A VM is a security boundary to verify, not an assertion that
risk is zero. The trusted host controller must never execute PR code itself.
A separate controller identity/service has not yet been provisioned.

Both gilberthello and gilosbornhello are active organization Owners. With the
operator's refreshed GitHub CLI authorization, runner group 3,
`osvox-macos-isolated`, was created with selected repository visibility, only
`osborn-studio/osvox` allowed, and public repositories disabled. No runner is
registered. Do not copy the Owner token into a VM. Future registration must use
an ephemeral JIT configuration, delivered through the guest control channel;
JIT secrets must not enter host command arguments, receipts or logs.

## Installed components and pinned image

Dedicated root: `/Volumes/AIMATE_WORK/CI/osvox` (mode 0700).

| Component | Version | Verified archive SHA-256 |
| --- | --- | --- |
| Tart | 2.40.1 | `363e2701154a8155cbc1bb6d845430c9b42697d2a186bc49574471ca2877db46` |
| Softnet | 0.24.1-6e8b5ff | `8ff8ff099c2b5ac1b1128e7999c4a730ac85f486c8a4cb0239eb98432859a0f7` |

Tart's application passed strict code-signature verification. Softnet is unsigned;
its bytes were checked against the upstream archive digest. The operator installed
the helper at `/Library/OSVOX-CI/bin/softnet`, root:staff, mode 4750. Its binary
SHA-256 is `e5e35d61a6dd7e35a3134732e766c897b7cb6f097080ff00e1e75adeab0471c7`.
The installer did not change sudoers or restart host services.

Image source:
`ghcr.io/cirruslabs/macos-tahoe-base@sha256:87f3aa5ce21b5c876268f233bdfecf38b4c2a8116fe9bbb718e714cbae187377`.
Manifest/config are preserved as `controller/base-image-manifest.json` and
`controller/base-image-config.json`. Older `image-manifest.json` and
`image-config.json` describe the inspected full Xcode alternative, not this base.
The base contains about 26.9 GB compressed data. Pull completion is pending.
A 1 MiB range transfer completed in 13.88 seconds; a full-blob diagnostic was
terminated after exceeding its useful observation window. Do not start duplicate
pulls or delete unrelated Tart caches. `TART_HOME` points to the dedicated directory
and `TART_NO_AUTO_PRUNE=1` protects unrelated storage.

Official references: [Tart image/install documentation](https://tart.run/quick-start/),
[Softnet](https://github.com/openai/softnet),
[GitHub runner group isolation](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access),
[GitHub self-hosted runner security](https://docs.github.com/en/actions/reference/security/secure-use).

## Qualification sequence and release gates

1. Finish the pinned image pull, inspect guest toolchain and preinstalled runner,
   and pin the runner archive/version before JIT registration. Confirm the CLT
   base can run every existing Swift/XCTest/SDK check; use an explicitly pinned
   Xcode image if it cannot. Never remove a check to fit the base.
2. Run `scripts/ci/macos_vm_probe.py --base osvox-base-tahoe-87f3aa5` on the host.
   It creates two disposable guests without GitHub credentials. Clipboard, audio,
   USB and directory sharing are disabled. Softnet blocks outbound host, RFC1918,
   Tailscale CGNAT, link-local and loopback destinations. Public DNS is configured
   only inside each guest. Positive public HTTPS and negative host canary, private
   egress, IPv6 and shared-directory probes must pass. Guest exit 37 must propagate,
   a cancelled guest operation must time out, and the guest must be destroyed.
   These are local lifecycle tests, **not GitHub failure/cancellation acceptance**.
3. Build the trusted single-guest controller with a lock, bounded job lifetime,
   shutdown/crash recovery and owned-VM cleanup. Keep administrative authentication
   only on the controller. Never consume guest output as host commands. Prove that
   each job gets a fresh guest and no persistent registration or work directory.
4. Use a bounded GitHub qualification workflow to prove intentional failure appears
   red, GitHub cancellation destroys the guest, and disabling routing plus rerunning
   uses hosted macOS. Capture real API job/run conclusions and runner IDs.
5. Run identical Python 3.11/3.12 and Swift checks on the same source SHA in hosted
   and isolated environments. Compare steps, test counts, skips, outputs and SDK
   versions. Existing canonical workflow SHA-256:
   `c462550e55df64e565807dfb66b34d86898aee423fca0fca7cbadf9809b48e2e`.
6. Only after 1–5 pass, enable the repository routing variable. Observe three real
   PRs before expansion to any other repository. macOS VM results do not qualify
   Windows jobs.

The routing candidate is saved under the original checkout's ignored build folder,
`build/ci-macmini-pilot-2026-10-10/test-engine.candidate.yml`. Only `python-test` and
`swift-build` runs-on differ from canonical main. Other steps, matrices, Windows
verification and all release workflows are unchanged. Parsed YAML comparison
passed. Candidate SHA-256:
`4dbe08133d8c92bec7e13c6cd21bba93540a12a8a4790e7cb71e98a3999e5ff4`.
This candidate is **not installed as an active workflow**.

Routing is opt-in via `OSVOX_MACOS_ISOLATED_RUNNERS=true`; absent/false remains
`macos-latest`, and fork PRs always remain hosted. This is manual fallback, not
an automatic switch of an already queued job. To roll back after activation:
set the variable false, cancel affected queued/running jobs, verify guest cleanup,
and rerun the checks in hosted macOS. Do not remove review/check requirements.

Existing main approval policy was read back: one independent approval, stale
approval dismissal, last-push approval and admin enforcement; force pushes and
branch deletion disallowed. Required status checks are currently absent. Preserve
those rules. A fixed aggregate check must first be exercised with success, failure,
skipped and cancelled dependencies, then added as required without replacing the
approval policy. Neither protection edits nor merge-blocking tests have run yet.

## Evidence and budget

Local guard unit tests and Ruff pass; osstack Loop records those results under
`/Volumes/AIMATE_WORK/CI/osvox/controller/LOOP-STATE.json` and `STATE.md`. These
unit tests do not substitute for the actual VM/GitHub gates above. osstack doctor
reports the documented AGENTS/CLAUDE direction as a known false positive; neither
instruction file was changed. Loop uses a separate OSSTACK_HOME because this CLI
checkout is not declared as the stable control-plane deployment.

Organization Actions net usage readback was $186.70 on October 10. No osvox runs
were queued or active at that readback. Other repositories' inflight reservations
and billing lag must be reconciled before cloud comparisons/dispatches. Existing
shared $200 hard cap and Windows $185 cutoff remain unchanged. No workflow push,
PR, dispatch, production deployment or published asset was created by this pilot.

## Resumable transport and qualification preparation

The native Tart pull remained at 0% with repeated connection-loss errors. It was
stopped only after snapshots of its owned partial image were preserved. A second
native attempt at concurrency 16 also stalled and was stopped with another
snapshot. Neither original pull remains running.

`scripts/ci/pull_pinned_macos_image.py` now downloads the same pinned public GHCR
manifest's 72 unique blobs (26,897,076,025 bytes) with bounded curl retries,
persistent partial files and size/SHA-256 checks. Anonymous registry credentials
are passed through stdin, never command arguments or logs. After every blob is
verified, a temporary read-only loopback OCI endpoint lets official Tart assemble
the unchanged manifest. HTTP without TLS is restricted to 127.0.0.1; original
public downloads remain HTTPS. Raw disk chunks and NVRAM are separately verified
against pinned upstream digests before the first guest can boot.

The finite download worker was launched with `--workers 24 --qualify-after-pull`.
It may perform only image assembly and local two-guest qualification after
successful download. It cannot register a runner, push workflows, dispatch CI or
enable production routing. Slow CDN transfers remain the immediate dependency;
partial bytes survive retry exhaustion for an explicit later resume.

Three unpublished branch-only qualification workflows cover intentional failure,
running-job cancellation and hosted fallback. The one-off JIT controller accepts
only an exact allowed workflow/run label, keeps administrative credentials on the
host, verifies group/repository restrictions and checks the runner version before
and after the job. It attempts guest, client and exact JIT lease cleanup even when
an earlier cleanup fails. Incomplete cleanup invalidates qualification. This is
not the persistent production controller; crash recovery, service identity,
real GitHub acceptance and same-SHA Python/Swift equivalence remain open.

41 local tests and Ruff passed through osstack Loop after these changes. All three
workflow YAML files parse. Trigger inspection confirms the existing Verify runs
only on main pushes and pull requests; Release DMG runs on version tags/manual
invocation. No qualification workflow has been pushed or executed. Synthetic
unit tests are not evidence of real VM isolation or GitHub conclusions.

## 2026-10-12 local VM qualification completed

The resumed four-worker download verified all 72 compressed blobs (26,897,076,025
bytes); Tart assembled the pinned base. Independent verification checked all 94
uncompressed disk layers (50,000,000,000 bytes) and the pinned NVRAM before boot.
Two fresh 4-vCPU/6-GiB guests passed unshared host files, denied host/LAN/Tailscale/
metadata egress, no IPv6 bypass, and public HTTPS. Each reported intentional exit
37, cancellation of a running guest operation and successful guest deletion.
The second guest did not inherit the first guest's synthetic canary.

Receipt: `/Volumes/AIMATE_WORK/CI/osvox/controller/vm-probe-receipt.json`.
osstack task `task_5cce7583` verified the receipt, script hash and absent probe VMs;
`local-isolation-loop.json` records success. Observed tools: Swift 6.4, SDK 27.0,
Runner 2.337.0. This does not establish project compilation or same-SHA cloud
parity, nor GitHub failure/cancel/fallback qualification. Those remain open.
No Swift production routing, GitHub budget or release workflow was changed.

# Wiki real Actions qualification — 2026-10-11

## Verified scope

- Dedicated `wikici` runtime installed under `/var/lib/osborn-wiki-ci`, separate from osvox. Group 5 `wiki-linux-isolated` restricted to osborn-studio/osborn-wiki.
- Two fresh KVM guests passed private-network denial, public HTTPS, no host shares, synthetic failure/cancellation, and destruction.
- Real backend-suite run https://github.com/osborn-studio/osborn-wiki/actions/runs/38148543726 used runner 69. Source main `01dfd8388f84597c73607400b0022ada5af0ce0c`; qualification commit `937c827d896e698291ded4397137d2016be9bf61`. All backend steps retained unchanged.
- While that real job occupied the shared slot, osvox VM admission exited with BlockingIOError before creating another VM. This is one real Actions job plus a competing VM request, not two complete repository workflows.
- Real job failed in `test:intake:formal` with JOURNAL_FILESYSTEM_UNVERIFIED. VM destruction and runner deregistration verified. No production routing enabled.
- Diagnostic-only followup run https://github.com/osborn-studio/osborn-wiki/actions/runs/38148867085 adds actual guest mount metadata inspection ahead of unchanged tests. Cancelled while checkout remained blocked; GitHub cancellation, VM destruction and Runner removal verified.

## Remaining gates

Resolve actual guest filesystem rejection without weakening safety checks, pass full wiki backend suite, qualify persistent dispatch/restart/reconciliation against real jobs, then propose routing through normal approval. osvox Python 3.11/3.12 prior real isolated qualification remains valid; production currently uses hosted Ubuntu. Windows/release/approval/budget settings unchanged.

Evidence root: `/Volumes/AIMATE_WORK/CI/osvox-dmserver/evidence/` (wiki-isolation-qualification.json, wiki-real-qualification-state.json, cross-repo-live-slot-refusal.json). Local cross-repository journal test is not production recovery acceptance.

## Filesystem diagnosis and bounded followup

Run 38149153716 used a two-minute self-hosted diagnostic without repository download. Guest `/tmp` is ext4 (`statfs=61267`), root `/dev/vda1`. The journal parser rejects a separate kernel namespace mount produced by default LXD/Snap: `nsfs`, root `mnt:[4026532428]`, target `/run/snapd/ns/lxd.mnt`. The absolute-path guard applies to every mount row and rejects that legal non-path namespace root. No product guard was loosened.

Full backend followup run 38149390789 retains the original backend steps and adds explicit disposable-guest provisioning: require KVM, stop/disable existing LXD/Snap units, unmount only `/run/snapd/ns/*.mnt` namespace mounts, reject unexpected namespace mounts, require ext4 at `/tmp`. This does not change host services. Qualification applies only to this minimal guest configuration; do not claim general compatibility of the journal parser with arbitrary Linux mount tables.

Recovery endpoint candidate and cross-repository journal: 45 local tests passed; Fable 5.1 attempt timed out at 120 seconds and is not an approval. Root-owned endpoint installer is staged, not installed. Persistent dispatch still not enabled.

Guest provisioning v1 correctly stopped before tests because `systemctl mask` cannot replace a locally installed Snap unit. Followup run 38149579932 uses `disable --now` and passed the minimal-guest preflight. Complete backend result remains pending. This is not a weakened filesystem check.

Mac pinned-image download process 36827 exhausted its bounded retries for blob d6204174… and exited. Verified/partial caches retained; a single new bounded resume started with 8 workers (log `pinned-blob-resume-20261011-second.log`). Swift isolation remains NOT_RUN until the full pinned image verifies.

## Latest stop condition

Run 38149579932 passed minimal guest/native-storage preparation but checkout failed after three built-in attempts: GnuTLS recv error (-110), TLS connection improperly terminated, and one HTTP 403 from CONNECT proxy. VM destruction and Runner removal confirmed; group 5 contains zero runners afterward. No further full backend retries queued. Current host GitHub DNS resolves public 20.205.243.166; reachability is being checked separately without changing egress policy.

Recovery proof adapter now also requires exact GitHub run/attempt/job/runner identity, terminal job, fresh nonce-bound host proof and confirmed runner absence before resolving quarantine. 53 local tests pass; live persistent recovery is still pending. Installer SHA256: `9ea42e1202856dc1f40f7d5a02b582ed593a8b480004624fb289e7f091bf401b`; user-local sudo requested because root-owned controller cannot be updated remotely without a password. Production routing remains disabled; no budget, approval, Windows or release changes.

### Restricted maintenance installed and read back

The operator installed the SHA-256-bound maintenance installer
`4a00126dd3a412d6d63b8f714f18e057ffb42ae1c9bb8ba3bd817b8aa1c14c6f`.
Live SSH readback confirmed `sudo -n ... verify` validates all 16 pinned controller
files. Extra arguments, an unknown operation, and general `sudo -n /usr/bin/true`
were rejected. The only new NOPASSWD commands are `verify` and
`repair-readability`; code replacement is not authorized by this entry point.
Existing password-protected administrative rights remain unchanged.
Evidence: `evidence/restricted-maintenance-live-verification.json` under the
local dmserver controller root. No system password was stored.

Both forced reconciliation endpoints returned nonce-bound
`QUIESCENT_RECONCILED` with no remote process references or owned workspaces.
This proves idle reconciliation, not persistent scheduler crash recovery.
After a fresh host HTTPS 200, wiki run 38149579932 attempt 2 was admitted to
runner 74 / job 114510055413 using its exact attempt-specific labels. Results
remain pending; no production routing is enabled by this admission.

### Full backend qualification completed (2026-10-12 Asia/Shanghai)

Run 38149579932 attempt 2, job 114510055413, exact source
674cd59e829348cdeec2d3e7ad41971f36256f16 completed successfully on wikici's
fresh KVM guest. All original backend steps passed. The nine Node test summaries
report 2,736 tests / 2,736 pass / zero failures / zero skips. Runner 74 was removed
and the VM destroyed. Evidence and original logs are retained in
`evidence/wiki-full-backend-qualified.json` and `logs/wiki-full-backend-success.log`
under the dmserver control root. This does not qualify Windows or physical storage.

### Real recovery rehearsal in progress

Two dedicated push-only canary branches leave main, approval requirements,
Windows jobs, releases and budgets unchanged. A durable SQLite journal admits
one exact run-attempt-job at a time. In osvox run 38154097706 / job 114513372252,
the local scheduling worker was SIGKILLed during the real running job; the
bounded SSH lease was intentionally allowed to survive. A fresh journal reader
refused the queued wiki job while the osvox lease was unresolved. GitHub terminal
success plus independent nonce-bound remote reconciliation then released the slot
before wiki run 38154101781 / job 114513384205 began a fresh VM.

Scope: local worker death and cross-repository serial admission, not whole-host
reboot, network partition, or a qualified unattended production service. Production
routing remains disabled until the service and workflow integration are qualified.

### Live recovery rehearsal passed

Both real synthetic Actions jobs completed successfully and both ephemeral VMs
were destroyed. The persistent journal contains exactly two resolved leases and
no pending lease. Independent GitHub runner inventories were checked after
reconciliation. `evidence/live-recovery-qualification.json` records PASSED;
`controller/verify-live-recovery.py` verifies the journal and both lease receipts.
The osstack evidence gate is task_44e37321. This closes the bounded worker-SIGKILL
and cross-repository serial handoff scenario. It does not claim a deployed,
unattended scheduler service, host-reboot recovery, or production workflow routing.

Mac image pull exhausted its bounded retries while retaining verified and partial
blobs. The downloader now rotates the existing four public CDN addresses across
attempts while retaining TLS verification, pinned digest checks, and range resume.
Nine related tests and Ruff passed (Mac pilot commit 61b0b25); a single resumed
pull is running. Swift isolation remains unverified until the image is assembled.

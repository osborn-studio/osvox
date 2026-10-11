# dmserver persistent dispatch: staged implementation

This is a staged controller change, not evidence that production dispatch is enabled.
PR #92 changes only Python's hosted operating system and its accompanying cost plan.
The self-hosted routing variable remains disabled.

## Completed in this stage

- `linux_dispatch_admission.py` requires the exact repository identity, same-repository
  source, main push only (PR execution-reference binding is not qualified), approved workflow byte hash, current
  run attempt and commit, a queued Python 3.11/3.12 job, and exact run-scoped labels.
- All PR events, forks, pull_request_target, arbitrary workflow_dispatch, changed workflow bytes,
  releases, Swift, Windows and already running jobs are rejected.
- `linux_dispatch_observer.py --once` reads real GitHub state without registering a
  runner, obtaining a JIT credential, running SSH, changing routing or dispatching CI.
  A bounded 60-second polling mode is available for subsequent service qualification.
  It takes a local exclusive lock and writes private, atomic diagnostic receipts.
- Missing approval configuration defaults to deny. Cloud fallback allowance is zero.
- 28 focused tests and Ruff passed through osstack Loop; the real read-only scan of
  run 38141449740 rejected all jobs with routing disabled, as expected.
- The installed forced-SSH runtime status verified osvoxci identity, resource limits
  and an available global capacity slot. Existing failure/cancel/fallback and full
  Python matrix receipts remain valid; they were not rerun.

## Required before enabling persistent leases

1. Add durable lease journaling keyed by run/attempt/job; unknown interrupted leases
   must be reconciled against the exact runner/VM receipt, never blindly retried.
2. Exercise controller crash, reboot, cancellation, duplicate-controller exclusion,
   unavailable capacity and API failure with no leaked runner/VM credentials.
3. Verify osborn-wiki adopts the same server-wide capacity lock using a real contention
   test. osvox taking the lock alone does not establish cross-repository exclusion.
4. Deploy a trusted controller service independent of writable repository execution;
   pin workflow and controller hashes, keep owner credentials outside all guests.
5. Review a separate self-hosted-routing PR, validate required-check behavior, obtain
   merge approval, then enable the flag and observe three real PRs. PR #92 alone is
   not this activation.

Mac Swift qualification remains independent: pinned macOS OCI download resumed from
existing partial files on October 11; no guest has passed isolation or toolchain
acceptance yet. Native Windows and existing publication workflows stay unchanged.

Admission is not yet an execution authorization: PR merge-ref workflow resolution
and token/permission context must be independently bound before a lease can be
issued. Future routing must also keep rejected forks from entering the self-hosted
queue; a deny-only controller with a global routing flag would leave them waiting.

Fable 5.1 firstParty challenged this observer in 90 seconds. Its findings were
not treated as approval. PR events are now denied, nullable metadata is rejected,
GitHub hostname/environment are pinned, config parsing is inside error handling,
private temp files use exclusive/no-follow creation, and duplicate observations
are collapsed. Remaining production work includes dependency-closure pinning,
per-run API-error isolation and service crash/restart qualification. No persistent
production dispatcher or routing flag was enabled.

## Crash-journal increment

`linux_dispatch_journal.py` durably records the registration intent before any
external operation. Unresolved leases quarantine the single slot across restarts.
Five tests passed, including real SIGKILL of local subprocesses before and after
registration recording, SQLite integrity on restart, duplicate scheduling denial
and incomplete-cleanup-proof rejection. These are host journal tests, NOT a remote
VM hard-crash cleanup pass. The journal is not wired to production dispatch.

Read-only dmserver inspection found only osvoxci in the osbornci group and no wiki
runtime directory. Cross-repository production contention cannot yet be called
passed. The installed root-owned runtime also needs a reviewed administrator update
before new reconciliation commands can run; sudo remains password-gated.

# Mac VM and GitHub lease reconciliation candidate

This local candidate extends PR #96's VM ownership primitive. It does not
install a launchd service, register a Runner, or enable Swift routing.

The caller must hold the existing absolute Mac capacity lock for the entire
call. Use a dedicated private Mac lease journal; never pass the active Linux
journal. Run recovery before admission even when routing is disabled or
admission configuration is invalid.

`macos_dispatch_reconcile.py` reconciles only osvox `swift-build` leases and
runner group 3. It first stops/deletes only durably bound VM instances. It then
requires an exact terminal run/attempt/job, unambiguous Runner ownership,
non-busy state, independent direct Runner lookup/removal confirmation, and
independent process absence before releasing capacity. It never cancels a
workflow run, and therefore does not cancel sibling Windows jobs.

Adapter requirements:

- GitHub transport must return `None` exclusively for HTTP 404. Authentication,
  transport, rate-limit and malformed-response failures must raise.
- Inventory requests must return complete pages. Ten full pages quarantine
  instead of treating truncation as absence.
- The process checker must independently check the owned Tart/launcher process
  identities, not merely the VM directory or a stale receipt. Return literal
  `True` only after absence is established.
- VM cleanup now requires a per-name process-absence callback before deleting
  a stopped instance or recording absence. An unfinished clone process blocks
  cleanup even if the inventory is temporarily empty. Omitting the callback
  fails closed.
- Workspace absence requires its own independent callback; the coordinator does
  not manufacture this proof from VM inventory or process absence.
- VM callbacks obey the reviewed PR #96 ownership and stop/wait contract.
- Callers record exceptions as operator-visible quarantine with the exact lease
  key, never credentials. Recovery must not retry registration or execution.

A registration response lost before recording its ID can be recovered only
from the exact randomized name in the expected group. No matching Runner is
not proof that the in-flight registration will never complete; that state
requires operator reconciliation. A launched job cancelled before assignment
also remains quarantined rather than weakening assignment validation.

The tests exercise simulated adapter failures with real on-disk journals.
They do not constitute a real GitHub persistent-service recovery qualification.
Remaining gates are the immutable host/API adapter, persistent launchd loop,
complete Opus audit, and service-owned GitHub crash/cancel/success evidence.
Existing Windows verification, releases, approvals and budget remain unchanged.

## Local evidence (2026-10-12 UTC)

- 132 controller tests passed; Ruff passed. Includes a regression where an owned
  VM reappears after an earlier cleanup/API failure: the lease stays quarantined.
- osstack task `task_cca1a589` passed in the dedicated operations evidence
  workspace; that workspace's non-Git diagnostic is expected and retained.
- Requested Claude CLI `--model claude-opus-5-5`, bounded at 180 seconds.
  The audit timed out with no completed JSON result. Actual canonical model and
  provider could not be verified; **no audit approval is claimed**. The final
  fresh-inventory regression was added after that attempt and also awaits review.
- No push, new cloud CI, installation, routing change, or budget mutation.

## Recovery remediation (2026-10-12)

The completed Opus audit initially rejected the local candidate because workspace
absence was asserted without observation and an orphaned clone could finish after
VM absence was recorded. Both gaps now have explicit callbacks and regression
tests. The exact revised recovery/API candidate passed 149 controller tests and
Ruff. A completed re-audit approved **code safety only**, with actual
`canonicalModel=claude-opus-5-5`, `provider=firstParty`. This supersedes the earlier
timed-out audit for these files; it does not approve a future launcher or service.

`macos_github_api.py` provides a bounded allowlisted transport. Only HTTP 404 on
an exact direct runner lookup maps to `None`; job/group 404, auth, rate limits,
transport failures and malformed responses raise. Registration bodies use stdin,
and response/error bodies are not logged. Real read-only group inventory and a
direct missing-runner lookup verified the installed `gh --include` format.

Recovery intentionally stops an orphaned owned VM even if its job is still in
progress; that interrupted job may subsequently fail. Never invoke recovery on
an active controller's lease without holding the shared capacity lock. Unknown
registration and assignment mismatches remain operator quarantine; do not edit
journals manually or manufacture receipts to reuse the slot. A resolved exact
job key is never replayed; a legitimate GitHub rerun has a new attempt/job key.

Raw audit and API evidence is in the dedicated operations directory
`/Volumes/AIMATE_WORK/CI/osvox/controller/mac-fleet-integration-20261012`.
No full live-service or Studio VM qualification is claimed.

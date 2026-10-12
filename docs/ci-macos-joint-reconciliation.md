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

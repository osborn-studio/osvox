# Post-fix audit closure, 2026-10-06

The previous160second monolithic recheck timed out and remains NOT PASSED. It was
replaced by three narrower completed static reviews, not another identical retry.
All used actual CLI2.1.291, canonical claude-sonnet-5-5, firstParty; exact modelUsage
and review text are retained in the adjacent JSON files. No model ran tools/tests.
Queue/composer reviews began from21cda2f; composer also saw the evolving Git hint
increment. Final review saw repaired relevant excerpts and new Git/admin source.
It does not claim whole-file/whole-product coverage for excerpts it did not see.

| Finding | Disposition and executable/source evidence |
| --- | --- |
| H1 project denial starvation | CLOSED: only403 PROJECT_DENIED is per-item rejected; TARGET_DENIED remains systemic. Swift fixtures retain rejected original and submit next valid input; target denial stops after first. |
| M1 recent preference clobber | CLOSED: only explicit Picker setter writes preference; no-op value rejected, refresh/reset never writes. Compiled view; actual installed Picker interaction remains GUI gate. |
| M2 async Polish/navigation | CLOSED by completed composer review: generation + unchanged-text checks after await, disappearing composer rotates generation; captured conversation/account rejects mismatched send. Full build passes, no real LLM call or live GUI race claim. |
| M4 duplicate labels/IDs | CLOSED: fetch rejects duplicate IDs; labels include name, slug and ID. Server catalog filters authenticated organization, then each org/id pair is unique. No global ID uniqueness is required. |
| M5 unknown/frozen display | CLOSED: nil attribution stays nil, begin syncs displayed ID from frozen snapshot; frozen draft is not reset by catalog failure/refresh. Draft-freeze harness tests selected/unknown. |
| M6 actor/destination drift | CLOSED: idempotent ContextProjectDraft.begin; catalog captures and rechecks both profile and credential scope around await; group submit requires nonnil frozen credential scope and passes it to enqueue. Enqueue validates actual scope/verified legacy alias before persistence. Harness changes actor during GET and before enqueue; attempts are rejected. |
| L1/L3 cancellation/group fetch | CLOSED: cancellation checks preserve data and loading ownership; group-only guard before network. Compiled source, not audible GUI acceptance. |
| L2 identifier newline | CLOSED: full-range Swift match for project IDs/slugs/event/message IDs. Synthetic event/message trailing-newline rejection and Python catalog ID/repository newline tests pass. |
| L5 downgrade attribution loss | CLOSED: attributed queue writes v2 object; legacy array decoder rejects it. New client restarts with exact snapshot, no automatic rewrite by older app. Harness tests decode/restart/conflict. |
| Legacy pending dedupe | CLOSED: current or verified legacy scope matches before enqueue; compare text/project, not renewed scope string. Harness re-enqueues before flush, count unchanged; changed text throws conflict. |
| Actor changes during accepted POST | CLOSED: save acceptance under original item.scope only, never current actor; new actor sees no receipt, returning original actor consumes durable receipt without another POST. Synthetic actor-switch202 test passes. |
| Git/admin new surfaces | Final static review found no blocker; real synthetic Git/worktree/submodule fixture and13 Python admin tests pass. No remote network/script invocation or permission write. |

Final review conditional checks resolved by source plus executable evidence:
- flush is serialized (`flushing` guard); receipt cap and existing receipt check
  occur before POST, and refresh only updates existing rows. Actor-switch receipt
  therefore cannot add a duplicate beyond the pre-request cap. If private receipt
  persistence fails, the original remains; write-fault harness explicitly checks
  retry relies on server idempotency, never claims a confirmed durable receipt.
- original/legacy-scope flush checks its receipt before network; legacy rotation
  and actor-return202 fixtures cover both paths.
- account-key change and empty draft reset the binding; signed-out attempts with
  nil credential scope fail and instruct the user to clear/restart after login.
- operator preflight closes SQLite via contextlib.closing; it writes no database
  contents. Read-side SQLite WAL sidecars may occur, stated in operator guide.
- importing context_projects only defines the Pydantic model/validators, no I/O.

Not closed: raw retained queue operator reconciliation/archive, project receipt
echo/rollout recovery, automatic IDE root integration, real team provisioning,
installed GUI/VoiceOver/microphone/two-member/two-device and formal release gates.
Double Enter may start redundant polish calls, though generation prevents duplicate
send; model-call coalescing remains a small efficiency debt. No production changes.

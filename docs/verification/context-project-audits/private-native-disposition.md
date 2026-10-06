# Mounted private native consumer audit disposition

Scope: actual mounted private inbox/client and temporary derivative consumer;
not durable capture, publication, production activation, GUI or VoiceOver approval.
Tools-disabled bounded Claude CLI used explicit `--model claude-sonnet-5-5`.
Each complete JSON's actual modelUsage/canonicalModel/is_error/result is checked.
Initial/final/postfix reviews refer to successive snapshots, not the final tree.
The last closed review narrows to lifecycle/privacy/in-flight repairs.

| Finding | Repair or limitation |
|---|---|
| Gate response resurrects an invalidated draft | draftEpoch captured before await; stale epoch/generation rejected; executable invalidation and suspend tests |
| Filtered reload clears unknown write | immutable original event/body/path/revision/scope retained; only explicit same-request retry or warned discard; empty reload regression |
| Retry races original request after suspend | writeInFlight survives suspend/reset until actual task settles; mutation/retry guard; continuation-controlled real production state test |
| Search/editor text visible after suspend | clear query/tag/window/source/editor/draft; inputEditorEpoch rebuilds input TextEditor and private search TextField; draftEditorEpoch rebuilds derivative editor |
| Old editor undo survives string clear | rebuilding view identities on replacement/suspend/reset/save/invalidation; actual GUI/Cmd-Z/VoiceOver remains unverified; no clipboard/system-memory-erasure claim |
| Invalid local tag creates unrecoverable unknown | enter unknown only if PendingWrite exists; locally rejected body produces no transport and no unknown lockout |
| No way out of permanent conflict | warned inline discard/reset drops only local request evidence, never server records; known duplicate retyping risk and lack of persistent ledger remain |
| Missing metadata in mutation ACK | event/id/revision/text/tags/project/repository, unchanged createdAt, revision-time order and five-minute future bound validated |
| Client clock excludes just-created input | window padded five minutes; clock mismatch cannot be fully solved by client; list never proves absent write |
| Old plaintext editing after failed source read | clear visible text/editor/derivative and rebuild editor; preserve only minimal owner withdrawal reference |
| Drop withdrawal reference when list hides source | intentionally not adopted: revoke-safe owner withdrawal must remain reachable; original snapshot label and CAS guard retained; filtered list is not authority proof |
| Query changes between pages | next page disabled until explicit reload; search snapshot pinned |
| Parse/memory caps | item count checked before map, body128KiB/response4MB; input/query edits above8192/128 scalars rejected with inline notice; draft300K cap before gate leaves sources intact |
| Draft overflow falsely shown as permission failure | precompute bound before request; dedicated too-large state, no source wiping or network call |

Conditional hypotheses are not observed bugs: actual backend create returns200,
explicit unassigned fields are null, eventId and tags are preserved verbatim.
Lowercase UUID/Set comparison are defensive. Withdrawal replay is idempotent;
a committed PUT retry can stay409/unknown and need review/discard. Runtime
reference checks are snapshots, not atomic future publication proof. Native
OS/network reconnect cannot be promised impossible; no app auto-replay occurs.

Unfinished: persistent private drafts/offline request ledger, source project picker,
retention/quota reclamation, code evidence, explicit sharing/publication, live
activation and actual GUI/VoiceOver/multi-member/multi-Mac acceptance. Volatile
input loss on closing/background is disclosed; this is not durable offline save.


Final scoped review found no blockers, plus remaining pager-reset/editor-warning
inconsistencies. After that snapshot, failure paths were unified through
clearList(), query warnings reset on load, and failed source checks now hide unsaved edits in a volatile recovery record with
same-identity fresh-source validation before restoring them; saving stays paused.
A subsequent small recovery audit reviews that behavior separately. Those narrow final repairs are covered by real
production Swift regressions/build; they were not re-submitted as a new full
model audit. Time-parser force unwraps after DTO decoding rely on immutable
fields with already-validated dates; generated window dates are guarded before
use. Editor/search undo rebuilding is implemented but GUI Cmd-Z behavior is
still unverified. No GUI or memory-erasure claim follows from the static review.


The narrow recovery audit found no confirmed blockers but could not see complete
load/reset context. The final code additionally stores originalScope explicitly
in recovery and checks it before any restoration I/O, then still uses scoped
pre/post-await checks. Existing-source metadata must also match the original
createdAt/revisionChangedAt, not just revision. Those small hardening repairs
were independently exercised after the audit: A→hidden recovery→B denied without
transport→A restores; changed original revision cannot be restored. No new full
review or GUI acceptance is implied by the supplementary regression.

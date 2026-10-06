# Durable original private requests: bounded recovery increment

## Delivered behavior

The production private inbox now supplies a dedicated encrypted request store.
Before HTTP, it persists the exact original event, mutation nonce, path, method,
body, expected revision, and opaque identity/service scope. Save failure sends
nothing. A rename followed by parent flush failure is distinguished: the
installed ciphertext is retained as unknown and no HTTP follows. A successful
server response must be durably marked confirmed before clearing the editor or
allowing a different request. A failed finalization retains the original request.

`VoxAgentPrivateContext/Requests` is outside general chat/Git/Notion exports.
It uses its own add-only Keychain AES-256 key and scope-bound AES-GCM AAD,
private files/directories, no-follow descriptors, nonblocking process locking,
bounded authenticated reads, atomic replacement, file and directory flushes.
An unresolved request cannot be replaced by a different body. Corruption, wrong
key, unavailable Keychain or missing key with ciphertext fails closed and
preserves the previous bytes. Store initialization does not read disk/Keychain.

Recovery is explicit: offline staging keeps original text hidden; online verify
performs fresh owner-scoped GETs. It never automatically replays a mutation.
An explicit retry first verifies fresh state and then sends the identical original
request only. Account/service/generation changes deny transport or late reveal.
Foreground departure clears pending/staged plaintext for the production store.

Edits and withdrawals carry an optional additive `requestId` (new native clients
always supply it). The server binds it transactionally to actor/org, original
record, exact body, expected revision and accepted immutable historical revision.
Same-request retries return that historical receipt without reverting later
changes; different bodies or records using the nonce return conflict. New nonce
withdrawals cannot claim another device's withdrawal. Read-only event/nonce proof
is not a current citation authorization; current project/revision gates still
apply. Not-observed is a point-in-time result, **never proof of non-commit**.
Source DTOs remain compatible; legacy callers may omit the nonce.

## Actual independent verification

Initial osstack task `task_f493beae`, run
`run_382c6ecb-e639-4cff-aeec-3132de86ea19` completed with 52 Python cases.
After the subsequent audit repairs, task `task_8aca2eff`, run
`run_11fab765-bdec-4875-b1cb-5dde0805cfdc` completed with 53 cases. Both
STATE and command logs were read; this is not an inference from the outer exit.

- 53 Python private API tests passed after the historical-create/terminal repairs, including same-nonce concurrency,
  differing-body/record conflicts, immutable proof triggers, owner/org isolation,
  default-off/Origin/query rejection and late feature/account/credential denial.
- Actual production Swift private consumer/store harness passed: write-before-HTTP,
  process-restart recovery, same-original replay, wrong scope/key/corrupt ciphertext,
  replacement/parent-flush failures, failed confirmed write, stale/mismatching
  nonce, historical accepted receipt, and lifecycle hiding. Isolated synthetic
  directories and injected keys/HTTP were used; no real Keychain/network/history.
- Actual InputBackupClient synthetic queue harness, full SDK26.5 macOS build,
  Ruff and diff checks passed. CLT linker search-path warnings remain; build
  success is not installed GUI, VoiceOver, microphone or device acceptance.

Prior CI HEAD `925d49b11181b352e5bc40c46675f0c8fddb284b` was independently
read after completion: seven successful jobs and mobile-test failure. It is not
CI evidence for this new increment. S00 still blocks release: two unpatched
mobile high-severity roots; no waiver, forced upgrade or disabled audit.

## Explicit unfinished gates

This increment is not complete private capture or release. Typed-but-unsubmitted
input remains volatile. Confirmed ciphertext retains its encrypted original body
until the next request replaces it. The later authenticated archive/undo escape
path is implemented (context-private-archive.md); retention/reclamation, archived
history browsing and missing-key/corruption operator recovery remain unfinished. A newer conflict or corrupt record can block that scope intentionally.
Hidden memory clearing is not disk deletion or server withdrawal. One saved
request per scope is not a queue. Keychain/disk work remains synchronous on the
UI actor and requires timing/permission acceptance. The same-user/root adversary
and parent-directory substitution limits of the draft store also apply.

The backend remains default-off. No production enabling, installation, real
Feishu calls, user data deletion, merge, GUI/VoiceOver or real Keychain pass is
claimed. P01 stays IN_PROGRESS; publication/team/device acceptance remains open.


Audit-driven repairs are verified by task_8aca2eff /
run_11fab765-bdec-4875-b1cb-5dde0805cfdc and task_fe31f3dd /
run_0a747707-1129-44a1-bbcd-642af8fef8db; both STATE records and logs
were read. The initial task_fe31f3dd attempt failed (duplicate injected credential
revocation hook), then passed after a one-shot fixture repair. Three actual
Sonnet5.5 results and scope/residual dispositions are retained in
context-project-audits/private-requests-disposition.md. NOT READY is retained for
the whole feature. Original creation proof now uses revision1 without reverting
later edits; terminal sources never re-expose historical body through recovery.
Late identity proof refers to status reads, not an atomic write permission lease.

The existing Keychain helper uses macOS's default file-based implementation.
No effective AfterFirstUnlockThisDeviceOnly/data-protection semantics or signed
app real-Keychain acceptance is claimed; shared legacy queries were not changed.
Filesystem flush failure is explicit and fail-closed; no durability downgrade.

Final native guard/timestamp/durability-copy verification: task_512888c0 / run_1cd137e3-031f-4de4-b9bd-909bb0a7aca2 passed the production private request/store harness, full build and Ruff/diff. STATE/log read after completion.


Later explicit authenticated-original archive/undo and typed HTTP diagnostics are
implemented in context-private-archive.md. This supersedes the absence of an
abandon escape path for valid decryptable pending records. Corrupt/missing-key
operator recovery, full historic browsing and retention remain unfinished; there
is no automatic archive, purge or non-commit classification.

### Active request allocation contract — 2026-10-06 implementation slice

Root Requests allocation will be bounded to64 recognized active scope snapshots,64,000,000 combined bytes of recognized active ciphertext and encrypted decision files, and256 direct entries including lock/Archived/foreign/orphans. Archive has its independent64-copy/64MB limit. Count/type/size checks occur under existing process flock before mkstemp/rename; no automatic deletion, key replacement or migration. Existing above-quota ciphertext remains readable; new mutation can pause. Exact same unknown pending save only reflushes existing bytes and does not allocate. Confirmation that cannot persist remains unknown, never acknowledged optimistically. Capacity status must retain current editor and send zero requests for a refused initial save. Synthetic count/byte/entry boundaries and current-scope replacement required before commit.

Implemented root allocation contract above, plus explicit archive destination flag and strict filename end anchors. Final osstack task_666adcc1/run_094646e3-025f-475b-b730-aa348f525876:2316 actual expect assertions, full macOS build/Ruff/diff pass. Exact63scope/255entry/64MB success, unsafe sibling refusal, copy-without-decision retention and Inbox ack-then-capacity unknown preservation covered. Quota metadata uses checked descriptor sizes, not whole sibling reads. Full initial/final actual Sonnet5.5 JSON and dispositions retained in context-project-audits/request-root-*. Root full prevents release decision too; explicit operator inventory/reclamation/key-loss recovery remains debt, no automatic deletion. No real Keychain/GUI/tenant acceptance; VoiceOver specialist acceptance DEFERRED by user, not PASS.

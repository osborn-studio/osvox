# Explicit encrypted private drafts: save and recovery

Implemented in PR82; not deployed or installed. P02 remains IN_PROGRESS.
The private backend remains default-off. No live tenant/model or production
configuration changed. All examples/test plaintext are synthetic.

The mounted private inbox now offers three deliberate actions: verify and save
(or replace) the latest draft locally, stage a saved draft offline with its text
hidden, and validate its original source revisions online before restoring it.
A saved draft cannot overwrite a newer live editor. Revision change, withdrawal,
permission loss or network failure prevents reveal. Leaving foreground clears
staged plaintext and visible draft; the encrypted file persists. There is no
automatic capture, publication, Feishu backup, export or clipboard action.
Only ID/revision references are sent for validation; saved draft text is not sent.

## Storage and identity

AppState owns the store; construction does not create files or access Keychain.
The scope is the existing opaque identity/origin/target attribution hash, derived
from Feishu app/tenant/org/user and the configured endpoint/target. Same-user SSO
renewal preserves scope; identity or service change cannot silently migrate drafts.
The single latest record per scope contains version1, scope, text, original
ID/revision references and savedAt, authenticated and encrypted with AES-256-GCM.
A fresh nonce is generated for each save. The schema and scope also bind the AAD.

Storage is outside generic chat/Git/Notion export paths:
`~/Library/Application Support/VoxAgentPrivateContext/Drafts/<scope>.v1.aes`.
The parent is0700 and files0600. The installation key is stored through strict new secure-scalar helpers in
KeychainService under `vox_private_context_drafts_aes_v1`; it is not committed,
logged or persisted beside ciphertext. Only errSecItemNotFound allows creation;
denied/locked/other failures throw, no legacy JSON fallback is read, and SecItemAdd
refuses duplicate keys rather than updating them. Missing, denied, corrupt or changed keys
fail closed. Before replacing an existing file, the old ciphertext must decrypt
with the current key and validate its schema/scope; no silent key-loss overwrite.

An owned private nofollow lock file provides a nonblocking OS flock across store
instances/processes before key creation and replacement. A held lease causes a
retryable local failure, never an alternate key or plaintext fallback. Reads use
O_NOFOLLOW/O_NONBLOCK/O_CLOEXEC and descriptor ownership/type/link/mode/size checks.
Strict schema, unique1..100 references,300K scalar text and2MB ciphertext bounds
reject unknown versions, tamper and oversized files before display.

## Atomicity and failure meaning

Save snapshots text and references together before awaiting the current source
gate; generation, draft epoch and owner are checked after it. Temporary files
contain ciphertext only. The store writes a private same-directory temporary,
fsyncs and requests F_FULLFSYNC, renames atomically, then fsyncs/F_FULLFSYNCs the
parent. A synthetic probe on this Mac returned0 for all four sync operations.
Filesystem/hardware guarantees vary: this is best effort, not a power-loss proof.
If rename succeeds but parent flush fails, save is unconfirmed and the new file
may already be present; the UI tells the user to reload, never guarantees that
an earlier file survived. Unsupported full-sync support also reports failure.

## Actual verification

osstack task_ca9f7d1a / run_25a06dd8-9519-4cf1-b42f-6e29555b6f27 passed three
actual production Swift harnesses (private inbox/client/store, weekly source
consumer, backup queue/receipt client), full SDK26.5 macOS compilation and
Ruff/diff checks. The unchanged Python backend suite was not recounted.
Tests inject an in-memory key provider and isolated temporary directory; they
never access real Keychain, tenant, user history or backup outbox.

Regression cases: constructor zero-I/O; random nonce; file/directory permissions;
locked/error read causing zero key writes;
replace failure preserving old bytes and cleaning encrypted temporary; missing
and wrong key refusing overwrite; held OS lease; encrypted unknown schema/extra
fields; tampered cipher; cross-scope AAD substitution; denied key; unsafe mode,
symlink directory and hard links; source gate before save; suspended save avoiding
writes; offline staging hidden; background clearing staged text; false gate,
other identity and invalidated epoch denying reveal; fresh gate restoring edited
text; existing live draft preventing reveal overwrite. Final snapshot/live-editor guard repairs passed osstack task_95ee798b /
run_a03a20ff-5df7-4e9a-844c-a8788a29087d (private harness, full build, Ruff/diff).
Detailed static review
metadata/findings are in context-project-audits/private-drafts-disposition.md.

## Remaining gates and limits

No installed GUI/Cmd-Z/VoiceOver or real Keychain permission acceptance is claimed.
The OS can still copy visible text; ciphertext does not erase process memory or
protect against an actor with the same OS account/root. Parent-chain substitution
and external Keychain mutation by a hostile same-user process are not prevented.
One explicit save replaces the previous draft; there is no revision archive,
retention/deletion UI, quota reclamation or key export/recovery. Lost keys cannot
be recovered from ciphertext. Local operations are bounded but synchronous on
the UI actor and may briefly wait for Keychain/storage.

Unsubmitted private input remains volatile. The later submitted-request increment
(context-private-requests.md) now persists uncertain original mutations in a
separate encrypted namespace; this derivative draft store is not that ledger. Personal project choice,
code evidence, explicit report review/share/publish, backend activation, two-Mac
acceptance and final release remain separate unfinished work.

Apple reference: [Reducing disk writes](https://developer.apple.com/documentation/xcode/reducing-disk-writes).

Final strict-key verification: osstack task_eae5bf52 / run_1b978ef7-c531-405a-92bf-f4ba74670eb1 reran all three native harnesses, full compile and Ruff/diff successfully. Native GUI tool reported Mac locked; GUI/VoiceOver remains unexecuted.


## 2026-10-06 storage reliability increment

Draft wire schema, existing key identifier, AAD and destination are unchanged; existing authenticated version1 records remain readable. Adds static intermediate ancestor owner/directory/no-group-other-write checks, durable first-create directory+parent chain, full chain reflush on interrupted creation retry and identical-snapshot reflush without resealing. New writes are bounded to64 recognized scope files,64MB encrypted snapshot bytes,2MB per snapshot,256 direct entries. Directory traversal now streams via checked directory fd/readdir and stops on the257th entry instead of allocating an unbounded array. It never traverses child directories or automatically removes user/foreign/orphan files. Exact-scope replacement at the scope cap is tested. Capacity has a distinct inline status retaining the visible draft and existing ciphertext. Rename-before-parent-flush failure is `.installed`; the existing UI honestly says encrypted content may already have been replaced. Only failed-operation staging is cleaned; after successful rename, its old temporary name is not unlinked.

Scoped first-party Sonnet5.5 result/actual modelUsage and disposition are in `context-project-audits/draft-stream-sonnet.json` and `draft-durability-disposition.md`. General90s review timed out and was not passed. Scoped review is not full product acceptance. Final Loop evidence follows after actual log/state inspection.

Remaining: unsupported filesystems failclosed, orphan/corrupt/key-loss operator recovery, retention/reclamation, signed real Keychain ACL, installed GUI/VoiceOver/second-device, private weekly completeness/publication and default-off activation. No automatic key reset/cleanup, tenant calls, installation or production enablement performed.

Final isolated acceptance: osstack `task_c3dbe539`, `run_66b0039a-dfaa-4792-8d98-c366351ab215`, loop `loop_2e9cd0fa-2a95-4989-a84c-44093a19192d`. The complete final state and log were read: execute and diff verifier exit 0; 638 actual `expect` assertions (not 638 independent test cases), full macOS build and Ruff passed. Evidence: ignored local `build/context-projects/DRAFT-RELIABILITY-ACCEPTANCE-20261006.{json,log}`. Earlier case-only `PRIVATE-DRAFT-FINAL` naming collided with a historical state on this case-insensitive filesystem; that mixed state is not used as final acceptance. No backend, network, real Keychain, chat-history or backup writes were exercised. GUI/VoiceOver and real-device acceptance remain pending.

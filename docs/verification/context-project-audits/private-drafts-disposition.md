# Private draft persistence static review disposition

Three bounded, tools-disabled Claude CLI reviews explicitly requested
`--model claude-sonnet-5-5`. All three JSONs report sole actual modelUsage and
canonicalModel `claude-sonnet-5-5`, firstParty, is_error=false and substantive
results (private-drafts-sonnet.json, private-drafts-final-sonnet.json,
private-drafts-key-sonnet.json). These are static snapshots, not model-executed tests or GUI acceptance.
Initial review saw the store and save/stage/reveal/review methods. Follow-up saw
the full private state and store, not the HMAC implementation, Keychain service
or full UI. The final strict-key follow-up includes secure helper/query dependencies and the
full state/store; it finds no release-blocking defect in that supplied scope.
Narrow final wording fixes were independently compiled; no
claim that the model audited the complete final tree.

| Finding | Disposition |
|---|---|
| fsync alone lacks media flush | file and parent request F_FULLFSYNC; synthetic local probe all returned0. Best-effort only; post-rename failure may already replace ciphertext and is unconfirmed |
| Reveal replaces a newly created live draft | !hasDraft guard; same guard on stage; buttons disabled; actual model regression retains live edited text |
| Scope drift while reveal awaits | identity/scope/generation/draft epoch checked before reveal; scoped transport already checks identity around I/O |
| FIFO can block before fstat | O_NONBLOCK/O_CLOEXEC/no-follow and descriptor regular-file checks |
| Wrong/replaced key destroys older file | decode and validate original encrypted draft under current key before replacement; missing/wrong-key byte-preservation regressions |
| Staged plaintext survives foreground loss | suspend/reset clears it; encrypted saved file remains |
| Multiple instances create competing installation keys | owned private nonblocking OS flock before creation/replacement; held-descriptor lease regression blocks competing store without overwriting |
| Edited text differs from save snapshot after await | setDraft refuses edits while busy; final text/reference equality against snapshot required; direct mutation regression refuses write |
| Staging discards live edits | !hasDraft in model and disabled native buttons, live-editor preservation regression |
| Child inherits temporary/directory descriptors | FD_CLOEXEC on mkstemp, O_CLOEXEC on parent descriptor |

Supplementary repair: strict secure lookup now returns nil only for
errSecItemNotFound and throws on denial/lock/error/malformed values; no legacy
credentials.json fallback. Creation uses SecItemAdd only (duplicate fails), never
SecItemUpdate. Synthetic thrown-read test asserts zero key writes; missing-key
creation/readback and existing-cipher preservation also pass. Real Keychain
permission/lock behavior remains unexecuted.

Residuals: when any non-lock file exists, regeneration is forbidden. External same-user key/path
mutation is outside the confidentiality threat boundary. Operations run bounded
synchronously on the UI actor and storage full-sync/Keychain may stall. Corrupt
or wrong-key ciphertext deliberately blocks replacement; no destructive recovery
or deletion UI is implemented. Retention/key export/offline mutation ledger and
installed GUI/VoiceOver/real Keychain remain pending.

Final independent verification: osstack task_95ee798b /
run_a03a20ff-5df7-4e9a-844c-a8788a29087d passed the expanded production Swift
private inbox/client/store harness, full SDK26.5 native compile, Ruff and diff.
Prior task_ca9f7d1a / run_25a06dd8-9519-4cf1-b42f-6e29555b6f27 also passed the
unchanged weekly and receipt queue harnesses. The final button-disable-only
change was separately compiled. No live tenant, actual Keychain, history/outbox,
production configuration or user record was touched.

Final strict-key osstack task_eae5bf52 / run_1b978ef7-c531-405a-92bf-f4ba74670eb1 passed all three native harnesses, full build, Ruff/diff. No real secure items accessed.

Final review residuals retained honestly: no confirmed discard/retention flow;
key loss/corrupt ciphertext blocks saves; orphan encrypted temporary files after
crash are not swept; absence and unreadable share a generic status; synchronous
Keychain/full-sync UI performance and re-signed app secure-item behavior need
actual acceptance. Source-check failure intentionally hides unrelated unsaved
input in existing scoped volatile recovery, never sends or deletes it. The
English post-rename failure copy now matches Chinese (replacement may already
have occurred). No production release or GUI pass is implied by the verdict.

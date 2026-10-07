# Private request recovery static review disposition

All three retained JSON results are completed first-party static reviews, sole
modelUsage/canonicalModel `claude-sonnet-5-5`, `is_error=false`. They are not
executed tests. First and second verdicts are **NOT READY**; the third limited
repair review found no new proof blocker but requested four fixes/confirmations.
The private feature remains not release-ready; no scope-wide audit pass is claimed.
The second wrapper initially had a Python quoting SyntaxError; that failed launch
was not counted. It was repaired/compiled before the actual model result.

| Finding | Actual disposition |
| --- | --- |
| Installed cipher followed by parent flush failure | Typed installed failure preserves unknown, zero HTTP; injected test passed. Inline durability error now names storage verification, with no relaxed flush fallback. Current isolated synthetic saves pass; unsupported volumes remain fail-closed. |
| Unknown edit/withdraw falsely confirmed by matching current text | Independent persisted requestId maps to exact actor/org/body/record/revision and immutable historical proof; same nonce concurrency/idempotency and changed-body/record refusal tested. |
| Create current row fails after later edit | Owner event GET now reconstructs original revision1 for a nonterminal source. Legacy POST replay keeps current-row compatibility. Native GET-first confirmation uses original history; terminal/hidden source intentionally cannot finalize old create. |
| Old body re-exposed after withdrawal | Historical edit proof/replay now returns current bodyless terminal metadata when current is withdrawn. No old text is returned; project revocation still denies create/edit proof. Dedicated withdrawal proof permits minimal owner terminal acknowledgement. Test covers proof GET and replay, while current state remains terminal. |
| unsubmittedRecovery duplicate path | Staging/restoration block it and confirmed acceptance clears it. Stage/restore additionally require pendingWrite nil; writeUncertain with no memory pending after foreground hiding is deliberately allowed so explicit durable reload works. Harness covers this lifecycle and blocks volatile recovery staging. |
| Timestamp force unwrap | Acknowledgement uses guarded parsing; original create stamps created/changed from the same now value. Source decoder already validates dates, but acknowledgement now also refuses malformed reference dates without crashing. |
| Plain lock/deadlock | Actual runtime identity_lock and journal.auth_lock are RLocks, not hypothetical plain Locks. Event proof checks fresh identity/feature inside those locks. This is a read-response guarantee, not an atomic write-permission lease. |
| Confirmed label | Ordinary and recovered acknowledgement now use 'confirmed and saved locally', without claiming a separate readback happened. |
| Keychain accessibility guarantee | Claim narrowed: existing helper targets the default macOS file-based Keychain. AfterFirstUnlockThisDeviceOnly assignment alone does NOT establish data-protection/device-only semantics. Strict add-only readback is retained; shared old-key queries were not changed or migrated. Real signed-App/ACL/permission acceptance is pending. |
| Unrecoverable unknown scope lockout | Still open: typed server error classification plus user-reviewed non-destructive archive/abandon/key recovery is needed. No 404/409/503/not-observed was reclassified as non-commit; no ciphertext/user data was deleted. |
| Main-actor I/O, retention and lock contention | Still open: synchronous bounded disk/Keychain operations, per-instance NSLock plus nonblocking flock can cause transient refusal; confirmed ciphertext stays until replacement. No full durability/latency/retention release pass. |

The request fingerprint is unsalted SHA-256. The database also retains immutable
plaintext source revisions; it is not a cryptographic protection boundary against
DB readers. Low-entropy fingerprint guessing and database retention need the
separate at-rest/retention policy. Original-history proof after an edit is an
explicit owner-only historical submission check, not 'edited text erases history'
or current citation permission. Withdrawal suppresses bodies in API recovery;
it does not erase SQLite/WAL/backups.

Apple references actually read from their Markdown documentation:
[kSecAttrAccessible](https://developer.apple.com/documentation/security/ksecattraccessible)
and [TN3137](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains).
These distinguish file-based defaults, data-protection targeting, signed access
groups and existing-item compatibility. No unexecuted real Keychain test is claimed.

Final full affected validation after historical/terminal repairs:
task_8aca2eff/run_11fab765-bdec-4875-b1cb-5dde0805cfdc and replayed
task_fe31f3dd/run_0a747707-1129-44a1-bbcd-642af8fef8db passed 53 Python
cases, two production Swift synthetic harnesses, full SDK26.5 build and Ruff/diff.
Earlier task_fe31f3dd first attempt failed: new historical reconstruction called
the injected own() hook twice, causing a second credential-revoke assertion.
One-shot hook fixed the test to revoke once; the endpoint must still reject its
late read. Failed STATE/log were retained, not described as passing.
Final native guards/status copy are verified separately in the delivery evidence.

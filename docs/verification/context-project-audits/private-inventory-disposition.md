# Inventory static review disposition

Review source: private-inventory-sonnet.json. Actual canonicalModel/modelUsage claude-sonnet-5-5, firstParty, is_error=false. Tool-less static review; not a runtime security or recovery pass.

| Finding | Disposition |
| --- | --- |
| 1 Ancestor pathname TOCTOU | Unresolved limitation. Descriptor-relative entry stat protects entries, not concurrent ancestor replacement. Operator guide explicitly states this; do not use under a hostile same-user directory writer. |
| 2 Orphan/foreign entries silently green | Fixed: either causes ACTION_REQUIRED and exit 1; no cleanup. |
| 3 Name-only exemptions and orphan bytes | Partial: all names consume entry bound; foreign/orphans trigger review. Metadata/bytes for unknown names and lock validation remain outside recognized-cipher totals. No claim of total disk usage. |
| 4 Incomplete counts/schema | Partial: refused/unavailable scan and ancestor refusal now countsComplete=false. Refusal dictionaries remain deliberately smaller; consumers must branch on status. |
| 5 ELOOP/ENOTDIR | Conservative UNAVAILABLE retained; more precise errno taxonomy remains debt. |
| 6 Missing root | NOT_FOUND explicitly emitted; exit0 is absence without flagged metadata, not healthy vault proof. Operator guide clarifies. |
| 7 Capacity consistency | Entry256 includes locks/archive/foreign per writer; active snapshots and decision bytes follow production quotas. Tests pin exact scope/byte bounds; incomplete totals are lower bounds. No single status claims recoverability. |
| 8 Directory modes/ACL | Final scanned directories private; ancestor policy matches writer's trusted ancestor checks. ACL/flags/dynamic hostile changes remain limitations, not repaired. |
| 9 Minimum authenticated ciphertext | Metadata accepts nonempty <=maximum. No decrypt/authentication attempted; valid size cannot establish recovery. Authentication/minimum format checking deferred to recovery tooling. |

Post-review corrections independently passed 20 synthetic pytest tests and Ruff. No real Keychain, tenant, vault deletion, migration or production operation.

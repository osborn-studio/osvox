# Private Context audit disposition

Scope: default-off backend and shared protocol, not production or GUI approval.
All four completed JSON records use explicit tools-disabled Claude CLI
`--model claude-sonnet-5-5`; actual modelUsage/canonicalModel match, is_error=false,
and each contains a substantive static verdict. No model substitution occurred.
`private-context-sonnet-verdict.json` is a240-second timeout and **not accepted**.

The first and scoped reviews examined earlier snapshots. TS NUL rejection was
added after the scoped snapshot; Python project identifiers were then aligned
to80, and the DB path now resolves absolute. Do not portray those earlier
snapshots as the final tree. Final review/evidence records cover subsequent
authorization and native-origin repairs.

| Finding | Disposition/evidence |
|---|---|
| NUL/lone surrogate truncation and Unicode mismatch | Reject in Python and shared Zod; scalar emoji limit and corrupt-storage tests |
| Raw search text in URLs | POST bounded body only; GET q rejected |
| Revoked project blocks withdrawal | Owner terminal withdrawal allowed, content-free response |
| One actor exhausts all capacity | Atomic per-actor32MiB/500-record and global256MiB/10K ledgers; caps still lifetime |
| Missing revision time/corrupt reference | revisionChangedAt and strict row checks; corrupt source gate false |
| Shared late user reader / false403 | Independent read-only identity queries on private HTTP/worker paths; actual concurrent HTTP tests forbid OrgStore.get_user; exact original lower-level cause unproven |
| Missing runtime lock evidence | Existing RuntimeAuthService RLock and actual startup type supplied in final evidence audit; isolated base AuthService not claimed globally safe |
| Missing browser native gate | Every private route rejects present Origin, including empty/null;21 method/origin combinations tested |
| Relative URI/startup migration | path.resolve; transactional DDL rollback/reopen tests; startup budget/volume gate documented |
| Append-only integrity | Revision triggers; privileged DB operator outside application-integrity threat model |
| ID parity/cursors | projectId80 both languages; base64url unpadded helper and strict query regression |

Remaining: quotas do not reclaim on withdrawal; historical text/WAL/backups
remain. Startup migration volume and writer contention need live activation
acceptance. Search uses ASCII fold and bounded scans. Cross-database revocation
is request-time, not atomic future publication. No private native consumer,
persistent derivative store or publish transaction yet. Audit accepts only the
limited default-off slice; executable test/Loop evidence is independently
recorded in context-private-journal.md.

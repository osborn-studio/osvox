# Own-private Context journal and revision gate

## Product/technical increment

An opt-in private journal backend now supports explicit personal intake, literal
search, tags, optimistic edits and terminal withdrawal. `RuntimeSettings` and
`BackupAppContext.private_context_enabled` both default **false**. Lifespan route
registration is wired to the explicit startup flag; disabled startup creates no
private tables and exposes no private routes. This increment neither changes the
production flag nor exposes another member's records to administrators.

Every private route rejects any browser `Origin` header, including null/empty,
before authentication. This native-only guard also covers tokenless personal
edition; it does not rely on CORS or the narrower login middleware. Production
startup constructs the existing `RuntimeAuthService`, whose authentication and
delivery authorization share `identity_lock`; isolated basic AuthService test
contexts are not claimed globally synchronized across unrelated routes.

Routes when explicitly enabled:

| Method | Route | Meaning |
|---|---|---|
| POST | `/v1/context-private` | Own private create/replay by event ID |
| GET | `/v1/context-private` | Own currently accessible, unwithdrawn records; half-open creation-time window <=31 days, limit1–50, keyset cursor, optional tag/project |
| POST | `/v1/context-private-search` | Same filters plus literal search text in bounded request body; GET `q` is rejected to avoid raw text in URLs/access logs |
| GET | `/v1/context-private/{id}` | Own current revision or content-free withdrawn state |
| PUT | `/v1/context-private/{id}` | Append revision with `expectedRevision`; do not overwrite earlier text |
| POST | `/v1/context-private/{id}/withdraw` | Owner-only terminal withdrawal with optimistic revision, idempotent retry |
| POST | `/v1/context-private-reference-check` | Batch current-authorized revision gate, not publication approval |

Visibility is always `private`; client-supplied actor/org/share destination and
extra fields are forbidden. Tags are decision/progress/blocker/question/
verification; even a verification tag is self-reported, never verified code.
Project membership is checked on intake/current reads; repository is a frozen
creation snapshot. Owner withdrawal remains possible after project revocation,
without revealing text/project/repository. Delivery being paused has no effect
on private intake. No private operation touches backup records/outbox or invokes
an Agent, Feishu or a model.

`createdAt` means initial capture; `revisionChangedAt` records the current
revision time. Creation-window selection must not be misrepresented as a week of
completed outcomes. Sources remain quoted untrusted data. Shared version1 Zod
contracts and Python-produced synthetic golden fixtures cover original,
withdrawn and reference-check output. Unicode limits count scalar values, reject
lone surrogates/NUL, and preserve legitimate 8192-scalar emoji input. Search text
is body-only and SQL-bound, with ASCII-case-insensitive literal matching.

## Persistence, authorization and failure behavior

The journal resolves the existing private backup DB to an absolute path before
opening mode=ro/rw URI connections. It receives additive, version-named tables in one
`BEGIN IMMEDIATE` transaction. Reopen is idempotent; injected partial-DDL failure
rolls back every new table. Revision rows have update/delete-abort triggers;
withdrawal adds an empty terminal revision and leaves older owner journal text
intact. This is **not hard deletion**: older text, WAL and encrypted backup copies
remain under the current retention policy. Privileged DB operators can remove
triggers; this is application integrity, not a cryptographic operator barrier.

Record mutations and quotas commit atomically. Each connection is independent,
uses a0.2s busy timeout and a0.25s/200K VM-step query budget. Reads use read-only
URI/query_only and never hold the delivery writer mutex. Private writers still
share SQLite's physical writer lock with delivery. fsync is not bounded by the
VM budget. Volume/write-rate acceptance before live activation is still required.

Identifiers are bounded to128 ASCII characters; project identifiers match the
shared catalog contract at80 characters. Startup DDL and initial budget-ledger
backfill use the same0.25s/200K-step ceiling and fail closed. First activation on
a populated database requires a volume migration test; no full-capacity startup
claim is made. Existing budget tables avoid full historical rescans on reopen.

Limits:128KiB body;8192-scalar original;500 lifetime records per owner;10,000
records globally;32MiB original/tag payload per owner and256MiB globally;100
editable revisions. Withdrawal is available even at those capacity/revision
ceilings; its empty terminal text/2-byte tag metadata is exempt from the payload
ledger. Withdrawn records/history still count toward record retention; no quota
reclamation or hard erasure was added. Oversized/quota/conflicting writes fail
without modifying the prior revision.

Identity/token/org/active-member/feature are rechecked before and after awaited
body reads, on synchronous GET paths and at mutation worker entry. Authentication
uses the runtime identity RLock (or an owned journal RLock in isolated test
contexts), and every private membership check uses an independent read-only
identity connection, never OrgStore's shared user reader. A regression explicitly
forbids that reader during concurrent real HTTP create/edit/GET/search/check.
The request context pointer is also checked against lifecycle replacement. An initial concurrent test observed one false403
while using the shared connection. The exact lower-level SQLite/cache cause was
not established; the implicated late-read sharing is removed and guarded by a
forbidden-shared-reader test plus20 barriered CAS rounds. This is bounded
request-time authorization; separate identity/Context DBs cannot provide atomic
live revocation at arbitrary future publication time.

Reference checks require1–100 unique nonempty references and test one consistent
read snapshot. Revised, withdrawn, foreign, project-revoked, missing or corrupt
records fail the gate without identifying other actors' sources. `valid` means
current authorized revisions only, not true statements or verified work.
Consumers must actually invoke the gate and invalidate derivatives; a future
publish transaction must separately guarantee current source revisions. There
is no durable draft store, report publisher or native private consumer yet.

## Verification and activation gates

Synthetic tests cover owner/admin/other-org isolation, edit CAS, append-only
history, replay after edit/withdrawal, missing/changed/revoked reference failure,
search/filter/window/cursor, runtime default-off/opt-in, migration failure refusing
startup, DB lock failure, body-await revocation, quotas with terminal withdrawal,
Unicode/NUL/corruption, immutable triggers, and20 controlled concurrent rounds.
Full affected Python and gateway/contract checks run through osstack. Audits use
explicit tools-disabled Claude CLI Sonnet5.5; actual model and substantive verdict
are separately checked. Exact final state and dispositions are recorded after
postfix acceptance.

No live tenant calls, production flag, user data or installed client changed.
P01/P02 remain IN_PROGRESS: native private intake/editor, live derivative
invalidation, durable drafts, publication policy, retention/erasure workflows,
volume/rate protection, full GUI/VoiceOver/multi-device and production acceptance
remain. Formal activation is a separate operator-approved rollout.


## Final executable acceptance (2026-10-06 Asia/Shanghai)

osstack task_977396a6 / run_acc623f8-59a3-4ff7-92ca-fbac983c59d9 succeeded.
Final STATE was read separately from test logs:249 affected Python tests and103
gateway tests passed, contracts build/gateway typecheck/Ruff/diff checks passed.
The earlier245/246-case runs preceded the final native-origin regression and are
not the final count. Forty-four private journal cases include20 direct CAS
rounds,10 concurrent real HTTP CAS/GET rounds forbidding the shared user reader,
and21 route/origin rejection combinations. Existing runtime lock/startup guards
are also exercised. No full-repository/native GUI test is implied.

Four substantive tools-disabled Sonnet5.5 static audit records have actual
canonicalModel/modelUsage and is_error=false checked. A separate240-second
timeout is retained as unaccepted. Final evidence review closed missing runtime
RLock and native browser gate evidence; dispositions and snapshot differences
are in context-project-audits/private-context-disposition.md.

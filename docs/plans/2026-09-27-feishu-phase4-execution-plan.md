# Phase 4 offline text sending plan

Continue from Phase 3 cd34629 in the existing SSD worktree via local osstack Loop.
Implement server-owned POST /v1/conversations/{id}/messages with independent durable
conversation outbox/worker, stable account-scoped event idempotency and immutable
delivery UUID. Reauthorize live (uncached) directory membership and current identity
before delivery. Persist first DM message_id and chat_id atomically. Preserve unknown
outcomes across crashes and retries; conservative retries only within the documented
one-hour UUID window. Explicit 202 acceptance is not delivery. Add a scoped receipt
status API without upstream message reading.

Native macOS gets account/origin-scoped durable pending submissions, a text-only
Feishu composer and own-submit receipt states. Freeze text, target and event on submit;
separate before generic history/backup/agent/repository/engine routes. No implicit
polishing or voice for Feishu until Phase 6. Keep global dictation unchanged.

Test all design Phase 4 gates with fake transports/effects and meaningful red/green
behavior tests. Verify native production-code harness, normal host Swift build,
Python focused/full suites and Ruff. Independent Claude Opus 5.5 audit then repairs.
Known baseline: README phrase assertion fails; do not weaken it. XCTest unavailable
under CLT; no GUI/live claims. No real tenant, protected secret reads, service startup,
production app launch, callback changes, deployment, push/merge. Stop at Phase 4.

Loop doctor non-mirror instruction warning is an explicitly accepted repository
exception in CLAUDE.md; do not rewrite instruction files. Existing worktree provides
isolation; no additional Graph or daemon changes needed.

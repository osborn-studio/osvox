# Private input repository snapshot protocol

The optional v1 `expectedRepositoryId` binds a newly created private input to the repository shown by a future client project picker. It is a canonical `owner/repository` slug, never a filesystem path, and requires `projectId`. Unknown fields remain rejected. Omitted/null snapshots retain the exact old idempotency fingerprint, including legacy projectId null/default fields.

For a new event, the server checks current project membership first, then rejects a different repository with HTTP409 PRIVATE_CONTEXT_PROJECT_CHANGED before budget reservation or insertion. It never auto-selects the replacement repository. A same-event retry with the same frozen payload returns the original immutable record after catalog remap, subject to current project visibility; changing the frozen payload conflicts. The snapshot is attribution only, not permission to run an Agent or publish to a team group.

Existing clients remain supported without this guard. New guarded clients must not fall back to an unguarded POST when an old server rejects the field. The client must preserve scope, project/repository, event ID and exact request bytes through offline recovery. Pending uncertain requests remain status/reconciliation-only; a catalog change cannot silently create a second event.

This increment implements the Python and shared TypeScript contract only. Native picker, catalog loading, first-input freezing, encrypted unsubmitted snapshot validation and explicit restore remain pending. No production route enablement or live tenant operation was performed.

## Verification

Osstack task_private_project_snapshot / loop_1992e139-56ac-4a57-b3ea-5025827a0e03 / run_9257bd82-9069-43c0-a67d-13d4b29ce032: execute and diff verifier exit0. 86 isolated Python tests (66 private journal plus20 inventory), Ruff, rebuilt shared contracts, gateway type check,9 private protocol tests passed. Initial TypeScript run read stale built contracts and failed; rebuilding production contracts fixed the fixture path, and the final ordered run is the evidence. Full gateway suite subsequently passed104/104; log retained locally.

Tool-less Sonnet5.5 audit explicitly requested claude-sonnet-5-5 and was bounded at90seconds, but timed out with no completed JSON/modelUsage proof. Audit NOT_PASS; no silent fallback. Independent code review verified access-before-snapshot check, mutation-before-reserve refusal, immutable idempotent replay and backward-compatible fingerprint preservation. Native picker and actual frozen repository selection remain pending, not hidden behind this protocol result.

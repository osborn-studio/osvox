# Phase 2 — offline identity boundary verification

Status: DONE_WITH_CONCERNS (offline scope); implementation, focused tests and independent review complete. This is not a team deployment or completion of Phases 3–6.

## Authorization and execution

The owner explicitly authorized Phase 2 offline implementation before the live Phase 0 gates, then switched execution from Graph Engineering to Loop Engineering. Graph stopped at EXECUTOR_UNSUPPORTED without a graph run. No executor guard was bypassed.

Used installed osstack 0.19.0 via its independent SSD runtime, local `loop run`, task queue, one iteration, and existing isolated worktree `codex/feishu-conversations`. The Loop executed Codex CLI with workspace-write sandbox and no approvals, then verified with pytest and Ruff. No daemon or Graph grant is required for this local Loop. The repository's documented AGENTS/CLAUDE asymmetry remains unchanged despite Loop doctor's generic warning.

## Delivered

- Conversation-only `require_feishu_principal`, using existing authentication plus current active user, app identity and tenant/org mapping checks under the established lock order. Bootstrap/API bearer remain compatible with existing backup routes, but cannot access conversations.
- Independent default-off conversation flag and policy in runtime/context. Conversation enablement requires exactly one Feishu tenant. No conversation endpoints or worker are mounted in Phase 2.
- Strict policy rejects unknown fields, coercion, invalid or duplicate chat IDs, denied/pinned/shared conflicts, missing establishment/audit metadata and invalid timezone-aware effective/revocation timestamps.
- Team deployment documentation covers dedicated server credentials, single-process persistent storage, HTTPS/Host routing, trusted proxy/IP rate limits, policy change/revocation procedure and separate rollout gates.

## Evidence

Local raw evidence: `build/phase2-loop/` (ignored; contains synthetic test evidence and development logs).

- TDD red: missing dependency import and five runtime failures recorded before implementation.
- Expanded related regression: 187 passed.
- Phase-specific checks after audit fixes: 78 passed.
- Ruff: passed.
- Full Python regression in host context with independent `VOXAGENT_DATA_DIR`: **1473 passed, 4 skipped, 1 failed** (final run after audit fixes; the earlier candidate had 1467 passed and one warning). The only failure is the pre-existing `tests/test_instruction_contract.py::test_claude_records_intentional_asymmetry_and_design_contract` assertion requiring an old README phrase. No assertion was changed.
- The nested sandbox initially could not access the default SQLite directory. After isolating test data, its full run also hit a localhost socket-bind denial. The host run above resolves those environmental failures without changing product code or sandbox policy.
- No native UI files changed; GUI/XCTest and real OAuth are not claimed as verified by this phase.

## Remaining gates

No real Feishu tenant calls, credential reads, OAuth callback changes, deployment, push or merge were performed. Real Phase 0 capability checks, OAuth/native callback and controlled HTTPS/proxy verification still block rollout. Group discovery, send, read and voice integration remain Phases 3–6. Shared-read policies are validated metadata here, not an implemented disclosure authorization engine. The later reader must check policy time/revocation/version and current membership on each request.

## Loop and independent review results

- Implementation Loop: `run_740c39f6-69c1-45a9-b466-269f6a6b8b69`, one iteration, success; two verifier commands passed.
- Final verification Loop after audit fixes: `run_2b77df12-4d76-4c7a-a8e2-526dbf2f10c6`, one iteration, success; pytest execution and Ruff verifier passed. Loop command mode reports zero model tokens because subprocess usage is not aggregated; that is not a claim of zero model usage.
- Claude CLI reported model `claude-opus-5-5`; initial and follow-up static reviews both PASS. Reviewer did not execute tests. Fixed paired binary/config rollback documentation, freshly returned role and organization existence, printable audit identifiers and actor-only denial audit. Six new red tests became green.
- Reviewed remaining points: Python floor is >=3.11, ISO-8601 is the declared timestamp format, tests is an importable package, and nested login locking deliberately uses RLock. A request already authorized can remain in flight after logout; future resource operations still require their own authorization. Repeated denial audit writes require deployment-side rate limiting.

No design deviation in functional scope. Execution mechanism changed from Graph to Loop at the owner's request. This phase intentionally stops before conversation discovery.

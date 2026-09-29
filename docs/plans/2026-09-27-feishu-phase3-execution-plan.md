# Phase 3 offline execution plan

Owner continued after Phase 2 commit cab3b8f. Use local osstack Loop Engineering in the existing SSD worktree, followed by independent Claude Opus 5.5 review.

Deliver server-owned conversation discovery with persisted account-scoped random IDs, bot/user membership intersection, fail-closed pagination, external/cross-tenant/denied filtering and bounded transport. Add native sidebar selection, personal-channel mirror label, group navigation, safe account/origin invalidation and roster merging. No sending, message reading or voice routing in this phase; Feishu selection gets an inline discovery-only view with no composer.

Validate using fake HTTP/provider Python tests and behavioral Swift model harnesses, SDK26.5 Swift build, Python affected/full regression and Ruff. Live tenant/OAuth/GUI/team HTTPS gates remain unverified; no actual tenant calls, credential reads, deployment or push. Stop and report at end of Phase 3.

Execution complete for the offline scope; see [Phase 3 verification](2026-09-27-feishu-conversations-phase3-verification.md) for evidence, audit repairs and remaining rollout gates.

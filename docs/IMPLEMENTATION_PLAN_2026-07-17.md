# Vox Agents Audit Backlog Implementation Plan

Date: 2026-07-17

Source baseline: `ff21885`

Implementation branch: `codex/complete-audit-backlog`

Status: implementation complete; final release-gate evidence is recorded in
`AUDIT_COMPLETION_2026-07-17.md`. Physical Mobile and Windows checks remain
explicitly pending until hardware evidence is attached, as required below.

This plan turns the findings in `AUDIT_HANDOFF_2026-07-17.md` and
`REFACTOR_AUDIT.md` into independently testable delivery slices. A slice is
complete only when its behavior is covered by tests, its supported clients are
updated, and the relevant build gates pass.

## Completion rules

- Security-sensitive endpoints fail closed in enterprise mode.
- Persistent state survives a process restart and has an explicit migration.
- Destructive retention work supports a dry run and records an actor-aware audit event.
- Public API changes update Python, TypeScript contracts, clients, and tests together.
- Legacy code is removed only after repository-wide consumer checks pass.
- Hardware-only validation has a reproducible runbook and captured evidence; it is
  never reported as executed without a connected device.
- Each slice is committed separately after its focused and regression test gates pass.

## Delivery order

### 1. Safety net and application boundary

Deliverables:

- Expand CI to run voice-memory, org-collab, retry, contracts, API, web, mobile,
  and Swift warning checks instead of only `tests/test_engine_*.py`.
- Introduce an `AppContext`/application factory that owns stores and services.
- Extract the admin API into `engine/api/admin.py` without changing its contract.
- Remove `rebind_store`; tests construct isolated application contexts instead.

Acceptance:

- Existing Python, TypeScript, web, mobile, and Swift suites remain green.
- `engine/server.py` no longer owns admin routes or mutable store rebinding.
- Two application instances can use different stores in the same process.

### 2. Authentication, RBAC, and durable audit identity

Deliverables:

- Add authenticated principals and role checks for `/v1/admin/*`.
- Preserve personal/local use through an explicit local mode; enterprise mode
  requires a bearer credential and never trusts a requester ID from a body.
- Persist users, roles, credential hashes, and audit events in SQLite.
- Add Users & Roles CRUD endpoints and actor attribution for policy changes.
- Replace silent mock fallback in the Admin UI with explicit loading/error/auth states.

Acceptance:

- Missing/invalid credentials produce stable `401` errors; insufficient role produces
  `403`; enterprise startup/configuration cannot silently disable auth.
- Credential material is never returned or logged, and only hashes are persisted.
- Every admin mutation records actor, action, target, timestamp, and outcome.

### 3. Retention policy, sweeper, and editor

Deliverables:

- Persist retention overrides and expose validated PATCH input contracts.
- Add repository deletion APIs for audio, transcript, memory, and audit records.
- Implement a transactional, idempotent sweeper with dry-run summaries and audit events.
- Schedule sweeps with explicit lifecycle management and provide an admin trigger/status API.
- Build an accessible retention editor with confirmation, save/error states, and auth.

Acceptance:

- Overrides and sweep status survive restart.
- Boolean values are rejected for integer day fields.
- Dry run never mutates data; an executed sweep deletes only records older than each
  configured cutoff and cleans associated files safely.
- API and UI tests cover success, validation, authorization, and partial I/O failure.

### 4. Retry integration and schema ownership

Deliverables:

- Inject sleep/clock behavior into retry tests so they run without wall-clock delays.
- Wire retry into the intended scheduler/remote-operation path with cancellation and
  non-retryable error semantics.
- Move table creation from six manager constructors into versioned store migrations.

Acceptance:

- Retry tests complete in under two seconds and verify the exact backoff sequence.
- Production code imports and exercises the shared retry implementation.
- Managers no longer execute DDL in constructors; upgrade tests cover old databases.

### 5. Complete server decomposition

Deliverables:

- Extract remaining route groups and service construction from `engine/server.py`.
- Replace module-level mutable singletons with dependencies from `AppContext`.
- Keep a compatibility import surface for callers while the internal layout changes.

Acceptance:

- `engine/server.py` is a thin composition entry point (target: under 300 lines).
- No route module mutates a module-level store or service singleton.
- Contract and integration suites pass against independently created app instances.

### 6. Long-recording ASR and Swift 6 correctness

Deliverables:

- Add server-side sherpa-compatible VAD/segmentation for long recordings, including
  timestamp-preserving segment merge and a deterministic test double.
- Keep a configurable fallback when the VAD model is unavailable.
- Resolve Swift 6 sendability/data-race warnings and the remaining actionable warnings.

Acceptance:

- Long WAV fixtures are split at speech boundaries and produce ordered timestamps.
- Empty/no-speech input has a documented result rather than a crash.
- Clean Swift builds have no project-owned concurrency warnings.

### 7. V1/core and entry-point convergence

Deliverables:

- Move active audio helpers to a maintained module and migrate all runtime/desktop consumers.
- Replace `core.obsidian_sync` with the maintained integration.
- Update packaging metadata/spec files, remove dead V1 code, and converge CLI entry points
  with compatibility shims and deprecation messaging where required.

Acceptance:

- Repository-wide searches find no live `core.*` imports or stale hidden imports.
- Installed CLI smoke tests prove the supported commands start successfully.

### 8. Windows, mobile, and product convergence

Deliverables:

- Record and implement the canonical Tauri shell decision, remove hard-coded developer
  paths/tokens, and point build/docs/workspaces at one Windows-capable mainline.
- Add a mobile real-device verification script/runbook and an evidence template covering
  connectivity, MCP hardware flows, backgrounding, and failure recovery.
- Publish an ADR deciding how org-collab joins the mainline and convert Phase 3-5 of the
  master brief into owner-ready, dependency-ordered milestones.

Acceptance:

- Windows build configuration contains no developer-specific absolute paths or fixed tokens.
- Mobile automated gates pass; any unexecuted device-only step is visibly marked pending
  until hardware evidence is attached.
- Product/architecture decisions name scope, compatibility, migration, security, and exit criteria.

## Final verification gates

Run from the repository root unless noted:

```bash
uv run --extra dev --extra mcp ruff check .
uv run --extra dev --extra mcp pytest -q
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm run test --workspace services/api-ts
npm run typecheck --workspace apps/web-console
npm run test --workspace apps/web-console
npm run build --workspace apps/web-console
npm --prefix mobile/voxagent-companion run typecheck
npm --prefix mobile/voxagent-companion test
cargo fmt --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --all -- --check
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked
swift build --package-path macos
swift test --package-path macos
```

The final handoff also includes a repository-wide code review, a secret-pattern scan,
and an updated audit table mapping every original finding to evidence or an explicitly
hardware-blocked verification item.

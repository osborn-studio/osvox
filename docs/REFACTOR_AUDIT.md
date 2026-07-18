# Vox Agents (VoxLog V3) — Architecture & Refactor Audit

> **PM:** osstack · **Engineer:** Claude Code (Opus)
> **Date:** 2026-05-28
> **Branch:** `refactor/v3-osstack`
> **Scope:** the canonical monorepo at `github.com/gilosbornhello/vox-agents`
> (239 Python files / ~32k LOC · 163 Swift files / ~31k LOC · 17 Rust files · 94 test files)

This document is grounded in the actual code at HEAD `31eb012`, not aspiration.
Every claim below was verified by reading source or running the tooling.

> **2026-07-17 closure update:** the singleton/schema/retry/security findings
> below are retained as historical context. The application now uses an
> isolated `AppContext` + `create_app()` factory, `engine/server.py` is 113
> lines, all 130 non-admin route method/path pairs live in domain routers,
> `rebind_store` is deleted, and `StoreManager` owns a versioned schema. The
> deterministic Python gate passes 1,097 tests with 2 skips; the only remaining
> items from this document are V1/entry-point convergence and Swift 6 cleanup.

---

## 1. What this codebase actually is

`vox-agents` is **VoxLog V3** — a voice-driven AI-agent management platform for
macOS. It is the superset/successor of the earlier stripped `voxlog-v3` repo.
It retains two maintained Python layers after the V1 retirement:

| Generation | Dirs | Role | Status |
|---|---|---|---|
| **V3 — Agent Engine** | `engine/` (90 files, 13.6k LOC) | Task scheduling, agent execution, tools, permissions, observability, WebSocket server | **Active / canonical** |
| **V2 — Voice pipeline** | `runtime/`, `memory/`, `integrations/`, `apps/desktop` | Fast/Slow path STT → correct → polish → archive | Active (feeds the engine) |
| **V1 — Legacy voice-log** | `core/`, `server/`, `server_main.py` | Original single-path ASR+polish server | **Removed 2026-07-17** |
| **Native client** | `macos/VoxLog/` (163 Swift files) | SwiftUI app: chat, floating bar, settings, local ASR (sherpa-onnx) | Active |
| **Sidecar services** | `services/api-ts/` (TypeScript), `crates/` (Rust) | API gateway + native helpers | Active |
| **Vendored** | `macos/sensevoice-server`, `macos/qwen3-asr-server` | Third-party ASR model servers | Vendored (do not edit) |

`apps/gateway/` is not V1 dead code: the alpha bundle still freezes and runs it
as a narrow mobile proxy, so it remains beside the V2 runtime until the desktop
packaging path is retired.

---

## 2. Baseline (measured, not guessed)

| Signal | Before | After this PR |
|---|---|---|
| Fast engine suite | **703 passed, 1 failed** | **704 passed, 0 failed** |
| Test hermeticity | analytics + 5 endpoints leaked the real DB | fully isolated |
| `ruff check .` | **246 findings** | **0** |
| Undefined-name bugs (F821) | 6 (incl. a real `NameError`) | 0 |
| CI | tests only, hand-maintained deps, no lint | lint gate + editable install + cache + concurrency |
| Swift build | ✅ (with warnings) | ✅ (unchanged) |

---

## 3. Highest-impact defect found: non-hermetic tests

`engine/server.py` constructs **~30 module-level singletons**, each capturing the
global `store` at import time (`task_analytics = TaskAnalytics(store)`, etc.).
The startup-test fixture only rebound a handful (`store`, `scheduler.store`,
`tag_mgr`, `comment_mgr`), so every endpoint backed by the *other* store-holding
singletons — analytics, search, health, diff, favorites, history, dependencies,
annotations — silently read the developer's **real** `~/Library/Application
Support/VoxLog` database during tests.

This surfaced as `test_analytics` asserting `total_tasks == 0` but reading `7`
real tasks locally (it passed in clean CI only because the runner has no real
DB — a false green).

**Fix (landed):** `rebind_store(new_store)` centralizes the rebinding of the
module store + all store-backed singletons in one place and re-runs the schema
constructors (`_ensure_table`/`_ensure_column`) against the new DB. The fixture
calls it. Result: hermetic suite regardless of local state, and a single place
to keep correct as singletons are added.

> This is a **coupling smell**, not just a test bug. ~30 singletons sharing a
> mutable module global is fragile. See §5 for the recommended structural fix.

---

## 4. Engineering hygiene (landed)

- **186 unused imports removed** (`ruff --fix`, safe fixes only).
- **6 real `F821` undefined-name bugs fixed**, including `apps/desktop/server.py`
  using `datetime`/`timezone` in a function body with no import (a latent
  `NameError` on the task-status-update path).
- Dead in-body imports replaced with `TYPE_CHECKING` / module-level imports in
  `engine/tools/{file,shell,web}_tools.py` and `engine/builtin_hooks.py`.
- `ruff` configured sanely: vendored ASR servers + dev scripts excluded;
  `__init__.py` re-exports and test-local bindings per-file-ignored.
- CI gains a `ruff check` gate, editable `.[dev]` install, pip caching, and
  run-cancellation.

---

## 5. Original recommendations and current status

These are deliberately deferred so this PR stays reviewable and fully green.
They are the real "大规模重构" backlog, ordered by ROI.

### P0 — Collapse the three generations — **landed 2026-07-17**
- Active audio helpers moved to `runtime/audio.py`; all live imports and the
  scheduled Obsidian export now use maintained modules.
- Frozen V1 `core/`, its V1-only tests, root history CLI, and stale PyInstaller
  spec were deleted. Git history remains the recovery path.
- `vox-engine` is the sole installed Python command. The V2 desktop backend and
  live mobile gateway remain internal module/frozen-binary services for the
  existing alpha bundle, rather than public console entry points.

### P0 — Break the singleton god-module — **landed 2026-07-17**
`engine/server.py` is ~1,400 lines wiring 30 singletons + all routes. Extract:
- an `AppContext`/container dataclass holding store + managers, constructed once
  in `lifespan` and injected via FastAPI `Depends`. This removes the global
  `store` mutation entirely and makes `rebind_store` unnecessary (tests build a
  fresh `AppContext`).
- routes into `engine/api/` routers (`tasks.py`, `agents.py`, `analytics.py`, …).

Implemented with router factories in `engine/api/{core,memory,tasks,integrations}.py`
and HTTP-facing service composition in `engine/api/services.py`. Each app binds
its routes to its own context; tests no longer mutate module globals.

### P1 — Schema ownership — **landed 2026-07-17**
Six managers run `_ensure_table`/`_ensure_column` in their constructors. Schema
creation belongs in `StoreManager.connect()` (one migration path), not scattered
across managers. This also removes the schema-replay hack inside `rebind_store`.

### P1 — Concurrency correctness (Swift)
`swift build` emits main-actor isolation warnings (`VoxLogApp.swift:605`,
`AppState.isSyncing` referenced from a `Sendable` closure). Under Swift 6
strict concurrency these become errors. Audit `@MainActor` boundaries around the
quit-sync Timer.

### P2 — Test speed — **landed 2026-07-17**
Retry backoff uses an injected sleep function in tests and is wired into the
scheduler's pre-first-event window. The full deterministic suite includes it.

### P2 — Secrets to Keychain — **landed 2026-07-17**
Desktop provider credentials and the backend bearer token now use the platform
keyring/Keychain, with failure-safe migration and plaintext scrubbing.

---

## 6. Definition of done for the full refactor (future)

1. Single canonical server; V1 archived under `legacy-python/`.
2. `engine/server.py` < 300 lines; routes in routers; no mutable module globals.
3. Schema owned by `StoreManager`; `rebind_store` deleted.
4. Swift 6 strict-concurrency clean (0 warnings on the sync path).
5. Retry tests folded back into the gated fast suite via fake clock.
6. `ruff` + `pytest` + `swift build` all green in CI (already true after this PR).

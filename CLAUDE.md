# Vox Agents

Voice-driven AI agent management platform for macOS.
52 engine modules, 55+ API endpoints, 13 skills, 48 test files.

## Documentation

- **[PRD](docs/PRD.md)** — Product Requirements Document (features, sync, deployment)
- **[TDD](docs/TDD.md)** — Technical Design Document (architecture, protocols, data model)
- **[API](docs/API.md)** — REST + WebSocket endpoint reference

## Architecture

- **SwiftUI app** (macOS native): Chat UI, ASR/LLM clients, agent sidebar
- **Python engine** (`engine/`, 8000+ lines): Task scheduling, agent execution, tools, permissions
- **Communication**: SwiftUI <-> Python via localhost HTTP REST + WebSocket
- **Sync**: Git-based incremental sync via private GitHub repo (gilosbornhello/voxlog-sync)

## Testing

```bash
# Python engine tests (fast, no external deps)
.venv/bin/python -m pytest tests/test_engine_*.py \
    --ignore=tests/test_engine_e2e_claude.py \
    --ignore=tests/test_engine_retry.py -q

# E2E with real claude CLI (requires auth)
.venv/bin/python -m pytest -m e2e

# Swift build
cd macos && swift build
```

## Project structure

```
engine/          Python agent engine (52 modules)
  ├── Core:      models, events, store, engine, server
  ├── Scheduling: scheduler, concurrency, dependencies, priority_queue, retry, batch, recurring, timeout
  ├── Intelligence: intent, orchestrator, voice_commands, templates, context, conversation, agent_router, chaining
  ├── Agent:     agent_config, agent_memory, skills, profiles, plugins
  ├── Security:  permissions, hooks, builtin_hooks, rate_limiter, audit_trail
  ├── Observability: analytics, health, notifications, search, cost_tracker, task_log
  ├── Integration: obsidian_export, webhooks, heartbeat, workspace, migrate, config_validator, snapshot, export
  ├── Tools:     file_tools, shell_tools, web_tools (8 built-in)
  └── CLI:       cli, ws_client
macos/VoxLog/    SwiftUI macOS app (120+ files)
  ├── Services/  DeviceIdentity, GitSyncEngine, ObsidianSync, KeychainService...
  ├── Database/  HistoryStore (SQLite + sync columns: device_id, sync_updated_at)
  └── UI/        Chat (3-pane), Settings (8 tabs incl. Sync)
skills/          13 agent skill definitions
tests/           48 test files
docs/            PRD.md, TDD.md, API.md
```

## Key files

- `engine/server.py` — FastAPI + WebSocket (55+ endpoints)
- `engine/orchestrator.py` — Voice -> voice_commands -> intent -> route -> execute
- `engine/engine.py` — Agent execution (CLI subprocess + API direct)
- `engine/scheduler.py` — Task state machine + auto-dispatch + concurrency
- `macos/VoxLog/VoxLogApp.swift` — App entry + auto-sync (launch/quit/window-close)
- `macos/VoxLog/UI/Chat/ChatWindowView.swift` — Main chat UI
- `macos/VoxLog/Services/GitSyncEngine.swift` — Git-based incremental sync engine
- `macos/VoxLog/Services/DeviceIdentity.swift` — Hardware UUID device fingerprint

## Sync architecture

Each device writes to `{syncRepo}/{deviceShortName}/` only. Import reads other devices' folders.
Daily JSONL files for history (append-only). Local manifest tracks per-device import cursors.
Auto-sync on launch (3s), window close, and quit (async, ≤8s timeout).

## Conventions

- Python: 3.11+, FastAPI, pytest, ruff
- Swift: 6.2, SwiftUI, Swift Package Manager
- Agent configs: `~/.osborn/config/agents/`
- Skills: `~/.voxlog/skills/`
- Templates: `~/.voxlog/templates/`
- Profiles: `~/.voxlog/profiles/`
- Plugins: `~/.voxlog/plugins/`
- Schedules: `~/.voxlog/schedules.json`
- Memory: `~/.voxlog/memory/`
- Costs: `~/.voxlog/costs/`
- Logs: `~/.voxlog/logs/`
- Workspaces: `~/.voxlog/workspaces/`
- Snapshots: `~/.voxlog/snapshots/`
- Data: `~/Library/Application Support/VoxLog/` (history.db, tasks.db, activity.db)
- Sync repo: `~/Shared/voxlog-sync/` (git clone of gilosbornhello/voxlog-sync)

## Design System

Before reading or editing visual/UI code in `macos/VoxLog`, read [DESIGN.md](DESIGN.md) in full. Treat it as the binding design contract for every UI-related agent session.
Tokens live in `macos/VoxLog/UI/DesignSystem.swift` (`enum TF`) — extend TF, never hardcode colors/spacing in views.
Key contracts: amber/recording are voice-exclusive; status is never color-only; no toasts/modals for status; animation only on voice surfaces.
Do not deviate without explicit owner approval. In review/QA, flag any code that violates DESIGN.md.

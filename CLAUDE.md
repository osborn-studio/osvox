# Vox Agents

Voice-driven AI agent management platform for macOS.
52 engine modules, 55+ API endpoints, 13 skills, 48 test files.

## Architecture

- **SwiftUI app** (macOS native): Chat UI, ASR/LLM clients, agent sidebar
- **Python engine** (`engine/`, 8000+ lines): Task scheduling, agent execution, tools, permissions
- **Communication**: SwiftUI ↔ Python via localhost HTTP REST + WebSocket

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
macos/VoxLog/    SwiftUI macOS app
skills/          13 agent skill definitions
tests/           48 test files
docs/            API reference
```

## Key files

- `engine/server.py` — FastAPI + WebSocket (55+ endpoints)
- `engine/orchestrator.py` — Voice → voice_commands → intent → route → execute
- `engine/engine.py` — Agent execution (CLI subprocess + API direct)
- `engine/scheduler.py` — Task state machine + auto-dispatch + concurrency
- `engine/chaining.py` — Multi-agent workflow pipelines
- `engine/agent_router.py` — Automatic agent selection
- `macos/VoxLog/VoxLogApp.swift` — App entry + EngineCoordinator
- `macos/VoxLog/UI/Chat/ChatWindowView.swift` — Main chat UI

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
- Data: `~/Library/Application Support/VoxLog/` (messages.db, tasks.db, activity.db)

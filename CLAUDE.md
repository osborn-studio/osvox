# Vox Agents

Voice-driven AI agent management platform for macOS.

## Architecture

- **SwiftUI app** (macOS native): Chat UI, ASR/LLM clients, agent sidebar
- **Python engine** (`engine/`): Task scheduling, agent execution, tools, permissions
- **Communication**: SwiftUI ↔ Python via localhost HTTP REST + WebSocket

## Testing

```bash
# Python engine tests (fast, no external deps)
.venv/bin/python -m pytest tests/test_engine_*.py --ignore=tests/test_engine_e2e_claude.py -q

# E2E with real claude CLI (requires auth)
.venv/bin/python -m pytest -m e2e

# Swift build
cd macos && swift build
```

## Project structure

```
engine/          Python agent engine (Multica scheduling + OpenHarness execution)
macos/VoxLog/    SwiftUI macOS app
skills/          Agent skill definitions (Markdown + YAML)
tests/           Python test suite
core/            Legacy VoxLog Python core (ASR, dictionary, polisher)
```

## Key files

- `engine/server.py` — FastAPI + WebSocket entry point
- `engine/scheduler.py` — Task state machine + dispatch
- `engine/engine.py` — Agent execution (CLI subprocess + API direct)
- `engine/orchestrator.py` — Voice → intent → action routing
- `macos/VoxLog/VoxLogApp.swift` — App entry + EngineCoordinator
- `macos/VoxLog/UI/Chat/ChatWindowView.swift` — Main chat UI

## Conventions

- Python: 3.11+, FastAPI, pytest, ruff
- Swift: 6.2, SwiftUI, Swift Package Manager
- Agent configs live at `~/.osborn/config/agents/`
- Skills at `~/.voxlog/skills/`
- Data at `~/Library/Application Support/VoxLog/` (3 SQLite databases)

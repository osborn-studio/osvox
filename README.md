# Vox Agents

OSBORN Agent 的耳朵和记忆面板。用语音指挥 AI Agent 工作。

## What it does

- **Speak to your agents** — say "帮我跑一下测试" and the agent runs pytest
- **Watch them work** — agent progress streams in real-time as chat bubbles
- **Everything is saved** — every word you say and every action agents take, permanently archived
- **Multiple agents** — Claude Code, Codex, OpenClaw, or your own custom agents
- **Voice-first** — streaming ASR (300ms cycles), auto-polish on pause (1.5s)

## Architecture

```
SwiftUI (macOS native)          Python Agent Engine
├── ChatWindow (IM-style)       ├── Scheduler (Multica-style)
├── 4 ASR providers             ├── Engine (OpenHarness-style)
├── 12 LLM providers            ├── 8 built-in tools
├── Agent tree (3 layers)       ├── 3-level permissions
└── WebSocket client            └── WebSocket server
         │                               │
         └──── ws://127.0.0.1:{port}/ws ──┘
```

## Quick start

```bash
# Start the Python agent engine
cd ~/Developer/ClaudeCode/01_active/voxAgent
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m engine.cli start

# In another terminal — test it
curl http://127.0.0.1:18900/health
curl -X POST http://127.0.0.1:18900/v1/message \
  -H "Content-Type: application/json" \
  -d '{"text": "帮我检查测试覆盖率", "agent_id": "claude-code"}'
```

## Engine API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /v1/message | Main entry — voice/text → intent → action |
| POST | /v1/tasks | Create a task directly |
| GET | /v1/tasks | List tasks (filter by agent/status) |
| GET | /v1/tasks/{id} | Task details |
| POST | /v1/tasks/{id}/cancel | Cancel running task |
| GET | /v1/tasks/{id}/messages | Task execution messages |
| POST | /v1/intent | Classify text intent |
| GET | /v1/tools | List registered tools |
| GET | /v1/skills | List loaded skills |
| GET/POST | /v1/memory | Agent memory CRUD |
| WS | /ws | Real-time event stream |
| GET | /health | Engine status |

## Engine modules

```
engine/
├── models.py          Task (8 states) + events + messages
├── events.py          Event Bus + WebSocket broadcast
├── scheduler.py       Task lifecycle + auto-dispatch
├── engine.py          CLI subprocess + API direct (dual mode)
├── orchestrator.py    voice → intent → route → execute
├── intent.py          6-class intent parser (bilingual)
├── permissions.py     Default / Auto / Plan
├── hooks.py           Pre/PostToolUse chain
├── builtin_hooks.py   Security + archive + auto-memory
├── agent_memory.py    Per-agent persistent memory
├── skills.py          Markdown+YAML skill loader
├── store.py           3-database storage (tasks + activity)
├── server.py          FastAPI + WebSocket
├── cli.py             Command-line interface
└── tools/             8 built-in tools
```

## Tests

```bash
.venv/bin/python -m pytest tests/test_engine_*.py  # 200 tests, ~10s
.venv/bin/python -m pytest -m e2e                   # requires claude CLI
```

## Skills

Put `.md` files in `~/.voxlog/skills/`:

```markdown
---
name: code-review
description: Review code quality
tools: [read, grep, glob]
permissions:
  mode: plan
---
You are a code reviewer...
```

6 sample skills included in `skills/`.

## License

MIT

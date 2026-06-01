# Vox Agent

OSBORN Agent 的耳朵和记忆面板。用语音指挥 AI Agent 工作。

## What it does

- **Speak to your agents** — say "帮我跑一下测试" and the agent runs pytest
- **Watch them work** — agent progress streams in real-time as chat bubbles
- **Everything is saved** — every word you say and every action agents take, permanently archived
- **Multiple agents** — Claude Code, Codex, OpenClaw, or your own custom agents
- **Voice-first** — streaming ASR (300ms cycles), auto-polish on pause (1.5s)
- **Auto-routing** — engine automatically picks the best agent for your task
- **Resizable command center** — collapsible left/right panes with a flexible chat canvas
- **Provider-aware LLM selection** — refresh Bailian CN models from the active API key and pick from the returned catalog

## Architecture

```
SwiftUI (macOS native)              Python Agent Engine (48 modules)
├── ChatWindow (collapsible 3-pane) ├── Scheduler (Multica-style)
├── 4 ASR + 12 LLM providers       ├── Engine (OpenHarness-style)
├── Agent tree (3 layers)           ├── 8 built-in tools + plugin system
├── WebSocket client                ├── 3-level permissions + hook chain
├── Notification toast              ├── Agent router + voice commands
└── Engine settings tab             └── WebSocket server (55+ endpoints)
         │                                    │
         └──── ws://127.0.0.1:{port}/ws ──────┘
```

## macOS app UX

- The main Vox Agent window uses a three-pane `HSplitView`.
- The left Agent sidebar and right status inspector collapse completely from the center chat toolbar, leaving no side rails behind.
- The center chat pane can shrink for narrow windows or expand to full-width when sidebars are collapsed; chat content keeps a 500px reading max while flowing down to compact widths.
- The conversation uses one scroll container with a compact jump-to-bottom button above the input area.
- Chat text and input controls use a larger readable type scale.
- The text input grows to roughly 9 visible lines and resets its render identity after send to avoid stale text artifacts.
- LLM Settings refresh the currently selected provider only, using the current form credentials; Bailian CN shows all model IDs returned by the API key.

## Quick start

```bash
# Start the Python agent engine
cd ~/Developer/ClaudeCode/01_active/voxAgent
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m engine.cli start

# Or use the dev launcher
./dev.sh
```

## Local macOS app build

```bash
cd macos
swift build -c release

# The current local app bundle is installed as /Applications/Vox Agent.app.
# It uses the SwiftPM release binary plus Resources/AppIcon.icns.
```

Release and deployment notes live in [docs/RELEASE.md](docs/RELEASE.md).

## CLI commands

```bash
vox-engine start              # Start the engine server
vox-engine status             # Check engine health
vox-engine task "run pytest"  # Create a task
vox-engine tasks              # List all tasks
vox-engine cancel <id>        # Cancel a task
vox-engine tools              # List registered tools
vox-engine skills             # List loaded skills
vox-engine agents             # List agents
vox-engine stats              # Show execution statistics
vox-engine export --days 7    # Export to Obsidian
```

## Engine modules (48 files, 7,500+ lines)

```
engine/
├── Core
│   ├── models.py          Task (8 states), events, messages, activity log
│   ├── events.py          Event Bus + WebSocket broadcast
│   ├── store.py           3-database storage (tasks + activity, WAL mode)
│   ├── engine.py          Dual-mode execution (CLI subprocess + API direct)
│   └── server.py          FastAPI + WebSocket (55+ endpoints)
│
├── Scheduling
│   ├── scheduler.py       Task lifecycle + auto-dispatch
│   ├── concurrency.py     Global + per-agent semaphore control
│   ├── dependencies.py    Task→task execution order constraints
│   ├── priority_queue.py  Urgent tasks jump the queue
│   ├── retry.py           Exponential backoff for transient failures
│   ├── batch.py           Batch create/cancel/status
│   └── recurring.py       Interval + daily scheduled tasks
│
├── Intelligence
│   ├── intent.py          6-class bilingual intent parser
│   ├── orchestrator.py    voice → intent → route → execute
│   ├── voice_commands.py  8 bilingual voice shortcuts
│   ├── templates.py       6 built-in task templates
│   ├── context.py         Full execution context assembly
│   ├── conversation.py    Multi-turn conversation tracking
│   └── agent_router.py    Automatic agent selection
│
├── Agent Management
│   ├── agent_config.py    ~/.osborn/config/agents/ scanner
│   ├── agent_memory.py    Per-agent persistent memory
│   ├── skills.py          Markdown+YAML skill loader (13 skills)
│   ├── profiles.py        5 built-in behavior profiles
│   └── plugins.py         Plugin system (tools + skills + hooks)
│
├── Security
│   ├── permissions.py     Default/Auto/Plan three-level access
│   ├── hooks.py           Pre/PostToolUse interception chain
│   ├── builtin_hooks.py   Security check + archive + auto-memory
│   └── rate_limiter.py    Token bucket per-provider API protection
│
├── Observability
│   ├── analytics.py       Engine + per-agent performance stats
│   ├── health.py          Comprehensive health diagnostics
│   ├── notifications.py   Auto-notify on task complete/fail
│   ├── search.py          Full-text + filtered task search
│   ├── cost_tracker.py    API spend monitoring + budget alerts
│   └── task_log.py        Structured execution timeline
│
├── Integration
│   ├── obsidian_export.py Task history → Obsidian Markdown
│   ├── webhooks.py        GitHub/OpenClaw/custom event triggers
│   ├── heartbeat.py       Agent online/offline monitoring
│   ├── workspace.py       Isolated task working directories
│   ├── migrate.py         V2 → Vox Agents data migration
│   ├── config_validator.py Pre-flight configuration checks
│   └── export.py          Reports (Markdown/CSV/JSON)
│
├── CLI
│   ├── cli.py             10 commands
│   └── ws_client.py       Real-time WebSocket event viewer
│
└── Tools (8 built-in)
    ├── file_tools.py      read, write, edit, glob, grep
    ├── shell_tools.py     bash
    └── web_tools.py       web_search, web_fetch
```

## Tests

```bash
# Unit + integration tests (fast, no external deps)
.venv/bin/python -m pytest tests/test_engine_*.py \
    --ignore=tests/test_engine_e2e_claude.py \
    --ignore=tests/test_engine_retry.py -q

# E2E with real claude CLI (requires auth)
.venv/bin/python -m pytest -m e2e
```

## Skills (13 included)

```
skills/
├── code-review.md       Code quality review (plan mode)
├── test-runner.md       Run tests and report coverage (auto mode)
├── doc-writer.md        Generate documentation (default mode)
├── git-helper.md        Git operations (auto mode)
├── search-codebase.md   Code search and navigation (plan mode)
├── file-organizer.md    File management (default mode)
├── deploy-staging.md    Deployment with test-first (default mode)
├── explain-code.md      Code explanation (plan mode)
├── security-audit.md    OWASP vulnerability scan (plan mode)
├── project-summary.md   Project stats and overview (plan mode)
├── pr-review.md         Pull request review (plan mode)
├── performance-check.md Performance profiling (auto mode)
└── dependency-audit.md  Package vulnerability audit (plan mode)
```

## License

MIT

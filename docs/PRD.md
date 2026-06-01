# Vox Agent — Product Requirements Document

> Version: 3.2 | Date: 2026-06-01 | Status: Active
> Code: ~/Developer/ClaudeCode/01_active/voxAgent/
> Repo: gilosbornhello/vox-agents (private)

---

## Product Positioning

```
VoxLog V1 (2026-04-01): "Give your mouth a save button" — voice → text → archive
VoxLog V2 (Tauri+React+Python): Voice input tool — record then recognize, 110MB
VoxLog V3 Rewrite (2026-04-05): Fork Type4Me → pure SwiftUI + Swift — 2.3MB DMG
Vox Agent (2026-04-06): "OSBORN Agent's ears and memory panel" — AI Command Center
Vox Agent 3.1 (2026-04-09): + Git-based incremental cross-device sync
Vox Agent 3.2 (2026-06-01): + collapsible command-center UI and live LLM model discovery
Vox Agent 3.2.0 live (2026-06-01): + prominent top-bar sidebar toggles deployed to local macOS app and GitHub main
```

**Vox Agent is the Connection Point between OSBORN (Agent system core) and Gilbert (human).**

- All conversations are permanently recorded as Agent memory
- Agent list is a read-only mirror of `~/.osborn/config/agents/`
- Product essence: **AI Command Center** — voice commands to Agents, observe status, dispatch tasks

---

## Core Features

### 1. Multi-Agent Chat Interface

IM-style command-center window (SwiftUI native):

```
+----------+-----------------------------+-------------+
| Agents   |     Chat Area               | Inspector   |
| sidebar  |                             | status      |
|          |  Right = my messages        | tasks       |
| can      |  Left = Agent replies       | engine      |
| collapse |  Flexible width             | can collapse|
+----------+-----------------------------+-------------+
|          Mic  |  8-10 line input...  |  Send        |
+------------------------------------------------------+
```

- Each Agent is an independent conversation
- Agents support Groups for batch forwarding
- Messages tagged with source `agent` field
- Output modes: paste / direct_typing / preview_only / none
- Left and right sidebars collapse completely from center-toolbar controls for full-width chat.
- The center chat pane resizes across narrow and full-window layouts, keeping a readable max content width while compressing the message column on small windows.
- The text input grows to roughly 9 visible lines and guards against stale async polish text.

### 2. Streaming ASR (4 Primary + 13 Backup)

| Provider | ID | Endpoint | Notes |
|----------|-----|----------|-------|
| Local Qwen3-ASR-0.6B | `.sherpa` | `127.0.0.1:{port}/v1` | MLX 4-bit, offline, 300ms poll |
| Bailian CN | `.bailian` | `dashscope.aliyuncs.com` | Alibaba Cloud China |
| Bailian US | `.bailianUS` | `dashscope-us.aliyuncs.com` | Alibaba Cloud US |
| OpenAI | `.openai` | `api.openai.com` | Whisper series |

**Core mechanism: Streaming ASR (not record-then-recognize)**

```
Recording → poll ASR every 300ms(local)/500ms(cloud)
  ├── First result → set textInput
  ├── Extended result → append only new part
  ├── Same result × 2 (~1.5s pause) → auto LLM polish
  └── Corrected result → replace smoothly
```

### 3. 12-Source LLM Provider

| Provider | Use Case |
|----------|----------|
| Doubao (ByteDance ARK) | Polish (China primary) |
| Bailian | Polish backup |
| Claude | Conversation + Tasks |
| OpenAI | Conversation + Polish |
| DeepSeek | Conversation + Reasoning |
| Qwen, Kimi, GLM, Minimax, Ollama... | Various |

LLM provider settings support live model discovery. For Bailian CN, Vox Agent lists all model IDs returned by the current API key so the user can switch away from exhausted free-tier models without hand-entering model names.

### 4. Agent System (from OSBORN Core Workspace)

**Source: WorkspaceScanner auto-scans `~/.osborn/config/agents/`**

Three-tier Agent architecture:
```
OSBORN (core)
  ├── Claude Code, Claude Mac, OpenClaw, Osborn, General
  ├── Sub-agents (Office Hours, CEO Review, Eng Review...)
  └── User-created Agents
```

### 5. Task Execution & Result Flow

```
User speaks or creates task
  → IntentRecognizer (LLM) → structured Task
  → Route: Agent Engine (local) | OpenClaw (:7860) | local-only
  → Real-time flow back via WebSocket → chat bubbles
```

### 6. Cross-Device Incremental Sync (V3.1)

**Git-based sync via private GitHub repo (gilosbornhello/voxlog-sync)**

```
Mac mini                    GitHub Private Repo              MacBook Pro
osborns-mac-mini/    ──→    osborns-mac-mini/       ←──     (pull)
├── history/                ├── history/
│   └── 2026-04-09.jsonl    │   └── ...
├── agents.json             osborns-macbook-pro/    ←──     writes here
├── snippets.json           ├── history/
└── hotwords.json           └── ...
```

**Sync scope:**
- Chat history (daily JSONL, append-only, per-device import cursors)
- Agent configurations (user-created only)
- Personal dictionary (snippets + hotwords)

**Sync triggers:**
| Trigger | Mechanism | Behavior |
|---------|-----------|----------|
| App launch | 3s delay after `applicationDidFinishLaunching` | Background sync |
| Window close (red X) | `NSWindow.willCloseNotification` | Background sync, app stays alive |
| App quit (Cmd+Q) | `applicationShouldTerminate` → `terminateLater` | Async sync, ≤8s timeout |
| Manual button | Sidebar sync icon | Spinner + result toast |

**No account system needed** — DeviceIdentity uses hardware UUID to distinguish devices.

### 7. Dual Storage

**Swift side (HistoryStore.swift):**
```sql
recognition_history:
├── id, created_at, raw_text, final_text
├── character_count, duration_seconds, asr_provider
├── agent, device_id, sync_updated_at
```

**Python side (sqlite_store.py):**
```sql
voice_events (FTS5): id, session_id, raw_text, display_text, polished_text, agent...
memory_digests: digest_type, summary, intent, suggested_tags...
```

### 8. Digest System

| Type | Trigger | Output |
|------|---------|--------|
| Session Digest | Each recording session end | Session summary + intent tags |
| Daily Digest | Daily auto | Daily voice log summary |
| Project Digest | Manual | Project-level knowledge synthesis |

### 9. Deployment

| Metric | V2 (Tauri+React+Python) | V3 (SwiftUI+Swift) |
|--------|-------------------------|---------------------|
| Launch | ~3s | <0.5s |
| Memory | ~200MB | ~40MB |
| Install | 110MB .app | **2.3MB DMG** |
| Toolchain | python+node+rust | Single Swift Package |

Python is optional sidecar — only for local MLX ASR inference.

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| V3.0 | 2026-04-06 | Rebrand to Vox Agent, Multica+OpenHarness fusion |
| V3.1 | 2026-04-09 | Git-based incremental cross-device sync |
| V3.2 | 2026-06-01 | Collapsible three-pane macOS UI, larger chat/input type, 8-10 line input, stale input guard, provider-scoped Bailian CN model discovery |

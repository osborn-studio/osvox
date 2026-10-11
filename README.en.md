# Vox Agent

**A desktop workspace for voice input, work notes, and AI agent execution.**

[中文](README.md) · [English](README.en.md)

Record an idea and sync it to Feishu, or choose a code repository and ask an agent to work there. Review responses, task progress, and permission requests in the same window.

Vox Agent builds on VoxLog's voice capture capabilities. `VoxLog` remains in Swift module names and compatible data paths; the product name is **Vox Agent**.

## Current status

This README describes the current development branch as of **2026-09-26**, not a public production-release commitment.

| Area | Status |
| --- | --- |
| macOS 4.2.1 preview | Built; signature structure, DMG checksum, and packaged-engine startup verified. It has not replaced the running 4.1.1 app; the new UI awaits hands-on acceptance |
| Chat input → Feishu group | Real send-and-readback acceptance completed locally on 4.1.1; this is a local preview service |
| Feishu registration / login | Code, UI, and automated tests implemented; redirect allowlist save and real QR-login acceptance remain pending |
| Team deployment | Shared HTTPS service, quotas, retention/deletion, and recovery exercises remain release gates |
| Windows / mobile | Implementations and verification tools exist; macOS and automated results do not substitute for named-device testing |

Product version metadata declares **4.2.9** (the in-progress dual-platform target, not yet released; `v4.2.8` was used by the macOS pending-input-reasons maintenance release). **4.2.1** is the macOS preview version explicitly packaged from this branch, not necessarily the latest GitHub release or the version installed on another device.

## Two chat send modes

Toggle **Execute with Agent** under **Settings → Sync → Chat Send Mode**:

| Mode | What Send does |
| --- | --- |
| Record and sync (execution off by default) | Saves input and queues it for Feishu if backup is enabled; does not invoke an agent |
| Execute with Agent | Requires a local Git repository, invokes the selected agent in that directory, and displays its response; independent backup settings still apply |

Execution supports Git worktrees. Missing or deleted repositories, application-bundle directories, and a disconnected engine produce an inline error and preserve the input. Explicit repository execution currently uses Claude CLI, which must be installed and authenticated locally.

The toggle applies to future chat submissions. It does not cancel running tasks, change speech recognition/polishing preferences, or disable explicit task creation elsewhere. A working directory is not a filesystem sandbox.

## Features and interface

- **Voice and text input:** streaming recognition, polishing, vocabulary settings, history, and a global voice HUD.
- **Mission Control and Command:** an overview of tasks, approvals, and agent state alongside a conversation workspace.
- **Three-pane layout:** collapsible agent sidebar, user/agent timeline, and Operations inspector.
- **Task controls:** real engine state, running/queued/history views, and actions including pause, resume, and cancel.
- **Scoped approvals:** inspect permission scope, expiry, and approval/denial outcomes inside the conversation.
- **Sync and memory:** existing Git and Notion integration, plus optional Feishu input backup.
- **Shared infrastructure:** Python execution engine, versioned speech/conversation contracts, TypeScript gateway, Web console, and mobile components.

Version 3.2.14 already contained agent invocation and response handling. Newer versions strengthen operations, identity, backup, and explicit send modes. If an older installation does not reply, inspect engine availability, CLI discovery, and authentication before assuming the feature is absent.

## Feishu backup and accounts

```text
Confirm and send text → Durable client queue → Backup service → Feishu conversation
                                                    ↓
                                          Identity and delivery state
```

- Group messages contain submitted text without author IDs, timestamps, or debug headers; angle brackets undergo a safety conversion.
- Identity, event, and delivery metadata stay on the backend. A bot's group-message sender alone does not identify the employee.
- Only newly submitted input is backed up. History, audio, agent responses, and complete conversations in other applications are not automatically uploaded.
- Service acceptance does not mean Feishu delivery. The queue handles retries, deduplication, and uncertain outcomes.
- First Feishu login creates an ordinary member; subsequent logins reuse the bound identity. Credentials use the system credential store, and backup identity comes from authentication.
- Account login does not make local chat history and execution environments isolated between multiple users.

The backup service has a separate entry point and is disabled by default. Prepare destination allowlists, personal identities, and system credentials using the [deployment notes](docs/plans/feishu-backup-server-runbook.md), then create a controlled configuration from the [example](docs/examples/backup-service.json):

```bash
.venv/bin/pip install -e '.[backup]'
.venv/bin/python -m engine.backup_runtime --config /absolute/path/backup-service.json
```

Earlier deployment notes contain historical milestones. Consult the [backup implementation record](docs/plans/feishu-backup-implementation-status.md), [login acceptance checklist](docs/plans/feishu-login-acceptance.md), and [send-mode notes](docs/plans/chat-send-modes.md) for newer evidence. Do not share App Secrets in chat, source code, or employee clients. Team use requires a shared HTTPS service; loopback addresses are for local previews.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `macos/VoxLog/` | Native SwiftUI macOS application |
| `engine/` | Execution, scheduling, tools, permissions, identity, and separate backup service |
| `apps/desktop-tauri/` | Sole Windows-capable Tauri desktop mainline |
| `services/api-ts/`, `packages/contracts/` | TypeScript gateway and versioned wire contracts |
| `apps/web-console/` | Web administration surface |
| `mobile/voxagent-companion/` | Mobile voice, conversation, and approval components |
| `scripts/`, `tests/`, `docs/` | Build tools, verification, tests, and design documentation |

## Local development

Requires Python 3.11+. The native application requires macOS 14+ and a Swift 6.2-compatible toolchain. Node/npm serve the TypeScript workspaces; see the [desktop guide](apps/desktop-tauri/README.md) for Rust/Tauri prerequisites.

```bash
git clone https://github.com/gilosbornhello/vox-agents.git
cd vox-agents
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,mcp]'
npm ci

# Standalone engine
.venv/bin/python -m engine.cli start --host 127.0.0.1 --port 7878

# Another terminal: optional TypeScript gateway
VOXAGENT_ENGINE_BASE_URL=http://127.0.0.1:7878 npm run dev --workspace services/api-ts
```

Native application development (the app manages its local engine lifecycle; launching it does not require the standalone engine above):

```bash
cd macos
swift build
swift run VoxLog
```

### Build a standalone macOS preview

From the repository root:

```bash
.venv/bin/pip install pyinstaller
BUILD_FLAVOR=voxagent-preview VERSION=4.2.1 BUILD_NUMBER=4.2.5 \
  PYTHON_BIN="$PWD/.venv/bin/python" bash scripts/build_voxagent_dmg.sh
```

Outputs are `build/voxagent-preview/Vox Agent.app` and `dist/VoxAgent-v4.2.1-cloud.dmg`, including the Python engine. The script rebuilds the selected build directory; never target a running app's directory. Set `MACOS_SDK` to an installed compatible SDK when necessary. Previews are locally ad-hoc signed, not necessarily notarized or publicly released.

Close the old application and back up data using the [release and recovery guide](docs/RELEASE.md) before installation. The new send mode migrates the task database to v5. Rolling back to an older engine requires restoring the pre-upgrade database; the old engine cannot directly open the migrated database.

## Verification

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check .
npm run check --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
npm run typecheck --workspace apps/web-console
npm test --workspace apps/web-console
(cd mobile/voxagent-companion && npm ci && npm run typecheck && npm test)
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked
(cd macos && swift build && swift test)
```

Latest feature-change evidence on 2026-09-26: Python **1,372 passed, 4 skipped**; native SDK 26.5 build, Swift send-mode harness, DMG checks, and packaged-engine startup with isolated data passed. Full XCTest was not run on this CommandLineTools-only Mac. This record does not claim that every platform suite was rerun for this README update.

Real Claude execution, Feishu QR login, and physical Windows/iOS/Android acceptance are separate gates. Check repository knowledge hygiene with:

```bash
osstack neat --repo . --all
```

## Documentation and contributing

- [Product requirements](docs/PRD.md) · [Technical design](docs/TDD.md) · [API](docs/API.md)
- [Design system](DESIGN.md) · [Desktop/backend contract](docs/desktop-backend-contract.md)
- [Feishu login design](docs/plans/2026-09-26-feishu-login.md) · [Send modes and validation](docs/plans/chat-send-modes.md)
- [Streaming speech contract](docs/streaming-speech-contract.md) · [Cited realtime translation](docs/realtime-translation-contract.md)
- [Release and recovery](docs/RELEASE.md) · [Mobile documentation](docs/mobile/README.md)

Read [AGENTS.md](AGENTS.md) and its referenced [CLAUDE.md](CLAUDE.md) before changes; UI work also requires `DESIGN.md`. Preserve compatible data, keep credentials out of source and logs, and derive organization identity from authentication. The non-mirrored relationship between the two agent instruction files is an explicitly accepted project exception; do not rewrite them merely to silence a tool warning.

## License

MIT.

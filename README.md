# Vox Agent

OSBORN Agent 的语音控制台、执行时间线与可检索记忆。用自然语言把工作交给
Agent，并看到它为什么执行、正在执行什么、用了哪些来源、何时需要你的批准。

> Vox Agent 是 VoxLog 的升级产品，不是换名版录音工具。`VoxLog` 只保留在
> 既有 Swift 模块和兼容数据路径中；面向用户的产品名统一为 **Vox Agent**。

## 从 VoxLog 升级了什么

- **Agent command surface** — 输入或说出任务，路由到目标 Agent，并通过
  `/v1/agents/query` 返回 grounded answer 与 citation。
- **Execution timeline** — 用户指令、Agent 回复、工具调用、步骤状态和耗时在同一
  时间线呈现，不再使用旧聊天气泡。
- **Scoped permission audit** — 批准卡片显示 Agent、工具、路径/命令、风险与过期
  时间；批准/拒绝后原位保留为审计记录，没有盲批。
- **Operations inspector** — 查看运行中、队列/计划、历史/审计，并可执行真实的
  pause、cancel、rerun。
- **Voice-first control** — 输入栏具备 Idle / Listening / Counting / Processing /
  Finalized 状态；全局 push-to-talk HUD 显示实时波形、转写和目标 Agent。
- **Versioned streaming speech** — partial/final、多语言、speaker、monotonic time、
  idempotency、取消与断线游标恢复由 `speech.stream.v1` 契约统一。
- **Cited realtime translation** — 中/日/英双向翻译只接受已认证 final segment
  引用，具备显式远程同意、置信度、术语表、来源时间范围与 typed failure；12/12
  合成语料端到端基准已通过。
- **Enterprise foundations** — admin 鉴权/RBAC、actor-bearing audit、持久 retention
  与 sweeper、principal-bound 组织隔离、可恢复迁移。
- **Cross-platform mainline** — 原生 macOS cockpit + 唯一 Windows-capable Tauri
  shell + Web Admin + iOS/Android companion，共用版本化契约。
- **Honest provider qualification** — ASR/LLM 的“已配置、运行时可用、模型资源齐全、
  真机实测通过”分开记录；录音预览不再伪装成本地转写，失败时不会生成占位文本。

完整 UI 规则见 [DESIGN.md](DESIGN.md)。产品状态和剩余债务见
[审计完成报告](docs/AUDIT_COMPLETION_2026-07-17.md)。

## 下载并在 MacBook Pro 测试

要求：macOS 14 或更新版本。仓库当前为 private，需先登录有权限的 GitHub 账号。

```bash
gh auth login
gh release download \
  --repo gilosbornhello/vox-agents \
  --pattern 'VoxAgent-v*-cloud.dmg'
open VoxAgent-v*-cloud.dmg
```

也可以从 [GitHub Releases](https://github.com/gilosbornhello/vox-agents/releases/latest)
下载最新版 DMG。将 `Vox Agent.app` 拖入 Applications 后首次打开；应用包内已包含
Python engine，不依赖仓库或本机 Python 环境。

如果 Gatekeeper 拦截 private/ad-hoc 签名的测试构建，请在系统设置的“隐私与安全性”
中确认该应用来自你刚下载的 release，再选择打开。不要对来源不明的 DMG 绕过安全检查。

## 产品结构

| Surface | Path | Responsibility | Status |
| --- | --- | --- | --- |
| Native macOS | `macos/VoxLog/` | Agent timeline, voice HUD/input, permissions, inspector, local ASR | Active; release target |
| Windows/cross-platform | `apps/desktop-tauri/` | Canonical Tauri shell, typed Rust bridge, global voice HUD with real native levels, secure settings | Active; physical Windows qualification pending |
| Agent engine | `engine/` | Execution, tools, memory, org policy, retention, speech events | Active; 145-line composition root |
| Gateway/contracts | `services/api-ts/`, `packages/contracts/` | Split legacy/Agent upstreams and validated wire schemas | Active |
| Web console | `apps/web-console/` | Sessions, memory, agents, devices, authenticated admin | Active |
| Mobile companion | `mobile/voxagent-companion/` | Capture, upload, pairing and device flows | Active; physical iOS/Android qualification pending |

The app advertises an exact desktop/backend contract before enabling Agent
commands. A VoxLog-era recorder backend cannot masquerade as a compatible Vox
Agent engine.

## Local development

```bash
git clone https://github.com/gilosbornhello/vox-agents.git
cd vox-agents

python3 -m venv .venv
.venv/bin/pip install -e '.[dev,mcp]'
npm ci

# Start the Python Agent engine
.venv/bin/python -m engine.cli start --host 127.0.0.1 --port 7878

# In another terminal, start the typed gateway
VOXAGENT_ENGINE_BASE_URL=http://127.0.0.1:7878 \
  npm run dev --workspace services/api-ts
```

Windows 本地 ASR 推荐 Sherpa/SenseVoice：

```powershell
py -m pip install -e ".[dev,asr]"
py scripts/fetch_sherpa_model.py
py scripts/verify_windows_sqlite.py --require-windows
py scripts/verify_windows_asr.py --require-windows --require-ready
py scripts/verify_windows_asr.py --provider sherpa-sensevoice --audio SAMPLE.wav --require-windows --require-ready
```

SQLite 探针会用两个 spawned 进程验证 WAL、5 秒锁等待、完整性和提交记录数，
证据不包含文件路径或行内容。ASR 验证 JSON 不保存音频或转写正文；只记录字节数、字符数和 SHA-256。云端 ASR 的
真实凭证 smoke 是独立发布门禁，不会在设置页刷新时自动发起或产生费用。

Build the native macOS app:

```bash
cd macos
swift build
swift run VoxLog
```

`VoxLog` in the last command is the compatibility Swift executable target; the
running app and menu bar product name are Vox Agent.

## CLI

```bash
vox-engine start
vox-engine status
vox-engine task "run pytest"
vox-engine tasks
vox-engine cancel <task-id>
vox-engine tools
vox-engine agents
vox-engine stats
```

## Verification

```bash
# Python (current deterministic baseline: 1,208 passed / 4 skipped)
.venv/bin/python -m pytest -q
.venv/bin/ruff check .

# Contracts, gateway, Web, Mobile
npm run check --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
npm run typecheck --workspace apps/web-console
npm test --workspace apps/web-console
(cd mobile/voxagent-companion && npm ci && npm run typecheck && npm test)

# Canonical Rust shell
cargo fmt --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --all -- --check
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked

# Native macOS
cd macos && swift build && swift test
```

CI additionally enforces npm High/Critical thresholds and a checksum-pinned
RustSec audit. External Claude E2E and physical-device runs are explicit gates,
never silently counted as local passes.

## Privacy and recovery

- Provider credentials and backend tokens use Keychain/keyring-backed storage.
- Raw audio/transcript contents do not enter security audit logs.
- Retention changes are authenticated, persisted, auditable, and support dry-run
  before destructive sweeps.
- Tauri settings migrate by copy from `.voxlog2` (and prior Windows
  `.voxagent`) into the canonical product directory; legacy data is preserved
  for rollback. Windows defaults to `%LOCALAPPDATA%\Vox Agent`.
- Versioned `*.voxagent.json` migration bundles preserve history, vocabulary,
  modes, provider choices, and non-secret sync settings across macOS/Windows.
  They reject ephemeral history and never contain credentials.
- Private Git publishes one credential-free Vox Agent snapshot per device;
  Notion mirrors non-ephemeral history with a keyring-only token; preserved
  previous-app databases import copy-only into the same history model.
- Python engine state, memory, skills, logs, backups, and workspaces now default
  exclusively to the Vox Agent data directory. SQLite uses WAL, bounded lock
  waits, foreign keys, and consistent online backups; Windows CI runs the
  two-process lock probe on every change.
- Organization identity is derived from authenticated credentials, never trusted
  from body-supplied requester/role/tenant fields.

## Documentation

- [Product requirements](docs/PRD.md)
- [Technical design](docs/TDD.md)
- [API reference](docs/API.md)
- [Desktop/backend contract](docs/desktop-backend-contract.md)
- [Streaming speech v1](docs/streaming-speech-contract.md)
- [Cited realtime translation v1](docs/realtime-translation-contract.md)
- [Release and deployment](docs/RELEASE.md)
- [Phase 3–5 execution roadmap](docs/product/2026-07-17-phase3-5-execution-roadmap.md)

## License

MIT

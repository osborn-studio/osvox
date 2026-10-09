# Vox Agent

**语音输入、工作记录与 AI Agent 执行的桌面工作台。**

[中文](README.md) · [English](README.en.md)

你可以先把想法记下来并同步到飞书，也可以选择代码仓库，把指令交给 Agent 执行，在同一个窗口查看回复、任务进度与权限请求。

Vox Agent 延续了 VoxLog 的语音录入能力。`VoxLog` 名称仅保留在 Swift 模块和兼容数据路径中，产品名称为 **Vox Agent**。

它不是换名版录音工具：Agent 执行、权限审批与任务进度是产品的组成部分。

## 当前状态

本 README 描述当前开发分支，截至 **2026-09-26**，不是公开正式版的发布承诺。

| 项目 | 状态 |
| --- | --- |
| macOS 4.2.1 预览包 | 已构建，签名结构、DMG 校验和包内引擎启动检查通过；尚未替换当前运行的 4.1.1，新增界面待实际操作验收 |
| 聊天输入 → 飞书群 | 已在本机 4.1.1 完成真实发送与读回验收；属于本机预发布服务 |
| 飞书扫码注册／登录 | 代码、界面和自动化测试已完成；回调白名单保存与真实扫码验收待完成 |
| 团队部署 | 统一 HTTPS 服务、配额、保留／删除及恢复演练等仍是上线门禁 |
| Windows／移动端 | 仓库内有实现和验证工具；不能以 macOS 或自动化测试结果代替指定设备实测 |

仓库的产品版本元数据为 **4.2.9**（开发中的双平台目标，尚未发布；`v4.2.8` 已用于 macOS "待发送原因" 维护版本）；**4.2.1** 是当前分支显式打包的 macOS 预览版本。不要把它与 GitHub 最新发布版本或另一台机器的安装版本等同。

## 两种聊天发送模式

在 **设置 → 同步 → 聊天发送模式** 切换“交给 Agent 执行”：

| 模式 | 点击发送后的行为 |
| --- | --- |
| 记录并同步（默认关闭执行开关） | 保存输入；如已启用飞书备份，则进入同步队列；不调用 Agent |
| 交给 Agent 执行 | 先选择本机 Git 仓库，再在该目录调用当前 Agent 并显示回复；同时遵循独立的备份配置 |

执行模式支持 Git worktree。未选择有效仓库、目录已删除、目录位于 App 安装包内或引擎未连接时，会提示错误并保留输入。当前显式仓库执行使用 Claude CLI，需要在本机安装并完成登录。

开关仅影响之后通过聊天发送的消息，不取消已经运行的任务，不改变语音识别／润色设置，也不限制从其他入口明确创建任务。工作目录不是文件访问沙箱。

## 功能与界面

- **语音与文字输入**：流式识别、润色、词汇配置、历史记录和全局语音浮窗。
- **任务总览与命令窗口**：Mission Control 展示任务、审批和 Agent 状态；Command 提供会话工作区。
- **三栏界面**：Agent 列表、用户／Agent 时间线、Operations 面板，支持折叠侧栏。
- **任务操作**：连接真实引擎状态，查看运行／队列／历史，以及暂停、继续、取消等操作。
- **范围明确的审批**：在会话中查看权限范围、到期时间和批准／拒绝结果。
- **同步与记忆**：已有 Git、Notion 同步能力，新增可选飞书输入备份。
- **共享基础设施**：Python 执行引擎、版本化语音／会话契约、TypeScript 网关、Web 管理界面和移动端组件。

3.2.14 已有 Agent 调用与回复代码。新版主要加强操作界面、身份与备份链路，并提供显式发送模式；旧机器没有回复时，应检查引擎、CLI 和认证，而不是仅凭版本判断功能缺失。

## 飞书备份与账户

```text
确认并发送文字 → 客户端持久队列 → 独立备份服务 → 指定飞书会话
                                        ↓
                                身份与投递状态记录
```

- 飞书群消息只展示提交正文，不添加作者编号、时间戳或调试头部；尖括号会进行安全转换。
- 身份、事件和投递状态保存在后台。机器人发出的群消息不能单凭发送者识别实际员工。
- 只备份新提交的输入，不自动上传历史、音频、Agent 回复或其他应用的完整对话。
- 服务接受记录不等于飞书已送达；队列处理重试、去重和结果不确定的情况。
- 飞书登录首次创建普通成员，之后复用绑定身份；凭据使用系统凭据库，备份身份来自已认证用户。
- 登录功能不等于本机聊天历史和执行环境已经实现多用户隔离。

备份服务是独立入口，默认关闭。先按[部署说明](docs/plans/feishu-backup-server-runbook.md)准备目标白名单、个人身份和系统凭据，再从[示例配置](docs/examples/backup-service.json)创建受控配置：

```bash
.venv/bin/pip install -e '.[backup]'
.venv/bin/python -m engine.backup_runtime --config /absolute/path/backup-service.json
```

早期部署说明含阶段性待办；最新验收进展以[备份实施记录](docs/plans/feishu-backup-implementation-status.md)、[飞书登录验收](docs/plans/feishu-login-acceptance.md)和[发送模式说明](docs/plans/chat-send-modes.md)为准。App Secret 不应发到聊天、写进源码或分发给员工客户端。团队使用需要统一 HTTPS 服务；本机回环地址只用于本机预览。

## 仓库结构

| 路径 | 职责 |
| --- | --- |
| `macos/VoxLog/` | 原生 SwiftUI macOS 应用 |
| `engine/` | 任务执行、调度、工具、权限、身份及独立备份服务 |
| `apps/desktop-tauri/` | 唯一 Windows-capable Tauri 桌面主线 |
| `services/api-ts/`、`packages/contracts/` | TypeScript 网关和版本化接口契约 |
| `apps/web-console/` | Web 管理界面 |
| `mobile/voxagent-companion/` | 移动端语音、会话与审批组件 |
| `scripts/`、`tests/`、`docs/` | 构建、验证、测试及设计文档 |

## 本地开发

需要 Python 3.11+；原生 Mac 应用需要 macOS 14+ 和兼容 Swift 6.2 的工具链。Node/npm 用于 TypeScript 工作区；Rust/Tauri 依赖见[桌面说明](apps/desktop-tauri/README.md)。

```bash
git clone https://github.com/gilosbornhello/vox-agents.git
cd vox-agents
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,mcp]'
npm ci

# 独立启动引擎
.venv/bin/python -m engine.cli start --host 127.0.0.1 --port 7878

# 另一个终端：可选 TypeScript 网关
VOXAGENT_ENGINE_BASE_URL=http://127.0.0.1:7878 npm run dev --workspace services/api-ts
```

原生应用开发（自行管理本机引擎生命周期，无需为了打开 App 先运行上面的独立引擎）：

```bash
cd macos
swift build
swift run VoxLog
```

### 构建独立 macOS 预览包

在仓库根目录执行：

```bash
.venv/bin/pip install pyinstaller
BUILD_FLAVOR=voxagent-preview VERSION=4.2.1 BUILD_NUMBER=4.2.5 \
  PYTHON_BIN="$PWD/.venv/bin/python" bash scripts/build_voxagent_dmg.sh
```

产物位于 `build/voxagent-preview/Vox Agent.app` 和 `dist/VoxAgent-v4.2.1-cloud.dmg`，包含 Python 引擎。脚本会重建所选构建目录；不要指定正在运行的 App 所在目录。必要时通过 `MACOS_SDK` 指向已安装的兼容 SDK。预览包使用本机 ad-hoc 签名，不代表已公证或公开发布。

安装前关闭旧 App，并按[发布与恢复说明](docs/RELEASE.md)备份数据。新发送模式将任务数据库升级为 v5；回退旧引擎需要恢复升级前的数据库，不能直接用旧程序打开已升级数据。

## 验证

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

2026-09-26 最近一次功能变更验证：Python **1372 通过、4 跳过**；原生 SDK 26.5 构建、发送模式 Swift 验证程序、DMG 校验及隔离目录中的包内引擎启动通过。只有 CommandLineTools 的这台 Mac 未执行完整 XCTest。此记录不是本次重新执行全部平台测试的声明。

Claude 真实执行、飞书扫码和 Windows／iOS／Android 实机验收是独立门禁。仓库文档卫生检查：

```bash
osstack neat --repo . --all
```

## 文档与贡献

- [产品需求](docs/PRD.md) · [技术设计](docs/TDD.md) · [API](docs/API.md)
- [设计系统](DESIGN.md) · [桌面／后端契约](docs/desktop-backend-contract.md)
- [飞书登录设计](docs/plans/2026-09-26-feishu-login.md) · [发送模式与验证](docs/plans/chat-send-modes.md)
- [语音流契约](docs/streaming-speech-contract.md) · [带来源的实时翻译](docs/realtime-translation-contract.md)
- [发布与恢复](docs/RELEASE.md) · [移动端文档](docs/mobile/README.md)

修改前阅读 [AGENTS.md](AGENTS.md) 与其指向的 [CLAUDE.md](CLAUDE.md)。UI 修改还需阅读 `DESIGN.md`。保留兼容数据，不在源码或日志中放入凭据；组织身份从认证信息获取。两份 Agent 指令文件的非镜像关系是项目明确接受的例外，不应为消除工具告警而改写。

## 许可证

MIT。

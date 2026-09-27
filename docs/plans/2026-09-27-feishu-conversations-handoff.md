# HANDOFF：隐藏任务总览 + 飞书 Agent/群组会话（交给 Codex 开发）

日期：2026-09-27。交接人：Claude（设计 + 与 Codex gpt-6-astra 两轮审计共创）。接手：Codex CLI。
**权威设计**：[2026-09-27-feishu-conversations-sidebar.md](2026-09-27-feishu-conversations-sidebar.md)（下称"设计"）。本文件只讲"怎么开发、按什么顺序、怎么验收"；与设计冲突时以设计为准，并在回报中指出冲突。

---

## 0. 开工前必读（强制）

1. 打开并遵守 `CLAUDE.md`（`AGENTS.md` 只是指针）、`DESIGN.md`（任何 UI 改动前完整读完）。
2. 读完设计全文，尤其 §1（审计修正的事实）、§5.3（群读取授权）、§7（分期门禁）。
3. 工作目录与分支：
   - worktree：`/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents-feishu-conversations`
   - 分支：`codex/feishu-conversations`，基于 `codex/qwen-offline-release @ 5af42dd`（含飞书登录/备份；**尚未合入 main**，不要基于 main 开发）。
   - 所有代码必须在外置 SSD（`/Volumes/AIMATE_WORK`）。开工前 `mount | grep -q AIMATE_WORK || echo "SSD NOT MOUNTED — stop"`；未挂载则停止并报告，不要回退到内置盘。
4. 每个阶段一个或多个小提交；提交信息说明阶段号；不要 `git add -A`，只暂存本阶段文件；不要改动与本任务无关的文件；不要推送或开 PR，除非负责人要求。

## 1. 硬性禁止

- **不得调用真实飞书租户**（发消息、读群、拉成员、改应用权限/回调）——除非负责人在当次对话中明确批准该次调用。一律先用 fake transport。
- 不得把 app secret、tenant token、`vox_sso_*`、Keychain 内容写进代码、日志、测试夹具、URL、提交信息或回报。
- 安全审计日志和异常信息里**不得出现消息正文**（沿用 `engine/input_backup_worker.py` 不保留 traceback 的做法）。
- 飞书会话消息**不得**写入 `HistoryRecord`（会被 Notion/Git/Obsidian 同步导出）。
- 未获读取授权的群**不得**返回他人正文（设计 §5.3）。不要实现"打开后实时尾流""首次观测时间窗口""backfill_days"——已被审计否决。
- 不要删除 `MissionControlView.swift`、不要重命名 `VoxLog` 模块/路径、不要新增第二套 Windows 壳。
- UI：状态不能只靠颜色（文字/图标配对）；不用 toast/modal 表示状态；时间线用现有 turn-based 行，不做聊天气泡；amber 仅语音；颜色/间距用 `TF`，几何用 `ChatLayoutMetrics`。

## 2. 已确认的产品决策（不要重新讨论）

| 编号 | 决策 |
|---|---|
| 开关 | 任务总览由设置开关控制，默认**关闭**；关闭时侧边栏只有 Agents + 群组；右侧 Operations 保留 |
| Agents | 飞书CLI 置顶并默认选中；现有 Agents 保留在其下 |
| 群组 | 机器人所在群 ∩ 当前用户所在群；排除外部群/跨租户/`denied_chat_ids`；vox 由 `pinned_chat_ids` 置顶 |
| D1 = C | 本期飞书CLI DM = "个人频道镜像"（界面如实标注），**没有回答**；会回答的飞书CLI 另立项 |
| D2 = A | 仅"Vox 共享授权政策"群（如 vox）可读他人正文；其余共同群仅发送 + 显示本人经 Vox 的提交 |
| D3 = A | 先交付开关；飞书会话先本机单人预览；团队服务器（HTTPS）就绪后才对团队开放 |
| 范围 | 首版单 app、单 tenant；只做 macOS；只支持文字；不支持真实 @；轮询而非长连接 |

## 3. 执行顺序

```
阶段 1（开关，独立可发布）   ←— 现在就做
阶段 0（协议 + 能力探针）   ←— 可与阶段 1 并行；只阻塞阶段 2 以后
阶段 2 团队服务身份门 → 阶段 3 会话发现 → 阶段 4 发送 → 阶段 5 读取 → 阶段 6 语音
```

每个阶段完成后停下来回报（格式见 §8），等负责人确认再进下一阶段。

---

## 4. 阶段 1：任务总览开关（详细规格，可直接开发）

### 4.1 现状锚点（HEAD 5af42dd，已核对）

- `macos/VoxLog/UI/Chat/MissionControlView.swift:3` `enum AgentWorkspace { missionControl, command }`。
- `macos/VoxLog/UI/Chat/ChatSidebar.swift:62-68` "工作区"区块；`:65/:67` `.keyboardShortcut("1"/"2")` 挂在行按钮上。
- `macos/VoxLog/UI/Chat/ChatWindowView.swift`
  - `:30` `@State selectedWorkspace: AgentWorkspace = .missionControl`
  - `:91-94` 切到 missionControl 时清空 `focusedApprovalID`
  - `:102-103` 收到 `.focusPermissionApproval` **只**设置 `focusedApprovalID`（不切 agent、不切 workspace）
  - `:183-208` `switch selectedWorkspace`；任务总览里点审批会设置 `selectedAgent = approval.agentId` + `.command` + `focusedApprovalID`
  - `:310-316` command 时间线用 `proxy.scrollTo("permission-\(id)")` 定位审批卡；`:410` 渲染 `PermissionApprovalCard`
- `macos/VoxLog/VoxLogApp.swift:924-933` `focusPendingApproval()` 打开 chat 窗口后异步 post 通知，`object` 只有 approval.id。
- `macos/VoxLog/UI/Settings/GeneralSettingsTab.swift` 用 `@AppStorage` 存偏好。
- Operations 检查器**没有**审批按钮/scope/定位能力——不要把审批跳转指向它。

### 4.2 要做的改动

1. **偏好**：新增 key `voxagent_show_mission_control`（Bool，默认 `false`）。在 `GeneralSettingsTab` 加开关"显示任务总览（高级）/ Show Mission Control (advanced)"，说明文字用 `L("…","…")` 双语。建议在一个小的共享位置定义 key 常量与读取函数，便于测试（不要在多处写字符串字面量）。
2. **侧边栏** `ChatSidebar`：新增输入 `showMissionControl: Bool`。为 false 时不渲染"工作区"区块（含 section label、两行、Divider），也就不注册 ⌘1/⌘2。
3. **聊天窗口** `ChatWindowView`：
   - 读取偏好（`@AppStorage`）。关闭时 `selectedWorkspace` 必须是 `.command`：初始值依偏好决定；偏好从开→关时立即切 `.command`；从关→开时**不**抢走当前会话（保持 `.command`，用户可自行点任务总览）。
   - `centerPane` 在关闭态永远不渲染 `MissionControlView`（防御：即使状态异常也走 command）。
4. **审批跳转**（关键）：
   - 在 `AppState` 增加 `pendingApprovalFocusID: String?`（窗口未加载时通知会丢，改为写 AppState）。`VoxLogApp.focusPendingApproval()` 同时写入该字段（保留原通知以兼容）。
   - `ChatWindowView` 处理聚焦：根据 id 在 `engine?.eventHandler.pendingApprovals` 中找到审批 → `selectedAgent = approval.agentId` → `selectedWorkspace = .command` → `focusedApprovalID = id`；消费后清空 `pendingApprovalFocusID`。找不到该审批（已过期/已处理）时静默清空，不弹窗。
   - 开关打开时行为不变（仍可从任务总览点审批）。
5. 不改 Operations 检查器、不改引擎、不改飞书代码。

### 4.3 测试

- 扩展 `macos/VoxLogTests/MissionControlTests.swift` 或新增 `MissionControlVisibilityTests.swift`：
  - 偏好默认值为 false；
  - 关闭态初始 workspace 为 `.command`；开→关立即 `.command`；关→开不改变当前选择；
  - 审批聚焦：给定 pending 审批，处理后 `selectedAgent == approval.agentId`、workspace `.command`、`focusedApprovalID == id`；未知 id 清空且不崩溃。
  - 把"选择/聚焦"逻辑抽成可测的纯函数或小模型（参照 `MissionControlModel` 的写法），不要只写源码字符串断言。
- 可补一条源码断言（参照 `ChatWindowSourceTests.swift` 风格）：关闭态分支不引用 `MissionControlView`。
- 注意：本机是 CommandLineTools 环境，`swift test` 可能因缺 XCTest 无法运行。此时必须：`swift build` 通过，并用可运行的方式（小型 harness 或 `swift build --build-tests`）证明测试编译通过；在回报中如实写明"XCTest 未运行"，不得宣称通过。
- 手测（在回报里列出步骤与结果）：默认启动无工作区区块；⌘1 无反应；设置里打开后工作区恢复；关闭态从菜单栏"待批准"入口能落到对应 agent 的审批卡，完整 scope 可见、可批准/拒绝。

### 4.4 验收命令

```bash
cd macos && swift build
cd macos && swift test --filter MissionControl
.venv/bin/python -m pytest -q        # 确认未误伤（本阶段不应有 Python 改动）
```

---

## 5. 阶段 0：协议与能力探针（可并行）

- 新增 `scripts/verify_feishu_conversations.py`：只做**只读**能力探针（列机器人所在群、列成员、读一页历史、DM 发送的 dry-run 构造），默认 `--dry-run`，打印请求形状而不发送；真实执行需显式参数且只在负责人批准后运行。
- 新增 `tests/test_feishu_conversations_probe.py`：fake transport 覆盖分页（`has_more/page_token`，条数不可作为结束判断）、外部群字段、权限不足错误码、429。
- 在设计文档末尾追加"证据表"：每个端点的官方文档链接、所需 scope、频控；未能访问官方原页的项写"尚未验证"。**不得把镜像站结论写成已核实。**
- 门禁（负责人批准后在测试租户执行）：非 @ 群历史是否需要 `im:message.group_msg`、DM 发送响应含 `chat_id`、成员分页、缺权限的错误形态。

## 6. 阶段 2–6 任务清单（逐阶段展开前先回报计划）

规格细节以设计 §2–§6 为准，以下为落地清单与门禁。

### 阶段 2：团队服务身份门
- 修改 `engine/backup_runtime.py`、`engine/backup_app.py`、`engine/feishu_login.py`：新增 `require_feishu_principal`（`auth_method == "feishu"` + 身份表 app/tenant/org/active；不要只看 token 前缀）。新增独立开关 `conversations_enabled`，与 `enabled`（输入备份）互不影响。
- 配置新增 `conversation_policy`：`pinned_chat_ids`、`denied_chat_ids`、`shared_read_chat_ids`（D2-A 政策群，每项含生效时间与设立人，用于审计），全部 `extra="forbid", strict=True`。
- 新增 `deploy/feishu-service/README.md`：单进程、持久盘、TLS 代理保留 Host、代理侧可信 IP 限流；员工 Mac 不持有 app secret。
- 测试：扩展 `tests/test_backup_runtime.py`、`tests/test_feishu_login.py`：拒绝 bootstrap/bearer 主体、错 app、错 tenant、禁用用户、伪造代理头；两个开关独立。

### 阶段 3：会话发现 + 侧边栏
- 新增 `engine/feishu_client.py`（tenant token、按 app/tenant/endpoint 集中限流、分页、429 与业务限流码）、`engine/feishu_conversations.py`（`GET /v1/conversations`）。会话 id 用数据库随机 id；DM 映射绑定 `(app_id, tenant, user_id)`。
- 客户端新增 `macos/VoxLog/UI/Chat/SidebarSelection.swift`（`enum { agent(String), feishu(String) }`）、`macos/VoxLog/Services/FeishuConversationStore.swift`；修改 `ChatSidebar.swift`（Agents 区首行飞书CLI + 新"群组"区）、`ChatWindowView.swift`、`FeishuAccountClient.swift`、`AppState.swift`。
- 同时修 roster 合并（设计 §4）：引擎刷新不得清掉本地 Agent，只在 `.agent` 选择失效时回退。
- 失效规则：登出/换号/换 origin/401 = 账户级清空；单会话 403 只撤该会话；异步结果校验 `(账户, origin, selection, generation)`。
- 测试：Python 覆盖交集计算、外部群、tenant 不符、denied、成员分页失败即拒绝；Swift 覆盖选择模型、引擎刷新不覆盖、默认 DM 只在初次选择生效、换号清空、旧响应丢弃。

### 阶段 4：文字发送（先 DM 后群）
- 新增 `engine/feishu_conversation_store.py`（独立表，不复用 `BackupStore` 的固定 Target）、`engine/feishu_conversation_worker.py`、`macos/VoxLog/Services/FeishuConversationOutbox.swift`。复用 HTTP/UUID/有界重试工具可以，复用固定 Target 模型不行。
- 语义：设计 §5.1 全部条目（eventId 幂等与 409、`sending`→崩溃后 `unknown`、首次 DM 原子保存 `message_id + chat_id`、`【姓名】` 渲染、mention 转义、UTF-8 上限含前缀）。
- `ChatInputBar.swift`：飞书目的地关闭隐式润色；发送锁定文本/目标/eventId；回调只表示"已可靠接收"。发送入口先按目的地分流：飞书会话不进 HistoryRecord、不进输入备份、不进 Agent 路由、不受引擎离线阻塞。
- 测试：设计 §7 阶段 4 所列全部用例；断言一次提交只有一条投递、不触发备份、不触发引擎。

### 阶段 5：读取镜像
- 扩展 `engine/feishu_conversations.py`（`GET /v1/conversations/{id}/messages`），新增 `macos/VoxLog/UI/Chat/FeishuTimeline.swift`（turn-based 行）。
- 只对 DM 与 `shared_read_chat_ids` 返回他人正文；其他群只返回本人经 Vox 的提交记录。每个返回对象（含话题根消息、引用）独立过滤。
- 编辑/撤回：每次轮询重读最近一页按 `message_id + update_time/deleted` 对账；更早的在重进会话/向前翻页时对账，并在界面写明限制。
- `Cache-Control: no-store`；客户端 ephemeral session；正文仅内存。
- 测试：跨用户 DM、伪造游标、未授权群不返回他人正文、退群重进反例（设计 §5.3 的时间线）、政策撤销即时生效、同毫秒消息、编辑/撤回、话题展开过滤。

### 阶段 6：语音接入 + 整体回归
- 修改 `ChatInputBar.swift`（`startRecording()` 自带 `setAgent()` 路由）、`Session/RecognitionSession.swift`（完成即写历史）、`AppState.swift`、`VoxLogApp.swift`（全局热键路由）：录音开始时冻结目的地；飞书会话的转写只成为草稿，不写通用历史、不触发备份；全局系统听写语义不变。
- 测试：录音中切会话、取消、晚到转写、全局热键、润色后切目标、重新登录。
- 全量回归：`CLAUDE.md` 中 Python、TypeScript（若触及）、macOS 命令全部运行。

## 7. 完成定义（每阶段）

- 代码 + 测试同阶段交付；新增测试先失败后通过（TDD）。
- 运行该阶段验收命令，贴出真实输出摘要；无法运行的检查写明原因，不得计为通过。
- 没有未解释的 `// TODO`、没有被注释掉的测试、没有放宽已有安全断言。
- DESIGN.md 约束自查一遍（状态非仅颜色、无 toast/modal、无气泡、TF token）。
- 本阶段未触碰真实飞书租户（或已获批准并记录调用范围）。

## 8. 回报格式（每阶段结束）

```
阶段 N — 状态：DONE / DONE_WITH_CONCERNS / BLOCKED
提交：<sha 列表与一句话说明>
改动文件：<路径列表>
验证：<命令 → 结果（通过数/失败数/跳过原因）>
手测：<步骤 → 结果>（如适用）
与设计的偏差：<无 / 列出并说明原因>
遗留风险与下一阶段前需要负责人决定的事项：<列表>
```

## 9. 已知风险与未决项

- 飞书接口的 scope/频控仅经镜像站交叉核对；阶段 0 门禁前不得写成事实。
- 真实 OAuth 与原生回调尚未验收（见 `docs/plans/2026-09-26-feishu-login.md`），阶段 2 以后依赖它。
- 团队服务器尚未就绪：阶段 3–6 只在负责人本机单人预览，不对团队发布。
- 群历史：本期不承诺所有共同群双向镜像；非政策群仅发送。
- 会回答的飞书CLI（D1-B）不在本期范围，不要顺手实现。

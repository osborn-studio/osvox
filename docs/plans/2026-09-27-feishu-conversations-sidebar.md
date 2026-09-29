# Vox Agent 侧边栏重构：隐藏任务总览 + 飞书 Agent/群组会话（设计 v3，终稿）

日期：2026-09-27。状态：Claude 起草 v1 → Codex (gpt-6-astra, high) 第一轮审计 → v2 → Codex 第二轮挑战 → Claude 合并为 v3。未实施。
证据说明：飞书接口结论来自 Codex 对文档镜像的交叉核对（官方原页抓取被拒）；标注"尚未验证/尚未找到"的项不得当作事实，列为阶段 0 门禁。
基线：`codex/qwen-offline-release @ 5af42dd`（飞书登录/备份尚未进入 main）。

**负责人决策（2026-09-27 已确认）**：D1 = C（本期个人频道镜像，会回答的飞书CLI 另立项）；D2 = A（Vox 共享授权政策群可读，其余共同群仅发送）；D3 = A（先交付任务总览开关，飞书会话先本机单人预览，团队服务器就绪后对团队开放）。

## 0. 需求与已确认决策

- 任务总览由开关控制、默认隐藏；侧边栏只剩 **Agents** 与 **群组**。
- 飞书CLI 为默认 Agent（置顶、默认选中）；现有 Agents 保留在其下。
- 群组 = 飞书CLI 机器人所在群 ∩ 当前登录用户所在群；vox 群因满足该规则而出现并置顶。
- 消息语义：双向镜像（机器人代发并标注发送人；Vox 显示飞书侧消息）。受 §5.3 约束：DM 与 Vox 共享授权政策群双向；其余共同群本期仅发送。
- 开关只隐藏"工作区"区块与任务总览；右侧 Operations 保留。

## 1. 审计后修正的关键事实（v1 的错误）

| v1 假设 | 实际（已核对代码/文档） | v2 处理 |
|---|---|---|
| 审批通知可跳到右侧检查器的审批卡 | `.focusPermissionApproval` 只设置 `focusedApprovalID`；Operations 没有审批按钮/scope/定位能力（`OperationsInspector.swift:285`） | 关闭任务总览时，审批跳转回对应本地 agent 的 command 时间线里现有审批卡；待聚焦 ID 存 AppState 防丢 |
| 保护 `.feishu` 选择即可保留现有 Agents | `loadAgents()` 用扫描结果或本地 store，引擎刷新再**全量替换**（`ChatWindowView.swift:542/582`） | 明确 roster 合并：本地条目保留，同 ID 引擎字段优先 |
| 可复用现有 outbox | 固定 `chat_id`/固定 Target 快照、无 job kind、不保存 DM 响应里的 chat_id、几乎所有错误都归为 unknown（`input_backup.py:78/102/204`） | 新建独立 conversation outbox，只复用 HTTP/UUID/重试工具 |
| `require_principal` 即飞书用户 | 也接受 bearer/bootstrap 身份（`auth.py:242`） | 新增 `require_feishu_principal`（auth_method=feishu + 身份表 app/tenant/org/active） |
| 自己发的消息写 HistoryRecord | HistoryRecord 无账户隔离，会被 Notion/Git 同步导出（`NotionSyncEngine.swift:73`、`GitSyncEngine.swift:184`） | 飞书会话消息**不进** HistoryRecord，独立按账户存储 |
| 解析 `【张三】` 前缀识别作者 | 任何人都能打出同样文本 | 只凭已保存的 `message_id → actor/eventId` 映射显示"张三（经 Vox）" |
| 首次观测成员时间作为历史窗口 | 尚未找到入群时间 API；退群重进可泄漏；`join_message_visibility` 是入群通知可见性，不是历史可见设置 | 删除该规则与 `backfill_days`；改为 §5.3 策略 |
| FeishuTimeline 用消息气泡 | DESIGN.md 禁止聊天气泡 | 用现有 turn-based 消息行 |
| 只改 `syncVoiceTarget` | `ChatInputBar.startRecording()`、全局热键各自路由；RecognitionSession 完成即写历史 | 录音开始时冻结目标；飞书会话的转写只成为草稿 |
| 每台 Mac 本地跑服务 | 员工 Mac 持有 app secret 即可绕过成员检查读取机器人可见的一切 | 团队使用前必须集中部署一台团队服务（HTTPS） |

飞书能力（Codex 通过文档镜像交叉核对；官方原页与真实租户验证列为阶段 0 门禁）：
- 列机器人所在群 `GET im/v1/chats`（`im:chat:readonly`），分页，返回 `external/tenant_key`。
- 列成员 `GET im/v1/chats/{id}/members?member_id_type=open_id`：机器人须在群内，不返回机器人自身，分页不能靠条数判断结束。
- 读群历史 `GET im/v1/messages` 需 `im:message:readonly` **且** `im:message.group_msg`（敏感权限，需管理员审批）；不要申请已停止新增的 `im:message.history:readonly`。
- DM：`POST im/v1/messages?receive_id_type=open_id`（`im:message:send_as_bot`），响应含 `chat_id`；用户须在应用可用范围内。
- 长连接事件：单应用最多 50 连接、多连接竞争消费、3 秒内必须 ack；只能由团队服务集中消费，首版先轮询。
- 群发送上限 5 QPS；其余端点频控以官方原页为准，服务端按 app/tenant/endpoint 集中限流，处理 429 与业务限流码。

## 2. 架构

```
macOS Vox ──HTTPS(vox_sso)──► 团队服务 (backup_runtime 扩展，单进程)
  SidebarSelection                ├─ feishu_login（已有）
  FeishuConversationStore         ├─ feishu_conversations（新：发现/读取）
  FeishuConversationOutbox        ├─ conversation outbox + worker（新，独立表）
                                  └─ feishu_client（新：tenant token、限流、分页）──► 飞书 OpenAPI
```

原则：
- 首版锁定**单 app、单 tenant**（现有 transport 是自建应用 `tenant_access_token/internal`）。身份、token、会话映射、消息归属、缓存键全部包含 `(app_id, tenant)`；`fc_dm` 只是账户内别名，绝不作为全局缓存键。
- 机器人凭据只在团队服务；客户端只能引用服务端签发的随机会话 id；所有读写与游标都校验归属；游标只用于分页，不代表授权。
- 输入备份、Agent 执行、飞书会话三条路径在**发送入口**按目的地分流，而不是事后去重。输入备份与飞书会话各有独立开关：关一个不影响另一个，也不重路由积压消息。

## 3. 部分 A：任务总览开关（可独立先上线）

- 偏好 `voxagent_show_mission_control`，默认 false，入口"设置 → 通用 → 显示任务总览（高级）"。
- 关闭：侧边栏不渲染工作区区块、不注册 ⌘1/⌘2；`selectedWorkspace` 立即转 `.command`；审批通知 → 选中该审批的 agent → command 时间线定位审批卡（完整 scope 可见、可操作）。
- 打开：恢复现状，但不抢走当前会话。`MissionControlView` 代码保留。
- 测试：扩展 `MissionControlTests.swift`：默认值、动态切换、快捷键可见性一致、窗口首次打开与重复聚焦审批。

## 4. 部分 B：会话发现

- `GET /v1/conversations`（`require_feishu_principal`）返回：DM（飞书CLI）+ 共同群（机器人所在 ∩ 用户所在；排除外部群、跨租户、`denied_chat_ids`）。
- 排序：DM → `pinned_chat_ids`（vox）→ 名称。首版不做最近活跃排序（会迫使拉遍所有群消息）。
- 缓存：机器人群列表 5 分钟；成员列表只用于**列表展示**可缓存；正文读取与投递前重新校验，校验失败（网络/分页错误）一律拒绝，不伪装成"已退群"。
- 客户端：`SidebarSelection { agent(String), feishu(String) }`；引擎刷新只在 `.agent` 选择失效时回退；默认选 DM 只在**初次选择**时生效，不周期性抢焦点。
- 时间线隔离：飞书时间线不复用 `agentMessages`/task/approval 数组；每个异步加载结果校验 `(账户, origin, selection, generation)`，不匹配即丢弃，防止旧会话晚到覆盖。
- Roster 合并：本地默认与自建 Agent 保留；同 ID 以引擎字段为准；引擎明确删除/归档的条目按其状态隐藏；引擎断线时保留上次合并结果并标"未连接"，不生成幽灵条目也不清空。
- 空态/错误态（文字 + 图标，不仅靠颜色）：未登录、会话过期、缺权限、无共同群、权限被撤、服务不可达。
- 失效范围：登出/换号/**换服务 origin**/401 = 账户级，取消请求、隔离队列、清空所有正文/草稿/游标；单会话 403 = 只撤销该会话。客户端队列归属绑定稳定账户 `(origin, app_id, tenant, user_id)`，不绑定会轮换的 session token。

## 5. 部分 C：双向镜像

### 5.1 发送
- `POST /v1/conversations/{id}/messages {eventId, text}`：客户端稳定 eventId；同主体同 eventId 且**目标与内容都相同**才幂等返回原结果，目标或内容任一不同即 409，绝不二次发送；冻结收件人/账户/正文/渲染版本；202 只表示"待投递"。
- 独立 conversation outbox：状态 `pending / sending / sent / unknown / failed / membership_lost`；投递前重新校验成员；承认校验与投递之间的竞态（在途消息可能送达）。
- 恢复协议：每条持久化稳定 delivery UUID 与 `sending` 状态；有界重试只在飞书 uuid 去重窗口内复用同一 UUID；进程崩溃后 `sending` → `unknown`，超过去重窗口不盲发；停止重试不得把此前的 unknown 改写成 failed。
- 首次 DM 原子保存 `message_id + chat_id`；响应丢失 → unknown，不换 id 重发。
- 渲染 `【姓名】正文`：姓名限长、去换行；正文沿用显式 mention 转义（`<at …>` 等不被解释），首版不支持真实 @；UTF-8 上限包含前缀与转义后长度。
- 飞书会话不进输入备份、不进 Agent 路由、不写 HistoryRecord；不受本地引擎在线状态或仓库校验阻塞；首版关闭隐式文本润色，发送锁定文本/目标/eventId 防双击。

### 5.2 DM 语义 [已决策 D1 = C]
`send_as_bot + open_id` 是"机器人给你发消息"，这条发送路径**不会**触发机器人的用户消息处理器，因此仅靠它飞书CLI 不会回答（不代表机器人永远不能回复——那需要独立入口）。这改变了"和它说话"的原始含义，必须明确选择：
- **D1-A 个人频道镜像**：你在 Vox 对飞书CLI 说的话，由机器人投递到你与飞书CLI 的飞书单聊（手机上可见）；该单聊里机器人发给你的其他消息也镜像回 Vox。没有"回答"。
- **D1-B 指令入口**：DM 消息经身份鉴权后进入 Vox 引擎某个 agent 执行，结果由机器人回帖到单聊。飞书CLI 成为真正会回答的 Agent；需另立执行入口与权限设计。
- **D1-C（推荐）分期**：本期交付 D1-A 并在界面如实标注"个人频道"，D1-B 单独立项；侧边栏置顶在 D1 确认后生效。

### 5.3 群正文读取授权 [已决策 D2 = A]
机器人能读到的 ≠ 该用户在飞书里有权看到的（群可设置新成员不可见入群前消息）。第二轮审计给出反例：打开会话 10:00:00 → 10:00:01 退群 → 10:00:02 群内发秘密消息 M → 10:00:03 重新入群（不可见入群前历史）→ 10:00:05 下次轮询成员检查通过、拉到 M。**任何仅基于 `create_time` / 打开时间 / 游标 + 当前成员快照的规则都无法消除该漏洞**，所以 v2 的"打开后实时尾流"已撤回。

v3 默认规则（与 D2 选项无关，始终成立）：
- 未获读取授权的共同群：显示在列表、允许经校验的发送；**不返回机器人读取的他人正文**，只显示本人经 Vox 提交的原始记录（不展开他人回复、引用或历史）。
- 读取授权只能来自以下之一，由负责人选择：
  - **D2-A（推荐）Vox 共享授权政策**：有权主体（管理员）为指定群（如 vox）显式建立"该群内容经 Vox 向当前成员共享"的政策——包含范围、生效时间、撤销机制与审计记录。它是**独立的 Vox 授权**，文档与界面不宣称"与飞书可见性一致"。未纳入政策的群保持仅发送。
  - **D2-C 用户身份读取（待研究）**：用用户自己的 token 读取。需要实测具体 API、用户 scope、历史可见性与撤回行为，且要保存 refresh token，推翻登录设计"不保留用户 token"的承诺；实测证明前不作为可交付选项。
  - （v2 的 D2-B"管理员接受越权风险"已删除：接受风险不构成访问授权。）

### 5.4 读取机制
- 只对已获读取授权的会话（DM、Vox 共享授权政策群）轮询当前选中会话（5s，窗口隐藏即停）；按 `message_id` 合并发送回流与拉取结果；处理同时间戳、分页中新增、不支持类型占位。
- 编辑/撤回对账：每次轮询重读最近一页（≤50 条），按 `message_id + update_time/deleted` 比对替换或标记撤回；更早消息的编辑/撤回在重新进入会话或向前翻页时对账。这是明确的一致性限制，写入界面说明，不承诺实时。
- 话题/线程：每个返回对象（含根消息、引用、展开内容）独立经授权过滤，不因"回复较新"放行旧内容。
- 游标绑定主体、会话、查询条件与授权版本；响应 `Cache-Control: no-store`，客户端 ephemeral session。
- 长连接事件（集中消费者）按真实负载另期评估。

### 5.5 语音
- 录音开始时冻结目的地；中途切会话不改投。
- 选中飞书会话时转写只进入草稿，需用户确认发送；不写通用历史、不触发备份。全局系统听写保持原语义。

## 6. 部署前提 [已决策 D3 = A]

团队多人使用 B/C，必须有一台受控团队服务器（HTTPS + 注册的回调地址，单进程、持久盘，TLS 代理保留 Host、承担可信 IP 限流）；员工 Mac 不持有 app secret。现状：登录/回调尚未完成真实验收，服务只在本机 loopback。
- **D3-A（推荐）** 先做 A；B/C 在团队服务器就绪后对团队发布，期间可在负责人本机做单人预览。
- **D3-B** 先只做单人预览（本机 loopback），不对团队开放。

## 7. 分期与门禁

| 阶段 | 交付 | 门禁 |
|---|---|---|
| 0 | 协议文档 + 飞书能力探针脚本（fake transport 测试） | 官方原页 scope/频控证据；指定测试租户验证非 @ 历史、DM chat_id、分页、权限失败（真实调用需负责人批准）。**只阻塞阶段 2 之后，不阻塞阶段 1** |
| 1 | 部分 A 开关（可与阶段 0 并行、独立发布） | Swift 测试 + 手测审批完整 scope 可见可操作 |
| 2 | 团队服务 + `require_feishu_principal` | 员工 Mac 无 app secret；真实 OAuth 回调通过；拒绝非 SSO/错 app/错租户/禁用用户/伪造代理头 |
| 3 | 会话发现 + 侧边栏导航 | 分页、外部群、租户不符、成员刷新失败、登出/换号、旧响应、引擎刷新不覆盖 |
| 4 | 文字发送（先 DM 后群） | 同 event 同内容重放、异内容/异目标 409、双击、并发首次 DM、响应丢失、`sending` 崩溃恢复为 unknown、撤权、429、mention 转义、UTF-8 边界；一次提交只一条投递 |
| 5 | 读取镜像（DM 先验收；群仅限 Vox 共享授权政策范围） | 跨用户 DM、伪造游标、未授权群不返回他人正文、退群重进反例、政策撤销、换号/换 origin、同毫秒消息、编辑/撤回对账、话题展开过滤 |
| 6 | 语音接入 + 整体回归 | 录音中切会话、取消、晚到转写、全局热键；Python 全量、Swift build/test、真实 macOS 操作验收 |

主要文件：
- 新增：`engine/feishu_client.py`、`engine/feishu_conversations.py`、`engine/feishu_conversation_store.py`、`engine/feishu_conversation_worker.py`、`macos/VoxLog/UI/Chat/SidebarSelection.swift`、`macos/VoxLog/Services/FeishuConversationStore.swift`、`macos/VoxLog/Services/FeishuConversationOutbox.swift`、`macos/VoxLog/UI/Chat/FeishuTimeline.swift`、`scripts/verify_feishu_conversations.py`、`deploy/feishu-service/README.md`。
- 修改：`ChatWindowView.swift`、`ChatSidebar.swift`、`ChatInputBar.swift`、`GeneralSettingsTab.swift`、`AppState.swift`、`VoxLogApp.swift`、`RecognitionSession.swift`、`FeishuAccountClient.swift`、`engine/backup_runtime.py`、`engine/backup_app.py`、`engine/feishu_login.py`。

## 8. 共创记录（Claude ↔ Codex）

- 第一轮：Codex 推翻 v1 的 10 项假设（见 §1），v2 全部采纳。
- 分歧：Claude 在 v2 提出"会话打开后的实时尾流"作为未授权群的可读方案；Codex 第二轮用退群重进反例证明任何时间戳/游标规则都无法消除越权，Claude 同意并撤回。v3 改为"未授权群仅发送 + 独立 Vox 共享授权政策"。
- 第二轮补齐：单 app/单 tenant 边界、异目标 409、outbox 崩溃恢复、mention 转义、时间线隔离与 generation 校验、origin 切换与失效范围、备份/会话独立开关、roster 合并细则、未核实事实改为"尚未验证"、编辑/撤回对账机制、阶段 1 不被阶段 0 阻塞。
- 删除的设计：HMAC id、首次观测历史窗口、backfill_days、实时尾流、"接受越权风险"选项、最近活跃排序、200 条 ring buffer、解析前缀识别作者。
- Codex 第二轮结论：修订后"可以作为分期计划实施，但不能承诺本期完成所有共同群的双向镜像"。

## 9. 阶段 0 官方证据补充（2026-09-27）

此前“官方原页未读取”的描述是设计起草时的历史状态。本次已从官方 `https://open.feishu.cn/llms.txt` → 消息/群组索引 → 具体 `.md` 文档直接取回内容（未携带凭据，非租户 API）。以下升级为**官方文档已核对，真实租户尚未验证**，不改变既定授权政策。

| 接口 | 官方原页 | 本期选用 scope / 附加条件 | 文档频控 | 证据状态 |
|---|---|---|---|---|
| `GET /open-apis/im/v1/chats` | [获取用户或机器人所在群](https://open.feishu.cn/document/server-docs/group/chat/list.md) | `im:chat:readonly` 是允许的权限之一；需机器人能力 | 1000 次/分钟、50 次/秒 | 文档列出 external、tenant_key、has_more/page_token；未实测 |
| `GET /open-apis/im/v1/chats/{chat_id}/members` | [获取群成员列表](https://open.feishu.cn/document/server-docs/group/chat-member/get.md) | `im:chat:readonly` 或更窄的 `im:chat.members:read` 等任选其一；操作者在群内；member_id_type=open_id | 1000 次/分钟、50 次/秒 | 文档说明过滤机器人成员；未实测 |
| `GET /open-apis/im/v1/messages` | [获取会话历史](https://open.feishu.cn/document/server-docs/im-v1/message/list.md) | 应用身份可选 `im:message:readonly`；群历史还必须 `im:message.group_msg`；机器人在群内 | 1000 次/分钟、50 次/秒 | 文档明确额外群权限；未实测非 @ 消息 |
| `POST /open-apis/im/v1/messages?receive_id_type=open_id` | [发送消息](https://open.feishu.cn/document/server-docs/im-v1/message/create.md) | 应用身份可选 `im:message:send_as_bot`；用户在应用可用范围内 | 1000 次/分钟、50 次/秒；同一用户 5 QPS、同一群内机器人共享 5 QPS | 文档响应有 chat_id，UUID 去重窗为 1 小时；本期仅 dry-run，没有发送 |

注意：历史消息文档仍列出 `im:message.history:readonly`，本方案不申请它；其“停止新增”的生命周期结论本次未获得额外官方证据，不作为实现前提。以上 scope 是本方案选项，不声称每个端点仅接受这一项权限。

协议、错误/分页规则、探针使用见 [阶段 0 协议文档](2026-09-27-feishu-conversations-protocol.md)。发布门禁仍包含真实租户验证，官方文档核对与 fake transport 测试不替代该门禁。

# Vox Agent 飞书开发输入备份：开发、测试、验收、部署方案

日期：2026-09-26。状态：完成两轮 Opus 5.5 设计审计并落实修正，待开发；最终修订未再交第三轮审计，未实施、未部署。首发为单企业、macOS、专用归档群；个人单聊、话题归档、修订链和 IDE 自动识别列为后续扩展。Windows/mobile 分阶段适配，不包含在首发完成声明。所有阈值是拟定验收标准，不是现有性能事实。

## 1. 目标与范围

员工通过飞书登录 Vox；明确开启工作输入备份后，确认提交的最终文本在后台同步到管理员配置的飞书会话。带可信员工身份、时间、会话及记录编号；仓库未知时明确标记未知。无需逐条弹窗。源操作与同步状态独立。

只同步确认提交的最终文字，不同步录音、临时转写、草稿、取消内容，不抓取其他应用的完整聊天。AI 回复、自动周报、多人共编、全平台和绩效统计暂不在首发。飞书是可读副本，Vox 的工作记录与投递账本是规范状态；安全审计日志不存正文。

## 2. 已核实的仓库事实与接入限制

- engine/app_context.py 是服务所有权根；engine/server.py 只装配与管理生命周期。
- engine/auth.py 已有企业 Principal(user_id/org_id/role)、个人模式 local-admin、Bearer 凭据。不能把个人模式用于多员工归属。当前检查未发现完整飞书登录实现，列为新增工作。
- services/api-ts/src/lib/backend-client.ts 使用配置的引擎令牌；python-backend.ts 允许显式 Authorization 覆盖，但新路由必须拒绝缺失用户凭据，不得回退到共享管理员令牌。
- engine/org_store.py、engine/work_events.py 已有 SQLite 组织/工作事件存储。复用组织、项目概念；不能直接调用自动 commit 的旧方法，假装与 outbox 已形成原子事务。
- macos/VoxLog/Session/RecognitionSession.swift 的 finalized 也包含 retainedInComposer/copiedToClipboard。取消注入仍可写历史；历史 completed 不是外部应用已发送证据。
- engine/conversation_sessions.py 明确为临时会话，不持久化转写。首发不对这类翻译/访客会话启用备份，不改变其数据承诺。
- deploy.sh 调用 scripts/install_alpha.sh，是本地安装入口，不是企业服务器部署脚本。
- 上轮本机 lark-cli 1.0.56 已做群聊/个人单聊发送和历史读取 dry-run；支持 uuid 去重、分页、话题回复。实际租户发送/读取权限未验证。skills 与 CLI 参数有版本差异，以固定版本 help 和契约测试为准。

## 3. 事件语义与两种输入路径

A. Vox 自有 composer：在用户点击发送、提交意图写入本地持久记录时生成 UUID；本地任务和企业备份通过 eventId 关联，两者不是同一事务：两条路径都经客户端持久缓冲独立上传。企业服务器仅对备份工作记录与 outbox 保证同库原子提交。用户修改后再发是新 UUID。Agent 执行失败仍保留“已提交的请求”，不能标记已完成工作。

B. 系统输入/跨应用粘贴：服务端下发版本化渲染上限与敏感规则摘要；客户端分发前按冻结元数据预渲染校验。已知超限或命中时只能由用户明确选择“仅输入（不备份）”或取消/编辑，不能先粘贴再要求缩短。规则缓存缺失/过期时显示备份不可验证，明确选择后方可继续；服务器仍最终校验。分发后服务器拒绝显示“已输入、备份被拒”并保留记录供处理，不提示重发外部输入。粘贴分发不能证明 Cursor/Claude 等收到或发送。首发采用明确的“确认并输入，同时备份”动作；事件类型 input_committed，结果单独记录 paste_dispatched / paste_failed / copied_only / unknown。确认是备份依据，失败仍显示输入未送达，不伪造成功。普通转写完成、ESC、留在 composer 均不触发。无法增加显式确认的现有自动注入路径，首发关闭备份，后续再做可解释的模式。

本地记录先持久化再发网络；网络异常保存 pending_upload。调用外部应用与本地数据库无法原子化，崩溃后 unknown 不自动重放粘贴，防止执行两次。客户端事件表示“本人确认输入”，不是远端任务完成证据。

## 4. 推荐架构

首发：macOS 持久发送缓冲 → HTTPS 反向代理 → 独立 backup_app API → SQLite 工作记录+outbox → 后台 worker → 飞书应用机器人 → 专用归档群。后续支持单聊目标，身份策略不变。

首发单主机、单引擎进程、单 worker，SQLite WAL+本地持久磁盘，不使用网络文件系统，不多副本共享 SQLite。worker 属于专用 BackupAppContext，复用现有 AppContext 的显式依赖注入模式但不构造 Agent 执行服务；启动/停止由专用 lifespan 管理。无需先引入 Redis/Celery/Kafka；扩展至多实例时另做 PostgreSQL 迁移与并发租约验证。

建议生产 worker 直接调用飞书 HTTP API；CLI 用于权限预检、测试投递、对账和运维。这是对前一轮“生产调用 CLI”的收敛：避免正文出现在进程参数、CLI 自动更新和输出格式变化。两者复用相同平台能力。如果坚持 CLI 试点，必须无 shell、固定二进制及版本、独立 profile、超时/输出限制、受限服务账号，并验证正文安全输入方式；未满足则不能进入生产。

## 5. 身份、授权、目的地

飞书登录走系统浏览器和服务器授权码交换；服务端校验一次性 state、有效期、回调白名单、企业 tenant allowlist，读取官方用户信息，唯一绑定 (tenant_key, app_id, open_id) → Vox user_id。姓名是展示字段，不是身份主键，不按邮箱自动合并账号。

桌面回传只携带短时单次 exchange code，绑定发起设备的随机 challenge；以 verifier 换取 Vox 会话，不能把长期 token 放深链 URL。第三方 PKCE 能力以当前官方协议核实；无论如何本地 exchange 都必须防截取重放。Vox 会话建议短期 access token 15min、轮换 refresh 7d（哈希持久化、复用检测、设备撤销）；须与 AuthService 集成，所有请求检查用户 active 状态，不能绕过现有 require_principal。飞书用户令牌只用于登录，不作为后台发送依赖。停用/撤销提交成功后的下一次请求必须拒绝；worker 每次发送前重新检查用户/项目/目标政策并暂停已撤销记录，已发出的在途请求不能保证撤回。可保存经平台验证的 tenant-scoped user_id/union_id 作为应用迁移辅助，实际语义与权限在 P0 验证；禁止凭邮箱自动跨应用合并。

首发不部署 TS 备份网关，桌面经 TLS 代理直达严格校验的 backup_app；不影响现有本地 TS 网关。若以后增加备份网关，其独立进程禁止配置共享引擎令牌，透传用户 Authorization；备份服务独立严格校验所有字段，不相信 X-User-ID、请求体 actor/org。禁止缺 token 回退共享服务凭据。仅管理员配置目的地，普通成员可提交本人记录、查本人状态；管理员查组织投递状态，原文读取仍受明确项目/组织策略限制。

服务端维护 target allowlist：tenant、app、chat/user id、名称、scope、enabled、version。客户端只传配置引用，不能提交任意 chat_id、webhook 或 URL。配置变更用版本检查，记录操作人。每条 outbox 固定目标版本，不随默认群变化重定向积压数据；旧目标停用则暂停旧队列，迁移需显式受审计操作。

机器人必须在目标群且具备发送/读取权限；单聊须验证应用可用范围及会话关系，不能读取任意两人的私聊。备份界面持续显示目标及可见范围；群成员后来变化会影响可见性，不能承诺固定读者名单。

## 6. 仓库识别

优先级：Vox 托管任务明确 working directory → IDE/CLI 显式传来的工作区 → 用户本次选择 → 当前会话已确认绑定 → unknown。人员负责项目只提供候选，不能自动归因。应用窗口标题或 AI 推测不作可信仓库证据。

客户端对允许目录运行 git 只读解析（绝不执行仓库脚本）：获取 remote、分支、worktree；移除 remote 内凭据，不上传本地绝对路径。与服务端允许的 repo catalog 匹配；多 remote、无 remote、多根工作区、子模块不能唯一判断时要求选择或保留 unknown。分支为可选快照，不以分支名当仓库唯一键。

记录 repo_source=task/ide/manual/session/unknown。项目成员资格由服务端验证；客户端仓库信息是上下文声明，不能作为执行授权凭证。开始输入时冻结目标应用/工作区快照，发送时检测切换并提示，避免读取到 Vox 或飞书自身窗口。

## 7. 数据与 API 契约（新增 v1）

新增专用 backup.db，工作正文与 outbox 在同一连接/事务持久化；不复用安全 audit 表。与现有 WorkEvent 的关系使用引用/显式适配，不双写两个数据库宣称原子性。

表：
- identity_binding：唯一 tenant/app/open_id、Vox user_id、状态；凭据另存。
- backup_target：org_id、kind、receive_id、app_ref、version、enabled、显示/可见策略。
- backup_record：org_id、actor_id、event_id、session_id、client_sequence、source_kind、occurred_at、received_at、text、payload_hash、repo_id/source、project_id、revision、supersedes_id、target_version。
- backup_delivery：record_id、target_id/version、part_no、uuid、status、attempts、first_attempt_at、next_attempt_at、lease_owner/until、message_id、safe_error_code。
- backup_audit：操作者、事件 ID、动作、时间、结果，不存文字/secret。

唯一键：(org_id, actor_id, event_id)；投递唯一：(record_id, target_version, part_no)。重复相同规范化 payload 返回原记录；同键不同 payload 返回 409。hash 覆盖文本及冻结的语义字段，不包含服务器时间。

POST /v1/input-backups：eventId、sessionId、sequence、sourceKind、occurredAt、text、可选 repo/project 信息、targetConfigVersion、relatesToEventId、inputOutcome。sourceKind=input_result 时引用原 eventId；服务端验证同组织同作者且原记录存在，只接受固定枚举结果。客户端按原eventId和结果事件类型确定性派生补充eventId，载荷一经入队不可变化；同键不同结果409。每个输入仅一条终结结果，重复重放幂等；结果在原输入上传ACK后提交，依赖缺失先留在本地等待。它占独立会话sequence、独立飞书消息，不调用修订API；不能凭结果记录证明外部应用已发送。拒绝未知字段，actor/org 由 Principal 注入；项目权限、当前策略、配额与目标有效性全部验证。新建事务提交后 202（accepted）；重放 200；绝不把 accepted 展示为 delivered。400/403/409/413/429 分别有稳定错误码。

GET /v1/input-backups/{id}：仅本人/明确授权者；返回状态及消息 ID，默认不返回正文。
GET /v1/input-backups?cursor=...：本人状态列表，分页游标绑定用户/过滤条件。
后续扩展（首发不实现）POST /v1/input-backups/{id}/corrections：新不可变修订，验证同组织/作者权限，显式 supersedes。
管理接口：targets 读写、pause/resume、retry/reconcile、受控删除；全部 require_admin + 版本检查 + 元数据审计，重试不能改记录正文。

完整扩展设计的正文上限建议 64KiB UTF-8；预渲染后按 8KiB 预算分段（含编号/header），不截断 Unicode，最多 16 段，超限 413 且客户端保留待处理。具体飞书限制在联调中核实。部分成功有 partial 状态；只有全部分段确认才 delivered。普通文本也要转义飞书 @mention 控制语法，用户文本不可触发 @all 或伪造系统 header；原文保留在受控存储，对外编码及还原规则测试。

## 8. 投递、重试与对账

状态：pending → sending → delivered；显式可重试失败进入 retry_wait；超时/断连/发送后崩溃进入 unknown；权限/目标问题 blocked；超预算 dead_letter；部分成功 partial；删除/停用 cancelled 或 suspended。

飞书 uuid 由 (org_id, actor_id, eventId, target_id, target_version, part_no) 确定性派生，禁止使用自增数据库ID；长度适配平台要求。每次 HTTP 发送前先事务提交 sending、attempt_started_at 和首次可能投递时间，HTTP 返回后再写结果；计时源与服务器时钟偏差纳入测试。同一尝试重试不换 UUID。飞书去重窗口为 1 小时，不能宣称端到端 exactly-once。

429 按 Retry-After（如有）与带抖动退避；只有明确平台拒绝/请求发送前失败才归为确定未投递，这类重试不受一小时unknown窗口限制；任何曾出现的不确定尝试不能被后续429覆盖为确定失败。超时/5xx 视为可能已投递，在首个发送时间起 50 分钟内使用同 UUID 有界重试。401 只刷新一次应用 token；403/无群成员资格暂停目标并告警；格式/长度错误不无限重试。默认串行每目标每秒 1 条，全局每秒 5 条，最终按租户实测限频校准。最大 12 次主动尝试，超过 24h 未解决进人工处理队列。

未知结果接近/超过去重窗口后禁止盲发：分页读取目标消息（必要时展开话题），以记录编号、分段、机器人身份、目标匹配，找到则补记 message_id；未找到不是严格未投递证明。证据不足保留 unknown，由管理员对账后显式重发，提示可能重复。消息正文标识不能单独当可信凭证。worker 租约原子领取，崩溃后 sending 先变 unknown，过期 worker 不可写回；停机完成/超时后释放，不能并发重发。

顺序按 session sequence 分段串行；一个会话 blocked 不阻塞其他会话。乱序到达保留 sequence，不宣称严格全局有序。所有读取者按事件 ID/修订关系去重，不能把消息数当工作量。

## 9. 保留、删除、密钥与运维

初始提议：服务端正文 30 天、投递元数据 90 天；非终态正文不自动到期删除，超过上限进入显式人工处置。客户端在 delivered 且经过24h（覆盖至少一个快照周期）后才可清理本地正文，不能在仅202 accepted时清理；未上传内容最多 7 天，到期显示待处置，不默默声称备份成功。容量上限每设备 10,000 条/100MiB，满后原操作可继续但明确“未备份”，禁止丢弃队列冒充已接受。

密钥只在服务端专用 keyring/secret manager，桌面使用 Keychain；不提交 .env，不将正文/token 写日志、追踪、异常或 CLI 参数。磁盘和离线备份加密。敏感模式检测在客户端和服务器防误发，但不声称完整识别，命中进入 blocked_sensitive 并允许明确处理。

关闭同步不等于删除旧记录；用户可暂停未来记录，待发送记录进入 suspended 并允许取消。发送中的请求存在竞态，显示其结果。删除须限定记录、dry-run、授权及审计；本地/服务端删除与飞书撤回分别追踪，不保证群成员导出、转发、截图及企业留存同步消失。删除 tombstone 写入快照之外的独立追加日志，确认该日志持久化后才返回删除成功；日志只含记录标识和动作，异地复制。备份副本按保留周期过期，恢复时重新应用删除 tombstone。客户端延后清理仅辅助恢复，不提供零RPO保证；已删本地副本且服务端快照缺失、飞书亦不可读时仍可能损失，必须按RPO明确接受。

指标只含数量/延迟/错误码：队列最老年龄、unknown/dead_letter/blocked 数、接受与投递延迟、429、token刷新失败、磁盘余量；不得以个人文字量生成绩效分数。

## 10. 分阶段开发任务

每阶段单独可回滚，默认功能旗标关闭；下表文件为预计接入点，不代表已创建实现。大型行拆成下列子任务提交，每子任务约 2–5 文件。

| 阶段/任务 | 依赖 | 预计接入点 | 验收与验证 |
|---|---|---|---|
| P0a 飞书能力探针 | 无 | 新 scripts/verify_feishu_backup.py、测试夹具 | 用专用测试群和指定测试用户完成发/读/uuid重放/分段/话题/撤回；输出脱敏证据，不读取无关群 |
| P0b 事件路径盘点 | 无 | RecognitionSession、实际 composer submit 调用链、测试 | 标出确认、取消、注入失败、外部未知五条路径；不得用 finalized/completed 替代提交 |
| P1a 飞书身份绑定 | P0及独立入口路由隔离测试 | 新身份服务、org schema、测试 | 错企业/state重放/账号禁用均拒绝，双设备绑定同一个人 |
| P1b 会话与网关 | P1a | AuthService、backup_app路由、contracts、测试（TS网关延期） | 身份贯穿网关/引擎；缺 token 不回退共享凭据；撤销及时生效 |
| P2a 目标配置 | P1 | 新 backup_targets 服务/API/测试 | 管理员可配置；成员不能指定任意群；禁用目标停止后续发送 |
| P2b 原子记录/outbox | P2a | 新 backup_store、migration、API、tests | 崩溃不能出现记录与队列半写入；同 UUID 重放及冲突正确 |
| P2c 飞书 transport | P0a/P2b | 新 feishu_transport、fake server、tests | token刷新、请求编码、超时、限频、业务错误统一分类 |
| P2d worker 与对账 | P2c | worker、AppContext/server、tests | 重启、租约、unknown与跨1小时处理；绝不无限重发 |
| P3a macOS 本地缓冲 | P2b | 新 BackupBuffer/BackupClient、Swift tests | 离线/重启不丢已落盘记录，用户切换不串号 |
| P3b 提交接入与状态 | P0b/P3a | composer submit、RecognitionSession周边、UI tests | 只同步明确提交；注入状态与备份状态分开；遵循 DESIGN.md 的内联状态/非颜色单一提示 |
| P3c 仓库绑定 | P3a | repo context provider、catalog API、tests | worktree/多根/无git/切应用/手动覆盖/unknown 均正确 |
| P4a 完整联调与故障演练 | P1–P3 | E2E脚本、报告模板 | 下节门禁全部通过并记录版本与操作者 |
| P4b 部署制品与运行手册 | P4a | 新 deploy/backup-service 配置、CI、运维文档 | 测试环境安装、备份恢复、密钥轮换、关闭开关与回滚演练通过 |
| P5 灰度上线 | P4 | 企业服务器、已签名 macOS 包 | 5人→20人→全团队，每阶段观测达标后扩大 |

检查点：P1 验证真实身份闭环；P2 用合成记录验证投递全状态；P3 用真实 macOS 验证提交语义；P4 验证恢复和权限后才允许 P5。部署操作者批准具体环境与可见对象是上线门禁，不阻断前面的开发测试。

缩减首发后粗略工程安排：P0 1–2天，身份/独立入口3–5天，存储投递对账4–6天，macOS提交/缓冲3–5天，联调部署恢复3–5天；约14–23工程人日，飞书审批和灰度观察另计，扩展功能另估。以 P0 盘点修正估计，不把外部等待算成编码完成。

## 11. 测试矩阵与发布门禁

| 层次 | 必测案例 | 通过标准 |
|---|---|---|
| 单元/契约 | strict schema、UTF-8边界、mention转义、稳定UUID、冲突hash、目标版本、租户隔离 | 预期错误码与序列化快照；无静默截断 |
| 身份安全 | forged actor/org/header、过期/重放登录、refresh复用、服务令牌替代员工、离职/取消授权 | 未授权请求不落正文、不排队、不访问他人状态 |
| 事务 | record插入后、outbox前故障；commit后响应前断开 | 事务全有或全无，重放返回同一记录 |
| Worker故障 | 发送前崩溃、飞书接受后丢响应、写回前崩溃、租约过期 | 无静默丢失；不确定明确unknown；过窗不盲发 |
| 重试 | 429/Retry-After、401刷新失败、403、5xx、网络超时、CLI/API错误响应 | 有界退避；永久错误暂停；其他会话继续 |
| 输入体验 | 草稿/ESC/复制/粘贴失败/双击/编辑重发/切用户/离线/磁盘满 | 事件语义准确；双击同动作一个事件；失败状态可见 |
| 上下文 | 同人多仓库、多worktree、monorepo子目录、远程仓库、无remote、repo URL含凭据 | 不误归属；凭据不出设备；未知不推测 |
| 读取完整性 | 超50条分页、分段、话题、修订、撤回、时间边界 | 按event重建文本一致，缺段明确报告；不遗漏回复 |
| 运维 | 机器人移出群、目标变更、停用、删除竞态、密钥轮换、时钟偏差 | 队列不偷偷改目标，元数据审计可追踪 |
| 恢复 | DB在线备份、备份损坏、还原旧快照、含删除tombstone、未知发送 | 先暂停投递再对账，不批量重放历史 |

自动化：pytest+fake Feishu HTTP server，不依赖付费 Claude 或真实飞书；模拟时钟跨越1小时，不能靠真实sleep跑测试。首发backup_app验证入口/响应与身份；未来引入TS网关时再验证认证透传，Swift 使用可注入存储和网络故障。必要新增 fixture 验证协议兼容旧客户端；新字段可选或使用新端点，禁止破坏原有输入路线。

真实 E2E 单列报告：指定测试租户/群/用户、版本、commit、设备型号/OS、操作者、时间、输入event_id、message_id、读回对账结果及错误码，正文使用合成数据。授权只针对测试目标和模板，不能任意向真实同事发消息。CLI dry-run不算E2E通过，Claude设计审计不算测试通过。

性能建议门槛（测试机规格写入证据）：50模拟员工，总计1000事件；正常网络单目标持续0.5 event/s、突发5 event/s 60秒；零静默丢失，每个重复必须可追溯到故障注入或unknown人工重发审计；摄取响应p95<300ms，仅无积压/无故障/单段基线投递p95<10s。突发300条以单目标1条/s测量，起始空队列时从首条接受起≤360秒排空；多段扩展按实际消息段数/有效速率加20%余量，不套用10秒门槛。输入主操作不等待飞书，附加本地落盘p95<50ms（超出时界面显示处理中，不伪造已持久）。容量10000记录压力测试、断网1h恢复最终对账全部可解释。持续队列最老>5min告警，unknown出现即进入运维列表；阈值经试点调整。

受影响完整检查：
```
.venv/bin/python -m pytest -q
.venv/bin/ruff check .
npm run check --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
(cd macos && swift build && swift test)
```
修改 web 管理面再跑其 typecheck/test；修改 Tauri/mobile 再跑 CLAUDE.md 对应检查及真实设备验收。文档方案阶段不运行这些并声称功能已验证。

## 12. 部署拓扑与操作顺序

建议首发：企业内网 Linux VM + TLS反向代理 + 新独立 engine/backup_app.py 入口和 BackupAppContext，持久本地加密磁盘。该入口不导入 engine.server、不实例化终端/Agent调度执行服务，只挂载登录、备份、目标管理和必要健康路由。测试枚举 app.routes 与严格白名单完全相等（含禁用公开文档调试端点），进程无 shell/仓库执行能力或生产开发机凭据。不能仅靠反向代理屏蔽或profile关闭现有全功能engine。

首发不部署企业TS网关，未来若引入则采用独立无共享服务令牌实例；原本地 voice upstream 保持不变；明确桌面“本地执行服务地址”和“企业备份服务地址”分离。新服务采用 enterprise mode，拒绝 personal mode 启动。SSO回调域名、飞书API出站、公司VPN/内网接入按实际环境配置；当前尚无已指定服务器/域名。

1. 测试/生产分别建立飞书自建应用与目标群；最小权限确认发送和读回，生产应用不继承个人 CLI 的大量文档/邮箱权限。凭据由运维写入 secret store。
2. 固定依赖、镜像/包摘要、DB schema版本；生成签名发布物。CI安全检查沿用现有门禁，新增秘密扫描及数据库迁移测试。
3. 设置 INPUT_BACKUP_ENABLED=false、WORKER_SEND_ENABLED=false、企业租户、持久卷、密钥引用、限流/容量/保留配置；这些变量为拟新增配置，不是现有命令。
4. 离线/在线一致性备份现有DB（SQLite backup API，不简单复制活动 db 忽略 WAL），执行只增不删迁移；单独 migration job、schema锁及版本检查。
5. 启动服务，仅检查健康、登录、授权、接收事务与假 transport；liveness只测进程，readiness检查数据库/迁移/secret可用；飞书故障不导致摄取服务反复重启。
6. 测试环境启用真实投递，用受控样本验证群与单聊、读回、重复键、重启。预检失败时保持生产发送关闭。
7. 生产先启用5人（至少含研发/PM），macOS客户端显示企业登录和目标；24–48h稳定后20人，再观察3–5工作日扩大。只启用已验收平台。
8. 巡检队列、错误、登录归属和对账；发布前指定应用管理员、服务值班人、验收负责人，填写实际姓名。

回滚：先关闭 worker 外发，再停新摄取/关闭客户端新功能；等待或中止在途请求并标unknown，保留队列和数据库。回滚到兼容当前schema的前一服务镜像；首发采用 additive migration，旧版本不理解新数据时不做破坏性降级。恢复数据库快照必须停发、应用删除清单、与飞书对账回填 message_id 后再恢复；无法证明完整时保持暂停或unknown，不以“搜索没找到”自动重发。服务端暴露单调 restore_epoch（存于快照之外的运维状态，每次恢复递增）；客户端同步握手发现epoch变化后重交仍保留的记录。恢复期提交一律进入reconcile_pending，先与飞书核对，不能直接投递；若客户端已无副本则按RPO报告缺口。稳定 eventId 支持客户端重交；不能从旧备份直接自动重发。回滚不撤回已经发出的消息。

备份/灾备建议：每小时一致性加密快照+每日异地副本，初始目标RPO≤1h/RTO≤4h（非零丢失承诺）；上线前实际恢复演练计时。客户端已ACK后不能作为灾备唯一来源。磁盘故障RPO风险需由部署负责人接受，若要求零/分钟级RPO则先升级存储复制方案。定期检查还原、密钥解密、tombstone恢复与权限。

## 13. 待确认但不阻断设计的实施输入

- 企业 tenant/app、生产/测试群或单聊对象、管理员和运维负责人。
- 首发 macOS 是否符合团队实际；若 Windows 是多数，调整平台顺序并增加真实Windows验收。
- 保留天数、备份RPO/RTO、服务器/域名/VPN方案。
- 系统输入是否采用明确“确认并输入，同时备份”；不能把自动粘贴说成外部聊天已发送。
- 飞书机器人实际 scopes/可用范围、登录API版本与客户端回调方式，P0用官方当前文档和租户验证锁定。

## 14. 参考与验证边界

- 本仓库 CLAUDE.md、engine/auth.py、engine/app_context.py、engine/work_events.py、engine/conversation_sessions.py、services/api-ts/src/lib/python-backend.ts、macos/VoxLog/Session/RecognitionSession.swift、deploy.sh。
- 飞书发送消息：https://open.feishu.cn/document/server-docs/im-v1/message/create
- 飞书历史消息：https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/list
- 官方SDK uuid 1小时去重：https://larksuite.github.io/oapi-sdk-java/com/lark/oapi/service/im/v1/model/CreateMessageReqBody.Builder.html
- 飞书登录用户信息：https://open.feishu.cn/document/server-docs/authentication-management/login-state-management/get

以上外部接口为实施核对入口，未声称目标租户已授权或首发协议已联调。本轮结果仅为源码检查、CLI能力证据和设计审计。

## 15. Opus 审计后收敛的首发边界（优先于扩展章节）

- 只做专用群、普通独立文本消息、手动仓库/unknown。单聊、话题、跨应用完整回复采集、修订API、IDE自动识别列入后续，不阻塞首发。旧消息纠错首发通过人工新记录引用旧eventId表达，暂不承诺自动覆盖汇总。
- 首发单条最终渲染上限8KiB UTF-8（含元数据与转义），超限返回413、保留本地并提示缩短/分次确认；不静默截断。64KiB、自动分段及partial属于后续扩展，届时执行对应测试。
- 单worker使用进程排他锁防双启动、重启sending→unknown；暂不实现分布式租约/fencing。扩展至多worker前才增加租约测试；当前不允许热备worker同时投递。
- §10 P1b首发仅做身份会话/直连API，TS生产网关改动延期；P2d接入BackupAppContext和backup_app；P3c首发只做手选catalog及unknown。新增独立入口隔离测试在P1前完成。
- 飞书消息必须显示 source_kind 和提交/注入结果。先发送未知状态时写“外部应用送达未验证”，之后如需补充结果用关联eventId的新状态记录，不能把粘贴当对方已提交。自有composer只说明用户提交，Agent执行结果独立。
- P0实际去重超过1h与撤回能力验证可作为独立长时实验，记录起止时间；不为等时实验阻塞日常单元测试。若结果不明，保持过窗不盲发策略。
- 任一主操作成功/备份失败组合可被用户看到；“零静默丢失”仅覆盖健康存储和已验证恢复场景，不覆盖明示RPO内的灾难损失。

审计过程与逐项处理见同目录 2026-09-26-feishu-input-backup-audit.md。

## 16. 最终复审修正的验收用例

- 预分发检查：8KiB边界、转义后膨胀、规则变更、离线规则过期、敏感命中，验证选择前不粘贴、不排队；分发后服务端拒绝显示准确状态且不重放输入。
- input_result：跨组织/作者引用拒绝、原事件未到达时保留依赖、双重回调同UUID、不同结果409，原输入与结果消息可独立查回且不被统计为两项工作。
- restore_epoch：恢复后客户端有/无副本、离线再连、重复握手、回滚旧目标版本，全部先对账；epoch不可随DB回滚下降。

实施时以最终首发边界和本节为准；扩展能力单列后续里程碑。

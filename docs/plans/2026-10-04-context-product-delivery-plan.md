# Vox Agent：Context 产品开发、测试、验证与部署总计划

日期：2026-10-04（Asia/Shanghai）。适用产品：OsborN Studio 内部 Vox Agent。
本文件是后续 osstack Loop Engineering 的执行入口，不是“所有功能已完成”的报告。

## 1. 产品定义与范围

Vox Agent 的主要工作是帮助成员记录个人和团队 Context，尤其是编程过程中的意图、决策、进展、验证与阻塞。主要入口是 Open Context Flow；Agent 执行是可选扩展，不占据默认界面，也不因记录 Context 自动触发。

默认导航：

```
群组
  Open Context Flow       ← 启动默认选中、主要输入入口
可选 Agents（默认折叠）
  osbornpa
  ostag
  hermes
  openclaw
  osbornalpha
其他飞书会话（默认折叠；能力未开时明确提示）
```

个人与团队的边界：选择 Open Context Flow 并点击发送意味着向团队群分享；可选 Agent 的输入不通过此群备份路径投递飞书，但执行模式会交给配置的引擎，且通用历史仍遵守用户启用的 Git/Notion 同步设置。后续个人 Context 收件箱要明确“个人/团队”可见性，不能把个人内容默认发到群。

非目标：本轮不做通用机器人市场、任意代码热替换、Lua 插件平台，不采集其他软件的完整对话，不按输入字数评价员工绩效。周报必须允许本人核对，不能把“输入意图”当成“完成工作”的证据。

## 2. 基线与状态口径

云端投递、4.2.4、Polish 30样本、ASR音频与备份故障为此前会话交接信息，本轮没有重新访问生产复核，不视为本轮 LIVE_VERIFIED。后续各任务必须重新采集带时间戳的证据；本轮证据仅见 sidebar-groups-verification.md。

| 项目 | 基线/状态 | 剩余边界 |
|---|---|---|
| 云端登录和备份 | api.osbornvox.com；Open Context Flow 单用户投递已成功 | 不能据此声称全员可用 |
| 群目标 | oc_0c9ba5130567117bf48f995cfda00964 | 目标 ID 与 chat_id 显式映射，必须服务端授权 |
| macOS 发布 | v4.2.4 预发布，ad-hoc 签名 | 不含后续 PR #81，未 Apple 公证 |
| main | 核验时 1efa4d7，包含 #81 诊断提示 | 后续执行前重新 fetch，不覆盖其他任务 |
| 侧栏整理 | 本分支实现中；详见 sidebar-groups 文档和验收记录 | 不是所有设备已更新/清理 |
| 群完整会话 | conversations_enabled=false | 备份成功不等于完整收发/历史可用 |
| 翻译 | 30 条合成文本真实 Polish 调用已通过 | GUI/VoiceOver/第二台 Mac 尚待验收 |
| 语音转写 | Qwen 热词回声路径已修复，离线合成音频验收过 | 真实口语、多设备仍需回归 |
| 数据库/COS 备份 | 最近任务失败；定时器 active | P0，必须首先修复 |
| 更新机制 | PR #84 实现旧 feed 发布保护和旧 DMG 验证工具 | 模型外置、可信自动更新及差分仍待实现 |

状态只允许：NOT_STARTED、IMPLEMENTED、OFFLINE_VERIFIED、LIVE_VERIFIED、RELEASED、BLOCKED。测试通过必须附命令、退出码、来源 SHA；真实设备必须记设备/安装版本/操作员/日期。静态审计不是验收，CLT harness 不是 XCTest。

## 3. 架构与数据归属

- macOS：录音、转写、编辑、Context 草稿、本地待投递队列、界面、模型缓存。
- 团队服务：Feishu 登录/续期、成员与目标授权、Context 投递队列、幂等回执、撤销与审计。
- 飞书：团队可见消息副本；机器人是发送角色，群聊是目的地。
- SQLite：本地与云端各自持有的记录/队列，标识和状态不能混为一谈。
- COS：加密数据库灾备副本；与公开模型/安装包存储桶严格分离。
- 代码仓库：代码、schema、测试和运维说明。不得提交密钥、员工对话、原始音频、模型权重或运行数据库。

Context 后续建议字段（新增需版本兼容）：eventId、actor（服务端确定）、visibility、target、source=typed/voice、text、createdAt、repositoryId、repoSource、branchSnapshot、deliveryState。repositoryId 是上下文而非执行授权；缺失保持 unknown。

原有输入备份队列的 origin/target/identity scope 保持不变，旧记录不能通过改默认值被重新分配。已确认发送的记录不得再次发送。unknown 不是失败，不做无限自动重试。

## 4. 执行顺序与依赖

```
S00 依赖高危漏洞修复 → C01 客户端诊断发布
C00 侧栏/清理验收 → C01 客户端诊断发布
R00 本地灾备修复 → R01 COS恢复 → R02 恢复演练 → R03 告警与保留策略
T00 成员/目标管理 → T01 多设备登录验收 → T02 待发送记录迁移
F00 会话权限探测 → F01 显式共享策略 → F02 收发/历史真实验收 → F03 真机语音
Q00 翻译安装版验收、Q01 真实ASR回归可独立进行
U00~U14 模型/可信更新阶段依赖见专项方案（先模型保全，再后台小包，再差分）
P00 项目绑定 → P01 Context分类与个人收件箱 → P02 周报草稿
```

P0 运维任务应早于大范围新客户端发布。F 系列不是默认 Context 记录的阻塞项，不能为了启用群备份顺手打开全租户会话读取。

## 5. C：本轮界面与发布

### C00 — 主入口整理与历史清理（本分支）

代码：AgentModels、AgentStore、WorkspaceScanner、SidebarSelection、ChatSidebar、ChatWindowView、AgentsSettingsTab、migrate_sidebar_roster.py。

交付：默认 Open Context Flow；五 Agent 折叠；显式 group route；只群入口投递；Agent不自动外发；代码大师旧 history key 保留且注明本地历史；清理脚本 dry-run/snapshot/apply/restore/tombstones。

验收：
- 登录/退出/刷新/engine reconnect 不把默认群切回 General，也不复活其他 Agent。
- 群发送在“交给 Agent 执行”开关打开时仍不调用 Agent；未登录、目标错、服务错、备份未开启保留草稿并提示。
- Agent发送不产生群投递条目；翻译不产生新备份；历史加载不触发投递。
- 页面切换不会把录音迟到结果写入另一对象；独立草稿保持。
- 保留五 Agent 的绑定，未配置不冒充在线机器人。
- 清理保留普通未归属听写、coding、五 Agent 历史；仅授权范围内其他聊天记录移除。
- 快照权限、失败恢复、重复执行、旧同步重导入、异常 schema、符号链接拒绝均有测试。

清理只在目标设备关闭 Vox 后执行。先保存 dry-run；不操作外部 .osborn Agent 定义，不删除 Git/Notion 已同步副本，不删除云端消息和任务审批审计。本机与截图设备的数据量不同，分别验收。

### C01 — 合并代码的客户端发布

R00/R01完成前只允许操作者自己的设备做受控验收，不允许向团队广泛发布。

范围：#81 已合并错误提示 + 本轮侧栏；基于通过 CI 的 main 构建下一版本。不要重打已有 tag。

步骤：核验 PR/CI → 构建小包 → signature/integrity/packaged-engine smoke → 安装包校验和 → release preview → 干净设备与旧设备安装。

门槛：主流程无法误发，UI匹配设计；旧模型资源不丢失；版本、SHA、签名状态准确。尚未公证时继续明确预发布，不偷偷进入稳定自动更新通道。GitHub 只发小包；完整离线模型镜像保持独立。

### S00 — 当前 CI 依赖安全阻塞（发布前置）

2026-10-04 PR #82 的 CI run 37175526973 实际报告：根依赖 @fastify/busboy 1.0.0–3.2.0 的两个高危拒绝服务公告（GHSA-xjh9-v7x6-24jw、GHSA-x8mw-p69m-v3mx）；移动端还有 braces 与 node-forge 的高危公告。提交侧栏代码没有修改这些依赖，但不能因此绕过必需安全检查。

文件：根 package-lock.json、mobile/voxagent-companion/package-lock.json 及必要的package.json/overrides；先获取当时最新npm audit结构化报告，核对官方修复版本与实际依赖路径。优先兼容范围内最小补丁；不要直接npm audit fix --force跨Expo/React Native大版本。必要的override需说明兼容性和移除条件。

验证：干净npm ci；根与mobile的npm audit --audit-level=high；TypeScript build/typecheck/tests；mobile现有测试及受影响打包。若必须框架主版本升级，拆出迁移任务并做真机验收。产物不得宣称通过全部CI，直到这两条安全门禁恢复。

## 6. R：灾备与运维（P0 优先）

### R00 — worker.lock 导致数据库快照中止

已观察：backup-linux.py 遍历数据目录，将 input-backup.sqlite.worker.lock 当作 SQLite 验证，报 Unexpected data file。磁盘约37GB可用，不能将问题误归因为磁盘满。

文件：deploy/feishu-team/backup-linux.py、tests/test_linux_backup.py、运维文档。

实现要求：显式识别服务自己创建的 worker lock，作为瞬态文件排除；继续拒绝其他未知持久文件。不得改成“所有非SQLite都忽略”。维护数据库清单/schema可扩展；不能删除仍可能被worker持有的锁文件。停服务并验证已停后取一致快照，恢复启动归属只限本次备份停止的服务。

测试：存在真实命名空锁文件仍可备份；未知文件仍拒绝；锁名相似但非允许名称拒绝；WAL/SHM排除；空目录、坏库、磁盘满、GPG失败、SIGTERM和服务原本停止等现有场景全部保持。

真实验收：维护窗口前记录配置/版本/队列计数 → 保留上一快照 → 部署 → 单次systemd backup成功 → 解密到隔离目录 → 所有数据库integrity_check=ok → 原服务仍enabled=true且HTTPS健康。只校验结构/行数，不打印员工正文。

回滚：恢复旧代码但保留所有快照与数据库；旧代码仍会拒绝lock，不将回滚描述为已解决备份。服务启动优先恢复，之后修复快照。

### R01 — COS 新快照上传恢复

文件：deploy/feishu-team 的 COS uploader/timer，tests/test_cos_backup.py。

依赖 R00。先确认失败是没有新快照、凭据/权限还是网络，不复用早期成功报告。上传最新且新鲜的加密快照，全量读回验证大小和SHA，不只HEAD。失败保留本地；日志不含密钥。临时凭据、超时、重试、陈旧快照拒绝测试。

验收：手动一次 + 下一次定时任务均成功；记录对象key/加密文件hash/任务时间（不含密码）；服务账户无桶管理员或任意删除权限。

### R02 — 完整恢复演练

隔离目录/隔离服务执行下载→解密→SQLite检查→恢复配置→会话撤销策略验证。使用替身飞书 transport，禁止恢复库自动向真实群发送。验证不能重放已投递消息；旧token会话不能复活。记录RPO与RTO实测值，目标建议RPO≤24小时、RTO≤2小时，未实测不得宣称达标。

演练不得覆盖生产数据；不以“上传可读回”替代恢复演练。需要异地保存解密材料的管理方案，但不把密码写进文档。

### R03 — 独立告警与保留策略

独立子任务已交付（PR #85）：`vox-team-status` 只读诊断命令已部署，包含服务、备份/COS最近结果和定时器、队列及三个存储位置检查。100项相关测试通过，Claude Opus 5.5源码审计问题已修正；2026-10-04 09:36 UTC线上11项检查正常，配置和服务PID未变化。它不等同于外部告警或新一次COS恢复验证，R03保持进行中。

外部探针与生产主机故障域隔离。监测HTTPS、worker存活、最新成功本地备份/COS验证时间、队列最老年龄、unknown/blocked数量、磁盘剩余。告警接收地址尚待配置，是明确依赖。

建议阈值：5分钟持续HTTPS失败；备份超过26小时无成功；队列最老pending>10分钟；任何unknown需要人工核对；磁盘<10GiB或20%触发告警并暂停大型制品上传。阈值作为起点，按真实吞吐调整。

告警去重与恢复通知；人工制造安全的探针失败验收到收件端，不能只测本机journal。COS保留期由管理员定案（建议每日30天、每月12个月作为待批准选项）；生命周期规则不影响最新可恢复副本，恢复演练后再启用清理。

## 7. T：团队化、登录和旧记录

### T00 — 成员与目标授权管理

文件：engine/feishu_login.py、backup_app.py、backup_runtime.py、org_store.py；新增受鉴权管理接口/受控CLI及tests。

当前仅一个明确user_id可投递。不要直接把backup_target_ids配置为全租户开放来模拟团队化。新增显式用户/团队→目标的授权、默认目标配置、撤销时间与审计引用；管理身份来自principal，不能相信请求中的管理员ID。

测试：跨租户/跨用户/被停用用户拒绝；新授权生效；撤销后排队消息在真正发送前再次检查；客户端无法自选任意chat_id绕过映射；不暴露其他人的目标。

上线：先第二位测试成员，再小组；现有单用户行为保持。企业成员变更事件或定期检查失败时采用明确的授权策略，不无限使用陈旧成员资格。

### T01 — 两台 Mac 真实登录与长期会话

设备矩阵：Mac mini、MacBook Pro；新安装与升级安装；飞书首登、取消扫码、重复回跳、刷新凭据、退出、管理员撤销、账号停用、服务临时不可达。

验收：固定HTTPS地址，二维码/浏览器可见；只登录一次后正常续期；Keychain保管；同账号续期保留pending；跨账号/跨origin绝不衔接旧队列。验证重启服务和App后行为。不把模拟ASWebAuthenticationSession算真实扫码。

### T02 — 7条旧配置记录与后续迁移UX

文件：InputBackupClient.swift、InputBackupSettingsView.swift、FeishuAccountClient.swift及独立harness。

界面显示旧scope数量、可恢复来源标签、当前账号/目的地；先预览，再显式选择迁移哪些条目。仅凭文本或显示名不能认定同一身份。保留旧eventId映射和迁移审计；服务端旧回执为delivered不得补发，unknown先核对再操作。

测试：改群/改origin/换账号/续期/半途中断/磁盘满/同一批重复操作/旧token失效；零重复、零跨人、可恢复。7条是历史观察值，执行时先重新读取数量，不硬编码。

### T03 — 每条 Context 的投递状态与可核对恢复

当前客户端收到服务端202后即可移出本机pending；页面上的“服务端已接收”不是群投递成功。补充每条记录的server receipt查询/有限轮询与界面状态：本机待发、服务端排队、delivered、unknown、blocked。不得用一条全局状态替代每条记录的结果。

依赖T00授权边界，复用现有按actor/event查询API，不开放他人回执。测试202后进程崩溃、掉网恢复、乱序回执、不同账号同event、返回未知message ID、unknown人工核对。迁移/重试遵守T02规则；不能为消除红点重新发一遍。记录新队列最老等待时间，联动R03告警。

## 8. F：飞书完整会话扩展（非首要入口依赖）

### F00 — 真实权限与会话发现

文件：feishu_client、feishu_conversations、FeishuConversationStore/SidebarSelection。

逐项记录当前应用权限、机器人群成员资格、用户群成员资格；不猜测支持的API。真实调用按已有授权范围执行，不批量扫群正文。发现返回服务端签发的conversation ID，客户端不能把raw chat_id当授权。

Open Context Flow 备份入口与完整会话入口需要同一目标标识映射后去重；不能按群名去重。未上线前保留本机输入提示，不伪装完整群历史。

### F01 — 群共享策略

默认只允许看本人的已提交原文。显式声明共享的群才展示其他成员消息；明确effective_at/revoked_at和policy版本。成员身份、租户、目标、缓存cursor均绑定；退出、撤销、换账号立即清空内存视图。Feishu消息不写入会被Git/Notion同步的通用历史。

测试：同名群、同人跨租户、共享撤销、切群期间迟到响应、分页过期、未共享群他人消息、富文本/附件占位。不得把“同属一个群”当作无限历史授权。

### F02 — 完整会话收发真实验收

按批准的合成测试正文发送一条；readback核对身份、会话、message_id与文本；重复event只出现一条。403/401/429/5xx/网络中断/服务重启/unknown都需可解释状态。

发布前为两个账号建立隔离证据，限指定群canary；失败关闭conversations_enabled，继续保留原单向备份服务。客户端不能同时对同一发送调用两条投递链路。

### F03 — 真机语音草稿

沿用RecognitionSession单一录音所有者。实测麦克风拒绝、录音取消、切群、退出、账号变化、网络失败、过期完成事件，随后立即全局听写；确认无跨会话草稿、无原始音频/转写进入通用历史、无意外Agent执行。

测试覆盖macOS权限UI与实际麦克风；命令行harness不能替代。完成上述后再考虑开启完整群语音能力。

## 9. Q：现有语音与翻译质量

### Q00 — 安装版翻译验收

使用已有30条合成测试集和当前Polish配置。GUI点击复制旁翻译图标：直译、原文不变、译文在原消息下、取消/切会话/换模型/双击/长文/超时行为明确。VoiceOver可读，滚动不跳，翻译不发送飞书、不建新Context。

之前30/30真实模型成功和语义核对已完成，不需要每次重复付费。仅当协议/模型/提示发生变化或存在新问题时重跑受影响样本。第二台Mac安装版验收仍需记录。

### Q01 — 本地ASR真实录音回归

保留Qwen audio-only路径，不重新注入Vocabulary长词表。中英混说、代码术语、静音、短停顿、噪声、长句与取消；记录可公开合成语料与授权真实语料的CER/WER、延迟、重复率。显式区分ASR原文、Polish输出，不把模型错误一概称编码乱码。

模型路径缺失/损坏时应给出状态并保留输入；不能每次升级重新下载模型。真实语料音频不提交仓库。

## 10. U：模型只装一次、可信更新和差分

以下三份专项文档已纳入本交付，作为详细技术规范：
- [架构设计](2026-10-01-component-updates-design.md)
- [T00–T14实施拆解](2026-10-01-component-updates-implementation.md)
- [两轮Opus审计与取舍](2026-10-01-component-updates-audit.md)

映射：本总计划U00–U14对应专项T00–T14；T08拆成a/b，共16执行单元。U00已实现待合并，U01工具及真实旧包检查进行中；其余专项仍待实施。

| 阶段 | 结果 | 核心门槛 |
|---|---|---|
| U00–U02 | 旧更新入口保护、签名身份/迁移/打包spike | 旧包不被误覆盖；来源明确 |
| U03–U08 | 模型外置、导入旧包、内容hash去重、断点下载、小App/离线介质 | 原模型保全，同模型0网络字节 |
| U09–U11 | Sparkle可信小包、后台准备、退出安装、UI状态与恢复 | Developer ID/公证/EdDSA、忙碌态不强装 |
| U12–U14 | 实际delta、完整小包回退、feed原子发布、灾难恢复 | 两版真实基线、签名有效、失败不重下模型 |

边界：Swift主程序更新需要安全退出；“下载不打断”不等于“代码热替换”。Lua/独立helper在线升级后置。IP HTTP镜像只作人工分发，自动更新必须HTTPS+签名；模型按文件blob缓存，范围下载失败只影响未完成文件。

签名凭据是外部依赖；未就绪可以开发模型缓存，但不能宣布自动更新生产完成。不得复用私密COS灾备桶做公开下载。

## 11. P：项目上下文、个人收件箱和周报

### P00 — 仓库与项目归属

首版显式项目选择+最近选择；后续只读Git解析remote/worktree/branch与IDE集成。不能以“该员工负责哪个项目”自动推断实际仓库。多root/多remote/无Git用unknown或要求选择；URL凭据和本机绝对路径不上报。

服务端项目catalog与成员关系校验；repo来源记录manual/ide/task/session/unknown。开始输入冻结归属，发送前切换时提示，防止录音期间切仓错误归档。

测试：monorepo、多worktree、子模块、重命名remote、凭据URL、无目录权限、远程开发、工作区切换。所有解析不得执行仓库脚本。

### P01 — Context记录与可见性

个人记录/团队分享明确区分；标签可选decision/progress/blocker/question/verification。先忠实保存原文，再生成派生摘要；保留来源eventId。修改/撤回要有版本与派生摘要失效策略，不能静默覆盖历史。

范围：最小筛选（本人、项目、日期、标签）、搜索与权限；不默认建设重型知识图谱。新存储schema先加版本和迁移测试，不能依赖群消息文本格式做身份解析。

### P02 — 周报草稿

按成员、项目、时间窗口拉取授权记录；标记“用户陈述/已有验证证据/尚待确认”，引用原始event，避免把输入意图编成完成成果。本人预览、编辑后才发送团队。缺少数据应显示缺口，不推断未工作。

测试：跨周/时区（Asia/Shanghai）、重复消息、同名员工、多人项目、撤回记录、prompt injection、权限收窄、无数据；管理员看不到无授权个人收件箱。模型输出结构校验、来源覆盖率与人工评审一起验收。

## 12. osstack Loop Engineering执行协议

开始前读CLAUDE.md、DESIGN.md、本计划与任务引用文件。检查SSD、Git状态、已挂载worktree，保留未合并工作。开发/验证使用隔离分支；不要在含他人改动的目录直接跑全量修改。

已知runtime（执行前核验存在；不要输出凭据）：

```bash
export OSSTACK_HOME=/Volumes/AIMATE_WORK/.osstack-vox-feishu
export OSSTACK_CLI=/Volumes/AIMATE_WORK/.osstack-vox-feishu/runtime/e28927d/bin/osstack
"$OSSTACK_CLI" loop doctor
"$OSSTACK_CLI" loop help
```

机器可读的 [任务目录](2026-10-04-context-task-catalog.json) 包含36个执行单元及依赖；它不是已启动队列，不会自动部署。C00的IMPLEMENTED状态不表示真机验收或发布完成。

每次只入队一个依赖已满足的任务，避免一次run处理混杂任务后错误归档：

```bash
"$OSSTACK_CLI" loop enqueue 'R00: 修复已知worker锁文件阻断SQLite灾备；读总计划R00，新增回归测试，不接触真实飞书；提交验证证据' --capability code.fix --priority 100
```

命令执行模式用于已经写好的确定性实现/验证脚本，agent模式用于代码修改；不要用echo/true冒充完成实现。以当前runtime help支持的adapter为准。

示例，开发完成后运行R00定向验证（本机Python路径替换为已存在的项目venv；若该worktree没有venv可使用主checkout的venv）：

```bash
"$OSSTACK_CLI" loop run --source task_queue \
  --execute '/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python -m pytest -q tests/test_linux_backup.py tests/test_cos_backup.py' \
  --verify '/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/ruff check deploy/feishu-team tests/test_linux_backup.py tests/test_cos_backup.py' \
  --cycles 1 --archive-completed --command-timeout-ms 300000 \
  --state build/context-program/R00/LOOP-STATE.json \
  --markdown build/context-program/R00/STATE.md
```

此示例只证明本地验证，不能标记生产部署完成。每个任务交付task-ID、源SHA、改动文件、测试命令与exit code、Claude实际modelUsage、真实验收状态、部署版本、回滚路径、残余问题。

公共验证工具：

```bash
python3 scripts/verify_feishu_conversation_navigation.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
python3 scripts/verify_feishu_account.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
python3 scripts/verify_input_backup_client.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
swift build --package-path macos --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

Xcode齐备的CI运行swift test；本机CLT限制应明确。相关检查通过后才扩大测试面；不为了“更安心”无限重复付费模型或真实飞书调用。

Claude审计：使用用户指定Opus 5.5（若不可用明确报告，不暗换型号）；只传必要代码与合成fixture、无密钥/员工正文。每个finding记录accepted/fixed/not-applicable及证据。审计可挑战设计，不能代替运行测试或授权。

## 13. 发布、回滚和完成定义

- PR通过必需CI与独立审批，不管理员绕过；每次发布基于明确merge SHA。
- 先快照，再原子切版本；健康探针使用正确Host与/healthz，检查enabled与目标映射不被恢复成默认关闭。
- 接收202只说明服务端接收，不等同飞书delivered；验收必须有message_id和授权的readback。
- 本地删除/迁移必须有dry-run清单、快照、恢复方法；服务端回滚不能撤回已发出的群消息。
- 稳定发布需要真实设备证据、签名与公证；开发预发布必须明确标记，不能偷换稳定渠道。
- 日常运维成功以最新任务结果、备份新鲜度、恢复证据为准，不以timer active为准。

本次本机输入（包括coding旧记录及群提交）继续进入已有通用历史，因此用户启用的Git/Notion同步仍适用；从飞书读取的他人/群历史绝不进入该通用历史。后续个人/团队Context导出策略归P01，不能把“未投递飞书”称为“从不外发”。

清理范围为本机agents.json内除五保留对象以外的对象、所有旧groups.json分组、对应被移除对象的OpenClaw绑定及非保留agent ID的聊天记录（含自建对象）；coding历史、NULL/空agent的听写保留。清理不删外部机器人定义、云消息或已导出的Git/Notion副本。每台设备须保存dry-run报告及apply前后计数。进程在JSON替换后、SQLite提交前断电可造成跨文件部分状态，须用私有快照显式restore；不声称跨文件原子提交。

最小团队可用里程碑：C00/C01、R00–R03、T00/T01通过；默认群输入可追踪状态，个人Agent输入不误外发，第二成员第二设备成功，撤销有效，灾备可恢复。完整会话/周报/差分各有独立里程碑，不把所有后置功能绑成一次不可回滚的大升级。


## 2026-10-04 执行进展更新

[PR #83](https://github.com/osborn-studio/osvox/pull/83) 已修复并按用户上线授权部署备份维护脚本（2a321d8），应用主版本未变。R00最新本地加密快照成功；R01手动COS上传及完整读回hash成功；R02从COS重新下载、解密、隔离验证4库完整性成功，但旧会话撤销/消息不重放/异地解密材料恢复尚未完成，不能计为完整恢复演练。32项定向测试通过，Claude Opus 5.5完成两次静态审计。

下一次定时任务北京时间2026-10-05 04:00（本地备份）及约04:30（COS），尚待观察。外部告警接收地址、第二成员与第二Mac已向用户询问。PR #82 的TypeScript CI已恢复，其余除mobile外的7项均成功；mobile仍被无官方补丁的依赖公告阻塞。不据此合并或发布新客户端。运维修复是独立、可回滚的备份脚本覆盖，不代表36项任务全部完成。


### 更新基础进展（PR #84）

[PR #84](https://github.com/osborn-studio/osvox/pull/84) 实现旧式更新清单发布保护、只读安装清单和旧离线 DMG 校验工具。已从既有 IP 镜像下载 v4.2.3 大包到本地 SSD，对照 GitHub HTTPS 发布校验和成功；只读挂载提取11个模型文件元数据，权重与已发布记录一致。未上传大包至 GitHub，未修改安装版或生产服务。清单仍明确 `runtime_trusted: false`，还需核对上游 revision/许可并嵌入正式签名 App。

osstack 26项定向测试通过；全量 Python 1754通过、4跳过、1条 asyncio 子进程清理 warning 待调查；API87项、Web17项通过。根 npm 审计0漏洞，移动端仍有上游阻塞。本机0个有效签名身份，已询问团队 Developer ID 配置；不能宣布可信自动更新上线。


### U03 纯模型校验基础

PR #84 的 f6399f0 新增 Swift 固定清单及基于文件描述符的暂存文件校验。osstack 32项独立harness检查、Ruff、完整Swift编译通过；实际 Claude Opus 5.5 已完成本批静态审计，硬链接/目录权限和嵌套路径测试缺口已修正。harness不是XCTest，暂未接入现有ASR/设置路径。U03标为进行中，U04不可变缓存、导入器、租约和UI仍未完成；没有宣布模型只装一次已上线。


### 低依赖交付优先（2026-10-04）

按用户最新要求，优先选择可以独立测试、部署、验收的小功能；osstack和外部模型审计不作为人为阻塞项。涉及签名身份、上游未修复漏洞、第二成员/设备、告警收件端的事项单独等待依赖，不重复消耗循环。

已独立交付：[PR #85](https://github.com/osborn-studio/osvox/pull/85) 团队备份授权管理CLI。支持只读列举、预览、显式授权/撤销/禁用目标，服务停止校验、受保护快照和原子替换。76项访问/备份运行时/登录测试通过，工具已安装服务器，只读验收确认原配置及进程PID未变，HTTPS健康、投递仍启用，没有修改真实成员权限。T00整体仍进行中，CLI子项已经完成开发→测试→部署→验收闭环；真实成员入职与自动生命周期另行验收。Claude本次限时审计未返回，未计通过。

### 2026-10-04 模型缓存进展

PR #84（`b8749ca`）已实现可信清单下的离线staging与只追加ModelStore：hash文件复用、模型投影、排他发布、跨进程写锁和缺失receipt重建。60项CLT检查及macOS 26.5编译通过。本轮Opus审计120秒超时，未计为通过。U04保持进行中；旧包导入权限策略、持久根目录配置、ASR接入、崩溃残留处理及真实模型验收仍未完成，没有发布或修改用户模型缓存。

### 2026-10-04 Loop 自动推进续批

已完成三个osstack任务（其中一次失败后修正重跑）：固定Qwen清单、缓存解析入口、离线导入/校验CLI及错误路径验证，PR #84记录80项CLT检查、12项Python测试和macOS编译通过。真实DMG挂载受系统权限阻塞，已停止并安全卸载；不计作真实导入验收。ASR接入仍待做。自动跟进已扩为整个剩余交付循环，每小时持续推进低依赖任务；PR可合并时主动通知，不要求再次输入Go。

### 同批ASR进程治理续行

PR #84 `87f774b`完成两项额外Loop任务：持续stdout读取/分片端口解析、启动代次检查、按真实子进程对象终止（移除旧PID文件杀进程）、热词修改不再重启本地Qwen。11项合成子进程检查和macOS编译通过。U05仍进行中，缺录音租约、actor级交错验收及崩溃孤儿进程身份验证。累计本轮推进5项Loop任务，记录两次失败后的修复重跑；未安装客户端，待后续CI与发布门槛。

### 模型来源权限与缓存边界

PR #84 `9c1f801`区分旧包来源和受控缓存：允许其他用户拥有的普通文件及源硬链接，拒绝符号链接、特殊文件和组/全局可写来源；复制后仍要求清单hash匹配、当前用户所有、单一硬链接。osstack两项任务通过89项检查与完整macOS编译，实际Opus 5.5定向审计完成并补齐特殊文件预检查。来源权限测试使用公开系统ASCII表，不改用户模型或系统文件。真实DMG挂载、ASR激活和发布仍待完成；本批未部署客户端。

### ASR实际启动接入（进行中）

PR #84 `ec36aa3`将标准Components缓存接入启动路径：后台hash校验、存在但损坏时拒绝回退、启动代次保留和取消传递。osstack两项任务通过95项模型检查、11项子进程检查和完整macOS编译。Opus审计60秒超时，不计通过。旧版无Components目录时仍保留旧路径，设置页统一状态、actor交错测试、真实模型离线运行与安装验收仍待完成。本批没有部署或更改已安装App。

### 设置页与启动行为一致性

PR #84 `92dcac6`使设置页复用缓存校验器，后台执行、区分旧模型未校验状态、校验中保留停止按钮，并提供重查和导入说明。App不再因本地启动失败自动改为云端识别。osstack task_9af7ec96/task_0d2ecd03通过95项模型检查与macOS编译；Opus 5.5定向审计返回并完成问题处理。GUI/VoiceOver、真正离线模型加载仍未验收，错误分类与启动失败语音界面提示仍待完善。尚未安装发布。

### GUI验收准备及诊断隐私

PR #84 `40e250a`提供生产状态组件的隔离原生验收窗口与五种合成状态；已编译，桌面锁定导致GUI/VoiceOver实际操作未完成，已请求手动解锁。后续 `c19c701`停止将helper原始stderr写入日志，保留数值退出状态；12项子进程检查、macOS编译通过。Opus 5.5定向审计的问题已处理，原始traceback丢弃的诊断取舍已记录，结构化错误分类待做。未部署客户端。

### ASR意外退出恢复

PR #84 `b1c0c75`修复进程意外退出后端口和对象残留导致无法重新启动的问题；退出回调同时核对启动代次与进程身份，旧回调不清新状态。osstack两项任务通过12项子进程检查、生产actor退出处理器的1000组确定性序列（5000断言）及macOS编译，测试已接CI。Opus审计45秒超时未计通过。非完整并发调度测试或真实模型崩溃验收，不自动重启或重放任务，未部署客户端。

### 健康检查与退出竞态

PR #84 `548cbce`为健康检查设置2秒请求超时，响应后核对启动代次、进程身份/存活、端口及取消状态；客户端不再强制解包可能刚被清空的端口。osstack通过12项健康断言、既有1000组退出序列及macOS编译，Opus 5.5审计提出的独立用例缺口已补齐。请求超时不是已证明的绝对耗时上限；真实网络与模型验收仍待做，未部署客户端。

### 恢复队列重启验证

PR #83已有`4e673f3`的合成恢复会话撤销与队列不重放测试；本轮`cdc6f71`补充恢复队列重开、恢复授权后仍不自动发送的持久性边界。osstack task_b8bad31e通过44项灾备相关测试、Ruff和diff检查。未调用真实COS/飞书或修改生产状态。合成测试不替代完整异地恢复、密钥保管及RPO/RTO实测，R02整体仍未完成。

### 2026-10-04 19:48 UTC — queue diagnosis hardening

PR #85 commit `beb2c2c` prevents a valid pending timestamp from masking invalid
NULL/text/future/infinite timestamps in other queued records. Four reproductions
failed before the fix; 53 status/access tests plus Ruff/diff checks pass.
osstack task `task_0738d36a` and run
`run_7861b863-6f0a-430a-8e92-6c97d0be77de` record verification. Claude CLI
`claude-opus-5-5` found no concrete fix defects; its test hygiene suggestions
were applied and retested. No production deployment or user-data mutation in
this increment. R03 remains in progress; external notification and host-loss
monitoring still need an independent receiver. GUI/VoiceOver still awaits the
previously requested desktop unlock; no accessibility acceptance is claimed.

### 2026-10-04 20:46 UTC — diagnostic deployment and timer observation

PR #85 `75227df` records deployment of audited source `beb2c2c`. Old utility
revision is retained; preflight, postflight and osstack remote checks passed,
with 53 local tests. Service PID/config hash unchanged. No real Feishu calls.
The next scheduled backup and COS tasks completed successfully at Beijing
2026-10-05 04:00:04 and 04:30:36. This closes the pending observation of the
next automatic run, not full restore acceptance: this turn did not download,
decrypt or restore the new COS object. All 11 diagnostic probes were OK, zero
queue backlog and roughly 39.5 GB free. osstack task `task_bef10d99`, run
`run_3f26332a-7a5b-4b44-a142-d838d8de6557`. R03 still needs independent alerts,
worker heartbeat and COS retention. PR82–85 remain open, each with seven CI
successes and the existing mobile dependency failure; none is declared ready
to merge. GUI/VoiceOver remains pending desktop unlock.

### 2026-10-05 — unlocked desktop ASR component acceptance

PR #84 `62999be`: checking, verified, legacy, failed and missing model states
were exercised in the native fixture using the production ASR status component.
AX heading/status/button semantics and keyboard Start/Stop/Recheck paths passed.
The test fixture was corrected to preserve the production settings' light-only
palette under a dark window; rebuilt appearance was checked. osstack task
`task_3947cf12`, run `run_7264bf69-c1ab-4cd2-845e-a5fe04c79a6c` passed compilation
and diff validation. This is not a new production dark-mode implementation.

Desktop unlock dependency is resolved. VoiceOver's switch was enabled and then
restored off, but no audible/caption/cursor evidence could be obtained; spoken
and VO navigation acceptance remain pending. System keyboard-navigation was
also restored to its original off state. Claude CLI Opus 5.5 review timed out
at 45 seconds, not counted as passing. Production installation unchanged;
translation Q00, English layout, full settings and second-device gates remain.
See PR84 `docs/verification/component-updates/gui-voiceover.md` for exact scope.

### 2026-10-05 — interactive chat translation GUI

Q00 is now IN_PROGRESS: an isolated native app uses the production chat and
translation components with synthetic completions, separate settings and no
real credentials/Feishu sender. Live GUI covered success, cache collapse/expand,
cancel, failure/retry, configuration settings route, code-only skip and long
result scrolling. Light/dark success inspected; 24 native renders generated,
480pt dark long-text render inspected. Production original-copy accessibility
name is now explicit Chinese/English; sidebar subtitle matches team Context
recording. Translation regression/full SDK26.5 macOS build/Ruff passed via
osstack task_010a5d4f. Opus 5.5 review timed out at 45s, not passed. Installed
App integration, spoken VoiceOver, translation keyboard paths, English and
second-device checks remain. See docs/verification/message-translation/interactive-gui.md.

### 2026-10-05 — translation English layout / keyboard follow-up

Q00: added isolated `--ui-language en` acceptance mode, generated 24 native
English-component renders and inspected 480pt light configuration-error and dark
long-result layouts. Keyboard Tab/Shift-Tab reaches original-copy/translate;
Space toggles cached translation with no extra call. System keyboard navigation
restored off. osstack task_e6efe631 passed rendering, Ruff and diff checks.
This is component-level evidence, not installed-App bilingual or VoiceOver
acceptance. Existing mobile CI blocker unchanged across PR82–85.

### 2026-10-05 — sidebar accessible controls

Added explicit Chinese/English accessibility names and stable identifiers for
collapse, local-agent refresh, Settings, Vocabulary and local-record sync.
Sync exposes its running state and distinguishes the Notion/Git action from
Feishu input backup; Open Context Flow has a local-submission hint. Existing
button handlers, permissions and backup routing are unchanged. Full macOS
SDK26.5 compilation and diff checks passed through osstack task_7887724d,
run_fe50e0be-bba8-479e-bc53-85c7e73852a6. No new tests mirroring label strings.
This is source/build verification; installed sidebar AX/VoiceOver remains a
release gate. Existing active Claude process was not interrupted or duplicated;
no new independent audit pass is claimed. No App install or cloud operation.

### 2026-10-05 — audited translation fixture lifecycle

Claude CLI Opus 5.5 completed a focused independent review. Valid fixture
lifecycle findings were fixed: a single window, lazy delegate-owned model and
normal app-termination cleanup. Conditional concerns about cancellation, actor
isolation and source identity were checked against production guards and the
regression harness. Production visibility tracking now drives the fixture.
Live slow-request/minimize/restore showed no late result; a new request worked.
osstack task_de754474 passed GUI build, translation regression and diff checks.
Q00 remains partial: this is isolated component evidence, not installed-App or
audible VoiceOver acceptance. See interactive-gui.md for audit disposition.

### 2026-10-05 — offline import diagnostics

PR84 `2313c7a` replaces raw CLI errors with actionable bounded categories and
preserves exit codes. osstack task_f5cb0a45 passed CLI build/failure-preservation
checks/Ruff; a follow-up real flock contention test passed, for six exit cases
and four preservation checks. No real model/cache/network operations. This is
CLI usability work; App error categories, real model loading and signed updates
remain outstanding. See PR84 offline-import.md for verification limits.

### 2026-10-05 — real offline model cache acceptance

PR84 `dcc943b`: found unpacked release model source, imported into fresh private
SSD test store using pinned CLI; sandbox denied network and source writes.
Nine files passed fixed revision/digest verification. Re-import with nonexistent
source reused the same projection without inode/size/mtime changes. Existing
MLX runtime then loaded that cache and transcribed one second of synthetic
silence under network and cache-write denial; exit 0. Fresh integrity check
passed. osstack task_e1080ef7 verified receipts and execution evidence.
This clears the real import/source-free reuse and local runtime component gate;
it is not a spoken-quality, installed-App, bundled-runtime or second-device pass.
No user/default model cache was changed. Source/method/version evidence is in
PR84 offline-import.md; U03/U04 remain IN_PROGRESS for their other requirements.

### 2026-10-05 11:55 Asia/Shanghai — real helper protocol acceptance

PR84 `86370fd`: production Qwen helper loaded the isolated verified projection,
performed 4-bit quantization and warmup, returned healthy, and completed a
WebSocket request containing one second of synthetic PCM16 silence plus the
end frame. No transcript/error event; test process was reaped. Localhost-only
network sandbox and cache-write denial applied; fresh integrity verification
passed. osstack task_d2fcd2da completed successfully. U03/U04 remain IN_PROGRESS:
this closes helper protocol acceptance for this runtime, not installed-App,
real microphone/speech quality, bundled-runtime equivalence or second-device QA.

### 2026-10-05 12:57 Asia/Shanghai — bilingual ASR acceptance / Q01

PR84 `d1bb2bd`: expanded isolated actual-helper testing from silence to Chinese
and English TTS. After Claude CLI actual Opus 5.5 challenged the methodology,
verified five samples with realtime PCM pacing, partial events and exactly one
final before completion. Four normalized-exact matches; Samantha's `group`
became `groove`, while Daniel recognized the same sentence correctly. Cause
(TTS versus ASR) remains unconfirmed; no release-quality claim or transcript
postprocessing workaround. Legacy vocabulary input is deliberately ignored;
no echoed list was observed. osstack task_fa226c27 verified strengthened receipts
and unchanged model integrity. Q01 moves to IN_PROGRESS, not complete; human
reference listening, microphone, installed-App and other-device QA remain.
All PR82–85 are still open with mobile dependency CI blocked and no approvals;
no merge or production deployment performed for this acceptance increment.

### 2026-10-05 13:56 Asia/Shanghai — release runtime boundary

PR84 `f84ef4e` implements U03's Debug-only developer runtime fallback. Release
no longer discovers or launches Python from an old checkout when the bundled
Qwen helper is absent; it fails explicitly. Bundled helper priority is retained.
Actual manager code compiled and policy-tested both with/without DEBUG;
lifecycle regression, macOS debug build and Ruff passed in osstack task_143d2228.
Claude Opus 5.5 failed with tool-call parsing error, so this increment has host
review and independent checks, not completed Claude audit. U03 remains partial:
legacy model snapshot/1.7B selection, packaged Release and installation gates
are not closed. No deployed service or installed app was changed.

### 2026-10-05 14:59 Asia/Shanghai — settings/runtime consistency

PR84 `eb14542`: settings runtime availability and actual ASR launch now use the
same resolver, so Release cannot show a developer-only runtime as available.
Executable directories are rejected. Actual ModelManager and server manager
were tested in Debug and non-DEBUG modes using temporary-home and bundled
fixtures; exact selected fixture paths are asserted. Claude Opus 5.5 completed
a supplied-diff audit; its valid fixture-ambiguity and directory findings were
fixed, then osstack task_d89a00c7 passed policy, lifecycle, build and Ruff checks.
No installed App replacement or production deployment; U03's legacy model
selection and packaged Release acceptance remain open.

### 2026-10-05 16:01 Asia/Shanghai — explicit legacy model selection

PR84 `e8c97ee`: settings and startup share legacy model discovery. HF lookup
uses the catalog's full revision, never sorted snapshot names; 1.7B fallback is
removed. Candidate requires a weights file, not an empty directory. Legacy
bytes remain explicitly unverified. Opus 5.5's managed-only preflight regression
finding was corrected: bundled-runtime compatibility preflight is retained,
while async settings and actual launch perform authoritative managed checks.
Debug/non-DEBUG fixture tests and macOS debug build passed after correction.
osstack task_836abbda records the earlier successful verification; the initial
URL-comparison fixture failure and post-audit standalone checks are documented.
U03 remains partial for legacy byte trust and installed/package acceptance.

### 2026-10-05 16:59 Asia/Shanghai — persistent ASR selection CI

PR84 `b1cfe9f`: added actual-manager Debug/non-DEBUG runtime and model-selection
harness to the existing macOS CI job, without skipping any prior gates. Full
local Release compilation with SDK26.5 and harness passed in osstack
task_c4ffc0e0; Ruby YAML parsing validated workflow syntax and the blocking step.
Existing CI already included Release build; this adds the missing selection
regression gate. New remote CI is pending; signing, packaging and installed GUI
acceptance remain separate. No production or installed App changed.

### 2026-10-05 18:00 Asia/Shanghai — ASR readiness payload validation

PR84 `9640b1b`: startup and ongoing probes require HTTP200 plus `status=ok` and
boolean `model_loaded=true`, not HTTP success alone. Fourteen payload cases,
12 stale-response checks and 1,000 lifecycle sequences pass; macOS debug build
passed via osstack task_f43ed088. Actual Opus 5.5 audit led to valid-JSON size
boundary checks; its private-access concern does not apply to the concatenated
same-file harness. No installed App/service changed. U05 remains partial,
including session leases; current PRs still lack approval and mobile CI is blocked.

### 2026-10-05 19:02 Asia/Shanghai — translation keyboard GUI acceptance

Isolated native translation fixture: keyboard retry increments synthetic calls,
keyboard cancel removes loading without late result, and missing-config Settings
opens the synthetic settings window without a model call. Focus returns to its
button when that window closes. Temporary system keyboard navigation restored
off. Offline production regression passed via osstack task_02189c75; detailed
observations are in message-translation/interactive-gui.md. Q00 remains partial
for audible VoiceOver, installed App and another Mac. System Settings reported
no microphone, so no physical recording acceptance is claimed. No source or
production changes were needed for these paths.

### 2026-10-06 — durable per-input delivery receipts

T03 moves from NOT_STARTED to IN_PROGRESS. PR82 adds local receipt durability,
scoped GET-only reconciliation, per-message status/actions, bounded background
polling and macOS CI regression. osstack task_6037dd38 passed actual client harness
and full debug build. Sonnet5.5 initial audit completed; capacity, private staging,
legacy scope and ambiguous acceptance findings corrected. Follow-up audit timed
out. No production or installed app changed; full T03 acceptance remains open.
See docs/verification/input-backup-receipts.md for evidence and limitations.

T03 补充复审：Sonnet 5.5 有效复审发现队列饥饿、续期中暂停及逐行钥匙串读取问题，已修复。新增前20条blocked不挡第21条、续期中暂停、回执原子写失败回归；最终 osstack task_6995af82 通过。5000条非删除上限和长期pending查询仍是明确运维技术债，未声称完整完成。

## 2026-10-06 P00 服务端增量

已接入成员/企业隔离的项目catalog、手动归属和不可变仓库快照；重放按原请求幂等，catalog变更不改写已保存归属；worker再次核验成员权限与快照。140项本地相关测试通过，Sonnet有效审计发现项已修复。客户端项目选择、最近选择和输入/录音开始时冻结已在21cda2f接入。后续只读Git/worktree核对、管理员catalog预检继续增量交付；P00仍IN_PROGRESS，未部署/配置生产项目。详见 docs/verification/context-project-catalog.md。


### P00 客户端与只读归属增量（2026-10-06）

Open Context Flow已接入项目选择、账号/服务隔离的最近选择、键入/录音开始时冻结和异步发送保护。只读Git/worktree/submodule核对已接入GUI，候选只供明确选择，路径、remote凭据和分支不外发，不启动仓库脚本。管理员项目目录预检完成，核验现有成员同企业且active，不写权限/生产配置。153项相关Python测试、两套生产Swift/Git隔离harness、完整macOS编译和Ruff/diff通过。有效拆分Sonnet5.5补修复审完成，原160秒超时仍保留为未通过记录；真实modelUsage及关闭清单见 docs/verification/context-project-audits/。

P00仍IN_PROGRESS：IDE自动多root发现、管理员实际配置上线、回执归属echo/旧队列恢复及安装版GUI/VoiceOver/真人双设备验收未完成。代码知识闭环仍未等同于“提交→代码证据→团队周报”的完整交付；P01/P02保持既有状态。本轮不发布正式客户端、不修改生产、不调用真实飞书。21cda2f的CI为7通过、mobile安全检查失败，未绕过。

### P00/T03 归属回执与保留原文核对（2026-10-06）

项目归属echo已实现：服务端按原始resolved快照返回，客户端POST/GET严格核对。缺失/错误/不支持的echo标为unknown保留原文，禁止自动重发；明确GET匹配后才确认。旧回执只能根据同event/scope的原文HMAC恢复快照，仍需确认，缺原始快照不能猜测。保留原文面板只读，按当前身份/目标隔离，复制时再次核验，不迁移/重发/删除。160项Python、Swift生产harness、完整macOS编译和隔离原生fixture构建通过；有效Sonnet5.5分段/最终diff复审及真实modelUsage已保存。

本次GUI工具报告Mac锁屏，点击/滚动/AX/剪贴板验收为未执行，未绕过。最终人工批次要分开：解锁后助手可代做的合成GUI/AX验收；用户需真人麦克风/第二成员与Mac/签名或生产审批。编译不是GUI通过。P00/T03仍IN_PROGRESS：旧目标/未核验身份迁移、缺原快照、分页/归档上限、IDE自动roots及正式部署未完成。P01/P02知识可见性与周报工作仍需实际开发，不能作为模糊发布门槛替代实现。

### 2026-10-06 P01/P02：本人原始来源读取与周来源草稿基础

P01/P02改为IN_PROGRESS，仍非完成：新增仅本人/org/current-target/project授权的原始备份读取API和Asia/Shanghai周来源草稿API。原文保持数据，统一user-statement，不将投递当代码完成。旧记录只标记backup-destination，不能从目标ID猜为private/team。只读WAL连接不占投递mutex；有查询预算、严格cursor、分页/缺口提示、损坏/孤立行检查和兼容index。无飞书读取/模型调用/报告发送。

完整个人收件箱、标签/筛选/搜索、修改撤回与派生失效、原生来源面板/可编辑周报/显式发布仍是未实现代码，非简单验收门槛。详见docs/verification/context-own-sources.md。当前GUI锁屏未执行，最终批次分清助手可做GUI/AX与真人麦克风/成员Mac/签名审批。新代码未部署生产。

### 2026-10-06 P01/P02：跨端协议准备

补充version1共享Zod契约和实际Python合成API golden fixture双语言回归：强制本人来源范围、user-statement、backup-destination、requiresUserReview；拒绝夸大完成/验证、版本/额外字段、路径/凭据、重复来源、错误分页与请求身份注入。没有挂载新gateway/nativeconsumer，不等于GUI或报告交付。Loop证据见docs/verification/context-shared-contracts.md；P01/P02仍IN_PROGRESS。

### 2026-10-06 P01/P02：原生本人来源与临时可编辑周报草稿

Open Context Flow 已接入真实 GET 周来源消费者、上海周次选择、手动分页、原文展示和仅本机内存的可编辑核对草稿。身份/服务/周次/过期请求隔离，读取失败清空衍生草稿；不调用模型，不写通用历史，不发布/备份报告。原文是个人陈述，不证明代码成果。生产/安装版GUI/VoiceOver未验收；实时撤权、revision/withdrawal、私人收件箱、持久草稿与发布仍需实现。P01/P02仍IN_PROGRESS。验证与边界见 docs/verification/context-native-weekly-review.md。


### 2026-10-06 P01/P02：默认关闭的私人 Context 日志后端

个人输入、标签/正文搜索、乐观修订、终止撤回和当前revision授权核对已实现，默认关闭，未修改生产。原文不进入飞书outbox、通用聊天历史或安全日志；withdrawal不是硬删除，历史与备份仍保留。按账号企业隔离，项目撤权后仍允许本人撤回；并发修订只能一条成功。正文搜索不放URL。独立只读身份核对覆盖HTTP前后await与worker，不依赖共享用户reader。共享协议和合成golden已补齐。详见docs/verification/context-private-journal.md。

P01/P02保持IN_PROGRESS：私人原生收件箱/编辑器消费者和衍生草稿实际revision失效仍待接入；核对API本身不构成产品闭环。持久草稿、显式团队分享/发布、留存删除与配额回收、启用前容量写入压力和真人GUI/VoiceOver/第二Mac尚未完成。新功能未部署/默认启用，不要求现在合并失败CI的PR。


### 2026-10-06 P01/P02：挂载原生私人收件箱与真实引用失效

Open Context Flow已接入真实私人API消费者，显式加载/标签正文搜索/新增/乐观修订/内联核对撤回；不投递团队、不调用模型、不写通用历史。使用已配置团队服务/凭据，后台仍默认off。临时私人草稿先核对实际id/revision，后每30秒复核；false、权限/网络失败、修订撤回、加载或离开前台清空，draftEpoch防旧请求复活。未确认写入保留原event/body/scope，仅用户显式原请求重试，列表搜索不能清除unknown；警示后可丢弃本机请求。读权限变化清可见原文但保留最小本人撤回编号；未提交编辑隐藏暂存，仅同身份重新验证原id/revision后恢复，保存暂时禁止，关闭仍会失去内存暂存。详情docs/verification/context-private-native-inbox.md。

这是实际消费者及临时衍生失效增量，不等于完整P01/P02：持久/离线私人草稿与unknownledger、私人新输入项目选择、代码成果证据、显式分享发布、删除/配额回收及生产启用仍未完成。GUI工具本轮再次报告Mac锁屏，未执行GUI/VoiceOver，没有以编译替代真机验收。


### 2026-10-06 P02：显式加密草稿与离线隐藏恢复

已实现个人草稿先核验来源后显式加密保存，离线载入保持正文隐藏，联网逐条核验原ID/revision后才恢复。文本与引用同一快照，scope绑定账号/企业/服务/目标；错密钥、缺密钥、过期来源和跨账号均拒绝，既有密文不静默覆盖。后台清理可见/暂存正文，不自动上传、发布或备份团队。文件0700/0600，AES-GCM随机nonce、严格schema、跨进程非阻塞flock与原子密文替换；fsync/F_FULLFSYNC为尽力持久化，rename后目录flush失败仍可能已替换，提示未确认并要求载入核对。

osstack task_ca9f7d1a / run_25a06dd8-9519-4cf1-b42f-6e29555b6f27：三套生产Swift隔离harness、完整SDK26.5编译、Ruff/diff通过；实际静态Sonnet5.5审计及处置见docs/verification/context-project-audits/private-drafts-disposition.md。实现/测试边界详见docs/verification/context-private-drafts.md。P01/P02仍IN_PROGRESS：未提交输入/未知写入持久ledger、私人项目选择、代码证据、显式分享发布、留存删除/配额、真实Keychain/GUI/VoiceOver/第二Mac和生产启用仍待完成。

补充：严格Keychain读取只在errSecItemNotFound时创建，权限/锁定/其他错误不当作不存在；新key仅SecItemAdd不覆盖，注入读错误验证零key写入。最终osstack task_eae5bf52 / run_1b978ef7-c531-405a-92bf-f4ba74670eb1与实际Sonnet5.5第三次静态复审完成；无该范围发布阻断问题，留存/恢复入口和主线程存储耗时仍是明确残余。GUI工具仍返回锁屏，未声称实际GUI通过。


### 2026-10-06 T03：保留原文分页与本机未发送核对

已挂载每页20条的原文核对、上一/下一页与范围总数；scope与完整当前值HMAC绑定快照，队列/身份变化拒绝旧页并提示显式重载。复制按当前选中scope/event/原文/project/state/回执核验，不受首20条限制；拒绝时不改剪贴板，清过期页并显示内联原因。本机尚无receipt的.local原文也可核对复制，不触发发送。新旧scope同event两份原文独立保留；损坏编号与同scope重复原文拒绝，原文件不删。前台失去激活/视图离开清可见快照。

osstack task_99e6a764 / run_d2005213-1489-427b-9e30-78aadf3fe94b通过三套生产Swift合成harness、完整SDK26.5编译和Ruff/diff。合成5000条两页+选中复制核对约0.265秒，仅本机观测非GUI保证。详见docs/verification/retained-context-pages.md及静态审计处置。未安装/部署，T03仍IN_PROGRESS：容量归档/回收、5000回执上限、旧scope迁移/未核验身份、轮询年龄和GUI/VoiceOver/真人验收仍待；私人未提交输入和unknown请求的持久ledger仍未实现，不以分页或已加密草稿代替。

最终防御性回执重复项核对由osstack task_9c867fba / run_e0fc1a5d-ea08-4b0f-8dbd-f7cc4019c10e通过；既有loader及新review/copy都拒绝歧义，合成原文件字节保留。三轮实际Sonnet5.5静态审计完成，逐项处置见retained-pages-disposition.md。fb688bc CI已完结：7通过、mobile安全检查失败；本增量提交将单独触发新CI，未自动合并。

### 2026-10-06 移动安全门禁再核验与兼容修复

移动端独立lockfile的source-map-js已从1.2.1兼容升级到1.2.2。osstack task_00fc4f1d / run_3a482a44-6e19-40e0-98ca-64c01e817e89真实执行干净安装、typecheck、152测试、4项隔离installer场景和fixture核对，通过；单独读回状态及日志，不把外层exit0当作全部证据。高危传播项17→16，剩余根为braces3.0.3和node-forge1.4.0，官方公告与当前registry仍无修复；门禁保持失败。

已核对Expo57.0.26/58.0.0及Metro0.87.1实际依赖链，不能仅通过框架升版移除两根。uuid11.1.1确有CommonJS出口，隔离xcode3.0.1实际安装实验通过1000个ID及group/序列化/再解析，但不据此全局override或声称真实prebuild/设备通过。下一步是该scoped candidate的Expo prebuild回归，另两根需要上游补丁或评审父库依赖替代方案。具体可执行版本选项、退路、产品决策边界见docs/security/mobile-security-next-steps-2026-10-06.md。私人未知请求持久恢复、GUI及VoiceOver独立继续；本次未安装/部署/修改用户数据。

### 2026-10-06 uuid父依赖定向升级

完成xcode3.0.1 → uuid11.1.1 scoped override：两个真实安装的合成Expo副本分别解析到uuid7.0.3与11.1.1，iOS prebuild均完成，17个文件除严格双射项目ID/引用外完全一致。152测试/类型检查/干净安装及配置解析通过，新增父版本/range/其他consumer/嵌套副本守卫和四项对比拒绝测试。实际Sonnet5.5 scoped审计有效，已处置hoisting/漂移/弱ID归一化疑问。S00仍BLOCKED；moderate7→0不等同于修复七个独立可利用漏洞，两个官方无补丁高危根仍传播为16项。详见docs/security/mobile-uuid-scoped-2026-10-06.md。未编译原生iOS/上真机/上线或合并。私人请求崩溃恢复与GUI仍未完成，继续独立推进。


### 2026-10-06 私人原始请求持久恢复增量

已将请求独立加密保存挂载到生产私人收件箱，先落盘再HTTP；离线隐藏载入、在线只读核验、显式同原始编号/正文重试，编辑/撤回新增独立nonce绑定不可变历史回执，不通过当前相同文字推定本次提交成功。osstack task_f493beae/run_382c6ecb-e639-4cff-aeec-3132de86ea19的STATE和日志已实读：52项Python测试、两套真实生产Swift合成harness、完整SDK26.5编译和Ruff/diff通过。详见docs/verification/context-private-requests.md。P01仍IN_PROGRESS：未提交输入、已确认密文留存策略、冲突/损坏的非破坏性放弃及恢复入口、真实Keychain/GUI/VoiceOver仍待；未上线/安装/开启后端。旧925d49b CI已完结7成功1移动安全失败，不能作为本增量CI通过证据。

审计后末端：原create使用revision1历史核对，终态不通过旧edit回执泄露原文；阻止未提交恢复记录与pending覆盖并消除回执日期强制unwrap，目录刷盘异常内联说明。53项API测试、两套harness/编译通过task_8aca2eff/run_11fab765-bdec-4875-b1cb-5dde0805cfdc，最后native状态改动单独通过task_512888c0。保留实际三轮Sonnet5.5及NOT READY整功能判定：业务拒绝分类、非破坏性archive/abandon、留存、真实Keychain/GUI仍未闭环；macOS旧file-based Keychain不能仅以属性声明data-protection语义。未开启生产或删除任何真实数据。


### 2026-10-06 未知请求显式归档与撤销放行

已保留原密文并挂载内容不外露的scope/cipher/event指纹决定：只有对应当前请求才可放行新请求，不自动重试/删除/确认；原请求未被替换时可撤销放行。目录刷盘失败、旧决定放行新cipher、同请求重seal、孤儿temp/foreign容量、scope变化等实际审计问题已修复并合成验证。HTTP仅显示状态及固定业务码，400/413/409/502/422/无效body及actorflip使用真实transport代码测试；未知原请求一律保留。详见context-private-archive.md和审计处置。P01仍IN_PROGRESS：未提交输入持久化、错key/损坏恢复、归档浏览/留存/回收、真人GUI/Keychain仍待；未操作真实用户归档或上线。


### 2026-10-06 P01：未提交输入加密保存与真实恢复消费者

生产私人收件箱已挂载显式离线加密保存/隐藏读取/GET-only身份及原修订核验恢复；输入epoch防等待期间覆盖新文字，提交前请求落盘后绑定本地editor lineage，已关联快照不能重新创建事件。默认off后端新增只读metadata授权，未开启生产。详情context-private-inputs.md及实际Sonnet5.5审计。P01仍IN_PROGRESS：错key/坏密文非破坏性操作恢复、留存回收、私人项目选择/发布、真实签名Keychain与GUI/VoiceOver/第二Mac未闭环；不以synthetic/编译替代。


### 2026-10-06 P01：内存暂存恢复同样只读核验并保留原编辑编号

旧恢复路径不再通过load/search清空当前编辑；使用新输入授权GET或原id/revision GET，前后核对generation/input-value epoch/原身份与空编辑框。修复等待期间新字/标签被旧暂存覆盖，保留tag-only选择，并让经过suspend的暂存恢复继续使用原editorId，使提交前关联已保存快照仍有效。UI禁用有新编辑时的恢复并说明保留/清空顺序。实际Sonnet5.5结果及逐项处置在volatile-input-disposition.md；Loop证据追加到context-private-inputs.md。任务catalog的P01/P02 evidence重写为当前状态，去掉已实现却仍写“未实现”的历史追加矛盾；历史过程仍在总计划/验证文档。任务不因此标为完成，生产、真实GUI/VoiceOver和存储运维等门槛保留。


### 2026-10-06 P02：私人草稿刷盘可靠性与流式容量管理

保持现有schema/key/AAD/路径不迁移，补齐中间目录安全核验、首建及重试完整目录链刷盘，已安装但未确认与容量满分开。相同快照不重seal但重新刷盘；64 scope/64MB/256直接条目限制，fd/readdir流式扫描到第257项即拒绝，原密文与外来/孤儿文件不自动清理。现有草稿正文在容量错误后保留并给准确内联提示。有效的缩小范围Sonnet5.5审计及处置已记录；整体90s审计timeout不算pass。P02仍IN_PROGRESS，错key/损坏/孤儿恢复工具、留存回收、真人Keychain/GUI/VoiceOver、周报完整性和发布未完成；新代码未安装/部署/启用。

### 2026-10-06 P01 input/request streamed storage increment

Implemented bounded256-entry enumeration for input/request key-bootstrap and request archive paths; exact archive capacity refuses new allocation without cleanup, input/draft new scope requires a free entry. Existing input replacement/idempotent archive restoration preserved; renamed temp paths are no longer unlinked. Bilingual inline input capacity status retains editor. Final actual osstack task_7a68bdb1/run_9d2e00d4-176d-41ca-b1a8-75d8187b31ee readback:1680 assertions/full build/Ruff/diff passed, initial fixture failures excluded. Sonnet5.5 full scoped verdict/disposition retained. Active request root quotas, operator recovery/retention and live release gates remain; P01 still IN_PROGRESS.

### 2026-10-06 用户优先级调整：VoiceOver 专项延期

VoiceOver 专项实现/验收为 **DEFERRED（不是 PASS）**，不作为当前开发完成阻塞；保留现有无障碍标签、语义和键盘基础。继续优先活动请求容量治理与其他实际功能。真实安装 GUI、签名钥匙串、真实设备和移动端安全门禁保持原范围，不随此延期豁免。

### 2026-10-06 P01 activity request quota closed increment

Activity Request root now limits64scope snapshots/64MB recognized active+decision bytes/256entries before install; explicit root/archive flag avoids directory-URL equality bypass. Descriptor sizes avoid reading other scopes. Initial refused writes retain editor/no HTTP; post-ack capacity failure keeps outcome unknown. Copy without durable decision never releases original. Final actual task_666adcc1/run_094646e3-025f-475b-b730-aa348f525876:2316 assertions/full build/Ruff/diff passed; actual final Sonnet5.5 source audit retained, remaining low failclosed recovery/retention tradeoffs documented. P01 remains IN_PROGRESS for project picker/publication/operator/installed/team gates; no production activation.


### 2026-10-07 local component delivery update

U04 native offline directory import, U07 pinned model-only media directory bridge/small-App loose-weight packaging guard, and U06 opt-in pinned bulk downloader/native persistent cancel controls implemented in PR84 local commits b7984ec, 7bfa718, c8d36b2, 215c33e. Independent osstack validation and scoped actual Sonnet5.5 dispositions are recorded in docs/verification/context-project-task-acceptance.md and PR84 docs/verification/{native-offline-model-import,standard-app-model-separation,standalone-model-media,pinned-model-download}.md. U06/U07 remain IN_PROGRESS, not release-complete: resume, full signed runtime/media packaging, real mirror/GUI/throughput/devices, interruption and cross-process capacity/recovery are outstanding. The 36-task catalog now has IMPLEMENTED=4, LIVE_VERIFIED=1, IN_PROGRESS=14, NOT_STARTED=16, BLOCKED=1. These implementation statuses do not equal whole-product acceptance. No new CI-triggering push, installation, model download or production deployment performed.


### 2026-10-07 model-media local delivery and durable audit evidence

PR84 local full SHA `e451d875c18c892ed0f0d0228a06c3d8c9e6aeeb` (preceding transport tests `5050655742c8378297247454938324c9847db06e`). Worktree is clean after local commit; no push, CI, merge, installed-App modification or production action. Original three downloader review JSON responses, full verdicts and frozen manifests now reside in PR84 `docs/verification/component-updates/pinned-download-audits/`; the current-source index explicitly marks later production cancellation changes and test-only changes outside the final frozen review. Historical blockers and failures are retained, not rewritten as passes.

Optional manual model archive now performs pinned CLI staging, ordinary-file private packaging and exclusive atomic final-name publication. osstack task_3e00f89a/run_4a0db1f5-dabc-47d6-8b72-540e1fee8fc0 passed eleven fixtures and Ruff/diff. Actual isolated fixture CLI stage→archive→manual extraction→receiving import passes; production catalog unchanged. Actual Sonnet5.5 firstParty review found swallowed directory-scan B1, repaired; final review closes B1 with no remaining scope blocker. Full original verdicts and final source hashes are committed under model-media-audits. Initial archive review lacks a frozen input manifest, explicitly documented. Static audit is not runtime execution or release approval; list cost estimates are not paid receipts.

U07 remains IN_PROGRESS. This transport helper does not alter T06's no-ZIP download rule or complete T07's signed byte-identical App/OfflineAssets DMGs. Real mirror/model, installed GUI, physical devices, notice completion, Developer ID and Finder replacement remain NOT_RUN; specialist VoiceOver DEFERRED. No claimed task-count reduction or all-work-blocked conclusion.


2026-10-07 T07 verification prerequisite: PR84 local `d468fb0850e181fed7e01ac329a1c937d677f880` adds a read-only complete App payload comparison, rejecting escaping/absolute links, special entries, scan failure, payload/mode mismatches and the same-copy vacuous pass. osstack final run_7328cd48-5151-4f71-b903-527e98819cfc passes 26 combined packaging fixtures and Ruff/diff. Full actual Sonnet5.5 firstParty no-scope-blocker verdict and frozen manifest are committed; later distinct-copy guard/regressions are explicitly independent validation, not retroactively audited. CI test selection configured but not pushed/run. Legacy offline builder still modifies/re-signs/bundles weights, so not a completed T07 producer; signed runtime-complete App/OfflineAssets DMG and actual Finder/device flow remain pending. U07 status/task counts unchanged; no real App, model, data or production changes.


2026-10-07 U07 producer local full SHA `2688ff338d01f58bc45845349e8ad6c128958d8f`: new App-external model staging producer and create-only DMG renderer; original legacy builder untouched. Standard App build embeds the same compiled catalog identity before signing; split producer requires matching owned CLI receipt and uses ditto to preserve copy metadata. Completed marker binds App and model snapshots, and renderer rejects stale snapshots. Actual osstack task_648c7a94/run_dd03d7b3-6602-4acc-b24d-8b07a94b9fc8 passes42 fixtures, real compiled tiny CLI/producer and xattr preservation, tiny real hdiutil create/read-only mount/payload verification/confirmed detach;23 affected release/runtime tests also pass. Full Sonnet5.5 firstParty original/final verdicts and source manifests committed. Original3blockers repaired; final renderer claim naming blocker corrected by the offered narrow field rename, subsequently independently tested (not retroactively re-audited). No full-volume, signature, runtime, real model or device pass claimed. Standard builder still lacks Qwen helper; next local task is common-App preparation with supplied trusted runtime before signing. U07 stays IN_PROGRESS; noCI/push/merge/deploy/real data changes.


### Common-App staging evidence — 2026-10-07 Shanghai

Local PR84 HEAD `ba0c5797fe38e2ebfe70ce196a3e87f8fa13018a`: common-App preparer binds final helper bytes, catalog and notices, refuses partial/stale preparation; 62 packaging tests plus actual compiled synthetic preparation→split chain passed (osstack task_f0efbe0f/run_74703776-d6b7-4aa4-82c5-8eb9bdeaed59). Complete original/final Sonnet5.5 verdicts, frozen manifests, final source hashes and explicit post-review differences are committed under component-updates/common-app-audits in PR84. Post-review permission/catalog guards and signing fixture were independently tested, not re-audited. Tiny ad-hoc helper-first then outer-App signing preserved helper SHA and passed strict nested verification without executing App/helper; this is mechanics only, not production trust. No push/CI, installed App change, release, tenant call or real data migration. U07 remains IN_PROGRESS; Developer ID/notarization, helper provenance/licenses, real model/runtime and receiving-device GUI/VoiceOver acceptance remain. Task counts unchanged.


### P01 authenticated archive GUI code — 2026-10-07 Shanghai

Local core HEAD `baee2abefb951b804f74f4bfe34cf5887f2edde9`, mounted consumer/UI HEAD `cbb5ab8845339518e2a2ff587cb3e00357a868cd`. Explicit selected-file authentication verifies SHA, original-scope GCM and request schema without restoring/sending/plaintext exposure. Key/fingerprint/authentication execute off main actor under one retained lease; identity/reset/rebrowse invalidates stale results. 2770 synthetic native assertions plus SDK26.5 build, Ruff/diff passed via task_479c5962/run_d7ca47e4-0e64-47e2-b2c8-c4ca5c981a7d. Full actual Sonnet5.5 initial and final scoped reviews/manifests retained; original fingerprint/AAD fixture and UI main-actor issues repaired. Post-review status-only UI was independently compiled, not re-audited. Initial default-SDK SwiftUI macro failure and corrected explicit-SDK success documented. GUI NOT_RUN, VoiceOver DEFERRED; real Keychain, strictSwift6, older-generation restoration, retention/reclamation remain. P01 IN_PROGRESS;36-task counts unchanged. No push/newCI/release/production/tenant/userdata mutation.


### U06 complete-file reuse and progress — 2026-10-07 Shanghai

Local PR84 checkpoint code `c4b8217c402ed19b8165cca860e05a3ec2af3268`; final combined progress/code HEAD `b406b1ce43140be2620b107c68363b083712e8f1`. Stable mirror/catalog checkpoints rehash completed files after interruption; incomplete files restart byte-zero. Bounded4 retained jobs/128 entries with admission/job leases; accepted importer cleanup removes only reverified owned model bytes, unknown/crash files preserved. Current-attempt received/reused/verified counts are inline, installation caveat explicit, callbacks token-fenced/coalesced. Checkpoint osstack task_4cc60b41/run_a4a38010-8323-4ea2-a7bd-d31a6cdbcf6b passed downloader fixtures+95model checks+SDK26.5build/Ruff/diff; progress task_0c1087e4/run_a2f2087e-d469-452a-af61-28a0fd4c5f41 passed counters/stale callback/burst harness/build/Ruff/diff. Initial actual Sonnet5.5 checkpoint findings repaired, final complete review timed out120s: NOT_PASS with modelUsage unknown. Separate actualSonnet5.5 firstParty final scoped mailbox/token verdict no blockers, full verdicts and final SHA manifests preserved; it does not retroactively approve lifecycle. No source change after final progress review. U06 IN_PROGRESS,36-task counts unchanged. Real background downloadTask URLSession identity/reconnect/resumeData/206/416/ETag, slow-network/system termination/force-quit, signed installedGUI and real model/mirror remain pending. VoiceOver DEFERRED. No new push/CI/release/production/tenant/userdata mutation.

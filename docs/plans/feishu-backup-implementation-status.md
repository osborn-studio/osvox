# 飞书备份开发状态

2026-09-26，分支 codex/feishu-input-backup，独立受管工作区。

## 当前已实现

P0能力验证工具 scripts/verify_feishu_backup.py：默认完全离线，只输出预演命令；--live明确启用向指定测试群发送合成消息，同UUID立即重放并读回验证。最大分页限制、完整正文比对、固定错误分类、不打印其他聊天内容；不默认运行真实群操作。测试 tests/test_feishu_backup_probe.py 覆盖上述边界。

使用：
```
python scripts/verify_feishu_backup.py --chat-id oc_TEST
# 指定测试群与合成消息获得授权后才运行：
python scripts/verify_feishu_backup.py --chat-id oc_TEST --live
```

真实飞书联调未运行，需要明确测试群、机器人加入群和权限。即时UUID重放不能证明一小时边界或灾备重试正确。

## osstack实际运行

默认 codex-cli adapter 硬编码默认 read-only，因此首次 code.feature 执行没有产出代码，验证器因目标测试不存在而失败，保留在reports/release失败证据。未更改全局沙箱/其他仓库授权。当前会话完成P0工具实现，osstack通过显式execute+verify运行离线预览、pytest和ruff并生成proof。只有这些实际验证项目可标通过，不能推论整个备份功能完成。

## Graph Engineering适用性

已检查本机0.19.0的CLI帮助及@osstack/graph编译器：当前是固定code-delivery-v1模板，不是任意业务DAG或代码调用图。流程为workspace→implement→freeze→独立review/tests→join，失败再进入repair epoch。适用于让代码审计和测试绑定同一个candidate revision，以及阻断未验证候选。

现有 ~/.osstack/graph-host.json 注册到 osstack-graph-internal-beta，不包含本Vox仓库。不能复用其grant，未启动Vox Graph运行、未修改原注册。后续须为Vox创建独立可信host注册、repository/task/acceptance引用及grant，再提交幂等StartGraphRequest；固定模板测试命令由host白名单提供。由部署操作者按现有管理机制授权，不能伪造grant。

建议后续每个开发增量使用同一候选的“实现→冻结→Opus审计+确定性测试→修正”；当前Loop负责实际执行与证据。Graph explain是只读任务/Loop/看板关系，不会自动推导源码依赖或替代测试。

## 尚待实现

独立backup_app、企业credential身份校验、原子记录/outbox、HTTP投递worker已实现组件级增量。飞书登录/员工会话、人工对账、macOS缓冲与提交接入、可信仓库识别、部署入口及真实环境验收仍未完成。完整方案仍见2026-09-26-feishu-input-backup.md，不能把本P0工具当作已经上线的备份服务。

## P0代码审计与实际验证

Claude CLI modelUsage确认claude-opus-5-5。审计发现读回未检测重复及异常丢失对账ID，已修复并加入回归测试；14项测试、ruff通过。尚未第三方复审修正代码。

审计提出固定群白名单，当前工具是运维探针而非自动服务：显式chat-id和live均必需，使用者须按上述约定取得目标授权，不自动选群。生产服务的target allowlist仍为必做。审计提出预览用非零退出码：保留CLI预览成功exit0的常规语义，但真实联调门禁必须同时校验status=passed、verified=true、message_id存在；不得只按exit0判断。osstack此次证明仅离线预览及测试。

<details><summary>Opus原始审计</summary>

**审计结论：有 4 条阻塞缺陷**

1. **目标群没有锁定。** `run_probe` 只校验 `oc_` 前缀，任何群 ID 加 `--live` 都会直接发送。这包括全员群、客户群等生产群。"只向指定测试群发送"目前只靠操作者自觉。需要改为：用 allowlist 或配置固定测试群 ID；或在发送前读取群信息，校验群名或标记，不符合就拒绝。

2. **幂等只看了回执，没有核对实际消息。** 第二次发送只比较返回的 `message_id`。读回时遇到第一条匹配就返回 `passed`，没有统计本次时间窗内含该 `event_id` 的消息数。如果重放实际产生了第二条消息，结果仍会判为通过。需要改为：扫描完时间窗，断言含 `event_id` 的消息恰好 1 条。

3. **失败时丢失对账线索，容易引发重复投递。** `main` 捕获异常后只输出 `status/error`，不带 `event_id`，也不带已拿到的 `message_id`。常见场景是第一次发送成功、第二次超时或读回异常。此时操作者无法确认群里是否已有消息。重跑会生成新的 uuid，幂等键失效，群里就会出现重复合成消息。`delivery_unknown` 的提示也因此无法执行。需要改为：失败输出里保留 `event_id`、`message_id` 和已完成的步骤。

4. **预览的退出码和"通过"相同，且测试没覆盖这一层。** `preview_only` 返回 exit 0，与 `passed` 一样。只按退出码判断的外层脚本或 CI 会把预览当成真实联调。预览应返回非 0 的专用码，例如 3。另外，测试没有覆盖 `main()` 的退出码，也没有 mock `subprocess` 验证以下三点：
   - 非零返回码不会回显 stdout/stderr；
   - 超时会被正确分类；
   - 默认模式下 `subprocess.run` 调用次数为 0。

   现有的离线测试只证明注入的 runner 没被调用，不能证明真实路径离线。

这 4 条都不涉及产品队列或 SSO。其余部分，如分页上限、错误分类脱敏、`not_verified` 声明，符合要求。

</details>

## 服务端增量（开发中，未上线）

新增 engine/backup_app.py、engine/input_backup.py、engine/input_backup_worker.py。服务默认关闭且拒绝personal身份；目标白名单按组织/员工控制；记录与outbox同事务；状态查询不返回正文；仓库标签明确为未验证输入。群、版本和UUID固定保存，worker重查员工与目的地权限；只在50分钟窗口内重试unknown，超时停止自动发送。

当前暴露的是组件工厂，不包含自动启动的生产服务。部署集成、门禁与回滚见 [服务端runbook](feishu-backup-server-runbook.md)。未运行真实飞书发送；MockTransport结果不等于租户联调通过。

### 本增量验证证据

- 完整Python回归单独运行：1334 passed、4 skipped（70.78秒）；之后新增令牌刷新测试，专项32项通过。
- osstack专项任务 task_d0eea90f 成功；loop_88500393-6cae-4a78-ad5c-01bd04f24835 包含32项测试与Ruff验证，proof保留在本工作树release目录。
- osstack全量任务 task_10970934 的进程门禁失败（Command leader exited with surviving descendants）；独立pytest成功不能覆盖掉这条失败证据。未更改osstack进程清理策略。
- 这些是离线证据；未部署、未验证真实群、未运行客户端端到端。

### Opus服务端代码审计

常规模式两次无输出后停止；safe-mode保留认证、隔离本地插件/启动钩子后成功返回，modelUsage确认claude-opus-5-5。不能仅凭此断定此前挂起的根因。

审计提出并发幂等事务、确定未发出的失败处理、非200 token失效、暂停误隔离、正文伪造头部五项意见，均作了修正。特别是确定未发送的重试仅恢复该次认领之前的first_attempt，不能清空此前POST的不确定性。新增多连接并发、超过50分钟的token故障、既有unknown不重置、暂停和多HTTP错误码测试。复审与最终测试结果见后续记录。

第二轮Opus复审核对前五项修正，又指出at标签及Unicode换行绕过；已修复并加入回归。详细原始意见与处理见 [服务端审计](feishu-backup-server-audit.md)。最终展示和原始提交分开保存，原文不因防提醒渲染丢失。未进行第三轮模型复审。

### 最终代码验证

1342 passed、4 skipped（71.73秒）；专项39 passed；Ruff与diff检查通过。osstack task_40cf4404成功，loop_325fba9d-0f6b-4efe-afce-33bdd05c4937生成最终专项proof。前述中间测试数字保留为过程记录，以本段为最终版本。没有真实群发送或生产部署证据。

## 运行入口与Vox群接入增量

新增engine/backup_runtime.py模块启动入口及默认关闭的配置示例。Lifespan持有资源，单线程worker，原生OS keyring读取、仅回环地址监听，身份认证/worker身份查询共用锁，worker故障关闭写入并返回health503。实际部署尚未进行，SSO、桌面接入、配额/删除恢复等原有门禁仍未解除。

Vox群已找到，当前CLI应用起初未入群。用户明确授权邀请后完成增量scope授权，邀请成功且机器人读取群成员成功。没有发送测试消息；没有把个人扫码token复制进生产服务；尚不能确认OStag与当前应用是同一机器人。

本增量最终验证：1350 passed、4 skipped（72.46秒）；osstack专项含CLI收敛约束50 passed及Ruff，task_a9c9e088成功。完整回归最初发现新增安装命令违反单CLI约束，已移除别名，保留python -m模块入口后重跑通过。Opus运行入口审计及处理见feishu-backup-runtime-audit.md；keyring实际部署、真实消息投递及客户端均未验收。

## macOS聊天窗口接入与真实飞书探针

用户明确批准合成消息后，Vox群真实探针通过：同event_id重复发送返回同message_id、历史读回正文一致且仅一条匹配。event_id=9034bcb6-01bc-4d4a-aac7-d5a5b5290b5b，message_id=om_x100b644db66d00b8de76a494be0b4ee；原始证据在本工作树reports/feishu-live-probe.json。这仅证明即时发送/去重/读回，不证明1小时边界、员工身份或生产端到端。

用户确认测试入口是Vox自己的聊天窗口。新增InputBackupClient、同步设置入口与明确发送hook。默认关闭；需要企业备份URL、目标ID和管理员签发的个人凭据（Keychain），不能使用飞书app secret或扫码token替代。明确发送时先保存本机队列；失败保留草稿；与原任务执行非分布式事务，记录表示用户确认提交，不表示Agent执行成功。不采集ASR finalized、外部应用回复或全局语音注入。

客户端7000字节预检、500条/4MB配额，服务器仍按最终渲染8KiB校验；超限/未授权/拒绝保留原记录待核对。队列私有权限，排除系统备份，按规范化endpoint/target/凭据加本机随机盐隔离，换账号/凭据不自动迁移。开启聊天窗口时每30秒和发送后重试；服务返回202仅显示服务已接收，不当作飞书已送达。

本机默认SDK27缺SwiftUIMacros；显式SDK26.5可编译链接整个App。但本机缺XCTest，因此完整Swift测试未运行。新增XCTest用例供完整Xcode环境使用；CLT可执行验证覆盖真实客户端代码的持久重放、冲突、隐私权限、账号隔离、异常回执、超时、暂停、URL规范化与blocked保留。未打包/安装到用户正在运行的App。

用户正在运行build/voxagent-release/Vox Agent.app，原生4.1.0，二进制2026-07-26构建；现有DMG副本二进制一致。今天的开发工作树代码不在这份App内。截图中的引擎找不到claude是独立运行环境问题，未在本增量修改。

osstack客户端离线验证task_dca14f54成功（loop_fb2e7043-3126-44c8-ae83-f134b3c1462d）。验证程序不替代XCTest，也不代表已安装端到端通过。

## macOS CLI启动修复与预览打包准备

复现Finder式PATH无法发现/opt/homebrew/bin/claude；新增仅macOS生效的子进程环境补充，保留原PATH优先级，同时用于启动诊断。真实Claude --version在最小Finder PATH下成功（2.1.280），不代表AI任务完整执行。Opus 5.5审计后分离营销版本与数字构建号，拒绝非法版本。详情见feishu-backup-preview-audit.md。

本轮全Python回归1353 passed、4 skipped（92.35秒）；随后诊断调整专项17 passed，真实Swift队列验证13项通过。osstack loop_723ba511-f98c-4cde-9702-43a9eed15977通过。用户确认能管理飞书应用，已打开Terminal隐藏输入流程保存App Secret到macOS Keychain；不从CLI登录缓存提取凭据。此记录不表示凭据已输入或服务已部署。

预览产物已完成：dist/VoxAgent-v4.1.1-cloud.dmg，App版本4.1.1、构建4.1.1001。codesign --verify --deep --strict和hdiutil verify通过（本机ad-hoc签名，未公证，不是公开发行）。包内引擎使用临时HOME/数据目录、Finder式PATH实启动，GET /health返回200、status=ok、active_tasks=0，随后关闭；证据reports/preview-packaged-smoke.json。未替换/退出用户正在使用的4.1.0，未启动新UI，未验证完整Swift XCTest。安装包内提供备份入口但默认关闭，独立服务凭据仍待用户终端输入。

## 本机预发布服务实机联调

用户从已登录的飞书开放平台复制App Secret并在隐藏终端提示中保存。原生Keychain读取成功，目标app_id验证通过，目标群名Vox读回成功；未输出密钥或令牌。真实应用名为“飞书 CLI”，与“陈斌的飞书 CLI”和OS Tag不同。

本机专用目录：~/Library/Application Support/VoxAgentBackupPreview（0700）。通过用户LaunchAgent com.osborn.voxagent.backup-preview启动工作树.venv内的backup_runtime，监听127.0.0.1:8766，RunAtLoad=true、KeepAlive=false，无远程网络暴露。此为依赖工作树路径和登录钥匙串的本机预发布服务，不是团队生产部署。

创建专用普通成员验收身份（Local acceptance, not SSO verified），独立组织vox-local-preview，仅允许目标vox-preview；首次bootstrap管理员凭据已撤销。个人凭据分别存于备份服务和桌面使用的Keychain服务，未写入配置。App配置已指向本机endpoint及vox-preview，待切换新App生效；旧版仍运行，未退出。

经此前用户明确批准的合成测试文字，本次通过真实本机API提交两次：eventId=d107cff8-47f8-4a58-a468-0048148b849b，messageId=om_x100b644ed69584a4c371776ff06e43a，最终delivered，飞书原生消息接口读回核对群和事件编号通过；SQLite仅1条对应record。未认证API返回401。证据reports/local-backend-acceptance.json。尚未进行新App聊天窗口点击发送验收，不能把此API测试表述为UI端到端通过。

停用：先在新版同步设置关闭备份，再执行launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.osborn.voxagent.backup-preview.plist；保留配置、身份库、outbox及客户端队列。若需跨登录持续停用，还须禁用该LaunchAgent；不要删除身份或改用新的eventId重发unknown。

## 新版UI实机验收阻塞

用户明确确认保存草稿并切换后，使用UI退出原4.1.0并启动工作树4.1.1。进程路径已核对，新版引擎启动，备份服务healthz仍正常。尚未发送聊天窗口测试：窗口辅助功能读取超时；对新版进程采样显示主线程停在InputBackupClient.flush → scopeKey → KeychainService.loadSecureData → SecItemCopyMatching，等待系统钥匙串操作。自动化访问SecurityAgent被系统工具安全限制拒绝，已要求用户直接处理系统授权；未使用其他路径绕过。

发现客户端体验缺陷：空队列定时flush仍同步读取钥匙串；凭据读取可阻塞MainActor。需将凭据授权/读取移到异步路径，并使空队列flush不读取凭据，再增加相应回归。此处仅记录，尚未修复或重新打包；UI端到端仍未通过。

## macOS聊天窗口端到端验收通过

用户继续后，新版窗口恢复响应，聊天输入栏显示Backup enabled。通过原生UI选择Code Master，填入此前批准的合成探针（标识vox-ui-20260926-acceptance-01），真实点击Send。输入框清空，聊天记录出现，状态显示Backup service accepted；没有使用API代替点击，也没有复制历史员工输入。

应用生成eventId=DC249B86-DD13-4A82-9649-0218268C771B。真实服务SQLite中对应一条记录，outbox状态delivered，messageId=om_x100b644e8366eca4dfe9d6fdce7fe6e。使用目标应用凭据从飞书消息API读回，群ID及合成标识均一致。证据reports/desktop-ui-feishu-acceptance.json。由此验证当前Mac上的“聊天窗口Send→客户端持久队列→本机认证备份服务→Vox群”链路成功。AI也在聊天窗口回复收到探针，说明CLI启动路径修复在实际任务中生效；AI回复本身不作为飞书送达证据。

仍是本机预发布：账户为明确标记的验收成员、不是SSO绑定员工；仅备份新提交文字，不回填历史、不采集AI回复；登录Keychain可阻塞主线程的体验缺陷尚未修复。完整Swift XCTest、团队SSO/配额/保留删除与远程TLS部署门禁未解除。不要将一次本机端到端验收等同团队生产发布。


## 群消息精简为正文

按用户反馈，后续新事件的飞书消息只显示提交正文，移除所有机器头部与引用竖线；作者、组织、事件、时间、原始payload仍保存在后台。保留尖括号全角化以防Feishu mention标签触发通知。既有outbox快照及已发消息不重写、不补发。精确正文/元数据保留与mention回归覆盖，备份及运行入口34项测试通过，Ruff通过。已优雅停止并重新启动本机preview LaunchAgent，healthz返回ok且enabled=true，无需客户端重启。

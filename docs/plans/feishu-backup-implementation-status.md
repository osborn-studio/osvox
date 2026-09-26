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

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

独立backup_app、飞书登录/员工会话、记录/outbox、HTTP投递worker/对账、macOS缓冲与提交接入、仓库标识、部署脚本及真实环境验收均未完成。完整方案仍见2026-09-26-feishu-input-backup.md，不能把本P0工具当作已经上线的备份服务。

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

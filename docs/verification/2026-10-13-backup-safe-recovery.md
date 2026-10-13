# 安全暂存与完整离线恢复：本地证据

日期：2026-10-13。代码冻结源 `ea51cd84f7380f74bfea959422306443c9c17211`，分支 `codex/core-backlog-reconciliation`；仅本地提交，未推送、未合并、未部署。前置安全暂存提交 `b8fb15f`。操作入口：[离线恢复脚本](../../scripts/restore_backup_offline.py)，步骤：[异地恢复手册](../runbooks/offsite-isolated-recovery.md)。

## 已完成的代码闭环

- 解密 tar 要求操作员所有、私有权限；使用 no-follow 单文件描述符复制来源，独立 SHA256、确切数据库清单、manifest v2、成员/容量和 SQLite 完整性同时检查。新私有 root，独占创建、不覆盖原件，逐层700、文件600，按块复制与 fsync；失败保留 INCOMPLETE，成功 STAGED。
- 保留已验证 snapshot 和钉住的 tar；所有撤销/队列写入只发生于新的 working 副本。每次 fence 再核对来源和 snapshot。配置重建为全部入口/投递/private关闭、无 bootstrap/login/targets/projects；不从原配置恢复旧服务启动能力。
- 核对三个必需身份/队列库及实际可选 conversation、mapping、audit。未知库/表、未来 org version、view/非预期 trigger、坏 backup 状态与坏 conversation final/ambiguous 拒绝；当前 private append-only 触发器精确识别。
- 直接离线 SQL 撤销全部 API/bootstrap、会话和设备，不依赖先构造企业 AuthService 或重新加载旧 vault bootstrap。两队列保留事件、正文和成功回执，隔离所有可派发/未完成条目。未做外部 reconciliation，也不自动重发。
- root 恢复锁和两种 worker 锁互斥。FENCING 状态在跨库写入前刷盘；已提交步骤可同 cutoff 重试。关闭、重新打开所有库并核对完整性/零活动授权/零可派发队列后写 VERIFIED；复验先撤下旧 VERIFIED。复制尚未完成不覆盖重试，改用新候选。
- CLI 只输出元数据回执，错误不泄露 SQL/正文/配置。没有 keyring、HTTP、真实 transport/worker 或网络隔离系统命令；`live_cutover_allowed=false`。

## 真实执行的验证

[机器回执](/Volumes/AIMATE_WORK/CI/osvox/controller/backup-safe-recovery-20261013/local-verification.json)绑定上述源码 SHA 和四个代码/测试文件内容 hash，记录2026-10-13T03:46:31Z。三个检查 exit0：

- 13 个备份/恢复/告警/投递受影响测试文件：**275 passed in 9.05s**。
- 新的 stage/offline/verifier 专项：**35 passed**（包含既有 verifier 14项），另有现有 runtime rehearsal 覆盖真实 access/refresh/bootstrap 生命周期语义。
- 新代码、CLI及测试 Ruff 通过；`git diff --check`通过。

新增测试使用真实合成 SQLite 和产品 store schema；覆盖权限/hash/inventory/篡改、来源换名后仍读取钉住副本、合法 private journal、恶意 trigger/view等 schema 门槛中的 trigger/未知表/缺表/坏状态、配置开启/额外工作库/持锁拒绝、socket 禁用下 fence、重新打开产品队列后无发送。真实子进程在 identity commit 后 `os._exit(73)`，磁盘状态保留 FENCING，下一进程完成剩余撤销并 VERIFIED。CLI 子进程 stage/fence 通过，非法 cutoff 返回非零且无敏感输出。

边界：这是进程终止与持久重开证据，不冒充断电硬件/文件系统故障测试。没有全平台重复编译或联网装依赖；新增 GitHub Actions **0**，未推送/PR/tag/dispatch/rerun，生产数据库/服务均未改动。

## 仍待操作员的验收

CORE-OPS-RESTORE 仍 RUNNING；代码闭环与合成测试完成不关闭真实 gate。Windows 原生与真实异地恢复均 NOT_RUN。

提供脱敏的 manifest `schemaVersion/createdAt/release/databases` 和 `files` 中名称/size/SHA256，以及独立 hash 的来源、所选对象版本、截止点和 RPO/RTO 目标即可。不要提供实际 SQLite、正文、私钥、密码、token或原始 runtime 配置。实际 inventory 超出现支持范围时先扩展审查和测试，不删库绕过。

操作员准备独立异地设备/加密磁盘、断开恢复 VM 网络的宿主侧证据、异地解密材料、候选代码及离线依赖缓存。按照手册保存 stage/fence 两次退出和脱敏回执、真实外部投递核对、RPO/RTO、独立 observer 故障/恢复事件；新身份和秘密发行、网络准入与正式上线另行验收。旧 Windows bundle保持02c99b6，其原生验收代码未在本轮改变；它不包含新离线恢复命令。

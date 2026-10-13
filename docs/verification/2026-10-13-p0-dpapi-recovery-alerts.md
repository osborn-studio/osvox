# P0 本地交付：DPAPI、加密队列、恢复隔离、告警

日期：2026-10-13（Asia/Shanghai）。分支 `codex/core-backlog-reconciliation`，代码提交：`c77e006`、`296a228`、`3632fe1`、`387d5a9`、`c7a7e44`、`4aeedef`。未推送、合并、发布或部署；新增 GitHub Actions 运行0。

## Windows 密钥与队列

- `context_keys/dpapi.rs` 通过 CryptProtectData/CryptUnprotectData，只有 `CRYPTPROTECT_UI_FORBIDDEN`，没有 machine scope、交互提示或fake回退。封装绑定版本、role/key-id上下文hash和密钥内容摘要；OS返回成功仍要验证封装。OS解密输出复制后zeroize并LocalFree。API源码/旗标已对微软官方文档及锁定windows-sys 0.61.2核对。
- Rust-only登录发布可携带真正的team Journal；private store使用同一key set和独立RecordKind/owner AAD，并保存不可覆盖key-id绑定。启动拒绝链接/reparse、超大keyfile和混用private key；重复打开由team锁拒绝。
- 使用新的 `Journal::open_preserving`：失钥、坏身份或孤儿db不触发旧的自动归档/新key路径，原始字节保留，启动失败。旧显式恢复API保持原有行为。
- 只在Windows且明确设置 `VOX_AGENT_CONTEXT_DPAPI_PILOT=1` 时，在阻塞线程上准备journal。默认关闭，非Windows不启用；未取得原生证据前不作生产激活。新key首次创建中断留下孤儿目录时会保守拒绝后续启动，需操作员核对，不自动删除/换key。
- 登录取消/账号切换仍经过原ticket/generation检查；没有新增可从WebView设置key/path/identity的命令。

### 已运行验证

- Rust完整 `cargo test --locked --offline --tests`：**357 passed、0 failed**（macOS）；涵盖保存/重启同key、不同owner读取拒绝、原文不落明文、损坏与失钥不替换、foreign private store拒绝及旧journal恢复/配额/回滚。
- `cargo clippy --locked --offline --lib --tests -- -D warnings`、fmt、diff通过。
- 对**真实dpapi.rs及其Windows unit tests**，独立小crate在本机执行 `cargo check --target x86_64-pc-windows-msvc --offline --tests` 通过。这是Windows分支编译证据，不是整个Tauri Windows构建，更不是执行了DPAPI。
- 桌面JS **169 passed**；没有改UI/ACL/endpoint生产配置。
- 新增 `tests/dpapi_native.rs` 的当前用户二进程密钥与加密record重开用例，只在Windows运行；本次NOT_RUN。跨用户拒绝、Windows Credential Manager锚点、NTFS中断/标准用户/安装版同样NOT_RUN。

### Windows操作员下一步

需要具名x64 Windows设备、Rust MSVC/Visual Studio C++工具和WebView2。先取得上述本地候选源；不要对正式用户数据目录试验。纯native fixture不需要登录飞书或打开pilot：

```powershell
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --lib context_keys::dpapi::tests::real_dpapi_roundtrip_wrong_entropy_and_tamper
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked --test dpapi_native
```

记录源SHA、OS/build、操作员、退出码；终端不输出key/token。二进程用例只创建并清理自己的synthetic临时数据。第二Windows用户读取相同synthetic DPAPI fixture的拒绝、OS凭据锚点及安装候选的原生恢复仍需单独具名runbook/证据，不以wrong entropy替代cross-user。接入真实pilot应先完成源审查、完整Windows构建与这些门槛，使用独立VOXAGENT_DATA_DIR；不要在既有库内开关试验。

官方依据：[CryptProtectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)、[CryptUnprotectData](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptunprotectdata)。

## 隔离恢复

`engine/backup_restore_fence.py` 是**显式离线函数**，不是HTTP管理接口、自动恢复器或部署命令。调用前要求backup与conversation禁用、login/org/backup/conversation同一恢复root；先获得两种worker文件锁。无效cutoff、混用原库/恢复库或在途worker在任何撤销前拒绝。

对隔离恢复副本撤销全部login access/refresh用户与全部API/bootstrap credential；将所有backup pending/sending/unknown置blocked（保留event、first_attempt、正文），将未完成conversation置final unknown/ambiguous。包括快照截止点后可能已外部送达的记录，不能按“很新”重发。已确认终态不改。不发送、不重新排队、不重建event、不启动worker。

新增实际TestClient lifespan演练复制org、login、backup、conversation库：旧凭据在恢复初期确实有效；fence后无效；重新启动恢复runtime旧凭据仍无效、两队列均不可领取；源库的凭据/队列仍保持原状态。新凭据由测试显式发给恢复admin，启动不会重新读取旧bootstrap secret。实际生产必须在外部vault撤销/替换旧bootstrap及Feishu应用秘密，重新授权、对账外部回执后才能考虑启用。

**不是多库原子事务**：异常时保持ingress/worker禁用，修复并重跑fence，最后才发新的凭据。没有新的生产重排入口；不把函数返回的`ingress_allowed:false`当防火墙配置。私密COS下载/解密、异地密钥保管、真实RPO/RTO与恢复后的公网/租户资格仍待操作员。R02不因此标LIVE_VERIFIED。

## 告警与独立观察者

`engine/backup_alerts.py` + `scripts/observe_backup_alerts.py`只消费status schema1元数据，固定check名称；过期120秒、缺项、重复项/坏报告均不能视为healthy。HTTPS持续异常300秒才排告警，其余attention/unknown立即排队；跨重启去重，恢复排单独事件。

- 事件只含id/name/kind/created，不保留report正文、音频、token、接收器异常文本。
- receiver必须确认True才ack；失败/异常60秒后重试同一id。崩溃在送达与ack之间可能重复，接收器须按观察者实例+event ID去重，不称exactly-once。指定**一个**delivery owner，多个独立sender未被此版协调。
- 最多256条未ack；满额拒绝、不丢旧incident。只清理已ack且不属于最近1024条的元数据记录。SQLite同步FULL，重启仍保留待送事件。
- CLI打印是预览，不是ack；`receiver_configured:false`。本轮真实CLI synthetic smoke：pending空、没有网络调用。部署应在服务主机之外，每次取得新status；服务机本地报告/cron本身不算独立告警。当前尚未安装observer定时器/配置接收通道。

```bash
python scripts/observe_backup_alerts.py --report /private/observer/latest-status.json --state /private/observer/alerts.sqlite
```

### 恢复/告警验证

关联Python回归 **164 passed**：恢复rehearsal、告警outbox、runtime、team status、delivery recovery、conversation sending repairs。修复后另跑mixed-root/worker/cutoff定向用例通过；Ruff通过。初期fixture Host与副本权限不符合实际边界的失败已修正，不计PASS。未访问真实数据库、真实群、COS或接收器。

## 当前状态与证据

证据目录 `/Volumes/AIMATE_WORK/CI/osvox/controller/p0-20261013`：`rust-tests.log`、`python-tests.log`、`js-tests.log`、独立Windows编译crate、synthetic observer fixture。所有PASS仅适用这批局部代码与声明的host层级；旧Claude审计不覆盖新代码，本次不伪称独立模型或人工批准。

任务板 `card_dda68a6b` / `card_d4262c88` 保持running并注明实现与验收边界；P0整体尚未关闭。Windows设备与告警接收方式已向用户询问，等待其条件；不要求发送密码或私钥。source review/merge、Windows原生、异地恢复与真实通知接收仍待。本轮无安装版变动、生产数据撤销、服务重启、任何外部通知或新增Actions。

最终exact-source Loop：`task_9a2cfbcc` / `run_5ed6bd70-8c81-4e64-a202-c2a6957707c7`，执行与验证exit0；读取STATE确认完成。`receipt.json`绑定`8f42009`的源码与三个测试日志hash，Loop另实际执行Windows dpapi branch compile，不冒充又跑357/164/169次测试或独立模型审查。evidence workspace不含Git；verifier显式回到源码checkout核验Git对象，未修改AGENTS/CLAUDE。

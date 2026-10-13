# 异地隔离恢复：准备与分阶段操作

2026-10-13（Asia/Shanghai）。异地要求不依赖原服务主机/原磁盘及其现存keyring；Studio/Mini同屋验证可算第二设备，不能冒充异地灾难证明。

## 准备

- 一台独立Linux/macOS恢复机或隔离VM，操作员和开始时间；加密磁盘、足够空间。查看backup声明大小后预留下载、解密和验证副本容量，不能只留加密文件大小。
- 从COS控制台或既有授权工具取得一个明确版本的`.tar.gpg`备份；备份时间、object版本、独立保存的SHA256与数据库清单。不要仅信同一文件旁临时生成的hash。
- 从**异地保管位置**恢复GPG解密能力（线下加密材料/硬件钥匙）；密码仅本机输入，不复制进仓库/发给我。没有这项先记录BLOCKED，不能以原服务器仍能解密替代。
- 对应候选代码、Python项目依赖及GPG；断网前备好依赖缓存。恢复机禁止访问真实飞书/COS/公网写入口；生产nginx、worker、timer、数据目录均不改动。
- 记录RPO目标、恢复截止点和独立外部投递回执。最近上传成功/SQLite完整性不证明截止点后的消息没发过。

## 阶段1：真实备份存储验证（不启动服务）

在新独立目录，Linux/macOS终端：

```bash
umask 077
DrillRoot="$(mktemp -d /absolute/encrypted/vox-offsite-drill.XXXXXX)"
EncryptedArchive='/absolute/private/path/selected-backup.tar.gpg'
# Linux用sha256sum；macOS用下一行。
shasum -a 256 "$EncryptedArchive"
gpg --output "$DrillRoot/snapshot.tar" --decrypt "$EncryptedArchive"
python deploy/feishu-team/verify-restore.py --tar "$DrillRoot/snapshot.tar" --staging "$DrillRoot"
```

这些路径必须位于加密磁盘。先比对独立hash，再解密；每一步非零立即停止。没有`--passphrase`参数，GPG在本机提示。依据[GnuPG命令文档](https://www.gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html)。

验证器拒绝路径逃逸、非普通成员、重复、过大、缺库/manifest不匹配与数据库完整性错误；默认拒绝legacy manifest。用`--expected-database`逐个指定从独立清单确认的相对名称可进一步钉住inventory。它只在私有临时目录验证，退出后清理内部副本，**不会留下可直接上线的runtime**。不要改用无校验的`tar extractall`、覆盖生产库或跳过manifest来“让演练通过”。

记录：下载/解密/完整性检查结束时间、备份声明时间、hash、库数量/清单及退出码。这个耗时是T_verify，不是完整RTO。

## 阶段2：隔离运行时与身份/投递边界

先在同一候选的独立合成数据下运行：

```bash
python -m pytest tests/test_backup_recovery_rehearsal.py -q
```

测试会创建自己的synthetic临时库，使用TestClient及替身identity/transport，不读取你的真实备份。验证真实runtime生命周期、四类数据库副本、旧login/refresh/API/bootstrap撤销、两队列禁止重放、混用源/恢复库拒绝、在途worker拒绝及再次重启不复活旧凭据。

这只能关闭代码/合成边界。**对真实解密备份的下一阶段不能直接套这个pytest或fence进生产**：需先基于阶段1的确切inventory/hash冻结一个独立恢复候选，核对全部身份库、审计、private/mapping等实际存在的库与schema；安全stage在全新root，保持ingress及两种投递均禁用。当前存储验证器会清理副本，没有自动stage/live cutover命令。把阶段1脱敏inventory交回后再准备这一具体候选，避免盲目解包或遗漏新库。

在该候选内，显式调用`fence_restored_runtime`要求：login/org/backup/conversation同一恢复root；存在conversation outbox就必须提供它；获取两个worker锁；先撤销所有恢复会话/设备/API/bootstrap，再隔离pending/sending/unknown和未完conversation。缺失discovery identity的残留会话也撤销。异常时保持禁用，修复并重跑；多库操作不是原子事务。

最后才通过保护的secret store发行新的admin凭据、撤销/替换旧bootstrap及应用秘密。不能继续拿旧bootstrap vault条目启动空credential库，否则可能重新创建旧授权。任何cutoff后的潜在投递都要与外部真实回执核对；未确认记录保留隔离，不生成新event或自动重发。实际恢复再次启动必须无旧凭据/旧会话复活、无真实网络/消息发送。

## 阶段3：本地告警事件与独立观察

你的当前选择是**仅本地事件**，没有邮件/webhook。在服务主机之外的observer，定期取得只含元数据的`status.py`新报告（新报告不超过120秒；获取失败也继续运行observer，过期会排telemetry告警）：

```bash
umask 077
python scripts/observe_backup_alerts.py \
  --report /absolute/private/observer/latest-status.json \
  --state /absolute/private/observer/alerts.sqlite \
  --events-jsonl /absolute/private/observer/events.jsonl
```

选择一个固定日志路径，不把不同观察者数据库共用。JSONL记录不含正文/secret；文件及父目录刷盘后ack。中断尾行保留、下一条换行重试；读取时忽略并记录坏尾行、按observer实例+event-id去重。上限8MiB，满额保持待送，操作员明确归档/换新日志；不要自动删未ack事件。HTTPS持续失败300秒，其他attention/unknown立即产生事件；完整outbox256未ack拒绝新写。

只有observer定时运行、报告传递、服务关停/断联注入、恢复事件和本地文件读回均验证后，才有独立告警证据。此轮只验证CLI/本地持久输出，不自动部署或改生产timer。以后连接通知通道需要单独授权。

## 合格记录

记录地点/设备/操作员/源SHA/backup版本与时间/hash/解密材料异地取得结果、阶段1退出与T_verify、真实隔离候选的身份撤销/再次重启/零外发/外部回执核对证据、observer故障与恢复事件。RPO=演练截止点与最后可验证恢复数据点之差；完整RTO包含安全运行时和身份/投递隔离完成，不能仅用解密秒数。不要回传数据库、私钥、正文或token。原生产服务继续运行；完整GO仍需审查，失败结果保留为FAIL/BLOCKED。

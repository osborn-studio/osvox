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

## 阶段2：安全暂存、完整离线隔离与重新打开验收

候选代码现在提供 `scripts/restore_backup_offline.py`，仅本地实现，尚未合并 main。恢复机须取得包含该文件的候选；旧 Windows bundle `02c99b6` 不包含它。先断开恢复 VM 的网卡/移除网络设备，并在宿主侧确认；不要只依赖应用布尔开关。备份、暂存与工作副本须在加密磁盘，空间至少覆盖解密 tar、内部 tar、完整 snapshot 和 working 副本。目录权限不是网络防火墙，也不能对抗相同 UID 的恶意进程；恢复专用账户不可同时运行其他服务或编辑候选文件。

以下命令在项目根执行。`DrillRoot`沿用阶段1；目标必须全新。`PlainArchiveSHA256`必须来自独立可信明文清单；若只有独立加密文件 hash，先验证加密文件 hash、成功 GPG 解密，再记录该解密输出的 hash 及信任链。不要把未经来源验证的任意 tar 自算 hash 当独立证明。

```bash
umask 077
Candidate="$DrillRoot/candidate-01"
PlainArchiveSHA256='<64位小写SHA256，替换占位符>'
# 必须按实际独立备份清单调整下面所有 --expected-database；示例不是默认清单。
python scripts/restore_backup_offline.py stage \
  --tar "$DrillRoot/snapshot.tar" --destination "$Candidate" \
  --sha256 "$PlainArchiveSHA256" \
  --expected-database snapshot/identity/org.db \
  --expected-database snapshot/feishu-login.sqlite \
  --expected-database snapshot/input-backup.sqlite \
  --expected-database snapshot/conversation-outbox.sqlite \
  --expected-database snapshot/conversation-mappings.sqlite \
  --expected-database snapshot/identity-audit.sqlite
```

明文 tar 和目标父目录必须为当前操作员所有、无组/其他权限；所有恢复路径无符号链接。不符合时停止，不自动扩大访问权限。stage 固定单一文件描述符复制 tar，限512MiB/128成员，核验 SHA256、schemaVersion=2、逐文件 manifest、独立数据库清单和 SQLite 完整性。不会覆盖目标、解包特殊文件或读取 keyring。成功必须退出0且输出 `state=STAGED`。`snapshot/`保留已验证内容，`archive.tar`保留钉住的来源；未完成候选保留为 `INCOMPLETE`，不可当 runtime 使用，重试用新候选目录。不要覆盖失败证据或原备份。

记录演练截止点为 UTC Unix 秒；它是审计边界，不是“截止前可以重放”的许可。下面数字必须由你确认，不能直接沿用示例：

```bash
RecoveryCutoff='<UTC Unix秒，替换占位符>'
python scripts/restore_backup_offline.py fence \
  --candidate "$Candidate" --cutoff "$RecoveryCutoff"
# 再执行同一命令，确认持久隔离和重新打开后的验证。
python scripts/restore_backup_offline.py fence \
  --candidate "$Candidate" --cutoff "$RecoveryCutoff"
```

fence 只在新的 `working/`副本写入，不启动 HTTP 服务、bootstrap、keyring、transport 或 worker。它再次验证来源与 snapshot 内容；生成新的配置，固定 ingress/backup/conversation/private 功能关闭，去掉 bootstrap、登录入口、目标和项目配置。全库 schema 预检后撤销 **全部** org API/bootstrap 凭据、会话和设备 refresh 授权（包括 orphan 会话），将 backup pending/sending/unknown 改 blocked，未完成 conversation 改 final unknown/ambiguous 并标 `RESTORE_RECONCILIATION_REQUIRED`。正文、event id、delivery uuid、已完成回执以及私有日志不自动清除或重写。

当前支持的清单是 `identity/org.db`、`feishu-login.sqlite`、`input-backup.sqlite`，以及可选的 conversation outbox、mappings、identity audit；前三库必需。未知库/表、未来 identity schema、非预期 trigger/view、坏 queue 状态一律拒绝，不遗漏处理后宣称成功。当前四个私有 journal 防修改 trigger 可识别并保留。遇到实际额外库/schema，请提交脱敏清单供代码审查，而不是删库或改名绕过检查。

通过 `recovery.json` 的 durable 状态判断：`FENCING` 不是成功；多库提交不原子，隔离保持关闭，使用**相同 cutoff**重跑，已提交的撤销幂等。复制尚未完成、坏来源或坏 schema 时改用新候选；不能盲目复制覆盖部分 working。进程退出后会释放 flock；若另一个恢复进程/worker仍持锁则拒绝。每库关闭、重新打开并执行完整性和零活动授权/零可派发队列检查后，才写 `VERIFIED`；复验失败会撤下旧 VERIFIED 标记。CLI 错误不打印底层 SQL 行、正文或配置。

保存两次命令的退出码、脱敏 JSON 回执及开始/完成时间。`VERIFIED` 只证明该离线候选的存储/授权隔离；`live_cutover_allowed=false`始终保留。真实 VM 网络隔离、异地密钥取得、RPO/RTO和外部回执核对仍需操作员证据，不由此命令补盖 PASS。

本地合成复现（不使用你的真实备份）：

```bash
python -m pytest tests/test_backup_safe_staging.py tests/test_backup_offline_recovery.py \
  tests/test_backup_restore_verifier.py tests/test_backup_recovery_rehearsal.py -q
```

它覆盖原件保存、SHA/清单/权限/篡改拒绝、两队列无重放、零 socket、schema 拒绝、持锁拒绝、真实子进程在身份提交后退出及重试。现有 runtime rehearsal 补足 access/refresh/bootstrap 和服务生命周期语义。测试通过不能代替异地真备份验收。

恢复服务上线仍是后续独立操作：通过保护的 secret store 发行新 admin 凭据，替换/撤销旧 bootstrap 与飞书应用秘密；不能用旧 vault bootstrap 重建旧授权。对任何截止后可能发送的记录逐项核对独立真实回执；未确认记录保持隔离，不生成新 event 或自动重发。审核新秘密、网络准入与待投递 reconciliation 后再安排上线，不直接运行 snapshot 内的原配置。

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

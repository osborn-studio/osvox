# Vox Agent 核心开发对账与执行顺序

日期：2026-10-13（Asia/Shanghai）。main 冻结点：`f2ddb2b1cd20607808efc676755c6f341804ebfa`（PR #97）。本次对账不是全产品完成或发布验收声明。

## 对账结论

- 当前主工作目录还在 `9ade419`，不能用它的版本/旧 STATE 判断最新产品。最新 main 的桌面目标版本是 **4.2.9**；GitHub 最新发布是 **macOS 4.2.8.1 预发布**，两者不能合并称“正式已发布4.2.9”。
- `STATE.md` 的 local-noop 没有配置执行器/验证器，不是开发完成证据。
- Windows 冻结 overlay 的实际 JSON 是 **86 行**，而旧方案正文仍写79。找到 **53 行**有历史 local_verified/PASS 且来源提交已进入 main；这些只证明对应历史增量，不给当前整个功能、原生设备或发布补发 PASS。另有 `T22-ui` 的增量证据，不重复算成目录任务。不能用86减53得出“33项尚待开发”。
- `T03c` 的本地 PASS 实际是记录授权版本 GAP，并未实现实时权限版本；`T40b` 的本地支持/静态浏览器结果不代表 Windows Narrator/DPI 的原生验收。DPAPI 只有枚举/trait/fake，没有生产 provider。
- macOS Context 36行目录里的 NOT_STARTED/IN_PROGRESS 包含已经合并的大量局部实现，不能按旧标题重新实现；真实残余见下表和对应 verification 文档。保留原目录/历史审计，不覆盖冻结输入。
- 旧36行目录的S00仍写BLOCKED，但最新已合并依赖和安全门禁已变化：PR #97的[既有Verify运行38288619856](https://github.com/osborn-studio/osvox/actions/runs/38288619856)中root/mobile的高危npm审计步骤均success。旧16-high记录是历史，不能继续当当前源码CI阻塞；本次未重跑。源码门禁PASS仍不替代移动端原生构建、签名信任及真机验收。
- 无开放 GitHub PR/Issue不等于无待办。旧任务板的 WIN-3/WIN-4 DONE仅是原基础里程碑，新版本的缺口另建CORE卡；旧4.1、TFI、REL设备卡不因有新版预发布自动关闭。
- 另一工作目录 `vox-agents-windows-v428-l0b1` 在 `81835cd` 有未提交的会话IPC/desk/timeline/composer接线；这些不是main代码，也不是“未做过”，列为**待集成**，保持原样。

机器对账明细：[Windows目录与历史来源](2026-10-13-core-backlog-reconciliation.json)。[已更新任务板卡片](2026-10-13-core-board-cards.json)。当前总控：`card_a96678cf`。

## 真正剩余的核心开发

优先级按数据安全与可用闭环排序。`待开发`也包括已做核心、尚未接入产品的增量；`待集成`不授权覆盖其他会话的dirty文件。此表没有把人工门槛混进开发完成状态。

| 优先级 | 工作 | main 已有部分 | 真正残余 / 退出条件 | 当前动作与卡片 |
|---|---|---|---|---|
| P0 | Windows 原生密钥与加密队列 | T07a KeyProvider、fake、加密journal、私人mutation核心，真实keyring features已启用 | T07b实现 current-user DPAPI；接入team/private journal；失钥/坏密文隔离，不能自动换key；生命周期与跨用户拒绝测试。然后才到原生设备门槛 | 待开发，`card_dda68a6b`；不允许用fake激活生产 |
| P0 | 灾备完整恢复与告警 | 一致快照、COS上传/readback、4库隔离完整性、synthetic无重放、只读status工具 | R02完整隔离runtime/全部身份库重启，org API/bootstrap撤销、恢复截止点与截止后外部回执核对；R03告警与保留策略，自动任务真实证据。异地密钥/RPO/RTO另需操作员 | 待开发/运维验证，`card_d4262c88`；不实验性恢复生产库，不发真实消息 |
| P1 | Windows 身份恢复、续期与旧scope | 登录loopback、logout、会话发现、generation fencing | `/me`重启确认、刷新凭据续期、同账户旧scope关联与明确迁移；过期/换账号/撤销不冒充可用、不重发未知结果 | 待开发，`card_bae6a803` |
| P1 | 会话产品接线 | T25真实fixture验证的history/text/receipt核心，T27 voice-draft页模块 | preserved dirty IPC/UI增量需独立diff审查、测试、提交、合入；文本outbox仍是内存，持久化依赖DPAPI。不重复已有未提交代码 | 待集成，`card_c0ce7175` |
| P1 | macOS模型与可信更新 | 固定manifest、校验缓存、离线导入、完整文件复用、下载/取消/进度、split-media/common-App工具 | U06真实后台URLSession重新连接/部分文件续传/206/416/ETag与系统终止恢复；U07完整可信helper来源与许可、runtime/media制品；U08-U11可信更新接线；U12-U14差分/完整包回退/feed与灾难恢复 | 待开发，`card_86c4b1b9`；Developer ID/公证另列，不能复用旧feed假装可信更新 |
| P1 | 私人数据/周报恢复运维 | 加密草稿与请求、scope/epoch、显式归档、opaque导出、只读认证恢复、周报覆盖与copy核对 | 错key/损坏/孤儿与旧代恢复、可解释留存/回收、端到端恢复消费者及发布边界；每项以现有verification剩余限制为准，禁止自动删原文或重放请求 | 待开发，`card_7ee6c8a8` |
| P1 | Windows完整功能对齐 | 引擎握手、基本音频/热键/HUD/注入、旧history/modes/sync、provider契约、model缓存、updater manifest校验库 | T01全量当前Mac基线映射；T30合格ASR runtime打包；T33翻译/润色/模式词典对齐；T34-T38完成新版本的平台行为与入口映射；T42b真正updater集成/回退。已存在功能只补缺口。抗混叠resampler仍需设计与频谱测试 | 待开发/盘点，`card_0e9a0526` |
| P0 已修 | 原生录音内存预算 | 旧代码只限一小时；高采样率多声道可累计大量f32数据 | 本次增加64MiB原始样本预算、checked几何计算、受限reservation与停止追加；超限不返回截断ASR输入。119 Rust库测试+Clippy通过 | 本地完成、待review/merge，`card_c44ff49a`；不声明自动关闭设备或全进程内存64MiB |
| P0 已修 | Windows npm构建可移植性 | 旧dev/build依赖POSIX `PATH="$HOME/..."` | 改为npm本地tauri可执行文件；CLI fixture验证命令/额外参数；169 JS测试通过 | 本地完成、待review/merge，`card_45c79ee6`；真实Windows安装与构建另验 |

依据：`docs/releases/4.2.9-GAP.md`、`docs/verification/windows-t01c-context-baseline.md`、`windows-provider-contract.md`、`context-project-task-acceptance.md`、`private-snapshot-export/qualification.md`、`docs/plans/2026-10-04-backup-recovery-execution.md`与两个冻结目录。所有来源均在上述main，不将其他未合入候选的局部结果算进main。

## 待你操作或提供条件的验收

这些项目不代表“只差操作，代码已全完成”。有开发依赖的先完成上一表，再交付可执行runbook和精确候选；届时再要求你操作，不现在堆积密码/证书请求。

| 项目 | 需要的条件 / 操作 | 开发依赖 |
|---|---|---|
| Windows原生验收 | 具名Windows x64设备/操作员；跨进程Credential Manager、DPAPI跨用户拒绝；标准用户首装/升级/卸载/回退；实际麦克风、热键、HUD、注入、ASR样本 | DPAPI接入、候选冻结与打包；ARM64仿真/CI不能代替x64硬件 |
| Windows签名发布 | 签名身份/签名服务（只给身份，不发私钥）、精确候选签名链与下载后安装回读 | 完成相应SKU所有门槛；未签名不称正式版 |
| macOS真实使用验收 | MacBook/第二Mac精确安装版、真实Keychain、麦克风/离线模型、账号续期/撤销、安装回退和具名持续使用证据 | 对应候选与既有runbook；现有预发布不自动满足历史五日门槛 |
| 团队/云端闭环 | 第二成员及允许的测试群/服务范围；显式授权合成消息发送、回执核对；异地恢复材料保管及独立通知目的地 | 恢复/告警实现、scope契约与真实发布候选；不自动对真实群做测试 |
| iOS TestFlight | Apple Team/签名与App Store Connect权限、processed精确build；具名iPhone/iPad安装、诊断correlation/反馈验收 | TFI具体构建配置/门槛；不是Expo Go或模拟器PASS |
| Android发布 | 具名Android设备/操作员、精确release build与签名/发布通道 | 当前companion发布配置及其安全门槛 |

合并的设备协调卡 `card_7df279f6` 保持blocked；原 `REL-IOS/REL-ANDROID/REL-WIN/TFI-13` 不自动关闭。VoiceOver专项依2026-10-06已记录用户优先级 **DEFERRED**，不是PASS，不重新提升为当前Mac核心开发阻塞；保留基本语义和键盘支持。Windows已公布控件的Narrator/DPI仍是其对应发布门槛。

## 后续产品范围（不混入当前桌面收尾）

| 任务板现有项目 | 当前实际状态 | 排序 |
|---|---|---|
| P3.4学习记忆 / P3.5订阅计费 | 待开发，受beta价值/留存与授权门槛约束 | 当前核心闭环和内部/外部pilot之后 |
| P4.2 OIDC/SCIM、P4.3计费/设备、P4.4私有部署 | 待开发；已合并ORG基础不代表Enterprise产品完成 | 私有pilot与部署范围明确后 |
| ORG-4、TFE/GROW | 试点/验收及前置条件尚未满足 | 保持blocked，勿记成“纯代码没做” |
| P5硬件 | 协议/原型/制造与试点仍triage | 独立产品范围，不作为4.2.9桌面完成分母 |

## 执行与成本约束

1. 本轮先完成对账与两个可复现本地缺陷。下一批先DPAPI源码/生命周期与接入、灾备的隔离验证，再身份恢复；并行会话的dirty工作只审查集成，不覆盖。恢复、模型和私人存储按独立小闭环推进。
2. 用本机依赖缓存、合成fixture与最窄受影响检查；必要的同一受影响Rust/JS完整检查各一次。此次 **没有push、PR、tag、workflow dispatch或job rerun**，新增Actions运行数0。
3. 后续开PR/冻结候选前读取最新已计费用量及在途预留；沿用既定预算和Windows $185熔断约定，不提高额度，不沿用旧费用读数作为余额证明。无法对账时继续本地工作。
4. 多次修复先在本地收敛，同一小批次一个review/PR；不以skip安全检查、取消整个Verify或关闭required checks省钱。正式main Swift走Studio优先/Mini备用；PR Swift仍按既定hosted策略，不擅自改信任边界。
5. Linux checkout网络失败与wiki服务问题另作运维记录，不把Swift成功说成整套main CI全绿；不为该对账盲目重复全平台CI。
6. 每批保存源SHA、确实运行的命令与exit、剩余native/发布门槛；历史审计只适用原冻结源，不给新代码补盖章。

## 本轮交付证据

- 分支 `codex/core-backlog-reconciliation`，源修复提交 `578d227`（录音）与 `e4cc8cd`（跨平台npm）。仅本地提交，未合并、未发布。
- Rust库119项、JS169项、Clippy和diff检查通过；原生Windows/安装/真实麦克风NOT_RUN。复用本机编译缓存，未做全平台构建。
- 验证回执 `/Volumes/AIMATE_WORK/CI/osvox/controller/core-reconciliation-20261013/local-verification.json` 绑定确切已提交源码哈希。Loop `task_54c2ced0` 的执行/验证均exit0，已读取STATE；Loop核对源码与已经运行的测试回执，不冒充再跑一次测试。
- Loop doctor把项目已接受的AGENTS/CLAUDE权限来源例外误报为镜像错误；按CLAUDE要求保留指令文件，未改它们来消除误报。
- 本轮无需你立即输入密码或操作设备；设备/签名门槛留在专属blocked卡，开发部分继续按上表排序。

## P0后续交付（同日）

DPAPI源码与受控team/private接入、离线恢复fence和metadata告警outbox/CLI已本地交付，见[完整验证与操作边界](../verification/2026-10-13-p0-dpapi-recovery-alerts.md)。Rust357/Python164/JS169通过；DPAPI Windows分支交叉编译通过。默认pilot未开启；native/异地恢复/通知接收未通过，P0卡不标完成。新增Actions0，未部署/推送/合并。

用户选择仅本地告警。进一步补齐durable JSONL输出、恢复outbox必选/orphan session撤销与Windows两用户fixture，166关联Python通过，详见[无真机后续](../verification/2026-10-13-p0-local-events-followup.md)。Windows与异地操作手册已准备；安全stage与完整离线恢复后续已实现，见[安全暂存验收](../verification/2026-10-13-backup-safe-recovery.md)；真实备份独立清单、异地网络/密钥/RPO/RTO与上线验收仍待操作员材料，不以合成验证替代。

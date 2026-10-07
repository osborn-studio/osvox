# Vox Agent 更新机制实施方案（Opus 挑战后修订）

配套：[技术设计](2026-10-01-component-updates-design.md)。基线 `3e52a7f`。全部任务为**待实施**；新增文件/脚本名称是计划交付物，不代表已存在。第一版不做外置可执行组件更新、不做在线组件目录、不做Lua热加载。

## 1. 发布切片和依赖

| 切片 | 交付结果 | 门槛 |
|---|---|---|
| R0 发布保护和可行性 | 旧更新入口不误删模型；签名/桥接证据明确 | T00–T02 |
| R1 模型只装一次 | 外置模型、无网导入、同字节小App/离线介质 | T03–T08；可单独人工发布 |
| R2 小App后台更新 | 可信Sparkle完整小包、退出安装、状态保留 | T09–T11；Developer ID与公证必须通过 |
| R3 二进制差分 | 最近两版delta，小包回退、模型0下载 | T12–T14；产物实测 |

依赖：T00立即做；T01→T02；T01→T03→T04→T05；T03/T04→T06；T02/T04/T05/T06→T07→T08；T02/T08a/T08b→T09→T10→T11；T07/T09→T12→T13→T14。

面向生产将R1+R2合成一次可信人工桥接。签名未就绪时R1仅用于明确的内部测试，不单独向生产用户发布新的ad-hoc包；每次ad-hoc构建的身份提示可能不同，不能承诺仅一次。R3差分须在R2稳定运行一版后启用。

## 2. 可执行任务

### T00 — 阻止 legacy manifest 意外重新上线（S）

文件：`scripts/build_voxagent_dmg.sh`、`.github/workflows/release-dmg.yml`、新增 `tests/test_legacy_update_publication.py`、更新发布说明。

- [ ] 默认不产出供旧客户端使用的`voxagent-updates.json`；移除workflow对该文件必有的依赖；如确需开发兼容，仅显式内部选项开启，发布任务仍拒绝该资产。
- [ ] 检查真实latest与预发布资产；当前4.2.3没有该manifest，不误报已导致数据丢失。当前stable旧资产是否仍有manifest需只读盘点后决定精确处理，禁止批量删除release。
- [ ] 4.2.3 VM点检查更新不会获得新的破坏性小包；旧版缺feed的实际提示仅记录，不以无法修改的旧文案作验收条件；桥接说明使用下载页/团队管理员提供的指引，不在此设计任务自动发消息。

验证：构建/发布脚本测试；release资产断言；隔离VM人工操作，不接触真实员工记录。此任务不修补已经安装的旧二进制；用发布源控制阻止危险路径再次触发。

### T01 — 基线、可信旧模型清单与fixture（M）

文件：新增 `scripts/inspect_update_installation.py`、`scripts/build_legacy_model_manifest.py`、两组测试、`docs/verification/update-baseline.md`。

- [ ] 覆盖onefile、server-dist、纯云、外置模型、只读DMG、多个App副本；只读，不执行未知helper、不读secret。
- [ ] 从已公布hash匹配的旧离线DMG生成逐文件模型清单；无法验证来源的版本列为不支持/待确认，不用开发cache冒充发布证据。
- [ ] 若模型树相同合并canonical digest；任意tokenizer/config变更都失败。记录原包hash、来源、版本、revision和许可证。

验证：真实4.2.3介质和可取得的4.2.1/4.2.2介质；篡改fixture；source哈希不变。canonical清单作为小App资源进入后续签名，并与上游revision逐文件证据交叉核对。R1支持集合须包含导入得到的旧包digest；否则不得声称0下载。4.2.3公开SHA已复核，其他版本仍待盘点。

### T02 — 签名、Sparkle和桥接 spike（拆为三个顺序子任务，每个≤5文件）

**T02a 打包/公证**：`macos/Package.swift`、Package.resolved、Info.plist、试验打包脚本、结果文档。
- [ ] 固定Sparkle候选2.10.0；离开构建机仍能找到framework/rpath。
- [ ] onefile/onedir选择在本spike定案，onefile内嵌dylib打包前签名；engine/helper标准代码位置、PyInstaller/MLX Hardened Runtime、麦克风及相关entitlements实测；按notary日志修问题，不默认移除Library Validation。
- [ ] Developer ID、公证、staple、Gatekeeper带quarantine首启；若无凭据，清楚标记未通过，仍可推进纯模型代码。

**T02b 身份与权限迁移**：隔离测试App/测试钥匙串fixture、验证文档。
- [ ] ad-hoc→Developer ID的Keychain/TCC提示和失败路径有实测；不自动改ACL/TCC，不盲删旧凭据。
- [ ] 麦克风、辅助功能、输入监控引导后可用；连续同身份更新再验证提示。
- [ ] 真实飞书登录不是本spike前提，使用合成账号fixture；需要真实租户验收时单独获得范围授权。

**T02c 桥接入口/user driver**：最小迁移模式与driver试验、结果文档。
- [ ] 迁移分流早于AppState/钥匙串/DB/Sparkle/飞书初始化，只写Components/专属暂存，不写偏好；从DMG启动新App不会错误唤起旧App/争抢helper；App Translocation、LaunchServices多副本行为明确。
- [ ] 若同bundle运行不可靠，选最薄独立迁移前端并复用导入模块；发布前锁定一种入口。
- [ ] Sparkle完整reply路径、退出取消与系统授权提示实测；不直接删除预编译Sparkle的XPC服务来省体积。

门槛：`codesign --verify --deep --strict`用于验证（不是用--deep代替签名）；`spctl --assess`、notarytool日志、实际录音。不能仅以`swift build`表示可上线。

### T03 — 固定模型清单与统一解析（M）

文件：新增 `ModelManifest.swift`、`ASRComponentResolver.swift`；修改 `ModelManager.swift`、`SenseVoiceServerManager.swift`；测试文件。

- [ ] 设置页和启动路径用同一纯函数解析；按App内置digest/model format选择；模型数据加载显式目录、强制离线且禁远程代码/外部cache回退，模型数据来源边界用文件访问fixture验证，系统库和声明的runtime缓存除外。
- [ ] 发布构建只使用包内helper，开发Python回退编译到DEBUG；不选1.7B代替0.6B、不字典序猜snapshot。
- [ ] 缺模型显示导入/下载选项，文字可用，不自动改云服务、不自动下载GB。

验证：旧目录/开发checkout同时存在fixture；模型正确、缺失、篡改、不同revision；保持UI与实际启动判定一致。

### T04 — 只追加模型仓库与导入器（M）

文件：新增 `ModelStore.swift`、`LegacyModelImporter.swift`、对应两组测试、独立harness。

- [ ] 逐文件blob staging→校验hash→不可变blob→本地只读模型投影→原子rename→receipt；跨进程写锁，崩溃可重新校验补receipt；文件清单canonicalization测试向量在设计§8，路径ASCII/NFC与排序固定。
- [ ] 复制而非移动，支持App、外置已知目录、旧DMG；原App和签名不改变，重复导入幂等且无网络。
- [ ] 新缓存为`UpdateCacheV2`，旧`Updates/update.log`触发旧清理也不破坏新partial；空间不足不删来源或活动模型。

验证：复制/rename/receipt各步故障注入，磁盘满、权限、跨卷、两进程导入；真实模型外网禁止测试。receipt不是可信hash替代，首次使用流式校验不阻塞UI。

### T05 — 进程卫生和ASR会话租约（M；必要时再分两个PR）

文件：`SenseVoiceServerManager.swift`、`RecognitionSession.swift`、新增 `ASRSessionLease.swift`、两组并发测试。

- [ ] `stopped/starting(gen)/ready(gen)/stopping`状态机；await之后检查generation，持续消费输出，短探针+整体截止时间。
- [ ] 租约覆盖录音→final→取消清理；热词未使用则不重启，需要重启则等租约归零。跨进程模型flock防使用中被清理。
- [ ] 新PID命名空间；验证PID路径+启动时间，只杀己方进程，旧PID文件不盲杀。

验证：延迟final期间改热词结果完整；start/stop交错1000个确定性时序；伪PID不杀无关进程；崩溃后flock释放；新版多实例各helper相互独立；旧4.2.x并行运行不支持，检测到时阻止新版ASR正常启动并引导退出旧版，迁移模式因不启动helper可共存。

### T06 — 模型按需下载与组件UI（M）

文件：新增 `ModelDownloader.swift`、下载测试、fixture server；修改ASR设置卡和模型安装状态视图。

- [ ] 固定安装实例ID的background URLSession，启动枚举重连task，回调返回前持久搬移临时文件；主动暂停存resumeData，失效重下未完成blob；7天资源期限/60秒候选空闲超时实测。
- [ ] 不使用ZIP：按/downloads/models/blobs/<sha256>逐文件下载、大小/hash后提交；清单路径限制/源链接拒绝/尺寸上限；HTTPS白名单，不关闭ATS。
- [ ] 展示本次下载量、复用量、空间、暂停/恢复；模型变更用户触发；安装无飞书身份依赖。

验证：200/206/416/ETag/redirect fixture；限速超过600秒；普通退出、系统终止、用户force quit分别验证重连/安全重下；hash错误旧模型保留。恢复失败不承诺0重传，已安装未变化模型保证0下载。

### T07 — 打包拆分和桥接流程（M；脚本与GUI可分两PR）

文件：两份DMG脚本；新增打包验证脚本；新App迁移入口（或T02c选定的薄前端）；流程测试。

- [ ] 在线/离线介质含字节一致的.app；helper/engine包内签名，模型在OfflineAssets/app外仓库。
- [ ] 安装指引先导出校验旧模型、再退出替换；绕过指引时提供旧DMG导入，不依赖废纸篓。
- [ ] 新App首启合成识别失败不删模型、不重下；明确身份迁移系统提示。

验证：真实Finder/DMG替换流程而非仅mock；外网禁止；拆包比对完整App树；许可证齐全；无清quarantine或客户端重签名逻辑。

### T08a — R1发布验收与人工清理（S/M）

文件：新增 `scripts/verify_model_reuse.py`、验收文档、模型占用与清理视图/测试。

- [ ] 既有离线Mac、干净Mac、8GB Apple Silicon目标设备（可与前两台重合）记录设备/OS/操作者；中英合成音频通过。
- [ ] 支持的迁移路径模型0网络字节；原App完整、账号/聊天/outbox不删除；授权变化如实记录。
- [ ] 不自动GC；正常App登记Components/refs/<install-id>.json；清理需排他模型锁，未知引用/旧App支持版本默认保留；空间显示真实。首次校验UI显示校验中，不自动切云；8GB设备记录首次录音延迟P95。

结论仅能写“模型复用已上线”，不能写“无重启更新已上线”。

### T08b — R2之前的最小HTTPS feed源（S）

文件：HTTPS静态location配置、原子feed发布脚本、源验证测试/文档。依赖T02签名试验和T07制品。

- [ ] 测试频道已有真实可访问的签名v1/v2完整小包和feed，版本不可变；包先发布，feed最后切换。
- [ ] HEAD/Range/HTTPS、错误feed拒绝、缓存刷新可验证；不等待T13差分流水线才搭更新源。
- [ ] 不调用飞书、不更改生产stable feed；线上自动更新前再完成T13完整运维要求。

### T09 — Sparkle 接管完整小包更新（M）

文件：`AppUpdater.swift`、`UpdateChecker.swift`、新增 `SparkleUpdateDriver.swift`、Info.plist、更新相关测试。

- [ ] 不执行旧Bash替换/客户端重签名/清隔离，不依赖gh；stable/beta独立且迁移有明示。
- [ ] EdDSA、提取前验证、签名feed和失败不超时放行在固定依赖中实测；密钥备份和官方轮换路线明确。
- [ ] 更新只替换小App，模型不触碰；错误签名/频道/OS/架构/build拒绝。

验证：真实签名v1→v2、坏feed、坏包、取消reply；生产门槛依赖T02a/b，不因开发mock通过就打开自动安装。

### T10 — 安全退出与状态恢复（M）

文件：新增 `UpdateCoordinator.swift`；`VoxLogApp.swift`、`RecognitionSession.swift`、`EngineCoordinator.swift`；协调器测试。

- [ ] 排他安装屏障覆盖录音/final/本地未落盘事务/Agent任务，旧8秒同步超时不能越过；退出尝试generation防过期回调。
- [ ] 回复安装批准前停止并有界等待自己helper/engine退出，释放端口/锁；失败取消安装，取消退出后恢复当前服务。用户取消退出保持已准备状态；不自动重放Agent任务；草稿/选中Agent/仓库保存，outbox可积压但已持久化。
- [ ] 钥匙串写入等待完成，不把secret放日志；首次签名身份权限恢复明确引导。

验证：假clock/任务状态机和真实录音中升级；不依赖云端成功投递才能退出，不强停持有外部副作用的任务。

### T11 — R2 UI与安装验收（M）

文件：`UI/Settings/AboutTab.swift`、`AppState.swift`、新增状态视图/测试、验收文档。

- [ ] 显示运行版本≠待安装版本、退出时安装/保存并重启/暂停/稍后，忙碌态不能强装；TF/VoiceOver合规。
- [ ] 无gh/无开发目录机器完成后台下载→取消退出→正常退出安装→恢复；模型0下载。
- [ ] 同签名身份连续两版、系统授权提示、只读DMG和非管理员安装都有证据，不能声称完全无系统弹窗。

### T12 — 复用已签名helper与delta试验（M）

文件：构建脚本、runtime产物缓存脚本、delta生成脚本、两组测试。

- [ ] 缓存key包含源码/依赖锁/工具链/架构/签名身份；只改Swift时内层可执行字节相同，不重复force签名。
- [ ] 旧基线来自真实已发布App，不重编源冒充；生成→应用delta后代码签名和目标树相符。
- [ ] delta>=小App全量70%就不发；测量字节数，不承诺固定百分比。onefile/onedir可行性已在T02a定案，本任务只度量delta与构建复用。

### T13 — 镜像与原子appcast发布（M）

文件：发布workflow、Nginx下载配置示例、上传/校验/发布脚本、发布测试、运维手册。

- [ ] HTTPS自动源与HTTP人工镜像分开；静态下载不经过Python登录服务，独立带宽/连接限制；不公开私密COS备份bucket。
- [ ] artifact先上传验证，feed最后原子发布，频道锁；同模型只存/传一次，完整小App始终存在。
- [ ] 复用T08b已部署的完整小包feed源，再加入最近2版delta；清理需引用检查+30天宽限；磁盘<10GiB或20%停止大包上传但不中断登录。

验证：Range/HEAD/hash/缓存、上传中断、两个并发发布、证书过期、feed篡改；无真实飞书调用。

### T14 — R3差分与灾难恢复验收（M）

文件：端到端更新验证脚本、故障fixture、发布验收/恢复runbook。

- [ ] 缺基线/坏delta→一次完整小App回退，无模型下载；磁盘满/网络断开可恢复。
- [ ] 新App首启失败有可信恢复包；不自动覆盖聊天DB，首期不改变数据schema。旧4.2.x不能靠新字段被追溯加写保护。
- [ ] Beta小组先用一版、24小时观察后扩大；记录失败分母、模型下载字节、差分字节、P50/P95冷加载和RSS。低样本不伪报可靠性。

## 3. osstack Loop执行约定

每个T任务或子任务一条queue，相关测试→构建→Claude挑战→修复→验收→PR。以下是模板，未执行：

```bash
osstack loop doctor
osstack loop enqueue 'T04: immutable model import; zero model network bytes; preserve source app' --capability code.fix --priority 80
osstack loop run --source task_queue \
  --execute '<task implementation command>' \
  --verify '<task-specific meaningful tests>' \
  --verify '<affected surface build/lint>' \
  --cycles 1 --archive-completed \
  --state build/component-updates/T04/LOOP-STATE.json \
  --markdown build/component-updates/T04/STATE.md
```

使用已注册workspace和固定runtime；不在本次设计会话运行实施loop。隔离checkout优先Codex worktree工具。不得提交大模型、密钥、音频、员工聊天或构建产物。每PR写明任务→测试→验收证据。遵守CLAUDE/DESIGN，不绕过分支审批。

已有可用验证入口：
```bash
.venv/bin/python -m pytest tests --ignore=tests/test_engine_e2e_claude.py
.venv/bin/ruff check .
swift build --package-path macos --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
python3 scripts/verify_feishu_account.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

实现新增harness时命名和参数在对应PR确定。CLT独立harness不等于XCTest；CI Swift test和真实设备证据另记。文档/源码审计不等于安装验证。

## 4. 生产前验收矩阵与发布顺序

必须覆盖设计§12的首期项目。签名key/Developer ID未就绪不妨碍模型代码实施，但R2自动更新不得上线。所有phase以可恢复状态结束。

发布前：锁定源SHA/工具链/公钥指纹，代码检查通过，旧基线可获取，人工桥接有证据。
发布中：对象不可变、服务器校验、feed最后更新，只向beta投递，稳定版无隐式切换。
发布后：实际模型请求0、安装/退出取消/回退四路径，hash与签名、系统权限记录。
故障：停止选择坏版本、发更高build修复；不删已装模型，不回滚用户DB；服务器清理只操作有引用证据的制品。

## 5. 明确后置能力

独立ASR runtime空闲切换、在线签名组件目录、任意模型版本不发App就更新、配置包热更新、Agent engine热换不在T00–T14。

启动后续RFC必须提交收益数据或新的业务约束，再实施设计§15的nonce/租约/组合journal/独立签名链/恢复/低内存测试。不把这部分伪装为首期顺手完成的小功能。

## 6. 完成定义

首期完成：已有离线用户按受支持桥接步骤保全模型、普通App更新模型下载为0、后台准备和退出安装可靠、两版实际delta与小包回退可用、签名与身份迁移行为可验证、故障恢复和文档齐全。

“主窗口不退出替换helper代码”是后续里程碑，不是首期承诺。普通配置读取和ASR服务安全重启不等同于在线代码热替换。

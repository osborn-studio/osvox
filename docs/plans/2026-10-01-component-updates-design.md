# Vox Agent 分组件、增量与不中断更新设计

状态：已完成 Claude Opus 5.5 两轮挑战，并逐项修订；可进入分阶段实施，生产门槛尚待实测。不是已实现功能。基线为 PR #79 合并提交 `3e52a7f` / 已发布 4.2.3。日期：2026-10-01 UTC（本地 2026-09-30）。

## 1. 产品目标及范围

目标是“更新不重复下载模型，工作过程中可准备更新，安全时应用更新”。不承诺所有代码都可运行中替换，也不以引入 Lua 为前提。

用户应看到：
- 常规 App 更新只涉及 App；Qwen 权重相同则模型网络下载量为 **0 bytes**。
- 下载在后台，可暂停、恢复；能看到实际下载量、复用量、预计需要的空间。
- 录音、最终转写、润色、翻译、Agent 任务或未完成的本地写入不被自动中断。
- 首期 ASR helper 随小 App 更新，退出时生效；“主窗口不退出更新 helper”列入条件性后续 RFC，不作为首期完成门槛。模型重新加载和已有子进程重启仍须安全空闲点。
- 原生 Swift 主程序更新在用户退出时安装，或用户选择“保存并重启更新”。必须承认存在短暂重启。
- 账号、钥匙串、聊天记录、待同步队列、翻译和仓库关联不随安装包替换而删除。首次从 ad-hoc 改为 Developer ID 可能触发钥匙串/TCC重新授权或重新登录；保证不删除数据，不保证跨签名身份零提示。
- 全量离线包用于新设备、灾难恢复、完全无网安装。日常升级不下载它。

本期仅 macOS Apple Silicon；Windows/Tauri/iOS/Android 不复用安装器、不宣称设备验收。Agent engine 第一阶段仍随 App 发布，不做工作执行进程的热切换。

### 用户实际体验示例

| 变化 | 下载内容 | 模型网络流量 | 生效 |
|---|---|---|---|
| 只改按钮/飞书默认地址 | App差分；无合适delta则完整小App | 0 | 用户退出时安装 |
| 修复Qwen热词回显 | 含新helper的App差分或小App | 0 | 退出后新helper生效 |
| App增加翻译功能，Qwen不变 | App相关代码变化 | 0 | 重启后生效 |
| 真正升级模型revision | 小App清单变化 + 用户确认的新模型 | 仅新增模型；不能承诺权重delta有收益 | 新App加载固定的新模型 |
| 新Mac无任何模型 | 小App + 一次模型下载；或导入OfflineAssets | 一次 | 安装校验后使用 |
| 当前4.2.3离线用户迁移 | 小型桥接发布；模型从原App/本地DMG复制 | 受支持流程为0 | 一次人工桥接，之后走新更新器 |

下载快与无需退出是不同指标：首期优先消除约1.7 GiB重复数据及手工下载安装；后续RFC再减少helper更新的退出需求。

## 2. 已核实的现状与设计依据

| 位置 | 当前行为 | 影响 |
|---|---|---|
| `macos/VoxLog/Services/UpdateChecker.swift` | 读取 GitHub latest 中的 JSON，24 小时轮询，失败调用 gh；按 version 比较 | 没有组件清单、可信签名清单或独立预发布频道；普通团队成员不应依赖 gh |
| `macos/VoxLog/Services/AppUpdater.swift` | 下载 DMG、生成 Bash 替换脚本、退出重启；SHA 字段可选 | 不是二进制差分更新；旧更新器不能作为新的信任根 |
| 同上 init | 仅以 `qwen3-asr-server-dist` 判断本地安装 | 4.2.3 onefile helper 布局无法可靠识别 |
| 同上替换脚本 | 移出、恢复 helper/Models 到新 App；涉及客户端重签名、清隔离属性 | 改动已签名 bundle，不适合新发布机制；不继续扩展此脚本 |
| `SenseVoiceServerManager.swift` | 优先包内 Models，其次 App Support，再缓存；独立进程；以 PID 文件清理进程 | 已有外置模型入口，但没有版本/完整性/兼容性管理；PID 重用可能误杀 |
| `VoxLogApp.swift` 的退出回调 | 当前只等待同步，8秒后仍允许退出 | 更新需新的安全屏障；现有超时不能绕过录音/任务保护 |
| `ModelManager.swift` | 多种路径判定；部分只看存在性 | 与实际启动路径选择需合并为单一解析器 |
| `scripts/build_qwen_offline_dmg.sh` | 模型和 PyInstaller onefile helper 放在 `.app` 内 | 每次离线包重发约 1.61 GB |
| `scripts/build_voxagent_dmg.sh` / `macos/Package.swift` | CLI SwiftPM 打包，当前无 Sparkle，ad-hoc 签名 | 接入框架不能只改 Package.swift，须处理 framework/rpath/嵌套签名/公证 |

实测 4.2.3：普通 DMG 38,635,744 bytes，离线 DMG 1,611,944,321 bytes。磁盘占用约：Swift 主程序 13 MiB、engine 33 MiB、Qwen helper 62 MiB、权重 1.7 GiB。它们不是未来更新下载大小承诺。R1 把约62 MiB的helper纳入统一小App，因此小App可能大于当前38.6 MB纯云包；仍远小于含模型包，必须重新测量。模型复用才是最大的确定性节省；差分大小要实际产出后量化。

现有镜像 `http://43.160.240.156/vox-downloads/v4.2.3/...dmg` 已有 Range 支持。它是人工下载入口，**不作为自动可执行更新的信任根**。现有 4.2.3 没有新更新公钥；需要一次显式桥接。

审计核对：4.2.3 GitHub当前仅普通DMG和SHA256SUMS.txt；发布workflow也只将普通DMG放到release，旧manifest目前仅作为构建产物存在。因而旧更新器删除模型的风险是**重新暴露新版legacy manifest后的条件性风险**，不是本次发布已发生模型丢失。实施第一步增加“禁止发布legacy manifest”门槛，并检查当前latest资产；不能只改新客户端。

## 3. 选定架构与不采用的做法

首期只实施两层：
1. **模型外置与复用**：可信模型清单编入 App，模型不可变仓库，helper随App发布。模型升级也通过小App发布新的受支持清单，旧权重相同则不下载。
2. **App 差分更新**：Sparkle先完整小包更新，再实测delta。App与helper/engine一起签名，减少协议与更新信任面。

独立ASR runtime及配置包更新保留为§15条件性RFC，**不纳入首期排期和完成定义**。已存在的热词重启竞态、PID安全、start/stop并发在首期修复，不以等待热更新项目为由推迟。

不自行实现 Mach-O 二进制补丁，不在线覆盖正在运行的文件，不对 `.app` 做客户端拼装或重新签名，不通过下载 Python/Lua 脚本绕过代码签名。配置也不是任意脚本入口。onefile与onedir首先是T02a的签名/运行时装载可行性选择：onefile内嵌dylib须在打包前满足同Team ID签名/库验证要求，按公证和MLX执行结果决定，不能只签外壳。PyInstaller onefile内部重压缩可能让小源代码变化产生较大delta；第一版允许下载完整约62 MiB runtime，不承诺runtime二进制差分。是否采用onedir先由T02a签名/冷启动spike决定，T12再量化delta收益。

```mermaid
flowchart TD
    UI[内联更新与组件设置] --> Coordinator[安全退出协调器]
    Coordinator --> Sparkle[Sparkle 小App完整包或差分]
    App[已签名App内置模型清单] --> Import[只读导入或按需下载]
    Import --> Store[校验后原子提交模型仓库]
    Store --> Resolver[按App固定摘要解析]
    Resolver --> Manager[包内已签名ASR helper]
    Voice[RecognitionSession租约] --> Manager
```

## 4. 组件边界和版本

| 组件 | 版本标识 | 安装位置/更新所有者 | 生效条件 |
|---|---|---|---|
| App + Agent engine | 单调 `CFBundleVersion` + 展示 SemVer | `.app`；Sparkle | 保存状态后退出/重启 |
| ASR runtime（阶段 1） | 随 App build | `.app` 内，只读 | 随 App 重启 |
| ASR runtime（可选后续RFC） | 构建号 + 内容摘要 + runtime API 主版本 | 外置组件仓库；ComponentUpdateService | 语音安全点，重启子进程 |
| Qwen 模型 | 官方来源 revision + 文件清单摘要，不用 App 版本号命名 | 外置模型仓库 | 当前租约释放后重新加载 |
| 内置配置/提示词 | schema + revision | 首期随App；独立包是后续RFC | 每次新操作获取快照 |
| 用户热词/提示词/偏好 | 用户数据 | 保留现有用户数据目录 | 不被官方组件更新覆盖 |

首期活动模型由运行中App内置的固定digest决定，runtime固定在该App内；不设可变active指针。App明确定义runtime协议与模型格式。后续RFC若允许外置runtime，必须以兼容组合原子激活，不能分别改两个current链接。桥接之后 App build 使用递增十进制整数（例如 YYYYMMDDNN）；与旧版 `20261001.1` 的过渡用 Sparkle 实际比较器做测试，不能用浮点解析。SemVer仅展示；未来RFC组件目录的min_app_build只面向桥接之后整数build。

## 5. 首期存储、事务与回收

保留 `~/Library/Application Support/VoxLog/` 的用户数据；新增目录：

```text
VoxLog/
  Components/
    blobs/sha256/<file-sha256>                  # 每个文件一份，只读
    models/qwen3-asr-0.6b/<manifest-digest>/...  # 本地构建的模型目录投影
    staging/<import-uuid>/...                  # 未完成导入
    receipts/<digest>.json
    refs/<install-id>.json                      # 已知App/build/path和模型引用
    locks/write.lock
    locks/model-<digest>.lock                  # 独立于只读模型目录
  UpdateCacheV2/
    downloads/<artifact-sha256>.partial
    resume/<artifact-sha256>.data
    recovery/...
```

**不得沿用旧 `VoxLog/Updates/` 作为新缓存。** 旧 `checkPostUpdateStatus()` 发现update.log后会整体清理该目录。首期不主动删旧备份App，交给用户明确清理；新旧缓存完全隔离。

首期模型写入事务：获取跨进程写锁→逐文件复制/下载到staging→验证每个blob并以hash原子提交→在临时模型目录建立仅引用已验证blob的投影→全量清单校验→同步数据→同卷原子rename→写原子receipt。同卷只读hardlink由本地可信安装器创建，不能是下载内容提供的链接，也不能直接链接旧App的文件；不支持hardlink时复制且计入空间。修改文件必须产生新blob，禁止原地写已共享blob。断电时完整目录要么不存在，要么重新校验后补齐receipt；半成品永远不被解析器选中。不需要独立active/previous/generation journal。

- 信任来自**已签名App内的模型清单**；receipt只是性能与恢复提示，不是独立签名或信任根。未知来源清单不接受。
- UI可快速检查receipt/大小；每次新App进程首次准备使用模型时后台完整校验一次，在通过前不启动推理。避免把mtime/inode当成密码学完整性验证。是否优化校验频率后续基于冷加载实测，不先降低保证。
- 版本目录完成后去掉写权限，但不声称可抵御同用户任意代码执行。路径解析拒绝越界链接；进程持有已选定路径不跟随可变latest指针。
- 跨进程写锁用系统文件锁；模型使用方持有共享 `flock`，清理方必须取得排他非阻塞锁。锁描述符随进程退出自动释放，不维护会永久残留的leases.json作为锁。
- 多个App副本可以只读使用同一模型，各自helper实例隔离；同时写入由跨进程锁串行。安装目标路径必须明确，不能默认替换发现的第一份App。
- 首期**不自动GC模型**。设置列出候选、大小、引用版本和使用状态，用户确认后仅清理无租约且无已知安装App引用的版本；每个新App在正常启动（非迁移模式）登记Components/refs中的install-id、build、标准化路径和模型digest；同一build不同安装路径分开登记。未登记旧App/未知引用/失联引用均按保守保留处理，不能用记录缺失证明无引用。App回退可复用旧模型。
- 可恢复失败partial可由用户清理；不同源/版本不会拼接。下载与导入日志只记录组件id、摘要、阶段、字节和错误码，不记录个人路径。

空间预检：缺失blob字节 + 当前partial尚需字节（去重避免重复计数）+ 模型目录投影实际复制峰值（不默认hardlink可用）+ 保留旧App/模型 + 512 MiB余量。首期网络模型没有ZIP展开空间。不要假定APFS clone省空间，也不要为腾空间删除活动或唯一可恢复旧版本。hash与复制使用流式I/O，不一次载入1.7 GiB到内存。

## 6. 旧版本迁移：必须先保全，再替换

### 6.1 4.2.1–4.2.3 离线版的一次性桥接

这些版本没有可信自动更新公钥，也没有迁移保证。**不能在新小 App 首次启动时才从旧 App 导出，因为 Finder 替换已删去原 bundle。**

复用新App内同一套导入UI/服务，不做第二套长期维护的产品。桥接DMG提供清晰的“先打开新App完成模型迁移，再替换旧App”指引：
1. 从DMG只读启动新App进入迁移模式，选择磁盘上的旧Vox Agent.app。迁移模式在AppState、UserDefaults写入、钥匙串、DB、Sparkle、飞书/同步初始化**之前**分流；只写Components及该模式专属暂存区，不读取账号、不写偏好、不登记正常运行状态。在导入确认前不启动录音、不争抢旧App的helper，不触发飞书请求。
2. 对已知发布包的完整模型清单逐文件验证，不仅校验权重。清单来源必须是**已发布且与公布hash匹配的4.2.1/4.2.2/4.2.3离线DMG**，不能直接信任开发机当前snapshot。不能取得可信旧包的版本不宣称已支持导入。R1内置支持清单须包含这些已验证canonical digest，旧包导入摘要必须与新App支持摘要相同，否则不能宣称0下载。另核对上游明确revision及逐文件内容（LFS对象摘要/可验证源）；上游来源证明与已发布DMG摘要一起留档。已从GitHub公开SHA256SUMS.txt再次核实4.2.3离线DMG的hash，其他旧版仍需T01盘点。
3. 只读复制模型到外置staging、hash校验、原子提交receipt，原App不变；显示“模型已保存，可以替换App”。同卷clone只是可选优化，跨卷复制路径也必须通过。
4. 用户结束旧App中的工作并退出，安装小App。首次启动从已导入模型做合成音频smoke；如果runtime失败保留模型，不重下载、不自动丢弃导入。
5. 明确告知签名身份迁移可能需要系统权限重新授权/重新登录；不代替用户修改TCC数据库或钥匙串ACL。

该路径的只读DMG启动、App Translocation、LaunchServices同bundle ID定位行为必须做spike。如果新旧App无法可靠隔离，备用方案是**很薄的独立迁移前端**，复用同一导入模块，不重复维护运行时和设置。按spike结果锁定一种入口后再发布。

用户若跳过迁移直接Finder替换，不能保证旧模型仍存在；不依赖废纸篓恢复，不宣称任何安装路径都0模型下载。README和首次安装UI说明受支持的顺序。

若 App 已被小包替换且包内模型已丢失：扫描受支持的 Application Support/HF/ModelScope **指定模型**，或让用户选择本地旧 DMG 以只读方式导入；最后才提示下载独立模型包。4.2.3 本地离线 DMG 可直接复用，不需重新下载。

桥接路线仅一次；随后模型已外置，App 升级不再处理模型复制。不能把“0 bytes 模型下载”误写成“0 磁盘复制”或“首次迁移也完全无重启”。

### 6.2 新设备与离线安装

- 在线新设备：小 App → 用户选择本地 ASR → 下载 runtime（若未随 App）及一次模型。
- 离线新设备：DMG 包含 **相同已签名的小 App**、只读 OfflineAssets；可信模型清单和导入功能在该App内；不要为离线版生成另一种已修改 `.app`。
- 两种入口最终的 App 字节一致、组件摘要一致，从而共享同一 appcast/delta，不按安装口味分叉。
- HF/ModelScope 可导入文件但不能以文件夹名的字典序判定“最新版”；必须匹配明确的 revision/文件摘要。

## 7. App 更新：Sparkle 集成与职责边界

候选依赖固定 **Sparkle 2.10.0**（2026-10-01 查到正式 release），实现时重新核对官方发行物及平台要求，锁定 Package.resolved/制品 hash，不跟随浮动 main。

- `AppUpdater.swift` 改为薄的 UI/协调适配层；删除实际调用旧 Bash 替换器的生产路径。旧 manifest 不继续投递给没有信任根的旧客户端。
- 使用 `SPUUpdater` + 自定义 user driver 适配仓库“状态内联、无 toast/modal”约束；系统权限/Gatekeeper 交互不伪装成能消除。
- `UpdateChecker` 不再通过 gh 下载；内部分发 stable/beta feed 独立，默认当前预发布用户进入 beta，stable 不被自动切换。
- 启用 EdDSA 验证、提取前验证；候选 2.10.0 支持时启用签名 feed 和失败不超时放行（候选 `SURequireSignedFeed=YES`、`SUVerifyUpdateBeforeExtraction=YES`、`SUSignedFeedFailureExpirationInterval=0`，按固定版本验证）。具体 API 和 key 在 spike 中编译验证，不仅凭文档猜测。
- engine从`Resources/bin`迁到标准代码位置（如`Contents/Helpers/voxagent-engine`），新旧位置兼容只用于已发布App解析；helper在同一代码目录。是否公证失败及必需entitlements必须看notarytool结果，不能仅根据路径推断已失败。麦克风、MLX/PyInstaller库加载在Hardened Runtime下的权限逐项实测；不默认关闭整个App的Library Validation。
- 构建脚本必须嵌入 `Sparkle.framework`、保持链接/执行位、设置 rpath，按从内到外签名 framework helper/XPC/app，公证并 staple；不能用 `codesign --deep` 代替签名规划。
- `generate_appcast` 从**实际已发布、已签名并公证的旧 App**与新 App 生成 delta；不重新编译旧源代替基线。
- 首次桥接无 delta：人工可信安装一次。随后最近两版生成 delta；若 delta >= 全量小 App 的 70%，只发全量小 App。
- 只修改Swift的两次构建复用相同、已签名的engine/helper产物（输入源码/依赖锁/工具链/架构/签名身份构成cache key），不在外层签名时反复force内层。过期签名/依赖修复使缓存失效。
- delta 失败至多自动回退一次全量 **小 App**，绝不回退到含模型的全量离线包；无限重试禁止。
- App 只由 Sparkle 替换，组件服务不碰 `.app`；Sparkle 不清理 Components/用户数据。

原生新代码需重启生效。后台“已经下载”≠“新版本已运行”；UI 同时展示运行版本、准备安装版本，不能仅改版本号假装热更新。

## 8. 首期可信模型清单与下载协议

首期不创建第二把组件目录私钥、不维护在线sequence/expiry、自定义包管理器或独立可执行代码下载。模型清单是已签名App资源；只有更新该App才能改变受支持模型版本。Sparkle更新信任链（EdDSA + Developer ID + TLS）与模型固定摘要结合，避免“文件和SHA文本一同被篡改”。

清单示意（占位值，不能直接发生产）：
```json
{
  "schema": 1,
  "model_id": "qwen3-asr-0.6b",
  "source_revision": "<verified-upstream-revision>",
  "format": "qwen3-asr-v1",
  "runtime_api_major": 1,
  "manifest_digest": "<canonical-file-list-sha256>",
  "blob_origin": "https://api.osbornvox.com",
  "files": [{"path":"model.safetensors","size":1800000000,"sha256":"<64-hex>"}]
}
```

网络模型不打ZIP：每个文件下载地址为 `/downloads/models/blobs/<sha256>`。文件不可变，manifest只引用blob；revision变化时相同权重或tokenizer复用本地及服务器同一blob，只有内容真的变化才重传。离线DMG仍可携带普通文件树，由同一清单导入blob；**分发安装介质与模型在线传输格式不同**。

完整清单包括tokenizer/config/weights/license等允许文件，App确定允许的格式和来源；所有digest/文件大小必须有真实证据，不接受从镜像下载的新清单改变模型。文件名限定安全ASCII子集`[A-Za-z0-9._/-]`（自然满足NFC），拒绝空段、`.`、`..`、绝对路径、尾随点/空格、大小写碰撞及任何模型源symlink。后续需要Unicode名称须版本化schema。

manifest_digest计算：按path的UTF-8字节排序文件数组；每项仅path、size、sha256（小写hex），字段按ASCII key排序；UTF-8紧凑JSON，无空白、无尾换行；size为非负整数非浮点/布尔。对这些bytes算SHA256，不递归hash含自身digest的整体对象。固定测试向量（只测试序列化，空config不是生产有效模型）：
```text
[{"path":"config.json","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","size":0}]
SHA256=f54b49734a4dbbdea26e470703f398af4f5107e68dccea510e190a3ceeaa8740
```

- 自动下载仍为HTTPS固定origin，禁任意跨源重定向，不关闭ATS。人工HTTP镜像保留，导入后用签名App中的摘要验证。
- 首期明确选择`URLSessionConfiguration.background(withIdentifier:)`，标识绑定安装实例且不随build变化；启动重连并枚举既有任务，按artifact digest协调重复任务。系统完成回调内先将临时文件同步移动到受控暂存路径，再完成处理；后台task元数据持久化在UpdateCacheV2。
- 用户暂停使用cancel(byProducingResumeData:)并持久化resumeData；App退出/系统中止/用户强制退出行为分别实测。系统可能取消或不给可用resumeData，重新启动后允许重下**未完成的单个blob**，已经校验的blob绝不重下。不能承诺所有崩溃都0重传，也不能只靠默认session保证跨启动续传。
- 请求空闲超时候选60秒、资源期限7天；2并发；退避1/5/30分钟。UI区分已复用字节、已下载字节、恢复失效重新下载。background session行为不满足门槛时暂停此功能上线，另做Range downloader决策，不隐含“实现时再看看”。
- 下载完成验证长度和流式hash再提交；路径完全由内置清单决定，响应不能指定文件名/目录。没有ZIP解压步骤/解包炸弹面；单文件大小、总模型大小和文件数量受清单限制，越限终止。4.2.x DMG导入只读，由系统挂载，不执行其中脚本。
- helper使用显式模型目录与离线加载，强制HF离线，不允许远程代码选项或根据模型config下载/执行自定义代码；库实际API在spike核实。模型资源解析不得回退外部HF/ModelScope cache；动态库、系统文件和明确声明的运行缓存不属于“模型数据目录”约束。
- App签名私钥只在受保护环境；镜像无key。Sparkle key离线加密备份；官方轮换路线实测，失去信任根时显式人工可信安装。
- 已安装模型不会因证书过期、离线或飞书未登录而禁用。新revision必须有小App支持清单，再由用户同意下载缺失blob。

## 9. 空闲切换、会话租约和回滚

### 9.1 首期进程卫生和租约（不是独立runtime升级）

现有 `syncHotwordsAndRestart()` 直接stop/start；actor在等待启动端口、健康检查时可重入。即使不做热更新，也必须先修这两条竞态。

- `SenseVoiceServerManager` 单一状态机：`stopped / starting(generation) / ready(generation) / stopping`。每个await后检查generation，取消过期启动；端口发现后仍持续消费stdout/stderr，防管道阻塞。
- 录音从开始至final ASR、取消清理结束持会话租约；复用进程的Polish/翻译也持有。热词变更若当前Qwen不使用提示，不必重启；确需重启的操作必须延迟至租约归零。
- 进程内排他屏障与录音入场在同一actor仲裁，不能仅检查`isRecording=false`。模型跨进程共享flock让手动清理不能删仍被使用的文件。
- 新版PID记录使用独立命名空间，例如`qwen-helper-v2/<instance>.json`；不写旧server-pids.txt。kill前验证可执行路径和启动时间，只杀自己创建的Process；不按PID存在性推断归属。
- 新版遇到旧PID文件不直接kill，提示旧版退出并核对归属；从DMG迁移模式不启动helper。新版之间通过实例隔离避免交叉清理；不能改变旧二进制的盲kill行为，旧4.2.x与新版ASR并行运行不属于支持路径。桥接模式可与旧版共存因其不启动helper，正常新版启动检测到legacy运行时提示先退出，不声称能完全防御用户之后启动旧程序的竞态。
- 发布构建只执行包内受签名保护的helper；home目录Python开发回退仅编译到DEBUG，不用一个可被随意设定的生产env开关放行。1.7B回退与字典序snapshot选择移除。
- 健康探针单次有短超时、整体有截止时间；不会把30次默认60秒请求称为“30秒健康检查”。可用假helper验证挂起/取消/乱序；真实模型低内存加载限时用实测定值。

### 9.2 App 重启和数据

- 更新协调器必须进入 `applicationShouldTerminate`，复用现有退出确认/保存逻辑。不能定时 0.3 秒 terminate，不能强制退出处理中的录音。现有退出同步8秒超时只能结束“等网络同步”，不能批准有活动录音/Agent任务/本地未落盘事务的更新退出；把安全屏障放在该超时路径之前，并对每次退出尝试使用generation，防止上一次超时批准下一次退出。
- 活动 Agent 任务/审批/外部副作用未确认时禁止自动重启；用户可手动取消任务后再更新。本期不实现“重启后自动重放 Agent 命令”。
- 聊天草稿、选中的 Agent/仓库、滚动位置、已提交事件 ID、安全点状态保存。备份 outbox 持久化后可有积压，不要求等云端全部投递成功；HTTP 传输重试使用已有幂等机制。
- 在同意本次安装退出之前，停止并有界等待己方helper/engine退出，确认释放flock/端口；忙碌租约不强杀，退出失败则取消安装，不能先回复Sparkle再清理。旧进程已停止而用户取消退出时，用当前App重新启动本地服务。
- 登录续期和凭据写入要等待事务完成，不导出/复制钥匙串 secret 到更新日志。
- 更新运行日志只含版本、摘要、错误码、耗时、字节数；不含 transcript、音频、token、用户名/仓库私有路径。

### 9.3 回滚边界

首期运行中App固定选择其支持的模型digest；旧App固定选择旧digest，旧模型默认保留。因此没有独立模型active指针回滚。下载/导入失败继续用已有完整模型；新App运行失败不能通过换未知模型“试试看”。

App安装失败由Sparkle负责安装恢复；不宣称它能自动恢复任意运行时崩溃或数据库。首启失败提供已签名恢复安装包/支持步骤，优先更高build修复。

数据schema采用N/N-1兼容加法变更；禁止与更新框架首发捆绑破坏性迁移。旧4.2.x没有可追溯补装的min_reader_version检查，不能声称“加了字段就让旧版拒绝写入”。首期不改变聊天/队列schema；后续桥接版部署读写版本守卫后才能允许将来不兼容schema迁移。手动回装旧App时不能把旧DB覆盖新记录。

身份迁移专门验收：4.2.3 ad-hoc→Developer ID，记录钥匙串访问/麦克风/辅助功能/输入监控实际行为；读取失败显示重新登录/权限引导，原凭据不盲删、不直接改ACL/TCC。连续两个相同Developer ID新版本再更新，应验证提示是否稳定，而非预先保证零提示。

## 10. 用户界面与默认策略

遵守 DESIGN.md 的 TF token、原地状态、非颜色唯一状态。设置新增“更新与组件”：

以下大小仅为文案示例，以真实清单计算：

```text
应用：运行 4.x / 已准备 4.y      [退出时安装] [保存并重启]
本地语音运行环境：随应用更新     退出时生效
Qwen3-ASR-0.6B：已安装、可复用   本次下载 0 MB
本次需要下载：42 MB；复用模型：1.7 GB
状态：等待本次录音与最终识别结束
[暂停下载] [查看版本与磁盘占用]
```

- 默认每日检查 + 随机抖动；自动下载小 App（含helper）需明确设置，模型版本变化默认先显示大小并由用户触发，避免突然下载 GB 数据。
- 不在录音开始时弹升级窗口。已有ASR服务必要重启长于数秒时持续显示状态；首期helper代码更新不宣称免重启。
- 组件安装属于设备功能，不要求飞书登录，不触发聊天备份。账号/团队策略只控制允许频道，不成为已安装 ASR 离线可用的条件。
- “立即安装”在忙碌时变成“结束当前操作后安装”；不抢占任务。
- 设置里的检查错误独立呈现；无网时不反复报警，不禁止正常使用。

## 11. 分发服务器与发布流水线

保留用户指定的 IP 镜像用于人工下载；自动更新新增固定 HTTPS 路径（提议 `https://api.osbornvox.com/downloads/`，使用现有证书和 Nginx 静态 location，与登录反向代理隔离）。可后续改独立 downloads 子域，不是第一版先决条件。

```text
/downloads/apps/<build>/<digest>.zip
/downloads/deltas/<from>-<to>/<digest>.delta
/downloads/components/<sha256>/runtime.zip  # 仅后续RFC
/downloads/models/blobs/<file-sha256>
/downloads/offline/<release>/VoxAgent-offline.dmg
/updates/stable/appcast.xml  + beta/appcast.xml
组件清单首期编入App，不部署独立components.json feed
```

- metadata 使用短缓存/ETag，签名失败不得降级为不验签。模型内容寻址文件 immutable、Range/HEAD/正确长度；不对压缩制品重复 gzip。
- Nginx 直接静态分发，不经过登录服务 Python worker；下载不带飞书 token、不需要用户认证。下载连接/带宽与登录请求限流单独配置，不让长连接下载占用认证服务配额。现有 IP 下载是公开软件制品，不包含员工内容。
- 模型内容没有变化时不重新打包/上传。流水线查远端可信 manifest + size/hash，重复构建跳过相同对象。
- 服务器用专用上传账号、目录最小权限，先暂存校验、同卷 rename；全部 artifact 验证可读后，最后原子发布Sparkle feed。禁止先放 feed 后上传大包。
- 发版锁保证同频道发布串行。失败保持旧 feed 不变；修复发布更高 App build；独立sequence仅在未来RFC启用时存在，不覆盖同名制品。
- 保留最近两版 App/delta、对应App中的runtime，模型保留被支持版本引用的唯一对象。清理 dry-run +引用检查+最少 30 天宽限，不破坏休眠设备的已签名 feed 所引用资源；已删 delta 有全量小包回退。
- 服务器容量阈值：可用 <10 GiB 或 <20% 时停止新增大模型上传并报告；不中断登录服务。COS 可作为后续静态源站/CDN，不把已用于私密备份的 bucket 直接公开。
- 未配置Apple Developer ID/公证与签名key时可做本地开发验证和明确的内部测试；R1+R2面向生产合并为一次可信人工桥接，不以新的ad-hoc版本反复迁移生产用户身份。

## 12. 验证与量化验收

| 编号 | 场景 | 必须验证 |
|---|---|---|
| A01 | 4.2.3 离线 → 桥接 → 小 App | 外网禁止；模型下载 0 bytes；完整识别；源 App 不修改 |
| A02 | 模型已在 App Support/HF/旧 DMG | 精确匹配后导入，不按名字信任；错误 revision 拒绝 |
| A03 | 普通 App 更新，无模型变更 | 请求日志中无模型请求；总字节为 App制品/补丁，不出现离线 DMG |
| A04 | 同版本运行/连续重启 | 不重复迁移、不重复下载、不重复激活 |
| A05 | 中断下载、服务器 200/416/ETag 变化 | 安全恢复或重下，最终 hash 正确，无拼接损坏 |
| A06 | 篡改feed、包、签名或错误key | 模型hash拒绝不解包，App由Sparkle拒绝；已安装模型继续工作 |
| A07 | 路径越界、源symlink、超限文件、大小写冲突 | 拒绝且 store 外文件不变 |
| A08 | 录音、final ASR、取消、Polish、翻译并发 | lease未释放不切换，旧回包不串会话 |
| A09 | helper崩溃/端口被抢/启动取消/显存不足 | 有界失败、状态清楚，不杀无关PID；候选组合回滚仅后续RFC |
| A10 | 导入各阶段断电/磁盘满/只读卷 | 重启后只有完整旧/新版本，无半成品被解析 |
| A11 | 两份 App/两用户/GC与租约竞争 | 单写者；不同用户隔离；活跃模型不删 |
| A12 | delta基线不匹配或损坏 | 一次全量小包回退，无模型下载 |
| A13 | 应用忙碌/退出取消/任务执行中 | 不强退、不自动重放、草稿/outbox凭据保留 |
| A14 | Sparkle公钥轮换/镜像篡改/HTTP重定向 | App使用官方轮换，模型按App内hash拒绝；自动源不降级 |
| A15 | Gatekeeper新机安装/更新 | 有效 Developer ID、公证、隔离属性保留，非开发机验收 |
| A16 | 网络慢于 600 秒/断线重启 | 后台任务重连；未完成blob可安全重下，完整blob不重下；无600秒硬限制 |
| A17 | appcast频道/最小OS/arm64兼容 | stable不被beta替换，不支持设备不下载 |
| A18 | App 首启失败/数据兼容 | 明确恢复路径，不回滚覆盖用户新数据 |

测试分层：纯函数单元（清单/版本/路径/状态机）、真实临时目录故障注入、fake helper 的 IPC/lease tests、真实签名安装包 VM/物理 Mac 测试、真实 Qwen 的少量中英合成录音。所有测试不调用真实飞书，不发送用户音频给云模型。

性能门槛：模型未变化下载量严格为 0；补丁小于全量70%才发；冷加载/安装耗时记录 P50/P95，不在spike前虚构数值；独立新helper候选切换限时属于后续RFC。UI在下载/哈希时不得阻塞主线程；I/O和hash流式执行，记录峰值RSS和CPU。低内存 Mac 必测，禁止依赖双模型常驻才能安全切换。

已有验证命令（实现后按影响面执行）：
```bash
.venv/bin/python -m pytest tests --ignore=tests/test_engine_e2e_claude.py
.venv/bin/ruff check .
swift build --package-path macos --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
python3 scripts/verify_feishu_account.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

本机仅 CLT 的限制下不能把独立 harness 说成 XCTest；新增更新/迁移 harness 与 CI 的 `swift test` 证据分开。验收中安装、公证和多机行为需要实际证据，编译不能替代。

## 13. 工作拆分与 go/no-go

具体任务见配套 implementation 文档。先禁止重新暴露旧更新风险，再做模型复用与签名spike，然后接入Sparkle与差分。独立ASR热更新不进入首期排期。当前只设计，不改生产下载源、钥匙串、运行进程或安装的 App。

生产前必须核实：Apple Developer ID和公证权限、签名 key保管、实际安装bundle ID/entitlements、最低支持macOS和物理设备清单、SPM CLI集成Spike。没有这些不声称“一键无感升级已上线”。

## 14. 官方参考

检索时间 2026-10-01；能力来自官方文档，架构选择和阈值是本项目设计。
- Sparkle 发布版本：https://github.com/sparkle-project/Sparkle/releases/tag/2.10.0
- 集成与非 Xcode 打包：https://sparkle-project.org/documentation/
- 差分生成、基线和失败回退：https://sparkle-project.org/documentation/delta-updates/
- 自动更新、提取前签名验证和签名feed：https://sparkle-project.org/documentation/customization/
- 嵌套组件签名注意事项：https://sparkle-project.org/documentation/sandboxing/
- Apple后台下载与临时文件生命周期：https://developer.apple.com/documentation/foundation/downloading-files-in-the-background
- Lua 模块加载并不等于状态安全迁移：https://www.lua.org/manual/5.5/manual.html#6.3

## 15. 条件性后续 RFC：主窗口不退出的 ASR runtime 升级

这不是首期缺陷清单，而是后续能力设计。启动条件建议：连续四周数据表明每周至少两次仅helper修复，且重启等待导致明显升级滞留；或明确业务要求7×24主界面驻留。阈值是产品决策，不是假定已发生。

必须另行具备以下设计与验收，才允许从模型仓库扩展到可执行组件仓库：
1. 签名组件目录：独立Ed25519 key、原始payload验签、域分隔、schema限制、单调sequence、过期禁止新激活但不禁用旧组件、App支持范围上限。不能借现有模型hash协议顺手执行新代码。
2. 外置runtime独立签名/公证，严格Team ID/designated requirement验证；从未验签到运行候选之间不得出现可写文件替换窗口。目录所有权验证；本用户恶意代码不作为完全防御保证。
3. 单一active组合包含runtime+model，journal恢复；两个current链接分别切换禁止。候选先校验，再取得所有租约排他屏障。
4. 握手校验随机nonce、generation、runtime API、model digest与ready；不是HTTP200。所有请求固定generation，旧回包丢弃。
5. 低内存默认先停旧helper再启新helper，语音入口明确暂停；无需App退出但不是绝对零停顿。超时120秒候选失败即回退，不双模型预热作强依赖。
6. 事务prepared/switching/committed/healthy各阶段可故障注入；failed候选隔离，不无限重试。回退本地已验证previous不降低网络最高sequence。
7. 模型/运行时GC必须保护所有lease、journal、rollback引用；手动清理也不绕过锁。
8. 新组件key轮换、目录有效期维护、服务器发布顺序、多机并发、重放攻击和签名身份迁移另作安全审计。

这些成本也是当前不纳入首期的理由。Agent engine活跃任务含外部副作用，比ASR更复杂，本RFC也不包括engine热换。配置包热更新同样另立项，只允许schema数据、新操作快照，不允许远程脚本。

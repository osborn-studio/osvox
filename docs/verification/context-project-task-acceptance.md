# Vox Agent 任务与最终验收清单

更新：2026-10-06T23:47:54+08:00（Asia/Shanghai）。本文件是项目面向用户的交付清单，不包含内部监督日志、私人笔记或密钥。

## 持久位置与适用版本

- 执行/保存主机：`OsborNs-Mac-mini.local`，Computer Name `OsborN’s Mac mini`，硬件 `Mac16,10`。这是真实远端Mac mini项目目录，不是MacBook临时文件。
- 文件：`/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents-feishu-conversations/docs/verification/context-project-task-acceptance.md`。
- 分支：`codex/sidebar-groups`；[PR #82](https://github.com/osborn-studio/osvox/pull/82) 草稿、未合并。
- 本轮功能代码提交：`a0e8043f8ebc724b322c21e6dc9839ac6aa4a4bc`；前置输入/归档扫描提交 `d39dd13af65e17e48870eb1402820f671ea61c69`。
- 本清单是后续文档提交；不得用下面旧CI为本轮新head判定通过。推送后的实际head/CI须重新核对。

## 判定规则

| 标记 | 精确含义 |
| --- | --- |
| PASS | 指定代码/数据范围及命令确实成功；不扩张到整产品或生产。 |
| FAIL | 实际失败且仍阻塞该范围。 |
| NOT_RUN | 尚未实际执行；编译/合成不替代真人设备。 |
| DEFERRED | 用户主动延期，不是PASS，也不豁免其他门槛。 |
| UNKNOWN | 缺当前证据或仅有历史记录，不能推断。 |

## 本轮自动验证与审计

| 范围 | 状态 | 精确证据 |
| --- | --- |
| 活动请求/输入/草稿/归档真实生产Swift夹具 | PASS | task_666adcc1 / run_094646e3-025f-475b-b730-aa348f525876 / loop_f1263b8c-868c-4d61-ab70-e5aa45af7313；2316条expect断言，不是2316独立测试；实际完整STATE/log已读。 |
| 最终顺序命令 | PASS | verify_context_private_inbox.py SDK26.5 → swift build macos SDK26.5 → Ruff；execute exit0；随后git diff --check exit0。注释澄清后未改变可执行逻辑。 |
| 输入/归档扫描前置验收 | PASS | task_7a68bdb1 / run_9d2e00d4-176d-41ca-b1a8-75d8187b31ee；1680断言/build/Ruff/diff；适用d39dd13，不用旧数量替代最终2316。 |
| 新容量的正常/失败边界 | PASS | 63→64身份、255→256条目、exact64MB成功；下一新增拒绝；5类不安全兄弟文件；服务端合成ack后本机确认失败仍unknown/GET-only；有copy但无decision不放行。 |
| Sonnet活动请求最终专项源代码审计 | PASS（限定范围） | request-root-final-sonnet.json；is_error:false，modelUsage/canonicalModel claude-sonnet-5-5，provider firstParty；无阻断顺序bug；仍有低优先恢复/孤儿文件限制，详见disposition。不是动态/GUI测试。 |
| 更早完整草稿审计 | UNKNOWN | 90秒超时，无有效模型结论，不计PASS；另有成功专项JSON，范围不能扩张。 |
| 本轮后台/租户/飞书/真实Keychain | NOT_RUN | 本轮没有对应请求、发布、安装或用户数据删除；已有历史云端上线记录不是本轮验收。 |
| 本轮安装版GUI、真实设备 | NOT_RUN | 现有隔离GUI可见不等于当前head安装成功。 |
| VoiceOver专项 | DEFERRED | 2026-10-06用户明确先做其他功能；保留可访问性基础，不作为当前开发阻塞。 |
| 远端CI历史head | FAIL（移动门禁） | 0a44e64cf93ec3a9f81e78294094ede6fd17bd4a：7项成功、mobile-test失败。该结果不适用于新的a0e8043或清单文档head。 |

最终本机STATE/log存于该Mac mini项目的`build/context-projects/REQUEST-ROOT-QUOTAS-FINAL-20261006.{json,log}`（ignored证据，不上传内部日志）。提交中的审计结论位于`docs/verification/context-project-audits/request-root-{quota,final}-sonnet.json`与`request-root-quota-disposition.md`。完整断言执行为无网络/无真实Keychain/无history或backup写入。

### 功能文件指纹（本轮代码提交）

| 仓库文件 | SHA-256 |
| --- | --- |
| `macos/VoxLog/Services/ContextPrivateDraftStore.swift` | `a52cd6729a06b8a466dbcc6f0ff09cc790e5f61effca83a8470efa3ba307d382` |
| `macos/VoxLog/Services/ContextPrivateInputStore.swift` | `d058e4978ab622ddd341612c03adac7af6d62353db6e34642f5a03c733bebe6c` |
| `macos/VoxLog/Services/ContextPrivateRequestStore.swift` | `e8d017ca47bbe7616be62c9836ac13934550d6a790e9897a3a71aadd12e649eb` |
| `macos/VoxLog/Services/ContextPrivateInbox.swift` | `f68da3b0dade89d8f07afb3eb3a61e4c3ad925ce9e572e8032fabb80dc631b34` |
| `macos/VoxLog/UI/Chat/ContextPrivateInboxView.swift` | `ee1bfb71a4234d4f782de6bcee230943b99f84b78d673389cf998d4f87c46892` |
| `scripts/verify_context_private_inbox.py` | `522df5d8563fcf46dae0d5288e9b1ee04a66ce947cb99a348b0786ec5d1936da` |

## 全部36项任务：实现状态与仍需闭环的内容

目录状态统计：BLOCKED=1；IMPLEMENTED=4；IN_PROGRESS=14；LIVE_VERIFIED=1；NOT_STARTED=16。这是实现状态，不是完成百分比；尚无整个当前版本的发布/团队终验PASS。

下面除P01/P02的本轮指定存储自动测试外，自动证据仅来自catalog历史记录，本轮未复跑；整体最终验收仍NOT_RUN/UNKNOWN。未完成的可开发项先由助手推进，不能都推给人工。

| ID | 目录实现状态 | 整项最终验收 | 仍需完成 |
| --- | --- | --- | --- |
| C00 · Context主入口、可选Agent与本地历史清理 | IMPLEMENTED | UNKNOWN | 安装版侧栏、可选Agent绑定、非破坏历史清理流程验收；未执行用户数据删除。 |
| C01 · 发布侧栏与#81错误提示 | NOT_STARTED | NOT_RUN | 安全门禁解除后打包、审查合并、用户安装验证；当前未发布新客户端。 |
| R00 · 修复worker.lock阻断一致SQLite灾备 | LIVE_VERIFIED | UNKNOWN | 保留既有线上证据；发布时核对实际服务/脚本来源，不将旧线上结果赋给新客户端。 |
| R01 · 恢复COS新快照上传与全量读回验证 | IMPLEMENTED | UNKNOWN | 核对下一次计划任务成功与新快照读回；旧手工成功不能代表持续灾备。 |
| R02 · 隔离恢复演练，禁止真实消息重放 | IMPLEMENTED | UNKNOWN | 完整异机恢复、密钥保管、会话撤销/队列不重放、实测RPO/RTO；助手可先补演练工具。 |
| R03 · 独立告警与COS保留策略 | IN_PROGRESS | NOT_RUN | 独立告警、worker心跳与COS保留策略；接收地址/保留决策是部署依赖，工具开发不是人工门槛。 |
| T00 · 显式成员和目标授权管理 | IN_PROGRESS | NOT_RUN | 入职/离职/组织生命周期管理与核对；不擅自改变真实成员权限。 |
| T01 · 第二成员与第二台Mac登录、续期、撤销验收 | NOT_STARTED | NOT_RUN | 第二成员、第二台Mac登录/续期/撤销验收；依赖指定成员及设备。 |
| T02 · 旧scope待发送记录核对迁移 | NOT_STARTED | NOT_RUN | 旧目标/身份记录预览、逐条迁移/撤销流程及范围验证；可先开发，不先删数据。 |
| T03 · 逐条Context投递回执与人工核对恢复 | IN_PROGRESS | NOT_RUN | 归档/5000容量回收/poll年龄策略、旧目标身份核对和安装GUI；当前回执代码不等于真实投递验收。 |
| F00 · 真实会话发现权限和目标映射 | NOT_STARTED | NOT_RUN | 会话发现、真实应用权限与目标映射；先实现并模拟验证策略，不擅自调用租户。 |
| F01 · 共享群可见性策略和撤销边界 | NOT_STARTED | NOT_RUN | 共享群声明、隔离/撤销/多账号可见性；群成员身份不能替代显式共享授权。 |
| F02 · 完整会话收发和历史真实验收 | NOT_STARTED | NOT_RUN | 会话收发/历史实测、多账号验证；不把单向备份当完整飞书客户端。 |
| F03 · 飞书语音草稿真机验收 | NOT_STARTED | NOT_RUN | 麦克风、取消/切换/退出登录真实设备验收；模拟PCM不等于真人语音。 |
| Q00 · 翻译安装版GUI和VoiceOver验收 | IN_PROGRESS | NOT_RUN | 安装版GUI与第二设备验收仍待做；VoiceOver专项DEFERRED，不是PASS。 |
| Q01 · 本地Qwen真实语音回归 | IN_PROGRESS | NOT_RUN | 真人中英/热词/噪声语音质量与打包安装回归；保留本地Qwen污染修复及合成测试证据。 |
| P00 · 项目catalog和明确的仓库归属 | IN_PROGRESS | NOT_RUN | IDE多工作根支持、管理员实际catalog配置/两成员权限、安装GUI；建议不自动选择或上传仓库。 |
| P01 · 个人/团队Context可见性、标签和来源 | IN_PROGRESS | NOT_RUN | 新私人输入项目picker、显式团队发布、损坏/丢key操作员恢复、归档浏览/保留回收；真实签名Keychain/GUI/设备后验收。活动存储容量代码已本轮验证。 |
| P02 · 有来源引用的本人可审阅周报草稿 | IN_PROGRESS | NOT_RUN | 周范围/覆盖度产品完整性、可审阅周报与显式发布、保留/回收；不能将个人陈述当代码成果。 |
| U00 · 模型与更新专项任务 T00 | IMPLEMENTED | UNKNOWN | 旧更新入口保护已有代码；需与最终制品/发布策略一起验收。 |
| U01 · 模型与更新专项任务 T01 | IN_PROGRESS | NOT_RUN | 基线和可信旧模型清单、迁移fixture/清晰字节核验；先补自动验收，不等待真人。 |
| U02 · 模型与更新专项任务 T02 | NOT_STARTED | NOT_RUN | 签名/Sparkle/桥接spike、身份与Keychain迁移；mock可先开发，真实Developer ID/公证需要合法凭据。 |
| U03 · 模型与更新专项任务 T03 | IN_PROGRESS | NOT_RUN | 固定清单/解析的打包runtime和安装验收；开发源回退不能冒充正式包。 |
| U04 · 模型与更新专项任务 T04 | IN_PROGRESS | NOT_RUN | 模型只装一次接入、打包/安装和真实语音；真实导入/合成PCM是历史组件证据；VoiceOver专项延期。 |
| U05 · 模型与更新专项任务 T05 | IN_PROGRESS | NOT_RUN | ASR会话租约、actor交错、崩溃孤儿进程身份恢复与打包错误分类；可继续自动开发。 |
| U06 · 模型与更新专项任务 T06 | IN_PROGRESS | NOT_RUN | 按需下载、组件UI、取消/坏包/可信源与无重复下载；可先本地合成服务验收。 |
| U07 · 模型与更新专项任务 T07 | IN_PROGRESS | NOT_RUN | 小App/离线介质打包拆分、桥接流程、同字节校验；不能把模型重新上传GitHub。 |
| U08a · 模型与更新专项任务 T08a | NOT_STARTED | NOT_RUN | R1制品真实安装、零模型重复下载和回退；人工清理需逐项预览授权。 |
| U08b · 模型与更新专项任务 T08b | NOT_STARTED | NOT_RUN | 最小HTTPS feed、HEAD/Range/缓存/坏feed拒绝；先开发测试配置，不修改生产stable feed。 |
| U09 · 模型与更新专项任务 T09 | NOT_STARTED | NOT_RUN | 可信Sparkle完整小包后台下载/退出安装/坏包和取消；自动生产安装不启用。 |
| U10 · 模型与更新专项任务 T10 | NOT_STARTED | NOT_RUN | 安全退出、待输入/队列状态恢复与不重放；可用隔离夹具开发。 |
| U11 · 模型与更新专项任务 T11 | NOT_STARTED | NOT_RUN | 真实签名v1→v2安装、窗口状态/失败恢复、第二Mac；不是纯编译验收。 |
| U12 · 模型与更新专项任务 T12 | NOT_STARTED | NOT_RUN | 已签名helper复用与delta度量；差分≥全量70%不发，须实测字节。 |
| U13 · 模型与更新专项任务 T13 | NOT_STARTED | NOT_RUN | 镜像、原子appcast/最近两版delta、引用检查、宽限/磁盘保护和回滚；生产发布需授权。 |
| U14 · 模型与更新专项任务 T14 | NOT_STARTED | NOT_RUN | 差分和灾难恢复矩阵、坏/缺delta小包回退、模型零下载；需要真实制品实测。 |
| S00 · 修复根与移动端CI高危依赖审计阻塞 | BLOCKED | FAIL | 16 high由braces/node-forge两个未修根传播；保持门禁。继续兼容父库替换/迁移的API、bundle、prebuild和签名parity，不force升级/豁免。 |

### 历史自动证据索引（不是当前head的重新执行结果）

- **R00**：PR #83; source 2a321d8 operational backup-only override; application release unchanged; 2026-10-04 encrypted snapshot and health passed
- **R01**：2026-10-04 manual COS upload and full hash readback passed; next scheduled 2026-10-05 04:30 Asia/Shanghai remains an acceptance gate
- **R02**：PR #83 isolated COS download/decrypt/4-database integrity passed; complete session-revocation/no-replay/off-host key recovery rehearsal remains pending PR83 4e673f3/cdc6f71: synthetic copied-session revocation and no-replay rehearsal, strengthened for reopened queue with authorization reenabled. 44 related tests pass via task_b8bad31e. Actual off-host restore, key custody and measured RPO/RTO remain incomplete.
- **R03**：PR #85: read-only vox-team-status deployed b1e3bd9; 100 tests, Opus 5.5 source audit and 11 live probes passed. External alerts, worker heartbeat and COS retention still pending. Hardened status beb2c2c deployed 2026-10-04 20:46 UTC; 53 tests and 11 live probes pass; scheduled backup/COS successful exits observed at 2026-10-05 04:00:04/04:30:36 UTC+8. Deployment record PR85 75227df; no new COS read-back or restore claim.
- **T00**：Independent admin CLI delivered in PR #85 and installed on server; preview/grant/revoke/disable with 76 tests and read-only live acceptance. No real membership changes. Full onboarding and organization lifecycle acceptance remain.
- **T03**：PR82 durable scoped receipt UI and bounded GET queries implemented. Swift client harness and full macOS debug build pass; 68 server fixture tests pass. Completed Sonnet5.5 static reviews prompted queue fairness, renewal pause, private persistence, batch rendering and poison-response repairs. HTTP409/digest conflict retains original with no POST/status-only automatic reconciliation. Final osstack evidence in docs/verification/input-backup-receipts.md. Installed GUI/VoiceOver, approved real canary and historical migration remain; cap/archival and polling age policy remain debt. Current-scope retained original review/copy UI added; identity revalidated at copy, no auto send/delete/migrate. Locked GUI NOT EXECUTED; old-target/unverified actor migration/archive cap remain. Scoped20-row retained review paging now implemented, HMAC snapshot/actor invalidation and exact selected-row copy; receipt-less.local originals included without send. See docs/verification/retained-context-pages.md. Final three native harnesses/full compile/Ruff pass; archive/reclamation/5000cap and live GUI remain pending.
- **Q00**：Isolated native GUI using production chat/translation components exercised success, collapse/cache, cancel, retry, missing-config settings route, code-only skip, long-scroll, light/dark. Copy original AX label fixed. Production regression/full macOS build passed via task_010a5d4f. 24 renders generated, 480pt dark long-text inspected. Not installed-App/VoiceOver/second-device acceptance; Opus review timed out at 45s. See docs/verification/message-translation/interactive-gui.md. Follow-up task_e6efe631: 24 English-component renders generated, two 480pt layouts inspected; keyboard Tab/Shift-Tab and Space cache toggle verified, settings restored. Installed bilingual/VoiceOver and keyboard retry/cancel still pending. Focused actual Opus 5.5 review completed; fixture lifetime issues fixed. task_de754474 passed GUI build/translation regression; production visibility probe exercised by slow request/minimize/restore with no late result. Installed App/VoiceOver remain pending.; 2026-10-05 native isolated GUI keyboard retry (call4→5), slow cancel (call6, no late result), missing-config Settings window and focus restoration verified; keyboard navigation restored off. Offline regression passed osstack task_02189c75. Audible VoiceOver/installed App/second Mac remain pending; system reports no microphone. 2026-10-06 user explicitly deferred specialist VoiceOver acceptance; NOT PASS, no longer current development blocker. Existing accessibility preserved; installed-GUI and second-device gates unchanged.
- **Q01**：PR84 d1bb2bd: 5 real-helper synthetic TTS cases with 200ms frame pacing, partials and exactly one final before completed; 4 normalized-exact, Samantha group→groove unresolved origin while Daniel correct. Actual Claude Opus 5.5 challenge addressed; osstack task_fa226c27 verified strengthened evidence and cache integrity. No real microphone, user recording or installed-App quality pass.
- **P00**：PR82 server catalog/manual immutable attribution, client picker/recent/frozen account+credential draft, v2 downgrade-safe queue and async composer guards. Read-only local Git/worktree/submodule hints wired to group picker, never auto-select/upload. Operator member/catalog preflight added, no permission/config writes.153 affected Python tests plus real synthetic Git/Swift queue harness and full macOS compile pass. Actual Sonnet5.5 split post-fix audits completed; final targeted review evidence in context-project-audits. IDE automatic roots, operator apply/live provisioning, receipt echo and installed GUI/team acceptance remain. See docs/verification/context-project-catalog.md and context-project-operator-guide.md. Receipt attribution echo implemented and strict POST/GET client validation added; invalid echo unknown/no repost. HMAC-bound old receipt reconstruction requires original.160 affected Python tests + Swift harness/build and native synthetic GUI fixture compile pass; actual Sonnet split/final diff reviews retained. GUI CUA execution blocked by lock screen; operator/IDE/live gates unchanged.
- **P01**：Current PR82 implementation: owner/org/target/project-scoped original backup readback; default-off own-private journal with tags/body search, immutable revisions, withdrawal and fresh-reference gates; mounted native source/editor consumers. Dedicated encrypted stores now preserve submitted immutable requests, explicit archive/undo and unsubmitted input snapshots with GET-only original-scope/revision recovery and durable submission lineage. Volatile recovery also guards generation/input epoch and preserves original editor ID across suspend; tag-only selection retained. Synthetic Python API tests, production Swift harnesses/build and actual Sonnet5.5 static audit/dispositions recorded in context-private-{journal,native-inbox,requests,archive,inputs}.md. IN_PROGRESS: private new-input project picker, explicit team publication, corrupt/key-loss operator recovery, archive browsing/retention/reclamation, real signed Keychain/GUI/VoiceOver/second-device validation and release/production enablement remain. No automatic tenant calls/publication/deletion; CI mobile safety gate remains blocked. Input/request-bootstrap/archive directory enumeration now streams256 entries, typed capacity refusal, exact archive boundary and postrename temp ownership verified. Input inline capacity status retains editor. task_7a68bdb1/run_9d2e00d4-176d-41ca-b1a8-75d8187b31ee:1680 expect assertions/build/Ruff/diff pass. Actual Sonnet5.5 findings dispositioned; active request root quotas and operator/live gates remain. Active Request root quotas now implemented:64scope snapshots/64MB recognized active+decision bytes/256entries, explicit root/archive destination, descriptor metadata checks and strict filename anchors. Initial scope test caught real URL equality bypass, fixed. task_666adcc1/run_094646e3-025f-475b-b730-aa348f525876:2316 assertions/build/Ruff/diff pass; actual final Sonnet5.5 scoped source verdict no blocking ordering bug, remaining low recovery/retention limits documented. Signed/live/operator and product-completeness gates remain.
- **P02**：Current PR82 implementation: authenticated own-source pagination and deterministic Asia/Shanghai quoted weekly draft, shared v1 contracts and native volatile review/editor. Own-private sources can produce temporary revision-cited editable drafts; explicit AES-GCM local save, hidden offline stage and online current-revision reveal mounted. Revision/withdrawal/permission/offline failure invalidates visible derived draft; user-statement evidence never proves code outcomes. See context-own-sources.md, context-native-weekly-review.md, context-private-drafts.md and corresponding actual Loop/audit evidence. IN_PROGRESS: weekly coverage/product completeness, explicit share/publication, retention/reclamation, real GUI/VoiceOver/second-device and release acceptance remain. No production activation or automatic posting. Draft storage bootstrap/ancestor safety and streamed64-scope/64MB/256-entry caps now implemented, strict installed/capacity statuses and production fault regressions. See context-private-drafts.md; scoped Sonnet5.5 result and general timeout distinguished. Operator recovery/retention and live release gates remain.
- **U00**：PR #84: legacy feed generation removed, stale-feed guards, 26 targeted tests through osstack; merge/release pending
- **U01**：PR #84: read-only installation inventory and actual published v4.2.3 DMG 11-file manifest verified; upstream provenance, signed embedding and wider fixtures pending
- **U03**：PR #84 f6399f0: typed canonical manifest and descriptor-based staging verifier; osstack 32 harness checks and Swift build passed; Opus 5.5 audit addressed. ASR/settings resolver integration and model store not yet implemented.; osstack tasks task_1b4ad226/task_8595a700/task_61831a41 delivered pinned catalog, verified resolver and offline import CLI; 80 CLT checks, 12 Python tests and build passed. Real media mount blocked; ASR activation still pending. See PR84 offline-import.md. PR84 9c1f801: source/cache ownership boundaries separated; 89 checks and full macOS build passed via osstack task_c39e0272/task_11fc8a40. Focused actual Opus 5.5 audit completed; special-file precheck added. Real model mount and App activation still pending. PR84 ec36aa3: standard managed cache wired into ASR worker preparation, fail-closed selection and cooperative cancellation; 95 model checks, 11 subprocess checks, full macOS build passed via task_7aee8dcf/task_ef7144a6. Audit timed out at 60s, not passed; settings unification, actor interleavings and real-model acceptance pending. PR84 92dcac6: settings now uses managed resolver off UI actor, distinguishes unverified legacy state, retains Stop while checking, and startup preserves local provider. Two Loop tasks passed 95 model checks and macOS build. Actual Opus 5.5 focused audit findings addressed/triaged; GUI, runtime sandbox, leases and real model acceptance remain pending. PR84 40e250a: production status component extracted into isolated native GUI fixture; compiler/Ruff passed via two Loop tasks. Actual GUI and VoiceOver blocked by locked desktop; user unlock requested, no live pass claimed. PR84 62999be: user unlocked desktop; five ASR component GUI states and AX semantics observed, keyboard Start/Stop/Recheck paths passed with system keyboard-navigation restored afterward. Fixture appearance corrected to match production light-only settings. VoiceOver toggled on/off but no spoken/caption/navigation evidence; audible acceptance remains pending. Opus review timed out at 45s, no pass claimed. This does not cover translation Q00 or installed-App acceptance. PR84 dcc943b: real pinned Qwen source imported into isolated SSD store under sandbox network denial; nine files verified, source-free reuse preserved projection, real Session synthetic-silence inference passed with cache writes denied, post-runtime verification passed. task_e1080ef7. Real import/runtime component blocker cleared; installed/bundled runtime, spoken quality, leases/signing remain.; PR84 86370fd real quantized helper health + synthetic PCM16 WebSocket completion passed, localhost-only sandbox, post-run integrity pass; osstack task_d2fcd2da. Installed-App and real speech acceptance remain.; PR84 f84ef4e restricts developer Python discovery and fallback to DEBUG. Actual manager compiled in both modes; policy/lifecycle checks, macOS debug build and Ruff pass via osstack task_143d2228. Opus5.5 tool-call parsing failure, no audit pass. Legacy model fallback and packaged release acceptance remain.; PR84 eb14542 shares runtime discovery between settings and actual launch, rejects executable directories. Actual ModelManager/manager Debug+Release fixture tests, lifecycle and build pass. Opus5.5 supplied-diff audit completed; fixture ambiguity and directory findings fixed, osstack task_d89a00c7 reverified. Legacy model resolution remains incomplete.; PR84 e8c97ee shares legacy model lookup, pins HF revision and removes 1.7B fallback. Debug/Release fixtures and build pass; Opus managed-only preflight finding corrected and retested. Legacy bytes remain unverified; packaged installation acceptance still open.; PR84 b1cfe9f adds dual-mode runtime/model selection harness to macOS CI. Full local Release build SDK26.5 and harness passed via osstack task_c4ffc0e0; YAML parsed. New remote CI pending; no package/signing/GUI acceptance claim.
- **U04**：PR #84 b8749ca: verified staging and append-only ModelStore, blob reuse, receipt recovery, cross-process writer lock; 60 CLT checks and macOS 26.5 build passed. Opus store audit timed out, not a pass. Legacy importer policy, persistent root selection, ASR wiring, crash recovery and real model acceptance pending.; osstack tasks task_1b4ad226/task_8595a700/task_61831a41 delivered pinned catalog, verified resolver and offline import CLI; 80 CLT checks, 12 Python tests and build passed. Real media mount blocked; ASR activation still pending. See PR84 offline-import.md. PR84 9c1f801: source/cache ownership boundaries separated; 89 checks and full macOS build passed via osstack task_c39e0272/task_11fc8a40. Focused actual Opus 5.5 audit completed; special-file precheck added. Real model mount and App activation still pending. PR84 dcc943b: real pinned Qwen source imported into isolated SSD store under sandbox network denial; nine files verified, source-free reuse preserved projection, real Session synthetic-silence inference passed with cache writes denied, post-runtime verification passed. task_e1080ef7. Real import/runtime component blocker cleared; installed/bundled runtime, spoken quality, leases/signing remain.; PR84 86370fd real quantized helper health + synthetic PCM16 WebSocket completion passed, localhost-only sandbox, post-run integrity pass; osstack task_d2fcd2da. Installed-App and real speech acceptance remain.
- **U05**：PR84 87f774b: bounded continuous stdout, startup generation checks, owned Process registry replacing numeric PID killing, no hotword restart. osstack task_9a0b21d6/task_6ab6b8e7 passed; 11 subprocess checks and macOS build. Actor schedule tests, ASR leases and crash orphan identity recovery pending. PR84 ec36aa3: standard managed cache wired into ASR worker preparation, fail-closed selection and cooperative cancellation; 95 model checks, 11 subprocess checks, full macOS build passed via task_7aee8dcf/task_ef7144a6. Audit timed out at 60s, not passed; settings unification, actor interleavings and real-model acceptance pending. PR84 c19c701: raw helper stderr no longer persisted; shared null-sink configuration and sanitized numeric exit diagnostic. 12 subprocess checks/build passed via task_6b50eb18/task_37d4d84c; actual Opus 5.5 review addressed. Structured error categories remain pending. PR84 b1c0c75: child termination clears state only for matching generation and Process identity. Production-handler harness passed 1000 deterministic sequences/5000 assertions, 12 subprocess checks and build; added CI. This is not full actor scheduler/real-model crash acceptance. Opus audit timed out at 45s, not passed. PR84 548cbce: health requests use 2s request timeout and revalidate generation, identity, port, child liveness and cancellation. 12 independent health assertions plus existing 1000 exit sequences/build passed; Opus 5.5 review fixture gaps addressed. Client ready-port force unwrap removed. Real network timing and model tests pending.; PR84 9640b1b requires ready JSON model_loaded=true on HTTP200 for startup and ongoing checks. 14 payload boundaries, 12 stale-response assertions, 1000 lifecycle sequences pass; macOS build via osstack task_f43ed088. Opus audit boundary finding fixed, same-file private-access finding rejected with compilation evidence. Leases remain pending.
- **S00**：PR #82: compatible mobile source-map-js1.2.2 and scoped xcode/uuid11.1.1; actual synthetic iOS prebuild parity and mobile152tests passed,0moderate;16high propagated from two official unpatched roots braces3.0.3/node-forge1.4.0 as of2026-10-06. Remains BLOCKED; docs/security/mobile-uuid-scoped-2026-10-06.md and mobile-security-next-steps-2026-10-06.md

## 后续助手可继续开发的批次

1. P01/P02：新私人输入项目选择、个人/团队明确发布流程、周报覆盖度与修订来源核对；继续隔离自动验证，默认不启用生产。
2. P01/T02/T03：操作员只读库存/损坏和丢key诊断、历史预览迁移、归档浏览与保留策略；没有授权前不删除数据。
3. U05/U06/U07/U10：租约和actor交错、可信下载/取消、打包拆分、安全退出/恢复；使用合成源和隔离状态先完成。
4. S00：父库兼容替换/迁移的安全parity调查与实现；安全门禁保留，不盲目大版本升级、不重命名包掩盖漏洞。
5. R02/R03/T00：演练/告警/成员工具中可自动完成部分；外部地址、真实权限、密钥保管是部署依赖，而不是停止写工具的理由。

## 最后集中人工/真实环境验收批次

| 批次 | 状态 | 需要的人/环境及前置条件 |
| --- | --- | --- |
| A：安装版GUI/真实Keychain | NOT_RUN | 可安装的实际候选包、合法签名身份；核对登录/续期、隐藏/恢复、翻译、断网/容量提示。旧隔离fixture不替代。 |
| B：团队第二成员/第二Mac | NOT_RUN | 指定授权成员/设备；入职/撤销、同群隔离、队列身份不混用；自动策略代码先完成。 |
| C：真人语音 | NOT_RUN | 麦克风和真实中英热词/噪声样本；合成静音/PCM组件结果不替代质量验收。 |
| D：备份/恢复/告警 | NOT_RUN | 隔离异机、合法密钥保管、告警接收地址；先完成可回滚演练，不重放真实消息。 |
| E：签名/更新/回滚制品 | NOT_RUN | Developer ID/公证和真实v1→v2；可信feed/坏包/退出/模型零重复下载/回退测量。 |
| F：审查合并/正式发布 | NOT_RUN | 新head CI/安全门禁全部过，有效审查处理完成，再通知用户审批合并。无自动合并/管理员绕过；生产发布另需对应授权。 |
| VoiceOver专项 | DEFERRED | 暂不投入；以后用户另议。不删除可访问性支持，不降低移动安全门禁。 |

## 仍在的关键技术债与边界

- **FAIL / 发布阻断**：移动16 high（两个根的传播结果），没有安全豁免。官方修复或经过兼容证明的父库替换仍待完成。
- **NOT_RUN / 可开发**：私人输入项目选择、显式团队发布、周报产品完整性、迁移/归档浏览/操作员恢复、租约/差分/安全退出。不能包装为人工才可完成。
- **UNKNOWN / 数据恢复风险**：损坏/丢Keychain密钥保留密文，当前不自动生成新key；容量满时也不删孤儿/旧文件。归档copy不能代替durable decision。库存/回收/密钥保管流程待开发。
- **NOT_RUN / 人工依赖**：真实设备/签名、最终安装和组织权限验收；全部集中最后，不能说编译已证明。
- **DEFERRED**：VoiceOver专项；现有无障碍基础不移除。

## 2026-10-06 私人存储库存增量

P01 只读元数据库存工具已实现：四类存储逐项有界扫描、容量/权限/异常条目提示，无正文/Keychain/网络/写入。20项合成测试和Ruff通过，osstack final task_private_inventory_final成功；实际Sonnet5.5审计后完成不完整计数和异常提示修正，20项再次通过。见 private-storage-inventory.md。这是诊断增量，不是丢key恢复、历史迁移或生产验收；项目选择/完整恢复仍未完成。a7c36e5 head最新CI为7成功、mobile失败；下一提交CI尚未运行。

## 2026-10-06 新私人输入项目绑定协议增量

P01服务端/shared contracts增加可选expectedRepositoryId。目录改仓库时新事件409拒绝并保留输入；原事件重试返回不可变历史快照；旧 omitted/null字段fingerprint保持不变。osstack task_private_project_snapshot两阶段exit0，86 Python测试/9协议测试及Ruff/typecheck通过，完整gateway suite另通过。Sonnet5.5明确90秒有界运行超时，没有实际modelUsage完成证据，审计NOT_PASS，不静默降级。Native项目picker/冻结/加密离线恢复仍待开发。库存审计原JSON及九条逐项处置已保存在项目docs，只有部分修复，其余限制明确保留。未部署、未调用飞书、未删除数据。

本增量代码提交：eb2a805e7e87bb7237c763f312941fad1785ae6f（codex/sidebar-groups，Mac mini项目）。完整gateway suite为104/104通过。为避免5f07569现有CI运行中重复启动成本，当前新增提交先本地保留，等待该轮结束后合并批次推送；不能把本地提交说成PR当前head。

## Native project picker closure — 2026-10-07 Shanghai

Execution host: OsborNs-Mac-mini.local, mounted /Volumes/AIMATE_WORK project worktree. Default-off private journal only; no production/tenant enablement, installation, real Keychain or user-history changes.

- Scope-pinned GET project catalog; first text/tag freezes assigned and unassigned attribution. Encrypted offline recovery refuses remap, revocation and account changes. Original edit/withdraw snapshots and durable exact request bytes are preserved.
- Synthetic native production SwiftUI GUI: assigned freeze, explicit reset, unassigned freeze and account-switch hiding text/catalog observed with AX snapshots/screenshots. Reproducible launcher committed; installed/signed/Chinese/second-device GUI remains NOT_RUN, VoiceOver DEFERRED.
- Final osstack task_4b6ff405 / loop_7cee028f-d7ef-4139-a505-50d57dfa379c / run_ef084179-54dc-48ec-9c9e-73e5b12823dd:2351 expect assertions (not test cases), full macOS build and diff verifier passed. Local ignored STATE/log: build/context-projects/PRIVATE-PICKER-READONLY-FINAL-20261007. Earlier grouped task_3fe0557a:87 Python tests,104 gateway tests, contracts/gateway checks and Ruff passed. Later race checks caught the missing typed project-change error code and fixed it. Historical failed fixture/audit-timeout runs are not passes.
- All unknown creates/edits/withdrawals now GET-only reconcile; no automatic or explicit mutation replay on missing proof. Retained unresolved requests can be explicitly archived without deleting ciphertext.
- Four actual bounded Sonnet5.5 scoped review results and dispositions are under docs/verification/context-project-audits/private-*sonnet.json. No visible blockers in final reconciliation scope; liveness/diagnostic/recovery and helper-review limits remain documented.
- P01 remains IN_PROGRESS: explicit team publication, corrupt/key-loss recovery, archive browse/retention, signed/live device acceptance and release gates remain. Existing mobile dependency safety gate still fails; no bypass or auto-merge.

### Verified source and evidence byte fingerprints

- `macos/VoxLog/Services/ContextPrivateInbox.swift`: 52198 bytes, SHA256 `b537807be4d3629e04618abce9f790ac7bb345b6846669ed3c1f1764af5c517d`.
- `macos/VoxLog/Services/ContextPrivateInputStore.swift`: 19039 bytes, SHA256 `fac3fdec92188758afcfbe3194413e21ea6ce327e58a27501359c36d1923c9fe`.
- `macos/VoxLog/Services/ContextPrivateRequestStore.swift`: 27722 bytes, SHA256 `c1d872ee2943e102cea12ea514ce03aeba12e3372c7cd27234da73ce8a5e97fe`.
- `macos/VoxLog/Services/InputBackupClient.swift`: 47683 bytes, SHA256 `7205f6d03118ba5667f84496687d7ea67954124869dca548a48642c2061eb02c`.
- `macos/VoxLog/UI/Chat/ContextPrivateInboxView.swift`: 27003 bytes, SHA256 `d0a8fdf54e79f752ad6fd62c05c7c08fb5aa60c7a5074c9e6b9966bb92b3b660`.
- `scripts/verify_context_private_inbox.py`: 107906 bytes, SHA256 `512ad5fad3ef81ac23063e54859a9fc8006f60dcf5bd74d8aa08e1d9122b1ead`.
- `scripts/launch_context_private_picker_gui.py`: 4140 bytes, SHA256 `9edef0e45e457d3926eaa75023a79db189ac58519f01bcf7b21838a92cdb51e5`.
- `tests/test_context_private.py`: 42058 bytes, SHA256 `71daf500338ed1ef7967d848777fd41a431afdf06a07bb887a2e34b17a510145`.
- `docs/verification/context-project-audits/private-context-sonnet.json`: 10776 bytes, SHA256 `0be5b676230bd811620f923b8249f8bce6318b3fef46f783bcb3b31ac707f82f`.
- `docs/verification/context-project-audits/private-drafts-final-sonnet.json`: 5593 bytes, SHA256 `90c0cfbb98b8f54bb4a8e817a0eebc9929a81cb6817df24d59955c2eeb069e9a`.
- `docs/verification/context-project-audits/private-drafts-key-sonnet.json`: 5513 bytes, SHA256 `983845182b8b0285fe22989ae6d788869c8814ec3ed6faef5f89220b5e46e3d1`.
- `docs/verification/context-project-audits/private-drafts-sonnet.json`: 5459 bytes, SHA256 `f8fea9eba09b53ce72438341db3fe3b45f5d81acda689ae411e6702162cdec60`.
- `docs/verification/context-project-audits/private-requests2-sonnet.json`: 7370 bytes, SHA256 `c6c7641a9ffd264534cca911bef55726b7fa61677f6d11198659e02790a7e146`.
- `docs/verification/context-project-audits/private-request-archive-sonnet.json`: 5392 bytes, SHA256 `acd50f39a764f4e1f486a8be9bd54f420d14bfc686e391be87063caeff055e0b`.
- `docs/verification/context-project-audits/private-request-archive2-sonnet.json`: 4618 bytes, SHA256 `460a4b478ce6786d1a3f647b1d440d838d933fa2acfb2fbfee95056806d470e5`.
- `docs/verification/context-project-audits/private-picker-delta-sonnet.json`: 4996 bytes, SHA256 `38702084c746c2b13f788e1583a8fe51edc3c0ade0956cafbfb18914d8471814`.
- `docs/verification/context-project-audits/private-input-consumer-sonnet.json`: 6535 bytes, SHA256 `80ffa2944d1e1b403262b9f3a35c187513e00c2d7aadefd5ff8de82d1a46fe08`.
- `docs/verification/context-project-audits/private-native-sonnet.json`: 7703 bytes, SHA256 `6b800513d5f7c1e559992a2ea519634b773aff5d8ff5ec00ada1180d7c32de5e`.
- `docs/verification/context-project-audits/private-input-store-sonnet.json`: 4475 bytes, SHA256 `f26727341d664430fc2f5b45dcb7f0d7ca82aae7baed448377e6d5b0f0ac7235`.
- `docs/verification/context-project-audits/private-requests3-sonnet.json`: 5557 bytes, SHA256 `bf6dde9816836b113e2b556c0ad12b5205fa8fb8ff11eab7f0879b1d40ee5270`.
- `docs/verification/context-project-audits/private-requests-sonnet.json`: 6965 bytes, SHA256 `c922d1dfe7961ecbbd922f15c5a8fbde24f9aefd02511b813e25cdb3b92cdbd7`.
- `docs/verification/context-project-audits/private-inventory-sonnet.json`: 6865 bytes, SHA256 `5d6f0b406825ae4f830337103829984878beee1e41c717a74a0bd009520b7cb5`.
- `docs/verification/context-project-audits/private-project-snapshot-reaudit-sonnet.json`: 4693 bytes, SHA256 `f457c643cc4642ee2de7475634187afb1e00be86eebfcc373b5372420bdd8f95`.
- `docs/verification/context-project-audits/private-picker-context-sonnet.json`: 4774 bytes, SHA256 `db835ed42ad2c2c3f6061ee585a0c09bf0293aa8d2f261d575d774874ee690d4`.
- `docs/verification/context-project-audits/private-readonly-final-sonnet.json`: 5047 bytes, SHA256 `14b7b3f0dd069cd96cbf30fd8501378b97038c956725a6317cbc04e9ca08e6a5`.

Functional implementation and byte fingerprints above are bound to commit `3fca258d01e75150ac1f18bc4945012d1b210a52`; this subsequent documentation-only commit does not alter tested code.

## Follow-up scope/receipt closure — 2026-10-07 Shanghai

All new assigned/unassigned mutations now require a frozen current account scope. Offline new-input save also refuses nil identity/frozen scope; nil legacy input test proves zero HTTP and unchanged original ciphertext. Original edit attribution is preserved as a pair in offline save too. Observed mismatching receipts fail closed, transport remains unknown, and installed local finalization retains durability with a distinct error case. No missing receipt causes replay.

Actual scoped diagnostic Sonnet review flagged B1 in a captured intermediate snapshot; fixed both installed branches, retained B1 JSON, and correction re-audit confirms closure in visible code. All7 delta/4 contextual/5 final findings have numbered dispositions; helper/liveness/diagnostic taxonomy and operator recovery limits remain open, not blanket PASS.

Final osstack task_8425dcf5 / loop_27fe6806-3f34-46a9-afa2-987089e2b5bf / run_ccf29467-be7a-477f-8d64-213e6bec4ae0:2362 expect assertions, macOS build11.79s, Ruff and diff verification exit0. Ignored local STATE/log: build/context-projects/PRIVATE-SCOPE-DIAGNOSTICS-CLOSED-20261007. Earlier failed capacity fixture and first installed-finalize fixture are preserved and NOT_PASS; final fixture correctly fails the confirmation rename's directory flush rather than an earlier root check.

Remote prior head8bcfc6bb6f419e20510f44da256b3bc91c2bb694 finished7SUCCESS/mobileFAIL; that CI is not applied to this follow-up. Mobile safety gate still blocks release/merge. Final human batch in context-project-operator-guide.md; VoiceOverDEFERRED, signed/real Keychain/second-device/live activation NOT_RUN. No formal release, tenant calls, permission changes, history deletion or extra Actions budget.

Updated byte fingerprints (supersede previous hashes only for changed files):
- `macos/VoxLog/Services/ContextPrivateInbox.swift`: 52706 bytes SHA256 `500540ae5751d98369ae1c80c3a045b602f34702226bd0d6b1a3e7a7284e36e5`.
- `macos/VoxLog/UI/Chat/ContextPrivateInboxView.swift`: 27339 bytes SHA256 `cf166caa410e00a674d7d2cb753b5f601a678557550a2da2abb12fe6d651f481`.
- `scripts/verify_context_private_inbox.py`: 112257 bytes SHA256 `7b60bd91e5b32d910a70f8917729063afff527679dc83842bbff088ed6fc4391`.
- `docs/verification/context-project-audits/private-picker-disposition.md`: 8789 bytes SHA256 `dd511e73d4f077dfdeb7697e606843c6f9dbaeb2a16bf12f66c9fee05b93d511`.
- `docs/verification/context-project-operator-guide.md`: 5954 bytes SHA256 `91d9f04dd7aec1e1573a7e9636976afd4a6b9ec7fff42a51041dd2f965178549`.
- `docs/verification/context-project-audits/private-scope-final-sonnet.json`: 4889 bytes SHA256 `40af4885956ad1be11fd2ebe6f3c02259caba942ce115a02e256a2c325553e55`.
- `docs/verification/context-project-audits/private-context-sonnet.json`: 10776 bytes SHA256 `0be5b676230bd811620f923b8249f8bce6318b3fef46f783bcb3b31ac707f82f`.
- `docs/verification/context-project-audits/private-scope-correction-sonnet.json`: 4264 bytes SHA256 `819c8a0a2c82d5b57b0e9eaefabbf76ddbc4c8da58a9e7718586a23c504addd4`.
- `docs/verification/context-project-audits/private-drafts-final-sonnet.json`: 5593 bytes SHA256 `90c0cfbb98b8f54bb4a8e817a0eebc9929a81cb6817df24d59955c2eeb069e9a`.
- `docs/verification/context-project-audits/private-drafts-key-sonnet.json`: 5513 bytes SHA256 `983845182b8b0285fe22989ae6d788869c8814ec3ed6faef5f89220b5e46e3d1`.
- `docs/verification/context-project-audits/private-drafts-sonnet.json`: 5459 bytes SHA256 `f8fea9eba09b53ce72438341db3fe3b45f5d81acda689ae411e6702162cdec60`.
- `docs/verification/context-project-audits/private-requests2-sonnet.json`: 7370 bytes SHA256 `c6c7641a9ffd264534cca911bef55726b7fa61677f6d11198659e02790a7e146`.
- `docs/verification/context-project-audits/private-request-archive-sonnet.json`: 5392 bytes SHA256 `acd50f39a764f4e1f486a8be9bd54f420d14bfc686e391be87063caeff055e0b`.
- `docs/verification/context-project-audits/private-request-archive2-sonnet.json`: 4618 bytes SHA256 `460a4b478ce6786d1a3f647b1d440d838d933fa2acfb2fbfee95056806d470e5`.
- `docs/verification/context-project-audits/private-picker-delta-sonnet.json`: 4996 bytes SHA256 `38702084c746c2b13f788e1583a8fe51edc3c0ade0956cafbfb18914d8471814`.
- `docs/verification/context-project-audits/private-input-consumer-sonnet.json`: 6535 bytes SHA256 `80ffa2944d1e1b403262b9f3a35c187513e00c2d7aadefd5ff8de82d1a46fe08`.
- `docs/verification/context-project-audits/private-native-sonnet.json`: 7703 bytes SHA256 `6b800513d5f7c1e559992a2ea519634b773aff5d8ff5ec00ada1180d7c32de5e`.
- `docs/verification/context-project-audits/private-input-store-sonnet.json`: 4475 bytes SHA256 `f26727341d664430fc2f5b45dcb7f0d7ca82aae7baed448377e6d5b0f0ac7235`.
- `docs/verification/context-project-audits/private-requests3-sonnet.json`: 5557 bytes SHA256 `bf6dde9816836b113e2b556c0ad12b5205fa8fb8ff11eab7f0879b1d40ee5270`.
- `docs/verification/context-project-audits/private-requests-sonnet.json`: 6965 bytes SHA256 `c922d1dfe7961ecbbd922f15c5a8fbde24f9aefd02511b813e25cdb3b92cdbd7`.
- `docs/verification/context-project-audits/private-inventory-sonnet.json`: 6865 bytes SHA256 `5d6f0b406825ae4f830337103829984878beee1e41c717a74a0bd009520b7cb5`.
- `docs/verification/context-project-audits/private-project-snapshot-reaudit-sonnet.json`: 4693 bytes SHA256 `f457c643cc4642ee2de7475634187afb1e00be86eebfcc373b5372420bdd8f95`.
- `docs/verification/context-project-audits/private-picker-context-sonnet.json`: 4774 bytes SHA256 `db835ed42ad2c2c3f6061ee585a0c09bf0293aa8d2f261d575d774874ee690d4`.
- `docs/verification/context-project-audits/private-receipt-diagnostics-sonnet.json`: 5202 bytes SHA256 `75cf0727f40f1aa04b52984489ea17e63b3fdf50cb12be96b05030e76ed9d8f9`.
- `docs/verification/context-project-audits/private-readonly-final-sonnet.json`: 5047 bytes SHA256 `14b7b3f0dd069cd96cbf30fd8501378b97038c956725a6317cbc04e9ca08e6a5`.

Follow-up verified implementation is commit `6e968ddd763d95101b3620cf51d21e7bbb731214`; next commit is documentation-only.


## 2026-10-07 current-account archive metadata browser — partial P01 delivery

Mac mini local development, default-off private Context consumer. Explicit bounded filename/size-only archive view, scope pinning and reset/suspend protections; no vault-key/decryption, restore/replay, file deletion, tenant call or production activation. Modern LAContext interactionNotAllowed scalar lookup avoids interactive display credential fallback and legacy file reads. Detailed review limits in private-archive-browser.md. P01 stays IN_PROGRESS: verified archive contents, recovery/retention/key-loss remain incomplete.

osstack task_24a5b985; loop_b886b3d6-9fdd-438e-a5b5-f35473bdda77; run_208233f2-560f-4d69-a161-f1727d867c55. Final command exit0: isolated actual production consumer/client (2720 expect assertions, not cases), full native build, Ruff3scripts; diff check0. Earlier erroneous foreign-scope fixture failure retained NOT_PASS and corrected; no retrospective pass claim. Four raw scoped Sonnet reviews retained, actual canonical model claude-sonnet-5-5/provider firstParty verified; initial B1 context gap corrected, final no confirmed blockers only in supplied scope. Final noninteractive audit predates modern LAContext replacement; native build validates replacement, not real ACL prompt behavior.

Earlier synthetic English GUI showed own32byte row; account switch hid it and second-account scan was empty. Final heading/display-provider GUI recheck PENDING: Mac locked. Installed/signed client, Chinese GUI, second physical device and VoiceOver specialist NOT_PASS/DEFERRED. No final GUI screenshot claimed. Transient identity failure clearing volatile UI, synchronous metadata/Keychain reads, legacy scope support and ancestor/salt hardening remain documented debt.

Remote preceding head1d5cff6 completed7SUCCESS/mobileFAIL. New head CI must be assessed separately. Mobile dependency security gate retained; no merging/budget changes/production actions.

Final source SHA256 manifest:

- `macos/VoxLog/Services/ContextPrivateInbox.swift`: `726f883410b9d7af8425d88b14f5ee981b3ac673dde2367207d754e2bdc37a43`
- `macos/VoxLog/Services/ContextPrivateRequestStore.swift`: `f27bf554de9b9ec3608fba3d6c8eb71f9a2f0a5aea97d579754ae0d5c7dab5df`
- `macos/VoxLog/Services/InputBackupClient.swift`: `5601bf83eb205f8602242207f963bf9d537c1fe745036922e45143221f87053e`
- `macos/VoxLog/Services/KeychainService.swift`: `11d7eabcf03165453a2908ade839b89963cefed4d07b6690b2614715451b740e`
- `macos/VoxLog/UI/Chat/ChatWindowView.swift`: `1a3078233f67156a1cc3b690edad9a39da81ef3026074142ea04e399b165f383`
- `macos/VoxLog/UI/Chat/ContextPrivateInboxView.swift`: `b5d5a12eb80bad45a40e308ec649d6c41ab919781ac9dd809bef6b0f40ec0230`
- `scripts/verify_context_private_inbox.py`: `6195be3389be73e3429826897a14e27038c8ea3bc9d0b595631e85c009ab3766`
- `scripts/verify_input_backup_client.py`: `6ec022ed9b59ca5df64f654cf78968ae6141dc3405e632d2b9b3cc10e2646ee3`
- `scripts/launch_context_private_picker_gui.py`: `1d4703edcb16d29dc7dfbdcd2311088741a2cbdbe23ab67ad2d89be14aa4f358`

Functional archive-browser commit: `7e7d9e3d5579c0f3284cd4de3cdd9a9898dd48ff`. This evidence-only follow-up does not change verified source. Both commits are pushed together to avoid duplicate CI.


### Final LAContext and identity-transition follow-up, 2026-10-07

Final complete supplied modern LAContext call-chain audit retained in private-archive-final-lacontext-sonnet.json, scoped fix reaudit in private-archive-identity-transition-sonnet.json: actual sole canonical claude-sonnet-5-5/provider firstParty, neither is_error. No confirmed blockers within supplied scope, not release approval. AppState defaults verified; legacy ACL prompt suppression remains physical NOT_RUN. Nil-to-other captured owner now clears volatile input; nil-to-same preserves first input. Injected A/B/nil/no-fallback and salt-unchanged negative cases pass in final osstack task_e4e83ebf/run_b5aa6502-d437-43e8-9c42-3f83f22fbfbe (execution0/full native build0/diff0). GUI locked; staged scope-prefix hiding/per-render lookup performance remain limitations. Local batch held while preceding remote CI runs, no duplicate push. Next catalog P01 remains IN_PROGRESS, read-only corruption/key-unavailable diagnostics must distinguish unreadable key from damaged content without regeneration, deletion or replay; not yet implemented by this review batch.


2026-10-07 staged account metadata follow-up: current-owner reconciliation covers staged request/input/draft, archive review/undo/files, unsubmitted recovery, project catalog and frozen attribution as well as identity/pendingScope. Same-owner staged recovery preserved; different-owner state hidden without file deletion or transport. Sonnet5.5 source audit raw private-archive-staged-owner-sonnet.json identified catalog/frozen scope omissions, corrected afterward; final two-field addition independently verified, not reaudited. task_bb01bb3a/run_efec5b67-18c9-4428-9d5e-9ca47b404a1c execution0/native build0/diff0. Local-only held for related-feature batch; remote9c08983 completed7SUCCESS/mobileFAIL. All4PR remainOPEN; no approval/merge/deployment claim.


2026-10-07 P01 explicit archive fingerprint diagnostic: native per-row bounded ciphertext SHA256-vs-label check, no key/decryption/restore/replay/delete/network, current owner rechecked, mismatch preserves original. task_20689c43/run_7353a690-d9e7-4f71-9676-32eacfd4703a execution0 (synthetic matching noncipher/mismatch/foreign/path/owner drift tests + full native build), diff0; Ruff0. Actual Sonnet5.5 firstParty scoped audit raw private-archive-fingerprint-sonnet.json no store/model blocker but conditional UI accessibility finding; repaired per-file labels/identifiers/row containment, subsequent native compile0. Snapshot match explicitly not authentication/tamper/plaintext/delivery proof. Final GUI locked NOT_RUN, VO DEFERRED; sameUID/cross-process/coarse timestamp and read-time mutation test limitations retained. P01 remainsIN_PROGRESS.


2026-10-07 P01 archive-key diagnostic: explicit current-scope existing-key lookup, present32byte format vs missing vs invalid vs unavailable; no creation/replacement/decryption/recovery/replay/deletion. Strict Keychain may prompt only via explicit warned action; format-present not proof of correct key, missing query not proof of deletion. Initial task_9a2a492b FAILED due own edit during compile, retained NOT_PASS. Frozen production harness2744 expect assertions exit0; final task_73e3b96e/run_2feda787-d782-4d40-b460-58ae0bfaa3f7 native build/Ruff0/diff0; redundant native-only rediscovery of failed queue task noted, not another harness pass. Actual sole Sonnet5.5 canonical firstParty review no confirmed scoped source blockers; generation guard and UI query-meaning/spacing repaired independently after captured review. Keychain/UI real acceptanceNOT_RUN, shared global key/coarse point-in-time status, main-thread prompt blocking and nonUTF8 unavailable classification remain limits. No production activation; P01IN_PROGRESS for authenticated archive recovery and retention/publication.


## 2026-10-07 P02 weekly foreground isolation and progress audit

Local implementation: ContextWeeklyReviewView observes scenePhase and clears transient sources/draft whenever not active, preserving selected week only; foreground return requires explicit reload. Existing production model reset increments epoch and rejects late fetch responses. No send/export/persistence/tenant action. osstack task_5bcc6955/run_4a68d055-ed63-44c5-92a9-58d29bb87f33 weekly production synthetic harness + full native build execution0/diff0. Installed GUI/VoiceOver NOT_RUN/DEFERRED; Initial scenePhase-only acceptance superseded by the AppKit lifecycle follow-up below; no GUI pass. Local-only; no new CI scheduled.

All4remote PR82 e7eca2669b998e906e0e4b9c486ae3d969623ce4, PR83 f92760758cf7caf9b7ec21ec62f04b847f5904a3, PR84 aba479abac660acc3561597ce3aa7540bb35c2b0, PR85 48a9dd9024e5dc1d42b2578199ef4be48755d7ec have7SUCCESS/mobileFAIL at this snapshot, remainOPEN. Catalog36:4implemented/1live_verified/12in_progress/18not_started/1blocked; these statuses do not mean release completed.

Cost correction: the six earlier reports total USD1.6091316 at costBasis=list (model list-price estimates), not posted charges. The earlier USD90.914 GitHub Actions shared ledger was reported previously and is delayed; its current reconciled value and inclusion of other charges are UNKNOWN. Do not combine these categories into USD92.5231316 or infer a remaining balance. Safe local auth status confirms claude.ai/firstParty/Max; actual extra-usage charges remain UNKNOWN, not presumed zero. The USD100 authorization cap remains; no new Actions run or budget increase authorized by this correction. Existing authorized bounded Max CLI audits continue independently of Actions reconciliation.

Execution stopped between bounded heartbeat turns after completing small batches; no continuous code executor is currently installed or newly scheduled. This is a workflow limitation, not evidence that all work is externally blocked. Vox sole controller edits only codex/sidebar-groups in its independent worktree; primary checkout and otherworktrees protected. Mac mini snapshot16GB/free64%/load2.83 does not establish hardware saturation. Wiki/osstack ownership/locks and full cost ledger unverified; no inference of impossible parallelism from a shared host.


### P02 lifecycle and bounded draft follow-up — 2026-10-07 Asia/Shanghai

AppKit didResignActive/willClose/didMiniaturize notifications now complement scenePhase in the AppKit-hosted chat. Collapse suspends transient review; selected week survives, sources and draft clear, and reload is explicit. A visible clearing notice survives repeated suspend calls. Guarded private-set draft rejects stale editing callbacks; edits and generated drafts are limited to 300000 Unicode scalars, reject overflow without clipping or discarding prior sources/draft.

osstack task_cb5a4ab0/run_102b13a3-c97d-4b6e-943e-e965d136efd8 completed execution0 and diff0: isolated production-model regression harness (late fetch/editor, repeat suspend, reload, exact edit bound and oversized generation), full macOS build and Ruff. First bounded Sonnet audit weekly-foreground-sonnet.json confirms actual canonical claude-sonnet-5-5, firstParty, substantive host-delivery finding fixed by AppKit fallback. Its USD0.2286458 costBasis=list is an estimate, not an Actions or paid-usage receipt. Final combined audit timed out at120s, exit2; no substantive verdict/modelUsage captured, NOT_PASS. Do not call the final change audit-approved.

Limitations: app-wide window notifications conservatively clear even for unrelated windows; real notification delivery/installed GUI NOT_RUN, specialist VoiceOver DEFERRED. Epoch ignores late fetches but does not cancel transport or guarantee memory erasure. The scalar retention limit does not prevent TextEditor allocating incoming text. No production activation, tenant call, publication, data deletion or merge. P02 remains IN_PROGRESS. Changes held locally for a related batch; remote CI evidence applies only to its exact earlier head.


Milestone full SHA: `d17bf0f06c90ec7e2f8fe1889c434df57d97bea1` (local-only). Final bounded audit exit2/120s timeout remains NOT_PASS; no modelUsage or substantive final verdict available. Earlier Actions USD90.914 report exact source timestamp UNKNOWN; six prior list estimates and Max authentication are separate categories, actual incremental billing UNKNOWN. Next concrete P02 delivery: explicit source coverage status (not loaded / failed / partial / authorized query exhausted), shared between review UI and generated draft; exhausted query must never imply a complete work week. Local regression and native compilation precede any push.


P02 next delivery completed locally: explicit five-state coverage (notLoaded/loading/failed/partial/exhausted), bilingual review UI and literal Chinese draft disclaimer. Query exhaustion only means the currently authorized query ended, never complete work or verified outcomes. Omitted records keep partial state even without pagination; suspension clears coverage to notLoaded. osstack task_61ecb097/run_8f61165f-e48d-4f1e-bc0c-2d8f56b6c411: production synthetic model harness, full macOS build, Ruff execution0; diff0. No fresh audit claimed; previous final lifecycle audit remains NOT_PASS. GUI NOT_RUN/VoiceOverDEFERRED; source coverage is not a publication workflow. Next local development: cap generated weekly draft incrementally before allocating the complete derived draft while preserving originals on overflow.


Coverage functional full SHA: `189331a0269655436bcb3a0aa7f71d3125a64ee1`, local-only. Subsequent incremental draft construction checks each bounded source section against remaining scalar capacity before appending, avoiding a complete oversized joined derivative; source records remain untouched on rejection. osstack task_87f55615/run_71bf4198-74ce-4e49-8a2a-d7b143b1b75d production valid/oversized draft regressions and native build execution0/diff0. No new CLI audit or paid CI; same audit/GUI/release gates remain. Next local item: weekly source coverage regression for page-cap and zero-visible-source query exhaustion, then product review of per-project grouping without inferring code outcomes.


2026-10-07 host-entry correction: production `VoxLogApp.swift` declares the chat as SwiftUI `Window(id: "chat")`, not an AppKit-only NSHosting window. Earlier audit host claim lacked entrypoint context and is superseded; AppKit notifications are conservative additional lifecycle coverage, not proof the original scenePhase would fail. Focused one-time bounded reaudit includes full model/view/app entrypoint/regression harness and actual mounted owner-id excerpt. Prior120s timeout NOT_PASS retained. Historical Actions report source supplied by supervisor: read17:11UTC/latestitem16:18:31UTC, date UNKNOWN; this is not a live budget reconciliation.

Empty authorized query and page-cap coverage regressions: task_083e42f2/run_f5750240-df35-4cc6-b619-35d253ac0a08 isolated production harness/Ruff execution0/diff0. Empty exhausted query does not manufacture a draft; page cap still partial. Incremental generation functional SHA pending following commit.


Incremental generation full SHA: `6d06025c3b79cf28903590c7fc30e387035b82dd`; empty/page-cap follow-up full SHA: `ae2e0a7f7da1334d91e218d8ee8ac3c595b7ca93`. Both local-only. Fresh read-only GitHub snapshot: PR82e7eca2669b998e906e0e4b9c486ae3d969623ce4, PR83f92760758cf7caf9b7ec21ec62f04b847f5904a3, PR84aba479abac660acc3561597ce3aa7540bb35c2b0, PR8548a9dd9024e5dc1d42b2578199ef4be48755d7ec all OPEN/draft, each completed7SUCCESS/mobileFAIL. Snapshot does not validate later local changes. No push/CI/merge/release triggered.


Focused necessary-context audit also reached90s timeout, exit2; raw timeout status weekly-focused-timeout.json, actual modelUsage/canonicalModel/full verdict UNKNOWN. No valid final Sonnet audit obtained; NOT_PASS, not approved. No blind retry. Historical120s failure remains. Continue independent local verification/development; hold final audit/release gate. Next P02 product increment: deterministic counts grouped by explicit project+repository attribution, unknown attribution separate, no inferred ownership/outcomes or automatic publication.


P02 explicit project-count increment implemented: structured optional project+repository key prevents conflating different repositories in the same project; nil attribution remains separate. Counts reflect only loaded accepted input statements, never outcomes or inferred ownership. Suspension resets counts through cleared sources. osstack task_bc8f658a/run_05e4b9c3-925c-4b25-adfc-ea0accaae3f6 production grouped/unknown/split/clear regression + full native build + Ruff execution0/diff0. Source-only, audit finalNOT_PASS/GUI NOT_RUN/VoiceOverDEFERRED remain. Next concrete item: bounded grouped counts in the generated literal draft, then explicit source selection for reducing over-limit drafts without altering accepted originals.


Project-count full SHA: `cd0c80028b59efeb528ac63a44a76f2f28e132da`. Explicit weekly draft source selection implemented: toggle only existing loaded ids before draft generation, no auto attribution or original mutation; source counts remain loaded-input counts, draft declares selected/loaded count. All-excluded blocks generation. Oversized50-source fixture can explicitly exclude15, then create bounded35-source draft; late selection after draft is rejected, reset/suspend clears selection. osstack task_9f48bf05/run_c018e4ef-2514-4d95-83e3-5cf053ee4b72 production regression/full macOS build/Ruff execution0/diff0. No additional audit claimed, final necessary-context review remains NOT_PASS. GUI NOT_RUN, VO DEFERRED, all local-only. Next concrete step: review mutable editor/source-selection product ergonomics and safe explicit replacement without deleting original sources; publication and installed acceptance still pending.


Selection full SHA: `4913f1c4058f1ab03a5d98cb98b44df9b58901c1`. Explicit discard/reselect continuation: discard only volatile draft, keep loaded original sources and previous selections, allow deliberate source reselection then regeneration; no reload, save, send or history deletion. task_8071240c/run_d40e1502-a4af-43d5-9774-69d5e1b4c49d production preserve/reselect/regenerate regression + full native build/Ruff execution0/diff0. No final audit or installed GUI pass asserted. P02 remains IN_PROGRESS. Next independent local task: project/repository counts for explicitly selected sources in generated draft, including unknown attribution, within existing scalar bound.

Final verified local feature batch head: `6e3f58cad3de3a2a3e00530cfefc0be40b83b5e3`; subsequent documentation-only commit does not change tested source. Working tree clean after owned queue archival; no local tasks or auditors left running by this batch. Local implementation is reviewable but final audit NOT_PASS, installed GUI NOT_RUN, VoiceOverDEFERRED and mobile safety gate still block release/merge.


2026-10-07 selected-source counts now included in generated literal draft, using selected rows only and the same structured project/repository grouping. Unknown attribution separate; loaded UI counts intentionally remain all loaded inputs, draft header declares selected/loaded ratio. Group summary scalars included in existing300000 bound. task_8cc7bc28/run_a37649dc-c80a-4e4b-adb1-6ea2adb7d516 production regression/full native build/Ruff execution0/diff0.

Final necessary-context Sonnet review restarted once with sufficient300s bound, explicit claude-sonnet-5-5; model/view/actual SwiftUI host/test/mount supplied and SHA256 manifest weekly-final300-source-manifest.json retained. Prior timed-out children are gone; observed unrelated Claude cwdWiki left untouched. Target source frozen while reviewing; status RUNNING/NOT_PASS until substantive full verdict and actual modelUsage checked. No new CI, merge, production action or spending authorization increase.


Independent backend privacy continuation regression (outside frozen audit target): task_154b6abb/run_dafecee8-6687-4119-b627-36036087ee43,43 context-input tests/Ruff execution0/diff0.51 synthetic accepted rows, first50 returned while authorized, target revoked before continuation: remaining sources absent/omitted true/no-store; disabled member then401; store still51, no transport. This does not retroactively revoke cached first-page text: current weekly v1 protocol has no whole-query policy revision proof. Real-time invalidation of already loaded rows remains a limitation, and exhausted query is not an authorization snapshot guarantee.


Valid300s-bounded final source review completed in110.587s at frozen manifest weekly-final300-source-manifest.json. Raw weekly-final300-sonnet.json: is_errorfalse; sole modelUsage/canonicalModelclaude-sonnet-5-5/providerfirstParty; full substantive verdict no model/lifecycle/limit blockers. Scope is static only, not GUI/release approval. USD0.2989918 costBasis=list is model-price estimate, not posted Actions/Max charge. Prior120/90timeouts remain historicalNOT_PASS, not erased.

Disposition: floating voice panel usesorderOut, notclose; retainedScopeKey includes endpoint+tenant/openId+backupendpoint+target+configurationrevision. Actual Package.swift tools6.2 sets production swiftLanguageModev5, so harnessv5 is consistent; full native view build separately passed. Native transport uses streamingURLSession.bytes and rejects beyond4MB before accumulation. Mid-draft server revocation is not detected/whole-query policy revisions absent; no retrospective clearing guarantee. Window notifications remain conservative across allwindows; manual TextEditor copy ungoverned, foreground loss releases strings but does not securely erase. Installed GUI/TextEditor overflow/screenlock/VoiceOver NOT_RUN/DEFERRED.

Nonblocking hardening after that review: draftEpoch captured by TextEditor binding rejects old-editor callbacks even after recreation, selection checkbox moved outside combined text accessibility group, English spacing fixed. task_b6bbfe05/run_636f7c96-1bb4-405c-b8a2-ab09d1457da2 production stale-epoch regression/full native build/Ruff execution0/diff0. New source manifest weekly-editor-final-source-manifest.json frozen; targeted final repair reaudit RUNNING, not yet a verdict.


Final repair review COMPLETE: weekly-editor-final-sonnet.json, is_errorfalse, sole modelUsage/canonicalModelclaude-sonnet-5-5/providerfirstParty. Full substantive verdict: no blockers; static approval in supplied model/view/lifecycle scope, confirms epoch repair, selection/count bounds and separate checkbox accessibility. SHA256 manifest still matches final tested source at `d1694207265c0a277854cd0ff1794b6cd6ac1af5`. USD0.2819458costBasis=list is a separate price estimate, not posted Actions/subscription charge. No source changed after this final audit. Prior failures retained; current scoped review now valid, broad release/GUI/VoiceOver acceptance unchanged.

Retained nonblockers/debt: notifications across unrelatedwindows may clear edits; TextEditor rejected-paste display resync needs GUI; model load permits programmatic paging during draft though UI disables; unsaved editing intentionally clears on foreground loss; tests do not exercise SwiftUIBinding or actual notifications. Keep these open rather than claiming completeP02. Macmini taskMD and operator acceptance guide updated; independent backend43tests and full native/Ruff/diff evidence attached. All local, noCI/push/merge/deploy/new scheduling. Next local implementation: model-level no-paging-during-draft invariant with regression; source mutation must invalidate this exact final manifest and get separate verification/disposition.


2026-10-07 post-audit no-paging invariant: model load now refuses while hasDraft, not merely disabled UI. task_42089705/run_3373d74d-721c-44cb-a301-09b2dfd3cfdc production regression proves no transport/no draft or epoch/page changes while editing; explicit discard permits continuation and subsequent read failure still clears original visible sources. Full native build/Ruff execution0/diff0. Prior valid Sonnet review remains bound to d169420, this single guard and regression are independently verified after review, not falsely covered by its manifest. No mid-draft server permission revalidation claimed. Next local step: cancellable weekly read lifecycle, preventing abandoned transport from completing after foreground clearing, with production cancellation regression.


No-paging functional full SHA: `74562239509fbbf495d652c38d20a94d5240cb90`. Next cancellable-read implementation: ownedTask+UUID identifies completion, reset/suspend cancels and forgets pending task, explicit UI cancel clears temporary sources. task_9063790b/run_6ae56263-efe4-4f02-b148-926daa0a960f production cancellation/restart regression+native build/Ruff execution0/diff0. Cancellation cooperative: generation still rejects late noncooperative results, no guarantee transport byte zero or memory erasure. Exact necessary source frozen in weekly-read-final-source-manifest.json while300s-bounded actualSonnet review runs. Prior valid audit remains bound to priorcode, not reused as new-code pass.

Remaining assistant-deliverable product candidates: P02 explicit reviewed draft output with action-time owner validation (local clipboard only, no automatic publication), P01 authenticated archive recovery/retention requires separate safe spec, U06/07 depend on PR84 cache/runtime APIs and signing spike for release. Human-gated: S00upstream compatible mobile patches; C01sign/release; T01named secondmember/device; F00–03individual real-tenant authority; Q00installedGUI/Q01microphone; R02offhostkeycustody/R03alertrecipient. These gates do not block all local code and must not be mislabeled as entire project external-blocked.


Cancellable-read first review weekly-read-final-sonnet.json returned a real cancel-before-start blocker. Sole actualmodelUsage/canonicalclaude-sonnet-5-5 firstParty, USD0.2834218costBasislist estimate, not posted charge. NOT_PASS for that source. Fixed task-body cancellation/readID guard, load-entry cancellation, beforefetch cancellation/generation pin; no-yield start/suspend/restart test proves oldfetch0 and newfetch1. task_024ee36b/run_e0cf7889-5c5e-4b82-a393-0911ee85c137 production regression/full native/Ruff execution0/diff0. Prior failure retained.

P02 explicit user-reviewed draft output now implemented via local clipboard button: action-time owner+draftEpoch/text snapshot pin, no automatic send/backup/export file. Exact authored draft copied on successful writer; writer failure retains draft. Identity mismatch/throw/epoch drift writes nothing and clears volatile sources/draft. Native UI explains clipboard persistence and unverified outcomes. task_348c0352/run_160baf0e-679f-4f19-a56d-6aced90e47d6 production injected-writer regression/full native/Ruff execution0/diff0. Real clipboard/installed GUI NOT_RUN. New combined exact manifest weekly-copy-final-source-manifest.json frozen for bounded300sSonnet review, RUNNING/NOT_PASS until complete verdict checked.


Combined final copy/cancel source review COMPLETE, full verdict no blockers: weekly-copy-final-sonnet.json soleactualmodelUsage/canonicalclaude-sonnet-5-5 firstParty, is_errorfalse. Exact manifest matches tested functional SHA `50420be9a0f0d21778d4590abe8b05f39b18e4b2`. Previous cancel-before-start blocker preserved and now confirmed fixed. USD0.3176138costBasislist estimate separate from posted Actions/Max charges, no budget increase. Final clipboard/actual cancellation/notification GUI NOT_RUN, VO DEFERRED, no broad release pass. Nonblockers retained: cancelled-before-start notice may be absent, allwindowclose clears edits, failing platform clipboard write may already clear previous clipboard, transient identity verification failure clears unsaved edits, 500-row nonlazy render and scope-policy revocation debt.

P02 local review/output chain now has source selection, coverage, counts, editor epochs, explicit copy, cancel and guarded pagination plus actual final staticaudit; production/publication/durability remains incomplete. Next larger independent product deliverable: evaluate PR84 native offline model import UI using its existing verified ModelStore APIs, leaving PR82 source frozen and preserving sole-writer/local-only constraints. U06 background resumable downloads/signature/release still separate tasks, not claimed done by import UI.

## 2026-10-07 · PR84 native offline import UI (local only)

PR84 local `b7984ec`: settings directory picker imports a previously downloaded pinned Qwen model off the UI thread, fully verifies and atomically publishes the first Components root, reuses an accepted verified cache, preserves source files and legacy discovery on failed first import. No download, provider switch or ASR activation occurs. Parent lock and exclusive rename prevent overlapping GUI publication. osstack task_3caaf3f5/run_2e980e78-fa0c-4fe0-86c7-c0806ddb7c74 passed production tiny-fixture importer regressions, existing manifest harness, native build, Ruff and diff check. Two earlier failures retained (assertion compilation and noncanonical synthetic path); production guards were not weakened. Post-audit error mapping corrections separately passed importer harness/native build/diff check.

Actual bounded Sonnet5.5 firstParty audit: canonicalModel/modelUsage match, is_error false, static no-blockers for frozen pre-follow-up snapshot; list estimate USD0.2309198, no inferred paid receipt. Error mapping findings corrected afterward; exact final follow-up not re-audited. Details: PR84 docs/verification/native-offline-model-import.md. Real GUI, VoiceOver, full model installation, power interruption NOT_RUN. Settings closure does not cancel the detached import; crash staging cleanup remains debt. U04 stays IN_PROGRESS. This delivers an offline component UI portion; U06 resumable trusted downloading remains NOT_STARTED. No production deployment, GitHub push or CI run triggered; all release/second-device/signing gates remain.

PR84 follow-up: standard App builder now runs a non-destructive known loose-weight/Models-directory guard before signing. osstack task_39d5db68/run_50108d6d-f369-4ddb-8a46-382f24ce0a9d passed two isolated fixture tests, shell syntax, Ruff/diff checks. Actual Sonnet5.5 firstParty canonical/modelUsage result has no blockers in attached code, source unchanged; list estimate USD0.1592798, not paid receipt. Follow-up includes final offline importer/UI error mappings but omits dependencies already covered by preceding complete audit/compile. Known formats only; opaque archives, arbitrary symlinks, staged DMG inspection and real release not verified. U07 remains NOT_STARTED for the full split-media/bridge milestone; this is only a packaging guard. See PR84 docs/verification/standard-app-model-separation.md. No upload, installation, activation, merge or new CI triggered.


PR84 `c8d36b2f1ee921e78b9befbaf9cb96dc38aac401`: standalone pinned model-only directory CLI (`media`), actual fixture CLI media JSON -> import -> verify success, and production native-importer bridge. No network/App/runtime copied or trusted external manifest accepted. osstack task_8d9d479b/run_d4d2a174-ebc7-4f3d-a4fd-bd1e0643a4d7 and task_a25ec173/run_9faf9f31-1341-4512-aae1-a4da84260ce4 passed. Subsequent verify success/location regression passed; 14 related Python tests also passed. Complete Sonnet5.5 dependency audit found no trust blocker but three delivery blockers; fixture CLI success, ownership/space and canonical-path documentation addressed. Scoped follow-up confirmed two closed and requested verify success/green evidence, now independently verified (not re-audited). Actual firstParty/canonical model evidence, USD0.2141058 and USD0.0930898 list estimates separately retained, not paid receipts. Workflow SDK invocation updated/YAML parsed, no push/new CI. U07 IN_PROGRESS for directory bridge only; dependencies/signing/runtime split/notices/real media remain. VoiceOver DEFERRED; actual GUI/full-model release NOT_RUN. See PR84 standalone-model-media.md. No real models installed/deleted, production activation or GitHub upload.


## 2026-10-07 · U06 opt-in downloader and persistent native component job

PR84 local `215c33eb7befdee01f7fdf1ae078c18dcdd0a209`: user-entered HTTPS mirror with pinned compiled catalog, bounded bulk URLSessionDataDelegate transfer, no trusted server manifest, redirect refusal, body size/hash validation, cancellation and owned temporary cleanup; native explicit download/import/cancel controls. ModelComponentJob owns worker/completion/state beyond settings lifetime; current views observe completionRevision. Safe missing model permits download, valid cache suppresses it, unsafe/hash errors reject; conservative source+import capacity checked first. No real mirror/download/install or automatic ASR startup.

osstack task_7a16bdf9/run_36492c79-aaee-4f31-a4d9-d74db92a4a1b initial pass; audit then exposed four blockers. Repaired task_3fcf988b/run_e81dc6a3-22c8-4e05-8a9c-7fd66e72f269 and final task_50b9e6b7/run_a5892ccf-50fc-4785-9ce6-053cffbec1b7 passed actual synthetic URLProtocol status/encoding/size/hash/redirect, stalled-body cancel, owner duplicate/cancel/success completion, absent/valid/corrupt preflight and impossible-capacity-no-HTTP cases; offline import/media CLI bridge, native build and Ruff/diff. Redirect event initially timed out, corrected by immediate terminal refusal. Final asynchronous cancel recommendation additionally passed harness/build/Ruff; explicit continuation type compile failure corrected. All temporary test data isolated; GUI recreation is compile/static evidence, NOT_RUN in real UI.

Actual complete-source Sonnet5.5 firstParty canonical/modelUsage evidence: initial four-blocker review USD0.3046958 list, repaired conditional review USD0.3402678 list, final bounded disposition USD0.2721018 list. No remaining stated F1/F2/F3 trust/integrity blocker at scoped disposition; no release approval. Small final asynchronous-cancel change was independently tested after that frozen review, not re-audited. Estimates are not subscription charges and are not combined with posted Actions receipts or asserted as budget balance. No new CI/push/production activity. VoiceOver remains DEFERRED; real throughput/TLS/pre-header interruption/diskfull/multi-process capacity/crash sweep/resume/signing/installed acceptance remain. U06 IN_PROGRESS; full release incomplete. Details in PR84 docs/verification/pinned-model-download.md.


### 2026-10-07 model-media local delivery and durable audit evidence

PR84 local full SHA `e451d875c18c892ed0f0d0228a06c3d8c9e6aeeb` (preceding transport tests `5050655742c8378297247454938324c9847db06e`). Worktree is clean after local commit; no push, CI, merge, installed-App modification or production action. Original three downloader review JSON responses, full verdicts and frozen manifests now reside in PR84 `docs/verification/component-updates/pinned-download-audits/`; the current-source index explicitly marks later production cancellation changes and test-only changes outside the final frozen review. Historical blockers and failures are retained, not rewritten as passes.

Optional manual model archive now performs pinned CLI staging, ordinary-file private packaging and exclusive atomic final-name publication. osstack task_3e00f89a/run_4a0db1f5-dabc-47d6-8b72-540e1fee8fc0 passed eleven fixtures and Ruff/diff. Actual isolated fixture CLI stage→archive→manual extraction→receiving import passes; production catalog unchanged. Actual Sonnet5.5 firstParty review found swallowed directory-scan B1, repaired; final review closes B1 with no remaining scope blocker. Full original verdicts and final source hashes are committed under model-media-audits. Initial archive review lacks a frozen input manifest, explicitly documented. Static audit is not runtime execution or release approval; list cost estimates are not paid receipts.

U07 remains IN_PROGRESS. This transport helper does not alter T06's no-ZIP download rule or complete T07's signed byte-identical App/OfflineAssets DMGs. Real mirror/model, installed GUI, physical devices, notice completion, Developer ID and Finder replacement remain NOT_RUN; specialist VoiceOver DEFERRED. No claimed task-count reduction or all-work-blocked conclusion.


2026-10-07 T07 verification prerequisite: PR84 local `d468fb0850e181fed7e01ac329a1c937d677f880` adds a read-only complete App payload comparison, rejecting escaping/absolute links, special entries, scan failure, payload/mode mismatches and the same-copy vacuous pass. osstack final run_7328cd48-5151-4f71-b903-527e98819cfc passes 26 combined packaging fixtures and Ruff/diff. Full actual Sonnet5.5 firstParty no-scope-blocker verdict and frozen manifest are committed; later distinct-copy guard/regressions are explicitly independent validation, not retroactively audited. CI test selection configured but not pushed/run. Legacy offline builder still modifies/re-signs/bundles weights, so not a completed T07 producer; signed runtime-complete App/OfflineAssets DMG and actual Finder/device flow remain pending. U07 status/task counts unchanged; no real App, model, data or production changes.


2026-10-07 U07 producer local full SHA `2688ff338d01f58bc45845349e8ad6c128958d8f`: new App-external model staging producer and create-only DMG renderer; original legacy builder untouched. Standard App build embeds the same compiled catalog identity before signing; split producer requires matching owned CLI receipt and uses ditto to preserve copy metadata. Completed marker binds App and model snapshots, and renderer rejects stale snapshots. Actual osstack task_648c7a94/run_dd03d7b3-6602-4acc-b24d-8b07a94b9fc8 passes42 fixtures, real compiled tiny CLI/producer and xattr preservation, tiny real hdiutil create/read-only mount/payload verification/confirmed detach;23 affected release/runtime tests also pass. Full Sonnet5.5 firstParty original/final verdicts and source manifests committed. Original3blockers repaired; final renderer claim naming blocker corrected by the offered narrow field rename, subsequently independently tested (not retroactively re-audited). No full-volume, signature, runtime, real model or device pass claimed. Standard builder still lacks Qwen helper; next local task is common-App preparation with supplied trusted runtime before signing. U07 stays IN_PROGRESS; noCI/push/merge/deploy/real data changes.


### Common-App staging evidence — 2026-10-07 Shanghai

Local PR84 HEAD `ba0c5797fe38e2ebfe70ce196a3e87f8fa13018a`: common-App preparer binds final helper bytes, catalog and notices, refuses partial/stale preparation; 62 packaging tests plus actual compiled synthetic preparation→split chain passed (osstack task_f0efbe0f/run_74703776-d6b7-4aa4-82c5-8eb9bdeaed59). Complete original/final Sonnet5.5 verdicts, frozen manifests, final source hashes and explicit post-review differences are committed under component-updates/common-app-audits in PR84. Post-review permission/catalog guards and signing fixture were independently tested, not re-audited. Tiny ad-hoc helper-first then outer-App signing preserved helper SHA and passed strict nested verification without executing App/helper; this is mechanics only, not production trust. No push/CI, installed App change, release, tenant call or real data migration. U07 remains IN_PROGRESS; Developer ID/notarization, helper provenance/licenses, real model/runtime and receiving-device GUI/VoiceOver acceptance remain. Task counts unchanged.


### P01 authenticated archive GUI code — 2026-10-07 Shanghai

Local core HEAD `baee2abefb951b804f74f4bfe34cf5887f2edde9`, mounted consumer/UI HEAD `cbb5ab8845339518e2a2ff587cb3e00357a868cd`. Explicit selected-file authentication verifies SHA, original-scope GCM and request schema without restoring/sending/plaintext exposure. Key/fingerprint/authentication execute off main actor under one retained lease; identity/reset/rebrowse invalidates stale results. 2770 synthetic native assertions plus SDK26.5 build, Ruff/diff passed via task_479c5962/run_d7ca47e4-0e64-47e2-b2c8-c4ca5c981a7d. Full actual Sonnet5.5 initial and final scoped reviews/manifests retained; original fingerprint/AAD fixture and UI main-actor issues repaired. Post-review status-only UI was independently compiled, not re-audited. Initial default-SDK SwiftUI macro failure and corrected explicit-SDK success documented. GUI NOT_RUN, VoiceOver DEFERRED; real Keychain, strictSwift6, older-generation restoration, retention/reclamation remain. P01 IN_PROGRESS;36-task counts unchanged. No push/newCI/release/production/tenant/userdata mutation.


### U06 complete-file reuse and progress — 2026-10-07 Shanghai

Local PR84 checkpoint code `c4b8217c402ed19b8165cca860e05a3ec2af3268`; final combined progress/code HEAD `b406b1ce43140be2620b107c68363b083712e8f1`. Stable mirror/catalog checkpoints rehash completed files after interruption; incomplete files restart byte-zero. Bounded4 retained jobs/128 entries with admission/job leases; accepted importer cleanup removes only reverified owned model bytes, unknown/crash files preserved. Current-attempt received/reused/verified counts are inline, installation caveat explicit, callbacks token-fenced/coalesced. Checkpoint osstack task_4cc60b41/run_a4a38010-8323-4ea2-a7bd-d31a6cdbcf6b passed downloader fixtures+95model checks+SDK26.5build/Ruff/diff; progress task_0c1087e4/run_a2f2087e-d469-452a-af61-28a0fd4c5f41 passed counters/stale callback/burst harness/build/Ruff/diff. Initial actual Sonnet5.5 checkpoint findings repaired, final complete review timed out120s: NOT_PASS with modelUsage unknown. Separate actualSonnet5.5 firstParty final scoped mailbox/token verdict no blockers, full verdicts and final SHA manifests preserved; it does not retroactively approve lifecycle. No source change after final progress review. U06 IN_PROGRESS,36-task counts unchanged. Real background downloadTask URLSession identity/reconnect/resumeData/206/416/ETag, slow-network/system termination/force-quit, signed installedGUI and real model/mirror remain pending. VoiceOver DEFERRED. No new push/CI/release/production/tenant/userdata mutation.

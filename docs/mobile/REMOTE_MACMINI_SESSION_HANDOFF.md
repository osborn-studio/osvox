# Vox Agent：Mac mini 远程续作交接

**用途：** 将当前 iOS Internal TestFlight 工作从 MacBook Pro 本地工作区迁移到 Mac mini，并由 MacBook Pro 上的 Codex Desktop 通过 Remote SSH 继续开发、审阅与管理。文件同时定义 Codex 与 Claude 协作的单一事实来源、写入边界与交接方法。

**交接创建日期：** 2026-09-13（Asia/Shanghai）

**已记录的账户/配置快照日期：** 2026-09-04
**真实状态：** HOLD。代码和 EAS 基础配置已准备；私有 HTTPS origin 尚未决定和验收，未实际生成签名 iOS build，未上传/处理 TestFlight build，未完成 iPhone/iPad 真机证据。

这是一份续作说明，不是发布完成报告。不要把“已准备”误读为“已 TestFlight 发布”。

## 0. 控制权、范围与不可逾越的边界

本次只继续 **Vox Agent iOS Internal TestFlight** 候选版本。未来 macOS 产品计划使用不同的产品/Bundle identity（规划为 com.osborn.voxagent），需要独立的 App Store Connect record 和签名决策；不要为了“同时做 macOS”修改当前 iOS record 或 com.voxagent.companion。

以下边界适用于人、Codex、Claude 和自动化：

- 用户可见产品名是 **Vox Agent**；既有 VoxLog Swift 模块、路径和持久化标识是兼容性资产。
- 绝不卸载、覆盖、迁移或停止用户正在使用的旧 VoxLog 安装及其数据。
- 绝不把 engine 的 18900 端口直接暴露到公网。
- 不提交、复制到聊天、issue、PR、日志或截图的内容包括 Apple 密码、2FA、恢复资料、支付或法定身份信息；Expo token；App Store Connect API key；.p8、.p12、证书、provisioning profile、私钥；工作区 credential；QR payload；conversation capability；原始音频、转写/翻译、prompt、memory body、完整私有 URL、设备 UDID/序列号或广告标识符。
- EXPO_PUBLIC_* 会被编译进客户端，不能放 token、密码或其他秘密。即使 origin 不是 credential，也不要在公开 PR、issue 或截图泄露真实的私有主机名。
- Apple 登录、2FA、Expo 登录及所有付款/法律确认只由账户拥有者在自己的浏览器或设备完成；agent 不索取、记录或代填凭据。

任何一项发生冲突时，立即停止当前动作，保留最小化、去敏的错误证据，再报告 owner；不要猜测替代账号、团队、Bundle ID 或网络入口。

## 1. 当前已验证的事实与仍未完成的门槛

### 已验证

| 领域 | 已确认事实 |
| --- | --- |
| Git 基线 | origin/main 包含 PR #70 的合并提交 963c79b；本文件写入前的工作分支 HEAD 为 43248fb。 |
| 当前分支 | 交接源快照中为 codex/tfi-14-15-testflight-build，领先 origin/main 3 个本地提交且尚无同名远端分支；本文件提交后必须 push，再由 Mac mini fetch/track。每次会话均以实际 upstream/status 为准。 |
| 三个本地提交 | 77ac0d4（Expo SDK 57 依赖对齐）、d0b2ddb（EAS iOS TestFlight 配置）、43248fb（已审计的依赖 lockfile 修补）。 |
| iOS 应用 | 名称 Vox Agent；Bundle ID com.voxagent.companion；SKU voxagent-companion-ios；iPhone/iPad 均受支持（supportsTablet: true）。 |
| Apple 团队 | Apple Developer Team ID：649N58ZGKX；Individual membership；团队身份已在 Apple Developer Account 验证。个人 Apple Account 不是签名时选择的 Team ID。 |
| App Store Connect | iOS app record 已创建：Vox Agent，numeric ID 6808531206。不要重复创建，也不要把它改成 macOS app。 |
| Expo/EAS | Expo owner osbornhello；项目 @osbornhello/voxagent-companion；Project ID fc02b99c-538c-42b6-862b-cf0b4c4b8a4a。 |
| EAS production profile | store distribution、remote credentials、remote auto-increment，见 mobile/voxagent-companion/eas.json。 |
| 测试模式 | EAS production environment 已设置 EXPO_PUBLIC_VOX_DEMO_MODE=false。 |
| 支持与隐私 | 反馈/incident owner：gilberthello@126.com；隐私政策：<https://vox-agent-privacy.gilberthello.chatgpt.site>。 |
| 历史验证 | 2026-09-04 快照中 mobile fixtures/typecheck/tests、expo-doctor（21/21）和 production EAS config 均通过；迁移后必须重跑相关检查，不能把历史绿灯当作当前证据。 |

### 尚未完成，且会阻塞首次正式 build

| 门槛 | 当前状态 | 正确动作 |
| --- | --- | --- |
| 私有 engine origin | 未选择、未写入 EAS | 先决定可被测试 iPhone/iPad 访问的私有 HTTPS origin；仅保存到 EAS environment。 |
| 私有 conversation origin | 未选择、未写入 EAS | Internal TestFlight 可先与 engine 使用同一 private HTTPS origin；未来公网 guest QR 才单独设计严格 allowlist ingress。 |
| Apple 分发凭据 | EAS remote 签名策略已配置；首个 build 的团队确认、certificate/profile 实际记录尚未产生 | owner 在 EAS 提示时确认 649N58ZGKX，让 EAS 最小化创建/复用；不要导出私钥或反复创建证书。 |
| EAS build / iOS build number | 不存在 | origin、签名和 native review 通过后，手动启动首次 production build。 |
| App Store Connect processing | 不存在 | 首个 EAS artifact 审阅后再手动 submit，等待 Apple 完成处理。 |
| TestFlight group / feedback 回信 | 不存在 | 已处理 build 后创建仅限内部的 group，并用不同邮箱测试收取与一次回复。 |
| 真机证据 | 不存在 | 用同一已处理 TestFlight build 在具名 iPhone 与 iPad 上完成矩阵、诊断扫描和 correlation。 |

**首要结论：** 现在不能直接运行 EAS build。第一步不是“上传”，而是确定并验证私有 HTTPS topology。

## 2. 文档优先级与必读材料

新的会话开始后，先在实际 Mac mini checkout 根目录依序完整阅读：

1. [AGENTS.md](../../AGENTS.md)；
2. [CLAUDE.md](../../CLAUDE.md)；
3. 本文件；
4. [原始 MacBook TestFlight 手册](HANDOFF.md)；
5. [TestFlight metadata source](TESTFLIGHT_METADATA.md)；
6. [Internal iOS TestFlight plan](../product/2026-07-26-ios-internal-testflight-plan.md)；
7. [P3.3 conversation ingress contract](../security/p3.3-conversation-ingress.md)；
8. [TestFlight support and diagnostics runbook](TESTFLIGHT_SUPPORT_RUNBOOK.md)；
9. [real-device runbook](REAL_DEVICE_RUNBOOK.md) 和 [conversation-device runbook](CONVERSATION_DEVICE_RUNBOOK.md)。

旧手册与当前配置冲突时，依以下顺序决策：

1. 当前 checkout 内的 app.json、eas.json、package-lock.json 与 Git 历史；
2. 本文件第 1 节“当前已验证的事实”；
3. TESTFLIGHT_METADATA.md；
4. HANDOFF.md 的流程性要求。

特别注意：旧 HANDOFF.md 中“没有 EAS 项目/没有 App Store record”的历史描述已被本文件第 1 节取代；旧文件的安全、测试、rollback 和 osstack 流程仍然有效。

## 3. Git 交接：先让 Mac mini 看得到同一提交

当前分支只在原 MacBook worktree，不能凭空在 Mac mini checkout。先在 MacBook Pro 的**正确 worktree**核验后推送；这会传递 Git commit，不会上传本机 credential、Xcode Keychain 或未跟踪 build artifact。

### 3.1 MacBook Pro：确认并推送

在原 TestFlight worktree 中执行。不要在旧 main worktree 或不明目录执行。

~~~bash
git rev-parse --show-toplevel
git status --short --branch
git log --oneline origin/main..HEAD
git diff --check
git push -u origin codex/tfi-14-15-testflight-build
~~~

预期是该分支出现在 GitHub，但 release secret 不会随之出现。若 git status 显示不是本文件的未知改动，先停止并逐项确认归属；绝不以 git add . “顺带解决”。

### 3.2 Mac mini：新目录、干净 checkout

下面的 <REPO_ROOT> 是 Mac mini 的真实目录，故意不写死为 MacBook 路径。repository 可 clone 到任何有足够空间、受 owner 控制且受备份策略保护的目录。2026-09-13 推送时 GitHub 已提示旧 gilosbornhello/vox-agents 地址迁移；请使用新的规范地址 osborn-studio/osvox，而不是依赖旧地址的重定向。

~~~bash
git clone https://github.com/osborn-studio/osvox.git <REPO_ROOT>
cd <REPO_ROOT>
git fetch origin --prune
git switch --track origin/codex/tfi-14-15-testflight-build
git status --short --branch
git log --oneline --decorate -6
git merge-base --is-ancestor 43248fb HEAD
~~~

若已存在 clone，不要覆盖它；改为确认 remote/分支后更新：

~~~bash
cd <REPO_ROOT>
git remote -v
git remote set-url origin https://github.com/osborn-studio/osvox.git
git fetch origin --prune
git switch codex/tfi-14-15-testflight-build
git pull --ff-only
git status --short --branch
~~~

git merge-base --is-ancestor 的零退出码说明历史基线存在。首次启动新会话时，应记录**当前** HEAD，而不是假设永久等于 43248fb；本文件自己的 commit 会让它前进。

### 3.3 每次远程会话的目录证明

Codex 或 Claude 运行任何写入/构建命令前，先运行：

~~~bash
pwd
git rev-parse --show-toplevel
git branch --show-current
git status --short --branch
hostname
~~~

只有输出同时证明“Mac mini + <REPO_ROOT> + codex/tfi-14-15-testflight-build”时才允许继续。MacBook Pro 的本地目录是历史来源，不是远程执行目标。

## 4. MacBook Pro 控制 Mac mini 的 Remote SSH 方式

OpenAI 的 Codex Desktop Remote SSH 会从 SSH configuration 发现主机，并可在远端像本地一样创建项目、运行 task 和终端。官方说明见 [Work with Codex from anywhere](https://openai.com/index/work-with-codex-from-anywhere/)。界面文案可能随版本改变，因此以下以可验证的连接结果为准，而不是依赖某个按钮名。

### 4.1 先建立普通 SSH，再在 Codex Desktop 选择该主机

由 MacBook owner 在 ~/.ssh/config 建一个清晰别名，例如：

~~~sshconfig
Host vox-macmini
  HostName <Mac-mini 的 LAN 或 Tailnet DNS 名称>
  User <Mac-mini 的 macOS short name>
  IdentityFile ~/.ssh/id_ed25519_vox_mini
  IdentitiesOnly yes
~~~

仅使用 owner 控制的 SSH key 与 host fingerprint 验证；不要把 SSH 密码、私钥或 host token 发到聊天。连接前在 MacBook Terminal 验证：

~~~bash
ssh -G vox-macmini | sed -n '1,80p'
ssh vox-macmini 'hostname && sw_vers && git --version && node --version'
~~~

随后在 MacBook Pro Codex Desktop 中选择 Remote SSH host vox-macmini，并以 <REPO_ROOT> 建立/打开项目。完成后，在该远程项目的新 task 里运行第 3.3 节的目录证明。若 Codex Desktop 没有发现主机，先解决普通 ssh vox-macmini 与 ~/.ssh/config，而不是复制 repo 或把 Mac mini 端口公开。

### 4.2 远程执行模型

~~~text
MacBook Pro                         Mac mini
───────────                         ─────────
Codex Desktop（控制/审批/审阅） ─SSH→ Codex task + terminal + Git checkout
浏览器内 owner 登录 Apple/Expo          Node, npm, Xcode, uv, EAS CLI, engine
                                      <REPO_ROOT>/vox-agents
~~~

- 文件、Git 修改、build 和工具链必须发生在 Mac mini 的 <REPO_ROOT>；MacBook 只负责操作和审批界面。
- Apple/Expo 的浏览器 owner action 可在 MacBook 完成，但 CLI 认证状态须在**实际运行 EAS 命令的 Mac mini**重新确认。不能假设 MacBook 的 Keychain/Expo CLI session 自动复制。
- 使用 Codex 的安全 relay/Remote SSH；不要为远程管理把 SSH、engine 或 credential service 暴露到公网。
- 跨机器代码传递使用 Git commit + remote，不复制整个 worktree、node_modules、Keychain、.env 或 build artifact。

### 4.3 Mac mini 最小工具链检查

在确认 <REPO_ROOT> 后运行以下只读/可重复检查，再安装缺失工具：

~~~bash
xcode-select -p
xcodebuild -version
node --version
npm --version
uv --version
git --version
npx eas-cli --version
~~~

工具版本会随系统更新；快照中 eas-cli 为 23.2.0，但这不是永久强制版本。若 Xcode command-line tools、Node、uv 或 EAS CLI 缺失，记录实际错误/版本并让 owner 决定安装；不要用未知第三方安装脚本或全局 token 绕过它。

## 5. Mac mini 的可复现准备与基线验证

### 5.1 安装依赖

在干净 checkout：

~~~bash
cd <REPO_ROOT>
npm ci
uv sync --extra dev --extra mcp --extra asr
cd mobile/voxagent-companion
npm ci
~~~

不要使用 npm install --omit=dev 后把测试失败归咎于项目；mobile typecheck/test 需要 dev dependencies。不要运行 npm audit fix --force：它可能绕过项目锁定的 Expo/React Native 版本而引入破坏性升级/降级。

### 5.2 运行当前范围的基线检查

~~~bash
cd <REPO_ROOT>/mobile/voxagent-companion
npm run fixtures:check
npm run typecheck
npm test
npx --no-install expo-doctor
npx --no-install eas-cli config --platform ios --profile production --json
cd <REPO_ROOT>
git diff --check
~~~

production config 的期望结构是 App Store distribution、remote credentials 和 remote auto-increment，且 EXPO_PUBLIC_VOX_DEMO_MODE 解析为 false。检查输出不得贴出私有 origin 或其他环境变量值到公开记录。

如需完整 repo 验证，遵循 CLAUDE.md 的按受影响面检查，而不是把历史测试结果复制成新证据。记录 command、commit、开始/结束时间和 pass/fail；失败时只记录有界错误摘要，不记录 secrets 或用户内容。

### 5.3 Expo/EAS 身份核验

从 mobile/voxagent-companion 运行：

~~~bash
npx eas-cli whoami
npx eas-cli project:info
npx eas-cli env:list --environment production
~~~

预期 owner/project 是 osbornhello / voxagent-companion，且 production environment 中存在 demo-mode 变量。需要登录时，owner 通过浏览器自行完成，再回到 Mac mini terminal；不粘贴 Expo token。

只确认变量**名称、visibility 与是否已设置**。真实 engine/conversation origin 不应复制进 Git、会话摘要、屏幕截图或公共 CI 日志。

## 6. 私有 HTTPS origin：首次 build 前必须完成的设计与验收

### 6.1 当前推荐：Tailscale + Tailscale Serve（内部 TestFlight）

对于当前“具名内部 iPhone 和 iPad 测试者”的范围，优先使用 Tailscale 私有 tailnet。将测试 Mac/server、iPhone 与 iPad 加入同一 tailnet；engine 只监听 loopback，再由 Tailscale Serve 以 tailnet 内 HTTPS 转发。Tailscale Serve 的 HTTPS URL 是私有网络入口；不要改用 Tailscale Funnel，因为 Funnel 会把服务公开到互联网。官方资料：[Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)。

在承载 engine 的**实际 Mac mini 或指定 server**上，先让 engine 只监听 loopback：

~~~bash
uv run vox-engine start --host 127.0.0.1 --port 18900
tailscale serve 18900
~~~

Tailscale 会显示一个真实 tailnet HTTPS URL。不要把它写入本文件、公开 issue 或 commit。仅在 owner 已确认的 EAS production environment 中设置：

~~~text
EXPO_PUBLIC_VOX_ENGINE_URL=https://<实际私有 HTTPS origin>
EXPO_PUBLIC_VOX_CONVERSATION_URL=https://<同一实际私有 HTTPS origin>
EXPO_PUBLIC_VOX_DEMO_MODE=false
~~~

同一 origin 是当前内部 VPN 测试的合理暂时方案：两台测试设备都在 trusted private network 内。若后续要让不在 VPN 的 remote guest 扫 QR，不能直接把 engine 公开；必须先实现并经 owner 批准 P3.3 专门 allowlisted public conversation ingress（见第 6.3 节）。

### 6.2 设置变量前的验收清单

以下全部满足才可写入 EAS production environment：

- [ ] endpoint owner、承载机和 network topology 已由 owner 确认；
- [ ] engine 监听只在 127.0.0.1:18900，未开放公网上的 18900；
- [ ] 两台具名测试 iOS 设备安装 Tailscale、登录同一 tailnet，且可用 Safari 打开实际私有 origin 的 /health；
- [ ] 非 tailnet/未获准客户端不能到达私有操作；
- [ ] URL 为 HTTPS 且仅包含 scheme + host（可含端口）；没有 credential、path、query 或 fragment；
- [ ] EXPO_PUBLIC_VOX_DEMO_MODE=false 仍然存在；
- [ ] mobile、gateway 与 engine 日志计划不记录 origin、concrete path、body、header、token、二维码或内容；
- [ ] owner 同意该 origin 会被嵌入内部测试 build，且测试者范围仍是内部名单。

把验收结果放在 owner 私有 release evidence 中；仓库仅记录去敏的“private HTTPS/VPN pass”结论和 artifact reference。

### 6.3 不能省略的 P3.3 公网访客边界

未来要支持 remote QR guest 且 guest 不加入 VPN 时，必须单独部署 conversation origin。它只能允许五个精确 method/path template：claim、turn replay、turn publish、live read、live publish；必须拒绝 /health、/v1/*、/docs、/openapi.json、admin、history、memory、device、capture、speech 和 host create/end。完整约束在 [p3.3-conversation-ingress.md](../security/p3.3-conversation-ingress.md)。

这不是本次 Internal TestFlight 的隐式许可。没有明确产品决策、TLS、edge allowlist、rate limits、日志审计和外网负测时，不创建公网入口。

## 7. Apple 与 EAS：首次 iOS TestFlight build 的严格顺序

### 7.1 前置 native 审阅

满足第 6 节后，固定将要提交的 commit，检查：

~~~bash
cd <REPO_ROOT>/mobile/voxagent-companion
npx expo config --type public
npx expo prebuild --platform ios --clean
~~~

在 disposable worktree 或可丢弃生成目录检查 generated iOS bundle：

- com.voxagent.companion 未漂移；
- iPhone/iPad device families 正确；
- microphone/camera purpose text 与真实功能一致；
- privacy manifest/required-reason APIs、icon、launch assets、Release 配置均可接受；
- demo、mock URL、debug menu、HTTP production origin 和 secret 不在 bundle；
- export-compliance 由实际 bundle/依赖决定，不能仅因使用 HTTPS 就猜答案。

若 prebuild 生成 ios/，不要把它误加入 managed Expo PR。检查结束后按原手册的 disposable-worktree 方案清理，不要删除主 checkout。

### 7.2 Apple credentials：owner 必须在场

首次 production build 前/中，可运行：

~~~bash
cd <REPO_ROOT>/mobile/voxagent-companion
npx eas-cli credentials:configure-build --platform ios
~~~

只接受界面显示的 Apple team 649N58ZGKX、Bundle ID com.voxagent.companion 和 App Store distribution 路径。选择 EAS-managed remote credentials，最小化创建或复用 App Store certificate/profile。不要：

- 因为提示不熟悉就选择另一个 Apple Account、Team 或 Bundle ID；
- 反复生成 distribution certificate；
- 下载、导出或提交 .p12、.p8、.cer、.mobileprovision；
- 把 Apple password、2FA 或 API key 提供给 Codex/Claude。

EAS 或 Apple 显示冲突、失效、错误团队或未接受协议时，停止并记录去敏错误。不要临时切换到“personal ID”：即使是 Individual membership，Apple signing 仍以 Team ID 为边界。

### 7.3 首次 build：手动、无 auto-submit

首次 build 不自动上传；owner 必须先查看精确 artifact：

~~~bash
cd <REPO_ROOT>/mobile/voxagent-companion
npx eas-cli build --platform ios --profile production
~~~

记录到私有 release evidence：Git commit、EAS project/build ID、artifact URL、app version、iOS build number、Apple Team ID、bundle ID、profile、环境类别和 certificate type/expiry（不含私钥）。

build 成功且 owner 审阅后，才提交同一个 artifact：

~~~bash
npx eas-cli submit --platform ios --profile production --latest
~~~

随后在 App Store Connect app 6808531206 中等待 Apple processing。处理中的黄色状态、Invalid Binary、privacy manifest、icon、export compliance、版本或 build-number 不匹配都不是“完成”。不要在 processing 前创建虚假的 TestFlight pass。

### 7.4 App Store Connect 内部测试

针对已处理的精确 build：

1. 将 TESTFLIGHT_METADATA.md 的 Beta App Description、What to Test、feedback email 和 privacy policy 内容复制进 App Store Connect；
2. 创建清楚命名的 internal group，例如 Vox Agent Internal；
3. 只加入有 App Store Connect 合格角色的具名内部人员；
4. 第一个候选 build 关闭自动分发，除非 owner 后续明确授权；
5. 不创建 external testing/public link；
6. 由不同邮箱发送测试反馈到 gilberthello@126.com，确认收取并回信一次；
7. 更新 TESTFLIGHT_METADATA.md 的 processed-build/feedback 状态时，只填去敏事实和链接，绝不放 tester 消息头或内容。

## 8. TestFlight 真机、诊断与放行证据

测试对象必须是**同一已由 Apple 处理的 TestFlight build**，不是 Expo Go、simulator 或 Ad Hoc。最小矩阵：

| 设备 | 最低通过范围 |
| --- | --- |
| 具名实体 iPhone | 安装精确 TestFlight build；microphone/camera deny→grant recovery；capture→process→memory；approval approve/deny；face-to-face 与 remote conversation；background/reconnect/network loss；Diagnostics 和 correlation。 |
| 具名实体 iPad | 同一 build；另加明确 iPad layout/可达性检查，不能把 supportsTablet: true 当作通过证据。 |

按 [REAL_DEVICE_RUNBOOK.md](REAL_DEVICE_RUNBOOK.md) 与 [CONVERSATION_DEVICE_RUNBOOK.md](CONVERSATION_DEVICE_RUNBOOK.md) 执行。使用合成、非敏感语句；不把 QR、deep link、音频、转写、私密屏幕截图或 token 放入证据。

### 8.1 Diagnostics 通过条件

每台设备从 app 的 **Diagnostics** 操作生成 JSON，在 repo 外受控临时位置验证：

~~~bash
cd <REPO_ROOT>
uv run python scripts/verify_mobile_diagnostics.py /absolute/path/iphone.json
uv run python scripts/verify_mobile_diagnostics.py /absolute/path/ipad.json
~~~

每份输出必须是 PASS privacy-safe Mobile diagnostic bundle。对每台设备从允许的 report 选一个 correlation ID，只在对应 verification window 的 engine/gateway **内容自由 metadata**核对 method、route template、status、duration 和同一 ID。出现 query、concrete session path、body、header、token、音频、转写、prompt、memory、private URL 或异常全文时，立即停止，撤销受影响 credential，按 P0/P1 privacy defect 处理。

### 8.2 证据与 osstack 真相维护

不将原始 JSON、log、音频、截图或私有 origin commit 到 Git；存于加密的 owner evidence 区，仓库仅放红删摘要和 artifact reference。

相关 osstack cards（状态以实际结果为准）：

- Mission：card_af8049f9
- Internal TestFlight program：card_4d2c8ad4
- TFI-13 diagnostics/feedback：card_a51bb9e9
- Physical iOS qualification：card_f74d86c6

开始时运行：

~~~bash
osstack doctor --workspace <REPO_ROOT>
osstack kanban board --archived
~~~

TFI-13 仅在 PR #70 已合入、build 已处理、feedback receipt/reply 已验证、两台设备诊断均通过，且 correlation 均指向 content-free metadata 后才能 done。任何 TFI-15/TFI-16 项仍 pending/failed 时，card_4d2c8ad4 和 card_f74d86c6 保持 blocked。

## 9. Codex + Claude 共创协议：互相挑战，不互相踩工作区

这是提高审阅质量的双 agent workflow，不是两个 agent 同时在同一目录编辑。

### 推荐角色分工

| 角色 | 权限与产物 |
| --- | --- |
| Codex（driver） | 在 Mac mini 主 checkout 读取、实现、运行针对性验证，形成小而可审阅的 commit。 |
| Claude（challenger/reviewer） | 首先审阅需求、威胁模型、diff、测试缺口和 release gating；默认不直接改动 driver checkout。给出逐条、可验证反馈。 |
| Owner | 保留 Apple/Expo 认证、EAS credentials、private origin、TestFlight invite、build submit、rollback 的最终决定权。 |

### 每个变更的闭环

1. Codex 先写当前分支、目标、非目标、涉及文件和预期验证；
2. Codex 只完成一个小范围变更，运行相应检查并提交原子 commit；
3. Claude 获得 commit SHA、git diff <base>...<sha>、相关 runbook 和不含秘密的错误/测试结果；它挑战设计、安全、边界和遗漏；
4. Codex 逐条评估反馈：采纳时添加测试/修复并再验证；拒绝时记录基于 source/contract 的理由；
5. owner 审查最终 diff。需要外部副作用（EAS build/submit、App Store Connect change、credential/origin 变更）时，让 owner 在明确检查点确认。

### 绝不并发写入同一 checkout

若 Claude 必须实际编写补丁，先用独立 branch/worktree，例如：

~~~bash
cd <REPO_ROOT>
git worktree add ../vox-agents-claude-review -b codex/claude-review-<topic> HEAD
~~~

然后让 Claude 在独立 worktree 提供 commit；driver 以 git show 审阅后选择性 cherry-pick。不要让两个 agent 在一个 node_modules、一个 Git index 或同一组未提交变更上并行写入。完成后仅在确认 worktree 没有价值未提交文件后移除它。

所有 agent prompt 都重复第 0 节安全界限。聊天记录、review prompt、Claude context 和 task summary 同样不得放 credential、private origin、log body、QR payload 或用户内容。

## 10. 停止条件与 rollback

立即停下而非临场变通，若出现任一情况：

- Apple 显示的 Team、membership、role、agreement、Bundle ID 或 App Store record 与第 1 节不符；
- EAS 指向不同 Apple account/team/project/bundle，或要求导出/粘贴私钥；
- private origin 不是 HTTPS、需要公网暴露 18900、包含 credential/path/query/fragment，或 iPhone/iPad 不可可靠访问；
- production config 解析出 demo mode、HTTP production origin、mock success 或 secret；
- Apple processing 失败或出现 privacy-manifest/export-compliance/invalid binary 错误；
- EAS artifact、App Store Connect build 和设备安装版本不一致；
- 任一设备不是 TestFlight 安装，或 iPad UI 不可用；
- diagnostic 扫描失败、无法 correlation，或任一 metadata 含私有内容；
- 工作会影响既有 VoxLog 安装或数据。

若候选 build 不安全/不可用：

1. 从 internal group 移除/expire 受影响 build；
2. 撤销 beta workspace credential 和 conversation capability；
3. 停止不再需要的 private beta endpoint；
4. 保持旧 VoxLog 与数据原样；
5. 建立去敏 defect（commit/build/device/时间/结果），不粘贴秘密；
6. 修复后生成新的 build number，重跑受影响完整矩阵；不能借用旧 build 的 pass。

## 11. 新 Codex task 的可复制启动 prompt

在 MacBook Pro 的 Codex Desktop 已连接 vox-macmini，且项目目录确认为 <REPO_ROOT> 后，创建新 task 并粘贴下文。尖括号只替换成 Mac mini 本地路径；不要替换成 credential 或私有 origin。

~~~text
你正在 Mac mini 的 <REPO_ROOT> 中继续 Vox Agent iOS Internal TestFlight。

先完整读取：AGENTS.md、CLAUDE.md、
docs/mobile/REMOTE_MACMINI_SESSION_HANDOFF.md、docs/mobile/HANDOFF.md、
docs/mobile/TESTFLIGHT_METADATA.md、
docs/security/p3.3-conversation-ingress.md、
docs/mobile/TESTFLIGHT_SUPPORT_RUNBOOK.md、
docs/mobile/REAL_DEVICE_RUNBOOK.md、
docs/mobile/CONVERSATION_DEVICE_RUNBOOK.md。

只在分支 codex/tfi-14-15-testflight-build 工作。首先报告：
1) pwd、git root、hostname、当前 branch/HEAD/status；
2) 本地工具链版本与 mobile 基线检查结果；
3) EAS owner/project 与 production config 的非敏感结构；
4) 私有 HTTPS origin 是否已由 owner 选择并完成设备可达性验收；
5) 当前最小的安全下一步。

不要运行 EAS build/submit、创建公网入口、修改 App Store Connect、
创建/导出证书，除非 handoff 的硬条件已经满足且 owner 为该外部副作用明确确认。
不要泄露或索取 Apple/Expo/SSH credential、私有 origin、QR payload、token、
音频、转写、prompt、memory、完整日志或设备唯一标识。不要影响旧 VoxLog。

先提出可审阅计划；每次只做一个原子变更，运行相应验证，保留 Git/测试证据。
若 Claude 参与，Claude 默认只 review diff；任何写入必须位于独立 worktree。
~~~

## 12. 每次会话结束时的最小 handback

交接给下一位 operator/agent 前，更新本文件或相关 release metadata 的去敏状态，并用下表报告：

| 字段 | 必须写入的事实 |
| --- | --- |
| 执行位置 | Mac mini hostname（或去敏别名）与 <REPO_ROOT>；确认不是 MacBook 旧目录。 |
| Git | branch、HEAD、未提交变更摘要、已 push/未 push。 |
| EAS | project ID、build ID（如有）、profile、仅环境类别；不放 env value/token。 |
| Apple | Team ID、App Store Connect app ID、处理状态和时间；不放账号秘密。 |
| 私有网络 | PENDING / private HTTPS VPN verified / HOLD，以及去敏 evidence reference。 |
| build | app version/build number、source commit、EAS/Apple status。 |
| 设备 | coarse iPhone/iPad model + OS + operator + build + PASS/FAIL/PENDING。 |
| privacy | diagnostic scanner 与 correlation 各设备的 PASS/FAIL/PENDING。 |
| feedback | receipt/reply PASS/FAIL/PENDING。 |
| osstack | 每张相关 card 的实际状态与理由。 |
| 决策 | GO、HOLD 或 ROLLBACK，以及唯一最小下一步。 |

只有“Apple 已处理的同一 TestFlight build + iPhone/iPad 真机完整通过 + 两份 privacy-safe diagnostics + 两个 content-free correlations + feedback mailbox 验收”同时具备时，才可报告 Internal TestFlight GO。它不等于 External TestFlight 或 App Store 上架批准。

## 13. 外部参考

- [OpenAI: Work with Codex from anywhere](https://openai.com/index/work-with-codex-from-anywhere/)
- [Expo: manage EAS environment variables](https://docs.expo.dev/eas/environment-variables/manage/)
- [Expo: use EAS environment variables](https://docs.expo.dev/eas/environment-variables/usage/)
- [Expo: iOS production build and TestFlight](https://docs.expo.dev/tutorial/eas/ios-production-build/)
- [Expo: submit iOS builds](https://docs.expo.dev/submit/ios/)
- [Apple: TestFlight overview](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview)
- [Apple: add internal testers](https://developer.apple.com/help/app-store-connect/test-a-beta-version/add-internal-testers/)
- [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)

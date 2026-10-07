# 更新机制：Claude Opus 5.5 挑战与设计决策

时间：2026-10-01 UTC。审计对象是设计和实施方案，**未执行新机制的代码测试、安装、公证或生产部署**。

## 方法与证据

使用实际Claude CLI，指定 `claude-opus-5-5`，工具禁用、slash commands禁用、strict MCP隔离。第一轮传入设计及当前AppUpdater、UpdateChecker、SenseVoiceServerManager、Package.swift、打包脚本全文。返回的 `modelUsage` 标识为 `claude-opus-5-5`。第二轮传入修订后设计及任务清单，并给出我们独立核对的发布资产和Sparkle版本事实。

没有提供API密钥、真实员工聊天、个人音频、钥匙串内容、tenant secret。审核器不能更改repo或访问生产服务。原始结构化结果保存在本地 `build/component-update-plan/challenge-1.json` / `challenge-2.json`，不把CLI会话/使用统计当成产品日志提交。

## 第一轮审计结论（忠实引述）

> 有条件通过方向，否决按当前文档直接实施。

> 模型外置、交给 Sparkle、不自己做二进制补丁、承认需要重启。

Opus主要要求：先处理旧更新器风险、实测签名身份迁移；将首期缩减为签名App固定模型清单、只追加模型仓库、下载器和Sparkle。独立runtime热更新需收益证据后另立项。

## 问题处理与取舍

| 审计项 | 决策及修订 | 实施/验收 |
|---|---|---|
| P0-1 旧更新器可删离线模型 | 接受条件性风险，增加发布manifest禁止门槛；不声称当前发布已丢模型 | T00；旧版VM和资产清单 |
| P0-2 当前ad-hoc不足以支撑生产自动更新 | 接受，Developer ID/Hardened Runtime/公证为R2硬门槛；engine代码位置和PyInstaller签名spike | T02a、T07 |
| P0-3 换签名影响Keychain/TCC | 接受，“不删除数据”不等于“无需重登录/授权” | T02b、T10、T11 |
| P0-4 可信模型清单来源 | 接受，从已发布且hash可信的旧DMG取逐文件清单，不从任意开发snapshot取信任 | T01 |
| P1-1 单独迁移工具维护成本 | 采纳共享导入模块和新App迁移模式；仍坚持必须先保全后替换；DMG同bundle冲突spike失败才用薄前端 | T02c、T07 |
| P1-2 自定义在线签名组件目录过重 | 首期移除；模型清单固定于签名App，换revision通过小App发版 | T03、T06 |
| P1-3 外置runtime收益不足 | 首期不实施；保留条件性RFC而非删除用户长期诉求 | 设计§15 |
| P1-4 存储/旧缓存冲突 | 接受新UpdateCacheV2；去掉active/journal，单次原子模型导入；首期无自动GC | T04、T08a |
| P1-5 现有热词重启/actor重入 | 接受，即使不热更也先修；flock替代残留JSON租约锁 | T05 |
| P1-6 PID误杀与旧App冲突 | 接受独立PID命名空间、路径/启动时间校验 | T05 |
| P1-7 生产开发回退/1.7B误选 | 接受DEBUG编译隔离和固定digest解析器 | T03 |
| P1-8 onefile降低delta收益 | 接受缓存已签名内层产物，实测后再发delta；不先承诺差分百分比 | T12 |
| P1-9 Sparkle driver状态路径 | 接受全部reply/退出取消验证；不盲删预编译框架中的XPC服务 | T02c、T09–T11 |
| P1-10 手写Range协议复杂 | 先第一轮建议平台下载；第二轮修正为background session、持久任务状态，恢复失败可重下未完成blob，完整hash校验 | T06 |
| P1-11 版本号与schema回退 | 整数build、先不改变用户DB schema；不能给旧二进制追溯添加min_reader守卫 | T09、T14 |
| P2 配置包与运维 | 配置热更新后置；独立下载限流、非管理员系统授权、8GB内存设备纳入验收 | T11、T13–T14 |

## 没有机械采纳的意见

1. **“当前所有新release都会触发旧manifest更新”需限定。** 当前4.2.3仅普通DMG+SHA文件；workflow也只上传普通DMG到release，manifest只是构建产物。风险是未来重新发布legacy manifest，不是本次已经造成事故。latest历史资产仍需T00盘点。
2. **签名/公证不通过不能仅凭代码位置下结论。** Resources/bin和onefile打包需要重构/验证，但实际失败类型必须看notarytool与真实运行；计划不假称已经测过。
3. **“清单hash存在就可以全面用HTTP”未采用。** 保留人工IP镜像；自动路径仍HTTPS、固定origin，不关闭ATS。hash不是HTTPS元数据隐私与运行安全的替代。
4. **receipt/inode/mtime不作完整性信任。** UI可以快速判断，但首次加载前流式全量校验；优化需要实测后再决定。
5. **独立runtime并未永久否决。** 目前收益不足以承担新的执行代码信任链和回滚事务；保留§15的启动条件、协议与验收，使后续能实施而不混入首期。
6. **一次桥接不能依赖Finder保留旧App。** 指引必须先导入再替换；用户跳过时从旧本地DMG恢复。无旧副本时不能保证无需下载模型。

## 第二轮审计与处理

实际返回模型仍为 `claude-opus-5-5`。它没有宣布生产就绪，其结论是：

> 计划执行：T00、T01（改锚后）、T03–T06 可立即实施。T02a/b 缺凭据时只能标记为未通过，不得以 swift build 代替。

> 任一 R2 门槛未满足，不开放自动下载执行。

| 第二轮问题 | 最终处理 |
|---|---|
| 旧模型公开hash可能不存在 | 独立下载GitHub 4.2.3的SHA256SUMS.txt，确认离线hash确实存在且与本地/镜像一致；不接受“4.2.3无hash”的假设。其他版本仍需盘点；补上上游revision交叉验证和R1兼容digest集合断言 |
| 同bundle迁移提前初始化账号/DB | 迁移模式在所有AppState/Keychain/DB/Sparkle/同步初始化前分流，只写Components/专属暂存，不写偏好 |
| 默认URLSession无法承诺崩溃续传 | 明确background session和稳定安装ID，任务重连、临时文件同步搬移；force-quit等无resumeData情况允许重下未完成blob，已验证blob复用 |
| 模型ZIP与逐文件路径矛盾 | 取消ZIP；网络模型按文件SHA内容寻址，manifest引用blob；目录是本地可信构建的只读投影 |
| onefile内部动态库签名 | onefile/onedir决策前移T02a，内嵌dylib先签名再打包，库验证/公证/实际推理通过后定案 |
| helper读取清单外模型或远程代码 | 显式本地模型路径、强制离线、禁远程代码和外部cache回退；模型资源访问测试不错误禁止系统库与声明的运行缓存 |
| T00要求改旧版提示不现实 | 改为记录旧提示，发布页提供桥接指引；不伪称能修补已安装二进制 |
| T06依赖store、R2缺前置feed | 补T04→T06；新增T08b最小HTTPS签名feed托管，先于T09/R2验收；T13再完善delta运维 |
| 批准退出前helper未退出 | 有界停止并等待己方helper/engine退出，失败取消安装，用户取消退出后恢复当前服务 |
| canonicalization未定义 | 安全ASCII路径（满足NFC），UTF-8路径排序、固定JSON键/数值/空白规则，附可复算SHA测试向量 |
| 已知App引用来源缺失 | 正常启动登记install-id/build/path/model引用，未知/未登记旧App引用保守保留；首期无自动GC |
| 每次首次校验影响体验 | 显示校验中、流式后台hash、不自动切云；8GB机型测首次录音P95 |
| R1 ad-hoc反复迁移身份 | 生产R1+R2合并一次可信人工桥接；无签名条件只内部测试，不独立向生产推ad-hoc包 |

## 最终裁定与未被验证的内容

设计按两轮审计修订后，实施顺序和验收门槛已明确；**最后这些修订由主代理核对并落档，没有声称Opus又完成第三轮全项通过审查**。代码实施时仍需按PR再次审计和实测。

当前可开始发布保护、模型清单/解析器、存储/导入和进程卫生；签名、公证、Keychain/TCC、后台下载跨退出行为、迁移入口、低内存加载仍是明确的spike/发布门槛。文档已验证本地链接、代码块和canonicalization向量；没有运行尚不存在的新机制测试。

4.2.3离线包公开SHA证据：
`7f0ad1e2809c27416edd9ca966133420b986185b4f188fb9152737b024c9d4fb`，见 https://github.com/osborn-studio/osvox/releases/download/v4.2.3/SHA256SUMS.txt 。这只是现有发布文件的来源证据，不能替代后续Developer ID/Sparkle信任链。

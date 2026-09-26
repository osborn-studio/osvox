# macOS输入备份增量审计

Claude CLI safe-mode，modelUsage确认claude-opus-5-5。

**审查结论（5 项）**

**1. 【高】全局 500 条上限包含孤立 scope，更换凭据后可能永久阻断聊天发送**
`enqueue` 中的 `guard pending.count < 500` 统计的是整个队列，其中包括旧凭据、旧 endpoint 或旧 target 留下的条目。按设计，这些条目永远不会被 flush，而当前也没有人工核对或清理的 UI。它们累积到 500 条后，每次提交都会抛出 `.limit`，`onSend` 返回 false，聊天窗口就无法发送任何消息。唯一的出路是关闭备份，这等于把备份功能变成了发送的单点故障。同样的问题也适用于 4MB 文件上限：`JSONEncoder` 默认把 `/` 转义为 `\/`，控制字符会展开成 `\uXXXX`，所以远不到 500 条就可能触顶。
建议：上限只统计当前 scope，或者给孤立条目单独设配额。设置页至少应显示"其他凭据的待核对条数"，并提供导出和清理入口。

**2. 【中】flush 每确认一条就在主线程同步重写整个文件**
`persist` 运行在 `@MainActor` 上，每收到一次 202 就把整个队列编码并原子写盘。一次 flush 最多 20 条，接近上限时会写入约 20 × 4MB。这是可以感知的 UI 卡顿，而且 30 秒定时器会反复触发。enqueue 同步写盘是设计要求，但确认删除阶段不需要逐条落盘。
建议：一个批次结束后（或在 `return` 或 `catch` 路径上）统一 persist 一次。重复发送由服务端的 eventId 幂等机制兜底。

**3. 【中】`blocked` / `rejected` 被当作成功处理：本地删除，并提示"已接收"**
状态白名单包含 `blocked` 和 `rejected`，命中后同样会 `persist(pending.filter…)`，状态文字显示"备份服务已接收"。202 表示"已接受"这一点没有问题，但 `rejected` 明确表示服务端不会投递。此时本机唯一的副本被删除，用户看到的却是成功提示，也就没有人去核对。
建议：`blocked` / `rejected` 仍可出队（避免无限重试），但要单独设置状态文字，并保留本地计数或事件 ID 供核对。或者直接不把它们列入可出队集合。

**4. 【中·隐私】明文队列会进入备份，磁盘上还存有未加盐的 token 哈希**
- `pending.json` 以明文保存聊天原文。权限 0600/0700 只能防其他本地用户，防不了 Time Machine 或其他备份工具复制。该文件没有设置 `isExcludedFromBackup`（`URLResourceValues`），所以原文会在用户不知情的情况下长期留在备份介质中。
- 每条记录的 `scope` 都是 `SHA256(endpoint, target, token)`，没有加盐，也没有使用 HMAC。只要 token 熵偏低或格式可预测，就能离线校验。建议改用 HMAC，密钥为存放在 Keychain 中的随机值，或者至少加入本机随机盐。

**5. 【中】scope 基于 `absoluteString` 原文，重新保存等价配置会悄悄孤立队列**
`https://Backup.example.test`、`https://backup.example.test` 和 `https://backup.example.test/` 通过校验后得到三个不同的 scope。用户在设置里仅仅补一个斜杠或改大小写再保存，旧条目就不会再被发送。`pendingCount` 仍把它们计入，状态却显示"备份已启用"，用户看不出问题。这与"换 token 故意保留"是两回事，属于非预期的丢失路径，并会加速触发第 1 项。
建议：在 `InputBackupConfiguration.init` 中规范化 endpoint（scheme 和 host 转小写、去掉尾部 `/`、去掉默认端口），用规范化后的值参与 scope 计算。`pendingCount` 应区分当前 scope 和其他 scope。

---

**另需确认（不计入上述 5 项）**
- `init` 的 `defaults` 默认值是 `nil`。如果 AppState 创建 client 时没有传入 `.standard`，配置就不会持久化。重启后 configuration 为 nil，队列不会自动 flush，发送也不再入队，UI 却没有任何提示。
- enqueue 之后立即触发的 flush，如果遇到正在进行的 flush，会因 `!flushing` 直接返回，新条目最多要等 30 秒。聊天窗口关闭后，定时任务也会停止，队列会一直滞留到窗口重新打开。
- 重定向策略、生成号（generation）检查、在 `await` 之后针对当前 `pending` 做过滤，以及损坏文件不被覆盖，这几部分的逻辑都正确。

## 修正与取舍

- URL规范化host、尾斜杠及默认端口，加入等价地址回归。
- 批量回执只写一次队列，仍在所有return/异常路径保留未确认项，避免丢掉并发追加。
- blocked/rejected保留本机项并给出明确核对提示；unknown单独提示投递未知。
- 私有目录排除系统备份，scope加入本机持久随机盐；第三方备份仍需部署政策管理，不能承诺不存在其他拷贝。
- 全局500条/4MB配额保留，避免旧配置绕过磁盘上限；设置显示不匹配当前配置的待核对数，并说明满队列时保留草稿、可显式暂停备份。未实现删除/导出管理，不静默丢弃旧scope。更换个人token后仍须人工核对迁移，是当前限制。
- AppState传入.standard并持有客户端；仅聊天窗口存在时定时重试，关闭窗口后待同步项持久保留，下次打开恢复。全局常驻同步与SSO仍待后续。
- 独立可执行验证使用真实InputBackupClient源文件，仅替换未访问的Keychain与本地化依赖；不使用网络，不可替代完整XCTest或实机验收。修正后尚无第二轮模型复审。

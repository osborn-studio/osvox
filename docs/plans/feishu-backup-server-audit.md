# 服务端组件 Opus 审计

2026-09-26，Claude CLI --safe-mode --model claude-opus-5-5 --effort medium，工具禁用；实际modelUsage已核对。仅审计服务端三个生产文件，未覆盖桌面、SSO或部署。

## 首轮意见（修正前）

# 审查结论（4 项明确问题 + 1 项低危）

### 1. 【幂等】`accept` 先查后插不在写事务里，多进程并发会返回 500
`engine/input_backup.py` 的 `accept`：`SELECT fingerprint ...` 执行时，Python sqlite3 在传统模式下还没有开启事务（隐式 BEGIN 只在 DML 前触发）。`self.lock` 只能串行化同一个 `BackupStore` 实例。如果 API 以多 worker 进程运行，或者 API 与 worker 各自持有连接，同一 `eventId` 的并发重试会两边都查不到记录，后插入的一方抛出 `sqlite3.IntegrityError`。这个异常没有被捕获，客户端拿到 500，而不是幂等的 202 或 409。客户端若把 500 当作可重试，行为还能自愈；若当作失败，就会误报。

**修复**：在 `with` 内先执行 `BEGIN IMMEDIATE`（与 `claim` 一致），或者改用 `INSERT ... ON CONFLICT DO NOTHING`，再回读并比对 fingerprint。

### 2. 【过期/崩溃恢复】发送前的失败也会启动 3000s 去重窗口，导致从未发出的消息永久搁置
`claim` 在认领时就写入 `first_attempt`。之后如果失败发生在真正 POST 消息之前，结果仍记为 `unknown`，并继续消耗窗口。这类失败包括：`secret()` 抛异常、token 接口失败或网络不通、`authorize` 抛异常。凭据服务或出网只要中断超过约 50 分钟，所有已认领的任务都会超出 `?-first_attempt<3000` 条件，再也不会被 claim，状态永远停在 `unknown`。可这些消息可以确定从未发出，完全可以安全重发。

**修复**：让 transport 区分"确定未发送"（例如返回 `not_sent`），这种情况下回到 `pending` 并清空 `first_attempt`。`first_attempt` 应改为在消息请求即将发出时才设置。

### 3. 【过期】非 200 响应不清除缓存 token，可能在整个窗口内持续失败
`FeishuTransport.send` 只在 HTTP 401，或 200 且 `code != 0` 时清空 `_token`。飞书对不少业务错误返回 HTTP 400 加错误码，其中包括 token 失效类错误。如果 token 在本地过期时间前被吊销或失效，并以非 200、非 401 的状态返回，缓存的 token 会被一直复用到 `expire-60`（可达约 2 小时）。这超过了 3000s 窗口，叠加第 2 项后，期间所有任务都会被永久搁置。

**修复**：只要是非 200 响应，或者响应里带 token 相关错误码，都清空 `_token`。这不会影响"结果不确定"的判定。

### 4. 【授权/运维】`enabled=False` 会把积压任务永久标为 `blocked`
`BackupAppContext.authorize_delivery` 在 `not self.enabled` 时返回 `False`，`run_once` 随即执行 `finish(..., "blocked")`。运维用开关临时暂停服务时，worker 若仍在运行，会把所有 pending 和 unknown 任务不可逆地隔离掉，而目前不存在恢复路径。用户暂时停用或 `get_user` 瞬时查不到的情况也会同样被永久 block。

**修复**：把"暂停/延后"与"拒绝"分成两个结果。服务禁用时，worker 不应 claim，或者应把任务放回 `pending`。只有明确的授权失败才进入 `blocked`。

### 5. 【低危·安全】正文可以伪造头部字段
`rendered` 的格式是固定头部加一个空行，后面直接拼接用户的 `text`。用户可以在 `text` 里写入 `Vox Agent input backup\nAuthor: <他人>\nOrganization: ...`，在群里看起来就像另一条归属他人的备份。真实头部仍在最前面，所以危害有限，但审计读者可能被误导。

**建议**：用明确的分隔标记包裹正文，或对正文中以头部关键字开头的行做转义。

---

已核对、未发现问题的部分：
- `status` 按 org、actor、event 做了隔离。
- `delivery_uuid` 绑定了目标快照。
- `recover` 会把 `sending` 转为 `unknown`。
- `finish` 带有 `status='sending'` 保护。
- `claim` 使用 `BEGIN IMMEDIATE` 做串行化。
- 422 响应不会回显输入。

## 处理

五项均已修正。对第2项不能直接照搬“清空first_attempt”：只在没有任何先前发送尝试时恢复为空；先前unknown保留原窗口。进程崩溃时无法确定是否POST，仍按unknown保守处理。

## 第二轮复审

实际modelUsage再次确认claude-opus-5-5。

**结论：发现 2 个实际问题。** 你列出的 5 项修复都已核对通过：BEGIN IMMEDIATE、defer 恢复 `previous_first_attempt`、禁用时抛 `DeliveryPaused` 后 worker 走 defer、所有非 200 响应都作废 token、逐行加引用前缀。以下问题不在已知待办范围内。

### 1. 用户文本可注入飞书 `<at>` 标签，触发 @所有人（严重）

`engine/input_backup.py` 的 `accept` 把 `value.text` 原样拼进 `rendered`。`engine/input_backup_worker.py` 的 `send` 再以 `msg_type: "text"` 发出。

飞书 text 消息会解析 `<at user_id="all"></at>` 和 `<at user_id="ou_xxx"></at>`，也会解析部分样式标签。"│ " 前缀只防伪造行首，拦不住行内标签。

后果：任何被授权的员工都可以通过一次备份提交向目标群发出 @所有人，或点名任意成员。这会造成骚扰，也会让备份消息看起来像是系统主动呼叫某人。

建议（二选一）：
- 渲染前转义 `<` 和 `>`，例如替换为全角 `＜` `＞`。
- 改用 `post` 消息，用 `tag: "text"` 节点承载用户文本。这种节点不解析 at 标签。

### 2. 引用前缀可被非 `\n` 换行符绕过（中）

`value.text.split("\n")` 只按 LF 切分。以下字符在飞书客户端上可能被渲染成换行，但这些行不会带上 "│ " 前缀：
- 单独的 `\r`
- `\u2028`、`\u2029`
- `\x85`、`\x0b`、`\x0c`

攻击者可以在引用区之后伪造一段新的 `Vox Agent input backup\nAuthor: <他人>\n...` 头部，冒充别人的备份。这正是"transcript lines quoted"这项修复要防的场景。

建议：
- 改用 `value.text.splitlines()`，它会覆盖上述所有行边界。
- 或者在校验阶段直接拒绝这些字符，同时拒绝其余 C0/C1 控制字符。

### 已核对、无问题的点

- **`claim`**：3000s 窗口小于飞书 uuid 的 1 小时去重期。时钟回拨时由 `? >= first_attempt` 兜底。不合格的任务在 WHERE 中就被过滤，不会造成队头阻塞。
- **`defer` 与 `recover` 的组合**：崩溃后 `sending` 被标为 `unknown` 并保留 `first_attempt`，处理是保守的。
- **token 获取失败返回 `not_sent`**：此时确实没有发出消息 POST，所以走 defer 是正确的。
- **sidecar 权限**：SQLite 创建 `-wal` 和 `-shm` 时沿用主库文件的权限，所以主库设为 0600 后 sidecar 也是 0600。
- **`accept` 重复提交**：在事务内调用 `status()`，RLock 可重入，不会死锁。发生 Conflict 时由上下文管理器回滚。

以上两项修复后，我这边没有其他阻断性问题。

## 第二轮处理

飞书展示正文将尖括号转换成全角字符，并用splitlines覆盖Unicode换行。原始提交JSON单独保存在同一事务的raw_payload列，渲染变化不损失原始备份。新增回归测试先复现，再验证两类输入无效化及原文保留。第二轮修改尚未再做第三轮模型复审，不能声称模型已审过最终全部代码。

# 运行入口审计

Claude CLI safe-mode，modelUsage确认claude-opus-5-5。

# 审计结论:4 个严重问题

**1. worker 异常后永久静默停机,`/healthz` 仍报健康**
`WorkerRuntime.start.run` 的 `except Exception` 会吞掉所有异常。它只设置 `context.enabled = False` 和 `failed`,不记录任何日志,线程随即退出。
- 任何瞬时错误都会让投递永久停止,例如 SQLite `database is locked`、transport 未映射的异常或 keyring 短暂不可用。已返回 202 的任务会一直滞留在 outbox,只能重启进程恢复。
- `/healthz` 仍返回 200 和 `"status": "ok"`,运维无法发现问题。
- 修复:
  - 对单个任务的异常做隔离和退避重试,不要让整个循环退出。
  - 记录脱敏日志,只包含异常类名或错误码。
  - `/healthz` 在 `enabled` 为真但 `runtime.worker_alive` 为假时返回 503。
  - `context is None` 时也返回 503。目前关停阶段会出现 `AttributeError`,导致 500。

**2. 数据目录权限不可靠,明文转写可能被本机其他用户读取**
`root.mkdir(mode=0o700, exist_ok=True)` 有三个漏洞:
- 目录已存在时不会修正权限。
- 父目录按 umask 创建。
- SQLite 文件按 umask 创建,通常是 0644。

`input-backup.sqlite` 的 outbox 中存有原始转写,identity 库存有身份数据。`resolve()` 还会跟随符号链接,目录可能被重定向到他人控制的位置。
- 修复:启动时设置 `os.umask(0o077)`,并用 `lstat` 校验目录属主是当前 uid、权限不宽于 0700,不满足时拒绝启动。对已有的 `*.sqlite`、`-wal`、`-shm` 文件也做同样检查。

**3. 跨线程共享同一存储对象(需确认实现)**
`BackupStore` 和 `OrgStore` 在事件循环线程里创建,同时被三方使用:
- FastAPI 同步端点所在的线程池
- worker 线程(`authorize_delivery` 会调用 `org_store.get_user`)

旧测试中 worker 和 app 使用各自的 store 实例,runtime 是第一次让它们共享同一对象。如果内部是单个 `sqlite3.Connection` 且没有加锁:
- `check_same_thread=True` 时会直接抛错,worker 按问题 1 的路径永久停机。
- `check_same_thread=False` 时,两个线程的事务会在同一连接上交错,一方的 commit 或 rollback 会波及另一方,破坏 outbox 的持久性保证。
- 修复:worker 使用独立的 store 实例和连接,或在 store 内部按线程分配连接并加锁。建议增加并发提交与投递的测试。

**4. 凭证暴露面:bootstrap 令牌常驻,且可绑定非回环地址**
- 每次启动都会读取 `bootstrap_secret_ref` 并交给 `AuthService`。测试中甚至直接用它作为日常 Bearer 调用业务接口。既然企业版只在首次初始化时需要 bootstrap,它却在每次启动时重新加载,静态管理员令牌就会成为永久有效的超级凭证。
  - 修复:仅在组织库未初始化时读取;已初始化但仍配置了该项时拒绝启动。
- `--host` 不做校验,可以设为 `0.0.0.0`。此时 Bearer 令牌和转写会通过明文 HTTP 在网络上传输。
  - 修复:非 loopback 地址且未配置 TLS 时拒绝启动。
- 附带问题:`transport_factory(client, read_secret)` 把通用读取器交给了工厂,工厂能读取任意引用,包括 bootstrap 令牌。应改为传入只能读取 `app_secret_ref` 的闭包。

**次要问题**
- `create_runtime_app` 外层的 `runtime = WorkerRuntime()` 被 lifespan 内的同名变量遮蔽,属于死代码,容易误导读者,建议删除。
- `close()` 中的 `join()` 没有超时,且线程是非 daemon。如果 worker 阻塞,例如 macOS 钥匙串弹窗等待授权,关停会无限挂起。建议加超时,超时后记录告警。

## 处理与边界

- health503、上下文缺失503和worker故障停止写入已补齐；未自动吞掉数据库故障继续发送，采用停止并由进程管理器/人工恢复的保守策略。
- 私有目录校验权限与属主；原BackupStore已有0600文件和sidecar保护，原文不是默认0644。没有修改全局umask，也不将本地可信配置的resolve直接视作未授权输入。共享磁盘/NFS仍不支持。
- BackupStore本身具有RLock与事务；OrgStore使用check_same_thread=False。运行入口增加RuntimeAuthService身份锁，并覆盖worker身份读取，避免认证touch事务与其他认证调用交错。
- 仅无有效凭据时读取bootstrap引用；默认绑定回环且CLI拒绝非回环地址。transport_factory只获得app secret读取闭包。原bootstrap凭据的正式撤销仍是上线/入职流程，未暗中改变现有管理员账号。
- shutdown先join再释放资源，避免线程使用已关闭数据库。OS keyring交互或异常网络可能超出预期停机时间，保留为部署门禁，不用daemon线程或强行关库掩盖。
- 这次意见来自修正前代码；修正有回归测试，尚未进行第二轮模型复审。

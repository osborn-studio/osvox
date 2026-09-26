# 飞书备份服务端增量：集成与部署门禁

本增量是可测试的独立服务组件，**尚不能直接生产部署**。提供显式启动入口且默认关闭，不挂载到 engine.server，不经使用静态共享令牌的现有 TS gateway。

## 已有接口

宿主以 BackupAppContext(auth_service, backup_store, targets, enabled=False) 创建上下文，调用 create_backup_app(context)。auth_service 必须使用 enterprise 模式；当前仅支持既有员工 API credential，尚无飞书 SSO。

- POST /v1/input-backups：Bearer 认证，JSON eventId、targetId、text、可选 repository。202 表示本地事务持久接受，**不表示飞书已投递**。
- GET /v1/input-backups/{event_id}：仅当前组织、当前员工的 eventId 可见，返回 eventId/status/messageId，不返回正文。
- GET /healthz：进程存活与接收开关，不代表 worker 或飞书健康。

eventId 是客户端为一次明确提交生成并持久保存的稳定 ID。复用 ID 但改变内容得到409；相同内容重放返回当前状态，不新建记录。targetId 只能引用宿主注入的白名单，员工名单须精确匹配。数据库raw_payload保存原始提交；飞书展示只含提交正文，不再添加标题、作者/组织/事件/时间/仓库头部或引用竖线；尖括号仍转为全角，防止at标签触发提醒。身份、时间和仓库等元数据只保存在后台，不应从群消息正文推断作者身份。8KiB上限按这个最终展示文本计算。repository 是未验证的用户输入，不用于项目授权，不据此认定员工负责哪个仓库。

允许的状态为 pending、sending、delivered、unknown、blocked（存储也预留 rejected）。unknown 表示结果不确定，不能当作“没发出去”。消息POST异常保守进入unknown；获取token等确定未尝试POST的失败会延后，并保留任何更早的发送不确定性。尚无按飞书业务错误码区分的已知拒绝分类。

## Worker 集成

宿主负责以下对象的完整生命周期，不允许并行调用同一 worker：

```python
with httpx.Client(trust_env=False) as client:
    transport = FeishuTransport(app_id, secret_store.read_feishu_secret, client=client)
    with BackupWorker(store, transport, authorize=context.authorize_delivery) as worker:
        # 在宿主的可停止后台循环里调用；无待办时延时，不能忙轮询。
        worker.run_once()
```

运行入口提供OS keyring适配，拒绝明文/未知回退backend；本机真实凭据读取尚未验收。不要把 app_secret 放进源码、环境文件或命令行。HTTP client 不得启用记录正文/Authorization 的调试 hooks；宿主不得打印 worker job。

投递前持久化 sending 和 first_attempt，保留原群、目标版本和 UUID。进程崩溃后由获得同一路径独占 flock 的 worker 将 sending 恢复为 unknown。60秒后可再次尝试，同一 first_attempt 起50分钟内使用同一 UUID；超过窗口保留 unknown，停止自动发送。墙钟回退也停止相关重试。此策略仍依赖飞书真实幂等行为。授权Vox群探针已验证短间隔重复UUID返回同一消息且读回只有一条；50分钟重试窗口及故障恢复尚未实测。

配置撤销、员工禁用、目的地变更会使待投递记录 blocked，不自动改投。关闭enabled拒绝新写入并延后worker取出的任务，不会将积压隔离为blocked。此版本无自动解除 blocked 或 unknown 的运维端点。

## 部署前必须补齐

1. 飞书 SSO 与员工账号绑定；桌面显式提交、持久队列、保守7KB预检和同步状态已实现，但尚未安装配置并完成端到端验收（当前API只接受提交正文，尚无input_result事件或AI回复采集）；当前不能说“点击发送已自动备份”。
2. 已实现宿主启动/停止、keyring provider、单worker循环及资源清理；仍需实际部署平台凭据、故障停机与运维验证；实际部署只允许单主机本地磁盘，禁止 NFS、多副本共享SQLite。
3. 入站请求体上限、每员工速率/队列配额、磁盘水位、敏感文本策略、配置管理与不含正文的运维审计。
4. 保留期、删除、外部 tombstone/restore epoch、恢复演练；没有这些不能把拷贝旧数据库后启动 worker 当作安全灾备。
5. TLS反代只暴露这三个路由；保护身份数据库、备份DB/WAL与快照，使用加密卷、专用OS用户；不得把正文DB放进普通日志/诊断上传。
6. 在授权测试群运行能力探针和真实端到端验证，核对机器人权限、群成员、接收目标及幂等回执。已完成授权群的真实机器人发送、重复UUID和读回探针；应用凭据部署、客户端到服务端的端到端链路仍待验证。

## 验收与回滚

先验证重复提交、跨员工拒绝、事务失败回滚、进程重启、超时UUID重试、超窗停发、配置撤销、令牌刷新和非法回执。再进行授权测试群与桌面实机测试，然后按5人→20人→团队灰度。指标至少包括 accepted/delivered/unknown/blocked、队列年龄、失败率、磁盘空间；不得采集正文作为指标标签。

回滚顺序：停止 worker → 禁止新备份写入 → 保留DB/WAL及客户端待同步项 → 回退应用代码。不要删除 outbox，不要重新生成 eventId/UUID，不要对 unknown 一键重发。部署门禁解除前，以上属于计划而非上线证据。

接口依据：[发送消息](https://open.feishu.cn/document/server-docs/im-v1/message/create)、[企业自建应用 tenant_access_token](https://open.feishu.cn/document/server-docs/authentication-management/access-token/tenant_access_token_internal)。实时页面正文未能由本次网页工具提取，真实租户行为以授权联调为准。

## 显式启动入口（开发/预发布）

安装可选依赖：`pip install -e '.[backup]'`。从 docs/examples/backup-service.json 复制一份到受控配置路径。data_dir须为专用私有目录（权限0700）；配置只保存keyring引用，不允许app_secret等未知字段。默认enabled=false、targets为空，不会启动飞书worker。

使用OS凭据库保存两个值，例如 `python -m keyring set vox-agent-backup bootstrap`、`python -m keyring set vox-agent-backup feishu-app`，按交互提示输入。读取器只接受macOS、SecretService、Windows、KWallet原生backend；不读取lark-cli的登录缓存，不把个人扫码token当作应用secret。bootstrap引用仅在身份库没有有效凭据时读取，已有有效凭据时不再读取；首次bootstrap值至少24字符；它用于企业管理员API身份，不能发给全体员工共用。后续配置可去掉bootstrap_secret_ref，使用已持久化的凭据；跳过重新读取不等于撤销原管理员凭据，正式入职流程仍需签发个人凭据并显式撤销bootstrap凭据。

启动：`python -m engine.backup_runtime --config /absolute/path/backup-service.json`。只允许127.0.0.1或::1，默认127.0.0.1:8766、单进程、关闭访问日志；TLS反代配置与部署审批仍未完成。配置enabled=true并提供目标白名单后才启动worker；一个目标包含id、version、org_id、chat_id、allowed_users。不可将飞书open_id直接当作现有Vox用户ID，SSO绑定仍待实现。

Lifespan创建并持有身份库、审计库、备份库、HTTP客户端和线程。shutdown先停止worker并等待在途请求，再关闭数据库和client。启动抢锁失败会撤销本次资源；运行中worker异常会关闭写入并让healthz返回503，不输出异常正文。enabled=false时不读取飞书app secret。当前HTTP超时是httpx阶段超时，尚未提供强制总截止时间；因此异常网络情况下的强制退出仍需进程管理器与恢复演练。

## Vox群联调发现（2026-09-26）

用户身份已定位Vox内部私有群，群内4位用户、3个机器人。当前CLI应用cli_a946ce111cf95cd2以bot身份调用群成员接口返回232011（不在群内）。旧CLI的bot info通用封装返回空data，不能据此推断机器人名称或OStag身份。用户明确授权邀请该应用入群，并完成im:chat.members:write_only增量扫码；邀请API成功，无无效或待审批ID，随后以bot身份读取成员成功，确认入群。最新群信息显示4位用户、5个机器人（可能含用户并行添加的机器人，不能把全部变化归因于本次邀请）。随后经用户明确批准发送了合成能力探针；同UUID两次调用返回同一消息ID，读回匹配且群中只有一条（reports/feishu-live-probe.json）。未将此群写入默认启用配置。

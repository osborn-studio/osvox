# 飞书备份服务端增量：集成与部署门禁

本增量是可测试的独立服务组件，**尚不能直接生产部署**。未提供隐式开启的入口，不挂载到 engine.server，不经使用静态共享令牌的现有 TS gateway。

## 已有接口

宿主以 BackupAppContext(auth_service, backup_store, targets, enabled=False) 创建上下文，调用 create_backup_app(context)。auth_service 必须使用 enterprise 模式；当前仅支持既有员工 API credential，尚无飞书 SSO。

- POST /v1/input-backups：Bearer 认证，JSON eventId、targetId、text、可选 repository。202 表示本地事务持久接受，**不表示飞书已投递**。
- GET /v1/input-backups/{event_id}：仅当前组织、当前员工的 eventId 可见，返回 eventId/status/messageId，不返回正文。
- GET /healthz：进程存活与接收开关，不代表 worker 或飞书健康。

eventId 是客户端为一次明确提交生成并持久保存的稳定 ID。复用 ID 但改变内容得到409；相同内容重放返回当前状态，不新建记录。targetId 只能引用宿主注入的白名单，员工名单须精确匹配。数据库raw_payload保存原始提交；飞书展示使用全角尖括号及逐行引用，防止at标签触发提醒和伪造头部。8KiB上限按这个最终展示文本计算。repository 是未验证的用户输入，不用于项目授权，不据此认定员工负责哪个仓库。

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

Secret provider 是受保护凭据库的适配点，尚未提供部署平台适配。不要把 app_secret 放进源码、环境文件或命令行。HTTP client 不得启用记录正文/Authorization 的调试 hooks；宿主不得打印 worker job。

投递前持久化 sending 和 first_attempt，保留原群、目标版本和 UUID。进程崩溃后由获得同一路径独占 flock 的 worker 将 sending 恢复为 unknown。60秒后可再次尝试，同一 first_attempt 起50分钟内使用同一 UUID；超过窗口保留 unknown，停止自动发送。墙钟回退也停止相关重试。此策略仍依赖飞书真实幂等行为，尚无真实联调证明。

配置撤销、员工禁用、目的地变更会使待投递记录 blocked，不自动改投。关闭enabled拒绝新写入并延后worker取出的任务，不会将积压隔离为blocked。此版本无自动解除 blocked 或 unknown 的运维端点。

## 部署前必须补齐

1. 飞书 SSO 与员工账号绑定；桌面持久缓冲、明确提交事件、8KiB预检和失败状态（当前API只接受提交正文，尚无input_result事件或AI回复采集）；当前不能说“点击发送已自动备份”。
2. 宿主启动/停止、受保护 secret provider、单 worker 循环和身份数据库所有权；实际部署只允许单主机本地磁盘，禁止 NFS、多副本共享SQLite。
3. 入站请求体上限、每员工速率/队列配额、磁盘水位、敏感文本策略、配置管理与不含正文的运维审计。
4. 保留期、删除、外部 tombstone/restore epoch、恢复演练；没有这些不能把拷贝旧数据库后启动 worker 当作安全灾备。
5. TLS反代只暴露这三个路由；保护身份数据库、备份DB/WAL与快照，使用加密卷、专用OS用户；不得把正文DB放进普通日志/诊断上传。
6. 在授权测试群运行能力探针和真实端到端验证，核对机器人权限、群成员、接收目标及幂等回执。当前测试使用 MockTransport，未验证租户配置。

## 验收与回滚

先验证重复提交、跨员工拒绝、事务失败回滚、进程重启、超时UUID重试、超窗停发、配置撤销、令牌刷新和非法回执。再进行授权测试群与桌面实机测试，然后按5人→20人→团队灰度。指标至少包括 accepted/delivered/unknown/blocked、队列年龄、失败率、磁盘空间；不得采集正文作为指标标签。

回滚顺序：停止 worker → 禁止新备份写入 → 保留DB/WAL及客户端待同步项 → 回退应用代码。不要删除 outbox，不要重新生成 eventId/UUID，不要对 unknown 一键重发。部署门禁解除前，以上属于计划而非上线证据。

接口依据：[发送消息](https://open.feishu.cn/document/server-docs/im-v1/message/create)、[企业自建应用 tenant_access_token](https://open.feishu.cn/document/server-docs/authentication-management/access-token/tenant_access_token_internal)。实时页面正文未能由本次网页工具提取，真实租户行为以授权联调为准。

# 阶段 0：飞书会话协议与能力探针

日期：2026-09-27。依据：`2026-09-27-feishu-conversations-sidebar.md` 设计 v3。
本文件描述后续实现的契约及验证边界，不表示 `/v1/conversations` 已实现。

## 信任边界与协议

- 首版单 app、单 tenant；团队服务持有机器人凭据，macOS 只持有服务会话凭证。
- 身份来自已认证 Feishu principal，绑定 `(app_id, tenant, organization, active user)`；拒绝 bootstrap / 非 SSO、禁用身份与错 app/tenant。
- 客户端仅使用服务签发的随机 conversation ID。每次读、写、分页均验证归属；不接收客户端指定的飞书 chat_id 作为授权依据。
- 列表只包含个人频道 DM 与机器人/当前用户的共同群；外部群、跨租户、拒绝列表过滤。缺失 external/tenant 字段或成员分页不完整时不能视为内部共同群。
- 未获 Vox 共享政策授权的群仅发送及显示本人经 Vox 的提交；不返回他人消息、回复、引用。不得通过时间戳、首次观测、退群重进游标推导历史授权。
- 成员展示缓存不授权正文读取或投递；每次操作重新校验。网络错误与权限失败明确报错，不伪装成空列表或成员不在群。

| 计划中的 Vox 接口 | 契约 |
|---|---|
| `GET /v1/conversations` | authenticated principal 的 DM + 已校验共同群；携带能力（个人频道、仅发送、共享可读），DM 不承诺 AI 回复 |
| `POST /v1/conversations/{id}/messages` | 输入 `{eventId, text}`；主体、目标、正文相同的重放返回原结果；同 eventId 异正文/异目标返回 409；202 仅代表可靠接收 |
| `GET /v1/conversations/{id}/messages` | 服务端授权后的记录；游标绑定主体、会话、查询条件、政策版本；`Cache-Control: no-store`；客户端 ephemeral session |

消息状态：`pending → sending → sent`；不确定投递为 `unknown`，确定失败为 `failed`，撤销成员资格为 `membership_lost`。崩溃后的 `sending` 恢复为 `unknown`。相同 delivery UUID 只能在飞书去重时间窗内有界重试；超过时间窗不盲发。首次 DM 原子保存返回的 `message_id + chat_id`。

错误类型至少区分：身份失效、授权失败、幂等冲突、限流、上游不可达、上游协议错误、不确定投递。不能把所有失败归类为 unknown；API 数值码可用于机器分类，外部错误正文不得直接进入安全日志。

客户端失效范围：登出/换号/换 origin/401 清理账户正文、草稿、游标并隔离队列；单会话 403 只撤销该会话。异步返回校验账户/origin/selection/generation。飞书记录不进 `HistoryRecord`、输入备份或 Agent 执行路由。

## 探针使用与批准边界

默认离线，仅构造请求；不读取 Keychain、不解析本机 CLI 登录状态、不获取 tenant token、不建立 HTTP client。

```bash
python scripts/verify_feishu_conversations.py
python scripts/verify_feishu_conversations.py --dry-run --operation members --chat-id oc_fixture
python scripts/verify_feishu_conversations.py --dry-run --operation history --chat-id oc_fixture
python scripts/verify_feishu_conversations.py --dry-run --operation dm --user-id ou_fixture
```

`oc_fixture` / `ou_fixture` 只是本地测试标识，不能拿来做真实请求。DM 的正文仅为固定合成内容，UUID 是待替换占位符。**DM POST 永远只构造，不执行，即使传入 `--execute`。**

真实 GET 路径具备显式 `--execute`，且必须传入已审阅 dry-run 的 `--plan-sha256`。摘要绑定接口、目标、参数和最大页数；参数变化必须重新生成计划。摘要不包含凭据，也不是签名或授权证明，命令选项不能替代负责人批准。操作前必须逐次确认目标、接口和请求数量。未批准不得执行：

- `chats`：查询机器人群列表；`members`：查询一个明确批准群的成员；`history`：只读一个明确批准会话的一页消息。
- 默认最大一页；列表若 `has_more=true` 且额度用尽，返回 `page_budget_exhausted`，不返回“完整”的部分列表。
- 只对负责人明确批准的多页请求增加 `--max-pages`（上限 20）。每一页都是一次额外调用；不按条数猜测分页结束。
- history 只接受 `--max-pages 1`，永远只读一页，报告 `sample_only=true`；`complete=false` 表示该页有后续页，不代表完整历史。
- 凭证只能在交互终端用隐藏输入临时传入 tenant access token；不用 App Secret，不接受命令行 token 或 stdin 管道凭据。凭据仅在本次进程内存中使用。
- 固定 HTTPS origin；关闭环境代理继承、重定向和重试。收到 HTTP 429 或业务码 230020 后立即返回 rate_limited；不自动补发请求。
- 只打印页数、条数和字段完整性计数；不打印消息、成员名称、响应错误文本、游标、身份凭据。失败无 traceback。
- 本工具是运维能力探针，不是生产会话授权服务；统计数字、external 字段存在和 HTTP 成功都不证明用户获准读取正文。

## 本地验证与边界

`tests/test_feishu_conversations_probe.py` 使用 httpx.MockTransport，覆盖空/短页继续分页、成员 open_id、external/tenant 字段缺失、循环/缺失游标、分页额度、权限失败、HTTP/业务限流、重定向、异常信息去敏、单页历史、DM 禁止发送和默认不联网。

fake transport 的成功只能证明请求构造、解析与错误处理符合测试假设，不能证明真实 scope 已开通、机器人已入群或当前租户允许读取非 @ 消息。

阶段 2 之前仍需负责人批准并取得真实证据：非 @ 群历史、成员分页、缺权限响应，以及单独受控 DM 发送返回 chat_id。最后一项需要另外设计并审核最小发送操作，不通过这个只读探针绕过发送批准。

# 阶段 2 实施准备与 osstack Graph 校验

状态：PREPARED，未开始阶段 2 实现，未执行图、未部署。
依据：阶段 0 真实租户门禁仍未完成，阶段 1 GUI/XCTest 验收仍待完成。

## 代码核对与实施顺序

当前 `Principal` 已有 `auth_method`；`RuntimeAuthService` 只对 `vox_sso_` 路由至 FeishuLoginService，其他 bearer/bootstrap 仍可通过原有备份认证。不能复用 `require_principal` 来宣称会话已限定为飞书身份。

`FeishuLoginService.authenticate` 已检查用户 active、身份 app_id 与 tenant→org 映射；复用并补齐这些规则，不另建一套宽松身份校验。锁顺序继续是 auth.identity_lock → login.lock，避免运行时线程与 HTTP 请求发生锁反转。

门禁解除后的实施顺序：

1. 先补失败测试：非 Feishu principal、bootstrap、伪装 token 前缀、错 app/tenant/org、禁用用户、缺失身份映射；合法 Feishu session 才通过会话身份依赖。
2. 新增 `require_feishu_principal`。每次请求依赖真实认证服务及身份表，不接受 body/header 声明的 actor、tenant、role。保持输入备份现有认证兼容行为。
3. 在 RuntimeSettings 与 BackupAppContext 引入独立 `conversations_enabled=false`；四种 backup/conversations 开关组合各自独立，关闭不能把积压记录改投别处。
4. 增加 strict/extra-forbid conversation_policy：拒绝未知配置字段、布尔冒充数字、不合法 chat ID；共享群政策包含设立主体、生效时间、撤销/版本与审计依据。该配置不是仅凭群 ID 即获得共享权的捷径。
5. 新增团队部署说明：受控主机、HTTPS、单进程、持久私有目录、OS 凭据存储、可信反向代理、Host 与 IP 限流边界；员工客户端无 app secret。不要把本机 loopback 示例当作团队部署结果。
6. fake provider/transport 回归、Claude 只读审计、osstack 验证；输出具体证据后停下回报。

## 测试与接受条件

计划改动范围：`engine/backup_app.py`、`engine/backup_runtime.py`、`engine/feishu_login.py`、相关测试与 `deploy/feishu-service/README.md`。本次准备没有修改这些实现文件。

- 新身份依赖拒绝上述所有负例，合法 SSO 放行。
- 两个开关四种组合测试；校验非法配置无法启动。
- 伪造 Forwarded / X-Forwarded-For 不改变未经信任客户端的限流身份。当前登录入口使用 request.client.host，必须与 uvicorn/proxy 实际信任配置一起测试，不能只检查应用层 header。
- 独立测试后运行 Python 全量与 Ruff，记录原有 README 文案契约失败，不能隐藏或放宽断言。
- 真实 OAuth/回调及团队 HTTPS 主机仍需独立验收；fake 不替代真人扫码。
- 未经具体批准，不访问真实租户、读取真实凭据、变更应用回调或自动部署。

## Graph Engineering

规范文件：`2026-09-27-feishu-phase2-graph.json`。

使用安装中的 `code-delivery-v1` 固定模板，单轮、单写者、一次分支尝试；内部流程为 workspace → implement → freeze → review/tests → join。节点必须审计和测试同一个 candidate revision。预算取自本机模板注册表：实现预留 32768 tokens，审计预留 16384 tokens；本次离线校验不消费这些模型预算。

执行的命令：

```bash
osstack graph validate --spec docs/plans/2026-09-27-feishu-phase2-graph.json --json
```

这是**离线结构与预算编译校验**，不验证 taskRef/repositoryRef/acceptanceRef 已在可信宿主注册，也不执行开发或测试。图的 `publication=artifact_only` 不包含 push、merge 或部署。

若实际启用图执行，需要由可信宿主解析上述引用、绑定认证 scope/grant 与命令规格；不把文档引用直接当作 shell 命令，不伪造 grant。当前没有提交 `graph run` 请求。后续代码前进时必须更新 baseRevision 并重新验证，不能静默复用旧基线。

## 原生 GUI 门禁补充

全盘索引未找到 Xcode；当前开发工具仍为 Command Line Tools。没有现成的 UI_TEST/preview 环境开关可以禁止原生应用启动时的真实备份行为。后续验收应先准备独立 bundle/preferences/data root、fake engine 和禁止真实备份的测试入口，避免启动生产配置触发未批准的调用。此处仅记录验收设计，不宣称已运行 GUI 测试。

离线校验结果：`valid=true`；编译器 `code-delivery-functional-v4`；8 个节点，最多 7 次宿主动作。specHash：`c5c2b39f92fa0e08194f48062c97111016a73ec2a8fcc9f9e700b6db77dc8901`。原始输出在 `build/phase2-preparation/graph-validation.json`。

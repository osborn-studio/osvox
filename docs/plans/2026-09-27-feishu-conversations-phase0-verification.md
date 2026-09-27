# 阶段 0 验证记录

日期：2026-09-27。分支 `codex/feishu-conversations`，外置 SSD 挂载已检查。

**状态：DONE_WITH_CONCERNS。离线开发交付完成；真实租户门禁尚未完成，不能自动进入阶段 2。**

## 改动文件

- `scripts/verify_feishu_conversations.py`：默认离线的请求构造与有界只读探针。
- `tests/test_feishu_conversations_probe.py`：fake transport 单元测试，不连接真实租户。
- `docs/plans/2026-09-27-feishu-conversations-protocol.md`：计划中的服务契约、隐私边界、探针运行和批准规则。
- `docs/plans/2026-09-27-feishu-conversations-sidebar.md`：追加官方原页证据表，保留原设计决策。
- 本验证记录。

## 安全与范围

默认或 `--dry-run` 不创建 HTTP client，不读凭据。DM 发送永久为构造预览，即使 `--execute` 也拒绝。真实执行路径只支持 GET，默认最多一页、没有自动重试，不跟随重定向；关闭环境代理继承。token 只允许终端隐藏输入，隐藏输入失效立即失败，凭据仅留本次进程内存。

输出只含结构化请求预览或计数，错误只含静态类别；不输出成员姓名、消息正文、服务端错误文本或 traceback。列表分页错误不返回部分成功；历史仅一页明确标识完整性，不用于推断权限。

本阶段没有调用真实飞书租户、没有发送消息、没有改权限/回调、没有读取 Keychain。仅访问公开官方文档及本地 CLI `--help`。

## 官方证据

已直接读取官方 llms 顶层索引、消息/群组模块索引和四个端点 Markdown 原页。文档链接、scope 选项及频控在设计文档 §9；下载副本和 SHA256 在本机 `build/phase0-verification/`，不作为代码提交。

这次核实的是官方文档内容，不是租户的实际配置或行为。没有把 bot 的读取能力等同于用户授权。历史 scope 停止新增的说法未另行核实，已显式标注不作为实现前提。

## 验证结果

- TDD：新增测试在实现前收集失败（缺少脚本模块），实现后通过。
- 专项：`python -m pytest -q tests/test_feishu_conversations_probe.py`，43 passed。
- Ruff：新增脚本与测试通过；`git diff --check` 通过。
- 默认 CLI 和 DM dry-run 已运行，只有请求结构输出，无网络请求。
- Python 全量：1414 passed、4 skipped、1 failed、1 warning。失败仍为 `test_instruction_contract.py:29` 的既有 README 文案断言，阶段 1 已在 `5af42dd` 复现。
- osstack Loop：本地 execute 检查 diff，两个 verifier 分别执行专项测试与 Ruff；成功。证据在 `build/phase0-verification/loop-final.md`。
- 本阶段未改 Swift，无需重跑原生构建；阶段 1 的 XCTest 缺失和 GUI 未验收限制仍存在。

## 手测与残余门禁

只进行了离线 CLI 操作，没有真实飞书手测。下一步需负责人明确批准具体会话、接口、次数后逐项执行：

1. 在明确批准的测试群读取一页非 @ 历史，验证当前租户的 scope 和消息可见结果。
2. 在批准群验证成员分页与明确的权限失败场景，禁止通过修改生产权限来制造错误。
3. 另行确认收件人、机器人身份和合成正文，再验证 DM 返回 `chat_id`。本探针没有发送入口。

这些真实结果不能由 fake transport、官方文档或模型审计代替。本阶段不部署、不推送、不自动启动下一阶段。

## Claude CLI 审计与修订

使用 `claude` 技能的只读模式调用，响应 `modelUsage` 确认为 `claude-opus-5-5`。证据保存在 `build/phase0-verification/claude-review.json`。

采纳：dry-run 中显式预算与执行摘要核对；隐藏输入失败不回显；去除 transport/JSON 原异常链；HTML 错误分类；ASCII 凭据校验；fake CLI 执行成功与失败路径均验证安全 client 参数及输出去敏。审计新增回归测试先失败后修复通过。

历史探针依交接仍为一页抽样，没有采纳“必须遍历完历史才算成功”的建议；`sample_only=true` 与 `complete` 分别表示探针模式和是否有后续页，明确禁止据此推断授权。鉴权业务错误码的更多映射和空列表可能省略 items 的行为缺少本次已核实证据，保持拒绝处理；未预先放宽校验。它们仍需受控实测，当前未知 HTTP 400 不宣称已经精确区分过期 token。

与设计的偏差：无；增加的计划摘要是防止已审阅请求与执行参数意外不一致，不替代负责人逐次批准。阶段 1 的本机 GUI/XCTest 遗留门禁没有因此关闭。

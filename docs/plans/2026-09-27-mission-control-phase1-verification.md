# 阶段 1 验证与交接

日期：2026-09-27。分支：`codex/feishu-conversations`。
工作目录：`/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents-feishu-conversations`。

**状态：DONE_WITH_CONCERNS。代码已完成并本地提交；GUI 发布验收门禁仍未通过，不应视为可发布。**

## 提交与改动

- `b2aadd7`：保存设计与交接文档，未改写已确认的产品决策。
- 本报告所属阶段 1 实现提交：默认隐藏任务总览、通用设置开关、审批定位与测试。
- 未推送、未开 PR、未安装或部署应用；没有进入阶段 0 或阶段 2。

改动文件：

- `macos/VoxLog/UI/Chat/MissionControlNavigation.swift`：共享偏好、工作区选择、审批请求消费、有效审批焦点规则。
- `macos/VoxLog/UI/Chat/ChatSidebar.swift`：关闭时整个工作区区块与 ⌘1/⌘2 不进入视图树。
- `macos/VoxLog/UI/Settings/GeneralSettingsTab.swift`：双语高级开关，默认关闭。
- `macos/VoxLog/UI/Chat/ChatWindowView.swift`：偏好响应、防御性渲染、冷窗口请求消费、重复定位、审批后恢复滚动、同数量消息重新定位、丢弃旧 Agent 的晚到历史加载结果。
- `macos/VoxLog/UI/AppState.swift`、`macos/VoxLog/VoxLogApp.swift`：开窗前保留待定位 ID，保留原通知兼容路径。
- `macos/VoxLogTests/MissionControlTests.swift`：调整已被新需求取代的默认工作区断言。
- `macos/VoxLogTests/MissionControlVisibilityTests.swift`：5 组行为测试和 1 组源码接线检查。
- `scripts/verify_mission_control_navigation.py`：CLT 环境的独立断言执行器，不冒充 XCTest 或 GUI 测试。

Operations、引擎、飞书实现与 `MissionControlView` 均保留。权限卡仍使用现有精确 scope 与 Approve/Deny 操作；卡片按当前 Agent 过滤，已处理卡仍留作审计记录。

## 验证

所有输出保存在本工作目录的 `build/phase1-verification/`，该目录不提交。

| 检查 | 实际结果 |
|---|---|
| SSD / 分支 | 外置 SSD 已挂载；使用指定 worktree 与分支 |
| 新测试先失败 | 独立 harness 在新增导航实现前编译失败（缺少实现文件）；实现后断言通过 |
| Swift 原生构建 | `swift build --package-path macos --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk` 通过；有既有编译/链接警告 |
| XCTest | `swift test --package-path macos --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk --filter MissionControl` 失败：CLT 无法解析 `XCTest`；**没有运行 XCTest** |
| 替代断言验证 | `python3 scripts/verify_mission_control_navigation.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk` 通过：5 组行为断言 + 1 组接线检查 |
| Python 全量 | 使用主仓库已有 `.venv/bin/python -m pytest -q`，在本 worktree 执行：**1371 passed、4 skipped、1 failed** |
| Python 失败归因 | `test_instruction_contract.py:29` 断言 README 必须有旧句“不是换名版录音工具”；在 `5af42dd` 原始文件独立复现同一失败（1 failed、1 passed）。本阶段未改 README 或该测试 |
| Ruff | 新增验证脚本检查通过 |
| Diff | `git diff --check` 通过 |
| osstack | 本地 Loop execute=`git diff --check`、verify=独立 harness，成功；最终证据见 `loop-final.md` / `loop-final.json` |

独立执行器直接编译生产导航代码，提取现有 `AgentWorkspace` / `PermissionApproval` 声明，并运行测试文件中的相同方法。它仅替换 XCTest 断言与本测试不涉及的本地化函数；**不验证 SwiftUI 布局、生命周期时序或真实按钮交互**。

osstack doctor 的 instruction-mirror 报错与 CLAUDE.md 已确认的分工例外一致，因此未改写指令文件。Graph CLI 已检查；执行图要求显式可信 graph host、scope、grant，本阶段使用本地 Loop，不宣称执行过 Graph Engineering 图。工具生成的 task archive 移到 `build/phase1-verification/osstack-*-tasks/` 保存，不提交。

## Claude Opus 5.5 审计

通过 `claude` 技能的只读、无工具模式执行两轮 CLI 审计，响应 `modelUsage` 确认为 `claude-opus-5-5`。原始结果在 `claude-review.json` 和 `claude-followup.json`。

已采纳并修复：

1. 已批准/拒绝/过期审批不再让后续消息持续滚回旧卡。
2. 审批关联的 Agent 暂时不在引擎名单时，保留打开的会话；用户主动切换 Agent 后解除保留。
3. 侧栏布局重建时只定位仍有效的待审批项。
4. 历史消息异步加载完成后重新定位，覆盖两个 Agent 的消息数量相同但布局不同的情况；旧 Agent 的晚到结果不覆盖当前选择。

未采纳的错误判断：任务总览本来只渲染 `model.pendingApprovals`，不存在可点击已处理审批的常规入口；菜单使用的 `pendingApprovals` 本来已经过滤过期项。第二轮审计已撤回这两条。

兼容通知可能造成同一次请求两次相同定位；按交接要求保留，操作幂等，不会批准或拒绝权限。

## 手测：尚未执行

没有启动绑定现有真实备份服务的应用进行测试，以免触发未经本次批准的真实飞书调用。静态源码检查不能代替下面的 GUI 门禁。

需在隔离测试配置（禁用输入备份、无真实飞书凭据、假引擎审批）或明确批准的测试环境中执行：

| 步骤 | 期望 | 当前结果 |
|---|---|---|
| 清除测试偏好后启动；按 ⌘1/⌘2 | 无工作区区块；不进入任务总览 | 未执行 |
| 通用设置打开开关，再关闭 | 工作区恢复；打开不抢会话；关闭立即显示 command | 未执行 |
| 窗口关闭时点击菜单待审批入口 | 冷窗口打开对应 Agent、准确定位卡片 | 未执行 |
| 同一待审批 ID 重复点击 | 再次定位相同卡片 | 未执行 |
| 从任务总览打开审批 | 与菜单入口一致 | 未执行 |
| 审批卡核对完整 scope，分别批准/拒绝 | 动作正确、留下审计卡；后续回复恢复跟随 | 未执行 |
| 等待过期或模拟外部处理，再折叠/展开侧栏 | 不跳回失效审批卡 | 未执行 |
| 两个 Agent 各有 200 条不同高度历史 | 切换并加载后仍准确定位审批 | 未执行 |

## 偏差、残余风险与下一步

- 产品范围无偏差；额外的小修限于审批定位所需的滚动、加载竞争与卡片 Agent 过滤。
- 缺完整 Xcode，XCTest 未运行；独立断言通过不能替代这个验收项。
- GUI 验收未完成，因此没有部署或发布。需在可控测试环境完成上述检查。
- 名单外审批 Agent 的会话沿用现有全局语音目标同步语义；此阶段未增加新 roster 合并规则，后续阶段 3 再处理。该边界需一并手测。
- 当前引擎消息缓存存在既有跨 Agent 展示问题（有 taskId 的消息可加入当前缓存）；本次只隔离审批卡，未扩大为消息存储重构。
- 待审批仍有效期间，消息更新会保持审批可见；用户点击“滚到底部”可解除焦点。
- README 文案契约测试属于基线失败，留待单独修复，没有降低或跳过其断言。
- 本阶段未触碰真实飞书租户。阶段 0 能力探针、后续 OAuth / 团队部署门禁仍未执行。

按交接约定停在阶段 1，等待负责人下一步指示；不得自动进入下一阶段。

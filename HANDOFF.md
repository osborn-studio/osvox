# HANDOFF — P3.3E Live Interim Turns（交给 Codex 执行）

> 本文件自包含。Codex 不自动展开 `@import`，所以先按顺序读这些文件再动手：
> 1. `CLAUDE.md`（本仓库完整规约）2. `AGENTS.md` 3. 本增量计划 `docs/product/2026-07-25-p3.3e-live-interim-turns-plan.md`
> 4. 父规格 `docs/product/2026-07-19-phase3-conversation-sessions.md` 5. 现状锚点 `docs/RESTART_ANCHOR_2026-07-25.md`

## 0. 你是谁 / 干什么
仓库：`gilosbornhello/vox-agents`（本地 `/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents`），当前 `main`@`54a7aca`。
任务：实现 **P3.3E — 实时中间态两栏刷新**。把流式管线**已有的** `transcript.partial` 事件接进临时会话的一条新 **live 草稿通道**，让面对面/远程翻译两栏能"边说边显"，最终由既有 `transcript.final` turn 平滑收敛覆盖。

## 1. 铁律（违反即返工，来自 P3.3 spec 的 Boundaries + 仓库踩坑史）
- **raw audio 绝不进会话**（spec 假设4 + Boundaries「Always: keep raw audio out」）。本增量只传"中间语音事件+可选中间翻译文本"，不传音频。
- **不新增 ASR/翻译 provider 路径**（复用现有事件）。
- **不改 turn v1 schema**；live 用**并列**的新 schema `voxagent.conversation.live` v1。
- live 草稿：**不进 `turns` deque、不占 `next_sequence`、不落库/审计文本**（审计只记 actor/session/action/mode/langpair/count）；内存态、随 session 过期清除。
- 会话保持临时、token-scoped、bounded；token 仅存 SHA-256，比对用 `hmac.compare_digest`；错误不回显 token/文本/hash。
- **bool 与 int 分开校验**（`isinstance(True, int)` 为真的坑）。
- MCP 模块在 `voxagent_mcp/`，**绝不建顶层 `mcp/`**（会 shadow MCP SDK）。
- `engine/server.py` 里 live 的**静态路由必须注册在任何 `/{param}` 通配路由之前**（Starlette 按注册顺序匹配）。
- `packages/contracts` 是 `file:` 依赖，**改完必须 `npm run build --workspace packages/contracts`**，否则 `services/api-ts` 用旧 dist。
- Python 响应字段一律 **camelCase**（gateway 用 Zod 校验；engine 不校验 enum，脏值会延到 gateway 才炸）。
- 引擎测试用 `TestClient(app)` **不带 with**（避开 heavy lifespan）；fixture 重绑 broker 单例。
- `apps/gateway` 不是死代码，别删。

## 2. 两个已定的默认裁决（照此实现，无需再问）
- **D1 草稿不 replay**：finals 走既有 `replay_turns`（权威/有序/幂等）；live 草稿是尽力而为、可丢的当前态，只通过新 `GET .../live` 取"每 role 最多一条当前草稿"。
- **D2 第一版只传中间语音**：`transcript.partial` 必带；中间翻译文本**可选**（有则带，前端显；无则前端只显原文半句）。不为此造 `translation.partial` provider 路径。

## 3. 关键现有代码（先读再改）
- Broker：`engine/conversation_sessions.py`
  - 复用：`_active_session_locked`、`_authenticated_participant_locked`、`_language`、`_token_digest`、`_required_text`、`_prune_expired_locked`、`_snapshot`。
  - 现有 `publish_turn` 只收 `speech.type=="transcript.final"` + `translation.type=="translation.final"`，严格引用匹配后 append 进 `session.turns` 并 `next_sequence += 1`。**live 不要走这条**。
  - 数据类 `_ConversationSession` 需加字段：`live_drafts: dict[str,_LiveDraft]`（每 role 一条，含 revision 单调校验）。
- Engine 路由：`engine/api/conversation_sessions.py`（已有 host `/v1/conversation-sessions`、`/end`；public `claim`、`GET/POST .../turns`）。live 两路由加进同一个 `/public` allowlist。
- 契约：`packages/contracts/src/conversation.ts`（已有 `speechFinalEventSchema`/`translationFinalEventSchema`、turn schema）。加 live schema/请求体。
- Gateway：`services/api-ts/src/routes/conversation.ts`。
- Mobile：`mobile/voxagent-companion/src/`（两栏屏 + QR join）。
- 事件类型现状：管线已有 `"transcript.partial"`/`"transcript.final"`；翻译有 `translation.final`/`completed`/`failed`，**无 partial**（故 D2）。

## 4. 执行顺序（每个 Task 一个 `codex/*` 分支 + 一个 PR，TDD：先写失败测试→实现→绿→提交）
按 `docs/product/2026-07-25-p3.3e-live-interim-turns-plan.md` 第 5 节的 Task 1→5：
1. **Broker live 草稿协议**（Python 纯单测）：`publish_live` / `read_live`、revision 单调、每 role 单条、final 落地清同 seg 草稿、容量/字段上限、非 ACTIVE/错 token 拒绝、bool≠int。
2. **Engine HTTP `/public/.../live` 两路由 + 隔离测试**：host 不能发 guest 方向；未知/过期/错 token 统一 401/404；审计只记元数据。
3. **Contracts + Gateway**：加 live schema/请求体 → **build contracts** → gateway 严格 Zod + 头透传 + allowlist 放行。
4. **Mobile 两栏实时草稿渲染**：进行中半句(斜体/淡色) → final 到达替换定稿；草稿不写 AsyncStorage/不落日志/无 token 持久化。
5. **安全证据 + runbook**：`docs/security/p3.3-*.md` 加 live 条目；`docs/mobile/CONVERSATION_DEVICE_RUNBOOK.md` 加 live 物理验证行标 `PENDING`（不可由模拟器声明通过）。

## 5. 每个 Task 必须全绿的门
```bash
# Python
.venv/bin/ruff check .
.venv/bin/python -m pytest tests/test_conversation_sessions.py -q
.venv/bin/python -m pytest tests --ignore=tests/test_engine_e2e_claude.py -q
# TS 契约 + 网关（改契约后必须先 build）
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm run test  --workspace services/api-ts
# Mobile
npm run typecheck --prefix mobile/voxagent-companion
npm test --prefix mobile/voxagent-companion
```

## 6. 验收（P3.3E Done）
- 所有确定性门通过（上面全绿）。
- live 草稿：可发可读、每 role 单条、revision 单调、final 落地即清、随 session 过期消失；不进 replay、不占 sequence、不落库审计文本。
- 两栏"边说边刷新"，final 平滑收敛。
- raw audio 仍不进会话；无新 provider 路径。
- 物理设备行保持 `PENDING`，待具名操作员跑 release build（勿由模拟器声明通过）。

## 7. 分支/PR 约定
- 从最新 `main` 开 `codex/p3.3e-live-<task>` 分支；提交信息用 `feat(conversation): ...` / `test(conversation): ...`。
- 每 Task 独立 PR；PR 描述列改动文件 + 通过的门。合并前不改 turn v1、不碰 `apps/gateway` 打包脚本。

## 8. 起手命令
```bash
cd /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents
git checkout main && git pull --ff-only
git checkout -b codex/p3.3e-live-broker
# 读 §3 列的文件，然后从 Task 1 的失败测试开始
```

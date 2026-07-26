# Vox Agent — 重启锚点（2026-07-25）

> 用途：多日未动后快速恢复上下文。全部断言基于 `main`@`bb4d0dd`(2026-07-21) 与 GitHub 实测。

## 1. 一句话定位
`gilosbornhello/vox-agents`（本地 `/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents`）= VoxLog V3，macOS/Windows/mobile 语音 agent 平台，向 **"voice memory OS"**（Personal + Enterprise 单核）演进。产品主文档 `docs/product/2026-07-04-voxagent-personal-enterprise-master-brief.md`。

## 2. 最新进展 = "基于 FOREVO 的更新" = P3.3 实时翻译会话
把 FOREVO 式实时语音对话落进 Vox Agent：**P3.3 面对面 / 远程二人实时翻译会话**。
- `FACE_TO_FACE`（一机双语双栏）+ `REMOTE_QR`（QR 邀请临时访客，邀请码 5 分钟一次性、参与 token 随会话 ≤60 分钟失效）。
- 断网/切后台可重放有限轮次；会话结束即销毁临时态；转写文本不落库/审计。
- 规格 `docs/product/2026-07-19-phase3-conversation-sessions.md`；实现 `engine/conversation_sessions.py` + `engine/api/conversation_sessions.py` + `packages/contracts/src/conversation.ts` + `mobile/voxagent-companion/`；安全 `docs/security/p3.3-*.md`；runbook `docs/mobile/CONVERSATION_DEVICE_RUNBOOK.md`。
- **P3.3 A–D 确定性部分全部实现并合并（PR #44，07-21）**；物理设备行（iOS/Android 相机/深链/背景/弱网/过期）仍 `PENDING`，待具名操作员跑 release build——这是有意的 D 段交接，非已通过。

## 3. 版本 / 分支 / session 记录
- **最新 release：`v4.0.0「Mission Control」`(07-19)**；序列 v3.3.0→3.4.0(实时翻译)→3.5.0→4.0.0。
- **`main`@`bb4d0dd`(07-21) 已含 P3.3（PR #44），领先 v4.0.0 一步 → 待发下一 release**。
- **无开放 PR**；#37–#43 是 Windows 端口线（热键/ASR/LLM provider/数据迁移同步）已并。
- **真实开发由 Codex 完成**（分支全是 `codex/*`）。最新工作 session：`~/.codex/sessions/2026/07/17/rollout-2026-07-17T17-07-07-*.jsonl`（延续至 07-20）。Claude Code 那个项目目录里全是 "hello" 空探针，非开发记录。07-25 的 Codex 会话实际在 osborn-money/OStag，只是顺带提及 vox。
- 自 07-21 起 vox 休眠至今。

## 4. 本地工作区（已整理）
- 本地 `main` 已从 07-19 快进到 `bb4d0dd`(07-21)。
- 仅剩 3 个本地临时项（未跟踪，保留）：`docs/AUDIT_HANDOFF_2026-07-17.md`、`tasks/`(osstack 任务队列 json)、`macos/.local/`(gh device-id)。
- 07-17 完整审计交接见 `docs/AUDIT_HANDOFF_2026-07-17.md`；07-20 记忆快照见 [[voxagent-mobile-foundation]]（测试基线：52 API + 17 Web + 6 Mobile 全绿，PR #22 依赖安全已修）。

## 5. 下一步（backlog，按序）
1. **P3.3E 实时中间态两栏刷新**（新计划已备：`docs/product/2026-07-25-p3.3e-live-interim-turns-plan.md`）——接 `transcript.partial` 进会话 live 通道，边说边显；raw audio 仍不进会话。
2. 发 v4.1（把已在 main 的 P3.3 打包发布）。
3. Users & Roles 卡片（仍占位）。
4. retention sweeper（policy 只声明不执行）+ web retention PATCH 编辑器。
5. sherpa VAD（被真会议录音阻塞）。
6. `core/audio` 迁 `runtime/` 后删整个 V1 `core/`。
7. `engine/server.py` 神模块拆分（AppContext + 路由拆分，audit P0 第二项）。
8. mobile 真机验证 + P3.3 物理设备矩阵（runbook 已给）。
9. 公网 ingress/反代选型（只暴露 `/public` allowlist）。

## 6. 复现命令
```bash
cd /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents
git checkout main && git pull --ff-only
.venv/bin/python -m pytest tests --ignore=tests/test_engine_e2e_claude.py -q
npm run build --workspace packages/contracts && npm run test --workspace services/api-ts
npm test --prefix mobile/voxagent-companion
```

## 7. 防重犯的坑（摘自 07-17 交接）
- MCP 在 `voxagent_mcp/`，勿建顶层 `mcp/`（会 shadow SDK）。
- `engine/server.py` 静态路由须注册在 `/{param}` 通配前（Starlette 按注册顺序）。
- `packages/contracts` 是 file: 依赖，改完必须 build，否则 api-ts 用旧 dist。
- Python 响应 camelCase（gateway Zod 校验；engine 不校验 enum，脏值延到 gateway 才炸）。
- `apps/gateway` **不是**死代码（build_alpha.sh 冻结、install_from_bundle.sh 装成 LaunchAgent），勿删。

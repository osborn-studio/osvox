# CLAUDE BUILD INSTRUCTIONS: VOXAGENT Personal + Enterprise

Date: 2026-07-04
Repository: `/Users/gilbertchen/Documents/VOXLOG & VOXAGENT`
Primary executor: Claude Fable 5 or another coding agent
Goal: Build the first runnable foundation for VOXAGENT Personal and VOXAGENT Enterprise from the existing Vox Agents codebase.

## 1. Read This First

You are working in an existing product, not a greenfield prototype.

Current product:

- macOS-first voice-driven AI agent management platform.
- Python engine in `engine/`.
- TypeScript contracts in `packages/contracts`.
- TypeScript API gateway in `services/api-ts`.
- Existing macOS app in `macos/`.
- Existing root guidance in `CLAUDE.md`.

New product direction:

- VOXAGENT becomes a cross-platform voice memory operating system.
- It has two commercial editions:
  - `VOXAGENT Personal`
  - `VOXAGENT Enterprise`
- Both editions share one technical core.
- The first shippable workflow is:

```text
Record meeting -> Chinese/Japanese/English transcript -> formal minutes in Chinese/Japanese/English -> action items -> memory nodes -> Agent can query via MCP/CLI/mobile.
```

## 2. Mandatory Context Files

Read these files before changing code:

1. `CLAUDE.md`
2. `README.md`
3. `docs/product/2026-07-04-voxagent-personal-enterprise-master-brief.md`
4. `docs/product/2026-07-04-voxagent-mobile-prd.md`
5. `docs/decisions/ADR-001-voice-memory-contracts-and-device-protocol.md`
6. `docs/superpowers/plans/2026-07-04-voxagent-mobile-mcp-hardware-plan.md`
7. `packages/contracts/src/index.ts`
8. `packages/contracts/src/voice-event.ts`
9. `packages/contracts/src/history.ts`
10. `services/api-ts/src/app.ts`
11. `services/api-ts/src/lib/backend-client.ts`
12. `engine/server.py`
13. `memory/sqlite_store.py`
14. `engine/search.py`
15. `engine/cli.py`

If a listed file does not exist, inspect nearby files and continue with the closest existing implementation pattern.

## 3. Non-Negotiable Product Decisions

Preserve these decisions:

1. Two editions:
   - `VOXAGENT Personal`
   - `VOXAGENT Enterprise`

2. One shared technical core:
   - Do not build two separate backends.
   - Do not duplicate contracts for Personal and Enterprise.
   - Use edition/workspace/policy fields to branch behavior.

3. Personal edition emphasis:
   - Multilingual communication.
   - Realtime or near-realtime translation.
   - Face-to-face translation.
   - Remote QR paired conversation.
   - Personal memory.
   - Personal agent workflows.

4. Enterprise edition emphasis:
   - Private/local deployment.
   - Organizational memory.
   - Workspace permissions.
   - Auditability.
   - Device fleet.
   - Hardware and token monetization.

5. Hardware:
   - Hardware is useful for capture, trust, pairing, identity, and monetization.
   - Smart ring controls are not a priority.
   - Do not spend MVP time on ring health data, vibration choreography, or novelty wearable controls.

6. ASR:
   - First implement `mock ASR`.
   - Then add a replaceable adapter for `sherpa-onnx`.
   - Do not block the MVP on real model packaging.

7. Agent interoperability:
   - MCP and CLI are first-class surfaces.
   - Agent context must be bounded and permission-filtered.
   - Do not expose unbounded full transcripts to agents by default.

## 4. Build Scope For The First Development Pass

This first pass must build a runnable foundation, not the entire business.

Build these:

1. Shared contracts in `packages/contracts`.
2. TypeScript API routes in `services/api-ts`.
3. Python persistence and mock processing in `engine/` or `memory/`.
4. MCP server wrapper.
5. CLI commands.
6. Simulated hardware pairing and record event.
7. Mobile shell with `Capture`, `Memory`, and `Agents`.
8. Killer workflow demo.

Do not build these in the first pass:

1. Full enterprise admin console.
2. Final App Store or Play Store packaging.
3. Real hardware firmware integration.
4. Smart ring workflows.
5. Production billing.
6. Full SSO/SAML/OIDC.
7. Full compliance certification.
8. Real-time simultaneous interpretation production stack.

## 5. Required Repository Shape

Create or modify these files according to the implementation plan.

### Shared Contracts

Create:

- `packages/contracts/src/capture.ts`
- `packages/contracts/src/memory-node.ts`
- `packages/contracts/src/device.ts`
- `packages/contracts/src/token-ledger.ts`

Modify:

- `packages/contracts/src/index.ts`

Required exported schemas:

- `captureSessionSchema`
- `transcriptSegmentSchema`
- `memoryNodeSchema`
- `memoryEdgeSchema`
- `memorySearchResultSchema`
- `deviceSchema`
- `devicePairingSchema`
- `deviceEventSchema`
- `deviceToolInvocationSchema`
- `tokenBalanceSchema`
- `tokenLedgerEntrySchema`

### TypeScript API Gateway

Create:

- `services/api-ts/src/routes/capture.ts`
- `services/api-ts/src/routes/memory.ts`
- `services/api-ts/src/routes/devices.ts`
- `services/api-ts/src/routes/tokens.ts`
- `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

Modify:

- `services/api-ts/src/app.ts`
- `services/api-ts/src/lib/backend-client.ts`

### Python Engine

Create:

- `engine/voice_memory.py`
- `engine/device_simulator.py`
- `tests/test_voice_memory_contract_flow.py`

Modify:

- `engine/server.py`
- `engine/cli.py` or root `cli.py`, depending on the current command entrypoint.

### MCP

Create:

- `voxagent_mcp/voxagent_server.py` (originally specified as `mcp/voxagent_server.py`; renamed because a local `mcp/` package permanently shadows the `mcp` SDK import — see `voxagent_mcp/__init__.py`. Do NOT recreate a top-level `mcp/` directory.)
- `tests/test_mcp_voxagent_server.py`

### Mobile

Create:

- `mobile/voxagent-companion/`
- `mobile/voxagent-companion/package.json`
- `mobile/voxagent-companion/App.tsx`
- `mobile/voxagent-companion/src/screens/CaptureScreen.tsx`
- `mobile/voxagent-companion/src/screens/MemoryScreen.tsx`
- `mobile/voxagent-companion/src/screens/AgentsScreen.tsx`
- `mobile/voxagent-companion/src/api/client.ts`
- `docs/mobile/README.md`

If the repository already has a preferred mobile framework or app folder, follow it. Otherwise use Expo/React Native for the shell.

## 6. Data Model Requirements

Use camelCase for all new TypeScript contracts.

Do not change existing legacy snake_case contracts unless a test requires an additive export.

### CaptureSession

Must include:

- `id`
- `workspaceId`
- `ownerUserId`
- `edition`
- `source`
- `mode`
- `title`
- `startedAt`
- `endedAt`
- `languageHints`
- `detectedLanguages`
- `privacyLevel`
- `consentState`
- `deviceIds`
- `localOnlyUntilSync`
- `status`
- `createdAt`
- `updatedAt`

Valid `edition` values:

- `PERSONAL`
- `ENTERPRISE`

Valid `source` values:

- `MOBILE`
- `DESKTOP`
- `WEB`
- `HARDWARE`
- `CLI`
- `UPLOAD`

Valid `status` values:

- `RECORDING`
- `PROCESSING`
- `READY`
- `FAILED`
- `ARCHIVED`

### TranscriptSegment

Must include:

- `id`
- `sessionId`
- `speakerId`
- `speakerLabel`
- `startMs`
- `endMs`
- `language`
- `textRaw`
- `textNormalized`
- `textTranslated`
- `translationTargetLanguage`
- `confidence`
- `model`
- `isUserMarked`
- `embeddingId`

### MemoryNode

Must include:

- `id`
- `workspaceId`
- `ownerUserId`
- `sourceSessionId`
- `type`
- `title`
- `body`
- `language`
- `importance`
- `visibility`
- `tags`
- `metadata`
- `createdAt`
- `updatedAt`

Valid `type` values must include:

- `SESSION`
- `SUMMARY`
- `DECISION`
- `ACTION_ITEM`
- `PROMISE`
- `PERSON`
- `PROJECT`
- `CUSTOMER`
- `TOPIC`
- `TERM`
- `TRANSLATION_NOTE`

### Device

Must support simulated hardware first.

Valid device types must include:

- `SIMULATED_RECORDER`
- `MOBILE`
- `DESKTOP`
- `ROOM_RECORDER`
- `CUSTOM_HARDWARE`

Valid device event types must include:

- `RECORD_BUTTON_PRESSED`
- `RECORD_BUTTON_RELEASED`
- `AUDIO_CHUNK_READY`
- `BATTERY_LOW`
- `DEVICE_ONLINE`
- `DEVICE_OFFLINE`

## 7. API Requirements

Implement these endpoints through the TypeScript API gateway and Python backend where appropriate.

### Capture API

- `POST /v1/capture/sessions`
- `GET /v1/capture/sessions/:id`
- `PATCH /v1/capture/sessions/:id`
- `POST /v1/capture/sessions/:id/transcript-segments`
- `GET /v1/capture/sessions/:id/transcript-segments`
- `POST /v1/capture/sessions/:id/process`
- `GET /v1/capture/sessions/:id/summary`

### Memory API

- `GET /v1/memory/search?q=&limit=`
- `GET /v1/memory/recent?days=&limit=`
- `GET /v1/memory/nodes/:id`
- `GET /v1/memory/action-items?status=`

### Device API

- `POST /v1/devices/pairing-codes`
- `POST /v1/devices/pair`
- `GET /v1/devices`
- `GET /v1/devices/:id`
- `POST /v1/devices/:id/events`
- `POST /v1/devices/:id/tools`

### Token API

- `GET /v1/tokens/balance`
- `GET /v1/tokens/ledger`

## 8. MCP Requirements

Create an MCP server module that exposes pure functions first, then wraps them with the MCP runtime.

Minimum tools:

- `vox.search_memory`
- `vox.get_session`
- `vox.get_recent_context`
- `vox.create_capture_note`
- `vox.list_devices`
- `vox.get_token_balance`
- `vox.get_action_items`

Tool outputs must be structured dictionaries or JSON-compatible objects.

Every tool must:

- Accept bounded input.
- Respect workspace/user scope.
- Return IDs and summaries.
- Avoid unlimited transcript dumps.

## 9. CLI Requirements

Add commands using the existing CLI style.

Minimum commands:

```bash
vox memory search "Japan launch"
vox memory recent --days 7
vox capture demo-meeting
vox device pairing-code
vox device simulate-record
vox serve-mcp
vox tokens balance
```

If the actual CLI binary is not named `vox`, implement the commands under the existing entrypoint and document the exact invocation in `docs/mobile/README.md`.

## 10. Mobile Shell Requirements

The mobile shell does not need production audio capture in the first pass.

It must have three primary tabs:

1. `Capture`
2. `Memory`
3. `Agents`

### Capture Tab

Must show:

- Large microphone action.
- Mode selector:
  - Meeting
  - Translate
  - Interview
  - Idea
- Language selector:
  - Auto
  - Chinese
  - Japanese
  - English
- Start demo session button.
- Simulated hardware pairing entry.

### Memory Tab

Must show:

- Search input.
- Recent sessions.
- Action items.
- Memory nodes grouped by type.

### Agents Tab

Must show:

- Query input.
- Suggested prompts.
- MCP status.
- Recent context preview.

Keep the UI simple and functional. Do not make a marketing landing page.

## 11. Mock ASR Requirements

Implement a deterministic mock ASR adapter before real ASR.

It must produce a sample meeting with:

- Chinese text.
- Japanese text.
- English text.
- At least two speakers.
- Timestamped transcript segments.
- One decision.
- Three action items.
- Formal meeting minutes in Chinese, Japanese, and English.

The mock should be deterministic so tests can assert exact fields.

## 12. Killer Workflow Demo

Build one command or test path that proves the whole loop:

```text
create capture session
add mock transcript segments
process into summaries and action items
create memory nodes
search memory
query through MCP-compatible function
display in mobile shell via API mock or real local API
```

Minimum expected output:

- One `CaptureSession`.
- At least six `TranscriptSegment` records.
- One summary memory node.
- One decision memory node.
- Three action item memory nodes.
- Search result for "Japan launch".
- Search result for "follow up".
- Token balance response.

## 13. Development Method

Use test-driven development for each backend and contract step.

For each task:

1. Write failing test.
2. Run the test and confirm it fails for the expected reason.
3. Implement the smallest passing code.
4. Run the focused test.
5. Run relevant broader tests.
6. Commit only related files if the user asked for commits.

Do not rewrite unrelated files.

Do not revert user changes.

The repository may already be dirty. Preserve unrelated modifications.

## 14. Suggested Execution Order

Follow this order:

1. Read all mandatory context files.
2. Inspect current git status.
3. Implement shared contracts.
4. Implement TypeScript API route tests.
5. Implement TypeScript API routes.
6. Implement Python voice memory persistence.
7. Implement mock ASR and killer workflow seed.
8. Implement simulated device pairing and record event.
9. Implement MCP pure functions and server wrapper.
10. Implement CLI commands.
11. Implement mobile shell.
12. Document how to run everything.
13. Run verification.

## 15. Verification Commands

Use the commands that match the installed project state.

Start with:

```bash
npm --prefix packages/contracts test
npm --prefix services/api-ts test
python -m pytest tests/test_voice_memory_contract_flow.py -q
python -m pytest tests/test_mcp_voxagent_server.py -q
```

If the repo uses `.venv`, prefer:

```bash
.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q
.venv/bin/python -m pytest tests/test_mcp_voxagent_server.py -q
```

If a command fails because the package has no test script, inspect `package.json` and use the closest existing test command. Document the replacement command in the final response.

## 16. Acceptance Criteria

The first development pass is complete when all of these are true:

1. New contracts parse valid Personal and Enterprise examples.
2. Invalid enum values are rejected by contract tests.
3. API route tests pass for capture, memory, devices, and tokens.
4. Python test can create a mock meeting and memory nodes.
5. Simulated device QR pairing flow works in tests.
6. Simulated record button event can create or link a capture session.
7. MCP pure functions return structured memory/session/device/token data.
8. CLI can run the demo meeting workflow.
9. Mobile shell has Capture, Memory, and Agents screens.
10. Mobile shell can show seeded or API-provided demo data.
11. Documentation explains how to run the local demo.

## 17. Final Response Requirements

When finished, report:

1. Files changed.
2. What works.
3. What is mocked.
4. What remains for real ASR and private deployment.
5. Exact commands run.
6. Test results.
7. Any command that could not run and why.

Do not claim the iOS app is production-ready unless it can actually run in a simulator or device.

Do not claim enterprise private deployment is complete unless there is a runnable local deployment path with documented storage, model, and network policy.

## 18. Development Guardrails

Keep the first pass narrow.

Good first pass:

- Contracts exist.
- APIs exist.
- Tests prove core flows.
- Mock meeting works.
- MCP can query memory.
- Mobile shell displays the flow.

Bad first pass:

- Large unrelated refactors.
- UI-only demo with no contracts.
- Real ASR integration before mock workflow.
- Smart ring feature work.
- Two separate codebases for Personal and Enterprise.
- Agent tools that dump unlimited raw transcript text.
- Enterprise claims without permission/audit architecture.

## 19. Product Language To Preserve

Use this positioning:

> VOXAGENT captures conversations and turns them into private, searchable, agent-readable memory.

Personal edition:

> VOXAGENT Personal helps you communicate with the world and remember what matters.

Enterprise edition:

> VOXAGENT Enterprise turns company conversations into private, permissioned, agent-readable organizational memory.

Core product category:

> Voice memory OS for humans, teams, and agents.

## 20. Recommended First Prompt For The Coding Agent

Use this exact prompt when starting implementation:

```text
Read CLAUDE.md and CLAUDE_BUILD_INSTRUCTIONS.md first.

Then read:
- docs/product/2026-07-04-voxagent-personal-enterprise-master-brief.md
- docs/product/2026-07-04-voxagent-mobile-prd.md
- docs/decisions/ADR-001-voice-memory-contracts-and-device-protocol.md
- docs/superpowers/plans/2026-07-04-voxagent-mobile-mcp-hardware-plan.md

Implement the first development pass only:
- shared contracts
- TS API routes
- Python voice memory and mock ASR
- simulated hardware QR pairing
- MCP tools
- CLI commands
- mobile shell with Capture / Memory / Agents
- killer workflow demo

Do not implement smart ring controls.
Do not implement full enterprise admin.
Do not implement real ASR before the mock ASR workflow is passing.
Do not split Personal and Enterprise into separate backends.

Work task-by-task from docs/superpowers/plans/2026-07-04-voxagent-mobile-mcp-hardware-plan.md.
Use tests first.
Preserve unrelated local changes.
Report exact commands and results.
```


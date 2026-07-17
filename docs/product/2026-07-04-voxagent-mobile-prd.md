# VOXAGENT Mobile Companion PRD

Date: 2026-07-04
Status: Frozen for implementation planning
Source strategy: `docs/strategy/2026-07-04-voxagent-global-mobile-hardware-agent-design.zh.md`

## Product Goal

Build the first shippable VOXAGENT Mobile Companion: a mobile capture and memory surface that turns real-world speech into structured memory, exposes that memory to agents through CLI/MCP/API, and proves the hardware protocol with a simulated device before custom hardware exists.

## Positioning

VOXAGENT is not a transcription app. It is a voice memory layer for humans, teams, and AI agents.

The product promise:

> Record what happened, understand what matters, and let your agents use that context.

## MVP Scope

The MVP includes four product surfaces:

1. Shared contracts for capture sessions, transcript segments, memory nodes, device events, device tools, and token ledger entries.
2. Backend APIs for capture, memory search, simulated devices, pairing, and token balance.
3. MCP/CLI bridge so agents can search recent memory and inspect sessions.
4. Mobile MVP shell with Capture, Memory, and Agents tabs.

The MVP intentionally excludes:

- Real custom hardware manufacturing.
- Full enterprise admin console.
- Full private/on-prem installer.
- Production-grade realtime diarization on mobile.
- App Store submission polish.

## Primary Personas

### Prosumer Agent User

Uses Claude/Codex/Cursor and wants their agents to access voice context from meetings, calls, and ideas.

Needs:

- Quick voice capture.
- Searchable memory.
- Agent-readable MCP/CLI access.
- Clear privacy boundaries.

### Founder / Operator

Uses meetings and calls as the source of decisions, tasks, promises, and follow-ups.

Needs:

- Formal meeting summary.
- Action items with owners.
- Recent context for agents.
- Token usage visibility.

### Enterprise Pilot Admin

Tests VOXAGENT for a team before hardware rollout.

Needs:

- Workspace-ready data model.
- Device pairing protocol.
- Audit-friendly event model.
- Future path to private deployment.

## Core User Flows

### Flow 1: Record Meeting to Agent-Readable Memory

1. User opens Mobile Companion.
2. User taps Capture.
3. User selects `meeting` template and starts recording.
4. App creates a `CaptureSession`.
5. Audio is stored locally and uploaded when available.
6. Backend produces transcript segments, summary, and action items.
7. Memory nodes are created for decisions, tasks, people, and promises.
8. User searches the memory from mobile or CLI.
9. Agent queries the same memory through MCP.

Success criteria:

- A capture session has an ID, status, mode, source, and privacy level.
- Transcript segments preserve time ranges and speaker IDs.
- Memory search returns the session and extracted nodes.
- MCP can retrieve the same session.

### Flow 2: Simulated Hardware Pairing

1. User opens Profile or Capture device picker.
2. User taps Pair Device.
3. Backend creates a short pairing code and QR payload.
4. Simulated device claims the code.
5. Device appears as connected.
6. User triggers simulated `record_button_pressed`.
7. Backend receives a signed-like device event and starts a capture session.

Success criteria:

- Pairing code expires.
- Device status includes battery and firmware.
- Device events are persisted.
- Agent/tool layer can invoke `device.vibrate`.

### Flow 3: Agent Uses Recent Context

1. User records or imports a session.
2. User opens Agents tab.
3. User chooses an agent and asks it to use recent memory.
4. App sends a task request with selected memory IDs.
5. Agent receives context through VOXAGENT memory tools.

Success criteria:

- Recent context endpoint returns bounded, permission-filtered memory.
- Task request references memory IDs rather than copying unbounded transcript text.

## Functional Requirements

### Contracts

Shared contracts must be exported from `packages/contracts` and consumed by API tests.

Required schemas:

- `captureSessionSchema`
- `transcriptSegmentSchema`
- `memoryNodeSchema`
- `deviceSchema`
- `deviceEventSchema`
- `deviceToolInvocationSchema`
- `tokenLedgerEntrySchema`
- `mcpSearchMemoryResultSchema`

### Capture API

Endpoints:

- `POST /v1/capture/sessions`
- `GET /v1/capture/sessions/:id`
- `PATCH /v1/capture/sessions/:id`
- `POST /v1/capture/sessions/:id/transcript-segments`
- `GET /v1/capture/sessions/:id/transcript-segments`

### Memory API

Endpoints:

- `GET /v1/memory/search?q=&limit=`
- `GET /v1/memory/recent?days=&limit=`
- `GET /v1/memory/nodes/:id`

### Device API

Endpoints:

- `POST /v1/devices/pairing-codes`
- `POST /v1/devices/pair`
- `GET /v1/devices`
- `POST /v1/devices/:id/events`
- `POST /v1/devices/:id/tools`

### Token API

Endpoints:

- `GET /v1/tokens/balance`
- `GET /v1/tokens/ledger`

### MCP Bridge

Minimum tools:

- `vox.search_memory`
- `vox.get_session`
- `vox.get_recent_context`
- `vox.create_capture_note`
- `vox.list_devices`
- `vox.invoke_device_tool`
- `vox.get_token_balance`

## Non-Functional Requirements

### Privacy

- Capture sessions must carry `privacyLevel`.
- Device events must carry source device ID.
- Agent context requests must reference memory IDs and filters.

### Reliability

- Local capture may be represented before audio upload completes.
- Session status must support `RECORDING`, `PROCESSING`, `READY`, `FAILED`, `ARCHIVED`.
- Device pairing codes must expire.

### Interface Stability

- Use additive schema evolution.
- Use camelCase in new TypeScript contracts.
- Keep legacy snake_case contracts untouched for existing desktop history APIs.

### Testability

- Each contract has parse tests.
- Each API route has a client-backed route test.
- MCP tools are tested against a fake VOXAGENT API client.

## Success Metrics

MVP is successful when:

1. A test capture session can be created, populated with transcript segments, summarized into memory nodes, and searched.
2. MCP tools can return the same memory and session data.
3. Simulated device pairing and `record_button_pressed` event can create or reference a capture session.
4. Mobile shell can display Capture, Memory, and Agents tabs against seeded/mock data.

## Implementation Sequence

1. Shared contracts.
2. Backend route tests and routes.
3. SQLite/Python store extensions or TS-side in-memory MVP adapter where Python backend is not ready.
4. MCP server and CLI command.
5. Simulated device API.
6. Mobile shell.
7. Killer workflow: meeting capture -> multilingual formal minutes -> action items -> agent query.


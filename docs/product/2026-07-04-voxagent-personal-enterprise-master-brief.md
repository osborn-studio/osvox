# VOXAGENT Personal + Enterprise Master Brief

Date: 2026-07-04
Audience: Claude Fable 5 / product-design agents / implementation agents
Status: Product direction brief for new product generation
Related documents:

- `docs/product/2026-07-04-voxagent-mobile-prd.md`
- `docs/decisions/ADR-001-voice-memory-contracts-and-device-protocol.md`
- `docs/superpowers/plans/2026-07-04-voxagent-mobile-mcp-hardware-plan.md`
- `docs/strategy/2026-07-04-voxagent-global-mobile-hardware-agent-design.zh.md`

## 1. Executive Summary

VOXAGENT should evolve from a macOS voice/agent product into a cross-platform voice memory operating system.

The product should have two commercial editions built on one shared technical core:

1. **VOXAGENT Personal**
   - For individuals who need multilingual communication, personal voice capture, searchable memory, and AI-agent assistance.
   - It borrows the useful parts of otohibi: realtime translation, face-to-face conversation, remote QR conversation, mobile-first personal experience, and lightweight language learning.
   - It borrows the useful parts of Plaud/FOREVO: one-tap recording, meeting summaries, local ASR path, memory search, device pairing, and hardware/token monetization.

2. **VOXAGENT Enterprise**
   - For companies that want local/private deployment, meeting intelligence, searchable organizational memory, permission-controlled AI agents, and hardware-based capture.
   - It should be sold as private deployment + hardware + token/model package + seats + support.
   - The enterprise edition is the more strategically important version because it creates higher contract value, deeper retention, and defensible deployment complexity.

The shared product thesis:

> VOXAGENT turns spoken context into trusted, searchable, agent-readable memory for individuals and organizations.

The product should not be positioned as only a transcription app, translation app, meeting bot, or hardware recorder. It should become the memory layer between real-world speech and AI agents.

## 2. Strategic Positioning

### 2.1 What VOXAGENT Is

VOXAGENT is a voice memory and agent context system.

It captures real-world speech from mobile, desktop, web, CLI, and hardware; turns it into structured transcripts, summaries, action items, decisions, entities, and memory nodes; then exposes that memory to humans and AI agents through apps, APIs, CLI, and MCP.

### 2.2 What VOXAGENT Is Not

VOXAGENT is not only:

- A Plaud clone.
- A meeting minutes app.
- A realtime translation app.
- A hardware gadget companion.
- A chatbot wrapper.
- A generic note app.

These are entry points. The durable product is the memory system.

### 2.3 Product Slogan Candidates

Use one of these as the product-level direction:

- "Your voice memory layer for humans and agents."
- "Turn every conversation into usable memory."
- "Capture the room. Remember the work. Brief your agents."
- "The voice memory OS for individuals and teams."

Recommended slogan:

> The voice memory OS for humans, teams, and agents.

## 3. Source Products To Learn From

### 3.1 Plaud

Useful lessons:

- The hardware object creates trust and habit.
- One-tap capture is stronger than asking users to open an app and configure a session.
- People pay when recording becomes tied to high-value workflows: meetings, sales calls, interviews, doctors, legal consultations, lectures.
- The real value is not transcript length. The value is clean summaries, decisions, tasks, and retrievable context.
- Enterprise buyers care about data boundary, admin control, retention, and deployment model.

What VOXAGENT should improve:

- Plaud is recorder-first. VOXAGENT should be agent-memory-first.
- Plaud summaries are mostly human-readable. VOXAGENT memory must also be machine-readable by agents.
- Plaud hardware is a capture surface. VOXAGENT hardware should be one surface among mobile, desktop, web, CLI, and API.

### 3.2 otohibi

Useful lessons:

- A mobile app can be extremely simple if it is organized around concrete daily modes.
- "Listen", "Speak", and "Learn" are strong personal user mental models.
- Face-to-face translation and remote QR pairing are valuable personal scenarios.
- Large empty space, clear mode switching, and one big action button make the mobile experience approachable.
- Personal translation is naturally global and consumer-friendly.

What VOXAGENT should improve:

- otohibi is translation-first. VOXAGENT Personal should be memory-first with translation as a killer mode.
- The app should save useful memories from translated conversations, not only translate in the moment.
- The learning layer should be generated from the user's actual conversations.

### 3.3 FOREVO

Useful lessons:

- Offline local ASR is strategically important.
- A model pack with ASR, VAD, speaker recognition, and diarization increases trust.
- Device pairing, QR binding, hardware events, and API endpoints are a useful blueprint.
- Local inference reduces cost and supports private deployment.
- Hardware command/event patterns can become agent tools.

What VOXAGENT should improve:

- Do not prioritize smart ring control, vibration, or health-data gimmicks.
- Use hardware only for capture, consent, identity, physical presence, and enterprise deployment.
- Keep the internal device protocol typed JSON, not prompt-string macros.
- Focus on local deployment, model control, and enterprise audit.

## 4. Product Lines

## 4.1 VOXAGENT Personal

### Target Users

- People who talk with foreigners.
- Cross-border founders, operators, creators, consultants, students, and travelers.
- People using AI agents who want personal voice context available to their tools.
- People who record meetings, interviews, ideas, classes, voice memos, and language-learning conversations.

### Core Promise

> VOXAGENT Personal helps you communicate across languages and remember every important conversation.

### Core Modes

1. **Capture**
   - One-tap voice recording.
   - Meeting, interview, lecture, idea, phone-call note, and field-note templates.
   - Local-first capture with later sync.
   - Auto summary and action items.

2. **Translate**
   - Listen mode: translate audio from TV, radio, classroom, live speech, or another device.
   - Speak mode: face-to-face two-person translation.
   - Remote mode: QR paired conversation between two phones.
   - Supported initial language focus: Chinese, English, Japanese.

3. **Memory**
   - Timeline of captured sessions.
   - Search by people, topic, decision, task, location, language, date.
   - Auto-generated memory nodes: decisions, tasks, promises, people, projects, concepts.

4. **Agents**
   - Ask personal agent questions like:
     - "What did I promise John last week?"
     - "Summarize all meetings about the Japan launch."
     - "Draft a follow-up email based on yesterday's call."
     - "What Japanese phrases did I not understand today?"
   - MCP/CLI support for external agents.

5. **Learn**
   - Personalized language learning from real conversations.
   - Vocabulary cards from phrases the user heard or spoke.
   - Cultural explanation and phrase alternatives.
   - Not the first MVP priority, but useful after translation works.

### Personal Edition Surfaces

- iOS app.
- Android APK.
- Web app.
- Desktop/macOS companion.
- CLI.
- MCP server for Claude/Codex/Cursor-style agents.

### Personal Monetization

Recommended pricing structure:

- Free:
  - Limited minutes/month.
  - Basic transcription.
  - Basic search.

- Pro subscription:
  - More capture minutes.
  - Realtime translation.
  - Advanced summaries.
  - Agent memory access.
  - Cross-device sync.

- Token packs:
  - Heavy summarization.
  - Long translations.
  - Premium models.

- Optional hardware:
  - Personal recorder device.
  - Hardware margin + token usage.

## 4.2 VOXAGENT Enterprise

### Target Customers

- Consulting firms.
- Sales organizations.
- Legal teams.
- Healthcare/medical research teams.
- Manufacturing and field-service organizations.
- Cross-border teams.
- AI-forward companies that need organizational memory for agents.
- Companies that cannot send meeting audio to public cloud systems.

### Core Promise

> VOXAGENT Enterprise turns company conversations into private, permissioned, agent-readable organizational memory.

### Enterprise Jobs To Be Done

1. "We need every important meeting to become structured decisions and tasks."
2. "We need our agents to know what happened in the company without manually uploading notes."
3. "We need local/private deployment because our audio and transcripts are sensitive."
4. "We need role-based access, audit logs, retention controls, and admin visibility."
5. "We want hardware capture devices for meeting rooms, field teams, and executives."

### Enterprise Core Capabilities

1. **Private Capture**
   - Meeting room capture.
   - Mobile capture.
   - Desktop capture.
   - Hardware capture.
   - Upload/import.

2. **Local Processing**
   - Local ASR mock first.
   - Sherpa-ONNX/SenseVoice model package next.
   - VAD, diarization, speaker identity, language detection.
   - Optional cloud model fallback by policy.

3. **Organizational Memory**
   - Workspace memory graph.
   - Project memory.
   - Meeting memory.
   - Decision memory.
   - Action item memory.
   - Customer/account memory.
   - People and team memory.

4. **Agent Access**
   - MCP server.
   - CLI.
   - Internal API.
   - Permission-filtered context retrieval.
   - Agent-safe summaries instead of raw unbounded transcript dumps.

5. **Admin + Governance**
   - Workspace management.
   - Users, groups, roles.
   - Data retention.
   - Audit logs.
   - Consent policy.
   - Export controls.
   - Model routing policy.

6. **Hardware Fleet**
   - Device pairing.
   - QR enrollment.
   - Device assignment to user/team/room.
   - Battery/firmware/status.
   - Hardware-origin capture events.
   - Per-device billing.

### Enterprise Surfaces

- Web admin console.
- Web meeting/memory console.
- iOS app.
- Android APK.
- Desktop/macOS app.
- CLI.
- MCP server.
- Local deployment server.
- Optional hardware dashboard.

### Enterprise Monetization

Recommended pricing components:

- Deployment fee:
  - One-time setup fee for private/local deployment.

- Annual platform subscription:
  - Based on company size or workspace count.

- Seats:
  - Admin seats.
  - Knowledge worker seats.
  - Agent/tool seats.

- Hardware:
  - Per device sale price.
  - Optional maintenance/support fee.

- Token/model usage:
  - Token recharge.
  - Local inference package license.
  - Premium cloud model usage if enabled.

- Support:
  - Standard support.
  - Enterprise support.
  - On-prem support SLA.

## 5. One Shared Technical Core

The two versions must not become two separate products internally.

They should share:

- CaptureSession contract.
- TranscriptSegment contract.
- MemoryNode contract.
- MemoryEdge contract.
- AgentQuery contract.
- Device contract.
- DevicePairing contract.
- TokenLedger contract.
- MCP tools.
- Search APIs.
- Summarization pipeline.
- Local ASR abstraction.
- Permission filtering system.

They should differ by:

- Feature flags.
- Deployment mode.
- Billing model.
- UI navigation.
- Admin capabilities.
- Data policy.
- Default workflows.

## 6. Edition Matrix

| Capability | Personal | Enterprise |
|---|---:|---:|
| iOS app | Yes | Yes |
| Android APK | Yes | Yes |
| Web app | Yes | Yes |
| CLI | Yes | Yes |
| MCP server | Yes | Yes |
| One-tap capture | Yes | Yes |
| Realtime translation | Yes | Optional |
| Face-to-face translation | Yes | Optional |
| QR remote translation | Yes | Optional |
| Meeting minutes | Yes | Yes |
| Action items | Yes | Yes |
| Personal memory | Yes | No |
| Workspace memory | No | Yes |
| Team permissions | Limited | Yes |
| Audit logs | No | Yes |
| Local/private deployment | No | Yes |
| Hardware pairing | Optional | Yes |
| Device fleet management | No | Yes |
| Token recharge | Yes | Yes |
| Admin console | No | Yes |
| Data retention policy | Basic | Advanced |
| SSO/SAML/OIDC | No | Yes |
| API access | Limited | Yes |

## 7. MVP Strategy

Build the first MVP around one killer workflow that proves the whole system:

> Record meeting -> transcribe Chinese/Japanese/English -> generate formal minutes -> extract action items -> create memory nodes -> query through Agent/MCP/CLI.

This workflow works for both Personal and Enterprise.

Personal framing:

> "I recorded a conversation with a foreign partner. VOXAGENT translated it, summarized it, remembered it, and helped me follow up."

Enterprise framing:

> "Our meeting became private organizational memory. Agents can now answer questions and draft follow-ups using the approved meeting context."

## 8. MVP Scope

### 8.1 In Scope

1. Shared contracts:
   - CaptureSession.
   - TranscriptSegment.
   - MemoryNode.
   - MemoryEdge.
   - Device.
   - DevicePairing.
   - TokenLedger.

2. Backend APIs:
   - Capture sessions.
   - Transcript segments.
   - Memory search.
   - Recent memory.
   - Device pairing.
   - Simulated hardware events.
   - Token balance.

3. Mobile shell:
   - Capture tab.
   - Memory tab.
   - Agents tab.
   - Personal/Enterprise switch in config or onboarding.

4. Web shell:
   - Session list.
   - Memory search.
   - Meeting detail.
   - Agent query panel.

5. CLI:
   - Start/inspect local server.
   - Search memory.
   - Get recent context.
   - Pair simulated device.
   - Run killer workflow demo.

6. MCP:
   - Search memory.
   - Get session.
   - Get recent context.
   - Create capture note.
   - List devices.
   - Get token balance.

7. Local ASR:
   - Phase 1: mock ASR adapter.
   - Phase 2: sherpa-onnx model package adapter.

8. Hardware:
   - Simulated hardware API.
   - QR pairing.
   - Record button event.
   - Device status.
   - No smart-ring-specific controls.

### 8.2 Out Of Scope For First MVP

- Smart ring health controls.
- Ring vibration workflows except maybe a generic typed `device.notify` placeholder for future hardware.
- Full App Store polish.
- Full Android Play Store packaging.
- Production SSO.
- Full enterprise admin console.
- Multi-tenant billing UI.
- Final hardware manufacturing.
- Legal-grade compliance certifications.
- Real-time low-latency simultaneous interpretation with production SLA.

## 9. Product Information Architecture

## 9.1 Personal App Navigation

Recommended tabs:

1. **Capture**
   - Big recording button.
   - Mode selector: Meeting, Translate, Idea, Interview, Lecture.
   - Language selector: Auto, Chinese, English, Japanese.
   - Device selector if hardware exists.

2. **Memory**
   - Search bar.
   - Recent sessions.
   - Auto categories: Decisions, Tasks, People, Projects, Languages.
   - Session detail with transcript, summary, action items.

3. **Agents**
   - Personal agent chat.
   - Suggested prompts.
   - Connected agent tools.
   - MCP status.

4. **Profile**
   - Plan/token balance.
   - Language settings.
   - Data/privacy.
   - Devices.

Optional later tab:

5. **Learn**
   - Conversation-derived vocabulary.
   - Phrase review.
   - Cultural notes.

## 9.2 Enterprise Web Navigation

Recommended sections:

1. **Dashboard**
   - Recent meetings.
   - Open action items.
   - Active devices.
   - Token usage.

2. **Capture**
   - Live sessions.
   - Upload/import.
   - Room devices.

3. **Memory**
   - Search.
   - Projects.
   - Customers/accounts.
   - Decisions.
   - Action items.

4. **Agents**
   - Agent access.
   - MCP/API tools.
   - Context policies.

5. **Devices**
   - Fleet list.
   - Pairing.
   - Assignment.
   - Firmware/status.

6. **Admin**
   - Users/groups.
   - Roles.
   - Retention.
   - Audit logs.
   - Model routing.
   - Billing/tokens.

## 10. Core Data Contracts

Use these as conceptual contracts. Implementation should map them into `packages/contracts` Zod schemas and backend models.

### 10.1 CaptureSession

```ts
type CaptureSession = {
  id: string;
  workspaceId: string | null;
  ownerUserId: string;
  edition: "PERSONAL" | "ENTERPRISE";
  source: "MOBILE" | "DESKTOP" | "WEB" | "HARDWARE" | "CLI" | "UPLOAD";
  mode:
    | "MEETING"
    | "TRANSLATION"
    | "FACE_TO_FACE"
    | "REMOTE_QR"
    | "INTERVIEW"
    | "LECTURE"
    | "IDEA"
    | "FIELD_NOTE"
    | "AGENT_COMMAND";
  title: string | null;
  startedAt: string;
  endedAt: string | null;
  languageHints: string[];
  detectedLanguages: string[];
  privacyLevel: "PERSONAL" | "TEAM" | "RESTRICTED" | "REGULATED";
  consentState: "UNKNOWN" | "REQUESTED" | "GRANTED" | "DENIED";
  deviceIds: string[];
  localOnlyUntilSync: boolean;
  status: "RECORDING" | "PROCESSING" | "READY" | "FAILED" | "ARCHIVED";
  createdAt: string;
  updatedAt: string;
};
```

### 10.2 TranscriptSegment

```ts
type TranscriptSegment = {
  id: string;
  sessionId: string;
  speakerId: string | null;
  speakerLabel: string | null;
  startMs: number;
  endMs: number;
  language: string | null;
  textRaw: string;
  textNormalized: string | null;
  textTranslated: string | null;
  translationTargetLanguage: string | null;
  confidence: number | null;
  model: string;
  isUserMarked: boolean;
  embeddingId: string | null;
};
```

### 10.3 MemoryNode

```ts
type MemoryNode = {
  id: string;
  workspaceId: string | null;
  ownerUserId: string | null;
  sourceSessionId: string | null;
  type:
    | "SESSION"
    | "SUMMARY"
    | "DECISION"
    | "ACTION_ITEM"
    | "PROMISE"
    | "PERSON"
    | "PROJECT"
    | "CUSTOMER"
    | "TOPIC"
    | "TERM"
    | "TRANSLATION_NOTE";
  title: string;
  body: string;
  language: string | null;
  importance: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  visibility: "PRIVATE" | "WORKSPACE" | "RESTRICTED";
  tags: string[];
  metadata: Record<string, unknown>;
  createdAt: string;
  updatedAt: string;
};
```

### 10.4 MemoryEdge

```ts
type MemoryEdge = {
  id: string;
  fromNodeId: string;
  toNodeId: string;
  relation:
    | "MENTIONS"
    | "DECIDES"
    | "ASSIGNS"
    | "RELATES_TO"
    | "FOLLOWS_UP"
    | "TRANSLATES_TO"
    | "BELONGS_TO_PROJECT"
    | "BELONGS_TO_CUSTOMER";
  confidence: number | null;
  createdAt: string;
};
```

### 10.5 Device

```ts
type Device = {
  id: string;
  ownerUserId: string | null;
  workspaceId: string | null;
  assignedRoomId: string | null;
  name: string;
  type: "SIMULATED_RECORDER" | "MOBILE" | "DESKTOP" | "ROOM_RECORDER" | "CUSTOM_HARDWARE";
  status: "UNPAIRED" | "PAIRED" | "ONLINE" | "OFFLINE" | "REVOKED";
  batteryPercent: number | null;
  firmwareVersion: string | null;
  lastSeenAt: string | null;
  createdAt: string;
};
```

### 10.6 DevicePairing

```ts
type DevicePairing = {
  id: string;
  code: string;
  qrPayload: string;
  workspaceId: string | null;
  ownerUserId: string;
  expiresAt: string;
  claimedAt: string | null;
  status: "PENDING" | "CLAIMED" | "EXPIRED" | "CANCELLED";
};
```

### 10.7 DeviceEvent

```ts
type DeviceEvent = {
  id: string;
  deviceId: string;
  sessionId: string | null;
  type:
    | "RECORD_BUTTON_PRESSED"
    | "RECORD_BUTTON_RELEASED"
    | "AUDIO_CHUNK_READY"
    | "BATTERY_LOW"
    | "DEVICE_ONLINE"
    | "DEVICE_OFFLINE";
  payload: Record<string, unknown>;
  signature: string | null;
  occurredAt: string;
  receivedAt: string;
};
```

### 10.8 TokenLedgerEntry

```ts
type TokenLedgerEntry = {
  id: string;
  scopeType: "USER" | "WORKSPACE";
  scopeId: string;
  amount: number;
  currency: "TOKENS" | "MINUTES" | "CREDITS";
  reason:
    | "PURCHASE"
    | "ASR"
    | "TRANSLATION"
    | "SUMMARY"
    | "AGENT_QUERY"
    | "ADMIN_ADJUSTMENT"
    | "REFUND";
  relatedSessionId: string | null;
  createdAt: string;
};
```

## 11. API Surface

### 11.1 Capture API

- `POST /v1/capture/sessions`
- `GET /v1/capture/sessions/:id`
- `PATCH /v1/capture/sessions/:id`
- `POST /v1/capture/sessions/:id/audio`
- `POST /v1/capture/sessions/:id/transcript-segments`
- `GET /v1/capture/sessions/:id/transcript-segments`
- `POST /v1/capture/sessions/:id/process`
- `GET /v1/capture/sessions/:id/summary`

### 11.2 Memory API

- `GET /v1/memory/search?q=&limit=&workspaceId=`
- `GET /v1/memory/recent?days=&limit=`
- `GET /v1/memory/nodes/:id`
- `POST /v1/memory/nodes`
- `POST /v1/memory/edges`
- `GET /v1/memory/action-items?status=`

### 11.3 Agent API

- `POST /v1/agents/query`
- `GET /v1/agents/context/recent`
- `POST /v1/agents/context/resolve`
- `GET /v1/agents/tools`

### 11.4 Device API

- `POST /v1/devices/pairing-codes`
- `POST /v1/devices/pair`
- `GET /v1/devices`
- `GET /v1/devices/:id`
- `POST /v1/devices/:id/events`
- `POST /v1/devices/:id/tools`
- `PATCH /v1/devices/:id/assignment`

### 11.5 Token API

- `GET /v1/tokens/balance`
- `GET /v1/tokens/ledger`
- `POST /v1/tokens/estimate`

### 11.6 Enterprise Admin API

Second phase:

- `GET /v1/admin/users`
- `GET /v1/admin/audit-events`
- `GET /v1/admin/model-policy`
- `PATCH /v1/admin/model-policy`
- `GET /v1/admin/retention-policy`
- `PATCH /v1/admin/retention-policy`

## 12. MCP Tools

MCP is strategically important because VOXAGENT should become useful to other agents.

Minimum MCP tools:

1. `vox.search_memory`
   - Input: query, limit, workspace scope.
   - Output: bounded memory results with node IDs and summaries.

2. `vox.get_session`
   - Input: session ID.
   - Output: session metadata, summary, transcript references.

3. `vox.get_recent_context`
   - Input: days, limit, filters.
   - Output: recent memory nodes available to the requesting agent.

4. `vox.create_capture_note`
   - Input: title, body, tags, source.
   - Output: created memory node.

5. `vox.list_devices`
   - Input: optional workspace/user scope.
   - Output: devices and statuses.

6. `vox.get_token_balance`
   - Input: user/workspace scope.
   - Output: balance and recent usage.

7. `vox.get_action_items`
   - Input: status, owner, session ID.
   - Output: structured action items.

Do not expose unlimited raw transcripts by default. Agents should receive compact, permission-filtered, citation-friendly context.

## 13. Local ASR Strategy

### Phase 1: Mock ASR

Purpose:

- Unblock UI, APIs, memory generation, MCP, and workflow tests.
- Do not wait for model packaging.

Mock behavior:

- Accept an audio placeholder or sample file.
- Generate deterministic transcript segments.
- Include Chinese, Japanese, and English sample text.
- Include speaker IDs and timestamps.

### Phase 2: Sherpa-ONNX Adapter

Purpose:

- Add real local ASR path.
- Support private deployment and offline mode.

Expected model capabilities:

- ASR.
- VAD.
- Language detection.
- Optional speaker recognition/diarization.

Implementation principle:

- Keep ASR behind an adapter interface.
- Do not bind business logic directly to Sherpa-ONNX.
- Allow later replacement with cloud ASR, Apple Speech, Whisper, SenseVoice, or enterprise custom model.

Suggested interface:

```ts
type AsrAdapter = {
  name: string;
  transcribe(input: {
    sessionId: string;
    audioPath: string;
    languageHints: string[];
  }): Promise<TranscriptSegment[]>;
};
```

## 14. Killer Workflow Specification

### Workflow Name

Multilingual Meeting Memory

### User Story

As a user, I want to record a Chinese/Japanese/English meeting and receive formal meeting minutes, action items, and agent-queryable memory, so I can follow up without manually rewriting notes.

### Flow

1. User opens Capture.
2. User selects Meeting mode.
3. User starts recording.
4. App creates `CaptureSession`.
5. Mock ASR or local ASR generates transcript segments.
6. System detects languages and speakers.
7. System generates:
   - Formal Chinese minutes.
   - Formal English minutes.
   - Formal Japanese minutes.
   - Action items.
   - Decisions.
   - Follow-up draft.
8. System creates MemoryNodes and MemoryEdges.
9. User opens Agents tab or CLI.
10. User asks:
    - "What were the decisions from this meeting?"
    - "What action items belong to me?"
    - "Draft a follow-up email in Japanese."
    - "What changed compared with last week's meeting?"

### Output Format

Each meeting should produce:

- Executive summary.
- Attendees/speakers if known.
- Topics discussed.
- Decisions.
- Action items with owner and due date if known.
- Risks/blockers.
- Follow-up email draft.
- Multilingual versions:
  - Chinese.
  - English.
  - Japanese.

### Acceptance Criteria

- A single demo command or UI flow can create a complete sample meeting.
- Memory search returns the meeting by topic and action item.
- MCP can answer at least three questions about the meeting.
- Mobile app can display the session and summary.
- CLI can search and print the same memory.

## 15. Personal Edition UX Direction

The Personal app should feel simple, calm, and direct.

Design principles:

- One large primary action per screen.
- Minimal onboarding.
- Clear privacy cues.
- Fast language switching.
- Memory should feel useful, not archival.
- Translation should produce saved context when appropriate.

Initial screens:

1. Home/Capture
   - Big mic button.
   - Mode chips.
   - Language chips.
   - Recent session shortcut.

2. Translate
   - Listen mode.
   - Face-to-face mode.
   - Remote QR mode.
   - Save conversation toggle.

3. Memory
   - Search.
   - Recent.
   - Action items.
   - People/projects/topics.

4. Agents
   - Ask about my memory.
   - Suggested prompts.
   - MCP connection status.

5. Profile
   - Token balance.
   - Devices.
   - Language settings.
   - Privacy.

## 16. Enterprise Edition UX Direction

The Enterprise product should feel operational, trustworthy, and admin-ready.

Design principles:

- Dense but readable information.
- Clear workspace and permission boundaries.
- Auditability over decoration.
- Search and filtering are central.
- Device fleet management should feel boring and reliable.

Initial web screens:

1. Workspace Dashboard
   - Recent meetings.
   - Open action items.
   - Token usage.
   - Active devices.

2. Meeting Memory
   - Search.
   - Filters.
   - Session details.
   - Transcript/summary/action item tabs.

3. Agent Context
   - Recent context.
   - MCP tools.
   - Agent query testing.
   - Permission preview.

4. Devices
   - Pair device.
   - Device list.
   - Room/user assignment.
   - Event history.

5. Admin
   - Users.
   - Roles.
   - Retention.
   - Audit.
   - Model policy.

## 17. Deployment Models

### Personal Cloud

- Hosted service.
- User account.
- Cloud sync.
- Optional local model on device later.
- Token billing.

### Enterprise Cloud

- Hosted dedicated workspace.
- Stronger admin controls.
- Workspace billing.
- Optional cloud model routing.

### Enterprise Private Deployment

- Customer-controlled deployment.
- Local object storage for audio.
- Local database.
- Local vector store.
- Local ASR model package.
- Optional outbound model access disabled by policy.
- CLI/admin tools for installation and upgrades.

Private deployment is strategically important and should be designed early even if MVP uses local dev mode.

## 18. Security And Privacy Requirements

### Personal

- Clear recording consent UX.
- Local-only capture option.
- Delete session.
- Export data.
- Token usage transparency.

### Enterprise

- Workspace isolation.
- Role-based access control.
- Audit events for:
  - Recording creation.
  - Transcript access.
  - Memory search.
  - Agent context retrieval.
  - Device pairing.
  - Export.
- Retention policy.
- Model routing policy.
- Optional private deployment.
- Avoid returning raw full transcripts to agents unless explicitly allowed.

## 19. Hardware Direction

Hardware should be treated as a capture and trust layer, not as the product itself.

### Hardware MVP

Start with a simulated device:

- QR pairing.
- Device appears in device list.
- Record button event starts or references a capture session.
- Battery/status fields are visible.
- Device events are logged.

### Real Hardware Later

Possible hardware types:

- Personal clip recorder.
- Meeting-room recorder.
- Executive recorder.
- Field recorder.

Do not prioritize:

- Smart ring controls.
- Health data.
- Vibration choreography.
- Wearable novelty interactions.

### Hardware Business Logic

Hardware enables:

- Enterprise device sales.
- Fleet management.
- Room/user assignment.
- Per-device billing.
- Offline capture.
- Physical trust signal.

## 20. Commercial Packaging

### Personal Packages

1. Free
   - Limited minutes.
   - Basic memory.
   - Basic summaries.

2. Pro
   - More minutes.
   - Realtime translation.
   - Advanced memory.
   - Agent/MCP access.

3. Personal Hardware Bundle
   - Hardware device.
   - Included token pack.
   - Optional Pro trial.

### Enterprise Packages

1. Team Cloud
   - Small teams.
   - Hosted workspace.
   - Web/mobile/CLI.

2. Enterprise Cloud
   - Larger organizations.
   - Admin, audit, device management.
   - API/MCP.

3. Private Deployment
   - Local deployment.
   - Local ASR/model package.
   - Support/SLA.
   - Hardware fleet.

4. Hardware Fleet Add-On
   - Per-device pricing.
   - Device management.
   - Support/maintenance.

## 21. Roadmap

Execution note (2026-07-17): Phase 3–5 now have dependency order, accountable
owner functions, acceptance evidence, migration/security requirements, and
phase exit gates in
[VOXAGENT Phase 3–5 execution roadmap](2026-07-17-phase3-5-execution-roadmap.md).

### Phase 0: Contracts And Architecture

- Freeze Personal/Enterprise product split.
- Implement shared contracts.
- Define CaptureSession and MemoryNode.
- Define MCP surface.
- Define simulated device API.

### Phase 1: Killer Workflow MVP

- Mobile shell: Capture / Memory / Agents.
- Web shell: session list, memory search, agent query.
- CLI: memory search and workflow demo.
- Mock ASR.
- Meeting summary and action items.
- MCP tools.
- Simulated hardware QR pairing.

### Phase 2: Local ASR And Private Deployment Foundation

- Sherpa-ONNX adapter.
- Local model package loader.
- Local file/object storage.
- Local vector index.
- Private deployment config.
- Enterprise workspace mode.

### Phase 3: Translation And Personal Growth

- Realtime translation.
- Face-to-face mode.
- Remote QR conversation.
- Language learning memory.
- Personal subscription/paywall.

### Phase 4: Enterprise Hardening

- Admin console.
- RBAC.
- Audit logs.
- Retention policies.
- Token billing.
- Device fleet.
- Deployment installer.

### Phase 5: Hardware Productization

- Real device SDK.
- Firmware protocol.
- Manufacturing partner.
- Enterprise room device.
- Personal recorder.

## 22. Claude Fable 5 Execution Instructions

Claude Fable 5 should treat this document as the master product brief and generate a new product direction from it.

### Required Output From Claude Fable 5

Ask Claude Fable 5 to produce:

1. Product architecture for Personal and Enterprise.
2. Detailed PRD for Personal.
3. Detailed PRD for Enterprise.
4. Shared technical architecture.
5. Mobile app information architecture.
6. Web app information architecture.
7. CLI/MCP specification.
8. Data model and API proposal.
9. MVP execution plan.
10. UI copy and workflow examples.

### Hard Requirements

Claude Fable 5 must preserve these decisions:

- Two editions: Personal and Enterprise.
- One shared technical core.
- Personal emphasizes translation + personal memory + individual agents.
- Enterprise emphasizes private deployment + organizational memory + admin/governance + hardware fleet.
- Web, iOS, Android APK, and CLI must exist for both editions.
- MCP/agent interoperability is a first-class feature.
- Smart ring control is not a priority.
- Hardware is for capture, pairing, identity, trust, and monetization.
- First killer workflow is multilingual meeting memory.
- Local ASR starts with mock and then moves to sherpa-onnx.

### Recommended Prompt To Claude Fable 5

```text
You are designing the next generation of VOXAGENT.

Read the attached master brief carefully. Build a complete product and technical design for two editions:

1. VOXAGENT Personal
2. VOXAGENT Enterprise

Both editions must share one technical core, but they must have different positioning, workflows, packaging, and UI priorities.

The product must exist across web, iOS, Android APK, and CLI. It must expose MCP tools so other AI agents can query voice memory. It must support hardware pairing and simulated hardware first, but do not focus on smart ring controls. The enterprise version must prioritize private/local deployment, organizational memory, permissions, audit, and hardware/token monetization. The personal version must prioritize multilingual communication, realtime/face-to-face/QR translation, personal voice memory, and personal agent workflows.

Produce:

- A product strategy.
- Separate PRDs for Personal and Enterprise.
- A shared architecture.
- Data contracts.
- API design.
- MCP tool design.
- Mobile app IA.
- Web app IA.
- CLI design.
- MVP roadmap.
- Engineering implementation plan.
- Acceptance criteria.

The first killer workflow is:

Record meeting -> Chinese/Japanese/English transcript -> formal minutes in Chinese/Japanese/English -> action items -> memory nodes -> agent can query via MCP/CLI/mobile.
```

## 23. Success Definition

The direction is successful if the product can be explained in one sentence:

> VOXAGENT captures conversations and turns them into private, searchable, agent-readable memory.

The MVP is successful if a user can:

1. Record or simulate a meeting.
2. Receive multilingual formal meeting minutes.
3. See action items.
4. Search the memory.
5. Ask an agent about the meeting through MCP or CLI.

The enterprise product is successful if a buyer can believe:

> This can become our company's private memory system for meetings, decisions, and agents.

The personal product is successful if a user can believe:

> This helps me communicate with the world and remember what matters.

# VOXAGENT Mobile Companion + MCP + Hardware Simulator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first contract-first VOXAGENT Mobile Companion backend foundation, MCP bridge, hardware simulator, and mobile shell for capture-to-agent memory.

**Architecture:** Add new camelCase shared contracts without changing legacy snake_case history contracts. Implement TS API routes against the existing backend-client abstraction first, then add Python persistence endpoints, MCP tools, simulated device flow, and a mobile shell that consumes the same contracts.

**Tech Stack:** Zod + TypeScript contracts, Fastify API gateway, Python/FastAPI or existing Python backend store, SQLite, MCP server, CLI, React Native/Expo mobile shell.

---

## File Structure

Create:

- `packages/contracts/src/capture.ts` - capture session and transcript segment schemas.
- `packages/contracts/src/memory-node.ts` - memory node, memory edge, and search result schemas.
- `packages/contracts/src/device.ts` - device, pairing, device event, and device tool invocation schemas.
- `packages/contracts/src/token-ledger.ts` - token balance and token ledger schemas.
- `services/api-ts/src/routes/capture.ts` - Fastify capture route proxy and validation.
- `services/api-ts/src/routes/memory.ts` - Fastify memory route proxy and validation.
- `services/api-ts/src/routes/devices.ts` - Fastify device route proxy and validation.
- `services/api-ts/src/routes/tokens.ts` - Fastify token route proxy and validation.
- `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` - contract and route coverage for the new TS API surface.
- `engine/voice_memory.py` - Python data models/helpers for capture sessions and memory nodes.
- `engine/device_simulator.py` - in-memory/small SQLite device simulator support.
- `tests/test_voice_memory_contract_flow.py` - Python capture-to-memory flow tests.
- `mcp/voxagent_server.py` - MCP tool server wrapper around VOXAGENT API. (IMPLEMENTATION NOTE: shipped as `voxagent_mcp/voxagent_server.py` — a local `mcp/` package would shadow the `mcp` SDK import; see `voxagent_mcp/__init__.py`.)
- `tests/test_mcp_voxagent_server.py` - MCP tool behavior tests with a fake API client.
- `mobile/voxagent-companion/` - Expo app shell with Capture, Memory, and Agents tabs.
- `docs/mobile/README.md` - mobile development notes.

Modify:

- `packages/contracts/src/index.ts` - export new contract modules.
- `services/api-ts/src/app.ts` - register new routes.
- `services/api-ts/src/lib/backend-client.ts` - ensure methods support JSON `POST` and `PATCH` for new routes.
- `engine/server.py` - register Python endpoints for capture, memory, devices, tokens if using engine server for persistence.
- `cli.py` or `engine/cli.py` - add `vox serve-mcp`, `vox memory search`, and `vox device pair` commands according to the existing CLI entrypoint.

## Task 1: Shared Capture Contracts

**Files:**

- Create: `packages/contracts/src/capture.ts`
- Modify: `packages/contracts/src/index.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Write the failing contract tests**

Add tests that parse a valid capture session and reject an invalid status:

```ts
import { describe, expect, it } from "vitest";
import {
  captureSessionSchema,
  transcriptSegmentSchema
} from "@voxlog/contracts";

describe("VOXAGENT mobile contracts", () => {
  it("parses a capture session", () => {
    const parsed = captureSessionSchema.parse({
      id: "cap_123",
      workspaceId: "ws_123",
      ownerUserId: "user_123",
      source: "MOBILE",
      mode: "MEETING",
      startedAt: "2026-07-04T08:00:00+09:00",
      endedAt: null,
      languageHints: ["zh", "ja", "en"],
      privacyLevel: "PERSONAL",
      consentState: "UNKNOWN",
      deviceIds: ["dev_123"],
      localOnlyUntilSync: true,
      status: "RECORDING"
    });

    expect(parsed.id).toBe("cap_123");
    expect(parsed.status).toBe("RECORDING");
  });

  it("rejects unknown capture session status", () => {
    expect(() =>
      captureSessionSchema.parse({
        id: "cap_123",
        workspaceId: "ws_123",
        ownerUserId: "user_123",
        source: "MOBILE",
        mode: "MEETING",
        startedAt: "2026-07-04T08:00:00+09:00",
        endedAt: null,
        languageHints: [],
        privacyLevel: "PERSONAL",
        consentState: "UNKNOWN",
        deviceIds: [],
        localOnlyUntilSync: false,
        status: "DONE"
      })
    ).toThrow();
  });

  it("parses a transcript segment", () => {
    const parsed = transcriptSegmentSchema.parse({
      id: "seg_123",
      sessionId: "cap_123",
      speakerId: "speaker_1",
      startMs: 0,
      endMs: 2400,
      textRaw: "hello",
      textNormalized: "Hello.",
      textTranslated: "你好。",
      confidence: 0.92,
      model: "mock-asr",
      isUserMarked: false,
      embeddingId: null
    });

    expect(parsed.endMs).toBe(2400);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: FAIL because `captureSessionSchema` and `transcriptSegmentSchema` are not exported.

- [ ] **Step 3: Add capture contracts**

Create `packages/contracts/src/capture.ts`:

```ts
import { z } from "zod";

export const captureSourceSchema = z.enum([
  "MOBILE",
  "DESKTOP",
  "HARDWARE",
  "UPLOAD",
  "PHONE",
  "MEETING",
  "CLI"
]);

export const captureModeSchema = z.enum([
  "MEETING",
  "INTERVIEW",
  "TRANSLATION",
  "FIELD_NOTE",
  "AGENT_COMMAND",
  "LEARNING",
  "LIFE_LOG"
]);

export const privacyLevelSchema = z.enum([
  "PERSONAL",
  "TEAM",
  "RESTRICTED",
  "REGULATED"
]);

export const consentStateSchema = z.enum([
  "UNKNOWN",
  "REQUESTED",
  "GRANTED",
  "DENIED"
]);

export const captureStatusSchema = z.enum([
  "RECORDING",
  "PROCESSING",
  "READY",
  "FAILED",
  "ARCHIVED"
]);

export const captureSessionSchema = z.object({
  id: z.string().min(1),
  workspaceId: z.string().min(1),
  ownerUserId: z.string().min(1),
  source: captureSourceSchema,
  mode: captureModeSchema,
  startedAt: z.string().min(1),
  endedAt: z.string().nullable(),
  languageHints: z.array(z.string().min(1)),
  privacyLevel: privacyLevelSchema,
  consentState: consentStateSchema,
  deviceIds: z.array(z.string().min(1)),
  localOnlyUntilSync: z.boolean(),
  status: captureStatusSchema
});

export const transcriptSegmentSchema = z.object({
  id: z.string().min(1),
  sessionId: z.string().min(1),
  speakerId: z.string().min(1),
  startMs: z.number().int().nonnegative(),
  endMs: z.number().int().nonnegative(),
  textRaw: z.string(),
  textNormalized: z.string(),
  textTranslated: z.string().nullable(),
  confidence: z.number().min(0).max(1),
  model: z.string().min(1),
  isUserMarked: z.boolean(),
  embeddingId: z.string().nullable()
}).refine((segment) => segment.endMs >= segment.startMs, {
  message: "endMs must be greater than or equal to startMs",
  path: ["endMs"]
});

export const captureSessionListSchema = z.array(captureSessionSchema);
export const transcriptSegmentListSchema = z.array(transcriptSegmentSchema);

export type CaptureSession = z.infer<typeof captureSessionSchema>;
export type TranscriptSegment = z.infer<typeof transcriptSegmentSchema>;
```

Modify `packages/contracts/src/index.ts`:

```ts
export * from "./capture.js";
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: PASS for the capture contract tests.

- [ ] **Step 5: Commit**

```bash
git add packages/contracts/src/capture.ts packages/contracts/src/index.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add capture session contracts"
```

## Task 2: Memory Node Contracts

**Files:**

- Create: `packages/contracts/src/memory-node.ts`
- Modify: `packages/contracts/src/index.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Add failing tests for memory nodes**

Append:

```ts
import {
  memoryNodeSchema,
  memorySearchResponseSchema
} from "@voxlog/contracts";

it("parses a memory node", () => {
  const parsed = memoryNodeSchema.parse({
    id: "mem_123",
    workspaceId: "ws_123",
    sourceSessionId: "cap_123",
    type: "DECISION",
    title: "Launch mobile MVP",
    body: "The team decided to build Capture, Memory, and Agents first.",
    tags: ["mobile", "mvp"],
    confidence: 0.88,
    createdAt: "2026-07-04T08:30:00+09:00",
    updatedAt: "2026-07-04T08:30:00+09:00"
  });

  expect(parsed.type).toBe("DECISION");
});

it("parses memory search response", () => {
  const parsed = memorySearchResponseSchema.parse({
    query: "mobile MVP",
    results: [
      {
        node: {
          id: "mem_123",
          workspaceId: "ws_123",
          sourceSessionId: "cap_123",
          type: "DECISION",
          title: "Launch mobile MVP",
          body: "Build Capture, Memory, and Agents first.",
          tags: ["mobile"],
          confidence: 0.9,
          createdAt: "2026-07-04T08:30:00+09:00",
          updatedAt: "2026-07-04T08:30:00+09:00"
        },
        score: 0.77,
        highlights: ["Build Capture, Memory, and Agents first."]
      }
    ]
  });

  expect(parsed.results).toHaveLength(1);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: FAIL because memory node contracts are not exported.

- [ ] **Step 3: Add memory contracts**

Create `packages/contracts/src/memory-node.ts`:

```ts
import { z } from "zod";

export const memoryNodeTypeSchema = z.enum([
  "PERSON",
  "ORGANIZATION",
  "PROJECT",
  "DECISION",
  "PROMISE",
  "TASK",
  "FACT",
  "PREFERENCE",
  "VOCABULARY",
  "QUOTE",
  "RISK",
  "DOCUMENT",
  "DEVICE_EVENT"
]);

export const memoryNodeSchema = z.object({
  id: z.string().min(1),
  workspaceId: z.string().min(1),
  sourceSessionId: z.string().nullable(),
  type: memoryNodeTypeSchema,
  title: z.string().min(1),
  body: z.string(),
  tags: z.array(z.string().min(1)),
  confidence: z.number().min(0).max(1),
  createdAt: z.string().min(1),
  updatedAt: z.string().min(1)
});

export const memorySearchResultSchema = z.object({
  node: memoryNodeSchema,
  score: z.number().min(0),
  highlights: z.array(z.string())
});

export const memorySearchResponseSchema = z.object({
  query: z.string(),
  results: z.array(memorySearchResultSchema)
});

export const memoryNodeListSchema = z.array(memoryNodeSchema);

export type MemoryNode = z.infer<typeof memoryNodeSchema>;
export type MemorySearchResponse = z.infer<typeof memorySearchResponseSchema>;
```

Modify `packages/contracts/src/index.ts`:

```ts
export * from "./memory-node.js";
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/contracts/src/memory-node.ts packages/contracts/src/index.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add memory node contracts"
```

## Task 3: Device and Token Contracts

**Files:**

- Create: `packages/contracts/src/device.ts`
- Create: `packages/contracts/src/token-ledger.ts`
- Modify: `packages/contracts/src/index.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Add failing tests**

Append:

```ts
import {
  deviceSchema,
  deviceEventSchema,
  deviceToolInvocationSchema,
  tokenBalanceSchema
} from "@voxlog/contracts";

it("parses device contracts", () => {
  expect(deviceSchema.parse({
    id: "dev_123",
    workspaceId: "ws_123",
    ownerUserId: "user_123",
    kind: "SIMULATOR",
    displayName: "Simulated VOXPIN",
    status: "CONNECTED",
    batteryPercent: 84,
    firmwareVersion: "0.1.0",
    pairedAt: "2026-07-04T08:00:00+09:00",
    lastSeenAt: "2026-07-04T08:20:00+09:00"
  }).kind).toBe("SIMULATOR");

  expect(deviceEventSchema.parse({
    id: "evt_123",
    deviceId: "dev_123",
    type: "RECORD_BUTTON_PRESSED",
    occurredAt: "2026-07-04T08:20:00+09:00",
    payload: { batteryPercent: 84 },
    signature: null
  }).type).toBe("RECORD_BUTTON_PRESSED");

  expect(deviceToolInvocationSchema.parse({
    id: "tool_123",
    deviceId: "dev_123",
    tool: "DEVICE_VIBRATE",
    args: { seconds: 1 },
    requestedAt: "2026-07-04T08:21:00+09:00",
    status: "REQUESTED"
  }).tool).toBe("DEVICE_VIBRATE");
});

it("parses token balance", () => {
  const parsed = tokenBalanceSchema.parse({
    scopeId: "user_123",
    scopeType: "USER",
    balance: 12000,
    currency: "TOKENS",
    updatedAt: "2026-07-04T08:00:00+09:00"
  });

  expect(parsed.balance).toBe(12000);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: FAIL because device/token contracts are not exported.

- [ ] **Step 3: Add device contracts**

Create `packages/contracts/src/device.ts`:

```ts
import { z } from "zod";

export const deviceKindSchema = z.enum([
  "SIMULATOR",
  "VOXPIN",
  "VOXNOTE",
  "RING",
  "WATCH",
  "PHONE_WIDGET"
]);

export const deviceStatusSchema = z.enum([
  "PAIRING",
  "CONNECTED",
  "DISCONNECTED",
  "LOW_BATTERY",
  "LOCKED",
  "WIPED"
]);

export const deviceSchema = z.object({
  id: z.string().min(1),
  workspaceId: z.string().min(1),
  ownerUserId: z.string().min(1),
  kind: deviceKindSchema,
  displayName: z.string().min(1),
  status: deviceStatusSchema,
  batteryPercent: z.number().int().min(0).max(100).nullable(),
  firmwareVersion: z.string().nullable(),
  pairedAt: z.string().nullable(),
  lastSeenAt: z.string().nullable()
});

export const pairingCodeSchema = z.object({
  code: z.string().min(6),
  qrPayload: z.string().min(1),
  expiresAt: z.string().min(1)
});

export const deviceEventTypeSchema = z.enum([
  "RECORD_BUTTON_PRESSED",
  "RECORD_BUTTON_RELEASED",
  "MARKER_BUTTON_PRESSED",
  "BATTERY_REPORTED",
  "AUDIO_UPLOAD_READY",
  "DEVICE_CONNECTED",
  "DEVICE_DISCONNECTED"
]);

export const deviceEventSchema = z.object({
  id: z.string().min(1),
  deviceId: z.string().min(1),
  type: deviceEventTypeSchema,
  occurredAt: z.string().min(1),
  payload: z.record(z.string(), z.unknown()),
  signature: z.string().nullable()
});

export const deviceToolSchema = z.enum([
  "DEVICE_VIBRATE",
  "DEVICE_STATUS",
  "DEVICE_LOCK",
  "DEVICE_WIPE"
]);

export const deviceToolStatusSchema = z.enum([
  "REQUESTED",
  "SENT",
  "ACKNOWLEDGED",
  "FAILED"
]);

export const deviceToolInvocationSchema = z.object({
  id: z.string().min(1),
  deviceId: z.string().min(1),
  tool: deviceToolSchema,
  args: z.record(z.string(), z.unknown()),
  requestedAt: z.string().min(1),
  status: deviceToolStatusSchema
});

export const deviceListSchema = z.array(deviceSchema);

export type Device = z.infer<typeof deviceSchema>;
export type DeviceEvent = z.infer<typeof deviceEventSchema>;
export type DeviceToolInvocation = z.infer<typeof deviceToolInvocationSchema>;
```

- [ ] **Step 4: Add token contracts**

Create `packages/contracts/src/token-ledger.ts`:

```ts
import { z } from "zod";

export const tokenScopeTypeSchema = z.enum(["USER", "WORKSPACE"]);
export const tokenSpendTypeSchema = z.enum([
  "ASR",
  "TRANSLATION",
  "SUMMARY",
  "AGENT_REASONING",
  "EXPORT",
  "MANUAL_ADJUSTMENT"
]);

export const tokenBalanceSchema = z.object({
  scopeId: z.string().min(1),
  scopeType: tokenScopeTypeSchema,
  balance: z.number().int(),
  currency: z.literal("TOKENS"),
  updatedAt: z.string().min(1)
});

export const tokenLedgerEntrySchema = z.object({
  id: z.string().min(1),
  scopeId: z.string().min(1),
  scopeType: tokenScopeTypeSchema,
  sessionId: z.string().nullable(),
  spendType: tokenSpendTypeSchema,
  delta: z.number().int(),
  balanceAfter: z.number().int(),
  description: z.string(),
  createdAt: z.string().min(1)
});

export const tokenLedgerEntryListSchema = z.array(tokenLedgerEntrySchema);

export type TokenBalance = z.infer<typeof tokenBalanceSchema>;
export type TokenLedgerEntry = z.infer<typeof tokenLedgerEntrySchema>;
```

Modify `packages/contracts/src/index.ts`:

```ts
export * from "./device.js";
export * from "./token-ledger.js";
```

- [ ] **Step 5: Run test to verify it passes**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add packages/contracts/src/device.ts packages/contracts/src/token-ledger.ts packages/contracts/src/index.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add device and token contracts"
```

## Task 4: TypeScript API Routes for New Contracts

**Files:**

- Create: `services/api-ts/src/routes/capture.ts`
- Create: `services/api-ts/src/routes/memory.ts`
- Create: `services/api-ts/src/routes/devices.ts`
- Create: `services/api-ts/src/routes/tokens.ts`
- Modify: `services/api-ts/src/app.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Add route tests with fake backend client**

Append a Fastify app test:

```ts
import { createApp } from "../app.js";
import type { BackendClient } from "../lib/backend-client.js";

const fakeClient: BackendClient = {
  async getJsonFromPython(path: string) {
    if (path.startsWith("/v1/memory/search")) {
      return { query: "mobile", results: [] };
    }
    if (path === "/v1/devices") {
      return [];
    }
    if (path === "/v1/tokens/balance") {
      return {
        scopeId: "user_123",
        scopeType: "USER",
        balance: 100,
        currency: "TOKENS",
        updatedAt: "2026-07-04T08:00:00+09:00"
      };
    }
    if (path === "/v1/capture/sessions/cap_123") {
      return {
        id: "cap_123",
        workspaceId: "ws_123",
        ownerUserId: "user_123",
        source: "MOBILE",
        mode: "MEETING",
        startedAt: "2026-07-04T08:00:00+09:00",
        endedAt: null,
        languageHints: [],
        privacyLevel: "PERSONAL",
        consentState: "UNKNOWN",
        deviceIds: [],
        localOnlyUntilSync: false,
        status: "READY"
      };
    }
    throw new Error(`unexpected GET ${path}`);
  },
  async postFormToPython() {
    throw new Error("postFormToPython not used in this test");
  },
  async postJsonToPython(path: string, body: unknown) {
    if (path === "/v1/capture/sessions") {
      const request = body as Record<string, unknown>;
      return {
        workspaceId: request.workspaceId,
        ownerUserId: request.ownerUserId,
        source: request.source,
        mode: request.mode,
        languageHints: request.languageHints,
        privacyLevel: request.privacyLevel,
        consentState: request.consentState,
        deviceIds: request.deviceIds,
        localOnlyUntilSync: request.localOnlyUntilSync,
        id: "cap_123",
        startedAt: "2026-07-04T08:00:00+09:00",
        endedAt: null,
        status: "RECORDING"
      };
    }
    throw new Error(`unexpected POST ${path}`);
  },
  async patchJsonToPython() {
    throw new Error("patchJsonToPython not used in this test");
  }
};

it("registers mobile companion routes", async () => {
  const app = await createApp(fakeClient);

  const createResponse = await app.inject({
    method: "POST",
    url: "/v1/capture/sessions",
    payload: {
      workspaceId: "ws_123",
      ownerUserId: "user_123",
      source: "MOBILE",
      mode: "MEETING",
      languageHints: [],
      privacyLevel: "PERSONAL",
      consentState: "UNKNOWN",
      deviceIds: [],
      localOnlyUntilSync: false
    }
  });
  expect(createResponse.statusCode).toBe(200);
  expect(createResponse.json().id).toBe("cap_123");

  const searchResponse = await app.inject("/v1/memory/search?q=mobile");
  expect(searchResponse.statusCode).toBe(200);
  expect(searchResponse.json().results).toEqual([]);

  const devicesResponse = await app.inject("/v1/devices");
  expect(devicesResponse.statusCode).toBe(200);
  expect(devicesResponse.json()).toEqual([]);

  const balanceResponse = await app.inject("/v1/tokens/balance");
  expect(balanceResponse.statusCode).toBe(200);
  expect(balanceResponse.json().balance).toBe(100);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: FAIL because routes and backend client JSON helpers do not exist.

- [ ] **Step 3: Extend backend client interface**

Modify `services/api-ts/src/lib/backend-client.ts` to include:

```ts
postJsonToPython(path: string, body: unknown): Promise<unknown>;
patchJsonToPython(path: string, body: unknown): Promise<unknown>;
```

Implement each method with `fetch`, `content-type: application/json`, and `JSON.stringify(body)`.

- [ ] **Step 4: Add capture routes**

Create `services/api-ts/src/routes/capture.ts` with route handlers that proxy:

```ts
import type { FastifyInstance } from "fastify";
import {
  captureSessionSchema,
  transcriptSegmentListSchema,
  transcriptSegmentSchema
} from "@voxlog/contracts";
import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerCaptureRoutes(app: FastifyInstance, client: BackendClient = pythonBackendClient) {
  app.post("/v1/capture/sessions", async (request) => {
    const json = await client.postJsonToPython("/v1/capture/sessions", request.body);
    return captureSessionSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id", async (request) => {
    const params = request.params as { id: string };
    const json = await client.getJsonFromPython(`/v1/capture/sessions/${encodeURIComponent(params.id)}`);
    return captureSessionSchema.parse(json);
  });

  app.post("/v1/capture/sessions/:id/transcript-segments", async (request) => {
    const params = request.params as { id: string };
    const json = await client.postJsonToPython(
      `/v1/capture/sessions/${encodeURIComponent(params.id)}/transcript-segments`,
      request.body
    );
    return transcriptSegmentSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id/transcript-segments", async (request) => {
    const params = request.params as { id: string };
    const json = await client.getJsonFromPython(
      `/v1/capture/sessions/${encodeURIComponent(params.id)}/transcript-segments`
    );
    return transcriptSegmentListSchema.parse(json);
  });
}
```

- [ ] **Step 5: Add memory, devices, and token routes**

Create corresponding route files that parse responses with:

- `memorySearchResponseSchema`
- `memoryNodeSchema`
- `deviceListSchema`
- `pairingCodeSchema`
- `deviceSchema`
- `deviceEventSchema`
- `deviceToolInvocationSchema`
- `tokenBalanceSchema`
- `tokenLedgerEntryListSchema`

- [ ] **Step 6: Register routes in app**

Modify `services/api-ts/src/app.ts`:

```ts
import { registerCaptureRoutes } from "./routes/capture.js";
import { registerMemoryRoutes } from "./routes/memory.js";
import { registerDeviceRoutes } from "./routes/devices.js";
import { registerTokenRoutes } from "./routes/tokens.js";
```

Register after existing routes:

```ts
await registerCaptureRoutes(app, client);
await registerMemoryRoutes(app, client);
await registerDeviceRoutes(app, client);
await registerTokenRoutes(app, client);
```

- [ ] **Step 7: Run tests**

Run:

```bash
npm --prefix services/api-ts test -- voxagent-mobile-contracts
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add services/api-ts/src/lib/backend-client.ts services/api-ts/src/routes/capture.ts services/api-ts/src/routes/memory.ts services/api-ts/src/routes/devices.ts services/api-ts/src/routes/tokens.ts services/api-ts/src/app.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add mobile companion API routes"
```

## Task 5: Python Capture and Memory Persistence

**Files:**

- Create: `engine/voice_memory.py`
- Modify: `engine/server.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write Python flow tests**

Create tests that:

1. Create a capture session.
2. Add a transcript segment.
3. Add a memory node.
4. Search memory by query.

Use FastAPI `TestClient` against `engine.server.app`.

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_voice_memory_contract_flow.py -q
```

Expected: FAIL because endpoints do not exist.

- [ ] **Step 3: Implement `engine/voice_memory.py`**

Implement an in-memory repository first with deterministic IDs for tests:

```py
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class VoiceMemoryRepository:
    sessions: dict[str, dict[str, Any]] = field(default_factory=dict)
    segments: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    memory_nodes: dict[str, dict[str, Any]] = field(default_factory=dict)

    def create_session(self, payload: dict[str, Any]) -> dict[str, Any]:
        session_id = f"cap_{uuid4().hex[:12]}"
        session = {
            "id": session_id,
            "workspaceId": payload["workspaceId"],
            "ownerUserId": payload["ownerUserId"],
            "source": payload["source"],
            "mode": payload["mode"],
            "startedAt": now_iso(),
            "endedAt": None,
            "languageHints": payload.get("languageHints", []),
            "privacyLevel": payload["privacyLevel"],
            "consentState": payload["consentState"],
            "deviceIds": payload.get("deviceIds", []),
            "localOnlyUntilSync": payload.get("localOnlyUntilSync", False),
            "status": "RECORDING",
        }
        self.sessions[session_id] = session
        self.segments[session_id] = []
        return session

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        return self.sessions.get(session_id)

    def add_segment(self, session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        segment = {"id": f"seg_{uuid4().hex[:12]}", "sessionId": session_id, **payload}
        self.segments.setdefault(session_id, []).append(segment)
        return segment

    def list_segments(self, session_id: str) -> list[dict[str, Any]]:
        return self.segments.get(session_id, [])

    def add_memory_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        node = {
            "id": f"mem_{uuid4().hex[:12]}",
            "createdAt": now_iso(),
            "updatedAt": now_iso(),
            **payload,
        }
        self.memory_nodes[node["id"]] = node
        return node

    def search_memory(self, query: str, limit: int = 20) -> dict[str, Any]:
        q = query.lower()
        matches = []
        for node in self.memory_nodes.values():
            haystack = f"{node['title']} {node['body']}".lower()
            if q in haystack:
                matches.append({"node": node, "score": 1.0, "highlights": [node["body"]]})
        return {"query": query, "results": matches[:limit]}
```

- [ ] **Step 4: Register endpoints in `engine/server.py`**

Instantiate `voice_memory_repo = VoiceMemoryRepository()` near other globals and add endpoints for:

- `POST /v1/capture/sessions`
- `GET /v1/capture/sessions/{session_id}`
- `POST /v1/capture/sessions/{session_id}/transcript-segments`
- `GET /v1/capture/sessions/{session_id}/transcript-segments`
- `POST /v1/memory/nodes`
- `GET /v1/memory/search`

Return 404 when the session or node does not exist.

- [ ] **Step 5: Run Python tests**

Run:

```bash
pytest tests/test_voice_memory_contract_flow.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add engine/voice_memory.py engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add capture memory repository"
```

## Task 6: Simulated Device API

**Files:**

- Create: `engine/device_simulator.py`
- Modify: `engine/server.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Add failing device tests**

Extend Python tests to:

1. Create pairing code.
2. Pair simulator device.
3. List devices.
4. Send `RECORD_BUTTON_PRESSED`.
5. Invoke `DEVICE_VIBRATE`.

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_voice_memory_contract_flow.py -q
```

Expected: FAIL because device endpoints do not exist.

- [ ] **Step 3: Implement simulator repository**

Create `engine/device_simulator.py`:

```py
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class DeviceSimulatorRepository:
    pairing_codes: dict[str, dict[str, Any]] = field(default_factory=dict)
    devices: dict[str, dict[str, Any]] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    tools: list[dict[str, Any]] = field(default_factory=list)

    def create_pairing_code(self) -> dict[str, Any]:
        code = uuid4().hex[:8].upper()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
        pairing = {
            "code": code,
            "qrPayload": f"voxagent://pair?code={code}",
            "expiresAt": expires_at.isoformat(),
        }
        self.pairing_codes[code] = pairing
        return pairing

    def pair(self, code: str, owner_user_id: str, workspace_id: str) -> dict[str, Any]:
        if code not in self.pairing_codes:
            raise KeyError(code)
        device_id = f"dev_{uuid4().hex[:12]}"
        device = {
            "id": device_id,
            "workspaceId": workspace_id,
            "ownerUserId": owner_user_id,
            "kind": "SIMULATOR",
            "displayName": "Simulated VOXPIN",
            "status": "CONNECTED",
            "batteryPercent": 100,
            "firmwareVersion": "0.1.0",
            "pairedAt": now_iso(),
            "lastSeenAt": now_iso(),
        }
        self.devices[device_id] = device
        return device

    def list_devices(self) -> list[dict[str, Any]]:
        return list(self.devices.values())

    def add_event(self, device_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if device_id not in self.devices:
            raise KeyError(device_id)
        event = {
            "id": f"evt_{uuid4().hex[:12]}",
            "deviceId": device_id,
            "signature": None,
            **payload,
        }
        self.events.append(event)
        self.devices[device_id]["lastSeenAt"] = now_iso()
        return event

    def invoke_tool(self, device_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if device_id not in self.devices:
            raise KeyError(device_id)
        invocation = {
            "id": f"tool_{uuid4().hex[:12]}",
            "deviceId": device_id,
            "requestedAt": now_iso(),
            "status": "ACKNOWLEDGED",
            **payload,
        }
        self.tools.append(invocation)
        return invocation
```

- [ ] **Step 4: Register device endpoints**

Add endpoints in `engine/server.py` for:

- `POST /v1/devices/pairing-codes`
- `POST /v1/devices/pair`
- `GET /v1/devices`
- `POST /v1/devices/{device_id}/events`
- `POST /v1/devices/{device_id}/tools`

- [ ] **Step 5: Run tests**

Run:

```bash
pytest tests/test_voice_memory_contract_flow.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add engine/device_simulator.py engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add simulated device protocol"
```

## Task 7: MCP Server

**Files:**

- Create: `mcp/voxagent_server.py`
- Test: `tests/test_mcp_voxagent_server.py`

- [ ] **Step 1: Write failing MCP tests**

Test a fake API client that returns memory search, session, device list, and token balance data. Verify tool functions return structured dictionaries.

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_mcp_voxagent_server.py -q
```

Expected: FAIL because module does not exist.

- [ ] **Step 3: Implement MCP tool module**

Implement pure async functions first:

```py
class VoxAgentApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    async def search_memory(self, query: str, limit: int = 10) -> dict:
        import httpx

        async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
            response = await client.get(
                "/v1/memory/search",
                params={"q": query, "limit": limit},
            )
            response.raise_for_status()
            return response.json()

async def search_memory(client: VoxAgentApiClient, query: str, limit: int = 10) -> dict:
    return await client.search_memory(query=query, limit=limit)
```

Then wrap these functions with the MCP SDK available in the target runtime. Keep pure functions tested separately so MCP SDK availability does not block core behavior.

- [ ] **Step 4: Run tests**

Run:

```bash
pytest tests/test_mcp_voxagent_server.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add mcp/voxagent_server.py tests/test_mcp_voxagent_server.py
git commit -m "feat: add voxagent mcp tools"
```

## Task 8: CLI Commands

**Files:**

- Modify: `cli.py` or `engine/cli.py`
- Test: existing CLI tests plus new test in `tests/test_engine_cli.py`

- [ ] **Step 1: Add CLI tests**

Add tests for:

- `vox memory search "mobile"`
- `vox device pair`
- `vox serve-mcp --help`

- [ ] **Step 2: Run tests**

Run:

```bash
pytest tests/test_engine_cli.py -q
```

Expected: FAIL because commands do not exist.

- [ ] **Step 3: Implement CLI wrappers**

Add commands that call the local VOXAGENT API:

- `memory search`
- `device pair`
- `serve-mcp`

Each command prints JSON by default and a short human-readable summary when `--pretty` is passed.

- [ ] **Step 4: Run tests**

Run:

```bash
pytest tests/test_engine_cli.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cli.py engine/cli.py tests/test_engine_cli.py
git commit -m "feat: add memory and device cli commands"
```

## Task 9: Mobile MVP Shell

**Files:**

- Create: `mobile/voxagent-companion/package.json`
- Create: `mobile/voxagent-companion/app.json`
- Create: `mobile/voxagent-companion/src/App.tsx`
- Create: `mobile/voxagent-companion/src/screens/CaptureScreen.tsx`
- Create: `mobile/voxagent-companion/src/screens/MemoryScreen.tsx`
- Create: `mobile/voxagent-companion/src/screens/AgentsScreen.tsx`
- Create: `mobile/voxagent-companion/src/api/client.ts`
- Create: `docs/mobile/README.md`

- [ ] **Step 1: Scaffold Expo app**

Create a minimal Expo app with TypeScript and three tabs:

- Capture
- Memory
- Agents

- [ ] **Step 2: Implement Capture screen**

Show:

- Record button.
- Template selector with `MEETING`, `INTERVIEW`, `FIELD_NOTE`.
- Device selector with `Phone Mic` and `Simulated VOXPIN`.
- Local/sync status pill.

- [ ] **Step 3: Implement Memory screen**

Show:

- Search input.
- Today/Inbox segmented control.
- Memory cards from seeded mock data.

- [ ] **Step 4: Implement Agents screen**

Show:

- Agent list from mock data.
- Button: "Use recent memory".
- Status area for pending task.

- [ ] **Step 5: Add README**

Document:

```bash
cd mobile/voxagent-companion
npm install
npm run start
```

- [ ] **Step 6: Run mobile typecheck**

Run:

```bash
npm --prefix mobile/voxagent-companion run typecheck
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add mobile/voxagent-companion docs/mobile/README.md
git commit -m "feat: scaffold mobile companion shell"
```

## Task 10: Killer Workflow Seed

**Files:**

- Create: `scripts/seed_mobile_mvp.py`
- Create: `docs/demos/mobile-killer-workflow.md`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Add seed script**

Seed:

- One multilingual meeting capture session.
- Three transcript segments: Chinese, Japanese, English.
- One formal meeting summary memory node.
- Three action item memory nodes.
- One decision memory node.

- [ ] **Step 2: Add demo doc**

Create a demo script:

1. Start API.
2. Run seed script.
3. Search `正式会议纪要`.
4. Ask MCP `vox.search_memory`.
5. Show simulated device event.

- [ ] **Step 3: Run test**

Run:

```bash
pytest tests/test_voice_memory_contract_flow.py -q
```

Expected: PASS with seeded workflow coverage.

- [ ] **Step 4: Commit**

```bash
git add scripts/seed_mobile_mvp.py docs/demos/mobile-killer-workflow.md tests/test_voice_memory_contract_flow.py
git commit -m "feat: seed mobile killer workflow"
```

## Self-Review

Spec coverage:

- PRD frozen: covered by `docs/product/2026-07-04-voxagent-mobile-prd.md`.
- Shared contracts: Tasks 1-3.
- Existing memory/search endpoints plus new memory API: Tasks 4-5.
- MCP server: Task 7.
- Mobile MVP shell: Task 9.
- Simulated hardware API and QR pairing: Task 6.
- Local ASR mock before sherpa-onnx: represented by capture pipeline contracts and deferred model adapter after Task 10; the first implementation uses mock/seeded transcript segments so the UI/API can ship before model integration.
- Killer workflow: Task 10.

No placeholder scan:

- The plan avoids open-decision markers.
- Each code-bearing task includes concrete file paths, commands, and expected outcomes.

Type consistency:

- Contract names use camelCase and are exported from `packages/contracts/src/index.ts`.
- Status enums are UPPER_SNAKE across contracts.
- Existing legacy snake_case contracts remain unchanged.

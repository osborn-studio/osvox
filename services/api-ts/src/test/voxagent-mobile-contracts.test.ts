import assert from "node:assert/strict";
import test from "node:test";

import {
  captureSessionSchema,
  transcriptSegmentSchema,
  memoryNodeSchema,
  memoryEdgeSchema,
  memorySearchResponseSchema,
  deviceSchema,
  devicePairingSchema,
  deviceEventSchema,
  deviceToolInvocationSchema,
  tokenBalanceSchema
} from "@voxlog/contracts";

test("parses a valid capture session", () => {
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

  assert.equal(parsed.id, "cap_123");
  assert.equal(parsed.status, "RECORDING");
});

test("rejects unknown capture session status", () => {
  assert.throws(() => {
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
    });
  });
});

test("parses a transcript segment", () => {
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

  assert.equal(parsed.endMs, 2400);
});

test("parses a memory node", () => {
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

  assert.equal(parsed.type, "DECISION");
});

test("parses memory search response", () => {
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

  assert.equal(parsed.results.length, 1);
});

test("parses a memory edge", () => {
  const parsed = memoryEdgeSchema.parse({
    id: "edge_123",
    fromNodeId: "mem_123",
    toNodeId: "mem_456",
    relation: "RELATES_TO",
    confidence: 0.5,
    createdAt: "2026-07-04T08:30:00+09:00"
  });

  assert.equal(parsed.relation, "RELATES_TO");
});

test("parses device contracts", () => {
  const device = deviceSchema.parse({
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
  });
  assert.equal(device.kind, "SIMULATOR");

  const event = deviceEventSchema.parse({
    id: "evt_123",
    deviceId: "dev_123",
    type: "RECORD_BUTTON_PRESSED",
    occurredAt: "2026-07-04T08:20:00+09:00",
    payload: { batteryPercent: 84 },
    signature: null
  });
  assert.equal(event.type, "RECORD_BUTTON_PRESSED");

  const invocation = deviceToolInvocationSchema.parse({
    id: "tool_123",
    deviceId: "dev_123",
    tool: "DEVICE_VIBRATE",
    args: { seconds: 1 },
    requestedAt: "2026-07-04T08:21:00+09:00",
    status: "REQUESTED"
  });
  assert.equal(invocation.tool, "DEVICE_VIBRATE");
});

test("parses a device pairing", () => {
  const parsed = devicePairingSchema.parse({
    id: "pair_123",
    code: "123456",
    qrPayload: "voxagent://pair/123456",
    workspaceId: "ws_123",
    ownerUserId: "user_123",
    expiresAt: "2026-07-04T09:00:00+09:00",
    claimedAt: null,
    status: "PENDING"
  });

  assert.equal(parsed.status, "PENDING");
});

test("parses token balance", () => {
  const parsed = tokenBalanceSchema.parse({
    scopeId: "user_123",
    scopeType: "USER",
    balance: 12000,
    currency: "TOKENS",
    updatedAt: "2026-07-04T08:00:00+09:00"
  });

  assert.equal(parsed.balance, 12000);
});

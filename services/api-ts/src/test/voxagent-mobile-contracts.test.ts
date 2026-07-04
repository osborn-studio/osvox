import assert from "node:assert/strict";
import test from "node:test";

import { captureSessionSchema, transcriptSegmentSchema } from "@voxlog/contracts";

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

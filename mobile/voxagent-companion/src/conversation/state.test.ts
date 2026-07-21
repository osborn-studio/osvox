import { describe, expect, it } from "vitest";

import {
  conversationReducer,
  initialConversationState,
  parseConversationInvite,
  remainingConversationSeconds,
} from "./state";

const session = {
  schema: "voxagent.conversation.session" as const,
  schemaVersion: 1 as const,
  id: "conv_123",
  mode: "REMOTE_QR" as const,
  status: "ACTIVE" as const,
  hostLanguage: "en",
  guestLanguage: "zh-CN",
  participantCount: 2,
  createdAt: "2026-07-19T12:00:00Z",
  expiresAt: "2026-07-19T13:00:00Z",
  nextSequence: 1,
};

describe("conversation invite parser", () => {
  it("accepts only the opaque v1 fragment contract", () => {
    expect(
      parseConversationInvite(
        "voxagent://conversation/join#v=1&token=invite-token-with-enough-entropy-123"
      )
    ).toBe("invite-token-with-enough-entropy-123");
  });

  it("rejects identity, authority, query, version, and duplicate fields", () => {
    expect(
      parseConversationInvite(
        "voxagent://conversation/join?user=host#v=1&token=invite-token-with-enough-entropy-123"
      )
    ).toBeNull();
    expect(
      parseConversationInvite(
        "voxagent://conversation/join#v=2&token=invite-token-with-enough-entropy-123"
      )
    ).toBeNull();
    expect(
      parseConversationInvite(
        "voxagent://conversation/join#v=1&token=invite-token-with-enough-entropy-123&token=duplicate"
      )
    ).toBeNull();
    expect(parseConversationInvite("https://backend.invalid/admin")).toBeNull();
  });
});

describe("conversation client state", () => {
  it("moves through join, reconnect, replay, and expiry without storing a token", () => {
    const joined = conversationReducer(initialConversationState, {
      type: "JOINED",
      session,
    });
    const reconnecting = conversationReducer(joined, {
      type: "REPLAY_FAILED",
      error: "Network interrupted",
    });
    const replayed = conversationReducer(reconnecting, {
      type: "REPLAYED",
      status: "ACTIVE",
      turns: [],
      nextSequence: 1,
    });
    const expired = conversationReducer(replayed, { type: "EXPIRED" });

    expect(joined.connection).toBe("ACTIVE");
    expect(reconnecting.connection).toBe("RECONNECTING");
    expect(replayed.connection).toBe("ACTIVE");
    expect(expired.connection).toBe("EXPIRED");
    expect(JSON.stringify(expired)).not.toContain("AccessToken");
    expect(JSON.stringify(expired)).not.toContain("invite-token");
  });

  it("computes a clamped visible expiry countdown", () => {
    expect(
      remainingConversationSeconds(
        "2026-07-19T12:00:10Z",
        Date.parse("2026-07-19T12:00:00Z")
      )
    ).toBe(10);
    expect(
      remainingConversationSeconds(
        "2026-07-19T11:59:00Z",
        Date.parse("2026-07-19T12:00:00Z")
      )
    ).toBe(0);
  });

  it("keeps an active session retryable when a host operation fails", () => {
    const active = conversationReducer(initialConversationState, {
      type: "CREATED",
      session,
    });

    const failed = conversationReducer(active, {
      type: "OPERATION_FAILED",
      error: "Could not end the conversation.",
    });

    expect(failed.connection).toBe("ACTIVE");
    expect(failed.session).toBe(session);
    expect(failed.error).toBe("Could not end the conversation.");
  });
});

import { afterEach, describe, expect, it, vi } from "vitest";
import { createClient } from "./client";

afterEach(() => vi.restoreAllMocks());

describe("web console api client", () => {
  it("returns parsed sessions on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(
            JSON.stringify([
              {
                id: "cap_1",
                workspaceId: "ws",
                ownerUserId: "u",
                edition: "PERSONAL",
                source: "MOBILE",
                mode: "MEETING",
                title: "T",
                startedAt: "t",
                endedAt: null,
                languageHints: [],
                detectedLanguages: [],
                privacyLevel: "PERSONAL",
                consentState: "GRANTED",
                deviceIds: [],
                localOnlyUntilSync: false,
                status: "READY",
                createdAt: "t",
                updatedAt: "t"
              }
            ]),
            { status: 200 }
          )
      )
    );
    const client = createClient("http://127.0.0.1:18900");
    const sessions = await client.listSessions();
    expect(sessions[0].id).toBe("cap_1");
  });

  it("falls back to mock data on network failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new Error("refused");
      })
    );
    const client = createClient("http://127.0.0.1:18900");
    const result = await client.searchMemory("anything");
    expect(Array.isArray(result.results)).toBe(true); // mock shape, no throw
  });

  it("aborts a hung request and falls back", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url: string, init?: RequestInit) =>
          new Promise((_resolve, reject) => {
            init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
          })
      )
    );
    const client = createClient("http://127.0.0.1:18900", 20); // 20ms timeout
    const devices = await client.listDevices();
    expect(Array.isArray(devices)).toBe(true); // fell back, didn't hang
  });

  it("askAgent parses a valid agent answer on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async () =>
          new Response(
            JSON.stringify({
              query: "japan launch",
              answer: "Based on 1 memory item...",
              answerer: "mock",
              citations: [{ id: "mem_1", title: "Launch in Japan", type: "DECISION" }],
              contextNodeIds: ["mem_1"]
            }),
            { status: 200 }
          )
      )
    );
    const client = createClient("http://127.0.0.1:18900");
    const result = await client.askAgent("japan launch");
    expect(result.answerer).toBe("mock");
    expect(result.citations[0].id).toBe("mem_1");
  });

  it("askAgent returns the fallback answer on network failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new Error("refused");
      })
    );
    const client = createClient("http://127.0.0.1:18900");
    const result = await client.askAgent("anything");
    expect(result.answerer).toBe("mock");
    expect(result.citations).toEqual([]);
    expect(result.answer).toContain("offline");
  });
});

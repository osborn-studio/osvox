import { afterEach, describe, expect, it, vi } from "vitest";

import { resolveBaseUrl, translateSegments, uploadAudio } from "./client";

// React Native's FormData accepts a { uri, name, type } file descriptor;
// Node/undici's built-in FormData rejects non-Blob values, so we stub a
// permissive one that records what was appended (this is exactly the request
// shape we want to assert). On a real device RN's FormData handles this.
class FakeFormData {
  entries: Array<[string, unknown]> = [];
  append(key: string, value: unknown) {
    this.entries.push([key, value]);
  }
}

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("resolveBaseUrl", () => {
  it("uses an explicit LAN engine URL without a trailing slash", () => {
    expect(resolveBaseUrl("http://192.168.1.23:18900/")).toBe(
      "http://192.168.1.23:18900"
    );
  });

  it("rejects credentials and non-http engine URLs", () => {
    expect(resolveBaseUrl("http://user:secret@192.168.1.23:18900")).toBe(
      "http://127.0.0.1:18900"
    );
    expect(resolveBaseUrl("file:///tmp/engine.sock")).toBe(
      "http://127.0.0.1:18900"
    );
  });
});

describe("uploadAudio", () => {
  function stubFormData() {
    vi.stubGlobal("FormData", FakeFormData);
  }

  it("POSTs multipart form-data to the session audio endpoint and returns a live result", async () => {
    stubFormData();
    const fetchMock = vi.fn(
      async () =>
        new Response(
          JSON.stringify({ sessionId: "cap_1", audioPath: "/x/cap_1.m4a", bytes: 42 }),
          { status: 200 }
        )
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await uploadAudio("cap_1", "file:///tmp/rec.m4a");

    expect(result.ok).toBe(true);
    if (!result.ok) throw new Error("expected a live result");
    expect(result.data.bytes).toBe(42);

    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://127.0.0.1:18900/v1/capture/sessions/cap_1/audio");
    expect(init.method).toBe("POST");
    // no explicit Content-Type — fetch derives the multipart boundary from the body
    expect(init.headers).toBeUndefined();

    const body = init.body as unknown as FakeFormData;
    expect(body).toBeInstanceOf(FakeFormData);
    const [field, file] = body.entries[0] as [string, { uri: string; name: string; type: string }];
    expect(field).toBe("file");
    expect(file.uri).toBe("file:///tmp/rec.m4a");
    expect(file.name).toBe("recording.m4a");
    expect(file.type).toBe("audio/m4a");
  });

  it("honors an explicit file name and mime type and url-encodes the session id", async () => {
    stubFormData();
    const fetchMock = vi.fn(
      async () => new Response(JSON.stringify({ sessionId: "a/b", audioPath: "", bytes: 1 }), { status: 200 })
    );
    vi.stubGlobal("fetch", fetchMock);

    await uploadAudio("a/b", "file:///r.wav", { fileName: "meeting.wav", mimeType: "audio/wav" });

    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://127.0.0.1:18900/v1/capture/sessions/a%2Fb/audio");
    const file = (init.body as unknown as FakeFormData).entries[0][1] as { name: string; type: string };
    expect(file.name).toBe("meeting.wav");
    expect(file.type).toBe("audio/wav");
  });

  it("returns a server-error result (not a fake success) on non-2xx", async () => {
    stubFormData();
    vi.stubGlobal("fetch", vi.fn(async () => new Response("not found", { status: 404 })));

    const result = await uploadAudio("cap_missing", "file:///tmp/rec.m4a");

    expect(result.ok).toBe(false);
    if (result.ok) throw new Error("expected a failure result");
    expect(result.offline).toBe(false);
    expect(result.status).toBe(404);
    expect(result.data.bytes).toBe(0); // typed fallback carried, no fake success
  });

  it("returns an offline result on network failure", async () => {
    stubFormData();
    vi.stubGlobal("fetch", vi.fn(async () => {
      throw new Error("connection refused");
    }));

    const result = await uploadAudio("cap_1", "file:///tmp/rec.m4a");

    expect(result.ok).toBe(false);
    if (result.ok) throw new Error("expected a failure result");
    expect(result.offline).toBe(true);
    expect(result.status).toBeUndefined();
  });
});

describe("translateSegments", () => {
  it("POSTs cited segments with explicit remote consent and returns a final event", async () => {
    const event = {
      schema: "voxagent.translation.event",
      schemaVersion: 1,
      eventId: "translation_event_1",
      translationId: "translation_1",
      type: "translation.final",
      emittedAt: "2026-07-18T12:00:00Z",
      latencyMs: 83,
      payload: {
        sourceLanguage: "ja",
        targetLanguage: "en",
        text: "Tomorrow's meeting is at ten.",
        confidence: 0.94,
        provider: "openai-compatible",
        model: "translation-model",
        sourceSegments: [
          {
            streamId: "speech_1",
            segmentId: "segment-1",
            revision: 1,
            audioStartMs: 0,
            audioEndMs: 800,
          },
        ],
        glossaryHits: [{ sourceText: "会議", targetText: "meeting" }],
      },
    };
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(event), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const result = await translateSegments({
      sourceLanguage: "ja",
      targetLanguage: "en",
      segments: [
        {
          streamId: "speech_1",
          segmentId: "segment-1",
          revision: 1,
        },
      ],
      glossary: [{ sourceText: "会議", targetText: "meeting" }],
      allowRemote: true,
      idempotencyKey: "mobile-translation-1",
    }, "resume-token-with-enough-entropy");

    expect(result.ok).toBe(true);
    if (!result.ok || result.data.type !== "translation.final") {
      throw new Error("expected final translation");
    }
    expect(result.data.payload.sourceSegments[0].segmentId).toBe("segment-1");
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://127.0.0.1:18900/v1/translations");
    expect(JSON.parse(init.body as string).allowRemote).toBe(true);
    expect(JSON.parse(init.body as string).segments[0].text).toBeUndefined();
    expect(new Headers(init.headers).get("X-VoxAgent-Stream-Token")).toBe(
      "resume-token-with-enough-entropy"
    );
  });

  it("returns an explicit failure event when the engine is offline", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => {
      throw new Error("connection refused");
    }));

    const result = await translateSegments({
      sourceLanguage: "en",
      targetLanguage: "ja",
      segments: [
        {
          streamId: "speech_1",
          segmentId: "segment-private",
          revision: 1,
        },
      ],
      glossary: [],
      allowRemote: false,
      idempotencyKey: "mobile-translation-offline",
    }, "resume-token-with-enough-entropy");

    expect(result.ok).toBe(false);
    if (result.ok) throw new Error("expected an offline result");
    expect(result.offline).toBe(true);
    expect(result.data.type).toBe("translation.client.failed");
    expect("text" in result.data.payload).toBe(false);
    expect(JSON.stringify(result.data)).not.toContain("sourceText");
  });
});

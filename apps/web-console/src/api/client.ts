import {
  captureSessionListSchema,
  captureSessionSchema,
  transcriptSegmentListSchema,
  memorySearchResponseSchema,
  memoryNodeListSchema,
  captureSummarySchema,
  tokenBalanceSchema,
  tokenLedgerEntryListSchema,
  agentAnswerSchema,
  agentRecentContextSchema,
  deviceListSchema,
  deviceSchema,
  pairingCodeSchema,
  auditEventListSchema,
  modelPolicySchema,
  retentionPolicySchema,
  type CaptureSession,
  type MemoryNode,
  type Device
} from "@voxlog/contracts";
import { z } from "zod";

const DEFAULT_TIMEOUT_MS = 4000;
const DEFAULT_BASE_URL = "http://127.0.0.1:18900";

/**
 * Result of a write (POST) call. Unlike the read helpers — which silently fall
 * back to typed mock data so read-only views render offline — write callers
 * must be able to tell a real success apart from an offline/error fallback, so
 * a genuine server-side failure (e.g. HTTP 404 for a bad/expired pairing code)
 * is surfaced instead of masquerading as a fake success.
 *
 * - `ok: true`  → the engine returned 2xx and the body parsed; `data` is live.
 * - `ok: false` → `offline: true` means the engine was unreachable (network
 *   error / timeout / unparseable body, no `status`); `offline: false` means
 *   the engine responded with a non-2xx `status`. `data` carries the typed
 *   fallback so callers that want to (e.g. askAgent) can still render it.
 */
export type WriteResult<T> =
  | { ok: true; offline: false; data: T }
  | { ok: false; offline: boolean; status?: number; data: T };

async function safeGet<S extends z.ZodTypeAny>(
  base: string,
  path: string,
  schema: S,
  fallback: () => z.output<S>,
  timeoutMs: number
): Promise<z.output<S>> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${base}${path}`, { signal: controller.signal });
    if (!res.ok) return fallback();
    return schema.parse(await res.json());
  } catch {
    return fallback();
  } finally {
    clearTimeout(timer);
  }
}

async function safePost<S extends z.ZodTypeAny>(
  base: string,
  path: string,
  body: unknown,
  schema: S,
  fallback: () => z.output<S>,
  timeoutMs: number
): Promise<WriteResult<z.output<S>>> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${base}${path}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal
    });
    if (!res.ok) return { ok: false, offline: false, status: res.status, data: fallback() };
    return { ok: true, offline: false, data: schema.parse(await res.json()) };
  } catch {
    return { ok: false, offline: true, data: fallback() };
  } finally {
    clearTimeout(timer);
  }
}

export const MOCK_SESSIONS: CaptureSession[] = [
  {
    id: "cap_mock_japan_launch",
    workspaceId: "ws_mock",
    ownerUserId: "user_mock",
    edition: "PERSONAL",
    source: "MOBILE",
    mode: "MEETING",
    title: "Japan launch planning",
    startedAt: "2026-07-01T09:00:00Z",
    endedAt: "2026-07-01T09:42:00Z",
    languageHints: ["en"],
    detectedLanguages: ["en", "ja"],
    privacyLevel: "PERSONAL",
    consentState: "GRANTED",
    deviceIds: ["device_mock"],
    localOnlyUntilSync: false,
    status: "READY",
    createdAt: "2026-07-01T09:00:00Z",
    updatedAt: "2026-07-01T09:42:00Z"
  }
];

export const MOCK_NODES: MemoryNode[] = [
  {
    id: "node_mock_summary",
    workspaceId: "ws_mock",
    ownerUserId: "user_mock",
    sourceSessionId: "cap_mock_japan_launch",
    type: "SUMMARY",
    title: "Japan launch planning summary",
    body: "Team reviewed timeline for the Japan launch and confirmed the localization vendor.",
    language: "en",
    importance: "MEDIUM",
    visibility: "PRIVATE",
    tags: ["japan-launch"],
    metadata: {},
    confidence: 0.9,
    createdAt: "2026-07-01T09:42:00Z",
    updatedAt: "2026-07-01T09:42:00Z"
  },
  {
    id: "node_mock_decision",
    workspaceId: "ws_mock",
    ownerUserId: "user_mock",
    sourceSessionId: "cap_mock_japan_launch",
    type: "DECISION",
    title: "Use local vendor for JP localization",
    body: "Decided to engage the Tokyo-based localization vendor instead of building in-house.",
    language: "en",
    importance: "HIGH",
    visibility: "PRIVATE",
    tags: ["japan-launch", "vendor"],
    metadata: {},
    confidence: 0.85,
    createdAt: "2026-07-01T09:42:00Z",
    updatedAt: "2026-07-01T09:42:00Z"
  },
  {
    id: "node_mock_action_item",
    workspaceId: "ws_mock",
    ownerUserId: "user_mock",
    sourceSessionId: "cap_mock_japan_launch",
    type: "ACTION_ITEM",
    title: "Send vendor contract for review",
    body: "Gil to send the localization vendor contract to legal for review by Friday.",
    language: "en",
    importance: "MEDIUM",
    visibility: "PRIVATE",
    tags: ["japan-launch", "follow-up"],
    metadata: {},
    confidence: 0.8,
    createdAt: "2026-07-01T09:42:00Z",
    updatedAt: "2026-07-01T09:42:00Z"
  }
];

export const MOCK_DEVICES: Device[] = [
  {
    id: "device_mock_ring",
    workspaceId: "ws_mock",
    ownerUserId: "user_mock",
    kind: "RING",
    displayName: "VoxAgent Ring (mock)",
    status: "PAIRED",
    batteryPercent: 72,
    firmwareVersion: "1.2.0",
    pairedAt: "2026-07-01T09:00:00Z",
    lastSeenAt: "2026-07-05T08:00:00Z"
  }
];

export function createClient(baseUrl: string = DEFAULT_BASE_URL, timeoutMs: number = DEFAULT_TIMEOUT_MS) {
  const base = baseUrl.replace(/\/$/, "");
  return {
    listSessions: () =>
      safeGet(base, "/v1/capture/sessions", captureSessionListSchema, () => MOCK_SESSIONS, timeoutMs),
    getSession: (id: string) =>
      safeGet(
        base,
        `/v1/capture/sessions/${encodeURIComponent(id)}`,
        captureSessionSchema,
        () => MOCK_SESSIONS[0],
        timeoutMs
      ),
    getSegments: (id: string) =>
      safeGet(
        base,
        `/v1/capture/sessions/${encodeURIComponent(id)}/transcript-segments`,
        transcriptSegmentListSchema,
        () => [],
        timeoutMs
      ),
    getSummary: (id: string) =>
      safeGet(
        base,
        `/v1/capture/sessions/${encodeURIComponent(id)}/summary`,
        captureSummarySchema,
        () => ({ sessionId: id, status: "READY" as const, summaryNodes: [], actionItems: [], decisions: [] }),
        timeoutMs
      ),
    searchMemory: (q: string, limit = 20) =>
      safeGet(
        base,
        `/v1/memory/search?q=${encodeURIComponent(q)}&limit=${limit}`,
        memorySearchResponseSchema,
        () => ({ query: q, results: [] }),
        timeoutMs
      ),
    getRecent: (days = 7, limit = 20) =>
      safeGet(base, `/v1/memory/recent?days=${days}&limit=${limit}`, memoryNodeListSchema, () => MOCK_NODES, timeoutMs),
    getActionItems: (status?: string) =>
      safeGet(
        base,
        `/v1/memory/action-items${status ? `?status=${encodeURIComponent(status)}` : ""}`,
        memoryNodeListSchema,
        () => [],
        timeoutMs
      ),
    getTokenBalance: () =>
      safeGet(
        base,
        "/v1/tokens/balance",
        tokenBalanceSchema,
        () => ({ scopeId: "user_local", scopeType: "USER" as const, balance: 0, currency: "TOKENS" as const, updatedAt: "" }),
        timeoutMs
      ),
    getTokenLedger: () => safeGet(base, "/v1/tokens/ledger", tokenLedgerEntryListSchema, () => [], timeoutMs),
    getAuditEvents: (limit = 50) =>
      safeGet(base, `/v1/admin/audit-events?limit=${limit}`, auditEventListSchema, () => [], timeoutMs),
    getModelPolicy: () =>
      safeGet(base, "/v1/admin/model-policy", modelPolicySchema, () => ({
        answerer: "mock",
        asrAdapter: "mock",
        answererOverride: null,
        asrAdapterOverride: null,
        availableAnswerers: [],
        availableAsrAdapters: [],
        llmConfigured: false,
        llmModel: null
      }), timeoutMs),
    getRetentionPolicy: () =>
      safeGet(base, "/v1/admin/retention-policy", retentionPolicySchema, () => ({
        audioRetentionDays: 30,
        transcriptRetentionDays: 90,
        memoryRetentionDays: 365,
        autoDeleteEnabled: false,
        audioRetentionDaysOverride: null,
        transcriptRetentionDaysOverride: null,
        memoryRetentionDaysOverride: null,
        autoDeleteOverride: null
      }), timeoutMs),
    listDevices: () => safeGet(base, "/v1/devices", deviceListSchema, () => MOCK_DEVICES, timeoutMs),
    createPairingCode: () =>
      safePost(
        base,
        "/v1/devices/pairing-codes",
        {},
        pairingCodeSchema,
        () => ({
          code: "MOCK01",
          qrPayload: "voxagent://pair/MOCK01",
          expiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString()
        }),
        timeoutMs
      ),
    pairDevice: (code: string, ownerUserId: string, workspaceId: string) =>
      safePost(
        base,
        "/v1/devices/pair",
        { code, ownerUserId, workspaceId },
        deviceSchema,
        () => MOCK_DEVICES[0],
        timeoutMs
      ),
    askAgent: (query: string, opts?: { nodeIds?: string[]; limit?: number }) =>
      safePost(
        base,
        "/v1/agents/query",
        { query, ...opts },
        agentAnswerSchema,
        () => ({
          query,
          answer: "(offline) engine unreachable — no answer.",
          answerer: "mock",
          citations: [],
          contextNodeIds: []
        }),
        timeoutMs
      ),
    getAgentContext: (days = 7, limit = 20) =>
      safeGet(
        base,
        `/v1/agents/context/recent?days=${days}&limit=${limit}`,
        agentRecentContextSchema,
        () => ({ days, count: 0, nodes: [] }),
        timeoutMs
      )
  };
}

export type VoxClient = ReturnType<typeof createClient>;

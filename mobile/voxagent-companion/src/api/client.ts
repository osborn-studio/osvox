/**
 * Typed fetch client for the VOXAGENT Python engine (engine/server.py).
 *
 * BASE_URL points at the local engine (`vox-engine start`, default port
 * 18900) — the same HTTP surface exercised by the CLI and the MCP tool
 * server (see voxagent_mcp/voxagent_server.py) and asserted against in
 * tests/test_voice_memory_contract_flow.py.
 *
 * NOTE ON DUPLICATION: the interfaces below intentionally mirror the
 * camelCase field names defined in packages/contracts/src (CaptureSession,
 * MemoryNode, etc.) but are re-declared locally rather than imported. The
 * Expo app is kept dependency-self-contained (no workspace package import)
 * so the mobile shell can be installed/typechecked in isolation.
 *
 * Every function below catches network failures and falls back to typed
 * mock/seed data so the shell renders standalone with no engine running.
 */

const DEFAULT_BASE_URL = "http://127.0.0.1:18900";

/**
 * Resolve the engine endpoint at bundle time. Expo exposes variables prefixed
 * with EXPO_PUBLIC_ to application code, which lets a physical phone use the
 * development machine's LAN address without editing tracked source.
 *
 * Credentials, paths, query parameters, and non-HTTP schemes are rejected so
 * a copied URL cannot accidentally bundle a token into the application.
 */
function parseHttpOrigin(configured: string | undefined): string | null {
  if (!configured?.trim()) return null;
  try {
    const url = new URL(configured.trim());
    const hasUnsafeParts =
      (url.protocol !== "http:" && url.protocol !== "https:") ||
      Boolean(url.username || url.password || url.search || url.hash) ||
      (url.pathname !== "" && url.pathname !== "/");
    if (hasUnsafeParts) return null;
    return url.origin;
  } catch {
    return null;
  }
}

export function resolveBaseUrl(
  configured: string | undefined = process.env.EXPO_PUBLIC_VOX_ENGINE_URL
): string {
  return parseHttpOrigin(configured) ?? DEFAULT_BASE_URL;
}

export const BASE_URL = resolveBaseUrl();

/**
 * Public guest operations may use a separately allowlisted ingress. The QR
 * never carries this origin: it is fixed by the signed app/build. Missing or
 * invalid configuration safely falls back to the private engine origin for a
 * trusted-LAN development build.
 */
export function resolveConversationBaseUrl(
  configured: string | undefined = process.env.EXPO_PUBLIC_VOX_CONVERSATION_URL,
  engineBaseUrl: string = BASE_URL
): string {
  return parseHttpOrigin(configured) ?? engineBaseUrl;
}

export const CONVERSATION_BASE_URL = resolveConversationBaseUrl();

// ---------------------------------------------------------------------------
// Types (mirrors @voxlog/contracts field names, camelCase)
// ---------------------------------------------------------------------------

export type CaptureMode = "MEETING" | "TRANSLATION" | "INTERVIEW" | "IDEA";
export type CaptureSource = "MOBILE" | "HARDWARE" | "DESKTOP";
export type SessionStatus = "RECORDING" | "PROCESSING" | "READY" | "FAILED" | "ARCHIVED";
export type PrivacyLevel = "PERSONAL" | "TEAM" | "RESTRICTED" | "REGULATED";
export type ConsentState = "UNKNOWN" | "REQUESTED" | "GRANTED" | "DENIED";

export interface CaptureSession {
  id: string;
  workspaceId: string;
  ownerUserId: string;
  source: CaptureSource;
  mode: CaptureMode;
  startedAt: string;
  endedAt: string | null;
  languageHints: string[];
  privacyLevel: PrivacyLevel;
  consentState: ConsentState;
  deviceIds: string[];
  localOnlyUntilSync: boolean;
  status: SessionStatus;
}

export type MemoryNodeType =
  | "SUMMARY"
  | "DECISION"
  | "ACTION_ITEM"
  | "NOTE"
  | "TRANSCRIPT";

export interface MemoryNode {
  id: string;
  workspaceId: string;
  sourceSessionId: string | null;
  type: MemoryNodeType;
  title: string;
  body: string;
  tags: string[];
  confidence: number;
  createdAt: string;
  updatedAt: string;
}

export interface MemorySearchResult {
  node: MemoryNode;
  score: number;
}

export interface MemorySearchResponse {
  results: MemorySearchResult[];
}

export type DeviceKind = "VOXPIN" | "PHONE";
export type DeviceStatus = "CONNECTED" | "DISCONNECTED" | "PAIRING";

export interface Device {
  id: string;
  workspaceId: string;
  ownerUserId: string;
  kind: DeviceKind;
  displayName: string;
  status: DeviceStatus;
  batteryPercent: number;
  firmwareVersion: string;
  pairedAt: string;
  lastSeenAt: string;
}

export interface PairingCode {
  code: string;
  qrPayload: string;
  expiresAt: string;
}

export interface TokenBalance {
  balance: number;
  currency: "TOKENS";
}

export interface AgentCitation {
  id: string;
  title: string | null;
  type: string | null;
}

export interface AgentAnswer {
  query: string;
  answer: string;
  answerer: string;
  citations: AgentCitation[];
  contextNodeIds: string[];
}

export interface TokenLedgerEntry {
  id: string;
  delta: number;
  reason: string;
  createdAt: string;
}

export interface TranslationGlossaryEntry {
  sourceText: string;
  targetText: string;
}

export interface TranslationSourceReference {
  streamId: string;
  segmentId: string;
  revision: number;
}

export interface TranslationSourceCitation {
  streamId: string;
  segmentId: string;
  revision: number;
  audioStartMs: number;
  audioEndMs: number;
}

export interface TranslationRequest {
  sourceLanguage: string;
  targetLanguage: string;
  segments: TranslationSourceReference[];
  glossary: TranslationGlossaryEntry[];
  allowRemote: boolean;
  idempotencyKey: string;
}

interface TranslationEventBase {
  schema: "voxagent.translation.event";
  schemaVersion: 1;
  eventId: string;
  translationId: string;
  emittedAt: string;
  latencyMs: number;
}

export interface TranslationFinalEvent extends TranslationEventBase {
  type: "translation.final";
  payload: {
    sourceLanguage: string;
    targetLanguage: string;
    text: string;
    confidence: number;
    provider: string;
    model: string;
    sourceSegments: TranslationSourceCitation[];
    glossaryHits: TranslationGlossaryEntry[];
  };
}

export interface TranslationFailedEvent extends TranslationEventBase {
  type: "translation.failed";
  payload: {
    sourceLanguage: string;
    targetLanguage: string;
    code:
      | "REMOTE_DISABLED"
      | "PROVIDER_UNAVAILABLE"
      | "PROVIDER_TIMEOUT"
      | "INVALID_RESPONSE";
    message: string;
    retriable: boolean;
    sourceSegments: TranslationSourceCitation[];
  };
}

export type TranslationEvent = TranslationFinalEvent | TranslationFailedEvent;

export interface TranslationClientFailedEvent {
  type: "translation.client.failed";
  payload: {
    sourceLanguage: string;
    targetLanguage: string;
    code: "ENGINE_OFFLINE";
    message: string;
    retriable: true;
    sourceSegments: TranslationSourceReference[];
  };
}

export type TranslationClientEvent = TranslationEvent | TranslationClientFailedEvent;

export type ConversationMode = "FACE_TO_FACE" | "REMOTE_QR";
export type ConversationStatus = "WAITING" | "ACTIVE" | "ENDED";
export type ConversationParticipantRole = "HOST" | "GUEST";

export interface ConversationSession {
  schema: "voxagent.conversation.session";
  schemaVersion: 1;
  id: string;
  mode: ConversationMode;
  status: ConversationStatus;
  hostLanguage: string;
  guestLanguage: string;
  participantCount: number;
  createdAt: string;
  expiresAt: string;
  nextSequence: number;
}

export interface ConversationInvite {
  inviteToken: string;
  qrPayload: string;
  expiresAt: string;
}

export interface ConversationSessionCreated {
  session: ConversationSession;
  hostAccessToken: string;
  localGuestAccessToken: string | null;
  invite: ConversationInvite | null;
}

export interface ConversationInviteClaimed {
  session: ConversationSession;
  participantRole: "GUEST";
  accessToken: string;
}

export interface SpeechFinalEvent {
  schema: "voxagent.speech.event";
  schemaVersion: 1;
  eventId: string;
  type: "transcript.final";
  streamId: string;
  sessionId: string;
  sequence: number;
  monotonicMs: number;
  emittedAt: string;
  payload: {
    segmentId: string;
    revision: number;
    text: string;
    language: { code: string; confidence: number };
    speaker: { id: string; label: string | null };
    audioStartMs: number;
    audioEndMs: number;
    confidence: number;
  };
}

export interface ConversationTurn {
  schema: "voxagent.conversation.turn";
  schemaVersion: 1;
  type: "conversation.turn";
  eventId: string;
  sessionId: string;
  sequence: number;
  participantRole: ConversationParticipantRole;
  clientEventId: string;
  speechEvent: SpeechFinalEvent;
  translationEvent: TranslationFinalEvent;
  createdAt: string;
}

export interface ConversationReplay {
  sessionId: string;
  turns: ConversationTurn[];
  nextSequence: number;
  status: "WAITING" | "ACTIVE";
}

export type ConversationResult<T> =
  | { ok: true; offline: false; data: T }
  | {
      ok: false;
      offline: boolean;
      status?: number;
      code: "ENGINE_OFFLINE" | "REQUEST_REJECTED" | "INVALID_RESPONSE";
    };

// ---------------------------------------------------------------------------
// Mock / seed fallback data
// ---------------------------------------------------------------------------

const nowIso = () => new Date().toISOString();

function mockSession(mode: CaptureMode = "MEETING"): CaptureSession {
  return {
    id: `mock_cap_${Date.now()}`,
    workspaceId: "ws_demo",
    ownerUserId: "user_demo",
    source: "MOBILE",
    mode,
    startedAt: nowIso(),
    endedAt: null,
    languageHints: ["auto"],
    privacyLevel: "PERSONAL",
    consentState: "UNKNOWN",
    deviceIds: [],
    localOnlyUntilSync: true,
    status: "RECORDING",
  };
}

export const MOCK_MEMORY_NODES: MemoryNode[] = [
  {
    id: "mock_mem_summary_1",
    workspaceId: "ws_demo",
    sourceSessionId: "mock_cap_japan_launch",
    type: "SUMMARY",
    title: "Japan launch meeting summary",
    body: "Team aligned on the March timeline and localized onboarding flow for the Japan launch.",
    tags: ["japan-launch"],
    confidence: 0.91,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
  {
    id: "mock_mem_decision_1",
    workspaceId: "ws_demo",
    sourceSessionId: "mock_cap_japan_launch",
    type: "DECISION",
    title: "Ship the mobile companion this quarter",
    body: "Decided to ship the VOXAGENT mobile companion alongside the Japan launch.",
    tags: ["roadmap", "japan-launch"],
    confidence: 0.9,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
  {
    id: "mock_mem_action_1",
    workspaceId: "ws_demo",
    sourceSessionId: "mock_cap_japan_launch",
    type: "ACTION_ITEM",
    title: "Follow up with customer on pricing",
    body: "Send a follow up email with the finalized pricing tiers by Friday.",
    tags: ["follow-up"],
    confidence: 0.85,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
  {
    id: "mock_mem_action_2",
    workspaceId: "ws_demo",
    sourceSessionId: "mock_cap_japan_launch",
    type: "ACTION_ITEM",
    title: "Draft translated meeting minutes",
    body: "Prepare Chinese, Japanese, and English minutes for distribution.",
    tags: ["follow-up", "japan-launch"],
    confidence: 0.82,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
  {
    id: "mock_mem_action_3",
    workspaceId: "ws_demo",
    sourceSessionId: "mock_cap_japan_launch",
    type: "ACTION_ITEM",
    title: "Schedule interview with design candidate",
    body: "Book a 45 minute interview slot for next week.",
    tags: ["hiring"],
    confidence: 0.78,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
  {
    id: "mock_mem_note_1",
    workspaceId: "ws_demo",
    sourceSessionId: null,
    type: "NOTE",
    title: "Idea: on-device wake word",
    body: "Explore an on-device wake word so VOXPIN can start capture without a button press.",
    tags: ["idea"],
    confidence: 0.6,
    createdAt: nowIso(),
    updatedAt: nowIso(),
  },
];

const MOCK_RECENT_SESSIONS: CaptureSession[] = [
  {
    ...mockSession("MEETING"),
    id: "mock_cap_japan_launch",
    status: "READY",
  },
  {
    ...mockSession("INTERVIEW"),
    id: "mock_cap_design_interview",
    status: "READY",
  },
];

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const FETCH_TIMEOUT_MS = 4000;

async function safeFetch<T>(
  input: string,
  init: RequestInit | undefined,
  fallback: () => T
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetch(`${BASE_URL}${input}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
      signal: controller.signal,
    });
    if (!res.ok) {
      return fallback();
    }
    return (await res.json()) as T;
  } catch {
    return fallback();
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Result of a write/ask call that needs to distinguish a live engine response
 * from an offline/error fallback. Read helpers keep using {@link safeFetch}
 * (silent mock fallback so screens render standalone); write callers use this
 * so a real failure surfaces instead of a fake success.
 *
 * - `ok: true`  → engine returned 2xx; `data` is live.
 * - `ok: false` → `offline: true`: engine unreachable (no `status`);
 *   `offline: false`: engine responded non-2xx (`status` set). `data` carries
 *   the typed fallback so the UI can still render it beneath an offline banner.
 */
export type WriteResult<T> =
  | { ok: true; offline: false; data: T }
  | { ok: false; offline: boolean; status?: number; data: T };

async function safeFetchResult<T>(
  input: string,
  init: RequestInit | undefined,
  fallback: () => T
): Promise<WriteResult<T>> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetch(`${BASE_URL}${input}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
      signal: controller.signal,
    });
    if (!res.ok) {
      return { ok: false, offline: false, status: res.status, data: fallback() };
    }
    return { ok: true, offline: false, data: (await res.json()) as T };
  } catch {
    return { ok: false, offline: true, data: fallback() };
  } finally {
    clearTimeout(timer);
  }
}

async function conversationFetch<T>(
  input: string,
  init?: RequestInit,
  baseUrl: string = BASE_URL
): Promise<ConversationResult<T>> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    const headers = new Headers(init?.headers);
    if (init?.body !== undefined && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const response = await fetch(`${baseUrl}${input}`, {
      ...init,
      headers,
      signal: controller.signal,
    });
    if (!response.ok) {
      return {
        ok: false,
        offline: false,
        status: response.status,
        code: "REQUEST_REJECTED",
      };
    }
    try {
      return {
        ok: true,
        offline: false,
        data: (await response.json()) as T,
      };
    } catch {
      return { ok: false, offline: false, code: "INVALID_RESPONSE" };
    }
  } catch {
    return { ok: false, offline: true, code: "ENGINE_OFFLINE" };
  } finally {
    clearTimeout(timer);
  }
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------

export interface CreateCaptureSessionInput {
  mode: CaptureMode;
  languageHints?: string[];
  source?: CaptureSource;
  workspaceId?: string;
  ownerUserId?: string;
}

export async function createCaptureSession(
  input: CreateCaptureSessionInput
): Promise<CaptureSession> {
  const payload = {
    workspaceId: input.workspaceId ?? "ws_demo",
    ownerUserId: input.ownerUserId ?? "user_demo",
    source: input.source ?? "MOBILE",
    mode: input.mode,
    languageHints: input.languageHints ?? ["auto"],
    privacyLevel: "PERSONAL",
    consentState: "UNKNOWN",
    deviceIds: [],
    localOnlyUntilSync: false,
  };
  return safeFetch<CaptureSession>(
    "/v1/capture/sessions",
    { method: "POST", body: JSON.stringify(payload) },
    () => mockSession(input.mode)
  );
}

export interface AudioUploadResult {
  sessionId: string;
  audioPath: string;
  bytes: number;
}

// A longer timeout than the JSON helpers — audio uploads are larger.
const UPLOAD_TIMEOUT_MS = 30000;

/**
 * Upload a recorded audio file to a capture session's /audio endpoint as
 * multipart form-data. Returns a {@link WriteResult} so the caller can tell a
 * live success from an offline/server-error fallback (reusing the same
 * live-vs-offline contract as {@link askAgent}). `fileUri` is the on-device
 * URI produced by the recorder (e.g. expo-audio's `recorder.uri`).
 */
export async function uploadAudio(
  sessionId: string,
  fileUri: string,
  opts?: { fileName?: string; mimeType?: string }
): Promise<WriteResult<AudioUploadResult>> {
  const fallback = (): AudioUploadResult => ({ sessionId, audioPath: "", bytes: 0 });
  const form = new FormData();
  // React Native's FormData accepts a { uri, name, type } file descriptor;
  // the cast satisfies the DOM FormData typings used by tsc.
  form.append("file", {
    uri: fileUri,
    name: opts?.fileName ?? "recording.m4a",
    type: opts?.mimeType ?? "audio/m4a",
  } as unknown as Blob);

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), UPLOAD_TIMEOUT_MS);
  try {
    // No explicit Content-Type — fetch sets the multipart boundary from FormData.
    const res = await fetch(
      `${BASE_URL}/v1/capture/sessions/${encodeURIComponent(sessionId)}/audio`,
      { method: "POST", body: form, signal: controller.signal }
    );
    if (!res.ok) {
      return { ok: false, offline: false, status: res.status, data: fallback() };
    }
    return { ok: true, offline: false, data: (await res.json()) as AudioUploadResult };
  } catch {
    return { ok: false, offline: true, data: fallback() };
  } finally {
    clearTimeout(timer);
  }
}

export async function searchMemory(query: string): Promise<MemorySearchResponse> {
  const fallback = (): MemorySearchResponse => {
    const q = query.trim().toLowerCase();
    const results = MOCK_MEMORY_NODES.filter(
      (node) =>
        !q ||
        node.title.toLowerCase().includes(q) ||
        node.body.toLowerCase().includes(q) ||
        node.tags.some((tag) => tag.toLowerCase().includes(q))
    ).map((node) => ({ node, score: 1 }));
    return { results };
  };
  return safeFetch<MemorySearchResponse>(
    `/v1/memory/search?q=${encodeURIComponent(query)}`,
    undefined,
    fallback
  );
}

export interface RecentContext {
  sessions: CaptureSession[];
  nodes: MemoryNode[];
}

export async function getRecent(): Promise<RecentContext> {
  const nodes = await safeFetch<MemoryNode[]>(
    "/v1/memory/recent",
    undefined,
    () => MOCK_MEMORY_NODES
  );
  return { sessions: MOCK_RECENT_SESSIONS, nodes };
}

export async function getActionItems(): Promise<MemoryNode[]> {
  return safeFetch<MemoryNode[]>(
    "/v1/memory/action-items",
    undefined,
    () => MOCK_MEMORY_NODES.filter((n) => n.type === "ACTION_ITEM")
  );
}

export async function createPairingCode(): Promise<PairingCode> {
  const fallback = (): PairingCode => {
    const code = "MOCK42";
    return {
      code,
      qrPayload: `voxagent://pair/${code}`,
      expiresAt: new Date(Date.now() + 5 * 60 * 1000).toISOString(),
    };
  };
  return safeFetch<PairingCode>(
    "/v1/devices/pairing-codes",
    { method: "POST" },
    fallback
  );
}

export async function askAgent(query: string): Promise<WriteResult<AgentAnswer>> {
  const fallback = (): AgentAnswer => ({
    query,
    answer: "(offline) engine unreachable — no answer.",
    answerer: "mock",
    citations: [],
    contextNodeIds: [],
  });
  return safeFetchResult<AgentAnswer>(
    "/v1/agents/query",
    { method: "POST", body: JSON.stringify({ query }) },
    fallback
  );
}

export async function translateSegments(
  request: TranslationRequest,
  streamToken: string
): Promise<WriteResult<TranslationClientEvent>> {
  const fallback = (): TranslationClientFailedEvent => ({
    type: "translation.client.failed",
    payload: {
      sourceLanguage: request.sourceLanguage,
      targetLanguage: request.targetLanguage,
      code: "ENGINE_OFFLINE",
      message: "Vox Agent engine is offline.",
      retriable: true,
      sourceSegments: request.segments.map((segment) => ({
        streamId: segment.streamId,
        segmentId: segment.segmentId,
        revision: segment.revision,
      })),
    },
  });
  return safeFetchResult<TranslationClientEvent>(
    "/v1/translations",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-VoxAgent-Stream-Token": streamToken,
      },
      body: JSON.stringify(request),
    },
    fallback
  );
}

export async function getTokenBalance(): Promise<TokenBalance> {
  return safeFetch<TokenBalance>(
    "/v1/tokens/balance",
    undefined,
    () => ({ balance: 5000, currency: "TOKENS" })
  );
}

export async function getTokenLedger(): Promise<TokenLedgerEntry[]> {
  return safeFetch<TokenLedgerEntry[]>(
    "/v1/tokens/ledger",
    undefined,
    () => []
  );
}

export interface CreateConversationSessionInput {
  mode: ConversationMode;
  hostLanguage: string;
  guestLanguage: string;
  /** Transient caller credential. Callers must not persist it in AsyncStorage. */
  hostAuthorization?: string;
}

export async function createConversationSession(
  input: CreateConversationSessionInput
): Promise<ConversationResult<ConversationSessionCreated>> {
  const headers = new Headers();
  if (input.hostAuthorization?.trim()) {
    headers.set("Authorization", input.hostAuthorization.trim());
  }
  return conversationFetch<ConversationSessionCreated>(
    "/v1/conversation-sessions",
    {
      method: "POST",
      headers,
      body: JSON.stringify({
        mode: input.mode,
        hostLanguage: input.hostLanguage,
        guestLanguage: input.guestLanguage,
      }),
    }
  );
}

export async function claimConversationInvite(
  inviteToken: string
): Promise<ConversationResult<ConversationInviteClaimed>> {
  return conversationFetch<ConversationInviteClaimed>(
    "/public/v1/conversation-sessions/claim",
    {
      method: "POST",
      body: JSON.stringify({ inviteToken }),
    },
    CONVERSATION_BASE_URL
  );
}

export async function replayConversationTurns(
  sessionId: string,
  accessToken: string,
  afterSequence: number
): Promise<ConversationResult<ConversationReplay>> {
  if (
    !Number.isSafeInteger(afterSequence) ||
    afterSequence < 0 ||
    afterSequence > Number.MAX_SAFE_INTEGER
  ) {
    return {
      ok: false,
      offline: false,
      code: "REQUEST_REJECTED",
    };
  }
  return conversationFetch<ConversationReplay>(
    `/public/v1/conversation-sessions/${encodeURIComponent(sessionId)}/turns?afterSequence=${encodeURIComponent(String(afterSequence))}`,
    {
      headers: {
        "X-VoxAgent-Conversation-Token": accessToken,
      },
    },
    CONVERSATION_BASE_URL
  );
}

export async function publishConversationTurn(
  sessionId: string,
  accessToken: string,
  input: {
    clientEventId: string;
    speechEvent: SpeechFinalEvent;
    translationEvent: TranslationFinalEvent;
  }
): Promise<ConversationResult<ConversationTurn>> {
  return conversationFetch<ConversationTurn>(
    `/public/v1/conversation-sessions/${encodeURIComponent(sessionId)}/turns`,
    {
      method: "POST",
      headers: {
        "X-VoxAgent-Conversation-Token": accessToken,
      },
      body: JSON.stringify(input),
    },
    CONVERSATION_BASE_URL
  );
}

export async function endConversationSession(
  sessionId: string,
  hostAccessToken: string,
  hostAuthorization?: string
): Promise<ConversationResult<ConversationSession>> {
  const headers = new Headers({
    "X-VoxAgent-Conversation-Token": hostAccessToken,
  });
  if (hostAuthorization?.trim()) {
    headers.set("Authorization", hostAuthorization.trim());
  }
  return conversationFetch<ConversationSession>(
    `/v1/conversation-sessions/${encodeURIComponent(sessionId)}/end`,
    { method: "POST", headers }
  );
}

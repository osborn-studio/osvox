import type {
  ConversationParticipantRole,
  ConversationSession,
  ConversationTurn,
} from "../api/client";

export type ConversationConnection =
  | "IDLE"
  | "STARTING"
  | "WAITING"
  | "ACTIVE"
  | "RECONNECTING"
  | "EXPIRED"
  | "ENDED"
  | "ERROR";

export interface ConversationClientState {
  connection: ConversationConnection;
  role: ConversationParticipantRole | null;
  session: ConversationSession | null;
  turns: ConversationTurn[];
  nextSequence: number;
  error: string | null;
}

export const initialConversationState: ConversationClientState = {
  connection: "IDLE",
  role: null,
  session: null,
  turns: [],
  nextSequence: 1,
  error: null,
};

export type ConversationAction =
  | { type: "RESET" }
  | { type: "STARTING" }
  | {
      type: "CREATED" | "JOINED";
      session: ConversationSession;
    }
  | { type: "REPLAYING" }
  | { type: "REPLAY_FAILED"; error: string }
  | {
      type: "REPLAYED";
      status: "WAITING" | "ACTIVE";
      turns: ConversationTurn[];
      nextSequence: number;
    }
  | { type: "EXPIRED" }
  | { type: "ENDED" }
  | { type: "OPERATION_FAILED"; error: string }
  | { type: "FAILED"; error: string };

export function conversationReducer(
  state: ConversationClientState,
  action: ConversationAction
): ConversationClientState {
  switch (action.type) {
    case "RESET":
      return initialConversationState;
    case "STARTING":
      return { ...initialConversationState, connection: "STARTING" };
    case "CREATED":
      return {
        connection: action.session.status === "WAITING" ? "WAITING" : "ACTIVE",
        role: "HOST",
        session: action.session,
        turns: [],
        nextSequence: action.session.nextSequence,
        error: null,
      };
    case "JOINED":
      return {
        connection: "ACTIVE",
        role: "GUEST",
        session: action.session,
        turns: [],
        nextSequence: action.session.nextSequence,
        error: null,
      };
    case "REPLAYING":
      return state.session
        ? { ...state, connection: "RECONNECTING", error: null }
        : state;
    case "REPLAY_FAILED":
      return state.session
        ? { ...state, connection: "RECONNECTING", error: action.error }
        : state;
    case "REPLAYED": {
      const turns = new Map(state.turns.map((turn) => [turn.sequence, turn]));
      for (const turn of action.turns) turns.set(turn.sequence, turn);
      return {
        ...state,
        connection: action.status === "WAITING" ? "WAITING" : "ACTIVE",
        session: state.session
          ? { ...state.session, status: action.status, nextSequence: action.nextSequence }
          : null,
        turns: [...turns.values()].sort((left, right) => left.sequence - right.sequence),
        nextSequence: action.nextSequence,
        error: null,
      };
    }
    case "EXPIRED":
      return { ...state, connection: "EXPIRED", error: null };
    case "ENDED":
      return { ...state, connection: "ENDED", error: null };
    case "OPERATION_FAILED":
      return state.session ? { ...state, error: action.error } : state;
    case "FAILED":
      return { ...state, connection: "ERROR", error: action.error };
  }
}

export function parseConversationInvite(payload: string): string | null {
  try {
    const url = new URL(payload.trim());
    if (
      url.protocol !== "voxagent:" ||
      url.hostname !== "conversation" ||
      url.pathname !== "/join" ||
      url.username ||
      url.password ||
      url.port ||
      url.search
    ) {
      return null;
    }
    const fragment = url.hash.startsWith("#") ? url.hash.slice(1) : "";
    const params = new URLSearchParams(fragment);
    if (
      [...params.keys()].some((key) => key !== "v" && key !== "token") ||
      params.getAll("v").length !== 1 ||
      params.getAll("token").length !== 1 ||
      params.get("v") !== "1"
    ) {
      return null;
    }
    const token = params.get("token") || "";
    return token.length >= 20 && token.length <= 512 ? token : null;
  } catch {
    return null;
  }
}

export function remainingConversationSeconds(
  expiresAt: string,
  nowMs: number = Date.now()
): number {
  const expiresMs = Date.parse(expiresAt);
  if (!Number.isFinite(expiresMs)) return 0;
  return Math.max(0, Math.ceil((expiresMs - nowMs) / 1_000));
}

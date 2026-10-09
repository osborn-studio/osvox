// Context composer transaction (T13).
//
// * "Saved on this device" is reported only after the Rust journal commit
//   returns; until then the state is "saving".
// * The limit is counted in UTF-8 bytes (owner decision D4), matching the
//   Rust payload check.
// * Enter while an IME composition is active never submits.
// * Drafts live in memory per target. They are not written to WebView storage:
//   that would put plaintext on disk outside the encrypted journal.
// * A retry of the same unchanged draft reuses its eventId; a late reply only
//   clears the draft if the user has not changed it since submitting.
import { routeSubmission, targetKey } from "./targets.js";

export const MAX_TEXT_BYTES = 8192;

const encoder = new TextEncoder();

export function utf8Bytes(text) {
  return encoder.encode(text).length;
}

export function isComposingEvent(event) {
  return Boolean(event.isComposing) || event.keyCode === 229 || event.key === "Process";
}

/** Ctrl/⌘ + Enter submits; plain Enter inserts a newline. */
export function isSubmitShortcut(event) {
  return (
    event.key === "Enter" &&
    Boolean(event.ctrlKey || event.metaKey) &&
    !event.altKey &&
    !event.shiftKey &&
    !isComposingEvent(event)
  );
}

export function validateText(text) {
  const bytes = utf8Bytes(text);
  if (!text.trim()) return { ok: false, reason: "empty", bytes };
  if (bytes > MAX_TEXT_BYTES) return { ok: false, reason: "too-large", bytes };
  return { ok: true, bytes };
}

// Errors from `context_submit_record` mean nothing was saved, so retrying the
// same text may reuse the id, except where the id itself is the problem.
const NEW_ID_AFTER = new Set(["conflict", "tombstoned", "invalid-input"]);

export function errorCode(error) {
  return typeof error === "string" && /^[a-z-]{1,40}$/.test(error) ? error : "internal";
}

export function newEventId(random = globalThis.crypto) {
  return `ctx-${random.randomUUID()}`;
}

export function createComposer({ invoke, makeEventId = newEventId }) {
  const drafts = new Map();
  let retry = null; // { key, text, eventId }
  let epoch = 0;
  let inFlight = false;

  return {
    draft(target) {
      return drafts.get(targetKey(target)) ?? "";
    },
    setDraft(target, text) {
      drafts.set(targetKey(target), text);
    },
    /** Clear every draft, e.g. on sign-out or identity change. */
    clearAll() {
      drafts.clear();
      retry = null;
    },
    async submitContext(target, text, { destination, project } = {}) {
      const key = targetKey(target);
      const valid = validateText(text);
      if (!valid.ok) return { status: valid.reason, bytes: valid.bytes };
      const eventId =
        retry && retry.key === key && retry.text === text ? retry.eventId : makeEventId();
      const route = routeSubmission(target, { text, eventId, destination, project });
      if (route.error) return { status: route.error };
      if (route.command !== "context_submit_record") return { status: "unknown-target" };
      // One save at a time: a repeated shortcut must not create a second
      // record with a new id while the first is still being committed.
      if (inFlight) return { status: "in-flight" };
      inFlight = true;
      const mine = ++epoch;
      let record;
      try {
        record = await invoke(route.command, route.args);
      } catch (error) {
        const code = errorCode(error);
        retry = NEW_ID_AFTER.has(code) ? null : { key, text, eventId };
        return { status: "failed", code, eventId };
      } finally {
        inFlight = false;
      }
      retry = null;
      const unchanged = (drafts.get(key) ?? "") === text;
      if (unchanged) drafts.set(key, "");
      return { status: "saved-locally", record, eventId, cleared: unchanged, stale: mine !== epoch };
    },
  };
}

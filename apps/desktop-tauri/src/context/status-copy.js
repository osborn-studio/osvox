// What a Context record's state means to the user (T14). One source for the
// timeline, the right panel and the live region. Tones follow DESIGN.md:
// running (blue), awaiting (orange: a human must act), failed (red), done
// (green), idle (gray). Every status has a word and a glyph, never color only.
// Server "accepted" is never shown as "delivered".

const record = (label, detail, tone, glyph, canCheck = false) => ({ label, detail, tone, glyph, canCheck });

const NEXT = {
  "user-sign-in": record(
    "Sign in to continue",
    "The server did not accept the session. The record is kept on this device and continues after sign-in.",
    "awaiting",
    "!",
  ),
  "poll-ask-sign-in": record(
    "Sign in to continue",
    "The record is kept on this device and continues after sign-in.",
    "awaiting",
    "!",
  ),
  "user-check-delivery": record(
    "Check the group",
    "The server does not report this record yet. The request may still have arrived: look in the group before writing it again.",
    "awaiting",
    "!",
    true,
  ),
  "poll-ask-check-delivery": record(
    "Check the group",
    "The server does not report this record yet. Checking continues slowly; look in the group before writing it again.",
    "awaiting",
    "!",
    true,
  ),
  "user-administrator-recovery": record(
    "Blocked: administrator needed",
    "The server could not deliver with the current access. An administrator can restore access and requeue it.",
    "awaiting",
    "!",
    true,
  ),
  "stop-conflict": record(
    "Conflict: not sent again",
    "This record id already holds different text on the server. Both versions are kept; nothing is overwritten.",
    "failed",
    "×",
  ),
  "stop-permission-denied": record(
    "Permission denied",
    "Your account cannot record to this destination. The text is kept on this device.",
    "failed",
    "×",
  ),
  "stop-project-invalid": record(
    "Project no longer valid",
    "The selected project is not available to this account. Choose another project and record again.",
    "failed",
    "×",
  ),
  "stop-invalid-input": record("Not accepted", "The server rejected the input format. The text is kept on this device.", "failed", "×"),
  "stop-too-large": record("Too long", "The rendered message is over the server limit. The text is kept on this device.", "failed", "×"),
  "stop-server-address-invalid": record(
    "Server address problem",
    "The server redirected the request, which is never followed. Ask an administrator to check the configuration.",
    "failed",
    "×",
  ),
};

const STATE = {
  delivered: record("Delivered", "The server reported delivery with a message id.", "done", "✓"),
  rejected: record("Rejected: not delivered", "The server finished this record without delivering it.", "failed", "×"),
  conflict: NEXT["stop-conflict"],
  pending: record("Accepted by the server, not yet delivered", "The server has queued it. Delivery is checked automatically.", "running", "●"),
  sending: record("Delivering", "The server is delivering it now.", "running", "●"),
  unknown: record(
    "Delivery result unknown",
    "The server does not know whether the message arrived. It retries for about 50 minutes; after that only an administrator can recover it. It is never sent twice automatically.",
    "running",
    "?",
    true,
  ),
  blocked: NEXT["user-administrator-recovery"],
};

export function describe(dto) {
  if (dto.action === "quarantine") {
    return record(
      "Kept aside: integrity check failed",
      "The stored copy did not pass its integrity check. Nothing is sent or changed automatically.",
      "failed",
      "×",
    );
  }
  if (dto.next && NEXT[dto.next]) return NEXT[dto.next];
  if (dto.serverState && STATE[dto.serverState]) return STATE[dto.serverState];
  if (dto.phase === "reserved") {
    return record("Saved on this device, not sent yet", "It is sent as soon as the connection allows.", "idle", "○");
  }
  if (dto.phase === "dispatching" || dto.phase === "restored") {
    return record(
      "Result being verified",
      "The request may already have reached the server, so it will not be sent again. Its result is being read back.",
      "running",
      "?",
      true,
    );
  }
  return record("Status unavailable", "No status has been reported yet.", "idle", "○");
}

const COMPOSER = {
  saving: "Saving on this device…",
  "in-flight": "Already saving this record…",
  "saved-locally": "Saved on this device. Cloud delivery is shown on the record.",
  empty: "Write something to record.",
  "no-destination": "No destination is available for this account.",
  "unknown-target": "Choose a conversation first.",
  "not-configured": "Context recording is not set up on this device yet. It needs sign-in and the Windows key store.",
  "not-signed-in": "Sign in to record.",
  unverified: "Reconnecting. Your record is kept and sent after sign-in is confirmed.",
  "journal-unavailable": "Encrypted local storage is unavailable. Your draft is kept.",
  "quota-exceeded": "The local storage limit is reached. Your draft is kept.",
  conflict: "This record id already holds different text. Your draft is kept as a new record.",
  tombstoned: "This record id was given up earlier and cannot be reused. Your draft is kept as a new record.",
  "verify-only": "Local records are being verified after a restore. Your draft is kept.",
  busy: "This record is being updated. Try again in a moment.",
  "invalid-input": "The text or project is not valid. Your draft is kept.",
  internal: "Something went wrong. Your draft is kept.",
};

export function composerMessage(result, { maxBytes = 8192 } = {}) {
  if (result.status === "too-large") return `Too long: ${result.bytes} of ${maxBytes} bytes. Your draft is kept.`;
  if (result.status === "failed") return COMPOSER[result.code] ?? COMPOSER.internal;
  return COMPOSER[result.status] ?? COMPOSER.internal;
}

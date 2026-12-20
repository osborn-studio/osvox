// Feishu conversation history and text outbox copy (T25). Rust owns paging,
// receipts and the outbox; this module turns its codes into words. The
// coverage line is mandatory: a group timeline without a shared-read policy
// shows only what this user sent, and must say so.
import { pick } from "./status-copy.js";

const L = (en, zh) => Object.freeze({ en, zh });

/** `HistoryMode::coverage()` codes. */
export const COVERAGE = Object.freeze({
  personal_chat: L("Your Feishu CLI chat", "你的飞书 CLI 会话"),
  own_submissions_only: L(
    "Only what you sent from Vox Agent · not the group's history",
    "仅显示你从 Vox Agent 发送的内容 · 不是群历史",
  ),
  shared_since_policy: L(
    "Group messages since sharing was enabled · earlier messages are not shown",
    "群消息（自开启共享起）· 更早的消息不显示",
  ),
});

/** `HistoryError` codes (snake_case, as serde serializes them). */
export const HISTORY_ERRORS = Object.freeze({
  sign_in_required: L("Sign in again to read this conversation.", "请重新登录后查看此会话。"),
  not_permitted: L("You may not read this conversation.", "你无权查看此会话。"),
  restart: L("Access changed; loading again from the newest message.", "权限已变化，正在从最新消息重新加载。"),
  read_limit: L("Too many pages in one go. Refresh to start again.", "单次翻页过多，请刷新后重新开始。"),
  rate_limited: L("Too many requests. Wait a moment and try again.", "请求过于频繁，请稍后再试。"),
  unavailable: L("History is unavailable right now.", "暂时无法读取历史。"),
  conversation_changed: L("The server answered for another conversation; nothing was shown.", "服务器返回了其他会话的内容，已忽略。"),
  invalid_response: L("The history page was invalid and was not shown.", "历史页面无效，未显示。"),
  network: L("No connection to the server.", "无法连接服务器。"),
});

/** `EntryState` (outbox) plus `SendStatus` for accepted/final receipts. */
export const OUTBOX = Object.freeze({
  queued: L("Waiting to send", "等待发送"),
  posting: L("Sending…", "发送中…"),
  not_confirmed: L(
    "Not confirmed yet · retrying sends this same message, never a second copy",
    "尚未确认 · 重试只会发送这同一条，不会重复",
  ),
  "accepted.pending": L("Queued on the server", "服务器已排队"),
  "accepted.sending": L("Being delivered to Feishu", "正在投递到飞书"),
  "accepted.unknown": L("Checking delivery…", "正在核对投递结果…"),
  "final.sent": L("Sent to Feishu", "已发送到飞书"),
  "final.failed": L("Not delivered", "未投递"),
  "final.membership_lost": L("Not delivered: you are no longer in this group", "未投递：你已不在此群"),
  "final.unknown": L(
    "Delivery unknown · check Feishu before writing it again",
    "投递结果未知 · 请先在飞书确认，再决定是否重写",
  ),
  conflict: L(
    "This message ID already holds different content; it was not sent again",
    "此消息 ID 已对应其他内容，未再次发送",
  ),
  rejected: L("Refused by the server (too long or invalid)", "服务器拒绝（过长或无效）"),
  blocked: L("Sign-in or permission lost · retry after signing in", "登录或权限失效 · 重新登录后可重试"),
});

export function coverageLine(code, lang) {
  // Unknown coverage never falls back to a wider claim.
  return pick(COVERAGE[code] ?? COVERAGE.own_submissions_only, lang);
}

export function historyError(code, lang) {
  return pick(HISTORY_ERRORS[code] ?? HISTORY_ERRORS.invalid_response, lang);
}

/** One outbox entry as words: `{ state, status? }`. */
export function outboxLine(entry, lang) {
  const key = entry.state === "accepted" || entry.state === "final" ? `${entry.state}.${entry.status}` : entry.state;
  return pick(OUTBOX[key] ?? OUTBOX.not_confirmed, lang);
}

/** Retry is offered only where it resends the same eventId safely. */
export function canRetry(entry) {
  return entry.state === "not_confirmed" || entry.state === "blocked";
}

/** Submission statuses in history pages, as the outbox words. */
export function submissionLine(status, lang) {
  const key = {
    pending: "accepted.pending",
    sending: "accepted.sending",
    sent: "final.sent",
    failed: "final.failed",
    unknown: "final.unknown",
    membership_lost: "final.membership_lost",
  }[status];
  return pick(OUTBOX[key] ?? OUTBOX["final.unknown"], lang);
}

/** Conversation panel words (T25-ui, T27 wiring). */
export const PANEL = Object.freeze({
  personal: L("Personal", "个人"),
  group: L("Group", "群"),
  canSend: L("can send text", "可发送文字"),
  viewOnly: L("view only · sending is not enabled", "仅查看 · 未开启发送"),
  loading: L("Loading messages…", "正在加载消息…"),
  you: L("You (Vox Agent)", "你（Vox Agent）"),
  someone: L("Feishu member", "飞书成员"),
  app: L("Feishu app", "飞书应用"),
  anonymous: L("Anonymous", "匿名"),
  deleted: L("Message deleted", "消息已删除"),
  placeholder: L("Not text (open Feishu to see it)", "非文字内容（请在飞书中查看）"),
  edited: L("edited", "已编辑"),
  send: L("Send", "发送"),
  sending: L("Sending…", "发送中…"),
  retry: L("Retry (same message)", "重试（同一条）"),
  checkAgain: L("Check delivery again", "再次核对投递"),
  dismiss: L("Remove from list", "从列表移除"),
  dictate: L("Dictate into draft", "口述到草稿"),
  stop: L("Stop and transcribe", "停止并转写"),
  cancelDictation: L("Cancel dictation", "取消口述"),
  listening: L("Listening · the text goes into this draft only", "正在听写 · 文字只进入此草稿"),
  transcribing: L("Transcribing…", "正在转写…"),
  dictationDone: L("Dictation added to the draft. Nothing was sent.", "口述已加入草稿，未发送。"),
  recoveredFrom: L("For {name}", "原属 {name}"),
  useRecovered: L("Put into draft", "放回草稿"),
  discard: L("Discard", "丢弃"),
});

/** `DeskError` codes from the conversation commands. */
export const DESK_ERRORS = Object.freeze({
  not_signed_in: L("Sign in with Feishu first.", "请先登录飞书。"),
  not_allowed: L(
    "This conversation is not available for this action. Refresh the conversation list.",
    "此会话不支持该操作，请刷新会话列表。",
  ),
  not_open: L("The conversation was closed or reloaded. Open it again.", "会话已关闭或已重新加载，请重新打开。"),
  stale: L("The account or view changed; nothing was applied.", "账号或视图已变化，未应用任何结果。"),
  invalid_input: L("The request was invalid.", "请求无效。"),
  "outbox.invalid_text": L("Write some text first (at most 20,000 bytes).", "请先输入文字（最多 20,000 字节）。"),
  "outbox.full": L("Too many messages are waiting. Remove finished ones first.", "等待中的消息过多，请先移除已完成的。"),
  "outbox.not_allowed": L("This message cannot be changed right now.", "此消息当前无法操作。"),
  "outbox.retry_limit": L("Retry limit reached. Check Feishu before writing it again.", "已达重试上限。请先在飞书确认，再决定是否重写。"),
  "outbox.not_found": L("This message is no longer in the list.", "此消息已不在列表中。"),
});

/** Words for a `DeskError` reply (`{ error, detail? }`). */
export function deskError(reply, lang) {
  if (reply?.error === "history") return historyError(reply.detail, lang);
  const key = reply?.error === "outbox" ? `outbox.${reply.detail}` : reply?.error;
  return pick(DESK_ERRORS[key] ?? DESK_ERRORS.invalid_input, lang);
}

/** Why a dictation did not fill the draft; null when it needs no words. */
export const DICTATION = Object.freeze({
  busy: L("The microphone is in use by another capture.", "麦克风正被其他录音占用。"),
  "no-destination": L("Select a conversation that can send text first.", "请先选择可发送文字的会话。"),
  failed: L("The microphone could not start.", "麦克风无法启动。"),
  "no-audio": L("No audio was captured.", "没有录到声音。"),
  "transcription-failed": L("Transcription failed; the draft is unchanged.", "转写失败，草稿未改变。"),
  stale: L("That dictation ended; start again.", "该次口述已结束，请重新开始。"),
});

export function dictationLine(reason, lang) {
  const entry = DICTATION[reason];
  return entry ? pick(entry, lang) : "";
}

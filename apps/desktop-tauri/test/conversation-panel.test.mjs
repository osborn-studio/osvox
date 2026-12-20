// T25-ui and T27 wiring: the Feishu conversation timeline and composer.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { createCaptureController } from "../src/capture/controller.js";
import { createConversationPanel } from "../src/context/conversation-panel.js";
import { COVERAGE, OUTBOX, deskError } from "../src/context/conversation.js";
import { STRINGS } from "../src/context/i18n.js";
import { FakeDocument } from "./helpers/fake-dom.mjs";

const GROUP = { id: "fc_group", kind: "group", name: "Team", canSend: true };
const DM = { id: "fc_dm", kind: "personal", name: "Feishu CLI", canSend: true };
const VIEW = { id: "fc_view", kind: "group", name: "Readers", canSend: false };
const ALICE = Object.freeze({ origin: "context", appId: "", tenantKey: "", userId: "sign-in-1" });

const item = (key, text, extra = {}) => ({
  key,
  eventId: null,
  source: "feishu",
  text,
  createdAtMs: 1760000000000,
  deleted: false,
  updated: false,
  placeholder: false,
  authorKind: "feishu_user",
  authorName: "Bob",
  status: null,
  ...extra,
});

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

/** Commands answer from `handlers` (value, function or deferred promise). */
function fakeInvoke(handlers = {}) {
  const calls = [];
  const invoke = async (command, args) => {
    calls.push([command, args]);
    const handler = handlers[command];
    if (typeof handler === "function") return handler(args);
    if (handler instanceof Error) throw handler;
    return handler ?? null;
  };
  invoke.calls = calls;
  invoke.of = (command) => calls.filter(([c]) => c === command).map(([, a]) => a);
  return invoke;
}

const ids = [
  "section", "title", "meta", "coverage", "close", "show", "loadEarlier", "timeline", "empty", "allLoaded",
  "outboxTitle", "outbox", "draft", "send", "dictate", "cancelDictation", "voiceStatus", "status",
  "recoveredTitle", "recovered",
];

function setup({ handlers = {}, capture = null, transcribe = async () => "spoken", lang = "en" } = {}) {
  const doc = new FakeDocument();
  const el = Object.fromEntries(ids.map((id) => [id, doc.createElement(id === "draft" ? "textarea" : "div")]));
  el.draft.value = "";
  const invoke = fakeInvoke(handlers);
  const phases = [];
  const panel = createConversationPanel({
    doc,
    invoke,
    el,
    lang: () => lang,
    capture: capture ?? fakeCapture(),
    transcribe,
    onDictation: (phase) => phases.push(phase),
  });
  panel.bindAccount(ALICE);
  panel.setConversations([GROUP, DM, VIEW]);
  return { doc, el, invoke, panel, phases };
}

function fakeCapture() {
  let phase = "idle";
  return {
    calls: [],
    async start(owner) {
      this.calls.push(["start", owner]);
      phase = "running";
      return { ok: true };
    },
    async stop(owner) {
      this.calls.push(["stop", owner]);
      phase = "idle";
      return { mode: "native", cancelled: false, audioBase64: "AAAA" };
    },
    async cancel() {
      this.calls.push(["cancel"]);
      phase = "idle";
      return true;
    },
    phase: () => phase,
    active: () => (phase === "running" ? { id: 1, owner: "draft" } : null),
  };
}

const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

function timeline(items, extra = {}) {
  return { conversationId: GROUP.id, generation: 1, coverage: "own_submissions_only", complete: false, items, ...extra };
}

test("selecting a conversation shows its messages oldest first, with the coverage line", async () => {
  const { el, invoke, panel } = setup({
    handlers: {
      context_conversation_open: timeline([item("m:2", "newer"), item("m:1", "older")]),
      context_conversation_more: timeline([item("m:2", "newer"), item("m:1", "older"), item("m:0", "oldest")], {
        complete: true,
      }),
      context_conversation_outbox: [],
    },
  });
  panel.select(GROUP.id);
  await settle();
  assert.equal(el.section.hidden, false);
  assert.equal(el.title.textContent, "Team");
  assert.equal(el.coverage.textContent, COVERAGE.own_submissions_only.en, "coverage is never implied");
  assert.deepEqual(el.timeline.children.map((n) => n.dataset.key), ["m:1", "m:2"]);
  assert.match(el.timeline.children[0].text, /Bob/);
  assert.equal(el.loadEarlier.hidden, false);
  assert.deepEqual(invoke.of("context_conversation_open"), [{ input: { conversationId: GROUP.id } }]);

  el.loadEarlier.click();
  await settle();
  assert.deepEqual(invoke.of("context_conversation_more"), [{ input: { conversationId: GROUP.id, generation: 1 } }]);
  assert.deepEqual(el.timeline.children.map((n) => n.dataset.key), ["m:0", "m:1", "m:2"]);
  assert.equal(el.loadEarlier.hidden, true);
  assert.equal(el.allLoaded.hidden, false);
});

test("deleted messages and placeholders show words, never a body; own turns are marked", async () => {
  const { el, panel } = setup({
    handlers: {
      context_conversation_open: timeline([
        item("m:3", null, { deleted: true }),
        item("m:2", null, { placeholder: true }),
        item("e:conv-1", "mine", { source: "submission", authorKind: "vox", eventId: "conv-1", status: "unknown" }),
      ]),
      context_conversation_outbox: [],
    },
  });
  panel.select(GROUP.id);
  await settle();
  const [own, placeholder, deleted] = el.timeline.children;
  assert.match(own.className, /own/);
  assert.match(own.text, new RegExp(OUTBOX["final.unknown"].en.split(" · ")[0]));
  assert.match(placeholder.text, /Not text/);
  assert.match(deleted.text, /deleted/);
  assert.equal(deleted.children[1].dataset.inert, "true");
});

test("a view-only conversation takes no text and no dictation", async () => {
  const { el, invoke, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(VIEW.id);
  await settle();
  assert.equal(el.draft.disabled, true);
  assert.equal(el.send.disabled, true);
  assert.equal(el.dictate.disabled, true);
  assert.match(el.meta.textContent, /view only/);
  el.send.click();
  el.dictate.click();
  await settle();
  assert.deepEqual(invoke.of("context_conversation_send"), []);
});

test("Send passes only the conversation and text; the draft clears only if unchanged", async () => {
  const sent = deferred();
  let entries = [];
  const { el, invoke, panel } = setup({
    handlers: {
      context_conversation_open: timeline([]),
      context_conversation_outbox: () => entries,
      context_conversation_send: () => sent.promise,
    },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "hello team";
  el.draft.dispatch("input");
  el.send.click();
  await settle();
  assert.deepEqual(invoke.of("context_conversation_send"), [{ input: { conversationId: GROUP.id, text: "hello team" } }]);
  assert.equal(el.send.disabled, true, "one send at a time");
  el.send.click();
  await settle();
  assert.equal(invoke.of("context_conversation_send").length, 1);
  entries = [{ eventId: "ob_1", conversationId: GROUP.id, text: "hello team", state: "posting", status: null, driving: true }];
  sent.resolve(entries[0]);
  await settle();
  assert.equal(el.draft.value, "");
  assert.equal(el.outbox.children.length, 1);
  assert.match(el.outbox.children[0].text, new RegExp(OUTBOX.posting.en));
  assert.equal(el.outbox.children[0].all().some((n) => n.dataset?.role), false, "no actions while driven");

  // A draft edited while the send was in flight is kept.
  const second = deferred();
  const { el: el2, panel: panel2 } = setup({
    handlers: {
      context_conversation_open: timeline([]),
      context_conversation_outbox: [],
      context_conversation_send: () => second.promise,
    },
  });
  panel2.select(GROUP.id);
  await settle();
  el2.draft.value = "first";
  el2.draft.dispatch("input");
  el2.send.click();
  el2.draft.value = "first and more";
  el2.draft.dispatch("input");
  second.resolve({});
  await settle();
  assert.equal(el2.draft.value, "first and more");
});

test("outbox entries offer only safe actions, and ones the history shows are not listed twice", async () => {
  const entries = [
    { eventId: "ob_1", conversationId: GROUP.id, text: "lost reply", state: "not_confirmed", status: null, driving: false },
    { eventId: "ob_2", conversationId: GROUP.id, text: "checking", state: "accepted", status: "pending", driving: false },
    { eventId: "ob_3", conversationId: GROUP.id, text: "conflict", state: "conflict", status: null, driving: false },
    { eventId: "conv-1", conversationId: GROUP.id, text: "shown", state: "final", status: "sent", driving: false },
  ];
  const { el, invoke, panel } = setup({
    handlers: {
      context_conversation_open: timeline([
        item("e:conv-1", "shown", { source: "submission", authorKind: "vox", eventId: "conv-1", status: "sent" }),
      ]),
      context_conversation_outbox: () => entries,
    },
  });
  panel.select(GROUP.id);
  await settle();
  const rows = el.outbox.children;
  assert.deepEqual(rows.map((r) => r.dataset.eventId), ["ob_1", "ob_2", "ob_3"]);
  const roles = (row) => row.all().map((n) => n.dataset?.role).filter(Boolean);
  assert.deepEqual(roles(rows[0]), ["retry", "dismiss"]);
  assert.deepEqual(roles(rows[1]), ["retry", "dismiss"], "accepted: check delivery again");
  assert.match(rows[1].text, /Check delivery again/);
  assert.deepEqual(roles(rows[2]), ["dismiss"], "a conflict is never resent");
  rows[0].all().find((n) => n.dataset?.role === "retry").click();
  rows[2].all().find((n) => n.dataset?.role === "dismiss").click();
  await settle();
  assert.deepEqual(invoke.of("context_conversation_retry"), [{ input: { eventId: "ob_1" } }]);
  assert.deepEqual(invoke.of("context_conversation_dismiss"), [{ input: { eventId: "ob_3" } }]);
});

test("hide drops the shown messages in the page and Rust, keeps the draft, and ignores a late page", async () => {
  const late = deferred();
  const { el, invoke, panel } = setup({
    handlers: { context_conversation_open: () => late.promise, context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  el.draft.value = "keep me";
  el.draft.dispatch("input");
  panel.hide();
  late.resolve(timeline([item("m:1", "secret group text")]));
  await settle();
  assert.equal(el.timeline.children.length, 0);
  assert.ok(!el.section.text.includes("secret group text"));
  assert.ok(invoke.of("context_conversation_close").length >= 1);
  assert.equal(el.draft.value, "keep me");
  assert.equal(el.show.hidden, false, "the user can show them again");
});

test("clear (sign-out) drops the draft, recoveries and selection, and cancels a dictation", async () => {
  const capture = fakeCapture();
  const { el, panel, phases } = setup({
    capture,
    handlers: { context_conversation_open: timeline([item("m:1", "text")]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "unsent";
  el.draft.dispatch("input");
  panel.select(DM.id); // the typed draft becomes a recovery for Team
  await settle();
  el.dictate.click();
  await settle();
  assert.deepEqual(capture.calls[0], ["start", "draft"]);
  panel.clear();
  await settle();
  assert.equal(el.section.hidden, true);
  assert.equal(el.draft.value, "");
  assert.equal(el.recovered.children.length, 0);
  assert.equal(panel.draft, "");
  assert.ok(capture.calls.some(([c]) => c === "cancel"));
  assert.equal(phases.at(-1), "idle");
});

test("dictation fills only the draft it was started for; a switch keeps it as a recovery", async () => {
  const transcript = deferred();
  const capture = fakeCapture();
  const { el, panel, phases } = setup({
    capture,
    transcribe: () => transcript.promise,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.dictate.click();
  await settle();
  assert.equal(el.dictate.dataset.voiceState, "listening");
  assert.equal(el.send.disabled, true, "no sending while dictating");
  assert.match(el.voiceStatus.textContent, /only/);
  el.dictate.click(); // stop
  await settle();
  assert.equal(el.dictate.dataset.voiceState, "transcribing");
  panel.select(DM.id);
  transcript.resolve("for the team");
  await settle();
  assert.equal(el.draft.value, "", "never into another conversation");
  assert.equal(el.recovered.children.length, 1);
  assert.match(el.recovered.children[0].text, /For Team/);
  assert.match(el.recovered.children[0].text, /for the team/);
  assert.deepEqual(phases, ["listening", "transcribing", "idle"]);

  panel.select(GROUP.id);
  await settle();
  const use = el.recovered.children[0].all().find((n) => n.dataset?.role === "use");
  use.click();
  assert.equal(el.draft.value, "for the team");
  assert.equal(el.recovered.children.length, 0);
});

test("a late transcript after sign-out and a new sign-in is refused", async () => {
  const transcript = deferred();
  const { el, panel } = setup({
    transcribe: () => transcript.promise,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.dictate.click();
  await settle();
  el.dictate.click();
  await settle();
  panel.bindAccount(null);
  panel.bindAccount({ ...ALICE, userId: "sign-in-2" });
  panel.setConversations([GROUP]);
  panel.select(GROUP.id);
  transcript.resolve("previous sign-in");
  await settle();
  assert.equal(el.draft.value, "");
  assert.equal(el.recovered.children.length, 0);
});

test("a conversation that left the list or lost sending keeps its draft as a recovery", async () => {
  const { el, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "draft for team";
  el.draft.dispatch("input");
  panel.setConversations([{ ...GROUP, canSend: false }, DM]);
  assert.equal(el.draft.value, "");
  assert.equal(el.draft.disabled, true);
  assert.match(el.recovered.children[0].text, /draft for team/);
  assert.equal(
    el.recovered.children[0].all().some((n) => n.dataset?.role === "use"),
    false,
    "cannot be put back into a view-only conversation",
  );
  panel.setConversations([DM]);
  assert.equal(el.section.hidden, true);
});

test("a dictation cancelled while the microphone starts leaves nothing running", async () => {
  const started = deferred();
  const calls = [];
  const capture = {
    start: () => started.promise,
    stop: async () => null,
    cancel: async () => {
      calls.push("cancel");
      return true;
    },
    phase: () => "running",
    active: () => ({ id: 7, owner: "draft" }),
  };
  const { el, panel } = setup({
    capture,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.dictate.click();
  await settle();
  assert.equal(el.dictate.dataset.voiceState, "starting");
  el.dictate.click(); // a second click while starting cancels
  await settle();
  started.resolve({ ok: true });
  await settle();
  assert.equal(el.dictate.dataset.voiceState, "idle");
  assert.deepEqual(calls, ["cancel"], "the started capture is cancelled, not left running");
});

test("the Stop control never takes a draft dictation; Rust sees the window owner", async () => {
  const seen = [];
  const invoke = async (command, args) => {
    seen.push([command, args]);
    if (command === "start_native_capture") return { sessionId: 1, recording: true };
    if (command === "stop_native_capture") return { audioBase64: "AAAA", mimeType: "audio/wav" };
    return null;
  };
  const capture = createCaptureController({ invoke, fallback: {} });
  assert.equal((await capture.start("draft")).ok, true);
  assert.deepEqual(seen[0], ["start_native_capture", { deviceName: null, owner: "ui" }]);
  assert.equal(await capture.stop("any"), null, "the Stop control leaves it alone");
  assert.equal(await capture.stop("ui"), null, "so does the window's record button");
  assert.equal(capture.phase(), "running");
  const audio = await capture.stop("draft");
  assert.equal(audio.audioBase64, "AAAA");
  assert.equal((await capture.start("hotkey")).ok, true);
  assert.equal(seen.at(-1)[1].owner, "hotkey");
  assert.ok(await capture.stop("any"), "other captures still stop from the Stop control");
});

test("errors are words from codes, never server text", () => {
  assert.match(deskError({ error: "not_allowed" }, "en"), /not available/);
  assert.match(deskError({ error: "outbox", detail: "retry_limit" }, "zh"), /重试上限/);
  assert.match(deskError({ error: "history", detail: "read_limit" }, "en"), /Too many pages/);
  assert.match(deskError("<b>boom</b>", "en"), /invalid/);
});

test("the page has the conversation section, translated labels and main-window-only commands", () => {
  const html = readFileSync(new URL("../src/index.html", import.meta.url), "utf8");
  for (const id of [
    "conversation-section", "conversation-title", "conversation-meta", "conversation-coverage", "conversation-close",
    "conversation-show", "conversation-load-earlier", "conversation-timeline", "conversation-empty",
    "conversation-all-loaded", "conversation-outbox-title", "conversation-outbox", "conversation-draft",
    "conversation-send", "conversation-dictate", "conversation-cancel-dictation", "conversation-voice-status",
    "conversation-status", "conversation-recovered-title", "conversation-recovered",
  ]) {
    assert.match(html, new RegExp(`id="${id}"`), id);
  }
  for (const key of html.matchAll(/data-i18n="(conversation\.[^"]+)"/g)) {
    assert.ok(STRINGS[key[1]], key[1]);
    assert.ok(STRINGS[key[1]].zh, `${key[1]} zh`);
  }
  const main = JSON.parse(readFileSync(new URL("../src-tauri/capabilities/main.json", import.meta.url), "utf8"));
  for (const command of ["open", "more", "close", "send", "retry", "outbox", "dismiss"]) {
    assert.ok(main.permissions.includes(`allow-context-conversation-${command}`), command);
  }
});

test("a send answered after hide() still clears the sent text and frees Send", async () => {
  const sent = deferred();
  const { el, panel } = setup({
    handlers: {
      context_conversation_open: timeline([]),
      context_conversation_outbox: [],
      context_conversation_send: () => sent.promise,
    },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "once only";
  el.draft.dispatch("input");
  el.send.click();
  await settle();
  panel.hide();
  sent.resolve({});
  await settle();
  assert.equal(el.draft.value, "", "the sent text cannot be sent a second time by accident");
  assert.equal(el.send.disabled, false);
});

test("only the Send button sends: no keyboard shortcut, even outside IME composition", async () => {
  const { el, invoke, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [], context_conversation_send: {} },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "draft";
  el.draft.dispatch("input");
  for (const event of [
    { key: "Enter", ctrlKey: true },
    { key: "Enter", metaKey: true },
    { key: "Enter", ctrlKey: true, isComposing: true },
    { key: "Enter" },
  ]) {
    el.draft.dispatch("keydown", { ...event, preventDefault() {} });
  }
  await settle();
  assert.deepEqual(invoke.of("context_conversation_send"), []);
  assert.equal(el.draft.listeners.has("keydown"), false);
});

test("hide() also drops sent text in the outbox until the conversation is shown again", async () => {
  const entries = [{ eventId: "ob_1", conversationId: GROUP.id, text: "sent words", state: "final", status: "sent", driving: false }];
  const { el, invoke, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: () => entries },
  });
  panel.select(GROUP.id);
  await settle();
  assert.match(el.outbox.text, /sent words/);
  panel.hide();
  await settle();
  assert.equal(el.outbox.children.length, 0);
  const reads = invoke.of("context_conversation_outbox").length;
  await panel.outboxChanged();
  assert.equal(invoke.of("context_conversation_outbox").length, reads, "no outbox text is read while hidden");
  assert.ok(!el.section.text.includes("sent words"));
  el.show.click();
  await settle();
  assert.match(el.outbox.text, /sent words/);
});

test("a refused start never touches the HUD; another control's cancel ends the dictation", async () => {
  const busy = { ...fakeCapture(), start: async () => ({ ok: false, reason: "busy" }) };
  const { el, panel, phases } = setup({
    capture: busy,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.dictate.click();
  await settle();
  assert.deepEqual(phases, [], "the hotkey's HUD stays as it is");
  assert.match(el.voiceStatus.textContent, /in use/);

  const capture = fakeCapture();
  const second = setup({
    capture,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  second.panel.select(GROUP.id);
  await settle();
  second.el.dictate.click();
  await settle();
  assert.equal(second.el.dictate.dataset.voiceState, "listening");
  await capture.cancel(); // Esc in the window
  second.panel.captureEnded();
  await settle();
  assert.equal(second.el.dictate.dataset.voiceState, "idle");
  assert.equal(second.el.send.disabled, false);
  assert.deepEqual(second.phases, ["listening", "idle"]);
});

test("after an exhausted restart the page offers to show the messages again", async () => {
  const { el, panel } = setup({
    handlers: {
      context_conversation_open: timeline([item("m:1", "old")]),
      context_conversation_outbox: [],
      context_conversation_more: () => {
        throw { error: "history", detail: "restart" };
      },
    },
  });
  panel.select(GROUP.id);
  await settle();
  el.loadEarlier.click();
  await settle();
  assert.equal(el.timeline.children.length, 0);
  assert.equal(el.show.hidden, false);
  assert.equal(el.loadEarlier.hidden, true);
});

test("switching during a send recovers only failed sends and never clears a new draft", async () => {
  for (const success of [true, false]) {
    const sent = deferred();
    const { el, panel } = setup({
      handlers: {
        context_conversation_open: timeline([]),
        context_conversation_outbox: [],
        context_conversation_send: () => sent.promise,
      },
    });
    panel.select(GROUP.id);
    await settle();
    el.draft.value = "original message";
    el.draft.dispatch("input");
    el.send.click();
    panel.select(DM.id);
    panel.hide();
    assert.equal(el.recovered.children.length, 0);
    el.draft.value = "new draft";
    el.draft.dispatch("input");
    if (success) sent.resolve({});
    else sent.reject({ error: "not_allowed" });
    await settle();
    assert.equal(el.draft.value, "new draft");
    assert.equal(el.send.disabled, false);
    assert.equal(el.recovered.children.length, success ? 0 : 1);
    if (!success) assert.match(el.recovered.children[0].text, /original message/);
  }
});

test("a late outbox read cannot put sent text back after hide", async () => {
  const read = deferred();
  const { el, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: () => read.promise },
  });
  panel.select(GROUP.id);
  await settle();
  panel.hide();
  read.resolve([{ eventId: "ob_1", conversationId: GROUP.id, text: "prior message", state: "final", status: "sent" }]);
  await settle();
  panel.render();
  assert.equal(el.outbox.children.length, 0);
});

test("a refresh to read-only removes retry while still allowing receipt checks", async () => {
  const entries = ["not_confirmed", "accepted"].map((state) => ({
    eventId: state, state, conversationId: GROUP.id, text: "pending", driving: false,
  }));
  const { el, panel } = setup({
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: entries },
  });
  panel.select(GROUP.id);
  await settle();
  panel.setConversations([{ ...GROUP, canSend: false }]);
  const retry = (row) => row.all().some((n) => n.dataset?.role === "retry");
  assert.deepEqual(el.outbox.children.map(retry), [false, true]);
});

test("hiding the dictation controls stops capture without sending or losing the typed draft", async () => {
  const capture = fakeCapture();
  const { el, invoke, panel } = setup({
    capture,
    handlers: { context_conversation_open: timeline([]), context_conversation_outbox: [] },
  });
  panel.select(GROUP.id);
  await settle();
  el.draft.value = "still editing";
  el.draft.dispatch("input");
  el.dictate.click();
  await settle();
  panel.hide();
  await settle();
  assert.equal(capture.phase(), "idle");
  assert.equal(el.draft.value, "still editing");
  assert.equal(el.send.disabled, false);
  assert.deepEqual(invoke.of("context_conversation_send"), []);
});

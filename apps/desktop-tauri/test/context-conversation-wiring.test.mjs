// T25-ui wiring: the real initContextUi with an on-demand fake document.
// Sign-in, discovery, opening a conversation, sending, hiding and signing out
// reach the conversation commands exactly as the panel tests expect.
import assert from "node:assert/strict";
import test from "node:test";

import { OUTBOX_EVENT, initContextUi } from "../src/context/ui.js";
import { FakeDocument, FakeElement, memoryStorage } from "./helpers/fake-dom.mjs";

class PageElement extends FakeElement {
  querySelectorAll(selector) {
    return selector === "*" ? super.querySelectorAll(selector) : [];
  }
}

class PageDocument extends FakeDocument {
  constructor() {
    super();
    this.nodes = new Map();
    this.listeners = new Map();
    this.visibilityState = "visible";
    this.documentElement = this.createElement("html");
    this.defaultView = { addEventListener: () => {}, navigator: { clipboard: { writeText: async () => {} } } };
  }
  createElement(tagName) {
    return new PageElement(this, tagName);
  }
  getElementById(id) {
    if (!this.nodes.has(id)) {
      const node = this.createElement(id.includes("draft") || id.includes("text") ? "textarea" : "div");
      node.value = "";
      this.nodes.set(id, node);
    }
    return this.nodes.get(id);
  }
  querySelector(selector) {
    return this.getElementById(selector);
  }
  querySelectorAll() {
    return [];
  }
  addEventListener(type, handler) {
    this.listeners.set(type, [...(this.listeners.get(type) ?? []), handler]);
  }
  dispatch(type) {
    for (const handler of this.listeners.get(type) ?? []) handler({});
  }
}

const GROUP = { id: "fc_BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB", kind: "group", name: "Team", canSend: true };
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

test("sign-in, discovery, open, send, hide and sign-out reach the conversation commands", async () => {
  const doc = new PageDocument();
  let signedIn = true;
  const calls = [];
  const listeners = new Map();
  const invoke = async (command, args) => {
    calls.push([command, args]);
    switch (command) {
      case "context_session_summary":
        return { configured: false, signedIn, destinations: [], signInAvailable: true, displayName: "Alice" };
      case "context_conversations":
        return { conversations: [GROUP], omitted: 0 };
      case "context_conversation_open":
        return {
          conversationId: GROUP.id,
          generation: 1,
          coverage: "shared_since_policy",
          complete: true,
          items: [
            {
              key: "m:om_1",
              eventId: null,
              source: "feishu",
              text: "group message",
              createdAtMs: 1760000000000,
              deleted: false,
              updated: false,
              placeholder: false,
              authorKind: "feishu_user",
              authorName: "Bob",
              status: null,
            },
          ],
        };
      case "context_conversation_outbox":
        return [];
      case "context_conversation_send":
        return { eventId: "ob_1", conversationId: GROUP.id, text: args.input.text, state: "queued", status: null, driving: true };
      case "context_sign_out":
        signedIn = false;
        return { serverConfirmed: true, storeCleared: true };
      case "context_diagnostics":
        throw new Error("not needed");
      default:
        return null;
    }
  };
  const listen = (event, handler) => listeners.set(event, handler);
  initContextUi({ document: doc, invoke, listen, storage: memoryStorage(), onAgentSubmit: async () => {} });
  await settle();
  await settle();

  const list = doc.getElementById("context-conversations");
  assert.equal(list.children.length, 1);
  const pick = list.children[0].children[0];
  assert.equal(pick.className, "conversation-pick");
  assert.equal(pick.getAttribute("aria-pressed"), "false");
  pick.click();
  await settle();
  assert.equal(list.children[0].children[0].getAttribute("aria-pressed"), "true");
  const section = doc.getElementById("conversation-section");
  assert.equal(section.hidden, false);
  assert.match(doc.getElementById("conversation-timeline").text, /group message/);

  const draft = doc.getElementById("conversation-draft");
  draft.value = "hello";
  draft.dispatch("input");
  doc.getElementById("conversation-send").click();
  await settle();
  assert.deepEqual(
    calls.filter(([c]) => c === "context_conversation_send").map(([, a]) => a),
    [{ input: { conversationId: GROUP.id, text: "hello" } }],
  );
  assert.ok(listeners.has(OUTBOX_EVENT), "outbox events refresh the list");
  const before = calls.filter(([c]) => c === "context_conversation_outbox").length;
  listeners.get(OUTBOX_EVENT)({ payload: { eventId: "ob_1" } });
  await settle();
  assert.equal(calls.filter(([c]) => c === "context_conversation_outbox").length, before + 1);

  // Hidden or locked: the messages go, in the page and in Rust.
  doc.visibilityState = "hidden";
  doc.dispatch("visibilitychange");
  await settle();
  assert.equal(doc.getElementById("conversation-timeline").children.length, 0);
  assert.ok(calls.some(([c]) => c === "context_conversation_close"));

  doc.getElementById("conversation-close").click();
  assert.equal(list.children[0].children[0].getAttribute("aria-pressed"), "false");
  doc.visibilityState = "visible";
  list.children[0].children[0].click();
  await settle();
  draft.value = "unsent";
  draft.dispatch("input");
  doc.getElementById("context-sign-out").click();
  await settle();
  assert.equal(section.hidden, true);
  assert.equal(draft.value, "", "sign-out drops the conversation draft");
  assert.equal(list.children.length, 0);
});

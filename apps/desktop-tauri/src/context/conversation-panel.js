// Feishu conversation timeline and composer in the right panel (T25-ui,
// T27 wiring). Rust owns paging, the outbox and what may be opened or sent;
// this module renders what the commands return and keeps the draft in the
// T27 draft box, so a voice draft lands only in the conversation it was
// started for. Nothing is sent without the Send button.
//
// - hide() (panel collapsed, window hidden or locked) drops the shown
//   messages, in the page and in Rust; the draft stays.
// - clear() (sign-out, account end) drops everything, drafts included, and
//   cancels a dictation; late replies of either are ignored.
import { createConversationDictation, createConversationDraftBox } from "./conversation-draft.js";
import {
  PANEL,
  canRetry,
  coverageLine,
  deskError,
  dictationLine,
  outboxLine,
  submissionLine,
} from "./conversation.js";
import { scrub } from "./private-panel.js";
import { pick } from "./status-copy.js";

const AUTHOR = Object.freeze({
  feishu_user: "someone",
  feishu_app: "app",
  feishu_anonymous: "anonymous",
  feishu_unknown: "someone",
});

function stamp(ms) {
  const date = new Date(ms);
  const two = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())} ${two(date.getHours())}:${two(date.getMinutes())}`;
}

export function createConversationPanel({
  doc, invoke, el, lang, capture, transcribe, onDictation = () => {}, onClose = () => {},
}) {
  const box = createConversationDraftBox();
  const dictation = createConversationDictation({ box, capture, transcribe, owner: "draft" });
  // Bumped by hide() and clear(): replies for the shown view are dropped.
  let epoch = 0;
  // A pending send survives hide(), but never a change of account.
  let pendingSend = null;
  let conversations = [];
  let selected = null;
  let timeline = null;
  let entries = [];
  let loading = false;
  // After hide(): sent text in the outbox is not shown again until the user
  // opens the conversation; Rust keeps the entries for retries.
  let veiled = false;
  // "idle" | "starting" | "listening" | "transcribing"
  let voice = "idle";
  // Lines as functions of the language, so a switch re-translates them.
  let status = null;
  let voiceNote = null;

  const say = (fn) => {
    status = fn;
    el.status.textContent = fn ? fn(lang()) : "";
  };
  const sayVoice = (fn) => {
    voiceNote = fn;
    el.voiceStatus.textContent = fn ? fn(lang()) : "";
  };
  const words = (key, vars = {}) =>
    pick(PANEL[key], lang()).replace(/\{(\w+)\}/g, (_, name) => String(vars[name] ?? ""));

  function button(label, role, onClick, className = "text-button") {
    const node = doc.createElement("button");
    node.type = "button";
    node.className = className;
    node.textContent = label;
    node.dataset.role = role;
    node.addEventListener("click", onClick);
    return node;
  }

  // ---------------------------------------------------------- timeline

  function itemRow(item) {
    const row = doc.createElement("li");
    const own = item.source === "submission" || item.authorKind === "vox";
    row.className = own ? "conversation-turn own" : "conversation-turn";
    row.dataset.key = item.key;
    const meta = doc.createElement("small");
    meta.className = "inline-note";
    const author = own ? words("you") : item.authorName || words(AUTHOR[item.authorKind] ?? "someone");
    const parts = [author];
    const when = doc.createElement("span");
    when.className = "mono-copy";
    when.textContent = stamp(item.createdAtMs);
    if (item.updated && !item.deleted) parts.push(words("edited"));
    if (item.status) parts.push(submissionLine(item.status, lang()));
    meta.textContent = `${parts.join(" · ")} · `;
    meta.append(when);
    const body = doc.createElement("p");
    body.className = "conversation-text";
    if (item.deleted) body.textContent = words("deleted");
    else if (item.placeholder) body.textContent = words("placeholder");
    else body.textContent = item.text ?? "";
    if (item.deleted || item.placeholder) body.dataset.inert = "true";
    row.append(meta, body);
    return row;
  }

  function entryRow(entry) {
    const row = doc.createElement("li");
    row.className = "conversation-turn own pending";
    row.dataset.eventId = entry.eventId;
    const meta = doc.createElement("small");
    meta.className = "inline-note";
    meta.textContent = `${words("you")} · ${outboxLine(entry, lang())}`;
    const body = doc.createElement("p");
    body.className = "conversation-text";
    body.textContent = entry.text;
    row.append(meta, body);
    const event = entry.eventId;
    if (!entry.driving && ((selected.canSend && canRetry(entry)) || entry.state === "accepted")) {
      row.append(
        button(words(entry.state === "accepted" ? "checkAgain" : "retry"), "retry", () => retry(event)),
      );
    }
    if (!entry.driving && entry.state !== "posting") {
      row.append(button(words("dismiss"), "dismiss", () => dismiss(event)));
    }
    return row;
  }

  function recoveredRow(recovered) {
    const row = doc.createElement("li");
    row.className = "conversation-recovered";
    const meta = doc.createElement("small");
    meta.className = "inline-note";
    meta.textContent = words("recoveredFrom", { name: recovered.name });
    const body = doc.createElement("p");
    body.className = "conversation-text";
    body.textContent = recovered.text;
    row.append(meta, body);
    const id = recovered.id;
    if (selected?.canSend && selected.id === recovered.conversationId) {
      row.append(button(words("useRecovered"), "use", () => useRecovered(id)));
    }
    row.append(button(words("discard"), "discard", () => discardRecovered(id)));
    return row;
  }

  function render() {
    const l = lang();
    el.section.hidden = !selected;
    if (!selected) {
      el.draft.value = "";
      el.title.textContent = "";
      el.meta.textContent = "";
      el.coverage.textContent = "";
      for (const node of [...el.timeline.children, ...el.outbox.children, ...el.recovered.children]) scrub(node);
      el.timeline.replaceChildren();
      el.outbox.replaceChildren();
      el.recovered.replaceChildren();
      return;
    }
    el.title.textContent = selected.name;
    el.meta.textContent = [
      words(selected.kind === "personal" ? "personal" : "group"),
      words(selected.canSend ? "canSend" : "viewOnly"),
    ].join(" · ");
    el.coverage.textContent = timeline?.coverage ? coverageLine(timeline.coverage, l) : "";
    for (const node of el.timeline.children) scrub(node);
    const items = timeline ? [...timeline.items].reverse() : [];
    el.timeline.replaceChildren(...items.map(itemRow));
    el.empty.hidden = !timeline || items.length > 0;
    el.loadEarlier.hidden = !timeline || timeline.complete;
    el.loadEarlier.disabled = loading;
    el.allLoaded.hidden = !timeline || !timeline.complete || items.length === 0;
    el.show.hidden = Boolean(timeline) || loading;
    // Entries the history already shows are not listed twice.
    const shown = new Set(items.map((i) => i.eventId).filter(Boolean));
    const pending = veiled ? [] : entries.filter((e) => !shown.has(e.eventId));
    for (const node of el.outbox.children) scrub(node);
    el.outbox.replaceChildren(...pending.map(entryRow));
    el.outboxTitle.hidden = pending.length === 0;

    if (el.draft.value !== box.draft) el.draft.value = box.draft;
    el.draft.disabled = !selected.canSend;
    el.send.disabled = !selected.canSend || Boolean(pendingSend) || voice !== "idle";
    el.send.textContent = words(pendingSend ? "sending" : "send");
    el.dictate.disabled = !selected.canSend || voice === "transcribing";
    el.dictate.textContent = words(voice === "idle" ? "dictate" : voice === "starting" ? "cancelDictation" : "stop");
    el.dictate.dataset.voiceState = voice;
    el.dictate.setAttribute("aria-pressed", String(voice !== "idle"));
    el.cancelDictation.hidden = voice === "idle";
    const recovered = box.recoveredDrafts.filter((r) => r.id !== pendingSend?.recoveryId);
    for (const node of el.recovered.children) scrub(node);
    el.recovered.replaceChildren(...recovered.map(recoveredRow));
    el.recoveredTitle.hidden = recovered.length === 0;
    if (status) el.status.textContent = status(l);
    if (voiceNote) el.voiceStatus.textContent = voiceNote(l);
  }

  async function open() {
    if (!selected) return;
    const mine = epoch;
    const id = selected.id;
    loading = true;
    timeline = null;
    veiled = false;
    say(() => words("loading"));
    render();
    try {
      const dto = await invoke("context_conversation_open", { input: { conversationId: id } });
      if (mine !== epoch || selected?.id !== id) return;
      timeline = dto;
      say(null);
    } catch (error) {
      if (mine === epoch && selected?.id === id) say((l) => deskError(error, l));
    } finally {
      if (mine === epoch && selected?.id === id) loading = false;
    }
    await refreshOutbox();
    render();
  }

  async function loadEarlier() {
    if (!selected || !timeline || loading) return;
    const mine = epoch;
    const id = selected.id;
    loading = true;
    render();
    try {
      const dto = await invoke("context_conversation_more", {
        input: { conversationId: id, generation: timeline.generation },
      });
      if (mine !== epoch || selected?.id !== id) return;
      timeline = dto;
      say(null);
    } catch (error) {
      if (mine === epoch && selected?.id === id) {
        say((l) => deskError(error, l));
        // The traversal is gone in Rust: offer to show the messages again
        // instead of paging a generation that no longer exists.
        if (error?.error === "not_open" || (error?.error === "history" && error.detail === "restart")) {
          timeline = null;
        }
      }
    } finally {
      if (mine === epoch && selected?.id === id) loading = false;
    }
    render();
  }

  async function refreshOutbox() {
    if (!selected || veiled) return;
    const mine = epoch;
    const id = selected.id;
    try {
      const list = await invoke("context_conversation_outbox", { input: { conversationId: id } });
      if (mine !== epoch || selected?.id !== id) return;
      entries = list;
    } catch {
      // Keep the last known list; the next event or action reads it again.
    }
    render();
  }

  // ---------------------------------------------------------- sending

  async function send() {
    if (!selected?.canSend || Boolean(pendingSend) || voice !== "idle") return;
    const text = box.draft;
    if (!text.trim()) return;
    const id = selected.id;
    const mine = { id, text, recoveryId: null };
    pendingSend = mine;
    render();
    try {
      await invoke("context_conversation_send", { input: { conversationId: id, text } });
      if (mine !== pendingSend) return;
      // A switch or revocation may have moved this exact draft to recoveries.
      if (mine.recoveryId !== null) box.discardRecovery(mine.recoveryId);
      else if (selected?.id === id && box.draft === text) box.draft = "";
      if (selected?.id === id) say(null);
    } catch (error) {
      if (mine !== pendingSend) return;
      if (selected?.id === id) say((l) => deskError(error, l));
    } finally {
      if (mine === pendingSend) pendingSend = null;
    }
    render();
    await refreshOutbox();
  }

  async function retry(eventId) {
    const mine = epoch;
    try {
      await invoke("context_conversation_retry", { input: { eventId } });
    } catch (error) {
      if (mine === epoch) say((l) => deskError(error, l));
    }
    await refreshOutbox();
  }

  async function dismiss(eventId) {
    const mine = epoch;
    try {
      await invoke("context_conversation_dismiss", { input: { eventId } });
    } catch (error) {
      if (mine === epoch) say((l) => deskError(error, l));
    }
    await refreshOutbox();
  }

  // ---------------------------------------------------------- dictation

  // Each dictation has a ticket: a late answer of an earlier one changes nothing.
  let voiceTicket = 0;

  // The shared HUD is told only about a capture this dictation holds, so a
  // refused start never hides another owner's HUD.
  let hud = false;
  function hudPhase(phase) {
    if (phase === "idle") {
      if (hud) onDictation("idle");
      hud = false;
      return;
    }
    hud = true;
    onDictation(phase);
  }

  function endVoice(note) {
    voice = "idle";
    hudPhase("idle");
    sayVoice(note);
    render();
  }

  async function toggleDictation() {
    if (voice === "starting") {
      await cancelDictation();
      return;
    }
    if (voice === "idle") {
      const ticket = ++voiceTicket;
      voice = "starting";
      sayVoice(() => words("listening"));
      render();
      const result = await dictation.start();
      if (ticket !== voiceTicket) return;
      if (result.ok) {
        voice = "listening";
        hudPhase("listening");
        render();
      } else {
        endVoice(result.reason === "cancelled" ? null : (l) => dictationLine(result.reason, l));
      }
      return;
    }
    if (voice !== "listening") return;
    const ticket = voiceTicket;
    voice = "transcribing";
    sayVoice(() => words("transcribing"));
    hudPhase("transcribing");
    render();
    const result = await dictation.stop();
    if (ticket !== voiceTicket) return;
    endVoice(
      result.ok
        ? () => words("dictationDone")
        : result.reason === "cancelled"
          ? null
          : (l) => dictationLine(result.reason, l),
    );
  }

  async function cancelDictation() {
    if (voice === "idle") return;
    voiceTicket += 1;
    endVoice(null);
    await dictation.cancel();
  }

  function useRecovered(id) {
    const recovered = box.recoveredDrafts.find((r) => r.id === id);
    if (!recovered || selected?.id !== recovered.conversationId || !selected.canSend) return;
    box.draft = box.draft === "" ? recovered.text : `${box.draft}\n${recovered.text}`;
    box.discardRecovery(id);
    render();
  }

  function discardRecovered(id) {
    box.discardRecovery(id);
    render();
  }

  // ---------------------------------------------------------- lifecycle

  /** The signed-in account (an opaque value per sign-in), or null. */
  function bindAccount(account) {
    const before = box.identity;
    box.bind(account);
    if (box.identity !== before) {
      // Another account (or none): nothing of the previous one stays.
      if (voice !== "idle") cancelDictation();
      epoch += 1;
      pendingSend = null;
      conversations = [];
      loading = false;
      say(null);
      sayVoice(null);
      selected = null;
      timeline = null;
      entries = [];
    }
    render();
  }

  /** Leaving a conversation keeps its typed draft as a recovery. */
  function keepDraft() {
    if (!selected) return;
    const pending =
      pendingSend?.id === selected.id && pendingSend.recoveryId === null && box.draft === pendingSend.text;
    const recoveryId = box.revoke(selected.id);
    if (pending) pendingSend.recoveryId = recoveryId;
  }

  /** The latest discovery; a conversation that left it or lost sending keeps its draft as a recovery. */
  function setConversations(list) {
    conversations = list;
    if (selected) {
      const updated = list.find((c) => c.id === selected.id) ?? null;
      if (!updated?.canSend) stopHiddenCapture();
      if (!updated || updated.canSend !== selected.canSend) keepDraft();
      if (!updated) {
        selected = null;
        timeline = null;
        entries = [];
        epoch += 1;
      } else {
        selected = { id: updated.id, name: updated.name, kind: updated.kind, canSend: updated.canSend };
        box.select(selected);
      }
    }
    render();
  }

  function select(id) {
    const conversation = conversations.find((c) => c.id === id);
    if (!conversation) return;
    if (selected?.id === id) {
      if (!timeline && !loading) open();
      return;
    }
    epoch += 1;
    invoke("context_conversation_close").catch(() => {});
    keepDraft();
    selected = { id: conversation.id, name: conversation.name, kind: conversation.kind, canSend: conversation.canSend };
    box.select(selected);
    entries = [];
    say(null);
    sayVoice(null);
    open();
  }

  // Do not leave the microphone running when its Stop control disappears.
  function stopHiddenCapture() {
    if (voice === "starting" || voice === "listening") cancelDictation();
  }

  function close() {
    stopHiddenCapture();
    epoch += 1;
    keepDraft();
    selected = null;
    timeline = null;
    entries = [];
    loading = false;
    box.select(null);
    say(null);
    invoke("context_conversation_close").catch(() => {});
    render();
    onClose();
  }

  /** Collapse, hidden or locked: the messages go, the draft stays. */
  function hide() {
    stopHiddenCapture();
    epoch += 1;
    timeline = null;
    loading = false;
    veiled = true;
    entries = [];
    say(null);
    invoke("context_conversation_close").catch(() => {});
    render();
  }

  /** Sign-out or account end: nothing stays. */
  function clear() {
    epoch += 1;
    if (voice !== "idle") cancelDictation();
    box.bind(null);
    conversations = [];
    selected = null;
    timeline = null;
    entries = [];
    loading = false;
    pendingSend = null;
    say(null);
    sayVoice(null);
    el.draft.value = "";
    render();
  }

  el.draft.addEventListener("input", () => {
    box.draft = el.draft.value;
  });
  el.send.addEventListener("click", send);
  el.loadEarlier.addEventListener("click", loadEarlier);
  el.show.addEventListener("click", open);
  el.close.addEventListener("click", close);
  el.dictate.addEventListener("click", toggleDictation);
  el.cancelDictation.addEventListener("click", cancelDictation);

  return {
    bindAccount,
    setConversations,
    select,
    selectedId: () => selected?.id ?? null,
    hide,
    clear,
    render,
    /** An outbox entry changed in Rust (event payloads are hints only). */
    outboxChanged: () => refreshOutbox(),
    /**
     * Another control ended the shared capture (Esc in the window):
     * a dictation that was listening ends too, with its draft unchanged.
     */
    captureEnded() {
      if ((voice === "listening" || voice === "starting") && capture.phase() === "idle") {
        voiceTicket += 1;
        endVoice((l) => dictationLine("stale", l));
        dictation.cancel();
      }
    },
    get draft() {
      return box.draft;
    },
  };
}

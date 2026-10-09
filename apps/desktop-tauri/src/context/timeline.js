// Context record timeline (T14): local inputs and their delivery status.
// This is not the group's message history and says so.
import { describe } from "./status-copy.js";

const EVENT_ID = /^[A-Za-z0-9_-]{1,128}$/;

/** Insert or replace by eventId, newest first; malformed DTOs are ignored. */
export function upsertRecord(records, dto) {
  if (!dto || typeof dto.eventId !== "string" || !EVENT_ID.test(dto.eventId)) return records;
  return records.some((r) => r.eventId === dto.eventId)
    ? records.map((r) => (r.eventId === dto.eventId ? dto : r))
    : [dto, ...records];
}

/**
 * Text for the polite live region, or null when nothing new should be read
 * out: repeated polls with the same status are merged into silence.
 */
export function announcement(previous, dto) {
  const now = describe(dto).label;
  if (previous && describe(previous).label === now) return null;
  return `Record ${dto.eventId.slice(-6)}: ${now}`;
}

function createItem(doc) {
  const item = doc.createElement("article");
  item.setAttribute("role", "listitem");
  const edge = doc.createElement("span");
  edge.setAttribute("aria-hidden", "true");
  const body = doc.createElement("div");
  body.className = "context-record-body";
  const status = doc.createElement("p");
  status.className = "context-record-status";
  const glyph = doc.createElement("span");
  glyph.setAttribute("aria-hidden", "true");
  const label = doc.createElement("strong");
  status.append(glyph, label);
  const detail = doc.createElement("p");
  detail.className = "secondary-copy";
  const id = doc.createElement("small");
  id.className = "mono-copy";
  body.append(status, detail, id);
  item.append(edge, body);
  item.parts = { edge, body, glyph, label, detail, id, check: null };
  return item;
}

function updateItem(doc, item, dto, onCheck) {
  const copy = describe(dto);
  const parts = item.parts;
  item.className = `context-record tone-${copy.tone}`;
  item.dataset.eventId = dto.eventId;
  parts.edge.className = `card-edge ${copy.tone}`;
  parts.glyph.className = `status-glyph ${copy.tone}`;
  parts.glyph.textContent = copy.glyph;
  parts.label.textContent = copy.label;
  parts.detail.textContent = copy.detail;
  parts.id.textContent = dto.eventId;
  const wantsCheck = Boolean(copy.canCheck && onCheck);
  if (wantsCheck && !parts.check) {
    const check = doc.createElement("button");
    check.className = "button quiet";
    check.type = "button";
    check.textContent = "Check again";
    check.setAttribute("aria-label", `Check record ${dto.eventId} again without sending it`);
    check.addEventListener("click", () => onCheck(dto.eventId, check));
    parts.body.append(check);
    parts.check = check;
  } else if (!wantsCheck && parts.check) {
    parts.check.remove();
    parts.check = null;
  }
}

/**
 * Keyed, incremental render: existing cards (and a focused or disabled
 * "Check again" button inside them) are updated in place, never rebuilt,
 * and only moved when their position actually changes.
 */
export function renderRecords(doc, list, records, { onCheck } = {}) {
  const existing = new Map(Array.from(list.children, (child) => [child.dataset.eventId, child]));
  const wanted = new Set(records.map((dto) => dto.eventId));
  for (const [eventId, child] of existing) {
    if (!wanted.has(eventId)) child.remove();
  }
  records.forEach((dto, index) => {
    const item = existing.get(dto.eventId) ?? createItem(doc);
    updateItem(doc, item, dto, onCheck);
    const current = list.children[index];
    if (current !== item) list.insertBefore(item, current ?? null);
  });
}

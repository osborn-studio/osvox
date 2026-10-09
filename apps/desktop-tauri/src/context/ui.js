// Page wiring for the Context flow (T11–T14). Logic lives in the sibling
// modules; this file only connects them to elements and IPC.
import { createComposer, isSubmitShortcut, utf8Bytes, MAX_TEXT_BYTES } from "./composer.js";
import { createPaneController, paneForShortcut } from "./layout.js";
import { composerMessage } from "./status-copy.js";
import { COORDINATOR_TARGET, GROUP_TARGET, agentTarget, sameTarget } from "./targets.js";
import {
  announcement,
  renderRecords,
  showOriginal,
  showOriginalError,
  upsertRecord,
} from "./timeline.js";

export const RECORD_EVENT = "vox-agent://context-record";

const byId = (doc, id) => doc.getElementById(id);
const EVENT_ID = /^[A-Za-z0-9_-]{1,128}$/;

export function initContextUi({ document: doc, invoke, listen, storage, onAgentSubmit }) {
  const el = {
    root: doc.querySelector(".cockpit"),
    sidebar: doc.querySelector(".sidebar"),
    inspector: doc.querySelector(".inspector"),
    toggleSidebar: byId(doc, "toggle-sidebar"),
    toggleInspector: byId(doc, "toggle-inspector"),
    groupButton: byId(doc, "target-group"),
    coordinatorButton: byId(doc, "target-coordinator"),
    agentsToggle: byId(doc, "toggle-agents"),
    agentsList: byId(doc, "agent-targets"),
    timelineTitle: byId(doc, "timeline-title"),
    timelineScope: byId(doc, "timeline-scope"),
    contextFlow: byId(doc, "context-flow"),
    agentFlow: byId(doc, "agent-flow"),
    records: byId(doc, "context-records"),
    recordsEmpty: byId(doc, "context-empty"),
    loadOlder: byId(doc, "context-load-older"),
    live: byId(doc, "context-live"),
    inspectorTitle: byId(doc, "inspector-title"),
    contextPanel: byId(doc, "context-panel"),
    operationsPanel: byId(doc, "operations-panel"),
    sessionStatus: byId(doc, "context-session-status"),
    destination: byId(doc, "context-destination"),
    quota: byId(doc, "context-quota"),
    project: byId(doc, "context-project"),
    refreshProjects: byId(doc, "context-refresh-projects"),
    inspectRepository: byId(doc, "context-inspect-repository"),
    projectNote: byId(doc, "context-project-note"),
    repositoryNote: byId(doc, "context-repository-note"),
    composer: byId(doc, "agent-query"),
    composerLabel: byId(doc, "composer-label"),
    composerStatus: byId(doc, "composer-status"),
    composerBytes: byId(doc, "composer-bytes"),
    recordButton: byId(doc, "record-context"),
    askButton: byId(doc, "ask-agent"),
  };

  const panes = createPaneController({
    root: el.root,
    panes: {
      sidebar: { panel: el.sidebar, toggle: el.toggleSidebar },
      inspector: { panel: el.inspector, toggle: el.toggleInspector },
    },
    storage,
  });
  const composer = createComposer({ invoke });
  let target = GROUP_TARGET;
  let records = [];
  let summary = { configured: false, signedIn: false, destinations: [] };
  let submitting = false;
  // Bumped by clear() (sign-out, identity change): replies to requests made
  // before it are dropped.
  let viewEpoch = 0;
  let nextCursor = null;
  let projects = [];
  let catalogTicket = 0;
  let inspectTicket = 0;
  // Per record, only the most recently issued status request may apply, so
  // an older reply can never overwrite a newer state.
  const latest = new Map();
  let requestCounter = 0;
  const issue = (eventId) => {
    const ticket = ++requestCounter;
    latest.set(eventId, ticket);
    return ticket;
  };
  const current = (eventId, ticket) => latest.get(eventId) === ticket;

  function say(text) {
    if (text) el.live.textContent = text;
  }

  function showRecords() {
    renderRecords(doc, el.records, records, { onCheck: checkRecord, onView: viewOriginal });
    el.recordsEmpty.hidden = records.length > 0;
    el.loadOlder.hidden = !nextCursor;
  }

  const ORIGINAL_ERRORS = {
    "integrity-failed": "This original failed its integrity check. It is not shown or copied.",
    "verify-only": "Local records are being verified after a restore. Try again after verification.",
    "not-found": "This original is no longer stored on this device.",
  };

  /** Whether the record is still shown and may still offer its original. */
  const originalAllowed = (eventId, epoch) =>
    epoch === viewEpoch && records.some((r) => r.eventId === eventId && r.action !== "quarantine");

  /** Explicit user action: fetch the verified original and show it in place. */
  async function viewOriginal(eventId, item) {
    const epoch = viewEpoch;
    try {
      const original = await invoke("context_read_original", { eventId });
      if (!originalAllowed(eventId, epoch)) return;
      showOriginal(doc, item, original.text, {
        // Copy re-reads and re-verifies the original instead of trusting
        // what is on screen, and refuses once the record is no longer valid.
        onCopy: async () => {
          if (!originalAllowed(eventId, epoch)) return false;
          try {
            const fresh = await invoke("context_read_original", { eventId });
            if (!originalAllowed(eventId, epoch)) return false;
            await doc.defaultView.navigator.clipboard.writeText(fresh.text);
            return true;
          } catch {
            return false;
          }
        },
      });
    } catch (error) {
      if (epoch === viewEpoch) {
        showOriginalError(doc, item, ORIGINAL_ERRORS[error] ?? "The original could not be read.");
      }
    }
  }

  async function loadPage(cursor) {
    const epoch = viewEpoch;
    const page = await invoke("context_page_records", { cursor, limit: 20 });
    if (epoch !== viewEpoch) return;
    for (const dto of page.records) {
      // Older pages never overwrite records already shown.
      if (!records.some((r) => r.eventId === dto.eventId)) records = [...records, dto];
    }
    nextCursor = page.nextCursor ?? null;
    showRecords();
  }

  function applyRecord(dto) {
    const previous = records.find((r) => r.eventId === dto.eventId) ?? null;
    records = upsertRecord(records, dto);
    if (records.includes(dto)) say(announcement(previous, dto));
    showRecords();
  }

  /** Event payloads are only hints: the status itself always comes from Rust. */
  async function refreshRecord(eventId) {
    if (typeof eventId !== "string" || !EVENT_ID.test(eventId)) return;
    const ticket = issue(eventId);
    const epoch = viewEpoch;
    try {
      const dto = await invoke("context_record_status", { eventId });
      if (epoch === viewEpoch && current(eventId, ticket)) applyRecord(dto);
    } catch {
      // Keep the last known state; the next event or check retries.
    }
  }

  async function checkRecord(eventId, button) {
    button.disabled = true;
    const ticket = issue(eventId);
    const epoch = viewEpoch;
    try {
      const dto = await invoke("context_check_record", { eventId });
      if (epoch === viewEpoch && current(eventId, ticket)) applyRecord(dto);
    } catch (error) {
      el.composerStatus.textContent = composerMessage({ status: "failed", code: String(error) });
    } finally {
      button.disabled = false;
    }
  }

  function selectTarget(next) {
    if (sameTarget(next, target)) return;
    composer.setDraft(target, el.composer.value);
    target = next;
    const group = target.kind === "group";
    el.composer.value = composer.draft(target);
    el.groupButton.setAttribute("aria-pressed", String(group));
    el.coordinatorButton.setAttribute("aria-pressed", String(!group && target.id === null));
    for (const button of el.agentsList.querySelectorAll("[data-agent-id]")) {
      button.setAttribute("aria-pressed", String(!group && button.dataset.agentId === target.id));
    }
    el.contextFlow.hidden = !group;
    el.agentFlow.hidden = group;
    el.contextPanel.hidden = !group;
    el.operationsPanel.hidden = group;
    el.recordButton.hidden = !group;
    el.askButton.hidden = group;
    el.timelineTitle.textContent = group ? GROUP_TARGET.label : target.label;
    el.timelineScope.textContent = group
      ? "local inputs and delivery status · not the group's full history"
      : "current session";
    el.inspectorTitle.textContent = group ? "Context" : "Operations";
    el.composerLabel.textContent = group ? "Context record" : `Command for ${target.label}`;
    el.composer.placeholder = group
      ? "Record what you are working on for the team…"
      : "Tell your agents what outcome you want…";
    el.composerStatus.textContent = "";
    updateBytes();
  }

  const PROJECT_HELP =
    "Select a project before typing; clear the draft to switch. Input started before the projects load stays unattributed.";

  function option(value, label) {
    const node = doc.createElement("option");
    node.value = value;
    node.textContent = label;
    return node;
  }

  /** The project menu always reflects the draft's frozen attribution. */
  function renderProjects() {
    const frozen = composer.isFrozen(GROUP_TARGET);
    const current = composer.project(GROUP_TARGET);
    const options = [option("", "No project selected")];
    for (const project of projects) options.push(option(project.id, `${project.name} · ${project.repository}`));
    // Only a frozen draft can keep a project the catalog no longer lists.
    if (frozen && current && !projects.some((p) => p.id === current.id)) {
      options.push(option(current.id, `${current.repository} (original project)`));
    }
    el.project.replaceChildren(...options);
    el.project.value = current?.id ?? "";
    el.project.disabled = frozen || !summary.configured;
    el.inspectRepository.disabled = frozen || !summary.configured;
    el.projectNote.textContent = frozen
      ? `Attribution fixed for this input: ${current ? current.repository : "unspecified"}`
      : PROJECT_HELP;
  }

  async function refreshProjects() {
    const ticket = ++catalogTicket;
    const epoch = viewEpoch;
    if (!summary.configured || !summary.signedIn) {
      projects = [];
      composer.revalidateProject(GROUP_TARGET, []);
      renderProjects();
      return;
    }
    try {
      const catalog = await invoke("context_list_projects");
      if (ticket !== catalogTicket || epoch !== viewEpoch) return;
      projects = catalog.projects;
      composer.revalidateProject(
        GROUP_TARGET,
        projects.map((p) => p.id),
      );
      el.repositoryNote.textContent = catalog.omitted
        ? `${catalog.omitted} project entries were invalid and are not shown.`
        : "";
    } catch {
      if (ticket !== catalogTicket || epoch !== viewEpoch) return;
      // Without a fresh catalog no new draft may use a possibly revoked project.
      projects = [];
      composer.revalidateProject(GROUP_TARGET, []);
      el.repositoryNote.textContent = "Projects could not be loaded. Existing drafts keep their attribution.";
    }
    renderProjects();
  }

  async function inspectRepository() {
    if (composer.isFrozen(GROUP_TARGET)) return;
    const ticket = ++inspectTicket;
    el.inspectRepository.disabled = true;
    try {
      const result = await invoke("context_inspect_repository");
      if (ticket !== inspectTicket || result.cancelled) return;
      const matches = projects.filter((p) => result.repositories.includes(p.repository));
      el.repositoryNote.textContent = matches.length
        ? `Matching projects: ${matches.map((p) => `${p.name} · ${p.repository}`).join("; ")}. Choose one in the project menu; attribution was not changed automatically.`
        : "No matching authorized project; attribution unchanged.";
    } catch {
      if (ticket === inspectTicket) {
        el.repositoryNote.textContent = "This folder cannot be inspected read-only. Select a project manually.";
      }
    } finally {
      renderProjects();
    }
  }

  function updateBytes() {
    const bytes = utf8Bytes(el.composer.value);
    el.composerBytes.textContent = target.kind === "group" ? `${bytes} / ${MAX_TEXT_BYTES} bytes` : "";
    el.composerBytes.dataset.over = String(bytes > MAX_TEXT_BYTES);
  }

  async function submit() {
    // One submission at a time, for every entry point (button or shortcut).
    if (submitting) return;
    submitting = true;
    try {
      if (target.kind === "group") await submitContext();
      else await onAgentSubmit(target);
    } finally {
      submitting = false;
    }
  }

  async function submitContext() {
    const text = el.composer.value;
    composer.setDraft(target, text);
    el.recordButton.disabled = true;
    el.composerStatus.textContent = composerMessage({ status: "saving" });
    const submittedTo = target;
    const epoch = viewEpoch;
    const result = await composer.submitContext(submittedTo, text, { destination: el.destination.value });
    el.recordButton.disabled = false;
    renderProjects();
    if (epoch !== viewEpoch) return;
    if (result.record && EVENT_ID.test(result.record.eventId ?? "")) {
      // The reply is the state at commit time; anything newer wins.
      if (!latest.has(result.record.eventId)) applyRecord(result.record);
      refreshRecord(result.record.eventId);
    }
    // A late reply only updates the composer the user is still looking at.
    if (sameTarget(submittedTo, target)) {
      if (result.cleared && el.composer.value === text) el.composer.value = "";
      el.composerStatus.textContent = composerMessage(result, { maxBytes: MAX_TEXT_BYTES });
      updateBytes();
    }
  }

  async function refreshSummary() {
    try {
      summary = await invoke("context_session_summary");
    } catch {
      summary = { configured: false, signedIn: false, destinations: [] };
    }
    el.sessionStatus.textContent = !summary.configured
      ? "Not set up on this device"
      : summary.signedIn
        ? "Signed in"
        : "Signed out";
    el.sessionStatus.dataset.tone = summary.configured && summary.signedIn ? "live" : "neutral";
    el.destination.replaceChildren(
      ...summary.destinations.map((name) => {
        const option = doc.createElement("option");
        option.value = name;
        option.textContent = name;
        return option;
      }),
    );
    el.destination.disabled = summary.destinations.length === 0;
    refreshProjects();
    if (!summary.configured) return;
    try {
      await loadPage(null);
      const quota = await invoke("context_quota");
      el.quota.textContent = `${quota.activeRecords} of ${quota.maxActiveRecords} records stored on this device`;
    } catch {
      el.quota.textContent = "Local records are unavailable.";
    }
  }

  el.groupButton.addEventListener("click", () => selectTarget(GROUP_TARGET));
  el.coordinatorButton.addEventListener("click", () => selectTarget(COORDINATOR_TARGET));
  el.agentsToggle.addEventListener("click", () => {
    const expanded = el.agentsToggle.getAttribute("aria-expanded") === "true";
    el.agentsToggle.setAttribute("aria-expanded", String(!expanded));
    el.agentsList.hidden = expanded;
  });
  el.recordButton.addEventListener("click", submit);
  el.loadOlder.addEventListener("click", () => loadPage(nextCursor).catch(() => {}));
  el.composer.addEventListener("input", () => {
    composer.setDraft(target, el.composer.value);
    updateBytes();
    if (target.kind === "group") renderProjects();
  });
  el.project.addEventListener("change", () => {
    const chosen = projects.find((p) => p.id === el.project.value) ?? null;
    composer.selectProject(GROUP_TARGET, chosen);
    renderProjects(); // reverts the menu if the change was refused
  });
  el.refreshProjects.addEventListener("click", refreshProjects);
  el.inspectRepository.addEventListener("click", inspectRepository);
  el.composer.addEventListener("keydown", (event) => {
    if (isSubmitShortcut(event)) {
      event.preventDefault();
      submit();
    }
  });
  doc.defaultView?.addEventListener("keydown", (event) => {
    const pane = paneForShortcut(event);
    if (pane) {
      event.preventDefault();
      panes.toggle(pane);
    }
  });
  listen(RECORD_EVENT, (event) => refreshRecord(event?.payload?.eventId));

  const initial = target;
  target = COORDINATOR_TARGET; // force the first selectTarget to apply the group view
  selectTarget(initial);
  refreshSummary();

  return {
    currentTarget: () => target,
    /**
     * After an agent command succeeded: clear the draft it was sent from,
     * only if that draft is unchanged, and the field only if it still shows it.
     */
    finishAgentCommand(submittedTarget, text) {
      if (sameTarget(submittedTarget, target)) {
        if (el.composer.value === text) {
          el.composer.value = "";
          composer.setDraft(target, "");
          updateBytes();
        }
      } else if (composer.draft(submittedTarget) === text) {
        composer.setDraft(submittedTarget, "");
      }
    },
    selectAgent: (agent) => selectTarget(agentTarget(agent)),
    /** Clear drafts and visible records (sign-out or identity change). */
    clear() {
      viewEpoch += 1;
      latest.clear();
      catalogTicket += 1;
      inspectTicket += 1;
      nextCursor = null;
      composer.clearAll();
      records = [];
      projects = [];
      el.composer.value = "";
      showRecords();
      renderProjects();
    },
  };
}

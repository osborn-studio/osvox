import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const html = read("../src/index.html");
const main = read("../src/main.js");
const ui = read("../src/context/ui.js");
const composer = read("../src/context/composer.js");
const css = read("../src/styles.css");
import { STRINGS } from "../src/context/i18n.js";

const at = (needle) => {
  const index = html.indexOf(needle);
  assert.ok(index >= 0, `missing ${needle}`);
  return index;
};

function section(id) {
  const start = at(`id="${id}"`);
  const open = html.lastIndexOf("<", start);
  const tag = html.slice(open + 1, html.indexOf(" ", open));
  let depth = 0;
  const pattern = new RegExp(`<${tag}[\\s>]|</${tag}>`, "g");
  pattern.lastIndex = open;
  for (let match; (match = pattern.exec(html)); ) {
    depth += match[0].startsWith("</") ? -1 : 1;
    if (depth === 0) return html.slice(open, match.index);
  }
  throw new Error(`unclosed ${id}`);
}

test("tab order is navigation, timeline, composer, then the right panel", () => {
  const order = [
    at('id="target-group"'),
    at('id="context-records"'),
    at('id="agent-query"'),
    at('id="record-context"'),
    at('id="context-destination"'),
  ];
  assert.deepEqual([...order].sort((a, b) => a - b), order);
});

test("pane toggles live in the toolbar and control real panes", () => {
  for (const [toggle, pane] of [
    ["toggle-sidebar", "sidebar-pane"],
    ["toggle-inspector", "inspector-pane"],
  ]) {
    const button = html.slice(at(`id="${toggle}"`), html.indexOf(">", at(`id="${toggle}"`)));
    assert.match(button, new RegExp(`aria-controls="${pane}"`));
    assert.match(button, /aria-expanded="true"/);
    assert.ok(section("sidebar-pane") && section("inspector-pane"));
    assert.ok(!section(pane).includes(`id="${toggle}"`), "a toggle must stay reachable when its pane is collapsed");
  }
  assert.match(css, /data-inspector-collapsed="true"\]\s*>\s*\.inspector/);
});

test("the default conversation is the group, and agents are a collapsible list", () => {
  assert.match(html, /id="target-group"[^>]*aria-pressed="true"/);
  assert.match(html, /id="toggle-agents"[^>]*aria-expanded="true"[^>]*aria-controls="agent-targets"/);
  assert.match(section("agent-targets"), /id="target-coordinator"/);
  assert.match(main, /row\.dataset\.agentId = item\.id/);
  assert.ok(!/agentId: null, provider/.test(main), "agent sends use the selected agent");
});

test("the Context flow says it is not the group's full history and announces politely", () => {
  const flow = section("context-flow");
  assert.match(flow, /not the group's full message history/);
  assert.match(flow, /role="list"/);
  assert.match(flow, /id="context-live"[^>]*aria-live="polite"/);
  assert.match(html, /id="composer-status"[^>]*role="status"/);
});

test("approval cards are never inside the view that hides with the target", () => {
  const agentFlow = section("agent-flow");
  for (const id of ["engine-permission-list", "policy-preview-card"]) {
    assert.ok(html.includes(`id="${id}"`), id);
    assert.ok(!agentFlow.includes(`id="${id}"`), `${id} must stay visible`);
  }
  assert.ok(!section("context-flow").includes("engine-permission-list"));
});

test("drafts never reach WebView storage", () => {
  for (const source of [ui, composer]) {
    assert.ok(!/localStorage|sessionStorage|indexedDB/.test(source));
  }
  assert.ok(!/storage\?*\.set\(/.test(composer));
});

test("the composer submit shortcut is IME-safe and owned by one handler", () => {
  assert.match(ui, /isSubmitShortcut\(event\)/);
  assert.ok(!/agentQuery\.addEventListener\("keydown"/.test(main), "no second, IME-unaware Enter handler");
  assert.match(main, /import \{ initContextUi \} from "\.\/context\/ui\.js";/);
});

test("context UI renders text only", () => {
  for (const file of ["ui.js", "timeline.js", "composer.js", "status-copy.js", "layout.js", "targets.js"]) {
    assert.ok(!/innerHTML|insertAdjacentHTML|outerHTML/.test(read(`../src/context/${file}`)), file);
  }
});

test("agent commands refuse the group target and clear their draft through the composer", () => {
  assert.match(main, /async function askAgent\(\) \{\n  \/\/ Agent commands only ever go to an agent target[^\n]*\n  if \(contextUi\.currentTarget\(\)\.kind !== "agent" \|\| agentCommandInFlight\)/);
  assert.match(main, /contextUi\.finishAgentCommand\(submittedTarget, submittedText\)/);
  assert.match(main, /agentCommandInFlight\) \{\n    return;/);
  assert.ok(!/elements\.agentQuery\.value = "";/.test(main), "agent replies never clear the field blindly");
});

test("record events are hints only: the status is always re-read from Rust", () => {
  assert.match(ui, /listen\(RECORD_EVENT, \(event\) => refreshRecord\(event\?\.payload\?\.eventId\)\)/);
  assert.match(ui, /invoke\("context_record_status", \{ eventId \}\)/);
  assert.match(ui, /if \(submitting\) return;/);
});

test("narrow windows shrink pane tokens instead of hard-coding columns or hiding a pane", () => {
  const media = css.slice(css.indexOf("@media (max-width: 1180px)"));
  assert.ok(!/grid-template-columns: \d+px minmax/.test(media));
  assert.ok(!/\.inspector \{\s*display: none;/.test(media));
});

test("a running agent uses the running badge, not the human-action warning", () => {
  assert.match(main, /"Agent Running", "running"/);
  assert.match(css, /\.badge\.running \{/);
});

test("the project menu sits in the Context panel and the repository check is read-only by design", () => {
  const panel = section("context-panel");
  assert.match(panel, /id="context-project"/);
  assert.match(panel, /id="context-inspect-repository"[^>]*attribution stays unchanged/);
  assert.match(ui, /invoke\("context_inspect_repository"\)/);
  assert.ok(!/context_inspect_repository", \{/.test(ui), "the WebView never passes a path");
  assert.match(STRINGS["repository.matches"].en, /attribution was not changed automatically/);
  assert.match(STRINGS["project.original"].en, /\(original project\)/);
  assert.match(ui, /t\("project\.original"/);
});

test("replies made before clear() are dropped, and copying re-verifies the original", () => {
  assert.match(ui, /viewEpoch \+= 1;/);
  for (const fn of ["refreshRecord", "checkRecord", "viewOriginal", "loadPage", "refreshProjects"]) {
    const body = ui.slice(ui.indexOf(`function ${fn}`), ui.indexOf("\n  }\n", ui.indexOf(`function ${fn}`)));
    assert.match(body, /viewEpoch/, fn);
  }
  assert.match(ui, /const fresh = await invoke\("context_read_original"/);
  assert.match(ui, /Only a frozen draft can keep a project/);
});

test("revealed originals are cleared on collapse, blur, hidden window, target switch and clear()", () => {
  assert.match(ui, /onChange: \(_name, collapsed\) => \{\s*if \(collapsed\) hideRevealed\(\);/);
  assert.match(ui, /addEventListener\("blur", hideRevealed\)/);
  assert.match(ui, /visibilitychange/);
  const select = ui.slice(ui.indexOf("function selectTarget"), ui.indexOf("function updateBytes"));
  assert.match(select, /hideRevealed\(\)/);
  const clearBody = ui.slice(ui.indexOf("    clear() {"), ui.indexOf("    },", ui.indexOf("    clear() {")));
  assert.match(clearBody, /hideRevealed\(\)/);
});

test("blur and collapse never clear team drafts or delete records", () => {
  const hide = ui.slice(ui.indexOf("function hideRevealed"), ui.indexOf("\n  }\n", ui.indexOf("function hideRevealed")));
  assert.doesNotMatch(hide, /composer\.|records = |invoke\(/);
});

test("every data-i18n key in the page exists, and Context code never logs", () => {
  const keys = [...html.matchAll(/data-i18n="([^"]+)"/g)].map((m) => m[1]);
  assert.ok(keys.length >= 20);
  for (const key of keys) assert.ok(STRINGS[key], key);
  for (const file of ["ui.js", "timeline.js", "composer.js", "status-copy.js", "layout.js", "targets.js", "i18n.js"]) {
    assert.ok(!/console\./.test(read(`../src/context/${file}`)), file);
  }
  assert.ok(!/["'`][A-Z][a-z]+ [a-z]+[^"'`]*[.…]["'`]/.test(ui.replace(/\/\/.*$/gm, "")), "ui.js has no untranslated sentences");
});

test("translated aria-labels and titles use keys that exist", () => {
  const keys = [...html.matchAll(/data-i18n-(?:aria|title)="([^"]+)"/g)].map((m) => m[1]);
  assert.ok(keys.length >= 9);
  for (const key of keys) assert.ok(STRINGS[key], key);
  for (const id of ["toggle-sidebar", "toggle-inspector", "context-records", "record-context", "context-inspect-repository"]) {
    assert.match(html, new RegExp(`id="${id}"[^>]*data-i18n-aria=`), id);
  }
});

test("a language switch hides originals and redraws cached state without reloading", () => {
  const body = ui.slice(ui.indexOf("function setLanguage"), ui.indexOf("\n  }\n", ui.indexOf("function setLanguage")));
  assert.match(body, /hideRevealed\(\)/);
  assert.match(body, /renderComposerStatus\(\)/);
  assert.doesNotMatch(body, /invoke\(|refreshSummary|refreshDiagnostics|refreshProjects|loadPage/);
  const summaryBody = ui.slice(ui.indexOf("function renderSummary"), ui.indexOf("function renderQuota"));
  assert.match(summaryBody, /const chosen = el\.destination\.value/);
  assert.match(ui, /if \(cursor !== null \|\| nextCursor === null\) nextCursor/);
});

test("late original reads and copies are bound to the current reveal", () => {
  const view = ui.slice(ui.indexOf("async function viewOriginal"), ui.indexOf("async function loadPage"));
  assert.match(view, /beginReveal\(item\)/);
  assert.match(view, /revealCurrent\(el\.records, reveal\)/);
  const copy = ui.slice(ui.indexOf("function copier"), ui.indexOf("async function viewOriginal"));
  assert.match(copy, /item\.parts\.original === shown\.box && el\.records\.contains\(item\)/);
});

test("Context settings show diagnostics and a language choice", () => {
  const settings = section("context-diagnostics");
  assert.ok(settings !== undefined);
  assert.match(html, /id="context-language"[\s\S]*value="zh">中文/);
  assert.match(ui, /invoke\("context_diagnostics"\)/);
});

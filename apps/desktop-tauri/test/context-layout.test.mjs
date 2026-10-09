import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const html = read("../src/index.html");
const main = read("../src/main.js");
const ui = read("../src/context/ui.js");
const composer = read("../src/context/composer.js");
const css = read("../src/styles.css");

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
  assert.match(ui, /attribution was not changed automatically/);
  assert.match(ui, /\(original project\)/);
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

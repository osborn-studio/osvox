# T40b: Windows Narrator, high contrast and DPI (device operator runbook)

Scope: Vox Agent 4.2.9 Windows preview (plan `windows-v4.2.8`), Context panel and timeline.
Completion level: `native_verified`. It needs a named Windows x64 device and
a named operator. A macOS, browser or CI result is not a pass for this task.

## What is already verified locally (not a device pass)

Recorded in `build/windows-v4.2.8/evidence/T40b.local_verified.json`:

- axe-core 4.10.3, WCAG 2.2 A/AA. Five asserted UI states (group in English
  and Chinese, agent, collapsed panes, settings), in light and dark, at the
  CSS viewports that 125/150/200 % scaling gives a 1920×1080 or 1366×768
  screen (`test/a11y/dpi-states.js`). Result: 0 violations.
- At the same viewports: no sideways page scroll, and every key control is
  visible and at least 24×24 px.
- `@media (forced-colors: active)` rules keep status edges, badges and focus
  outlines in system colours (`styles.css`). Statuses are glyph + word, never
  colour only.

These checks run in Chromium without the Tauri shell or IPC. They do not
exercise WebView2, Narrator, real Windows themes or per-monitor DPI.

## Device record

Fill this in before you start:

- OS edition, version and build (`winver`)
- Architecture
- WebView2 runtime version
- Display: resolution and scaling for each monitor
- App build: version and SHA-256 of the installer or binary
- Operator name and date

## 1. Narrator (Windows key + Ctrl + Enter)

Start with English UI, then repeat the starred steps in Chinese
(Settings → Language → 中文).

1. Press Tab from the window start. The order must be:
   1. conversation navigation (group, coordinator, agents);
   2. toolbar (sidebar toggle, right-panel toggle);
   3. the timeline region;
   4. the composer and Record;
   5. the right panel (account, conversations, delivery, project).

   Record any stop that is unlabelled or out of order.
2. ★ On the group conversation, Narrator reads the scope line: "local
   inputs and delivery status · not the group's full history".
3. ★ Record one input. The live region announces "Record …: Saved on this
   device, not sent yet", then later states. A repeated poll with the same
   state stays silent.
4. ★ On a record, "View original" and "Check again" read with the record id.
   After View, Copy and Hide are reachable. Switch to another window and back:
   the original is hidden again.
5. Toggle the panes with Ctrl+Alt+B and Ctrl+Alt+I. Narrator reads the
   expanded or collapsed state, and focus stays on the toggle.
6. ★ Account section: "Sign in with Feishu" is announced as a button. After
   a failure, the status line reads the reason (for example "The browser did
   not finish signing in in time").

## 2. High contrast (Settings → Accessibility → Contrast themes)

Use each of Aquatic, Desert, Dusk and Night sky:

- Status words and glyphs (●, ✓, ×, !, ?, ○) remain visible on every
  record. The left status edge is visible.
- The focus ring is visible on buttons, fields and the timeline region.
- Disabled buttons are distinguishable from enabled ones.
- Badges (session status, engine status) keep their border and dot.

Take one screenshot per theme of the command view with at least one record.

## 3. DPI and scaling

At 100, 125, 150 and 200 % (and on a second monitor with different scaling,
if one is available):

- There is no sideways scrolling, and no clipped composer, Record button or
  pane toggles.
- Text stays crisp after moving the window between monitors.
- The voice HUD and tray menu are positioned on the correct monitor.

Take one screenshot per scale.

## Evidence

Write `build/windows-v4.2.8/evidence/T40b.native_verified.json` with:

- `level: native_verified`;
- `device` and `operator` filled in;
- one case per numbered step above, as PASS / FAIL / NOT_RUN;
- screenshot hashes.

Do not mark a case PASS that was not performed on the device. Any failure
stays a GAP with its own fix task.

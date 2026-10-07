# Native ASR GUI and VoiceOver acceptance

## Scope and isolation

The native fixture compiles the **production** `LocalASRStatusView.swift` and
`DesignSystem.swift`, not a separately drawn mock. The settings card supplies
live state and callbacks; the fixture supplies synthetic states and counters.
It has a separate bundle ID `com.osborn.voxagent.gui-acceptance` and no engine,
model loading, Keychain, login, transcript storage or Feishu integration.
Its documentation link is not activated during acceptance.

Build (does not launch):

```sh
python3 scripts/build_asr_gui_fixture.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

Output: `build/gui-acceptance/Vox GUI Acceptance.app`. Open this exact path;
several production Vox bundles share the same identifier on this machine.
The fixture labels are Chinese; English layout requires a separate run before
claiming bilingual acceptance.

## Acceptance matrix — component GUI executed; audible VoiceOver pending

| Scenario | GUI / keyboard expected | VoiceOver expected | Status |
|---|---|---|---|
| Checking + running | Stop enabled, recheck disabled; no Start | Checking text, service running, named Stop button | GUI/AX verified; speech pending |
| Verified + stopped | Start and recheck enabled | Model heading, verified text, named Start | GUI/AX verified; speech pending |
| Legacy | Explicit unverified text | Does not announce verified | GUI/AX verified; speech pending |
| Failed | Failure and recovery guidance, recheck | Error words rather than color-only status | GUI/AX verified; speech pending |
| Missing | Import/runtime guidance | Guidance and documentation link discoverable | GUI/AX verified; speech pending |
| Stop | Synthetic action counter changes, Start unavailable while checking | Focus remains usable after button disappears | GUI/AX verified; speech pending |
| Recheck | Changes to checking; no network | Disabled state exposed, no focus trap | GUI/AX verified; speech pending |
| Light settings / dark window | Light settings palette remains readable; no clipping at fixture size | Same logical order | GUI verified after fixture correction; true dark settings unsupported |

Use Tab/Shift-Tab and Return/Space for actions. Activate VoiceOver using the
normal macOS shortcut, navigate heading/text/buttons and confirm spoken labels,
role and disabled states. Restore its original enabled state after testing.
An accessibility-tree snapshot alone is not proof of audible VoiceOver output.
No raw user content is required. Full settings-card and installed-App behavior
remain separate from this component fixture.

## Current evidence

2026-10-04: fixture and full macOS application compiled with SDK 26.5. The initial
native automation inventory succeeded. Launching the isolated fixture returned:
“The Mac is locked and automatic unlock is paused because physical input was
detected.” The user was asked to manually unlock. No GUI or VoiceOver pass is
claimed; do not use compilation as a substitute. Production App was not replaced.

Production changes introduce a model heading, descriptive Start/Stop names,
recheck hint, accessibility identifiers and a containing accessibility group.
Stop stays outside the model verification gate. Apple Silicon start restriction
is retained. These are implemented semantics, awaiting live validation.

Verification uses osstack tasks `task_0a43abfa` and `task_98c936c3` for the
fixture compiler, full App compiler, Ruff and diff checks. Claude CLI Opus 5.5
was requested for a focused extraction review; its 60-second bound expired,
so no audit pass is recorded. Initial extraction preserved the Apple Silicon
start gate and uses existing settings text colors on the settings background.

## Live desktop acceptance — 2026-10-05, Beijing time

The user unlocked the desktop. The isolated native fixture was opened by exact
path using computer-use tools. Observed heading, status text, button names,
recheck hint and disabled state in the real accessibility tree. Checking,
verified, legacy, failed and missing states were exercised. Legacy explicitly
remains unverified; failed/missing states expose recovery words. Stop works
while checking, Start/Stop invoke synthetic callbacks, and Recheck transitions
to checking with its button disabled. No real model/network action was invoked.

Keyboard navigation was initially off in macOS Settings. Temporarily enabling
it allowed Tab to move from the scenario picker to the appearance toggle, Stop
and Recheck. Space activated Stop, Shift-Tab reached Start, Space activated
Start, and Space on Recheck disabled it. Focus could move to the documentation
link afterward; the link was not opened. Keyboard navigation was restored off.
This proves those keyboard paths, not every key/locale combination.

The first fixture forced dark controls over the fixed warm light background,
producing white-on-light controls. Production `SettingsView` already pins
`.preferredColorScheme(.light)`. Corrected the fixture's content environment to
light and relabeled its switch to explain that only the surrounding window is
dark. Rebuilt and reopened it; dark-window screenshot and AX observation confirm
readable controls. No production dark-mode fix or full dark-settings acceptance
is claimed. Appearance parity was the fixture defect.

VoiceOver was initially off. It was enabled through System Settings, and the
switch reported on. VoiceOver Utility showed caption panel and cursor enabled,
but VO navigation produced no observable cursor/caption evidence and targeting
the VoiceOver application timed out. No audio was captured or heard by the
agent. VoiceOver was restored off and confirmed in Settings. Therefore **spoken
labels, announcements and VoiceOver navigation remain unverified**, despite
passing accessibility-tree semantics. No microphone or permission changes.

osstack task `task_3947cf12`, run
`run_7264bf69-c1ab-4cd2-845e-a5fe04c79a6c`: fixture compilation with SDK 26.5 and
diff validation passed. Evidence is in ignored `build/gui-live/STATE.md`.
The installed production Vox Agent was not replaced. Full App, English layout,
translation UI and second-device acceptance remain separate gates.

A fresh Claude CLI `claude-opus-5-5` review of the fixture diff and acceptance
claims was requested with tools/MCP disabled. It exceeded the 45-second bound;
no response or audit pass is claimed. Independent verification used the source
boundary in SettingsView, successful fixture compilation, and the post-rebuild
live appearance/AX observations above.

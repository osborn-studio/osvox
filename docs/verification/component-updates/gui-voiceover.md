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

## Acceptance matrix — pending actual desktop execution

| Scenario | GUI / keyboard expected | VoiceOver expected | Status |
|---|---|---|---|
| Checking + running | Stop enabled, recheck disabled; no Start | Checking text, service running, named Stop button | Pending |
| Verified + stopped | Start and recheck enabled | Model heading, verified text, named Start | Pending |
| Legacy | Explicit unverified text | Does not announce verified | Pending |
| Failed | Failure and recovery guidance, recheck | Error words rather than color-only status | Pending |
| Missing | Import/runtime guidance | Guidance and documentation link discoverable | Pending |
| Stop | Synthetic action counter changes, Start unavailable while checking | Focus remains usable after button disappears | Pending |
| Recheck | Changes to checking; no network | Disabled state exposed, no focus trap | Pending |
| Light / dark | Text and controls readable, no clipping at fixture size | Same logical order | Pending |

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

# Interactive translation GUI acceptance

## Scope

This is an isolated native macOS app using production `ChatArea`,
`MessageTextActions`, `MessageTranslationBlock`, and `MessageTranslationStore`.
It injects synthetic completion results and a separate UserDefaults suite. The
real Keychain implementation is excluded; credential access fails immediately.
No AppState, engine, Feishu sender or real model request is used. The heading
Open Context Flow labels the fixture; it is not a live Feishu conversation.
The model name is a supported protocol fixture, not a model quality claim.

Build, then open the exact output app through the desktop:

```sh
python3 scripts/verify_translation_acceptance.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk \
  --output build/translation-gui --gui
```

The command only compiles. `--gui` is mutually exclusive with `--live` and
`--render`; it does not launch or read real credentials. Output is
`build/translation-gui/Vox Translation GUI.app`, identifier
`com.osborn.voxagent.translation-gui`. Its settings button opens only a synthetic
settings window. The copy buttons are production pasteboard actions; they were
not exercised, preserving the user's clipboard.

## Desktop evidence — 2026-10-05 (Beijing)

| Case | Observed result |
| --- | --- |
| Success | Translate disabled while loading; original retained; Chinese result below original with copy/collapse controls |
| Collapse / expand | Collapse hides result, translate expands cached result; call counter stays 1 |
| Slow request | Cancel removes loading state; original retained |
| Failure / retry | Inline failure and Retry; retry increases synthetic call counter from 3 to 4 |
| Missing configuration | Configure Polish guidance; Settings opens synthetic settings window; no completion call |
| Code only | Code-only message; call counter remains 4 |
| Long result | 35-line result can scroll to bottom; scrollbar reaches 1, result remains within the conversation |
| Appearance | Success result visually checked in light and dark; dark long result checked |
| Accessibility tree | Chinese Copy original label and translation/button roles visible; does not prove audible VoiceOver |

Initial GUI run caught an unsupported synthetic model identifier; switched the
injected configuration to a supported `gpt-4o` protocol profile without making
network calls. The real copy icon had an English default accessibility name;
production ChatArea now explicitly labels it “复制原文” / “Copy original”.
The sidebar subtitle now says “团队 Context 记录” / “Team context capture”.
That sidebar text is compile-verified, not a live sidebar acceptance claim.

The desktop resize attempt did not visibly change window size, so no manual
narrow-window acceptance is claimed. Installed App integration, actual model
quality, translation keyboard paths, audible VoiceOver, English layout and
second-device testing remain open. No production install or user-data migration.

## Verification

osstack task `task_010a5d4f`, run
`run_8ef7199b-894c-45de-9f6c-669b7f52c8b2`, completed the production translation
regression harness, full macOS SDK 26.5 build, Ruff and diff checks. Evidence:
ignored `build/chat-gui-loop/STATE.md`. The GUI runner itself compiled separately
and was opened twice to check the corrected protocol fixture and copy label.

The existing render runner also generated 24 native SwiftUI images at widths
480/800 in light/dark appearances. `long-dark-480.png` was visually inspected:
text wraps within the result card and copy/collapse controls remain visible.
Generated images live in ignored `build/chat-gui-renders/`; generation does not
mean all 24 images were individually inspected. Claude CLI Opus 5.5 source audit
was bounded at 45 seconds and timed out without a result. No audit pass claimed.

## English layout and keyboard increment — 2026-10-05

Added `--ui-language en` for render/GUI builds (default `zh`); it selects the
production `L(zh,en)` strings in the isolated stub. Live acceptance rejects this
UI-only override. Synthetic fixture chrome and Chinese translation content stay
unchanged; this is not a whole-App language preference test.

osstack task `task_e6efe631`, run
`run_18e6f4b6-e064-4ee5-a752-216cd87ec6cb` generated 24 English-component native
renders in ignored `build/translation-en-renders`, with Ruff/diff checks passing.
Visually inspected `unconfigured-light-480.png` and `long-dark-480.png`: settings,
copy/collapse labels fit and long text wraps within the card. Other generated
images are not individually claimed as reviewed.

In the running Chinese fixture, temporarily enabled macOS keyboard navigation
(initially off). Tab reached Copy original then Translate; Space collapsed and
expanded the cached long translation, and Shift-Tab returned to Copy original.
The synthetic call counter stayed 5. Neither copy action was activated. Keyboard
navigation was restored off and confirmed in Settings. This supplements the
prior mouse paths; keyboard cancellation/retry and audible VoiceOver remain
unverified. No new Claude audit was started while an existing Claude process
was active; the prior timeout is not upgraded to a pass.

## Independent audit and fixture lifecycle — 2026-10-05

Claude CLI returned model `claude-opus-5-5` in a bounded, tool-free source review.
It identified shared WindowGroup state and cleanup tied only to onDisappear,
and warned about creating discarded observable models with persistent suites.
The fixture now uses a single Window and a lazily initialized model owned by
NSApplicationDelegate; applicationWillTerminate performs suite cleanup. Abrupt
termination is not guaranteed to run cleanup. No existing preference files were
deleted. The production TranslationWindowVisibility probe replaces the manual
always-visible flag, enabling real window hide/minimize cancellation testing.

Three conditional audit concerns were checked against production code rather
than accepted blindly: `store.clear()` cancels each task, MessageTranslationService
is MainActor-isolated, and result acceptance checks request/source identity and
settings generation. Reusing the synthetic message ID therefore does not by
itself permit stale results. The regression harness covers these protections.
This review is scoped to the fixture, not an audit of every product subsystem.

osstack task `task_de754474`, run
`run_b83f8e44-7d12-4c77-8835-10c9b9531552`, passed GUI compilation, production
translation regression and diff checks. Reopened the rebuilt app and verified
window ID `translation-fixture` (single Window). Started the slow request, then
clicked Minimize while loading: running/result UI cleared. After more than the
8-second fixture delay, raising the window showed no late result and call count
still 1. Translate could start a fresh request (count 2), then Cancel cleared it.
This exercises the production visibility probe in an isolated window, not the
installed App's full chat lifecycle. No new live model/Feishu traffic.

## Keyboard cancellation, retry and settings — 2026-10-05 19:02 Asia/Shanghai

Used the existing isolated `Vox Translation GUI.app`, window ID
`translation-fixture`, through native computer-use accessibility controls.
Production translation components and synthetic completions were unchanged.
Temporarily enabled system Keyboard navigation (observed initially off), and
restored it off afterward with the Settings switch visibly confirmed.

- Failure: translation displayed the inline failure text. Tab focused the
  accessible `重试` button; Space started another request, changed UI to loading
  and incremented synthetic calls from 4 to 5.
- Cancellation: a fresh slow request raised calls to 6. Shift-Tab reached the
  accessible `取消` button from the scenario picker; Space removed the loading
  status and restored Translate. A later observation beyond the synthetic delay
  showed no late result. An earlier cancellation attempt completed before Space
  and opened the scenario picker instead; that attempt is **not** counted as a
  successful cancellation.
- Missing configuration: Translate displayed `请先配置 Polish 模型。` and a `设置`
  button. Shift-Tab focused Settings; Space opened `Polish Settings — Synthetic`
  with window ID `settings`. Its visible text states no credentials are read and
  no real configuration is changed. Closing it returned focus to Settings in
  the original window. Synthetic call count stayed 6.

These observations extend keyboard and accessibility-tree acceptance; they do
not verify audible VoiceOver, a screen reader's live announcements, the
installed application's full navigation, microphone behavior or another Mac.
System Settings displayed “No microphone was found” during the run, so this
session cannot be presented as physical microphone acceptance. No model or
Feishu requests were made by the synthetic fixture. No new Claude audit is
claimed for this execution-only increment; earlier source audit remains scoped.

osstack task `task_02189c75` separately ran the offline production translation
regression harness and diff validation, both exit 0. The GUI observations above
were performed through native UI tools, not by the osstack command adapter.

## 2026-10-06 desktop / VoiceOver availability recheck

Native CUA screenshot confirmed the existing isolated translation/model fixture windows are visible (no longer lock-screen blocked). Translation fixture remains the existing synthetic build; this is not current-head installed-App acceptance. Selected Success scenario; no translation or copy action was activated and synthetic call count remained6. System Settings VoiceOver switch initiallyoff; enabling displayedon, but reading VoiceOver app timed out and subsequent Settings showedoff. No spoken/caption or screen-reader focus navigation was obtained; VoiceOver remains NOT VERIFIED. Keyboard-navigation setting was observedoff and not changed. No Keychain, tenant/model requests or microphone capture; VoiceOver final switch visiblyoff. Do not infer a live accessibility pass from the AX tree or transient on-state.

### Priority update

2026-10-06: user explicitly defers specialist VoiceOver acceptance. Status **DEFERRED**, not PASS; it is no longer a current development blocker. Existing accessibility support remains. Installed GUI, genuine-device and security acceptance are independent and remain required for applicable release claims.

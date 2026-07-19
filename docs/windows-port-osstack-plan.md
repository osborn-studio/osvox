# Vox Agent Windows Port Plan

Date: 2026-06-15
Project manager: osstack
Scope: full-feature Windows version of Vox Agent, using the legacy VoxLog macOS implementation only as a migration and parity baseline

## Objective

Ship a Windows desktop version of Vox Agent that preserves the proven macOS capabilities while exposing the upgraded Agent workflows:

- Voice-first capture, streaming ASR, polishing, history, dictionary, sync, and export.
- LLM provider configuration and runtime calls.
- Agent engine integration over the existing local Python/WebSocket backend.
- Windows-native system behavior: tray, notifications, startup, hotkeys, microphone permissions, secure credential storage, file associations, installer, and update path.
- UI that follows the repository `DESIGN.md` Vox Agent contract while using cross-platform implementation primitives.

## Recommended Architecture

Use `apps/desktop-tauri` as the sole Windows-capable desktop shell and keep the
Python engine/runtime behind its typed Rust bridge. This path already owns the
alpha build, secure credential migration, global shortcut, history/digest
contracts, and root workspace entry. The duplicate prototype was retired on
2026-07-17; Git history is its compatibility archive.

```text
Windows Desktop
  Tauri 2 + React UI
    - Chat, settings, history, modes, model panels
    - Windows tray, notifications, startup, installer
  Rust platform layer
    - audio capture via cpal/WASAPI
    - global hotkeys and text injection
    - Windows Credential Manager adapter
    - process supervision for Python engine/local ASR servers
  Python Agent Engine
    - existing engine modules, LLM router, WebSocket API
    - shared provider logic and persistence
  Optional local ASR services
    - qwen3/sensevoice/whisper variants packaged for Windows
```

Rationale: the current macOS app is SwiftUI and deeply tied to Apple APIs. Porting SwiftUI directly is not viable on Windows. The existing Tauri scaffold gives the repo a practical cross-platform base while still allowing native Windows integrations from Rust.

## Platform Gap Map

| macOS capability | Current source | Windows target |
|---|---|---|
| SwiftUI desktop shell | `macos/VoxLog/UI/**` | Tauri UI in `apps/desktop-tauri/src/**` |
| Keychain credentials | `macos/VoxLog/Services/KeychainService.swift` | Windows Credential Manager via Rust command API |
| UserDefaults settings | many `tf_*` keys | shared JSON/SQLite settings store, migrated from macOS names |
| AVAudioEngine capture | `AudioCaptureEngine.swift` | WASAPI/cpal capture in Tauri Rust |
| Global hotkeys | `HotkeyManager.swift`, CGEvent taps | Tauri global shortcut plugin or Windows hook backend |
| Text injection | `TextInjectionEngine.swift`, Accessibility | Windows SendInput/UI Automation adapter |
| Accessibility permission | `PermissionManager.swift` | Windows privacy/permission diagnostics, no direct macOS equivalent |
| Tray/menu bar | `MenuBarExtra`, `NSStatusBar` | Tauri tray/menu integration |
| Notifications | SwiftUI/app notifications | Tauri notification plugin + Windows toast behavior |
| Startup login item | ServiceManagement | Tauri autostart plugin or registry shortcut |
| Local process launch | `Process()` calls | Rust process supervision with Windows path handling |
| App bundle/update | `.app`, `.dmg` | MSI/NSIS installer, code signing, updater channel |

## Phases

### Phase 0: Project Setup

Create the Windows port branch, confirm build tooling, and make osstack the tracker for the migration.

Acceptance criteria:
- `apps/desktop-tauri` builds on macOS and Windows as the baseline.
- Windows build prerequisites are documented.
- osstack cards exist for each phase.
- A feature parity checklist is checked into the repo.

Verification:
- `npm run build` from `apps/desktop-tauri` for a platform bundle.
- `cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked`.

### Phase 1: Shared Contracts

Define stable contracts between the desktop shell and backend before moving UI.

Tasks:
- Document the WebSocket and HTTP API surface used by the macOS app.
- Add TypeScript types for chat messages, engine events, provider configs, history records, modes, and sync settings.
- Extend the typed Rust bridge in `apps/desktop-tauri/src-tauri/src`.

Acceptance criteria:
- React UI can load engine health/status and send a basic agent message.
- TypeScript API types cover the settings panels required for feature parity.
- Contract tests exist for the Python backend routes used by the desktop shell.

### Phase 2: Windows Platform Layer

Implement the native Windows primitives behind Tauri commands.

Tasks:
- Audio capture with cpal/WASAPI, matching current sample rate/channel expectations.
- Global hotkey registration and hold/toggle behavior.
- Text injection with SendInput, plus clipboard fallback.
- Windows Credential Manager for ASR/LLM/Notion tokens.
- Tray, startup, notifications, open-file/open-folder helpers.
- Process supervisor for Python engine and local ASR servers.

Acceptance criteria:
- A user can press the configured hotkey, record microphone audio, transcribe, and inject/paste text into another Windows app.
- API keys are stored outside plaintext app config.
- App can start/stop the Python engine and show engine health.

### Phase 3: Feature Parity UI

Move the useful macOS capabilities into the React/Tauri shell while implementing the Vox Agent visual and interaction language.

Tasks:
- Chat window: sidebar, center chat, inspector/preview, input bar, streaming events.
- Floating capture bar with real native RMS/peak levels, status, target Agent,
  and progress (implemented; physical Windows qualification pending).
- Settings: ASR providers, LLM providers, modes, vocabulary, sync, history, model management, engine settings.
- Setup wizard and permission diagnostics.
- Login/local team state.
- History search, copy, replay, export.

Acceptance criteria:
- Every current macOS settings tab has a Windows equivalent.
- Existing provider selection and credential flows are available.
- The system style is recognizably Vox Agent, not a renamed VoxLog dashboard or a generic web admin console.

### Phase 4: ASR/LLM Providers

Ensure provider behavior matches macOS and supports Windows local/offline paths.

Tasks:
- Port cloud ASR clients or centralize them through the Python backend.
- Keep LLM calls provider-compatible: Doubao, Claude, OpenAI-compatible, Bailian, and configured custom endpoints.
- Package or document local ASR dependencies for Qwen/SenseVoice/Whisper.
- Verify proxy/network detection behavior on Windows.

Acceptance criteria:
- Cloud ASR providers pass smoke tests with real credentials.
- LLM polish/chat calls work through the same selected provider semantics.
- Local ASR path either works on Windows or is explicitly feature-flagged with an install flow.

### Phase 5: Data, Migration, and Sync

Make data portable and predictable between macOS and Windows.

Tasks:
- Define Windows app data directories.
- Reuse/migrate history, snippets, hotwords, modes, dictionary, Obsidian sync, Notion sync, and Git sync settings.
- Ensure SQLite WAL behavior and file locks are Windows-safe.
- Add export/import path for users moving from macOS to Windows.

Acceptance criteria:
- Fresh Windows install works without macOS state.
- Imported user data preserves history and provider choices, excluding secrets unless explicitly re-entered or exported securely.
- Obsidian/Notion/Git sync flows work with Windows paths.

Implementation checkpoint (2026-07-19): all engine-owned default writers now
use the canonical Vox Agent data directory. SQLite WAL, bounded busy waits,
foreign keys, online backup consistency, and a two-process file-lock probe are
implemented; the probe is enforced on `windows-latest`. Credentialed Notion/Git
and clean physical-device acceptance remain external release gates.

### Phase 6: Packaging and Release

Produce an installable Windows build with operational guardrails.

Tasks:
- Configure Tauri bundle targets for Windows installer.
- Package Python runtime or define bootstrap installer.
- Code signing and updater channel.
- Crash/log collection path.
- Release checklist and rollback plan.

Acceptance criteria:
- Clean Windows machine can install and run Vox Agent.
- App survives reboot/startup and can update.
- Logs are discoverable from the UI.

## osstack Card Set

Create or maintain these top-level cards:

1. `Vox Agent Windows Port: architecture and parity spec`
2. `Vox Agent Windows Port: Tauri shell and backend contracts`
3. `Vox Agent Windows Port: Windows platform layer`
4. `Vox Agent Windows Port: feature parity UI`
5. `Vox Agent Windows Port: ASR and LLM providers`
6. `Vox Agent Windows Port: data migration and sync`
7. `Vox Agent Windows Port: installer, signing, and release`

Each card should move through:

```text
triage -> todo -> ready -> running -> done
```

Blocked cards must include the missing dependency, account, credential, hardware, or Windows test environment.

## Parallelization

Safe to parallelize after Phase 1 contracts:

- UI parity work and Rust platform commands, as long as command signatures are fixed.
- Provider smoke tests and installer work.
- Data migration tests and settings UI implementation.

Sequential dependencies:

- Backend contract definitions before UI wiring.
- Credential storage before provider settings save/load.
- Audio/hotkey/text injection before end-to-end capture acceptance.
- Packaging after process supervision and local ASR decisions.

## Test Matrix

| Area | Verification |
|---|---|
| Frontend | TypeScript build, component smoke tests, browser/Tauri manual checks |
| Tauri Rust | `cargo check`, unit tests for path/credential/process helpers |
| Backend | Existing Python tests plus Windows path/process tests |
| Audio | WASAPI device list, recording, sample conversion, silence/noise cases |
| Hotkeys | hold, toggle, ESC abort, conflict handling |
| Injection | Notepad, browser text field, VS Code/editor, clipboard fallback |
| Providers | one smoke test per ASR/LLM provider family |
| Packaging | install, launch, update, uninstall, logs, startup |

## Key Risks

| Risk | Impact | Mitigation |
|---|---|---|
| macOS-only SwiftUI logic mixed with business logic | High | Move shared provider/settings semantics into backend or TypeScript contracts before UI work |
| Windows audio/text injection edge cases | High | Build early native spike before polishing UI |
| Local ASR packaging size and GPU/CPU variance | High | Ship cloud-first beta; make local ASR installable module if needed |
| Secret migration between Keychain and Windows Credential Manager | Medium | Do not silently migrate secrets; provide explicit secure export/import or re-entry |
| Python runtime packaging complexity | High | Decide early between embedded Python, sidecar binary, or user-managed runtime |

## First Sprint

Duration: 1-2 weeks.

Goals:
- Turn the Tauri scaffold into a real Windows-port shell.
- Prove engine startup, WebSocket connection, audio capture, hotkey, and one LLM polish path.
- Produce a visible parity checklist for remaining UI/settings.

Deliverables:
- Windows port README.
- Typed desktop/backend contract.
- Tauri commands for engine health, credential stub, audio device list, and global hotkey spike.
- First working capture-to-transcript smoke path.
- osstack board updated with phase status.

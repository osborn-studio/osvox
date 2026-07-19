# Vox Agent Windows Feature Parity Checklist

Date: 2026-06-15
Last verified: 2026-07-19
Owner: osstack card `card_05d6635c`

Canonical shell: `apps/desktop-tauri` (ADR:
`docs/decisions/2026-07-17-windows-tauri-mainline.md`). Status values below
separate implemented code from Windows hardware validation; they are not a
claim that the full port has shipped.

This checklist tracks which proven capabilities must migrate from the macOS `VoxLog` source module into the upgraded Vox Agent product. Matching the legacy UI by itself is not completion.

## Product Surface

| Area | macOS source | Windows target | Status |
|---|---|---|---|
| First-run setup | `macos/VoxLog/UI/Setup` | Tauri onboarding and Windows diagnostics | Implemented; Windows validation pending |
| Floating capture bar | `macos/VoxLog/UI/FloatingBar` | Tauri always-on-top capture window | Implemented with real native RMS/peak levels; Windows validation pending |
| Agent Cockpit | `macos/VoxLog/UI/Chat` plus Python `engine/**` | Three-pane task timeline, real Agent commands, authenticated engine events and inline approvals | Implemented in Tauri; Windows hardware validation pending |
| Settings | `macos/VoxLog/UI/Settings` | Vox Agent settings workspace for ASR, LLM policy, modes, diagnostics, sync, and history | Model policy, engine diagnostics, named modes, Obsidian/Notion/Git sync, versioned provider qualification, and shared ASR/LLM routes implemented; Windows device evidence remains |
| History | `HistoryStore.swift`, `/v1/history*` | Tauri history UI plus Python archive APIs | Search, session replay, text/ID copy, and Markdown/JSON export implemented; Windows validation pending |
| Vocabulary | `HotwordStorage.swift`, `SnippetStorage.swift`, dictionary APIs | Tauri vocabulary workspace plus shared dictionary contract | Corrections and protected-term display implemented in Tauri; Windows validation pending |
| Modes | `ModeStorage.swift`, `RecognitionSession.swift` | Shared mode schema and Windows hotkey bindings | Persistent named target/risk/privacy modes and per-mode global hotkeys implemented; Windows validation pending |
| Agent command center | Python `engine/**`, React org/team views | WebSocket event stream and task APIs | Implemented in Tauri; Windows hardware validation pending |

## Windows Platform Capabilities

| Capability | Required behavior | Windows implementation target | Status |
|---|---|---|---|
| Microphone capture | Record low-latency mono audio for ASR | Rust `cpal` over WASAPI | Implemented with 16 kHz mono WAV normalization; Windows hardware validation pending |
| Global hotkeys | Hold-to-talk, toggle, ESC abort, per-mode bindings | Tauri global shortcut or native hook | Hold/toggle, capture-scoped ESC, and conflict-safe persistent per-mode bindings implemented; Windows validation pending |
| Text injection | Insert polished text into active app | SendInput with clipboard fallback | Implemented with UIPI-aware fallback; Windows app-matrix validation pending |
| Secure secrets | Store ASR, LLM, Notion, sync credentials securely | Windows Credential Manager | Keyring implementation and migration complete; Windows validation pending |
| Tray | Show app status and quick actions | Tauri tray/menu | Engine start/stop and window actions implemented; Windows validation pending |
| Notifications | Task and capture completion toasts | Windows toast via Tauri plugin | Implemented; Windows notification permission validation pending |
| Startup | Optional launch at login | Tauri autostart or Startup folder/registry | Implemented; installed-app validation pending |
| File/folder open | Open logs, vocab files, exports | Tauri shell opener with Windows paths | Existing-path command implemented; Windows path validation pending |
| Process supervision | Start/stop Python engine and local ASR sidecars | Rust sidecar manager | Engine lifecycle, health, persistent DB and logs implemented; bundled sidecar validation pending |
| Installer/update | Clean install, update, uninstall | Tauri MSI/NSIS plus signing | MSI/NSIS config and Windows CI added; signing/update pending |

### Global voice HUD implementation evidence

The Tauri shell declares a second `voice-hud` window that is hidden at rest,
always on top, excluded from the taskbar, and non-focusable. The Rust owner
positions and shows it without calling `set_focus`, validates every update, and
hides it after completion, cancellation, or failure. The cockpit drives the
explicit `preparing`, `listening`, `processing`, `sent`, and `error` phases.

The listening meters use RMS and peak values calculated from the most recent
native `cpal` capture samples. Browser fallback capture reports zero instead of
inventing waveform motion. The HUD always names the target Agent and displays
release-to-send and ESC-to-cancel instructions; reduced-motion users do not get
the listening pulse.

Automated evidence covers the Tauri window contract, every phase transition,
stale-poll suppression, Rust payload validation, audio level math, no fake
random/WebAudio animation, and the 520×104 browser layout with a clean console
and no overflow. A physical Windows run is still required to qualify
WASAPI levels, monitor placement, focus preservation, global release-to-send,
and ESC cancellation; this document does not claim that hardware gate is done.

## Provider Parity

| Provider family | Current source | Windows target | Status |
|---|---|---|---|
| OpenAI-compatible LLM | `macos/VoxLog/LLM`, engine provider adapters | Shared backend contract and Vox Agent settings | OpenAI and bounded custom-compatible routes share one runtime client; live probe not yet run |
| Doubao/Volc LLM | Swift clients/tests | Backend-compatible adapter | Shared ARK chat-completions adapter and secure settings implemented; live probe not yet run |
| Bailian/Qwen LLM | Swift clients/tests, engine provider adapters | Backend-compatible adapter | Shared CN/US-aware chat-completions adapter implemented; live probe not yet run |
| Claude/Anthropic LLM | Swift client/tests | Shared runtime interface with native Messages wire contract | Secure settings, bounded client, and profile routing implemented; live probe not yet run |
| Ollama local LLM | Swift compatible client | Loopback OpenAI-compatible route | Runtime discovery, model setting, and main/fallback routing implemented; Windows model smoke not yet run |
| OpenAI Whisper ASR | Swift client, maintained runtime adapters | Backend upload path | Implemented and reported configured/unverified until a live probe passes |
| Qwen cloud ASR | Swift clients, maintained runtime adapters | Backend upload path | US/CN adapters implemented and separately qualified; live probe not yet run |
| Local Sherpa/SenseVoice | Real engine adapter with VAD and fixed-window fallback | Recommended Windows local runtime | Install/model commands, package-vs-asset discovery, Windows-safe temp files, and secret-free evidence CLI implemented; physical Windows audio smoke pending WIN-4D |
| whisper.cpp local | Python `pywhispercpp` adapter | Optional Windows local runtime | Real adapter fails closed on missing runtime/empty output; former Tauri placeholder transcription removed; Windows audio smoke pending |
| Qwen3 ASR local | Python `qwen-asr` adapter | Experimental high-quality local route | Explicit Python 3.12 install flow and fail-closed adapter implemented; model download and Windows audio smoke pending |
| Deepgram/Soniox/AssemblyAI/Baidu/Volc | Swift clients/tests | Prefer backend provider consolidation | Grouped as deferred instead of being falsely advertised; WIN-4C decision pending |

### Provider qualification evidence

`GET /v1/settings/provider-qualifications` is validated by the shared TypeScript
schema and the Rust desktop bridge. It reports provider implementation support,
credential presence, local runtime discovery, active main/fallback roles, and
live-probe status as separate fields. It never returns credential values and a
static refresh never contacts a provider. Cloud routes remain
`configured_unverified` until explicit credentialed evidence is captured on the
release platform. Local package/runtime readiness also remains separate from a
passed audio smoke. Run `py scripts/verify_windows_asr.py --require-windows`
for side-effect-free evidence, then add `--provider sherpa-sensevoice --audio
SAMPLE.wav --require-ready` for an explicit local smoke. The JSON stores only
audio byte count, transcript character count, and transcript SHA-256—not the
audio or transcript content.

## Data and Migration

| Data | Current source | Windows target | Status |
|---|---|---|---|
| History archive | SQLite via Python runtime and Swift store | Shared SQLite/archive APIs | Bounded portable export/import plus copy-only `recognition_history`/`voice_log`/`voice_events` import implemented with stable-ID local-wins merge; spawned-process WAL/file-lock probe runs in Windows CI |
| User settings | `UserDefaults` keys | JSON/SQLite settings contract | Atomic JSON settings, modes/hotkeys, provider routes, and non-secret sync settings are portable; legacy Swift `UserDefaults` inventory pending |
| Secrets | macOS Keychain | Windows Credential Manager | Keyring storage and atomic legacy migration implemented; Windows validation pending |
| Hotwords/snippets | User files plus `UserDefaults` migration | Shared dictionary API and user data directory | Corrections and protected terms import idempotently with local-wins conflict handling; legacy Swift file inventory pending |
| Obsidian sync | Swift/Python sync code | Windows path-safe sync | Authenticated, bounded, path-safe archive sync implemented; Windows filesystem validation pending |
| Notion sync | Swift client/tests | Backend or Tauri command flow | Rust transport uses Keychain/Credential Manager token, current Data Source API, schema repair, pagination, bounded uploads, 429 retry, and local-wins import; credentialed Windows validation pending |
| Git sync | `GitSyncEngine.swift` | Windows process/path-safe implementation | Shell-free dedicated-repo transport publishes stable per-device Vox Agent snapshots and imports peer history/vocabulary without storing credentials; Windows credential-helper validation pending |

### Windows SQLite evidence

All Python engine writers now resolve through `VOXAGENT_DATA_DIR`; the Windows
default is `%LOCALAPPDATA%\Vox Agent`, while macOS/Linux use `~/.voxagent`.
Legacy paths are allowlisted read-only migration inputs, not live write targets.
Connections use WAL, a 5,000 ms busy timeout, foreign keys, and `NORMAL`
synchronous mode. Backups use SQLite's online backup API so committed WAL pages
are included. `py scripts/verify_windows_sqlite.py --require-windows` starts two
spawned writer processes, holds the first write lock, verifies the second waits
and commits, then records only journal mode, timeout, wait duration, row count,
and `integrity_check`; it never records paths or row contents.

## Definition of Full Function

- A Windows user can install Vox Agent on a clean machine and complete setup.
- The app can record audio, transcribe it, polish it with the selected LLM, and inject or copy the result into another Windows app.
- All ASR/LLM settings visible on macOS have an equivalent Windows path, even if a high-risk local provider is behind an explicit install step.
- History, vocabulary, modes, sync, agent tasks, and exports work with Windows paths.
- Secrets are never stored in plaintext app configuration.
- The Tauri shell can supervise the Python engine and report actionable errors when dependencies are missing.
- Build, installer, and smoke-test instructions are documented.

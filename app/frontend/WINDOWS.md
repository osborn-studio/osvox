# VoxLog Windows Development

This folder is the recommended starting point for the Windows desktop port. The app uses Tauri 2, React, TypeScript, and a Rust native layer around the existing Python VoxLog/Vox Agent backend.

## Current Status

- React/Vite shell builds successfully on macOS.
- Tauri configuration exists, but Windows bundle targets and plugins still need to be added.
- Rust dependencies include `cpal`, which is the planned WASAPI audio capture path.
- The shared frontend/backend TypeScript contract starts in `src/api/contracts.ts`.
- The full migration plan lives in `../../docs/windows-port-osstack-plan.md`.
- The feature parity checklist lives in `../../docs/windows-port-feature-parity.md`.

## Required Windows Tooling

- Windows 10 or Windows 11.
- Node.js 20 or newer.
- Rust stable toolchain with Cargo.
- Microsoft Visual Studio Build Tools with the Desktop development with C++ workload.
- WebView2 Runtime.
- Python 3.11 or newer if the backend is launched from source.

## Baseline Commands

```powershell
npm install
npm run build
```

After Rust and Tauri are available:

```powershell
cargo check --manifest-path .\src-tauri\Cargo.toml
npx tauri dev
```

## Backend Expectations

The current frontend client expects the Python backend at:

```text
http://127.0.0.1:7890
```

The Windows shell must eventually own backend supervision:

- find a bundled or configured Python runtime,
- start the VoxLog backend,
- monitor `/health`,
- surface logs and actionable startup errors,
- stop sidecars during app shutdown.

## First Windows Spikes

1. Audio device enumeration and capture through Rust `cpal`.
2. Global hotkey registration for hold-to-talk and toggle recording.
3. Text insertion into Notepad with a clipboard fallback.
4. Windows Credential Manager read/write for provider secrets.
5. Engine health command exposed through Tauri `invoke`.

## Known Local Mac Limitation

`cargo check` cannot run in the current macOS workspace until Cargo is installed on this machine. The TypeScript/Vite baseline has been verified with `npm run build`.

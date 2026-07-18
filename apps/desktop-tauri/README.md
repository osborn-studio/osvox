# VoxLog2 Desktop Tauri

Canonical cross-platform desktop shell for VoxLog2.

This app owns the alpha desktop build and the Windows port. It uses a Rust/Tauri
shell plus a typed bridge to the existing VoxLog2 runtime. The earlier
`app/frontend` prototype was retired after the mainline decision recorded in
`docs/decisions/2026-07-17-windows-tauri-mainline.md`.

## Implemented scope

- Global hotkey and permission shell
- Browser/WebView audio capture and upload lifecycle
- Recent utterance contract bridge
- Output/undo command bridge
- Event contract types shared with the Python runtime

## Remaining Windows hardware work

- WASAPI hardware evidence and long-session capture tests
- SendInput text injection with clipboard fallback
- Tray, notification, and autostart UX
- Bundled Python/local-ASR sidecar and signed updater channel

The checked-in MSI/NSIS configuration and Windows CI compile gate validate the
portable code path; device-only evidence remains tracked in the parity checklist.

## Verification

```bash
cargo test --manifest-path src-tauri/Cargo.toml --locked
npm run build  # creates the platform bundle; MSI/NSIS requires Windows
```

## Layout

```text
apps/desktop-tauri/
├── package.json          # frontend shell placeholder
├── src/                  # frontend placeholder
└── src-tauri/
    ├── Cargo.toml
    ├── tauri.conf.json
    └── src/
        ├── commands.rs
        ├── contracts.rs
        ├── bridge.rs
        ├── secrets.rs
        ├── state.rs
        ├── lib.rs
        └── main.rs
```

## Credential storage and migration

Provider keys and the backend bearer token are stored in the operating-system
credential store through the Rust `keyring` crate. On first launch, the shell
checks `~/.voxlog2/.env` and `~/.voxlog/.env` for the four legacy provider API keys.
It copies missing credentials into the system store and atomically removes only
those secret assignments from the files, preserving non-secret settings and
comments. If any secure-store write fails, the source file is left unchanged.

Opening Settings rehydrates the running local backend from the credential store;
the backend does not need to persist those values itself.

The macOS alpha installer also imports or generates the backend service token
directly in Keychain. Its generated launch scripts retrieve that token at
process start, so the token no longer needs a plaintext `.env` assignment.

# VoxLog2 Desktop Tauri

Phase 0 skeleton for the VoxLog2 desktop shell.

This app is the future desktop entrypoint that will replace the current
SwiftUI/Python localhost shell with a Rust/Tauri shell plus a thin backend
bridge to the existing VoxLog2 runtime.

## Phase 0 scope

- Global hotkey and permission shell
- Audio session lifecycle events
- Recent utterance contract bridge
- Output/undo command bridge
- Event contract types shared with the Python runtime

## Not in this folder yet

- Full UI
- whisper.cpp binding
- Real audio capture
- Real paste/direct typing implementation

Those pieces should be added behind the command and contract boundaries that
are already scaffolded here.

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

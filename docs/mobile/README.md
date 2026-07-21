# VOXAGENT Mobile Companion

A functional Expo/React Native client for Vox Agent with `Converse`, `Capture`,
`Memory`, and `Agents` tabs. Capture/Memory/Agents retain shell-era mock
fallbacks; `Converse` is the P3.3 ephemeral two-person surface. This is not production
audio capture and not a marketing page — see `CLAUDE_BUILD_INSTRUCTIONS.md`
§10 for the scope this satisfies.

Location: `mobile/voxagent-companion/`

## Running the app

```bash
cd mobile/voxagent-companion
npm install
npm run start
```

This opens the Expo dev server (Metro). Use the Expo Go app, an iOS
simulator, or an Android emulator to load it, or press `w` to run in a
browser via `expo start --web`.

## Pointing the app at a running engine

The app uses `EXPO_PUBLIC_VOX_ENGINE_URL` when set and otherwise defaults to
`http://127.0.0.1:18900`. Start the engine first:

```bash
vox-engine start
# or, from the repo root:
python -m engine.cli start
```

If the engine is not reachable (wrong host, not started, request fails for
any reason), every API function in `src/api/client.ts` catches the failure
and falls back to typed mock/seed data, so the three tabs still render and
are fully interactive with no backend running.

For a physical phone, bind the engine to the LAN and configure the bundle
without editing tracked source:

```bash
uv run vox-engine start --host 0.0.0.0 --port 18900
EXPO_PUBLIC_VOX_ENGINE_URL=http://192.168.1.23:18900 npm run start -- --clear
```

`127.0.0.1` on a physical phone refers to the phone, not the Mac. The configured
URL accepts only an HTTP(S) origin: credentials, paths, query parameters, and
fragments are rejected. Use a trusted LAN; do not expose the development port
to the public Internet.

For an approved remote-conversation deployment, keep private host traffic and
the three allowlisted guest operations on separate origins:

```bash
EXPO_PUBLIC_VOX_ENGINE_URL=https://private-engine.example.test \
EXPO_PUBLIC_VOX_CONVERSATION_URL=https://conversation.example.test \
npm run start -- --clear
```

The public origin is used only by claim/replay/publish. Host create/end keeps
using the private engine origin. Missing `EXPO_PUBLIC_VOX_CONVERSATION_URL`
falls back to the engine origin for trusted-LAN development. See the
[P3.3 ingress contract](../security/p3.3-conversation-ingress.md).

## What's mocked vs. live

| Feature | Behavior |
| --- | --- |
| Converse (`FACE_TO_FACE`) | Creates one in-memory session with local host/guest capabilities, shows stable language panes, and replays versioned final speech/cited translation turns. No local mock success is fabricated. |
| Converse (`REMOTE_QR`) | Creates/scans a single-use five-minute invite, keeps capabilities in memory-only refs, clears the QR on claim, and replays after background/network interruption. No token is persisted. |
| Capture session creation | Calls `POST /v1/capture/sessions`; falls back to a locally generated mock session (`mock_cap_...`, status `RECORDING`) if the engine is unreachable. |
| Device pairing code | Calls `POST /v1/devices/pairing-codes`; falls back to a static `MOCK42` code + `voxagent://pair/MOCK42` payload. |
| Memory search | Calls `GET /v1/memory/search`; falls back to filtering an in-app seed list of memory nodes (summary, decision, action items, note). |
| Recent sessions / memory nodes | Calls `GET /v1/memory/recent`; falls back to the same seed list. Recent *sessions* shown in the Memory tab are always the local mock sessions (no session-list endpoint exists yet). |
| Action items | Calls `GET /v1/memory/action-items`; falls back to the `ACTION_ITEM`-typed seed nodes. |
| Token balance / ledger | Client functions exist (`getTokenBalance`, `getTokenLedger`) but are not wired into a screen yet; they follow the same live-then-fallback pattern. |
| Agents list, suggested prompts, MCP status row, pending-task status | Static placeholders — no agent execution is wired up in this shell. |

The app intentionally does **not** import `@voxlog/contracts`. The TS
interfaces in `src/api/client.ts` (`CaptureSession`, `MemoryNode`,
`MemorySearchResponse`, `Device`, `TokenBalance`, `PairingCode`, ...)
duplicate the camelCase field names from `packages/contracts/src` so the
Expo app stays dependency-self-contained. If the contracts package changes
shape, update `src/api/client.ts` by hand.

## Automated and real-device verification

```bash
npm --prefix mobile/voxagent-companion run typecheck
npm --prefix mobile/voxagent-companion test
```

These gates verify types and request behavior, not native hardware. Follow the
[real-device runbook](REAL_DEVICE_RUNBOOK.md) and attach a completed
[evidence sheet](REAL_DEVICE_EVIDENCE_TEMPLATE.md) for microphone capture,
backgrounding, network recovery, pairing, and MCP hardware flows. Device-only
rows remain release-blocking `PENDING` until a named operator verifies the
exact device and build.

For P3.3 conversations, use the dedicated
[conversation runbook](CONVERSATION_DEVICE_RUNBOOK.md),
[conversation evidence template](CONVERSATION_EVIDENCE_TEMPLATE.md), and
secret-free preflight:

```bash
uv run python scripts/verify_conversation_session.py \
  --evidence build/p3.3-evidence/preflight.md
```

## CLI equivalents

Every screen action has a CLI equivalent via the `vox-engine` entrypoint
(defined in `pyproject.toml` as `vox-engine = "engine.cli:main"`):

```bash
# Memory tab: search input
vox-engine memory search "Japan launch"

# Memory tab: recent sessions / nodes
vox-engine memory recent --days 7

# Capture tab: start demo session (hits the same session-create path)
vox-engine device simulate-record <paired-device-id>

# Capture tab: "Pair device"
vox-engine device pairing-code
vox-engine device pair <code> --owner <user_id> --workspace <ws_id>

# Agents tab: MCP status row
vox-engine serve-mcp

# Token balance (not yet surfaced in a screen)
vox-engine tokens balance
```

Run `vox-engine <command> --help` for full flag lists (e.g. `--pretty` for
human-readable output vs. raw JSON).

## Project layout

```
mobile/voxagent-companion/
  App.tsx                    Root component; hand-rolled bottom tab bar (no navigation library)
  app.json                   Minimal Expo config
  package.json                start / typecheck scripts
  tsconfig.json               extends expo/tsconfig.base, strict: true
  src/
    theme.ts                  Colors, spacing, radius, typography tokens
    api/client.ts              Typed fetch client + local contract-mirroring interfaces + mock fallbacks
    screens/
      CaptureScreen.tsx        Record button, mode/language/device chips, demo session, pairing
      MemoryScreen.tsx         Search, Today/Inbox segmented control, sessions, action items, grouped nodes
      AgentsScreen.tsx         Query input, suggested prompts, agent list, recent-context preview, MCP status
```

No navigation library is used on purpose — four tabs are cheap to hand-roll
with `useState` and avoids pulling in `react-navigation` for a shell this
small.

## Audio recording & upload

`CaptureScreen`'s **Record & upload audio** section records from the phone
mic via `expo-audio` and uploads the file to the capture session's
`POST /v1/capture/sessions/:id/audio` endpoint, then you can transcribe it
with `vox-engine capture process <id> --asr sherpa`. It runs a small state
machine — `idle → requesting-permission → recording → stopping → uploading →
uploaded / failed` — and distinguishes failure causes (permission denied,
recorder unavailable, upload failed, offline, server error).

**Verified locally:** `tsc --noEmit` (the whole screen + client), and
`vitest` unit tests for `uploadAudio` (`src/api/client.test.ts`) covering the
multipart request shape, URL/session-id encoding, and the live / server-error
/ offline `WriteResult` branches.

**Requires a real device or simulator to verify** (not exercised here): the
actual microphone capture, the OS permission prompt, the real recorded-file
URI from `expo-audio`, and the end-to-end upload success against a running
engine. `npm run test` runs in Node and stubs `fetch`/`FormData`, so it proves
the request construction and error handling but not native audio capture.

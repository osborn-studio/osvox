# VOXAGENT Mobile Companion

A functional Expo/React Native client for Vox Agent with `Converse`, `Capture`,
`Memory`, `Agents`, and `Approvals` tabs. `Converse` is the P3.3 ephemeral
two-person surface. Capture, Memory, Agents, and Approvals now fail closed in
release behavior:
offline and rejected requests are visible and cannot become fake entities or
fake successes. This is not production audio capture and not a marketing page
— see `CLAUDE_BUILD_INSTRUCTIONS.md` §10 for the scope this satisfies.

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

If the engine is not reachable, `src/api/client.ts` returns an explicit
`ENGINE_OFFLINE` result. Mutations never carry fallback `data`; reads show an
offline/unavailable state with empty content. Every 2xx JSON body is also
checked by a zero-dependency runtime validator before it reaches a screen.
Malformed or contract-drifted data returns `INVALID_RESPONSE` with no `data`.

An intentional demo build may point at a dedicated, seeded demo engine:

```bash
EXPO_PUBLIC_VOX_ENGINE_URL=https://demo-engine.example.test \
EXPO_PUBLIC_VOX_DEMO_MODE=true \
npm run start -- --clear
```

The demo-mode value must be exactly `true`. Successful read responses from
that engine are returned with `source: "demo"` and shown under a textual
**Demo data** banner. The app bundles no seed entities and still fails closed
if the demo engine is offline or rejects a request. Internal and production
TestFlight profiles must omit this variable or set it to `false`. Demo mode
never fabricates capture creation, pairing, upload, translation, or
agent-answer success.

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
| Capture session creation / upload | Calls the live endpoints and returns data only after a valid 2xx JSON response. Offline, rejected, and invalid responses are explicit failures. |
| Device pairing code | Calls `POST /v1/devices/pairing-codes`; failures never produce a local code or QR payload. |
| Memory search | Calls `GET /v1/memory/search`; a demo build labels successful data from its configured demo engine. |
| Recent sessions / memory nodes | Calls both `GET /v1/capture/sessions?limit=50` and `GET /v1/memory/recent`; a demo build labels successful demo-engine data. |
| Action items | Calls `GET /v1/memory/action-items`; a demo build labels successful demo-engine data. |
| Token balance / ledger | Client functions exist but are not wired into a screen. They return discriminated live/demo/failure results. |
| Agent query | Calls `POST /v1/agents/query`; an unavailable engine produces no answer object or placeholder answer. |
| Agents list, suggested prompts, MCP status row | Static navigation/content affordances; query execution itself is live and fail-closed. |
| Principal-scoped approvals | Authenticates `GET /v1/permissions/pending` and `POST /v1/permissions/approve`, reconciles while the screen is active, and keeps terminal rows only in memory. The tab is navigation-only; approve/deny exists only after the exact card scope and identity. Approval is disabled for offline, expired, incomplete, protected, or unexpected scope while a live opaque request may still be denied. |

The app intentionally does **not** import `@voxlog/contracts`. The TS
interfaces in `src/api/client.ts` (`CaptureSession`, `MemoryNode`,
`MemorySearchResponse`, `Device`, `TokenBalance`, `PairingCode`, ...)
duplicate the camelCase field names from `packages/contracts/src` so the
Expo app stays dependency-self-contained. If the contracts package changes
shape, update both `src/api/client.ts` and `src/api/validation.ts`, then add a
contract fixture to the Mobile tests. Validators check required known fields
while permitting additive response fields, so compatible server additions do
not break older signed builds.

The canonical conformance corpus is
`packages/contracts/fixtures/mobile-wire-v1.json`. It covers capture, audio
upload, memory, pairing, Agent answers, tokens, speech, translation,
conversation, and the current permission-control wire responses. Shared Zod
schemas and Mobile validators accept the same valid cases and reject the same
required-field, enum, and citation mutations. Mobile consumes a generated
local mirror so Expo remains workspace-independent:

```bash
npm run contracts:mobile-fixtures:sync
npm run contracts:mobile-fixtures:check
```

Edit only the canonical JSON, then regenerate the file under
`src/api/fixtures/`; CI rejects a stale generated mirror before running the
Mobile tests. The permission fixtures intentionally describe the engine's
current snake_case admin wire shape. TFI-12 owns principal scoping, gateway
exposure, and the Mobile approval UI; any wire change there must be additive
or versioned and update this corpus.

## Automated and real-device verification

```bash
npm --prefix mobile/voxagent-companion run fixtures:check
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
    api/client.ts             Typed fail-closed client + explicit demo-only read boundary
    api/validation.ts         Zero-dependency runtime response validators
    auth/                     Keychain persistence, in-memory bearer injection, connection probe
    components/
      ConnectionBanner.tsx    Text-and-shape live/demo/offline/unavailable status
    screens/
      ConnectionScreen.tsx     Credential onboarding and health/auth verification
      CaptureScreen.tsx        Record button, mode/language/device chips, live capture, pairing
      MemoryScreen.tsx         Search, Today/Inbox segmented control, sessions, action items, grouped nodes
      AgentsScreen.tsx         Query input, suggested prompts, agent list, recent-context preview, MCP status
```

No navigation library is used on purpose — four tabs are cheap to hand-roll
with `useState` and avoids pulling in `react-navigation` for a shell this
small.

## Secure workspace connection

The Mobile app starts behind a connection gate. A tester pastes a revocable
member credential issued by the Vox Agent administrator. The app first checks
the public engine health response, then verifies that credential against a
principal-scoped capture route. Only a successful credential is written to
`expo-secure-store` using the device-only, when-unlocked Keychain class.

Authenticated API helpers add the bearer value only when constructing the
request. Public guest invite claim/replay/publish calls never receive the
workspace credential. Capture, Memory, and Agent context are bound to the
verified workspace member; nodes owned by another member or workspace are
returned as not found. A `401` clears the runtime session and returns the app
to the connection gate; **Disconnect** clears Keychain state and unmounts all
business screens so capture, memory, Agent, and conversation state is dropped.

Connection failures distinguish DNS, TLS/certificate, network reachability,
invalid/revoked credential, authorization denial, and unhealthy engine
responses. Error objects, UI state, URLs, and diagnostics never contain the
credential.

## Privacy-safe diagnostics

Every Mobile request sends a bounded `X-Request-ID`. The engine and gateway
echo and propagate it while logging only the route template and transport
metadata. Mobile retains at most 20 content-free outcomes in process memory.
The signed-in **Diagnostics** action builds a report with app/build,
OS/device class, network outcome, endpoint class, bounded error code, and
correlation ID, runs a local privacy scan, then opens the native share sheet.

No audio, transcript, translation, memory body, prompt, token, capability, QR
payload, concrete URL/session path, credential, or user contact field enters
the report. No crash SDK is configured; use the
[TestFlight support runbook](TESTFLIGHT_SUPPORT_RUNBOOK.md) and validate a
saved report with:

```bash
uv run python scripts/verify_mobile_diagnostics.py /absolute/path/report.json
```

The canonical beta copy and unresolved contact-owner gates live in
[Internal TestFlight metadata](TESTFLIGHT_METADATA.md).

## Audio recording & upload

`CaptureScreen`'s **Record & upload audio** section records from the phone
mic via `expo-audio` and uploads the file to the capture session's
`POST /v1/capture/sessions/:id/audio` endpoint, then you can transcribe it
with `vox-engine capture process <id> --asr sherpa`. It runs a small state
machine — `idle → requesting-permission → recording → stopping → uploading →
uploaded / failed` — and distinguishes failure causes (permission denied,
recorder unavailable, upload failed, offline, server error).

The engine scopes every capture session to the authenticated principal.
Enterprise processing accepts only audio uploaded to that session; it does
not accept an arbitrary server filesystem path. Uploads default to a 100 MiB
limit, configurable with `VOXAGENT_MAX_AUDIO_UPLOAD_BYTES`.

**Verified locally:** `tsc --noEmit` (the whole screen + client), and
`vitest` unit tests covering the multipart request shape, URL/session-id
encoding, live / server-error / offline branches, malformed 2xx rejection,
and response-contract validation.

**Requires a real device or simulator to verify** (not exercised here): the
actual microphone capture, the OS permission prompt, the real recorded-file
URI from `expo-audio`, and the end-to-end upload success against a running
engine. `npm run test` runs in Node and stubs `fetch`/`FormData`, so it proves
the request construction and error handling but not native audio capture.

## Live speech PCM transport

`src/speech/useSpeechAudioStream.ts` uses Expo SDK 57 `useAudioStream` with
mono `int16` capture and forwards the native callback's actual sample rate.
`src/speech/transport.ts` serializes callbacks into ordered chunks, splits at
256 KiB PCM-frame boundaries, caps a stream at 6 MiB and 60 seconds, and
retries a failed idempotent chunk at most once. Stop releases the microphone
before completing the speech stream; cancel aborts the active network request,
releases the microphone, and then sends the authenticated terminal action.

Product-principal authorization and the stream-scoped capability are applied
by the Mobile client. Responses are checked against the same canonical fixture
corpus as the TypeScript gateway. PCM stays in transient memory and is never
placed in conversation state, AsyncStorage, audit, analytics, diagnostics, or
application logs.

The engine-side TFI-11A3 consumer feeds bounded rolling PCM snapshots through
the existing real ASR adapter and publishes stable partial/final transcript
revisions. `src/conversation/speechEvents.ts` is the TFI-11B bridge: it replays
those authenticated events, publishes accepted partials to the best-effort
conversation live channel, translates final references, and publishes one
idempotent cited final turn. Product-principal, speech-stream, and conversation
participant capabilities remain in closure memory and are never serialized.
Cold replay skips obsolete partials when the matching final is already present;
a translation failure leaves the final cursor retryable.

TFI-11C binds that path to the conversation screen with explicit start,
stop-and-translate, cancel, and one-retry controls. Its deterministic state
machine prevents overlapping capture/finalization, cancels capture on
background, serializes foreground reconciliation before another start, and
announces every state with text through the accessibility API. Remote
translation stays off until the participant checks the per-conversation consent
control. A non-retriable or exhausted failure can be dismissed without ending
the conversation.

Node tests prove transport ordering, retry bounds, cross-session rejection,
response drift rejection, citation matching, idempotent final keys, background
preemption, foreground serialization, network abort, microphone cleanup, and
accessible text controls. The native callback, OS permission path, real
on-device Sherpa event delivery, VoiceOver behavior, microphone indicator, and
two-pane convergence still require the named-device matrix.

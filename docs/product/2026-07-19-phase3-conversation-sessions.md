# Spec: P3.3 Face-to-Face and Expiring Remote Conversation Sessions

Status: Approved roadmap execution; implementation assumptions recorded below
Date: 2026-07-19
Milestone: P3.3

## Objective

Vox Agent will turn the shipped streaming-speech and cited-translation
contracts into a two-person product surface:

- `FACE_TO_FACE` presents two language panes on one trusted device;
- `REMOTE_QR` lets an authenticated host invite one temporary guest without
  giving that guest an account, device identity, admin credential, or access to
  any other Vox Agent API;
- both modes replay bounded translated turns after an app background/network
  interruption;
- temporary conversation state disappears when the session expires or the host
  ends it.

This is an upgraded Vox Agent capability. Device pairing, VoxLog history, and
the generic Agent chat conversation manager are not substitutes for P3.3.

## Product Assumptions

1. The host is an authenticated Vox Agent principal. A remote guest proves only
   possession of a high-entropy, single-use invite.
2. An invite expires after five minutes and can be claimed once. The resulting
   participant token expires with the conversation, at most 60 minutes after
   creation.
3. QR payloads contain only an opaque invite token and protocol version. They
   contain no transcript, user/org/device identifiers, backend credential, or
   raw API URL with embedded authority.
4. The first increment transports final speech and cited translation events;
   raw audio remains on the existing capture/streaming path.
5. Conversation turns are ephemeral in-memory state. They are not written to
   history, memory, analytics, or audit logs. Audit records contain only actor,
   session ID, action, mode, language pair, counts, and expiry state.
6. The local API gateway is never exposed wholesale to the internet. A remote
   deployment may publish only the explicitly documented public claim/replay/
   turn routes through an allowlisted ingress.
7. Physical iOS/Android background and camera/QR evidence is a release gate,
   not something unit tests can claim.

## Tech Stack

- Python 3.11/3.12, FastAPI, Pydantic v2, stdlib `secrets`, `hashlib`, `hmac`,
  monotonic clock, and `RLock` for the protocol authority.
- TypeScript, Fastify, and Zod in `@voxlog/contracts` for the typed gateway. The
  package name is compatibility-only; the contract product and schema names
  are Vox Agent.
- React Native/Expo mobile companion for face-to-face and QR join surfaces.
- Existing `voxagent.speech.event` v1 and `voxagent.translation.event` v1 as
  turn inputs. No new ASR or translation provider path is introduced.

## Commands

```bash
.venv/bin/ruff check .
.venv/bin/python -m pytest tests/test_conversation_sessions.py -q
.venv/bin/python -m pytest tests --ignore=tests/test_engine_e2e_claude.py -q
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm run test --workspace services/api-ts
npm run typecheck --prefix mobile/voxagent-companion
npm test --prefix mobile/voxagent-companion
```

## Project Structure

```text
engine/conversation_sessions.py          Ephemeral protocol authority
engine/api/conversation_sessions.py      Host and token-scoped HTTP routes
engine/app_context.py                    One broker per application instance
engine/server.py                         Explicit router composition
packages/contracts/src/conversation.ts   Versioned Zod wire contract
services/api-ts/src/routes/conversation.ts  Validation and header forwarding
mobile/voxagent-companion/src/           Two-pane and QR join client/UI
tests/test_conversation_sessions.py       Clock, replay, expiry, abuse tests
docs/security/                            P3.3 threat and ingress review
```

## Wire Contract

Schema identity: `voxagent.conversation.session`, version `1`.

Host routes require the normal engine principal:

- `POST /v1/conversation-sessions` creates `FACE_TO_FACE` or `REMOTE_QR`.
- `POST /v1/conversation-sessions/{id}/end` invalidates every invite and
  participant token immediately.

Public ingress allowlist:

- `POST /public/v1/conversation-sessions/claim` exchanges an opaque invite for
  one guest participant token.
- `GET /public/v1/conversation-sessions/{id}/turns?afterSequence=N` replays
  retained turns using `X-VoxAgent-Conversation-Token`.
- `POST /public/v1/conversation-sessions/{id}/turns` publishes one validated
  final-speech/cited-translation pair using the same token header.

Create returns a host participant token. `FACE_TO_FACE` additionally returns a
local guest token; `REMOTE_QR` instead returns an invite QR. Claim returns its
participant token once. Tokens are stored only as SHA-256 digests and compared
with `hmac.compare_digest`.

```python
turn = broker.publish_turn(
    session_id=session_id,
    participant_token=token,
    client_event_id="device-local-idempotency-key",
    speech_event=final_speech_event,
    translation_event=cited_translation_event,
)
assert turn["sequence"] > 0
```

The broker verifies that the speech event is final, both events cite the same
stream/segment/revision, the speech event session ID matches the conversation,
and source/target languages match the participant direction. Duplicate client
event IDs are idempotent; reuse with different content is a conflict.

## Code Style

- Use explicit `*` keyword-only protocol methods and injected clocks/token
  factories for deterministic tests.
- Validate booleans separately from integers.
- Return safe error classes/codes; never echo tokens, transcript text, provider
  responses, or hashes in errors/logs.
- Keep routers thin. Token, state, sequence, expiry, replay, and idempotency
  rules live in the broker.

## Testing Strategy

1. Unit: fake-clock invite/session expiry, single claim, replay rejection,
   constant-time token comparison path, idempotency, bounded capacity, and turn
   citation/language validation.
2. Engine HTTP: host authentication, public route isolation, identical 404/401
   behavior for expired/replayed/unknown secrets, no body-trusted host identity,
   and audit metadata without text/tokens.
3. Gateway contract: strict Zod bodies, token header forwarding, public route
   allowlist, encoded IDs/cursors, and upstream error preservation.
4. Mobile: two-pane state transitions, QR claim/reconnect, visible expiry, and
   no token persistence in AsyncStorage/log output.
5. External: two physical devices per supported OS family, foreground/
   background recovery, camera/deep-link handoff, adverse network, expiry, and
   replay matrix.

## Threat Model

| Threat | Control |
| --- | --- |
| QR photographed or forwarded | Five-minute TTL, one claim, one guest |
| Invite or participant replay | Atomic claimed/end state; token digest lookup |
| Session enumeration | Random 128-bit IDs; uniform not-found responses |
| Token leakage in logs/storage | Header/body only; no query token; hash-only broker; no persistence/logging |
| Guest reaches admin/history/device APIs | Separate `/public` allowlist; no principal minted; ingress path restriction |
| Cross-session event injection | Token bound to one session/role; speech `sessionId` and citations must match |
| Stale background client overwrites order | Server sequence plus client idempotency key and replay cursor |
| Transcript retained after conversation | In-memory bounded buffer removed on end/expiry; audit excludes text |
| DoS via sessions/turns | Global/session caps, bounded field sizes, TTL pruning, rate-limit-ready error codes |

## Boundaries

- Always: derive host identity from `Principal`; use opaque tokens; validate
  strict versioned payloads; keep raw audio out; run full Python/TS/mobile gates.
- Ask first: persist conversation text; support more than two participants;
  expose any non-`/public/v1/conversation-sessions/*` route; add a cloud ingress
  dependency; change five/60-minute lifetimes.
- Never: trust owner/workspace IDs from request bodies; reuse device pairing
  codes; put tokens in URL query parameters or analytics; claim physical-device
  success from simulators.

## Incremental Tasks

- [x] P3.3A: broker and versioned engine contract
  - Acceptance: expiry/replay/citation/idempotency/adversarial suite passes.
  - Files: broker, router, AppContext, engine tests.
- [x] P3.3B: shared Zod contract and limited gateway routes
  - Acceptance: strict validation and header forwarding tests pass; desktop
    capability advertises `conversation.session.v1`.
  - Files: contracts, gateway route/app/tests.
- [x] P3.3C: mobile face-to-face and remote join surface
  - Acceptance: two language panes, expiry/reconnect states, no stored token,
    typecheck and component tests pass.
  - Files: mobile client/screens/tests.
- [x] P3.3D: security/ops evidence and physical-device handoff
  - Acceptance: ingress allowlist/runbook, QR abuse matrix, and secret-free
    evidence script exist; unrun physical rows remain `PENDING`.

Implementation checkpoint (2026-07-20): all deterministic P3.3 A-D deliverables
are implemented. Mobile uses a separate origin-only public conversation ingress
for claim/replay/publish while host operations stay on the private engine
origin. The security ingress contract, abuse matrix, evidence generator, and
physical-device runbook are present. iOS/Android camera, deep-link, background,
adverse-network, and expiry rows remain explicitly `PENDING` until named
operators execute the exact release build; this is the intended P3.3D handoff,
not a claimed physical pass.

## Success Criteria

- Expired or claimed invites cannot be reused, including concurrent claims.
- Ending or expiring a conversation invalidates all participant tokens.
- A reconnecting participant can replay from a server cursor without duplicate
  turns or transcript/audio leakage.
- Only final speech with a matching cited translation can enter a turn.
- Face-to-face and remote modes use the same versioned turn grammar.
- The QR and every log/audit/evidence artifact contain no credentials,
  transcript text, source audio, user/org/device IDs, or token digests.
- All deterministic CI gates pass; physical-device rows remain explicitly
  pending until executed by named operators.

## Open Questions

- Which public ingress/reverse proxy will host only the `/public` allowlist?
- Which two physical iOS and Android devices/operators own the release matrix?
- Should a future opt-in action save selected phrases into P3.4 learning memory?

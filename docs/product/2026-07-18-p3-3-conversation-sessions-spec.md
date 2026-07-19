# Spec: P3.3 Face-to-Face And Remote QR Translation Sessions

Status: proposed for owner review

## Assumptions requiring owner confirmation

1. The mobile companion is the primary face-to-face host; the existing React
   web surface supplies the remote guest join experience.
2. Remote access uses an owner-configured, same-origin HTTPS Vox Agent gateway.
   This repository does not silently add a third-party relay or copy transcript
   data into a new cloud service.
3. An invite is single-claim and expires after 10 minutes. A claimed
   conversation expires after at most 4 hours and can be revoked immediately by
   the owner.
4. The QR URL carries an opaque invite secret in its fragment, not a bearer
   credential or transcript. The browser removes the fragment after claiming.
5. Guest capability tokens are random, scoped to one conversation and one
   participant, and stored only as hashes by the server. Web keeps a token in
   memory; Mobile uses `expo-secure-store` so background recovery does not place
   auth material in AsyncStorage.
6. Version 1 supports exactly two participants with one declared BCP 47
   language each. Translation turns cite finalized `speech.stream.v1` segments;
   the session API does not accept arbitrary transcript text.

## Objective

Build the first end-user multilingual conversation workflow on top of P3.1
streaming speech and P3.2 cited translation:

- On one phone, two people can use a calm, opposing two-pane face-to-face view,
  see explicit listening/processing/failure states, and read translations in
  their own language.
- A host can generate an expiring QR invite. A guest opens the same-origin web
  join page, claims it once, and participates without receiving the host's
  account credential.
- Backgrounding, transient network loss, duplicate submissions, expiry,
  revocation, and replay all have deterministic recovery or terminal states.

Success means the workflow is real and citation-grounded. Demo text, fabricated
latency, permanent QR codes, client-asserted identities, and raw transcript
content in security logs are explicitly out of scope.

## Product flows

### Face-to-face mobile

1. User selects two languages and grants remote-processing consent if the
   selected provider is remote.
2. App creates a conversation and a speech stream for the active side.
3. Active side holds the microphone control. The pane visibly enters listening;
   the opposite pane remains static and readable upside-down via a 180-degree
   layout transform.
4. Only a finalized speech segment can be submitted for translation. The UI
   shows source, translated text, confidence, provider, and a citation action.
5. Control switches sides. Network/provider failures render inline with retry;
   no translation text is invented.

### Remote QR

1. Authenticated host creates a conversation invite.
2. QR encodes
   `https://<configured-host>/translate/join#invite=<opaque-secret>`.
3. Guest page validates the fragment locally, claims it over HTTPS, replaces
   browser history to remove the fragment, and keeps the returned capability
   token only in memory.
4. A second claim, expired claim, cross-session token, revoked token, or guessed
   code fails with a generic response that does not reveal session existence.
5. Reconnect uses the capability token to fetch a bounded event cursor. Mobile
   may resume from SecureStore; Web asks the guest to rescan after a full reload.

## Contract and data model

Shared Zod contracts live in `packages/contracts/src/conversation-session.ts`.
Python mirrors the validated wire shape at its API boundary.

```ts
type ConversationSession = {
  id: string;
  status: "WAITING" | "ACTIVE" | "COMPLETED" | "EXPIRED" | "REVOKED";
  hostUserId: string;       // response metadata, never accepted from body
  workspaceId: string;      // derived from principal
  hostLanguage: string;
  guestLanguage: string;
  createdAt: string;
  expiresAt: string;
  lastSequence: number;
};

type ConversationInvite = {
  sessionId: string;
  qrPayload: string;
  expiresAt: string;
};

type ConversationCapability = {
  session: ConversationSession;
  participantId: string;
  participantToken: string; // returned exactly once
  expiresAt: string;
};
```

Persistent SQLite tables are owned by one `ConversationSessionStore` created by
`AppContext`; route constructors never create schema. Stored records include:

- conversation: IDs, derived org/user ownership, languages, status, timestamps;
- invite: SHA-256 secret hash, expiry, claimed/revoked timestamps, attempt
  counters and cooldown metadata;
- participant: random ID, role, token hash, issued/last-seen/revoked timestamps;
- event: monotonic sequence, typed operational payload and translation/source
  identifiers. Raw audio, source text, translated text, invite secrets and
  capability tokens are not written to the security audit log.

## API

Owner routes require the normal principal. Participant routes require
`X-VoxAgent-Conversation-Token`. Claim is the only unauthenticated mutation and
has a bounded per-IP plus per-invite attempt policy.

| Method | Path | Authorization | Purpose |
| --- | --- | --- | --- |
| POST | `/v1/conversation-sessions` | principal | Create two-party session |
| POST | `/v1/conversation-sessions/{id}/invites` | owner | Rotate/create invite |
| POST | `/v1/conversation-sessions/claims` | public, rate-limited | Single claim; token returned once |
| GET | `/v1/conversation-sessions/{id}` | owner or scoped token | Resume state |
| GET | `/v1/conversation-sessions/{id}/events?after=` | owner or scoped token | Bounded reconnect cursor |
| POST | `/v1/conversation-sessions/{id}/turns` | owner or scoped token | Submit final segment references |
| POST | `/v1/conversation-sessions/{id}/complete` | owner | Complete and revoke capabilities |
| DELETE | `/v1/conversation-sessions/{id}` | owner | Revoke immediately |

Mutation bodies are strict and reject unknown fields, booleans for numeric
values, body-supplied owner/workspace/role, raw transcript text, non-final
segments, language mismatch, and more than eight source references.

## Threat model

| Threat | Control | Verification |
| --- | --- | --- |
| QR copied from screen/history | fragment secret, 10-minute TTL, one claim | expiry and second-claim tests |
| Brute-force claim | high-entropy token, generic error, rate/cooldown bounds | adversarial attempt tests |
| Token database disclosure | SHA-256 of 256-bit random tokens only | store inspection test |
| Cross-tenant/session access | principal-derived ownership and scoped token lookup | matrix tests |
| Replay/duplicate turn | principal/participant-scoped idempotency key | concurrency tests |
| Transcript leakage | reference-only request and metadata-only audit | audit payload tests |
| URL/log/referrer leakage | invite in fragment; remove after claim; `Referrer-Policy: no-referrer` | browser/network test |
| Stale background client | expiry/revocation checked on every request | fake-clock recovery tests |

Production invite generation refuses a public base URL that is non-HTTPS,
contains credentials/query/fragment, or is not explicitly configured. Localhost
HTTP is permitted only in development/test mode.

## UI and design

Mobile adds a fourth `Translate` tab and a focused `ConversationScreen` split
into two equal panes. It reuses shared spacing/color tokens, status is never
color-only, recording is always visibly indicated, and failures are inline.
The far pane uses a 180-degree transform only for its content; controls keep
logical accessibility order and accessible names. Reduce Motion disables any
listening pulse.

Web adds a `/translate/join` route, not an admin card. It has explicit waiting,
claiming, active, reconnecting, expired, revoked and offline states; no token is
written to localStorage/sessionStorage. It ships with a restrictive same-origin
CSP, `Referrer-Policy: no-referrer`, keyboard-operable controls, an ARIA live
status region, and no decorative gradients/animation.

## Commands

```bash
.venv/bin/python -m pytest -q tests/test_conversation_sessions.py
.venv/bin/ruff check engine tests
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
(cd mobile/voxagent-companion && npm run typecheck && npm test)
npm run typecheck --workspace apps/web-console
npm test --workspace apps/web-console
npm run build --workspace apps/web-console
```

Browser verification uses the known localhost web dev server only. It checks the
visual states, accessibility tree, console, same-origin network calls, history
fragment removal and response headers without reading token storage.

## Project structure and code style

- `packages/contracts/`: strict camelCase Zod wire schemas.
- `engine/conversation_sessions.py`: store/service with injected clock and
  randomness for deterministic expiry/replay tests.
- `engine/api/conversation_sessions.py`: context-bound routes and auth guards.
- `services/api-ts/src/routes/`: schema-validating proxy; no identity rewrite.
- `mobile/voxagent-companion/src/screens/`: native face-to-face host UI.
- `apps/web-console/src/views/`: remote guest route and presentation.

Services return typed results and domain errors; routes translate those errors
to generic HTTP responses. UI components separate transport/state from visual
presentation and use existing design tokens rather than inline hex/spacing.

## Testing strategy

- Contract: valid/invalid schema, unknown fields, URL and BCP 47 bounds.
- Python unit/integration: fake clock, one-time claim, expiry, revocation,
  cooldown/rate bounds, token hashing, tenant isolation, event cursor,
  idempotent/concurrent turns, metadata-only audit.
- Gateway: strict request and upstream response validation; forward principal,
  conversation token and stream token without logging them.
- Mobile: state reducer for foreground/background/offline/retry, pane direction,
  explicit unavailable behavior, SecureStore adapter mocked at the boundary.
- Web: claim/history cleanup, terminal states, keyboard/a11y labels, no storage.
- Real devices: named iOS and Android operator matrix for microphone permission,
  orientation, background/foreground and network loss. These remain `PENDING`
  until actual hardware evidence exists.

## Boundaries

- Always: strict schemas, principal-derived ownership, HTTPS for remote QR,
  hashed server secrets, bounded cursors/TTLs, explicit consent, metadata-only
  audit and deterministic fake-clock tests.
- Ask first: approve the configured self-hosted HTTPS transport assumption and
  adding `expo-secure-store`; any third-party relay, database category beyond
  operational session metadata, CORS change, or CI/deployment change.
- Never: put account credentials in QR, store Web tokens client-side, accept raw
  transcript text as a cited turn, log secrets/content, claim physical-device
  success without named-device evidence, or silently fall back to mock output.

## Implementation tasks

- [ ] Contract + threat-model tests (shared schema, failure vocabulary).
- [ ] Persistent store/service + fake-clock replay/expiry/tenant tests.
- [ ] Authenticated/public claim API + audit/rate-limit integration tests.
- [ ] Gateway proxy + contract and secret-forwarding tests.
- [ ] Mobile face-to-face state reducer, SecureStore adapter and two-pane UI.
- [ ] Web same-origin join route and browser accessibility/security verification.
- [ ] Network/background recovery evidence and osstack proof update.
- [ ] Physical iOS/Android matrix (external named-device gate).

## Success criteria

1. A QR invite can be claimed once before expiry; replay, expiry, rotation and
   revocation fail closed without leaking session existence.
2. Owner and guest can access only their conversation; adversarial cross-org,
   cross-session and cross-participant tests pass.
3. Both face-to-face panes submit only authenticated final segment references
   and display the P3.2 translation event, confidence and citations.
4. Duplicate/retried turns never create duplicate provider work or events.
5. Mobile recovers after background/network loss from a bounded cursor; Web
   handles transient reconnect and requires a rescan after full reload.
6. Automated Python/TypeScript/Mobile/Web gates pass; browser console is clean,
   headers and accessibility tree are verified.
7. Hardware claims remain pending until named iOS and Android evidence is
   attached. Code completion must not relabel that external gate as passed.

## Open questions

1. Approve the recommended owner-configured same-origin HTTPS gateway, or name a
   relay/deployment provider that should own remote reachability?
2. Approve `expo-secure-store` for mobile capability-token recovery?
3. Is the default 10-minute invite / 4-hour conversation lifetime acceptable?


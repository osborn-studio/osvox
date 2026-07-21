# P3.3 conversation real-device runbook

Status: required handoff; physical iOS/Android evidence is not yet claimed

This runbook verifies the `Converse` surface on two supported physical devices.
It never asks an operator to attach a QR image, capability, transcript,
translation text, source audio, account/device identifier, serial number, or
token digest.

## 1. Freeze the candidate

- Record the exact Git commit and signed build identifier.
- Assign named iOS and Android operators and record device model/OS without a
  serial, advertising ID, account ID, or device ID.
- Use synthetic, non-sensitive phrases. Keep screenshots framed so no QR or
  conversation content is visible.
- Select a trusted-LAN-only exercise or deploy the provider-neutral ingress
  contract in `docs/security/p3.3-conversation-ingress.md`.

## 2. Run deterministic preflight

From the repository root:

```bash
uv run python scripts/verify_conversation_session.py \
  --evidence build/p3.3-evidence/preflight.md
```

Optionally add `--engine-url <private-or-trusted-engine-origin>` to probe its
origin-only `/health` endpoint without reading or recording the response body.
Do not pass the allowlisted public conversation origin: it must deny `/health`.
Any automated `FAIL`
blocks physical testing. `PENDING` device rows are expected at this stage.

## 3. Configure origins and launch

Trusted-LAN development uses the same LAN origin for private and public paths:

```bash
cd mobile/voxagent-companion
EXPO_PUBLIC_VOX_ENGINE_URL=http://192.168.1.23:18900 npm run start -- --clear
```

An approved remote deployment separates host/private and guest/public traffic:

```bash
EXPO_PUBLIC_VOX_ENGINE_URL=https://private-engine.example.test \
EXPO_PUBLIC_VOX_CONVERSATION_URL=https://conversation.example.test \
npm run start -- --clear
```

The host must have private-origin reachability. The guest build must be pinned
to the matching public origin. Never edit source to insert an address and never
put credentials, paths, query parameters, or fragments in either variable.

## 4. Execute the matrix on iOS and Android

Use a fresh session for each destructive/expiry scenario.

| Flow | Procedure | Pass condition |
| --- | --- | --- |
| Face to face | Start `FACE_TO_FACE`; verify two fixed language panes and active state. Feed a synthetic final-speech/cited-translation pair through the existing P3.1/P3.2 producer. | Each pane preserves its chosen language identity and renders spoken/translated sides correctly. |
| Remote camera claim | Host creates `REMOTE_QR`; guest scans once. | Host leaves waiting, both become active, QR disappears immediately. |
| Remote deep link | Open a fresh `voxagent://conversation/join#v=1&token=...` directly on the guest. | One claim succeeds; a second open shows the bounded expired/used state. Do not capture the URL. |
| App background | Background guest, publish synthetic turns, foreground guest. | Reconnecting state appears and missing sequences replay once in order. |
| Adverse network | Disable the guest network during replay/publish, then restore it. | No fabricated turn; UI reconnects and replays without duplicates. |
| Invite expiry | Leave an unclaimed invite for more than five minutes. | Countdown reaches zero; claim fails without revealing why or echoing input. |
| Session expiry | Keep a session across its configured lifetime. | Both participants enter expired state and in-memory capabilities clear. |
| Host end | Host selects `End for everyone`. | Both participants stop replay/publish; capabilities clear; QR remains absent. |
| Camera denial/retry | Deny camera once, grant it in OS Settings, retry scan. | Inline recovery copy appears and a fresh invite can be scanned. |
| Malformed link | Exercise wrong scheme/path/version, query token, and extra fragment fields. | Every malformed payload is rejected before a claim request. |

## 5. Validate the edge and privacy boundary

- From outside the private network, verify only the three approved public
  method/templates are reachable and all private/API documentation paths are
  denied before Fastify.
- Inspect mobile, edge, gateway, engine, and audit output for the verification
  window. Record only pass/fail and redacted artifact references.
- Confirm no stored mobile preference/database contains participant or invite
  capabilities after background, end, expiry, and process restart.
- Confirm neither QR nor deep link includes an API origin, transcript,
  account/device identifier, or private engine credential.

## 6. Sign off truthfully

Copy `docs/mobile/CONVERSATION_EVIDENCE_TEMPLATE.md`, fill only redacted
references, and replace a row with `PASS` only when the named operator has
evidence from the exact physical device and build. A `FAIL` needs a linked
issue and full affected-flow rerun. Simulator output cannot close a physical
row.

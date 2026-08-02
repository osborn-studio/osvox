# TestFlight Support and Privacy-Safe Diagnostics

Status: automated implementation and owner-approved support contacts ready;
signed build and named-device evidence pending.

## Purpose

This runbook lets an internal tester report a connection or request failure
without sending voice content. Vox Agent does not include a crash-reporting
SDK in the Internal TestFlight candidate. Support collection is manual and
user initiated.

## Approved support ownership

- TestFlight feedback recipient: `gilberthello@126.com`
- Privacy policy:
  [vox-agent-privacy.gilberthello.chatgpt.site](https://vox-agent-privacy.gilberthello.chatgpt.site)
- Incident owner: Apple Developer account holder / Vox Agent release owner,
  reached at `gilberthello@126.com`
- Apple Developer account region: mainland China

The release owner must send a test feedback message and confirm receipt before
inviting testers. A tester report that suggests unauthorized access,
disclosure, alteration, or loss is an incident, not an ordinary support ticket;
stop using the affected build and escalate it to the incident owner.

## What the diagnostic bundle contains

The `voxagent.mobile.diagnostics.v1` bundle contains only:

- app version, native build version, and execution environment;
- operating system/version and coarse class (`phone`, `tablet`, `desktop`, or
  `tv`), never device name, serial, advertising ID, or model identifier;
- `reachable`/`offline` network outcome;
- endpoint class (`loopback`, `private-lan`, `remote-https`, `remote-http`, or
  `invalid`), never hostname, URL, query, or path;
- bounded outcome code and request correlation ID;
- at most 20 of those request metadata rows, held only in process memory.

It never accepts or serializes audio, transcript, translation, memory body,
prompt, token, capability, QR payload, concrete session path, credential,
email, phone number, tester name, or other contact data.

## Tester procedure

1. Reproduce the issue once. Do not paste private content into a bug title.
2. While still signed in, tap **Diagnostics** in the secure workspace bar.
3. Inspect the native share sheet. Share the generated JSON text with
   `gilberthello@126.com`, the approved Internal TestFlight feedback recipient.
4. In the human-written note, include only:
   - what control was tapped;
   - expected versus observed state;
   - approximate local time;
   - whether the device was on Wi-Fi, cellular, or offline.
5. Do not attach recordings, screenshots containing conversations, QR codes,
   credentials, contact lists, or memory content.

The share action performs a local schema, size, correlation, error-code, and
secret-pattern scan before opening the system share sheet. A failed scan
blocks sharing.

## Operator validation

Save the JSON portion of a tester report to a temporary file outside the
repository, then run:

```bash
uv run python scripts/verify_mobile_diagnostics.py /absolute/path/report.json
```

The command prints only `PASS` or bounded finding codes; it never prints report
values. Do not continue with a failing report.

For a passing report, copy one `correlationId` and search exact log metadata:

```bash
rg -F 'request_id=mobile-request_123' /absolute/path/engine.log
jq -c 'select(.reqId == "mobile-request_123")' /absolute/path/gateway.ndjson
```

The expected engine row contains method, route template, status, duration, and
request ID. The gateway row contains route template, status, duration, and the
same request ID. Stop and file a privacy incident if a query string, concrete
session ID, transcript, prompt, credential, or exception message appears.

## Retention and deletion

- Mobile history is memory-only and disappears when the signed-in app process
  ends.
- The tester controls the share destination and may cancel before sending.
- Support stores only the diagnostic JSON and a content-free issue summary for
  the shortest pilot-support window approved by the release owner.
- Delete rejected or unnecessary reports immediately; never import them into
  product memory or analytics.

## Crash-reporting decision

No third-party crash-reporting SDK is configured for the Internal TestFlight
candidate. This avoids accidental collection of stack breadcrumbs, URLs,
screen text, or request payloads before a redaction policy has been reviewed.
If a later pilot adds crash reporting, it requires a separate threat review,
payload snapshot tests, retention owner, data-processing disclosure, and
opt-out decision.

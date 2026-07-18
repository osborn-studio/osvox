# Mobile real-device verification runbook

Status: hardware evidence required for every release candidate
Applies to: VOXAGENT Companion on physical iOS and Android devices

This runbook separates automated readiness from native-device evidence. A green
TypeScript or unit-test run does not prove microphone permissions, background
behavior, network recovery, or physical pairing.

## 1. Scope and prerequisites

- Use the exact commit and app build proposed for release.
- Put the phone and engine host on the same trusted LAN. Do not expose port
  `18900` to a public network.
- Record the device model, OS version, operator, commit, and timestamps.
- Install the Mobile dependencies with `npm ci`.
- Install Python dependencies with `uv sync --extra dev --extra mcp --extra asr`.
- Keep app and engine logs for the verification window. Do not attach API keys,
  pairing codes, bearer tokens, raw private audio, or unredacted transcripts.

## 2. Start a device-reachable engine

Find the engine host's LAN address, then bind the engine to the LAN interface:

```bash
uv run vox-engine start --host 0.0.0.0 --port 18900
```

From another device on the same network, confirm that
`http://<LAN-IP>:18900/health` returns `{"status":"ok", ...}`. A physical
phone must not use `127.0.0.1` or `localhost`; those addresses refer to the
phone itself.

## 3. Run the automated preflight

In a second terminal, generate the release evidence sheet:

```bash
uv run python scripts/verify_mobile_device.py \
  --engine-url http://192.168.1.23:18900 \
  --platform iOS \
  --device-model "iPhone 16" \
  --operator "release-operator" \
  --exercise-pairing \
  --evidence build/mobile-evidence/ios.md
```

Use `--platform Android` for an Android device. The preflight runs Mobile
typechecking and unit tests, checks the engine through the same LAN origin,
validates the pairing-code response shape without recording the code, and
confirms that `vox.list_devices` and `vox.invoke_device_tool` are registered.
Any automated `FAIL` blocks the device pass.

## 4. Launch the exact app build

Expo substitutes `EXPO_PUBLIC_VOX_ENGINE_URL` at bundle time:

```bash
cd mobile/voxagent-companion
EXPO_PUBLIC_VOX_ENGINE_URL=http://192.168.1.23:18900 npm run start -- --clear
```

Open that build on the identified physical phone. Do not edit `client.ts` to
change environments, and never put credentials or query-string tokens in the
URL. For a release build, set the same environment variable in the signed
build job and record the build identifier in the evidence sheet.

## 5. Capture and recovery matrix

Perform each row and replace `PENDING` only after attaching the stated
evidence.

| Flow | Procedure | Required evidence |
| --- | --- | --- |
| Permission denial | Deny microphone access, verify the error copy, grant access in OS Settings, retry. | Screenshot/screen recording and app log. |
| Live capture | Record at least 10 seconds, stop, and upload. | Session ID, non-zero byte count, app and engine timestamps. |
| Long-audio ASR | Process the uploaded session with `uv run vox-engine capture process <session-id> --asr sherpa`. | Transcript segment IDs/timestamps; no raw private audio in the report. |
| Background/resume | Background and resume while idle, recording, and uploading. | Observed state for each transition; crash/data-loss evidence if failed. |
| Network loss | Disable Wi-Fi during upload, verify the offline state, restore the network, and retry. | Failure UI, recovery UI, and successful final session ID. |
| Pairing | Generate/scan a fresh QR code and claim it to the test workspace. | Device ID and paired audit event; never attach the code itself. |

## 6. MCP and hardware flow

Start the MCP server on the engine host:

```bash
uv run vox-engine serve-mcp
```

Through an MCP inspector/client configured for that process:

1. Call `vox.list_devices` and find the newly paired device ID.
2. Call `vox.invoke_device_tool` with a harmless test tool and arguments.
3. Trigger the simulated record event with
   `uv run vox-engine device simulate-record <device-id>`.
4. Confirm that a capture session exists and that the engine audit/session IDs
   line up with the device and MCP invocation.

Record IDs and timestamps, not secrets or private content. A source-level MCP
registration check is not a substitute for this end-to-end pass.

## 7. Sign-off and failure handling

Start from [REAL_DEVICE_EVIDENCE_TEMPLATE.md](REAL_DEVICE_EVIDENCE_TEMPLATE.md)
or the generated file under `build/mobile-evidence/`. The release is blocked
while any required row is `PENDING` or `FAIL`.

For a failure, preserve the evidence, add a reproducible issue with the exact
commit/build and device, and rerun the full affected flow after the fix. Do not
reuse a prior build's pass as evidence for a new release candidate.

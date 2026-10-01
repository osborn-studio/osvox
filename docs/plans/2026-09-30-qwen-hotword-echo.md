# Local Qwen vocabulary echo repair

## Cause and scope

The owner confirmed Qwen3-ASR-0.6B. The helper constructed `Vocabulary: ...` from
the effective hotword file and supplied it as generative context for every
transcription. Reported output repeated that literal prefix and list. This is
prompt contamination, not a character-encoding fault. The source path is verified;
no original recording was supplied, so other recognition errors cannot be fully
attributed or reconstructed from the damaged transcript alone.

The helper now performs audio-only inference across WebSocket, HTTP and
OpenAI-compatible JSON/SSE. The launcher still accepts `--hotwords-file` for
compatibility but explicitly ignores it. Local Qwen vocabulary biasing is disabled
until a validated mechanism exists. Other providers' native hotword support and
user vocabulary files remain unchanged. No keyword blacklist or output stripping
removes technical terms that the speaker actually says.

## Verification

- Six regression tests fail on the original helper and pass on the repaired one.
  Tests exercise partial/final transcription and all four transports, with a fake
  inference session and NumPy shim; they are not model-quality evidence. Two
  additional launcher cases verify compatibility without reading the hotword file
  (eight passing cases total).
- Account lifecycle harness and macOS Swift build pass using the explicit macOS
  26.5 SDK. This is standalone harness evidence, not an XCTest run.
- Real local 0.6B model, 4-bit runtime, outbound networking denied: existing
  synthetic English and Chinese audio correctly returned “Hello, this is an
  offline speech recognition test.” and “你好，这是离线语音识别测试。”.
- Installed applications and previously published DMGs have not been changed.
  A rebuilt installer/helper is required before users receive the fix.

## Cloud settings guidance

Both the Feishu account endpoint and backup service endpoint are
`https://api.osbornvox.com`. Do not append `/v1/auth/feishu/callback`; that path is
for the Feishu developer-console redirect setting, not the desktop endpoint.
New installations default to the cloud origin. All valid saved origins, including
legacy loopback settings, stay unchanged to preserve existing login sessions.
Existing users must explicitly select the cloud address and sign in there;
credentials, existing backup configuration and queued records never migrate
automatically. An unconfigured
backup form pre-fills the login origin without enabling backup.

At inspection the cloud runtime had no backup targets and delivery was disabled.
The owner confirmed the original target alias is `vox`; retain that alias for
the intended cloud configuration. It still requires a server-side mapping to the
authorized Vox group before becoming usable. Keep backup disabled until an
administrator maps an authorized destination and enables delivery. Use account
login for credentials; never paste the app secret or QR token into backup settings.
Do not save an incomplete target configuration. Preserve the six queued records
shown in the screenshot; all six were marked as mismatching the current settings.

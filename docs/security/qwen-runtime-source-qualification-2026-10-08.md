# Qwen helper exact-source qualification — 2026-10-08

## Scope and behavior

Source candidate e5464d9918a9b1215ac92e297da6b84df1dcaf2b fixes duplicate chat-completions routes, returns an actual503 for an unconfigured LLM, validates audio/text requests before model initialization, and adds --runtime-self-check without opening models/listeners.

Malformed audio objects/Base64/odd PCM, empty messages, missing or non-string text roles/content, boolean or nonfinite/out-of-range temperature, boolean/nonpositive/noninteger max_tokens, nonboolean stream and malformed/deep JSON return generic400. Temperature range comparison intentionally precedes isfinite to avoid overflow on huge integer input.

## Validation and precise coverage

37 local tests passed with no skips:32 default-CI ASGI synthetic tests and5 explicit-runtime checks. Default-CI tests use existing fastapi/uvicorn/httpx; optional NumPy import is an unused scoped placeholder, inference is forbidden or replaced by fake transcribers/LLM. Success SSE, JSON audio, text, disabled LLM and503 are exercised. Native GPU checks require QWEN_RUNTIME_TEST_PYTHON and remain opt-in. No new dependencies/environment, real microphone, user audio, model downloads or Feishu calls. Scoped test Ruff and whitespace checks PASS.

Complete diff and full3-code-file source independently read by actual firstParty Claude CLI canonicalModel claude-sonnet-5-5. Full verdict APPROVE/source only/no blocking defects. Elapsed250.22s; reported list-price cost$0.2034314. Input hashes unchanged. Static reviewer did not run tests; test execution is separate evidence. Frozen prompt SHA256 97fea7b6c9c748bad0d7c47c2e78388c2723830c24dd90abdf52158261d7fc8a; raw verdict SHA256 0058aac1d27d0917e4265e6146b2fa58c8f47d4edc2ee3f4724afc6b1f1e420c.

An earlier13-test candidate16e0620 had separate APPROVE; initial90s review timeout is NOT_PASS. This document supersedes the13-only qualification.

## Exact3 code SHA256
- macos/qwen3-asr-server/server.py: 54bbc5ee6414715cfd97cba79f97ee86a15aa5fc7ea6620bc30ff29b3db0d405
- tests/test_qwen_runtime_self_check.py: 6dfeaa1deba5900f8b9c5080b52c93467db2022d3de023a383085d78e6a3c5d3
- tests/test_qwen_chat_request_boundary.py: 231afe4c15c26b97db85e3dd442cbc6a100ac3c9813c7a007eaf19a6e6a6b9f3

## Compatibility and retained follow-ups

Static Swift-source check: QwenFlashStreamASR uses base64EncodedString() without wrapping and stream=true; LocalServerCoordinator sends role=user/content=hi/max_tokens=1. No real client call was executed. Strict validation intentionally rejects whitespace-wrapped Base64 and odd PCM.

Nonblocking/pre-existing hardening remains: max_tokens has no upper bound; inference/context-overflow exceptions are not mapped; no request body size limit; arbitrary WAV chunk parsing still assumes44-byte header; text stream=true still returns JSON; self-check diagnostics are generic. Full SBOM/licensing/native build provenance NOT qualified by source review.

## GitHub and shared budget

PR89 remains Draft. Remote headd05a4ee43878ac7a1213d58941fd34e87f4e81e1 is the earlier13-test candidate; revised source is local only. First natural CI37715614288 was CANCELLED after additional shared in-flight usage was reported. No CI rerun, no new push, no budget changes.

PostedActions$135.804 at$200 hard stop was insufficient accounting for shared unposted/active/reserve amounts. Coordinator reported conservative shared projection$198.088 including Wiki run42; independent reconciliation is pending. Earlier isolated$10 Vox reserve is WITHDRAWN as push authorization; do not add it against posted-only remainder. Final push/CI requires one reconciled organization ledger under$200.

## Installation and release

Installed4.2.5 and helper sourcee5364edb1b78a66218281f2177b8de3fff721204 remain unchanged; revised source is not built/installed. Existing4.2.4 rollback artifact codesign strict/deep passed, but no rollback performed. Developer ID/notarization, physical macOS14, human microphone acceptance and exact native vendor build evidence remain waiting. Release NOT_READY; VoiceOver DEFERRED.

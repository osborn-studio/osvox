# Qwen runtime source qualification — 2026-10-08

## Problem and behavior

Two handlers previously registered the same /v1/chat/completions route, making text chat unreachable. The candidate uses one dispatcher, preserves audio ASR and optional text LLM routing, and returns HTTP503 when the LLM is not configured. Malformed JSON/body/message/content/audio/Base64/odd PCM and nonboolean stream return generic400 before model initialization. Strict Base64 refuses embedded whitespace; Swift default base64EncodedString remains compatible.

--runtime-self-check explicitly checks native imports and Metal[8,15] without model weights or listener. It is mutually exclusive with --model-path; failure returns a fixed diagnostic and nonzero exit.

## Frozen source and verification

Base main a8a98d057c0036e06416a7eeb80556c044343637; reviewed code candidate16e0620e279c5db2f801273d20b6b0d1a1d8eaa0. Exactly3 code files: macos/qwen3-asr-server/server.py; tests/test_qwen_runtime_self_check.py; tests/test_qwen_chat_request_boundary.py.

13 local tests passed with explicitly selected existing runtime, no skips:8 synthetic ASGI rejection cases and5 runtime/CLI/routing checks. Two test files Ruff PASS and server diff whitespace PASS. No new dependencies/environment/App installation/microphone/user audio/Feishu calls. Default CI does not set QWEN_RUNTIME_TEST_PYTHON, so these opt-in tests will skip there; CI green must not be represented as rerunning the13 native checks.

Final full3-file source and diff reviewed with actual Claude CLI Sonnet5.5 firstParty, canonicalModel claude-sonnet-5-5. Complete verdict APPROVE/no blockers. Elapsed92.33s, reported list-price cost$0.1706814. Pre/post input hashes match. Prior90s audit timed out and is not counted as passing. Audit is static review; reviewer did not execute tests.

## Retained review findings

Nonblocking follow-ups: reject empty text messages before inference; numeric/role validation (including boolean refusal); catch deeply nested JSON RecursionError; successful SSE/text/disabled-LLM fixtures; run dependency-light boundary tests in default CI; improve fixed self-check diagnostics. Existing scope does not solve request size/auth policy, arbitrary WAV chunks or text streaming. Do not treat source approval as closure of these items.

## Installation and release boundaries

Existing installed4.2.5 helper source e5364edb1b78a66218281f2177b8de3fff721204 is preserved. The boundary fix here is a new source candidate and has NOT been rebuilt or installed. Native vendor complete compilation evidence remains WAITING_UPSTREAM_BUILD_EVIDENCE; Developer ID signing/notarization/macOS14 physical acceptance and human microphone quality remain open. Release NOT_READY, VoiceOver DEFERRED.

Shared Actions budget observed$200 hard stop; reported used$135.804, remaining-at-most$64.196; last complete main CI estimated$1.102, reserve$10 for one natural PR CI. Usage posting delayed and organization shared; no budget changes or manual CI reruns authorized here.

## Source SHA256
- macos/qwen3-asr-server/server.py: da8d7c5cb1f6f6ce8ee8608bb538d5fa3388dc1c60627649939c23f685e4e481
- tests/test_qwen_runtime_self_check.py: 6dfeaa1deba5900f8b9c5080b52c93467db2022d3de023a383085d78e6a3c5d3
- tests/test_qwen_chat_request_boundary.py: 1ee204ec22da0064b7c07d1be0e9ba73528635bedd1e36174612c8867a471fe1

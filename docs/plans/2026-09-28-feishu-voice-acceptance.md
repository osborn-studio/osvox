# Phase 6 — Feishu voice drafts

Status: DONE_WITH_CONCERNS (implemented; real-device acceptance remains open).

Recording from a Feishu composer freezes account/origin/destination and produces
an in-memory draft. Switching conversations offers recovery to the original
conversation. Logout/revocation/cancel invalidates ownership. Draft transcription
never invokes Polish, snippets, clipboard injection, generic HistoryRecord,
input backup or Agent execution. Global dictation keeps its existing route.

The shared RecognitionSession owns capture; the composer adds controls using TF
voice tokens. Recording HUD remains visible after navigation. Stop is disabled
while preparing. Completion is an ID-scoped event; duplicate and late events
cannot write into a different account or target. Private audio is cleared on
completion, failure and cancellation, and denied to the generic audio getter.

## Verification evidence

- osstack Loop Engineering `task_5810b1ec`, reviewed run
  `run_e43e42cc-527e-42ba-b856-7370c0e00e52`: production outbox voice harness
  and native build passed. Final startup-cleanup edit also compiled successfully.
- Harness exercises target switching, stale/duplicate completion, logout, identity
  change, cancellation hook, revocation, same-account renewal and zero disk writes.
- Production conversation sending and reading harnesses passed after these changes.
- Explicit SDK: CommandLineTools MacOSX26.5.sdk. The default MacOSX27 SDK lacks
  a matching SwiftUI macro plugin on this host; selecting 26.5 fixes that build
  environment mismatch. XCTest was not run and is not claimed to have passed.
- Claude Opus 5.5 reviewed actor reentrancy and privacy repeatedly. Findings fixed:
  stale ASR subscriptions, post-await LLM events, old history cleanup touching a
  new session, scheduled stop ownership, connect-failure teardown races, private
  audio retention, reset reentrancy, and failure exits retaining draft routing.
  Final response: PASS (static scope). Local evidence: ignored
  `build/cloud-deploy/voice-audit7.json`.

## Remaining acceptance gates

These have not been simulated away or reported as physical-device passes:

- Real mic permission denial, missing keychain config and network failure UI.
- Start/cancel/switch/logout with an actual microphone and immediate global
  dictation afterward; confirm no draft audio/text enters generic history.
- Real Feishu tenant scope/API verification, authorized test send/read, and
  second-Mac scan login after approved cloud callback configuration.

Cloud conversation delivery remains disabled until its acceptance gates pass.

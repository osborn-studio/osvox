# Pinned catalog, resolver and offline import command

The compiled `QwenModelCatalog` pins Qwen3-ASR-0.6B revision
`5eb144179a02acc5e5ba31e748d22b0cf3e303b0` and the nine upstream files independently
checked in `v4.2.3-upstream-evidence.json`. Its digest is
`fa38dbb84faec2dc363a2761fbc628d1380ef0b5088e4d5836bc1be03984a0dc`.
The two bundler-added files are not treated as upstream provenance; their notice
review remains required before distributing new model media. This code selection
is not itself a signing or notarization claim.

`ASRComponentResolver.qwenModel` selects only that ID and digest, fully verifies
listed bytes, and reports missing/corrupt content. It never guesses snapshots,
selects 1.7B, uses a receipt as trust, downloads files, or falls back to another
location. The resolver is not connected to ModelManager or helper launch yet;
callers must run hashing off the UI actor. Existing App behavior is unchanged.

## Developer command

Build (no model operation occurs during compilation):

```sh
python3 scripts/build_model_import_cli.py --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

The binary accepts explicit existing canonical directories:

```sh
build/model-import/model-import import /absolute/private/store /absolute/model/source
build/model-import/model-import verify /absolute/private/store
```

`import` mutates only the supplied store; `verify` reads the model and creates
nothing. Success emits JSON with ID, revision, digest and verified path. Exit 2
means invalid arguments; exit 1 means an operation failure and never emits a
success receipt. No network code or model download is part of this utility.
The store root must already exist. Source symbolic links and group/world-writable sources are rejected. Read-only
foreign-owned and hard-linked source files can be copied; the resulting cache
must belong to the current user and have no shared hard links.
Do not point it at an installed App or an unrelated data directory as its store.

## osstack execution evidence — 2026-10-04

- `task_1b4ad226`, run `run_ce7284dd-5cc9-401d-8970-024c59aa7390`:
  catalog/resolver harness, full macOS build and diff check passed.
- `task_8595a700`, run `run_0af34765-73bf-48d1-be73-e1a1b7d27f04`:
  CLI compilation, 12 provenance/legacy tests, harness and Ruff passed.
- `task_61831a41` initially failed, revealing that the model ID validator rejected
  the dot in `qwen3-asr-0.6b`. Store and resolver now share a bounded validator
  which accepts version dots and rejects traversal/path forms.
- Its retry `run_1cb04f77-772b-4544-bb75-937b12a15699` passed CLI failure cases,
  preservation checks, harness, full macOS 26.5 build and diff verification.

Local state files are under `build/component-resolver`,
`build/component-import-cli`, and `build/component-import-failures-retry`.
The final harness has 80 checks; the CLI smoke test covers five exit cases and
four preservation/isolation assertions. These are executed host checks, not a
new Claude audit or a real-model import acceptance.

The real offline DMG was probed read-only, but hdiutil returned permission denied
and diskutil attached the device without completing its mount. That specific
attach process was stopped and its device `/dev/disk4` was successfully ejected.
No mounted media remains from the attempt, and no model import was claimed.
The installed App, original image and user model caches were not modified.

## Next executable steps

1. Resolve read-only media access;
   run a real pinned import on the SSD with network denied, then source-free reuse.
2. Add the persistent root and worker-task preparation to ModelManager and helper
   launch together; status and execution must use the same catalog. Test cancellation
   and generation changes before activating this in the installed App.
3. Complete ASR leases, crash-residual handling and runtime offline acceptance.
   Signing, notices and real-device validation remain separate release gates.

## Managed-cache startup integration (development, not installed)

The ASR launch path now checks `~/Library/Application Support/VoxLog/Components`
on a worker task against the compiled Qwen catalog. Import into that existing
private canonical directory using the CLI above to opt into this path. An absent
Components directory retains the legacy launch path during staged migration.
An existing empty, damaged, wrong-revision or symlinked directory fails closed;
there is no legacy fallback after that selection. Do not create an empty store
in a live installation until a validated import is ready. Existing SSD CLI
imports at arbitrary paths are not automatically selected.

The actor reserves a startup generation before suspending for verification,
checks it before launching, and cancels preparation on stop/caller cancellation.
The verifier checks cancellation between entries and 1 MiB reads; a blocked OS
read cannot be interrupted by this cooperative check. Managed helper launches
set HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE. These flags are not a network sandbox
or evidence of a real-model offline run. Legacy helper selection remains intact.

Validation: osstack task_7aee8dcf and task_ef7144a6; synthetic resolver tests cover
missing/valid/damaged selection and dangling links, plus deterministic cancelled
verification. The actor generation interleavings still require dedicated tests.
Claude Opus 5.5 was requested with tools/MCP disabled but the 60-second audit
timed out, so no new audit pass is claimed. ModelManager settings availability
still uses legacy heuristics; unified UI state, leases, real model loading,
formal signing and installed-App acceptance remain release gates.

Final checks: 95 model harness assertions, 11 ASR subprocess assertions and
full macOS 26.5 build passed. Loop run `run_f69b9bf2-f9bc-4f9e-b9a1-b35037ee176d`.

## Settings and provider-selection follow-up

Settings now runs the same `managedModelIfPresent` validation as helper startup
on a cancellable worker, displays checking/failure inline and offers recheck.
Leaving the view cancels its task; a cancelled older refresh cannot update state.
The managed store must pass its pinned manifest before settings offers Start.
A missing store still uses the legacy availability heuristic during migration,
and helper presence is not proof of successful runtime loading. The former
full-DMG-only instruction/link has been replaced by model/runtime guidance.

App startup preserves the selected local provider even when startup fails; it
no longer changes Keychain's provider choice to Volcano. Settings also exposes
manual helper startup errors inline. No audio is uploaded by these checks.

Loop `task_9af7ec96`, run `run_70a51fb6-945a-4a85-be0a-33ae1b9a315c`, passed
95 model checks, full macOS 26.5 build and diff verification. An initial host
build caught a SwiftUI composition error, corrected before the passing Loop.
Final inline startup-error text was separately rebuilt. GUI/VoiceOver and
real-model load are not verified by compilation; installed App remains unchanged.

Focused Claude CLI audit returned actual model `claude-opus-5-5`. Valid findings
were addressed: availability is now a managed/legacy/unavailable enum, legacy
results are labeled unverified, Stop remains accessible during verification and
failed checks, and import instructions have an explicit documentation link.
The cancellation finding was based on omitted context: the production verifier
already checks between file entries and read chunks, covered by the cancelled
verification fixture. It still cannot interrupt a blocked kernel read.

Residual findings: legacy helper detection is an existence heuristic; automatic
startup failure has no dedicated voice-surface banner yet; errors are currently
coarse rather than categorized; settings/startup may hash concurrently. This
is a focused review, not blanket approval or a real-device acceptance.

## Actionable CLI failures — 2026-10-05

The offline import/verify CLI now emits bounded diagnostic categories rather
than interpolating raw errors: busy, space, integrity, unsafe-path, read, write,
cancelled or invalid. Each includes a recovery hint. Exit codes stay 0 for a
verified JSON receipt, 1 for operation failure and 2 for usage errors. Failure
output never includes source/store paths; successful explicit verified_path is
unchanged. Busy instructions explicitly forbid deleting the lock file.

osstack task_f5cb0a45 / run_c52c2bc8-1fb2-4c8f-b3f8-055f71771feb passed CLI build,
original five failure cases, preservation checks, Ruff and diff validation.
A follow-up real flock-contention case also passed: import reports busy while
the lock is held, retains the lock and emits no receipt. Final six exit cases
and four preservation checks passed. Tests use temporary synthetic directories;
no real models, production cache or network were touched. Disk-full/hash-error
categories compile but were not newly fault-injected in this increment. No new
independent Claude audit is claimed. This changes the CLI, not App error UI.

## Real model offline acceptance — 2026-10-05

The unpacked release source `/Volumes/AIMATE_WORK/vox-qwen-release/model` was
available, removing the need to mount the DMG for this check. Created a fresh,
private, isolated SSD store at
`/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents-feishu-conversations/build/qwen-acceptance-p6xphbe8`.
No installed App or default Components cache was changed.

Using the compiled import CLI from revision `2313c7a` under macOS sandbox-exec
`(version 1)(allow default)(deny network*)`, with source writes additionally
denied, performed:

1. Import the unpacked source: exit 0, 2.65 seconds.
2. Independently verify the published cache: exit 0, 0.72 seconds.
3. Import again with a nonexistent source path: exit 0, 0.75 seconds. Same receipt
   and all nine projection file inode/size/mtime values unchanged; staging empty.

All receipts matched model `qwen3-asr-0.6b`, revision
`5eb144179a02acc5e5ba31e748d22b0cf3e303b0`, digest
`fa38dbb84faec2dc363a2761fbc628d1380ef0b5088e4d5836bc1be03984a0dc`.
These timings describe this machine/cache state, not a benchmark or SLA.

Then used existing `/Volumes/AIMATE_WORK/vox-qwen-release/venv/bin/python`
(mlx-qwen3-asr 0.4.4, mlx 0.29.3, numpy 2.5.3) under network-denied sandbox with
writes to the entire acceptance store denied. HF_HUB_OFFLINE and
TRANSFORMERS_OFFLINE were both 1; PYTHONDONTWRITEBYTECODE was 1. The actual
runtime operation was equivalent to:

```python
from mlx_qwen3_asr import Session
import numpy as np
session = Session(verified_path)
result = session.transcribe(np.zeros(16000, dtype=np.float32))
```

Exit 0; Session load plus one-second synthetic silence returned a
TranscriptionResult in 0.75 seconds. No microphone, employee content, real model
network request or Feishu call. Post-runtime CLI verification passed again.
No transcript quality assertion is made for silence. Runtime metadata lookup
for transformers found no installed distribution; that optional inspection was
not a runtime failure and nothing was installed to satisfy it.

osstack task `task_e1080ef7`, run
`run_dcd7f011-5701-41e4-8bd5-658b5826e462` checked receipts, runtime success and
fresh post-runtime verification. Local scripts/results are under ignored
`build/real-model-acceptance/` in the PR84 worktree. This supersedes the earlier
real-import/media-access blocker for this source. DMG mounting itself remains
unverified. Installed-App activation, bundled-runtime equivalence, helper
network protocol, real spoken audio, leases, signed updates and second-device
acceptance are still separate gates. No new Claude audit is claimed for this
execution-only increment; the existing source audit is unchanged.

## Real helper protocol acceptance — 2026-10-05 11:55 Asia/Shanghai

Closed the helper protocol gate listed above for the existing release runtime
and the isolated verified model projection (not the installed App). Launched
`macos/qwen3-asr-server/server.py --model-path <verified_path>` with the same
Python runtime and offline environment as the direct Session check. The helper
performed its production 4-bit quantization and warmup, announced a dynamic
loopback port, and returned `/health` with `status=ok`, `model_loaded=true`,
`llm_loaded=false`.

A loopback WebSocket client sent exactly 16,000 zero PCM16 samples, followed by
an empty binary frame. Received `completed`, no error and no transcript event.
This confirms the synthetic-silence protocol path, not speech accuracy or
microphone capture. Terminated and reaped only the test helper. Fresh CLI
verification of the managed projection passed afterward.

Sandbox profile denied network operations except localhost, and denied writes
to the entire acceptance store. The first harness attempt used an unsupported
literal-IP sandbox predicate and exited before helper startup; changing the
predicate to supported `localhost:*` fixed the harness. No production change
was required. No real Feishu calls, employee input, user configuration, default
model cache or installed application were used.

osstack task `task_d2fcd2da`, run
`run_2b3b5f92-03b2-4cfc-a19a-dab2f7c39937`: helper acceptance and post-run model
verification both exit 0. Local reproduction script `helper.py`, result
`helper-result.json`, and `HELPER-STATE.md` are in ignored
`build/real-model-acceptance/`. No new Claude audit is claimed for this
execution-only evidence. Installed-App activation, bundled-runtime equivalence,
real spoken audio, leases, signed updates and second-device acceptance remain.

## Synthetic bilingual speech — 2026-10-05 12:54 Asia/Shanghai

Extended real-helper acceptance beyond silence with four explicitly synthetic
macOS TTS utterances. `say -v Tingting` generated two Chinese samples;
`say -v Samantha` generated two English samples. Converted with
`afconvert -f WAVE -d LEI16@16000 -c 1`, then sent 6,400-byte PCM frames spaced
30 ms apart and an empty final frame over the production helper WebSocket.
This is accelerated input, not a realtime microphone/latency test. The helper
used the same quantized runtime, isolated projection, localhost-only sandbox
and model-store write denial as above. TTS generation itself was not sandboxed.
No personal audio or real Feishu calls were involved.

| Synthetic input | Final result | Normalized character error rate |
|---|---|---|
| 今天我修复了登录问题，明天继续验证备份功能。 | Exact | 0% |
| 请打开设置，选择本地语音识别，然后保存。 | Exact | 0% |
| I want to test the coding group. | I want to test the coding groove. | 12% |
| The local model should work without downloading again. | Exact | 0% |

All four received completion. A synthetic legacy vocabulary file was supplied
(`Vocabulary: OpenClaw, OSBORN, Claude Code, Tailscale, Obsidian, FastAPI,
SwiftUI, VoxLog, SDK, CLI`); the production helper logged that vocabulary prompts
are disabled. None of the observed partial or final transcripts echoed that
list. The automated smoke threshold (set before execution) was <=25% normalized
character distance plus absence of selected vocabulary markers; it is **not** a
semantic correctness or release-quality gate. In particular, `group → groove`
is an unresolved semantic recognition error despite passing that threshold.
Three of four samples matched exactly; no broader accuracy claim is supported.

Committed `synthetic-speech-results.json` records every synthetic partial/final,
input WAV hashes, and per-case scores. Normalization retains alphanumeric
characters and lowercases, ignoring punctuation and spaces. Local generated
WAVs and runner `speech.py` remain in ignored `build/real-model-acceptance/`.
This does not prove the previous vocabulary bug causally fixed on the old
version, nor cover accents, noisy/long audio, mixed-language proper nouns,
installed-App microphone behavior or another Mac.

osstack task `task_466252d0`, run
`run_321ea9a6-f445-4bbf-87d2-f2b8b392829f` completed the protocol/smoke checks and
fresh model integrity verification. Test helper was terminated and reaped.
Q01 remains in progress; the actual user recording has not been replayed.

### Opus challenge and bounded follow-up

Claude CLI returned actual model `claude-opus-5-5`, exit 0. It reviewed the
supplied runner/claims, not the whole repository, and did not execute tests.
Accepted findings: silent string replacements could weaken evidence; a loose
CER gate is not semantic accuracy; accelerated frames do not verify realtime
pacing; final-event multiplicity was not checked; TTS reference pronunciation
was not independently confirmed. The earlier lexical substitution's origin
(TTS versus ASR) is therefore unresolved, rather than a diagnosed model bug.
English `group → groove` is one word substitution in seven words (WER 14.3%).

Follow-up hardened the local runner: assert each replacement occurs exactly
once, retain expanded harness/helper source hashes, record sandbox profile and
quantization observation, pace 200 ms audio frames at 200 ms intervals, require
partials and exactly one final before completion. Added the same English
sentence using Daniel. Five-case run completed: four normalized-exact matches,
Samantha still `group → groove`; Daniel returned `group`. This suggests voice
sensitivity but does not establish its cause. The other three original results
remained unchanged. It is one follow-up run, not three repeated reliability
trials, and does not measure latency or post-completion stray frames.

Synthetic vocabulary is intentionally **not consumed** by this helper. Absence
of echoes is an observation, not proof of hotword recognition/suppression.
Blacklist check was removed as an acceptance gate; actual transcripts are in
the committed JSON, which now records the five-case follow-up. No change was
made to product inference code or recognition output to force sample results.

osstack follow-up task `task_fa226c27`, run
`run_1e2ad4ec-08a7-43a9-abcd-4585f4dc5145` verified the strengthened receipt and
fresh cache integrity. Both commands exit 0. Human reference listening,
microphone/installed-App/VoiceOver and multi-device acceptance are still open.

## Release helper boundary — 2026-10-05 13:56 Asia/Shanghai

Closed one U03 implementation gap: `SenseVoiceServerManager` now compiles the
Python/developer-checkout launch fallback only with `DEBUG`. Release launch
configuration skips developer-directory/Python discovery entirely. A missing
or non-executable bundled helper returns `serverNotFound`; the existing
explicit startup error path handles it. Release packages must include their
helper; installing a Python environment beside a broken package is no longer a
fallback. Bundled executable priority and Debug fallback remain unchanged.
This does not yet remove legacy model snapshot/1.7B selection or implement a
signed-runtime trust check, and it is not an installed release acceptance.

`python3 scripts/verify_asr_exit.py --launch-policy --sdk
/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk` compiles the actual
production manager both with and without DEBUG and tests bundled priority,
missing/invalid bundle behavior and absent helper. No subprocess runtime is
launched by these policy cases. The existing exit/health lifecycle harness,
macOS debug build and Python Ruff checks also passed.

osstack task `task_143d2228`, run
`run_9fbbc761-cd72-46e2-bc1f-36607ef29ace`, completed execute and verify commands
with exit 0. CLI SDK 26.5 was explicit. Full-app Release build and packaged
helper launch are separate gates; the Release policy harness does compile the
production manager's non-DEBUG branch.

Claude CLI actual `claude-opus-5-5` returned exit 1, reporting that its tool call
could not be parsed (internal retry also failed). No completed audit or audit
pass is claimed. Host diff review and independent two-configuration verification
completed; no broad audit approval is inferred. No production deployment,
installed-App replacement, model-cache mutation or real Feishu calls occurred.

## Settings/runtime availability alignment — 2026-10-05 14:57 Asia/Shanghai

`ModelManager.isQwen3ASRServerAvailable` and actual Qwen launch now call the same
`SenseVoiceServerManager.resolveCurrentServerLaunch`. The legacy availability
entry point also checks that resolver before its existing model checks. Release
settings no longer report an old developer checkout or non-executable helper as
an available runtime; Debug retains developer fallback. This is runtime
availability alignment, not complete legacy model validation: the existing
legacy-model shortcut and snapshot selection are still separate U03 work.

The launch harness now compiles the actual ModelManager as well as the actual
server manager (no ModelManager stub). Private temporary-home fixtures contain
a synthetic server script and executable Python candidate; neither is run.
Debug recognizes that runtime, Release rejects it. A harness-local bundled
helper fixture is refused when non-executable in Release, accepted when
executable, and is selected by the actual shared resolver. Existing helper files
are never overwritten. Both build-mode tests and prior lifecycle checks pass.

osstack task `task_7e1fff03`, run
`run_abcd1cc2-8216-4e87-bfe0-ab6544213723`: two-mode policy/availability and
lifecycle harnesses passed, macOS debug build and Ruff passed. No installed App,
user model directory, production service or real Feishu was changed.

Claude CLI actual `claude-opus-5-5` completed the supplied-diff audit (exit 0).
Two findings were accepted and fixed: assert that Debug actually resolves the
fixture script/Python (rather than accidentally passing via a real checkout),
and reject executable directories as helper/Python candidates. Directory
rejection and exact fixture-path assertions pass in the actual-manager harness.
The conditional model-presence concern is tracked separately: the legacy API
already combined runtime and model availability, and its remaining legacy-model
shortcut is not promoted to managed-cache verification by this patch. No model
download or import behavior was added. Audit was of the supplied diff, not a
blanket repository/release approval; post-fix verification is independent.

Final post-fix osstack task `task_d89a00c7` passed both Debug/Release policy and
availability fixtures, exit/health regression, macOS debug build and Ruff.

## Shared legacy model selection — 2026-10-05 15:59 Asia/Shanghai

Settings and startup now share `ASRComponentResolver.legacyQwenModel` via
ModelManager. Compatibility precedence is explicit: bundled model, Application
Support model, the exact QwenModelCatalog Hugging Face revision, then the
0.6B ModelScope directory. Arbitrary lexicographically-last snapshots and the
1.7B fallback are removed. Each candidate must contain a non-directory
`model.safetensors`; an empty bundle or weights directory no longer qualifies.

This intentionally remains **unverified legacy discovery**. Neither a 0.6B
folder name nor file presence proves byte identity or completeness; hash trust
still comes from the unchanged managed-store verifier. Existing managed stores
still fail closed on verification failure. Installations that only have an
unlisted HF revision or the 1.7B cache will no longer silently use it: they need
the supported 0.6B package/import path. No files are moved, deleted or downloaded
by this compatibility lookup. Legacy config/tokenizer completeness and first-use
byte verification remain separate delivery work.

Actual-manager harness in Debug and non-DEBUG configurations verifies explicit
precedence, rejection of wrong-revision-only and 1.7B-only caches, missing
weights and directory-as-weights behavior, using synthetic files. Initial
harness failed comparing directory URLs with different directory hints; changed
the assertions to compare actual paths. The first osstack task_42a348df failed
and remains recorded under ignored build evidence. Its generated helper fixture
was removed only after exact synthetic-content verification; no user helper was
touched. Corrected task `task_836abbda` passed both configurations, prior
lifecycle regression and macOS debug build. This is not installed-App or
second-device acceptance.

Claude CLI actual `claude-opus-5-5` completed supplied-diff review. Its managed-
cache preflight regression finding was accepted: synchronous recording preflight
retains the bundled-runtime compatibility behavior (not a claim of model trust),
while async settings availability now checks the shared legacy lookup only after
managed-cache verification reports no store. Actual launch still verifies the
managed store first. The harness asserts bundled-runtime preflight does not
require a legacy model, and that the pinned HF revision is 40 hex characters.
Post-fix Debug/non-DEBUG harness and macOS debug build passed independently
(exit 0); the osstack run above predates this audit correction. No new review
approval is inferred for unreviewed product surfaces or packaged installation.

## Release compilation and persistent CI gate — 2026-10-05 16:59 Asia/Shanghai

Full local macOS Release compilation passed with explicit CLT SDK 26.5:
`swift build --package-path macos -c release --sdk
/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk`. osstack task
`task_c4ffc0e0`, run `run_16d1e8cd-d1f6-4919-bf69-7259b8632dd4`, then passed the
actual-manager Debug/non-DEBUG runtime and model-selection harness. This is a
local full-app Release build, not signing, notarization, App packaging or GUI
acceptance. Existing CI already builds Release with warnings-as-errors.

Added the previously local-only `verify_asr_exit.py --launch-policy` check to
the existing macOS CI job. It now continuously checks bundled/developer runtime
boundaries, settings/launch consistency, directory rejection, managed-only
preflight compatibility and explicit legacy model selection in both modes.
Uses the runner SDK from xcrun, has no skip/continue-on-error override, does not
start real helpers or download model weights. Ruby's YAML parser validated the
workflow and required step (Python PyYAML and Node yaml were unavailable; no
new dependencies installed). Remote CI for this new workflow change is pending
at commit time. No new Claude audit claimed for this two-line workflow addition.

## ASR readiness response contract — 2026-10-05 17:59 Asia/Shanghai

Startup polling and later `isHealthy` checks now share a strict response parser:
HTTP 200, JSON object `status: "ok"`, boolean `model_loaded: true`. Empty/HTML,
missing fields, string/numeric/null booleans, loading state, unloaded model and
non-200 responses fail readiness. Extra fields such as `llm_loaded` remain
compatible. Existing timeout, process identity, cancellation and generation
checks remain in place. Parsing rejects bodies larger than 4096 bytes after
receipt; this is not a bound on URLSession transport memory or an authentication
mechanism for local endpoints.

Added 13 response-contract cases to the existing actual-manager lifecycle
harness. They passed alongside 12 health/stale-response checks and 1,000
lifecycle sequences / 5,000 assertions. osstack task `task_f43ed088` also passed
macOS debug compilation. Existing CI runs this lifecycle harness. No production
helper schema or service deployment changed, and no real Feishu calls occurred.

Claude CLI actual `claude-opus-5-5` completed supplied-diff review. Accepted its
boundary-test finding: replaced invalid oversized whitespace with valid ready
JSON padded to 4096 bytes (accepted) and 4097 (rejected). Final standalone
harness rerun passes **14** response cases plus prior health/lifecycle checks.
Rejected the private-access finding: verify_asr_exit.py concatenates the
production manager and gated test extension into one Swift file, and the actual
compile succeeds; no test-only production visibility change is needed. The
osstack run above predates the test-only boundary refinement. No claim of full
release/packaged GUI verification or local endpoint authentication is made.

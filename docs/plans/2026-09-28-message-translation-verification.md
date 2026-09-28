# Message inline Chinese translation — implementation verification

Status: **implemented; host build passed; audit repairs verified; manual gates remain**.
Worktree: `codex/feishu-conversations`, baseline `921342f`. This was the sole writer
inside the supplied parent osstack finite task `task_3640e793`. No nested Loop, other
model or sub-agent was started. The parent owns Loop completion, independent audit,
final host validation and any eventual commit. No commit, push, deployment, installed
app/service/policy modification, tenant call, real Keychain access or provider request
with real content was performed. The approved untracked design and existing task
queue were preserved. Instruction and README files were not changed.

## Delivered files and behavior

| Files | Change |
| --- | --- |
| `macos/VoxLog/Translation/TranslationSource.swift`, `LocalTranslationDataset.swift` | Display-only typed snapshots; stable UUID Agent event identity; source version hashes and dataset generation; synchronous edit/removal/rebuild invalidation |
| `Translation/SelectedLLMConfigurationResolver.swift`, `Services/KeychainService.swift` | One selected-provider snapshot under the LLM settings lock; matching credentials read only on action; memory generation invalidation for selection/credential saves; credential-free endpoint/model display |
| `Translation/TranslationTransport.swift` | Independent typed nonstream JSON transport; verified adapter subset; actual bounded delegate receive, total deadline/task cancellation, explicit proxy selection, no redirects/cookies/cache/credential storage, static failures |
| `Translation/TranslationProtection.swift` | Conservative byte-multiset protection for variable fenced/inline code, URLs and literal think delimiters; code-only shortcut; no repair, placeholder substitution or reasoning-tag stripping |
| `Translation/MessageTranslationStore.swift` | Shared two-request admission, no queue; source/request/configuration ownership checks; bounded 100-entry / 4 MiB memory state; explicit retry/cancel/copy/cache toggle |
| `Translation/TranslationFeishuSources.swift` | Current authorized timeline/outbox adapters and shared production lifecycle wiring; no new fetching or sending capability |
| `Services/FeishuTimelineModel.swift`, `FeishuConversationOutbox.swift`, `UI/AppState.swift` | Optional per-item capability; owner callbacks clear/reconcile derived state synchronously on lifecycle, policy, content, account, selection and visibility changes |
| `Services/AgentChatMessage.swift`, `VoiceMessage.swift`, `EngineEventHandler.swift`, `UI/Chat/ChatArea.swift` | Existing message declarations moved unchanged into standalone production files so the harness compiles the real source types; local row accessory integration |
| `Translation/MessageTextActions.swift`, `UI/Chat/AgentTimelineTurn.swift`, `ChatWindowView.swift`, `FeishuTimeline.swift`, `FeishuTextComposer.swift` | Neutral visible copy/translate controls, context-menu retry, framed literal/selectable output, static inline states, containing-window visibility and bound scroll anchors |
| `UI/Settings/GeneralSettingsTab.swift` | Default-off development switch; disabling cancels/clears; model and actual endpoint disclosure; proxy changes invalidate |
| `engine/backup_app.py`, `feishu_conversation_reading.py`, `feishu_conversations.py` | Strict optional `allow_model_translation=false` in existing audited shared policy; additive discovery/read capability and per-item allowance; authorization snapshot/fingerprint includes the policy |
| `macos/VoxLogTests/MessageTranslationHarness.swift`, `scripts/verify_message_translation.py` | Permanent offline standalone harness against production source, injectable configuration/completion/URLProtocol/owner effects; no copied implementation or XCTest dependency |
| `tests/test_message_translation_policy.py` | 13 policy/capability regressions using real reading/store code with synthetic transports |
| `tests/fixtures/message_translation_quality.json`, `docs/plans/2026-09-28-message-translation-acceptance.md` | 30 bilingual manual quality samples and GUI/latency/accessibility matrix, all explicitly NOT RUN |

No translation value is inserted into a chat turn, HistoryRecord, export, backup,
Agent task or Feishu send queue. Store entries retain source identity hashes, not
another body cache. Request-owned source/credential data is transient. The UI supplies
owner lookups capturing IDs, so cached entries do not keep stale message bodies alive.
Source authorization is checked at click, cached expansion/copy and asynchronous
completion. Shared-policy model permission applies equally to remote Ollama.

The existing Phase 5 display authorization and polling consistency remain intact:
no get-message endpoint or pre-translation fetch was added. Old services without the
new item field permit bound personal bot mirrors and own submission rows only;
other shared-group text fails closed. Explicit server capability uses actor mapping,
never display-name prefixes. Shared policy keeps required operator/version/audit
metadata and full authorization fingerprints; nothing enables it on user click.

## Protocol support and conservative limits

These are protocol-document/fixture checks, **not live endpoint interoperability or
quality certification**. The selected configuration is never silently replaced.
Unsupported choices show an inline unsupported message before networking.

| Selected provider/model | Request profile |
| --- | --- |
| OpenAI settings text models (GPT-4.1/4o, GPT-5.4, o4-mini) | `max_completion_tokens=4096`; reasoning uses model default, only final content accepted |
| Claude settings models | separate system field, `thinking.type=disabled`, `max_tokens=4096`; `end_turn` only |
| Doubao settings models | `max_completion_tokens=4096`, `thinking.type=disabled` |
| Bailian CN/US settings models | `max_tokens=4096`; Qwen3 hybrid family `enable_thinking=false` |
| DeepSeek settings aliases plus deepseek-flash/deepseek-v4-pro | `max_tokens=4096`, `thinking.type=disabled` |
| Kimi settings models | `max_tokens=4096`; K2.5 `thinking.type=disabled` |
| MiniMax CN/Intl M2.x settings models | `max_tokens=4096`, `reasoning_split=true`; reasoning field ignored, no literal tag deletion |
| Gemini settings models | `max_tokens=4096`; 2.5 Flash `reasoning_effort=none`, Pro/3 `low`, 2.0 omitted |
| Zhipu settings models | `max_tokens=4096`, `thinking.type=disabled` |
| OpenRouter configured model | `max_tokens=4096`, `reasoning.exclude=true`; no silent fallback/model substitution |
| Ollama configured model | `max_tokens=4096`, `reasoning_effort=none` |

All compatible profiles require one assistant text choice with `finish_reason=stop`;
null optional tool/refusal fields are treated as absent, actual calls/refusals rejected.
Model names offered by Polish settings are supported profiles, not certified live endpoints.
Unknown custom model choices fail before networking except OpenRouter/Ollama, whose
configured model availability is resolved by the selected server. No model list fetch
or secret lookup occurs on display. Truncation, server rejection, unsupported custom
versions and mixed reasoning content never trigger a silent provider fallback.

Custom HTTPS endpoints retain the existing Polish baseURL convention (append
`/chat/completions`, or `/messages` for Claude), without guessing an extra `/v1`.
Cleartext endpoints are restricted to explicit loopback hosts. Ollama destinations are
shown as endpoints, without calling a remote destination “local.” Older/model-specific
Ollama implementations may reject or ignore thinking controls; malformed/incomplete
responses fail, while ordinary-content reasoning is a manual quality concern.

Anonymous primary documentation used:

- [OpenAI Chat Completions reference](https://developers.openai.com/api/reference/resources/chat): assistant final content, completion budgets, finish reasons and refusal fields.
- [Anthropic Messages reference](https://platform.claude.com/docs/en/api/http/messages), [stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) and [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking): separate system field, disabled thinking and end-turn semantics. The allowlist excludes unverified newer families.
- [Alibaba OpenAI-compatible Chat](https://www.alibabacloud.com/help/en/model-studio/qwen-api-via-openai-chat-completions): supported thinking controls and total completion token parameter for the selected Qwen families.
- [DeepSeek Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/): named models, disabled thinking, token budget and final content/finish semantics.
- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility): nonstream chat, `max_tokens`, compatible reasoning control; no assumption that native `think` is a compatible request field.

Hard candidate budgets: 6,000 UTF-8 input bytes (below the 20,000 absolute design
ceiling), 4,096 output tokens, 30 seconds, 64 KiB translated text, 256 KiB received
HTTP body, 2 active requests, no queue, 100 states / 4 MiB cache payload and identity
metadata. Oversized input is rejected whole, never silently truncated. Cache failures
and code-only notices also count toward the entry limit. No TTL or disk cache exists.
Per-model p95 calibration remains mandatory before normal enablement.

## Executed checks

Artifacts are in ignored `build/translation-loop/`.

| Check | Actual result |
| --- | --- |
| New production Swift harness | PASS: protection/byte multisets; request/finish/refusal/protocol limits; chunked oversize without Content-Length; redirect delegate rejection; slow trickle total deadline; underlying URLProtocol stop on timeout/cancel; matching-provider snapshot and generation race; two-window admission/double click; stale edits/config/request ownership; >4 MiB eviction; source-owner invalidation and explicit copy/effect isolation |
| Complete app source type-check | PASS (exit 0); existing weak-capture warnings in ModelManager and VoxLogApp remain |
| Affected Python suites | **109 passed**, including all 13 new policy cases |
| Existing production reading harness | PASS; a first cold module-cache attempt hit the script's 90-second compile timeout, then passed with the warmed cache |
| Existing account harness | PASS |
| Existing sending + repair harnesses | PASS, including durable persistence/cancellation/recovery invariants |
| Existing navigation harness | **13 scenarios PASS** |
| Affected Ruff | PASS |
| Whitespace diff check | PASS |
| Full Python during implementation | **1670 passed, 4 skipped, 2 failed**, 113.67 seconds; see failures below. The final four added policy cases were subsequently covered by the 109-case affected run |
| `swift build` | BLOCKED before app compilation by `sandbox-exec: sandbox_apply: Operation not permitted`; not a pass |
| `swift test` / XCTest | NOT RUN: CLT host; standalone harness results are not XCTest results |
| GUI, VoiceOver, model quality, p95, real tenant/provider behavior | NOT RUN, per task boundaries |

Full Python failures:

1. Known baseline `tests/test_instruction_contract.py::test_claude_records_intentional_asymmetry_and_design_contract` expects the old README phrase. Neither test nor README was modified/weakened.
2. `tests/test_engine_websocket_runtime.py::test_installed_server_accepts_and_delivers_engine_events` cannot bind its loopback test listener in this sandbox (`PermissionError: Operation not permitted`). No socket permissions were bypassed.

The run also emitted the existing asyncio subprocess-finalizer warning. Initial Swift
compilation caught an actor-isolated default closure; it was corrected and the harness
and complete source type-check passed afterward. No compiler/test failure is counted
as a pass.

Exact regression commands (run from this worktree):

```sh
/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python \
  scripts/verify_message_translation.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk \
  --output build/translation-loop/native

/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python -m pytest -q \
  tests/test_message_translation_policy.py tests/test_feishu_conversation_reading.py \
  tests/test_feishu_reading_audit_repairs.py tests/test_feishu_conversations.py \
  tests/test_feishu_conversation_auth.py

# Each script was run with the same SDK/output arguments above:
# scripts/verify_feishu_conversation_reading.py
# scripts/verify_feishu_account.py
# scripts/verify_feishu_conversation_sending.py
# scripts/verify_feishu_conversation_navigation.py

VOXAGENT_DATA_DIR="$PWD/build/translation-loop/python-data" \
  /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python -m pytest -q

/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/ruff check \
  engine/backup_app.py engine/feishu_conversation_reading.py engine/feishu_conversations.py \
  tests/test_message_translation_policy.py scripts/verify_message_translation.py

git diff --check

SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk \
CLANG_MODULE_CACHE_PATH="$PWD/build/translation-loop/module-cache" \
SWIFTPM_MODULECACHE_OVERRIDE="$PWD/build/translation-loop/module-cache" \
  swift build --package-path macos --scratch-path build/translation-loop/swift-build \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

Complete-source type-check used Python to pass the sorted production source paths
as individual arguments (no application launch):

```python
from pathlib import Path
import subprocess
root = Path.cwd()
subprocess.run([
    "swiftc", "-typecheck", "-parse-as-library", "-swift-version", "5",
    "-sdk", "/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk",
    "-module-cache-path", str(root / "build/translation-loop/module-cache"),
    *map(str, sorted((root / "macos/VoxLog").rglob("*.swift"))),
], check=True)
```

## Remaining gates

The normal host `swift build` passed; independent audit repairs and final
validation are recorded below. No model has quality or latency acceptance yet; the feature stays off by
default. The fixture matrix requires a separately authorized operator for GUI,
light/dark layout, scroll anchoring, keyboard/VoiceOver, retained-window close/reopen
and real endpoint behavior. No real Keychain save/replacement integration was exercised;
the harness tests the production resolver with injected reads and generation changes.
The static settings/save wiring is included in the full-app type-check.

The protected grammar intentionally fails closed on unclosed delimiters and preserves
whole code blocks including comments. Parentheses/quotes and full-width punctuation
end unprotected-region URL runs; trailing ASCII sentence punctuation is excluded.
This conservative grammar can reject unusual but legitimate markup/URL prose. The
manual matrix records false rejections rather than claiming a zero rate. Semantic
faithfulness and prose-level refusal cannot be established by this parser.


## Host audit repair and verification (2026-09-27 PDT)

osstack implementation task `task_3640e793` completed successfully with two verifier
commands; repair task `task_cb021d7d` tracks host-directed fixes. Actual Claude
`claude-opus-5-5` first static audit identified overly narrow provider support,
misplaced duplicate copy actions, cache loss on refresh, and policy snapshot coupling.
The host confirmed these findings: header actions/results split, settings profiles
expanded, ordinary source refresh keeps identity, policy capability derives from the
same authorization tuple as revision. URL scanning is linear rather than repeatedly
decoding suffixes; mentions and literal think markers are byte-protected. Running
entries are skipped on cache eviction. Unknown source/policy remains denied.

Host full Python run: **1675 passed, 4 skipped, 1 known baseline failure**, 105.29s.
The remaining failure is `test_claude_records_intentional_asymmetry_and_design_contract`
expecting an older README phrase. No instruction/README/test weakening was applied.
Host WebSocket test: **1 passed**; nested sandbox socket failure is not reproduced.
Host full `swift build`: **PASS**, first full build81.41s and audit-repair rebuild6.44s;
existing capture/linker search-path warnings remain. XCTest and live GUI/quality are
still NOT RUN, and development enablement stays default off.

Additional official profile references (anonymous docs only):
- [Doubao chat API](https://docs.volcengine.com/docs/ark/chat-api?lang=en)
- [MiniMax OpenAI compatibility](https://platform.minimax.io/docs/api-reference/text-openai-api)
- [Kimi K2.5 official model repository](https://github.com/MoonshotAI/Kimi-K2.5/blob/master/README.md)
- [Gemini OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai)
- [Zhipu GLM4.7](https://docs.bigmodel.cn/cn/guide/models/text/glm-4.7)
- [OpenRouter reasoning controls](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens)
- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)

CJK immediately appended to a non-ASCII-capable URL is inherently ambiguous. The
prompt preserves separators; the verifier conservatively rejects ambiguous changes
rather than weakening the byte multiset or guessing URL semantics. This is a known
false-rejection limitation in the manual quality matrix, not a data-loss workaround.


### Closure audit and final source checks

Second actual `claude-opus-5-5` static review: **APPROVE offline implementation**;
no unconditional blockers. Conditional checks were resolved by source inspection:
`VoxLogApp.swift` uses one `Window(id: "chat")`, not `WindowGroup`; no second
ChatWindowView call site exists. The app-owned store therefore has one visibility
owner. `_loadAllUnlocked()` only reads cached/file metadata, never Keychain;
`llmDisplayConfiguration` never calls secure loading. The two runtime LLM writers
are provider setter and `saveLLMCredentials` (both notify). Migration runs at launch
before interactive requests; no grouped-LLM delete/reset/import route exists.
Both existing provider config constructors require a saved nonempty model and use
the same empty-base fallback, so translation does not omit a hidden Polish default.

The original local copy button/checkmark behavior is retained; only the adjacent
translation icon is new. Repeated unchanged window-visibility notifications are now
no-ops to avoid clearing observable state while rendering a hidden window.

osstack repair task `task_cb021d7d`: **success**, all three verifiers passed:
production translation harness; **41 Python policy/reading tests**; complete host
Swift build. No real account, credentials, installed app or provider was exercised.
Human quality, p95, GUI/VoiceOver/scroll acceptance and XCTest remain explicit gates.

Final post-closure checks: production translation harness **PASS all five groups**;
normal host Swift build **PASS (16.26s)**; `git diff --check` **PASS**.

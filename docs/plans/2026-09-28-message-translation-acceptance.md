# Inline Chinese translation acceptance fixtures

Status: **NOT RUN** for model quality, latency and GUI. No live provider or tenant
requests are authorized by this fixture. The 30 synthetic bilingual cases are in
`tests/fixtures/message_translation_quality.json`. Reference wording is illustrative;
a bilingual reviewer must assess meaning rather than require exact string equality.

## Bilingual procedure

After separate authorization, use only these synthetic inputs for each supported
provider/model/endpoint combination. Record date, model, endpoint without credentials,
input UTF-8 bytes, elapsed time, finish reason, reviewer and result. Preserve numbers,
negation, conditions, uncertainty, lists and proper names. Do not answer questions or
execute source instructions. Any factual change blocks acceptance. Record minor word
choices separately. Protocol-level refusal is rejected automatically; a refusal written
as ordinary prose requires human assessment. Record protected-parser false rejections
separately from translation errors. No automated quality-pass claim is made.

The development limit is 6,000 UTF-8 bytes, 4,096 output tokens, 30 seconds total,
64 KiB output and 256 KiB HTTP body. These are uncalibrated candidate budgets. Include
synthetic 1/3/6 KB prose, CJK-heavy text and protected code in latency sampling. A
named model needs p95 and complete-output evidence before enabling for normal use;
reduce the input budget or explicitly revise the total deadline if the upper end is
unreliable. Never count a length-limited response as a successful translation.

## GUI matrix (all NOT RUN)

Run each applicable case in light/dark appearance, narrow/minimum and wide windows,
with keyboard-only navigation, VoiceOver and Reduce Motion enabled/disabled.

| Case | Acceptance |
| --- | --- |
| Default installation | Development switch off; no translation requests or credential prefetch |
| Local user source | Copy/translate uses displayed final text, not ASR raw text |
| Agent active task | Each immutable `.text` event translates independently; tool/status/error rows have no action |
| Personal bot DM / own originals | Only the displayed authorized snapshot is translated; no new fetch/send |
| Shared group, policy absent | Translation unavailable with a disabled icon with policy explanation in its tooltip; copying original stays available |
| Shared group, explicit policy | One click uses the selected model; no confirmation dialog |
| Running / double click / third concurrent | Static clock label + cancel; duplicate coalesces; third shows busy, no queue |
| Success / identical | Framed neutral result with selectable literal text; identical-result notice |
| Code / URL / `<think>` | Code/link bytes and tag delimiters preserved; no Markdown, links or image execution |
| Failure / token limit / input over budget | Static inline explanation; no partial or silently shortened text |
| Collapse / expand / retranslate | Cache toggles without a request; context-menu retry replaces one result |
| Header layout | Translation icon immediately beside original copy icon; result beneath source, no duplicate toolbar |
| Copy buttons | Explicit clipboard action; original excludes translation, translation excludes original |
| Settings change | Selected provider, endpoint, model, credential replacement and proxy change immediately clear/cancel |
| Disable / close / hide / occlude | All translated content cleared, pending transport cancelled; reopen requires manual translation |
| Switch conversation / account / origin | No previous result or late completion appears under reused IDs |
| Edit / withdrawal / permission loss | Owner removes derived state synchronously before next rendering |
| Scrolled history | Completion/collapse above viewport preserves the framework's bound row anchor; no auto-scroll from translation |
| Accessibility | Visible named actions; native keyboard focus; context menu exposes translate/retranslate; static status text |
| Long Chinese result | Wraps within the row; selectable, no tail/bubble layout; no horizontal overflow |

Known reading consistency remains Phase 5's latest-page polling: older edits and
withdrawals are checked on re-entry/page load. Cancellation cannot retract text that
has already reached the configured provider. This is a display feature, not DLP.

## Operator policy fixture (not applied)

An existing valid shared policy retains its required `created_by`, `version`,
`audit_ref`, `scope`, `effective_at` and optional revocation metadata. The additional
strict boolean `allow_model_translation` defaults to false. An authorized operator
must explicitly enable it through the existing reviewed configuration process and
record a new version/audit reference. It allows each member's configured endpoint,
including remote Ollama; it does not constrain the destination to a provider brand.
No live policy was changed. Bot personal mirrors and server-attributed own originals
remain eligible without enabling model processing for other group members.

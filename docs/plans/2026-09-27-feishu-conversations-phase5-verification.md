# Phase 5 — offline authorized conversation reading

Status: **offline implementation, host validation and independent audit complete**.
Baseline: `codex/feishu-conversations @ aa8190c`, existing SSD worktree.
The finite osstack implementation Loop completed successfully, followed by host audit
repairs and a separate finite verification Loop. Actual Claude audit model:
`claude-opus-5-5`, tool-less static review; model opinions are not test evidence.
No real Feishu tenant/credentials, GUI/service launch, installed-app change, push,
merge or deployment occurred. This phase stops before Phase 6 voice.

## Delivered behavior

GET `/v1/conversations/{issuedId}/messages` accepts only optional `cursor` and
`pageSize` (1–50). It is mounted only with conversations enabled. Success and error
responses retain the existing `Cache-Control: no-store` middleware. Discovery retains
`capability: text_send` and adds optional `readCapability: authorized_text`, so existing
text-send clients remain compatible. Phase 4 receipts, event IDs, delivery UUIDs,
recovery, 202 acceptance and unknown semantics are unchanged.

`BackupAppContext` owns a separate `ConversationReading` service. Each request checks
the canonical principal, app/tenant/org/user, issued mapping, current deny policy and
complete uncached group eligibility/membership. It repeats fresh membership and
identity/policy checks after reading, under an eight-second overall upstream deadline.
Display caches never grant body access. Membership unavailability is 503 rather than a
claim that the user left; confirmed loss is conversation 403. Static error categories
replace upstream diagnostics. The existing runtime disables access logging; neither
raw cursors nor upstream bodies are explicitly logged by this implementation.

DM history uses only the exact principal's atomically persisted `ConversationStore`
binding. A legacy binding additionally requires exactly one matching open_id proven
by immutable successful submissions; absent/ambiguous/changed identity falls back to
own originals without upstream history. DM user/app senders must match the current
principal or configured app. An unbound DM and unshared group return only that principal's original service
submissions and never call message history. Shared policy requires
`effective_at <= now < revoked_at` when revoked_at exists. The authorization fingerprint
covers the full canonical identity, policy JSON, target, binding, mode and cutoff, not
just a numeric policy version. Replacement, changed audit reference, downgrade or
identity change resets an older cursor or in-flight response. Creation milliseconds are
checked independently for every returned message against the exact policy cutoff; the
query uses seconds. This is independent Vox sharing authorization, not inferred Feishu
membership history or a guarantee of Feishu's history-visibility equivalence.

A page contains at most 50 strictly validated messages. IDs, chat, millisecond integer
strings, boolean flags, message type, sender shape and text envelope are checked. Only
a plain text envelope is decoded for display. Rich messages, forwarded content,
threads, roots, replies and nested quotes remain inert placeholders; there is no thread
expansion or secondary content fetch. Old objects cannot gain access through a newer
reply or update. Withdrawn bodies are absent. Attribution uses saved successful message
ID → actor/event mapping, only when the upstream sender is the configured app, scoped to app/tenant/org/target/chat (and user for DM); a new
nullable author-name snapshot supports new submissions. Existing names are never
inferred from rendered `【name】` prefixes. Unmapped authors use generic Feishu sender
identity. Another author's event ID is not emitted as the current user's event ID.

Opaque random cursors are memory-only, expire after five minutes, and bind the full
principal, conversation, page size, authorization fingerprint, upstream end snapshot,
page token and token-cycle history. Restart invalidates them. Bounds: 512 handles
context-wide, 128 per full principal, 20 pages per chain. Successful paging consumes
its cursor; capacity evicts the oldest handle instead of blocking fresh polling.
An evicted/expired/restarted cursor gets an explicit reset; ordinary five-second
polling preserves the older chain within its five-minute lifetime. Tokens are at most
4096 characters, cycle history stores hashes, and no upstream body is cached. Shared
FeishuClient token, rate, 1 MiB wire response and deadline controls remain in force.
All read eligibility/member/history calls share a sub-budget of 150/minute and
10/second within the existing 300/minute and 20/second app limits, leaving local
quota headroom for sends. This is not a claim about live tenant quotas or concurrent
wire availability. Fresh pre/post authorization remains mandatory. The history query
fixes an exclusive end at the last completed second, adding at most one second of
read lag and filtering each creation time against that bound. Cutoffs use integer
microsecond arithmetic. There are no automatic history retries or unbounded scans. Own pagination uses a
rowid insertion high-water mark plus `(created,event)` ordering, preserving ties and
excluding later insertions from the original chain. Originals remain retained; no
cleanup/purge was introduced.

## Native implementation

The production `FeishuAccountClient` parses the read response, uses ephemeral no-cache
transport and now bounds streamed account response bodies to 1 MiB. Its memory-only
`FeishuTimelineModel` binds identity, selection, generation and request ownership.
Account invalidation clears it synchronously before credential awaits. Same-identity
relogin rejects prior-session responses. A single-conversation 403 clears its timeline
and navigation without signing out. A policy-mode/revision change clears old bodies
before displaying the new page. Unavailable or malformed responses also clear bodies.

Latest pages refresh every five seconds while the containing chat window is actually
visible and unoccluded. `FeishuWindowVisibility` observes that NSWindow's occlusion,
miniaturization and close notifications; it does not inspect arbitrary application
windows. Hiding/closing stops the timer, cancels its task and clears memory. A production
lifecycle coordinator accepts injected timer effects for headless verification.
Selection/account/generation/request checks run before accepting bodies or applying
read-response authorization effects. No transcript/cursor persistence was added.

Latest refreshes preserve an existing older-page cursor. Explicit older paging merges
stable message IDs (own originals use stable event IDs), preserves newer edits and
withdrawal tombstones, and deduplicates composer rows by returned message/event IDs.
Rows pushed below the moving latest-page boundary stay in the loaded older history;
only strict interior absence is removed, with tombstones preventing resurrection.
Timestamp ties remain conservative. A disjoint latest page restarts paging and shows
an inline notice to reload older history. A withdrawal always wins over an earlier
edit regardless of update-time ordering. Confirmed sent originals are not displayed as current upstream messages; this prevents
receipt polling from resurrecting withdrawn content. A previously complete short
history that grows beyond one page exposes a new older-page cursor. Limits are explicit:
20 loaded pages, 1000 visible items/tombstones, 8 MB text; there is no silent 200-row
truncation. On body-budget overflow the session clears and explains the load limit.

The view uses TF/layout tokens, bilingual inline labels, turn-based rows and plain text.
It labels service originals, independent shared-policy reading, text-only placeholders,
and the limitation that older edits/withdrawals are checked on re-entry/page load.
It has no bubbles, amber/status toast, Agent/history/backup integration or Phase 6 voice.

## Permanent verification and evidence

Sources: `tests/test_feishu_conversation_reading.py` (28 cases),
`tests/test_feishu_reading_audit_repairs.py` (17 audit regressions),
`macos/VoxLogTests/FeishuConversationReadingHarness.swift` (guarded @main),
`scripts/verify_feishu_conversation_reading.py`. Native harnesses compile production
AccountClient/model/view/composer, inject synthetic transport/timers and fail on real
credential/browser access. They do not launch NSApplication and are not XCTest.

Evidence is in ignored `build/phase5-loop/`:

| Check | Result / artifact |
| --- | --- |
| osstack closure verification | `task_3c26fe46`, both verifiers passed in 17.00s; `CLOSURE-STATE.md`, `CLOSURE-LOOP-STATE.json` |
| osstack final verification | `task_5f102015`, both verifiers passed in 6.09s; `FINAL-STATE.md`, `FINAL-LOOP-STATE.json` |
| osstack implementation | `task_bcaf23da`, both verifiers passed; `STATE.md`, `LOOP-STATE.json` |
| Initial Python red | 19 absent-implementation errors; `python-red.log` |
| Envelope regression red | 3 failed, 1 passed; `strict-envelope-red.log` |
| Backend audit red | All 6 regressions failed; `audit-repairs-red.log` |
| Backend audit green | **34 passed** reading + repair cases; `audit-repairs-green.log`; repair fixture cleanup recheck **6 passed**, `audit-repairs-final.log` |
| Native reds | Missing implementation, exhausted cursor growth, withdrawal with older timestamp, sliding-window gap; `native-red.log`, `native-insertion-red.log`, `native-repairs-red.log`, `native-gap-red.log` |
| Final placeholder regression | 11 red failures followed by **45 passed** combined reading/repair cases; `placeholder-red.log`, `placeholder-green.log` |
| Production native reading | **PASS**, including audit fixes; `native-repairs-green.log` and final `CLOSURE-STATE.md` |
| Account lifecycle | **PASS**; `native-feishu_account.log` |
| Sending/account/repair harnesses | **PASS**; `native-feishu_conversation_sending.log` |
| Conversation navigation | **13 scenarios PASS**; `native-feishu_conversation_navigation.log` |
| Mission Control navigation | **6 scenarios PASS**; `native-mission_control_navigation.log` |
| Input-backup harness, host | **PASS**; `host-input-backup.log` |
| Full Python, host | **1662 passed, 4 skipped, 1 known failure**, 123.32s; `host-full-pytest-final.log` |
| Complete native Swift build, host | **PASS**, final build 74.96s; `host-swift-build-closure.log` |
| Affected Ruff | **PASS**; `host-ruff.log` |
| Whitespace | `git diff --check` **PASS** |

Full-suite failure remains
`tests/test_instruction_contract.py::test_claude_records_intentional_asymmetry_and_design_contract`,
which expects the old README phrase `不是换名版录音工具`. Neither assertion nor README was
changed or waived. One asyncio subprocess-finalizer warning (`Event loop is closed`)
also occurred, as in the prior phase; its source is not attributed to this change.

The nested execution environment could not run SwiftPM's manifest sandbox or write
the synthetic input-backup scope-salt. Both were subsequently executed successfully
on the host with ordinary commands. No sandbox-disable flag was used. Earlier
unsupported `--output` for the backup verifier was corrected, not counted as a pass.

Python/Ruff: `/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/`.
SDK: `/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk`.
Data, caches, prompts and diagnostic artifacts stay under ignored SSD `build/phase5-loop`.

Reproduce the main checks:

```sh
VOXAGENT_DATA_DIR="$PWD/build/phase5-loop/full-data" \
/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python -m pytest -q

/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python \
  scripts/verify_feishu_conversation_reading.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk \
  --output build/phase5-loop/host-native-repairs

swift build --package-path macos --scratch-path build/phase5-loop/host-swift-build \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## Independent review disposition

Tool-less Claude Opus 5.5 plan challenge and separate provisional backend/native
reviews preceded host repair. Provisional FAIL findings were validated rather than
blindly accepted:

- Fresh polls accumulating handles, read quota starvation, sliding-window loss and
  deletion losing to edits were fixed and covered by red/green regressions.
- DM identity proof and sender-bound attribution were hardened against inconsistent
  upstream/state data. They were not claimed as an exposed normal login exploit.
- Snapshot end now excludes the partial current second; original query boundaries
  persist through older pages.
- The proposed floating-point reproducer for 2026-09-27 produced **zero** bad values
  on this host. Integer cutoff arithmetic still removes dependence on floating-point
  rounding; the disproved example is not reported as a reproduced defect.
- Retained-window reopen and immediate selection refresh handling were improved;
  actual GUI close/reopen verification is still a gate.

The broad closure review confirmed all initial fixes and found one remaining message-
compatibility blocker. Anonymous official documentation confirmed the omitted types;
all documented non-text types now stay inert, overlong/NUL text becomes a placeholder,
and a bound-DM system message with an unknown/anonymous empty sender remains authorless.
Foreign/unknown DM text still fails closed. Eleven added regressions went red then green.

The final tool-less `claude-opus-5-5` review returned **PASS**, with no remaining blocker
in the supplied fixes (`final-closure.json`, `final-closure-findings.md`). The broad
review plus the narrow closure cover the final candidate. An optional malformed Unicode
surrogate concern was not expanded: router fallback already returns a static 503 and
clears bodies, without an upstream traceback. Review is not execution evidence.
Final osstack `task_3c26fe46` passed both actual verifier commands. Review prompts/results
are ignored local artifacts; they contain synthetic cases and source, no live credentials.

## Deliberate choices and remaining gates

- Separate context-owned reading service, in-memory random cursor handles and conservative
  whole-policy fingerprints implement the accepted design without changing Phase 4 wire
  contracts. Text replies as well as rich/thread objects are conservatively placeholders;
  no expansion is offered in this text-only phase.
- Authorization and network observations cannot be one atomic transaction with Feishu.
  Fresh checks surround I/O; they do not claim an admission-history API or instantaneous
  revocation between the final check and response transmission.
- XCTest requires an appropriate Xcode environment. Real GUI visibility/close/reopen,
  light/dark layout and accessibility remain unverified; compiled view/coordinator tests
  are not GUI evidence.
- Real OAuth/scopes, tenant history pagination/edit/withdrawal semantics, DM binding,
  quotas and team HTTPS deployment require separately authorized host/live acceptance.
  Saved public documentation was used, never its sample credential strings.
- This remains a local single-user preview. Complete group eligibility/member scans
  cost at least five calls per shared-group page (more with pagination). The protected
  read cost is `2 × (chat pages + member pages) + 1`. A rapid read with more than ten
  calls can exceed the local 10/s read budget even for one user (for example one chat
  page plus four member pages, i.e. over 150 members at 50/page). Large bot chat lists
  have the same limit. This is a deployment gate even for a single large-group user;
  this preview does not establish large-group or many-user team readiness. A history
  page over the 1 MiB wire cap also fails closed. Backoff/errors clear cached bodies
  rather than weakening membership checks.
- No live release, hardware, GUI or Phase 6 claim is made. Stop after the local Phase 5
  commit for owner confirmation before the next phase.

Public protocol source: [official message-list documentation](https://open.feishu.cn/document/server-docs/im-v1/message/list.md),
anonymously fetched with no tenant calls; SHA256
`9d88b38388d9e021e7bc367aaf558f7cc64059b38f6208c96d790ddea62cee65`
matches the Phase 0 copy. Saved docs specify bounded pages and fixed query parameters;
we do not claim stronger server-side snapshot isolation than those docs provide.

The additional [official receive-message content reference](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/im-v1/message/events/message_content)
was anonymously fetched for the compatibility fix (`official-message-content.md`).

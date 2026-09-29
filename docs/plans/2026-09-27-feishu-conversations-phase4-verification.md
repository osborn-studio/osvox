# Phase 4 — offline text sending verification

Status: **DONE_WITH_CONCERNS — offline implementation and host verification complete;
live/GUI/XCTest and deployment gates remain**. Work is scoped to the existing
`codex/feishu-conversations` SSD worktree, based on Phase 3 `cd34629`.

osstack Loop Engineering drove implementation and repair sequentially. Claude CLI
`claude-opus-5-5` supplied independent tool-less backend/native audits; host checks and
fixes closed the remaining findings. No real Feishu tenant calls or credentials,
production app/service launch, installed app changes, push, merge or deployment.
Phase 5 upstream reading and Phase 6 voice are not included. Stop after this phase.

User-visible behavior: a dedicated text composer submits to the selected personal
mirror or eligible group, with local/service acceptance and delivery states. It never
calls an Agent, needs a repository, polishes text, or writes generic HistoryRecord or
input backup. The separate composer is a deliberate deviation from reusing ChatInputBar:
it avoids coupling to legacy voice/history effects. Global dictation is unchanged.

POST `/v1/conversations/{opaqueId}/messages` accepts only strict `{eventId,text}`;
GET `/v1/conversations/{opaqueId}/receipts/{eventId}` reads this service's own receipt,
not upstream history. The feature flag remains default-off and independent of backup.
The service advertises `text_send`; this native client also accepts discovery-only
servers. Older clients that reject the new capability fail closed, not silently send.

## Durable service behavior

- Independent `ConversationStore`, context ownership, private SQLite FULL synchronous
  writes, immutable principal/event/target/text/rendering/UUID. Replay compares the
  immutable target as well as conversation and text before capacity checks.
- Receipts expose `pending/sending/sent/unknown/failed/membership_lost`, a static
  reason, additive `final`, and `messageId` only for confirmed sent. 202 is acceptance.
- Worker lock precedes recovery. Every previously attempted active row is retired on
  recovery: sending/prior ambiguity becomes final unknown; provably rejected attempts
  without ambiguity become failed. Persisted wall-clock time is never treated as proof
  of elapsed real time across reboot. Recovery never changes a completed final receipt.
- Within a process, first wire attempt establishes a monotonic deadline, also bounded
  by the 50-minute wall-clock window. Observed wall-clock rollback retires attempted
  work irreversibly. Catch-up cannot rearm it. The gate runs after local token/lock/quota
  preparation, immediately before HTTP. UUID and sending state are committed before
  transmission. Five wire attempts, ten unsuccessful checks and one-day never-attempted
  age are bounded, with explicit terminal reasons. Ambiguity never becomes failed or
  membership_lost; valid successful receipts alone resolve delivery uncertainty.
- Whole-list, uncached chat and member authorization remains mandatory, including all
  pages, duplicates, eligibility, current identity/mapping and deny policy. Malformed
  external/tenant metadata during send authorization is protocol unavailability, never
  inferred membership loss. Discovery retains Phase 3’s existing filter behavior; the
  original discovery regression test is unchanged.
  No partial list authorizes a send. The final authorization-to-wire race still exists;
  an in-flight message can arrive after revocation.
- Send classification uses actual allowlisted business codes, independently of discovery.
  Documented rejection codes fail or revoke only a never-ambiguous send; token rejection
  refreshes/backs off; missing app permission does not mean the user left. 230049 is
  explicitly uncertain. Unknown codes, 5xx, timeouts and malformed receipts are unknown.
  A well-formed successful receipt for a wrong group or conflicting DM binding is final
  quarantine (`RECEIPT_MISMATCH`), never automatic resubmission.
- Shared backup/conversation transport keeps app/tenant/endpoint and recipient budgets;
  queues, authorization and backup worker semantics remain separate. Known no-delivery
  rejections map to backup `not_sent`; uncertain results stay unknown. Shared 60-second
  rate backoff is deliberately conservative, not a live capacity claim.
- Service health reflects conversation worker failure/death. Oversize is 413, immutable
  payload conflict 409, `QUEUE_FULL` 429, storage/unavailability 503. No raw message,
  secret or upstream exception/body is returned or logged.

## Capacity, originals and attribution

Server limits: 100 active / 1,000 total rows per principal, 1,000 active / 10,000 total
globally; 32,000,000 / 320,000,000 accounted bytes per principal/globally. Accounting
includes UTF-8 original + rendered text + 4 KiB per-row metadata reserve. Fair selection
rotates principals, then takes their oldest eligible row. Replays and receipts remain
available at capacity. These are local operational limits, not Feishu quota promises.

**No server original is automatically deleted, nulled or purged.** Originals and
principal/event/message mappings are needed for Phase 5 own-submission display. At
capacity, new IDs receive 429. Before rollout the owner must approve capacity and an
explicit retention/archive policy with dry-run evidence, bounded targets, idempotency
and audit. Do not reset the database or delete unknowns to work around the gate.

Frozen names are display hints, not cryptographic body authorship. The body is always
untrusted. Future own-author display must use saved message ID → actor/event mappings,
never parse `【name】`. Arbitrary quoted `【】`, newlines, tabs and ampersands remain usable;
bidi embedding/override/isolate and other control rendering hazards are neutralized.
Angle brackets and @ use inert fullwidth forms, without an unverified assumption about
HTML entity decoding. New rendering is version 2; old frozen version-1 records are not
rerendered or rewritten.

## Native behavior and local retention

Private account files are scoped by canonical origin/app/tenant/user, never by a rotating
session token. Capture freezes event/target/text synchronously. **Before any network
operation a durable attempted/unknown marker is saved.** Cancellation preserves that
uncertainty if account/generation still owns the work; account changes cannot write old
visible state. A crash/restart retains the same event. Bare 403/409/413/422 cannot prove
non-delivery; only validated authoritative receipts may report failed/membership_lost.
Malformed event/conversation/status/finality/message-ID receipts stay uncertain; a
decoded but invalid receipt from the real AccountClient immediately suspends automatic
retries. Stopped originals remain actionable after restart even without a transient error.

Failure backoff is 10–300 seconds, at most six consecutive failed automatic requests;
stopped work remains unknown. A valid receipt resets that failure budget. Healthy
accepted pending/sending queries continue every 60 seconds rather than being demoted
to uncertainty. The five-second window tick checks whether work is due. Explicit retry uses the existing event only (receipt GET after acceptance).
Server-final unknown is not automatically rearmed. Queue rotation prevents the first
20 uncertain rows from starving later rows. Old task completion cannot clear ownership
of a newer generation's flush.

The local outbox is transport storage, **not general history**. It caps at 200 records,
6,000,000 capture bytes, and an 8 MiB file ceiling, with reserved receipt/status growth.
Load validates IDs, statuses, text/byte/count limits, duplicates, attempts and coherence.
Corrupt/over-limit files remain intact and sending stays blocked. An uncertain save
(including rename-before-directory-fsync failure) blocks all new capture/flush until
explicit safe reload/reconciliation; it cannot silently create a second event.

Only **accepted, server-authoritative final receipts** may compact locally, including
final unknown, because originals remain on the service. Uncertainty is never relabeled
as successful delivery. Keep up to 50 cached final receipts; drop older final cache
entries as needed to make room under row/byte limits. Never compact unaccepted or active
unknowns. This is cache maintenance, not deletion of service records. At capacity,
original flush/replays remain possible; stopped records have a persistent recovery
entry point. Storage failures expose a separate reload action.

Account invalidation clears visible records/drafts/recovery synchronously, before await.
Same identity login reloads only its original events; another account/origin is isolated.
A delayed per-conversation revocation captures the newer draft before the single revoke
callback changes navigation. An account-scoped copy/discard recovery control remains
visible after falling back to an agent; only explicit discard or account invalidation
clears that recovery text. A window-level disclosure also retains stopped/revoked own
submissions, original IDs and same-event reconciliation after navigation fallback.
It never enters generic history, backup or agent routing.

Production AccountClient + outbox + AppState-equivalent callback integration is tested
with injected effects, including receipt 403, prior-unknown 409, 401 cleanup, mixed-type
invalid-principal 403, deferred old response and identity rotation. No real Keychain/UI.
Harness `@main` declarations are compile-flag guarded; all new async waits are bounded.

## Verification evidence

Artifacts are under ignored `build/phase4-loop/`; the regression tests and verifier
are checked-in source, not dependent on that directory. Python/Ruff executables:
`/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/{python,ruff}`.
SDK: `/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk`.

| Check | Actual result |
| --- | --- |
| Full host `python -m pytest -q` with isolated data directory | **1617 passed, 4 skipped, 1 known baseline failure** in 65.78s (`host-final-pytest.log`) |
| Repair-focused Python before host closure | **248 passed**, including 62 repair cases (`repair/python-final.log`) |
| Final production sending, AccountClient/composer and repair harnesses | **PASS**, including mismatched real-client receipt, stopped restart recovery, healthy polling, final-unknown cache and active-queue preservation (`host-final-native.log`) |
| Existing account lifecycle | **PASS** (`repair/native-account.log`) |
| Conversation navigation / Mission Control | **13 / 6 scenarios PASS** (`repair/native-navigation.log`, `repair/native-mission.log`) |
| Normal host SwiftPM build, SDK 26.5, normal sandbox | **PASS**, 34.25s (`host-final-swift-build.log`); existing capture/linker warnings |
| Existing native input backup harness, host | **PASS** (`host-final-backup-native.log`) |
| Affected Ruff + `git diff --check` | **PASS**, final osstack validation run below |
| XCTest / real GUI / real Feishu | **Not run; not claimed passing** |

Known baseline failure remains
`tests/test_instruction_contract.py::test_claude_records_intentional_asymmetry_and_design_contract`:
it expects the old README phrase `不是换名版录音工具`. README and that assertion are
unchanged. Full pytest also emitted one nonfatal asyncio subprocess-finalizer warning
during a voice-memory test (`Event loop is closed`); its origin was not established
by this phase. The result is not described as an all-green full suite.

Red evidence: original missing implementation checks; `repair/backend-red.log` (39
failures before the safety repair); `repair/native-red.log` (attempt marker missing at
wire boundary); `host-native-red.log` (real AccountClient failed to quarantine a wrong
conversation receipt). The corresponding permanent regression suites are
`tests/test_feishu_conversation_sending{,_repairs}.py` and the three
`macos/VoxLogTests/Feishu*Sending*Harness.swift` files. Successful receipt polling is
explicitly distinguished from six failed requests in the final tests. No existing
security assertion was disabled; the original Phase 3 discovery test was restored.

The nested Codex sandbox denied its SwiftPM manifest and the backup harness’s synthetic
`scope-salt` write. Those were not reported as passes; the host separately ran both
successfully with normal sandbox settings. Standalone Swift assertions compile actual
production code with injected effects; they are not XCTest or GUI evidence.

### osstack and audit trail

- Initial implementation: `run_49d4c405-73af-4c77-94f1-beb44127df6d`,
  `task_7f370708`, success (`STATE.md`).
- Audit repair: `run_c18c36c3-d348-4681-989d-2fbd4a4a335e`, `task_0a11f842`,
  success with two verifier commands (`repair-STATE.md`).
- Final host lint/whitespace: `run_16c2f829-b11f-4e8f-b2f9-36359725441d`,
  `task_9d46cc89`, success (`host-final-STATE.md`). Full tests/builds above are
  separate host evidence, not attributed to this lint-only Loop.
- CLI: isolated osstack 0.19.0 at
  `/Volumes/AIMATE_WORK/.osstack-vox-feishu/runtime/e28927d/bin/osstack`.
  Existing worktree provides isolation; no new worktree, Graph or shared daemon change.
  Accepted AGENTS/CLAUDE mirror warning was preserved; instruction files were not changed.
- Tool-less Claude audits use `--safe-mode --model claude-opus-5-5 --tools ''
  --disable-slash-commands --strict-mcp-config`. Actual model usage was verified.
  Provisional audits failed, driving the repairs; backend follow-up returned **PASS**.
  Its identity-lock question was checked against `FeishuLoginService.conversation_identity`,
  which already acquires both canonical locks. Native closure result is recorded below.
- Native F1/F2/F3 closure: real-client invalid receipts suspend; recovery controls derive
  from persisted records; only server-final local cache compacts; valid receipts reset
  the failure counter. Prefix text is display-only, never parsed as authenticated author.

Native final audit: **PASS**, all F1/F2/F3 findings closed and no remaining offline
release blocker (`native-closure-review.json`, `native-closure-findings.md`). Its caveats
about nested build/backup failures are superseded by the host build/backup evidence
above, not by the model's static audit. Nonblocking notes remain: normal pending rows
can show the unresolved-submission control, and queue JSON encoding near capacity may
need profiling before team rollout. No GUI performance claim is made.

Anonymous official evidence for the one-hour UUID window and business error table:
[Feishu message-create reference](https://open.feishu.cn/document/server-docs/im-v1/message/create).
The local source snapshot is `official-message-create.md`; it is public documentation,
not a tenant API result.

### Reproduce offline checks

```bash
VOXAGENT_DATA_DIR="$PWD/build/phase4-loop/reproduce-data" \
  /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python -m pytest -q
/Volumes/AIMATE_WORK/Developer/CodeX/vox-agents/.venv/bin/python \
  scripts/verify_feishu_conversation_sending.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
swift build --package-path macos \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## Remaining acceptance gates

The local service keeps originals under explicit bounds, so rollout needs a reviewed
capacity/retention policy rather than silent deletion. GUI light/dark layout, VoiceOver,
copy/recovery and close/reopen behavior remain unverified. CLT lacks XCTest; a full Xcode
CI/device environment is needed. Actual OAuth/scopes, complete tenant pagination, first
DM binding, one-hour UUID behavior and shared-bot quotas need separately authorized live
checks. Team HTTPS deployment remains a separate gate. No installed app was replaced.

# Sidebar/Context implementation verification

Date: 2026-10-04 Asia/Shanghai. Status: implemented and local checks passed; installed-app GUI, target-device cleanup and release remain separate gates.

## Implemented

- Default group selection, optional five-agent disclosure, separate full Feishu discovery disclosure.
- Group has no agent ID. Legacy coding navigation normalizes to group; execution repository is nil even with execute mode configured.
- Only explicit group send enqueues the team backup; optional agent input does not. Endpoint/target/login checks fail closed. No await between gate and captured enqueue configuration.
- Shared row spacing/height/selection outline. Unbound bots labeled unconfigured.
- Local Code Master inputs retained under coding; no history scan or migration enqueues a message. Text clearly distinguishes local history from full group history.
- Composer ASR drafts no longer enter generic durable history before Send. System dictation keeps its history behavior. Existing Feishu private drafts remain separate.
- Roster load filters in memory only; explicit cleanup is not silently run on every install. Local bindings are retained; workspace files remain untouched.

## Local checks

- osstack Loop task_f8fbcdd6 / run_76d6ddeb-b7bf-492d-8793-7fe5eee19726: migration fixture suite, Swift navigation/account harnesses and macOS build passed.
- Final navigation harness: 15 behavioral cases passed, including group execution isolation, no agent backup, default selection, stale-account responses and roster binding preservation.
- Migration: 6 pytest cases passed, covering dry-run, preserved rows/bindings, tombstoned reimport, repeat operation, restore, invalid schema/symlink refusal and injected partial-write recovery.
- Existing Feishu voice-draft harness passed (frozen destination, cancellation/logout/late events/revocation/renewal, zero durable writes). This does not stand in for a real microphone test.
- Native build with MacOSX26.5.sdk passed; link warnings reference missing optional CLT framework search paths. XCTest was not run locally.
- Ruff, diff whitespace, main plan links/fences and 36-task dependency graph checks passed.

## Audit disposition

Claude CLI Opus 5.5 was requested in tool-less challenge mode; actual modelUsage checked. First review found routing ambiguity, global backup leakage, implicit roster persistence and migration recovery gaps. Fixed by separate history/agent IDs, group-only backup, read-only roster filtering, explicit cleanup, schema validation, tombstones and restore.

Some initial hypotheses were resolved by source inspection: backup does not scan historical rows; a nil backup configuration means disabled; IDs are UUID TEXT; Git history export is append-only (local deletion does not delete existing remote JSONL); engine status comes from a separate snapshot; .feishu drafts use their own outbox, not local textInput. The screenshot and explicit user steering authorize Open Context Flow as the default; a personal-DM auto-selection is intentionally removed.

Second review completed with actual modelUsage claude-opus-5-5. It reviewed supplied text only; its attempted tool/no-op loop did not verify the worktree or run tests. Accepted fixes: errors scoped to target Agent; retired selection falls back to group; all roster mutators reload before saving; account/origin changes clear drafts and recreate composer; distinct group precondition messages; database-delete failure rollback in WAL mode and blank-agent preservation tests. Add-agent UI is already unreachable. Status metadata remains separate from locally authoritative bindings.

Correction to review input: the prompt initially assumed composer drafts skipped HistoryStore. Source inspection disproved this, and RecognitionSession now explicitly persists only system-input dictation; this fix has build coverage but still needs real microphone GUI acceptance. No claim that the second reviewer independently re-tested that later fix.

The master plan now states generic-history Git/Notion export behavior, inherited baseline status, per-device cleanup evidence and R00/R01 prerequisite for broad release. Pending legacy coding approvals require separate Mission Control acceptance before cleanup/release. Server target mapping must be rechecked in F00; no production authorization is bypassed by the pinned client target. Model reviews are not runtime test results.

## Operational limits

- No production service change or live Feishu call for this task.
- No snapshot device's records were deleted. Host OsborNs-Mac-mini dry-run contains only 3 coding history entries and zero retired-history candidates.
- Cleanup requires closing Vox and running the documented script on the actual device. Retired execution/approval audit data and cloud messages are deliberately outside local chat cleanup scope.
- Private snapshots remain until the owner chooses a retention policy; removal is recoverable cleanup, not secure erasure of all backups.
- Full Feishu timeline remains disabled in production. This group entry delivers local input through the existing backup service.

## CI follow-up

Initial PR #82 CI found a stale source-wiring assertion comparing history ownership to selectedAgent instead of localHistoryID. Updated the assertion to the new ownership key; retained the stale-result behavior. Root/mobile npm security gates additionally fail on dependency advisories (S00 in the master plan), outside this sidebar diff. PR stays draft; no claim that all CI passes or release is ready.

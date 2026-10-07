# Receipt echo and retained-original review audit closure

All four completed reviews in this increment used actual CLI2.1.291 canonical
claude-sonnet-5-5 firstParty, with tools disabled. Adjacent JSON retains exact
modelUsage and text. Baseline is6a8d4cc; review source was the working increment,
not a claim that baseline contained these changes. Final diff review returned
no confirmed blocker after protocol, migration, UI and condition repairs.

| Condition/finding | Disposition |
| --- | --- |
| Echo immutable and used by POST/replay | CLOSED: BackupStore.accept/replay uses status, which derives projectId/resolvedRepository only from stored payload. Positive POST/GET and catalog-rename replay tests pin the exact same echo. |
| Legacy reply shape | CLOSED: no-project valid rows add no attribution key; existing legacy status/body test remains unchanged and passes. |
| Damaged payload/RecursionError | CLOSED: fixed invalid marker only, no raw JSON/credentials/path echoed. Both status and worker authorization catch RecursionError; corrupt/nested fixtures block only one job. |
| Store missing snapshot | CLOSED: new selected-project store acceptance requires canonical manual snapshot, after original replay check. Direct domain test rejects a new missing snapshot and preserves replay of the old valid snapshot. The only legitimate source in current DTO is manual. |
| Client unknown/no repost | CLOSED: missing/wrong/unsupported/boolean version echo remains unknown, original retained; automatic flush never reposts. Explicit GET exact echo confirms and survives restart. |
| Old receipt missing project | CLOSED where original exists: event/scope/HMAC must match pending original before snapshot restoration. State remains unknown pending explicit matching GET. Migration fixture confirms without another POST. Without trusted original, remains operator gate; never infer from catalog. Conflict/rejected/blocked markers are preserved. |
| Salt/force unwrap | CLOSED:32byte salt loaded first; pending/receipt loading fails if absent; pending snapshot validation precedes HMAC recovery. Existing corruption/storage harness remains passing. |
| Scope and copy | CLOSED: RetainedContextInput synthesized Equatable includes event,text,project,state,scope. canReview rebuilds scoped list at click; stale actor fixture rejects old record. Text selection is removed so copying uses this guarded path. |
| Keychain/preview cache | CLOSED for rendering: preview fetched only by explicit action; no per-row/render credential call from the new panel. Account/profile getter uses in-memory Feishu profile, not Keychain. Actor/origin/target/config revision hides stale UI; copy always rereads current scope. Normal SSO renewal preserves stable verified identity. |
| Recovered project key name | CLOSED: submit stores resolvedRepository; tests assert persisted key and returned echo. No field guessing. |

Human/GUI result is **NOT EXECUTED**, not passed: CUA reported the Mac locked on
2026-10-06. No lock-screen bypass, real employee content or clipboard action was
performed. Native fixture compilation uses production view/tokens/types and only
synthetic inputs; it has no client instance, network or credential access. Audible
VoiceOver, real mic, team account/device and formal deployment remain distinct.

Remaining code/operations debt: pagination beyond20 retained rows, recoverable
archive/cap management, old target or unverified actor migration, receipts whose
original snapshot is gone, rollback422 user-resend flow, actual production
rollout. New review panel copies only; never calls POST, requeues, migrates targets
or deletes data. Server echo must roll out before the new client; rollback server
leaves attributed events unknown safely, until a supported matching GET returns.

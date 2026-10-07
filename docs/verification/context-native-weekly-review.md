# Native own-source review and transient weekly draft

## Implemented scope

The Open Context Flow group now mounts an inline, collapsed-by-default native
review panel. An explicit read uses the existing origin-bound signed-in credential
and **GET** `/v1/context-weekly-draft`, not the Feishu tenant. The server still
selects only the authenticated actor's currently authorized accepted backups.
No admin-wide inbox, personal-to-team visibility change or report publication is
introduced.

A date chooses a Monday in Asia/Shanghai. A separate action-time identity pin spans the entire paging session. Pages are manually loaded (including
empty/short continuation pages), at most ten pages / 500 sources. The panel
always describes incomplete coverage, omitted records, unsubmitted/private
inputs and user statements versus verified outcomes. Original text uses
`Text(verbatim:)`. A separate editable, volatile review draft quotes loaded
sources with event IDs and prompts the author for outcomes and evidence. Paging
pauses during editing. Reload explicitly clears the draft. The date picker pauses while editing; same-week date changes preserve loaded state. Deleting all editor text leaves the editor present. No model request, chat-history write, backup submission, automatic export or send exists. An explicit owner-checked draft-copy button is described below.

Version 1 native decoding rejects unexpected fields, invalid attribution,
unsupported evidence/visibility, duplicate events and repeated cursors. Source timestamps must fall inside the requested Shanghai week.
Identity/origin/configuration generation remain pinned before renewal and after
I/O. Account/profile/service/target changes replace the scoped view; week changes
and disappearance reset its generation. Outdated asynchronous responses cannot
repopulate cleared state. Read failure clears sources and their editable draft.
Network transport denies redirects and stops response accumulation at 4 MB.

## Verification

- `scripts/verify_context_weekly_review.py` compiles the actual production client
  and state model against the Python-generated synthetic protocol fixture.
  Cases cover Shanghai midnight/week boundaries, paging and empty continuation,
  repeated cursors, policy/version/unknown-field rejection, no-data state,
  edited draft preservation, week changes during I/O, account changes during I/O
  and credential renewal, permission/read-failure clearing, GET-only requests.
- Existing production queue/receipt Swift harness passes after transport changes.
- All 42 `tests/test_context_inputs.py` cases pass; server permission, pagination and golden
  producer regressions remain in force.
- Full macOS build passes with explicit installed MacOSX26.5 SDK. The initial
  default SDK attempt failed on system SwiftUIMacros availability across existing
  views; using the previously verified SDK resolves it without code workarounds.
- Ruff and `git diff --check` pass.
- Two substantive Claude CLI Sonnet5.5 static reviews completed, exact canonical model verified; findings and final narrow fixes are recorded in `context-project-audits/native-weekly-disposition.md`.
- osstack final acceptance: task `task_904945a4`, run
  `run_938720ea-4547-40cf-ac62-312b65e5cae9`; actual state recorded in
  `build/context-projects/NATIVE-WEEKLY-ACCEPTANCE.md`. This is local code verification,
  not GUI or production acceptance.

## Remaining limits

P01/P02 remain **IN_PROGRESS**. This is an actual native consumer/editor, not a
complete private intake/report system. No durable draft save, private inbox,
revision/withdrawal API, code-evidence verification or publication is shipped.
Permissions are rechecked on reads, not pushed into an already open editor;
there is no guarantee of immediate live revocation. A failed subsequent read
clears the derivative, but a local draft is not a durable revocation-aware report.
A future publication/export path must freshly revalidate every cited source and
its revision and invalidate withdrawn or inaccessible evidence. Source page
limits and omission flags must never be presented as complete work coverage.

GUI layout, focus, actual VoiceOver speech and second-member/device acceptance
remain unexecuted in the locked session. These controls have native accessibility
labels; source-code labels and compilation are not audible VoiceOver acceptance.
No installed app, formal release, production service or real Feishu message was
changed in this slice. PR82's previous HEAD has seven passing checks and the
existing mobile security failure; approval/merge readiness is not asserted.


## 2026-10-07 local coverage and lifecycle follow-up

Review exposes not-loaded, loading, failed, partial and authorized-query-exhausted states. Exhausted never means complete work records or verified results; omitted records remain partial even without another page. Literal generated drafts include the same coverage caveat. Empty visible queries cannot create invented drafts.

Temporary review clears on inactive scene, app resignation, any app-window close/minimize, collapse and disappearance. Production host is SwiftUI Window in VoxLogApp; notifications are conservative additional coverage, and unrelated window operations can discard transient work. Cleared notice and selected week survive suspension, but sources/draft do not. Epoch rejects late fetches and guarded editor callbacks cannot restore a cleared draft. Requests are not actively cancelled by suspend.

Draft edits and generation retain at most300000 Unicode scalar values. Incremental generation checks each source section before append; overflow retains original sources/previous draft, no clipping or posting. This is a retained-text bound, not a guarantee that TextEditor never allocates larger incoming strings. Existing synthetic production harness covers Unicode edit boundary, oversized50-source generation, stale callbacks, omitted sources, empty exhausted query and page cap. Full native compilation passed; installed GUI NOT_RUN and specialist VoiceOver DEFERRED. Final original120s Sonnet audit timeout remains NOT_PASS; scoped follow-up recorded separately. No remote push or deployment yet.


Loaded source counts group by explicit project+repository; unknown attribution remains separate. Pre-generation checkboxes choose which originals to quote; generated draft declares selected/loaded count. Accepted originals are unchanged. Selection freezes during draft editing; an explicit clear-temporary-draft action preserves sources and selection, allowing deliberate reselect/regenerate. Overflow50→35source and reselect36source cases pass in isolated production model tests; no publication or user-data deletion.


## Scoped Sonnet disposition and retained limits

The300s-bounded source review completed in110.587s with sole actual modelUsage/canonicalModelclaude-sonnet-5-5, providerfirstParty, full verdict no model/lifecycle/limit blockers. Raw weekly-final300-sonnet.json and exact SHA256 manifest are retained. Earlier90/120s timeouts remain failed attempts. This static verdict does not verify installed GUI, TextEditor overflow rendering, real notification delivery or VoiceOver.

Nonblocking findings prompted draftEpoch binding hardening and separating source checkbox from combined text; subsequent production-model regression/full macOS build/Ruff passed. Final repair review tracked separately. Floating voice panel hides withorderOut. The native read streams bytes with4MB cap. Package tools6.2 uses Swiftv5 production language mode, matching harness; actual native UI compilation is separate evidence.

Currently cached prior sources are not continuously revalidated against server policy while editing; later-page filtering does not retroactively erase earlier loaded statements. Explicit reload or account/service/target/view lifecycle invalidation clears them. Arbitrary app-window close/minimize remains conservative. TextEditor system copy can place text on the clipboard; clearing releases references, not cryptographic memory erasure. No publication pipeline or authorized report sharing is implemented by this feature.


### Implemented contract: explicit reviewed draft copy (local verification only)

Local-only user action, not publication or automatic backup. Copy requires a nonempty generated draft, no active read/failure and the same pinned credential scope as the source session. Validate actor scope and current draft epoch at action time before handing text to the synchronous clipboard writer; reject identity drift or errors, clear transient content, never overwrite clipboard on rejection. Return visible copied/write-failed/identity-denied status; reset it when editor changes, discard/reload or lifecycle clears. Clipboard persistence and system interoperability are explicit consequences; no secure clipboard erasure claim and no server policy revalidation inferred. Synthetic writer fixtures must cover exact edited text, no-write on mismatch/throw/epoch drift, writer failure retains text and subsequent success. Installed clipboard/GUI remain separate acceptance.

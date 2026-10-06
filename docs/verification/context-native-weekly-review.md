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
pauses during editing. Reload explicitly clears the draft. The date picker pauses while editing; same-week date changes preserve loaded state. Deleting all editor text leaves the editor present. No model request,
chat-history write, backup submission, export, send or clipboard button exists.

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

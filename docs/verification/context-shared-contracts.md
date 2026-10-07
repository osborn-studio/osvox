# Context source protocol contracts

P01/P02 preparation, not a mounted gateway, native review/editor, private inbox or
finished weekly report. No outbound request, new grant, source storage/export or
production change is introduced by these shared schemas.

`packages/contracts/src/context-inputs.ts` exports version1 source/page/draft
schemas and typed query schemas. Queries exclude requester/actor selectors,
numeric coercion, naive timestamps, excessive windows and invalid/non-Monday
weeks. Consumer code must still bind credentials/origin/account, cancel or
discard responses after identity changes, and validate upstream responses.
These schemas cannot authenticate actors, verify current project membership or
replace the server's IANA timezone/window filtering.

Responses preserve raw text as data and require explicit own-source coverage,
backup-destination share intent, user-statement evidence and mandatory user
review. Delivered transport is not verified code. Unknown versions/extra fields,
broadened scope, invented completion/evidence, repository paths/credentials,
over50 sources, duplicate source events and contradictory cursor flags fail
validation. Empty filtered pages may continue. Publication/automatic summary is
not part of this protocol.

The shared golden fixture `tests/fixtures/context-source-v1.json` was produced
from actual synthetic Python TestClient responses, with no live tenant or model
calls. Python regression compares the current API to that fixture; TypeScript
parses both fixture responses with the exported schemas. Changing the fixture
must deliberately reconcile producer and consumer contracts; do not update it
merely to silence a compatibility failure.

osstack finite verification is recorded in
`build/context-projects/CONTRACTS-ACCEPTANCE-STATE.md` and its JSON, task_11ad4d4b,
run_173110cf-68a2-4de6-b460-b564e66238b1, precommit baseline5700b2e.
Contracts build, gateway typecheck/full tests, web-console typecheck/full tests,
all own-source Python regressions, touched Ruff and diff checks passed.
Static Sonnet review must have a substantive final verdict and actual canonical
modelUsage, not just exit0, and stays separate from executable tests.

Still implementation work: gateway/native consumer with account-scoped request
lifecycle, safe source renderer, cursor aggregation/gap handling, editable draft,
freshness/withdrawal invalidation and explicit publication. Current schema-only
work cannot count GUI/VoiceOver/live acceptance or remove those P01/P02 tasks.

Final contracts also preserve Python microsecond window boundaries with exact integer arithmetic, reject UTC/year overflow and add defensive whitespace/canonical timestamp guards. The expanded actual API fixture covers manual attribution, fractional UTC timestamp and an encoded continuing cursor; opaque UUID is synthetic-owner-scoped rather than a stable identity fixture. Future consumers must pin cursors to account/origin/query and combine gap flags across all pages.

Actual final Sonnet5.5 static verdict is no confirmed blockers, with modelUsage/canonicalModel verified; full results and condition closure in context-project-audits/contracts-disposition.md. This does not count as execution or client/GUI acceptance.

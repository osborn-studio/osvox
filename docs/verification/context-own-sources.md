# Own Context source readback and weekly draft foundation

This increment starts P01/P02; it does **not** deliver a personal inbox, team
knowledge graph, generated weekly report, GUI, revision/withdrawal, or release.
The cloud archive already contains accepted backup inputs. These two read-only
endpoints let the authenticated owner review that source without querying Feishu,
running a model, exporting history, or posting a report.

## Version 1 contract

- `GET /v1/context-inputs?start=<aware ISO timestamp>&end=<aware ISO timestamp>`:
  half-open window, positive duration at most31days, default20 / maximum50 scanned
  rows. Optional `limit` and `cursor`. Unknown/duplicate parameters fail422.
- `GET /v1/context-weekly-draft?week=2026-10-05`: Monday date, seven calendar days
  in Asia/Shanghai. Optional `cursor` continues that same week; at most50 scanned
  rows per page. This is deterministic quoted source assembly, never a claim
  that code was finished or verified. `requiresUserReview=true`.
- Both require the current authenticated active owner. SQL derives organization
  and actor from the principal, including for administrators. Current target
  and project authorization applies. Source attribution uses the immutable
  accepted snapshot, even after catalog rename. No member/requester selector.
- `shareIntent=backup-destination`: records retain their configured destination;
  old records cannot safely be reclassified as private or team solely from a
  target ID. The native group submission has its own explicit team-share intent.
- Each source has exact `text`, `eventId`, UTC `submittedAt`, target, delivery
  status, optional project/repository snapshot and `evidenceKind=user-statement`.
  Delivery status is transport state, **not** code completion evidence.
- `coverage=currently-authorized-accepted-backups`. Offline/unaccepted/private
  sources are absent. Target revocation yields an own-row-only existence check
  and `omittedRecords=true`; no hidden content or other member counts are returned.
  Project revocation/corruption also signals omissions. No data never means no work.
- Keyset pagination orders `(created DESC,id DESC)`, scoped to the owner and
  target before the bounded scan. Project/corruption checks follow the scan, so
  a page may be empty with `hasMore=true`. Follow `nextCursor` rather than infer
  completeness from array length. The cursor only narrows rows; it grants no access.
- Raw payload projection is capped at100000characters in SQL (enough for accepted escaped-control/CJK/emoji input), then strictly parsed and compared to
  its original request SHA-256. This detects inconsistent rows, **not** malicious
  database tampering: the unkeyed digest is in the same database. It returns the
  original input, not evidence of the exact rendered Feishu message.
- Success and error responses are no-store/no-referrer/nosniff. Raw text stays
  JSON data. Any future renderer must escape it and avoid treating it as model
  instructions. No source text belongs in telemetry/diagnostic bundles.

An additive `(org,actor,created,id)` index supports bounded own-source reads;
queries use an independent read-only WAL connection with a best-effort0.25s/200000-VM-step budget and0.2s busy timeout, not the writer mutex. Opening an existing store preserves its rows and delivery states. Operator
deployment still needs index-build/disk planning and a tested rollback.

## Verification and actual model identity

Final osstack evidence is `build/context-projects/OWN-SOURCES-VERIFIED.md`
and matching JSON: task_05ff427f / run_a8a9ecab-3d00-46d6-9475-7692aa2959ce, precommit baseline99cb399. The acceptance
suite covers200 affected Python tests, Ruff and diff checks. No live tenant,
cloud deployment, installed-app replacement or user data changes.

One initial model invocation incorrectly used `claude-opus-5-5` because the
heartbeat still said Opus and that stale wording was followed instead of the
later project Sonnet requirement. Its actual firstParty modelUsage is retained
as investigation evidence, **not Sonnet acceptance**. It found cursor overflow,
coverage/pagination contract issues and overclaims; those were fixed and tested.
The existing authorized project automation `vox-pr-82-auto-fix` was updated
in place to require explicit `--model claude-sonnet-5-5` plus modelUsage checking.
The same schedule, id, thread, ACTIVE state and action boundaries were retained;
no global Claude settings or other project/platform schedule was changed.

Effective final Sonnet verdict in `context-project-audits/own-sources-sonnet-verdict.json` confirms B1/B2/B3 repairs and no remaining scoped blocker; actual firstParty modelUsage/canonicalModel verified. The intermediate tool-request-only response is retained as incomplete, not a pass. Static review does not execute the independent200-test suite. Details and non-blocking limits are in `own-sources-disposition.md`.

## Still implementation work, not just human acceptance gates

P01: separate private intake/visibility storage; optional tags and filtering;
revision/withdrawal and derived source invalidation; scoped export/search; native
source review integration and accessibility. Accepted backup sources remain
immutable; this increment cannot retract already delivered messages.

P02: editable native draft, source freshness/revocation handling, approved
model-backed synthesis with schema/source coverage checks if needed, explicit
user-approved publication flow. This endpoint is only quoted-source preparation.

Locked GUI remains unexecuted. After unlock, the assistant can run synthetic
GUI/AX checks. Audible VoiceOver, real microphone, second member/Mac, signing
and production approvals remain distinct final human batch dependencies.

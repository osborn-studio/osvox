# Own source review audit disposition

Baseline99cb399; only this incremental backend/API source scope. No model executed tests.

- **Wrong model investigation**: `own-sources-opus.json` is actual firstParty
  claude-opus-5-5. Stale heartbeat wording was followed instead of the later
  Sonnet requirement. Preserved as investigation, not Sonnet acceptance.
- **First effective Sonnet findings**: `own-sources-sonnet.json` reports actual
  claude-sonnet-5-5 and a completed review with blockers; not final acceptance.
- **Incomplete Sonnet attempt**: `own-sources-sonnet-final.json` returned actual
  Sonnet, exit0/is_error=false, but only requested Grep/Read via plaintext invoke
  markup with tools disabled. No verdict was produced; not counted as completed
  re-review. The next prompt supplies all required serializer/storage/schema and
  middleware source, explicitly requires a final verdict and forbids tool requests.

Repairs and executable evidence:

1. Cursor overflow: finite strict numeric type, absolute bound1e12, float SQLite
   binding. Huge integer/NaN/Inf/bool regression errors are private422.
2. Coverage: own-only target-window existence flag, including orphan outbox rows;
   current authorization scoped before content. Private/offline/unaccepted data
   absent; backup destination classification never guessed private/team.
3. Weekly cursor: accepted by weekly route, fixed Asia/Shanghai week,50+2-source
   test consumes both pages; half-open date windows and overflowing week covered.
4. Short/empty pages: explicit notices require following hasMore/nextCursor and
   combining page omission flags. No complete-report claim.
5. Fingerprint: unkeyed consistency check only; original accepted input readback
   does not prove exact rendered delivery or tamper resistance.
6. B1 legitimate large serialization:100000char cap covers accepted request
   serialization including escaped controls. Actual CJK2700, emoji2000 and
   control7900 accepted source round trips pass. SQL projection caps Python data.
7. B2 worker starvation: separate read-only WAL connection; no shared writer
   mutex, query_only, snapshot, closing,0.2s busy timeout and best-effort query
   progress budget0.25s/200000 VM steps. A deadline regression interrupts real
   scanning with generic503 without changing200 original rows. Does not claim
   a hard bound on physical I/O. Large windows may return503 rather than starve
   delivery; operators/clients need to use smaller read windows on large stores.
8. B3 scope: API/page notices state target-window vs page-specific project/corrupt
   omissions. Full capture requires all pages and combining flags; no report
   completion/evidence claim.
9. Error headers: no-store/no-referrer/nosniff middleware for new endpoints;
   startup validates IANA timezone. Disabled bearer owner is401 at AuthService,
   not the model-suggested403; test pins observed contract. Admin owner test
   explicitly sets synthetic admin role and still cannot read another actor.

Final osstack task_05ff427f / run_a8a9ecab-3d00-46d6-9475-7692aa2959ce:
200 affected Python tests, touched Ruff and diff verification pass. State read
from build/context-projects/OWN-SOURCES-VERIFIED.md; precommit baseline99cb399.

Automation readback in own-sources-automation.json verifies existing project-only
id/kind/thread/rrule/ACTIVE state, Sonnet explicit model and no fallback. Global
Claude configuration and all other project/platform schedules unchanged.

Remaining code: private intake/tags/search/revision/withdrawal; native source and
editable weekly UI; source freshness/invalidation and explicit publication. P01
and P02 are IN_PROGRESS foundations, not finished features. GUI/AX remains locked
and unexecuted; actual VoiceOver/mic/second-device/signing and production approval
are separate final human batch gates. No production deployment or real Feishu.

## Effective final Sonnet verdict

`own-sources-sonnet-verdict.json` is a completed static review, not just exit0: actual firstParty canonicalModel/modelUsage claude-sonnet-5-5, explicit final verdict with no confirmed remaining blocker for the scoped backend foundation, and B1/B2/B3 plus own LEFT JOIN closure. No tools or dynamic tests were run by the model. Full storage serializer/schema/canonical source was supplied. Independent200-test osstack evidence is separate.

Non-blocking debt retained: measure real-volume read budget before rollout; current target ID policy does not match historical target version/chat; SQLite physical I/O not a hard deadline; runtime needs IANA tzdata; add shared gateway contracts before introducing a consumer. Target policy controls own-source retrieval, not original group membership verification. No other actor or group history is exposed.

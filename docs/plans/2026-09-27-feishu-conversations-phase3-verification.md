# Phase 3 offline discovery and native navigation

Status: **DONE_WITH_CONCERNS (offline implementation)**. Final candidate: **1524
Python tests passed, 4 skipped, 1 pre-existing README failure**; native build and
standalone harnesses passed. Claude Opus 5.5 blocking findings closed. Local commit
only; live/GUI/XCTest/deployment gates remain unverified.

Phase 3 implements metadata discovery only. There are no conversation send, message-read,
outbox, timeline-body, or voice APIs. The personal channel is a mirror destination, not
an answering agent. Live rollout remains blocked on the Phase 0/2 tenant, OAuth/native
callback, controlled HTTPS/proxy, and macOS GUI gates.

## Configuration and API

`conversations_enabled` remains false by default and independent of input backup
`enabled`. With the default configuration the conversation router is absent (404),
the backup-only route surface is unchanged, and no discovery store/client is created.
Enablement still requires exactly one `feishu_login.tenant_orgs` entry. An enabled
runtime constructs its client and persistent mapping database during lifespan but
performs no discovery request or credential read until an authenticated discovery
request needs a tenant token. Existing enabled-backup startup behavior is unchanged.
For offline tests, inject `conversation_transport_factory` returning an
`httpx.MockTransport` and a synthetic `read_secret` function.

`GET /v1/conversations` takes no identity or raw chat identifier from the caller.
The existing `require_feishu_principal` checks authenticated method and the active
persisted app/tenant/user/org mapping. Discovery re-resolves that mapping and uses
its open ID for membership intersection. Successful response shape:

```json
{
  "identity": {"appId": "cli_example", "tenantKey": "example", "userId": "server-user"},
  "conversations": [
    {"id": "fc_server_generated_random_id", "kind": "personal", "name": "Feishu CLI", "capability": "discovery_only"}
  ]
}
```

The profile returned by login redemption and `/v1/auth/feishu/me` also adds `appId`;
old clients can ignore it. Desktop discovery binds to `(origin, appId, tenantKey,
userId)`, not session-token rotation. Raw chat IDs and open IDs are not in discovery
responses. IDs are random, persistent, and separately scoped for every app, tenant,
user and destination in `conversation-mappings.sqlite`; this database is independent
of input-backup and general history content and must survive service restarts.

Personal channel comes first, then the configured pinned groups in configured order,
then other groups by case-folded name (chat ID breaks ties server-side). Only explicit
`external=false` and matching nonmissing tenant groups are eligible. Denied groups
are removed before querying members. Actual user membership must be found in a
complete member traversal. Bot and member lists have a five-minute display-only
cache; policy filtering and identity validation run on each request. Expired cache
failures do not fall back to stale success. These caches must never authorize future
message reads or sends.

All conversation responses use `Cache-Control: no-store`. Errors are static categories:
401 authentication failure; 403 invalid Feishu principal or upstream permission denial;
429 `RATE_LIMITED`; 503 disabled-at-runtime, unavailable, malformed upstream response,
upstream rejection, identity mismatch, or exhausted pagination. Initial disabled
configuration has no route (404). No partial results or fabricated empty success are
returned on upstream failure. No external error text is forwarded.

The one context-owned tenant client shares conservative app, tenant and endpoint
budgets: 20 requests/second and 300/minute (token acquisition included), immediate
rejection when exhausted, no automatic retries. HTTP 429 and business codes 230020 /
99991400 trigger a 60-second shared cooldown. These are local protective budgets,
not new claims about a tenant's actual limits. Requests use a fixed HTTPS Feishu
origin, no environment proxy, no redirects, bounded timeouts, and a 1 MiB response
limit. Each list is capped at 20 pages of at most 100 items; `has_more` must be a
Boolean and continuing pages require a nonempty, bounded, never-repeated token.
Empty and short pages do not terminate traversal. Large directories can hit a
protective limit and receive an explicit error; they are never truncated silently.

## Native behavior

AppState owns one account client and one observable conversation store. The account
client privately constructs bearer-authenticated requests with its ephemeral,
no-cache, redirect-denying URLSession. The store cancels requests on account/origin invalidation and discards late
results using account/origin, selection, and generation checks. Selection changes
coalesce into one refresh after the in-flight network response completes, preventing
a collision with the server single-flight scan; the old ticket never applies. Logout, account or
origin change, and 401 clear account discovery state. The per-conversation 403 model
hook removes only that conversation; no message route is added in this phase.

Initial eligible discovery selects the personal channel once. Deliberate agent,
group, or approval navigation prevents subsequent discovery from stealing focus.
Feishu selections render a bilingual inline discovery-only placeholder with no
composer, agent history, or speech routing. Existing Mission Control and approval
navigation remain. Agents merge local store/workspace entries with engine entries;
engine fields win same-ID conflicts. Last observed engine rows survive omission or
disconnect because the current wire schema supplies no explicit archive/delete
state. No tombstones are inferred.

## Verification boundaries

The concrete command outputs and implementation report are in `build/phase3-loop/`.
The standalone Swift harness compiles the actual production navigation model and
observable store with XCTest behavioral methods and a small assertion shim. It does
not launch Vox, access Keychain, or use a network transport. A standalone harness
pass is not an XCTest or GUI pass. No real tenant calls, credential reads, callback
changes, production launch, deployment, push, or merge occurred. Phase 3 is delivered
as a local commit only; see final closure below.

## Second-loop repair verification

See `build/phase3-loop/repair/report.md` for every independent finding's disposition
and red/green logs. The affected offline Python suite now passes 211 tests; native
production-account, 12 navigation, 6 Mission Control and existing backup standalone
harnesses pass with SDK26.5. XCTest remains unavailable. The repaired full SwiftPM
build **passed on the host** with SDK26.5 (31.57 seconds), using normal SwiftPM
sandbox behavior. The nested Loop worker previously failed during sandboxed manifest
execution, before application compilation. No sandbox-disabling retry was needed
for the final host build.

Discovery now has an eight-second total scan deadline and at most twelve uncached
member traversals per scan, with nonblocking single-flight (`DISCOVERY_BUSY`) and
explicit `DISCOVERY_BUDGET_EXCEEDED` failures. Complete membership caches retain only
validated IDs, at most 20,000 total; each ID is at most 256 characters. Six requests
per principal per rolling minute and a five-second scan-failure cooldown protect
shared quotas. Principal-window storage is capped at 4096 active entries. Large
directories exceeding these limits fail explicitly; they are never returned as a
partial success. Permission/malformed/missing member pages remain whole-list failures.

Raw response bytes are capped at 1 MiB, compression is rejected, and request callers
have a total deadline (maximum ten seconds or the remaining scan time). A synchronous
wire worker that outlives a caller's deadline prevents additional wire work until it
exits; no workers queue behind it. HTTP4xx bodies are bounded and classified using
host-saved official error-code evidence; HTTP400/code test combinations are defensive
fakes, not claims of live verification. No automatic retries occur.

Native login attempts and authenticated sessions have separate epochs. Canonical
origin changes, logout and true expiry synchronously reset account/navigation;
credential effects are serialized and new login is blocked until stale writes are
cleaned up. Cleanup failure has an explicit retry control. Missing discovery profile
fields produce an unsupported state. Selection-bound tickets remain: selection during
load starts a fresh ticket without letting either response steal the explicit choice.
Per-group403 affects only that group; list403 removes selectable rows without logout.

The Feishu pane remains discovery-only with no composer or voice controls. Global
system dictation keeps the approved design's semantics; review M4's global-hotkey
change is deferred to Phase6, not silently included in Phase3.


## Host verification and Loop evidence

- Implementation Loop `task_d379b80d` / `run_a3853d1a-2ee4-4f7b-a004-cfd30ff555fc`
  ended **escalated**, because the host navigation verifier omitted required `--sdk`.
  This is a verifier-command failure, not a reported implementation success.
- Repair Loop `task_faf6e6d3` / `run_c8d0b8ed-08fe-4e4e-9134-2a44a1b599d2`
  ended **success**: execution exit 0 and both configured verifier commands passed.
  State: `build/phase3-loop/repair-STATE.md` and `repair-LOOP-STATE.json`.
- Host full regression: `VOXAGENT_DATA_DIR=$PWD/build/phase3-loop/final-test-data
  ../vox-agents/.venv/bin/python -m pytest -q` → **1514 passed, 4 skipped,
  1 failed** in 55.00 seconds. The only failure is the pre-existing
  `tests/test_instruction_contract.py::test_claude_records_intentional_asymmetry_and_design_contract`,
  which requires the old README phrase `不是换名版录音工具`. README and that test
  are unchanged in this phase; the failure also existed at Phase 2. One unrelated
  asyncio subprocess cleanup warning was emitted. Evidence: `final-full-pytest.log`.
- Host `swift build --package-path macos --sdk
  /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk` → **pass**; workspace module
  caches used, normal sandbox enabled. Existing ownership/linker-search warnings
  remain. Evidence: `final-swift-build.log`.
- Affected Python Ruff and `git diff --check` → **pass**.
- Native evidence is standalone production-code assertion harnesses, **not XCTest**:
  `verify_feishu_account.py`, `verify_feishu_conversation_navigation.py`, existing
  Mission Control and input-backup verifiers, all with `--sdk` SDK26.5.
- Official generic error-code reference:
  [Feishu error-code guide](https://open.feishu.cn/document/server-docs/api-call-guide/generic-error-code.md).
  Only public anonymous documentation was fetched, not a tenant API.

## Manual acceptance still pending

No production app was launched. Still unverified: actual sidebar layout/accessibility,
Mission Control preference and approval navigation in a live window, native browser
login/callback, live membership/scopes/capacity/error shapes, proxy/HTTPS and team
rollout. Offline harnesses cover state transitions but do not replace these checks.
The Phase 0 live probe and Phase 2 deployment gates remain prerequisites for rollout.
Next phase is Phase 4 (text sending); it has not started.


## Final follow-up closure (supersedes intermediate counts)

Claude Opus 5.5 follow-up initially returned **FAIL** with two confirmed blockers:

- **B1:** cancelling a request and immediately restarting can collide with the still
  running synchronous server scan. Fixed with a pending refresh: retain the old
  network request, reject its stale selection ticket, and issue one current-ticket
  request after it completes. UUID ownership prevents an old completion from
  clearing a replacement. A fake enforcing single-flight reproduced `4 != 1`
  before the fix; 13 navigation scenarios now pass, including group403 during load.
- **B2:** structurally invalid chat metadata could poison the cache for five minutes;
  rejecting control/bidi characters also let a group rename deny discovery globally.
  Eligible chat metadata is now validated before caching. Rendering hazards become
  U+FFFD without omitting the group; ordinary emoji joiners remain. Two new tests
  failed before the fix and pass after it, including nonmember discovery and recovery
  immediately after the five-second cooldown. Membership traversal remains whole-list
  fail-closed. This is presentation normalization, not weakened authorization.
- **B3:** conditional review concern is already enforced by
  `RuntimeSettings.conversation_identity_boundary` and
  `test_conversations_require_single_tenant_login`: enabled discovery requires login
  configured with exactly one tenant. No setting is guessed from a multi-tenant map.
- Optional missing-identity-row concern is already guarded by
  `resolve_conversation_principal` → `permits` under the same identity/service locks.
  Before rollout, explicitly check automatic account restore after app relaunch and
  UI status copy; native buffered response sizing remains a bounded-server assumption.

Final verification used osstack task `task_578d21d7`. Its first invocation failed
because the verifier named nonexistent `tests/test_input_backup.py`; that failure is
preserved in `closure-STATE.md`. The corrected run
`run_141fc812-9daa-4102-9255-8a9b7eeac178` **succeeded**: production account harness,
**204 selected Python tests**, **13 navigation scenarios**, and normal SDK26.5 Swift
build all passed. Evidence: `closure-corrected-STATE.md` / `closure-corrected-run.json`.
The selected test set differs from the earlier 211-test set; the full suite below
covers the final candidate.

Host full Python regression after these code changes: **1516 passed, 4 skipped,
1 known README assertion failure**, one existing subprocess-cleanup warning, 54.80
seconds (`closure-full-pytest.log`). Affected Ruff and whitespace checks pass.
No real tenant, secret store, production GUI, deployment, push or merge was used.


### Final display/eligibility audit closure

Further Claude Opus 5.5 follow-ups found and drove red/green tests for empty/overlong
names, lone surrogate characters, and contradictory duplicate chat IDs. Final
behavior: empty names use `Unnamed group`, names are capped at 256 characters,
control/bidi/surrogate characters become U+FFFD, and consistent page overlap renders
a group once. Every ID is validated; eligibility is recorded **before** filtering.
Repeated IDs with contradictory external/tenant eligibility fail the whole list in
either order and do not enter the cache. Non-string names remain protocol errors;
malformed-cache recovery tests use a non-string value. Membership checks remain
required and complete; display normalization never grants access.

Final targeted run `run_47867d94-4f12-4a55-9178-e7e49630d274` in
`eligibility-STATE.md` is **success** (recovery tests, affected Python suite and Ruff).
Red evidence: `name-hardening-red.log` (4 failures) and `eligibility-red.log`
(4 failures); final recovery suite has 13 passing tests.

Independent static audit disposition: **B1 PASS and B3 PASS** in
`closure-review.json`; **B2 display fixes accepted** in `names-review.json`, whose
remaining conflicting-eligibility blocker is **PASS** in `eligibility-review.json`.
All responses identify model `claude-opus-5-5`. Initial FAIL reports are retained;
this is iterative blocker closure, not a claim that every earlier audit passed or
that Claude executed the tests. Capacity and live/GUI gates remain unchanged.


Final full host regression after all code changes: **1524 passed, 4 skipped,
1 pre-existing README assertion failure**, one unrelated subprocess-cleanup warning,
54.14 seconds. Evidence: `eligibility-full-pytest.log`. Native code was unchanged
since its successful 13-scenario/account-harness/Swift build closure run. No later
backend change altered the transport contract.

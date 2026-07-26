# Implementation Plan: Vox Agent External TestFlight Pilot

- Program ID: `TFE`
- Status: Proposed; blocked until TFI exits `GO`
- Date: 2026-07-26
- Depends on: successful seven-day internal TestFlight cohort
- Exit unlocks: retention-gated P3.4/P3.5 decision
- Suggested effort: 14–20 focused implementation/infrastructure/release
  sessions plus TestFlight Beta App Review

## Overview

Open Vox Agent to a controlled external TestFlight cohort without exposing the
local engine wholesale or weakening the product's privacy boundary. The pilot
starts with 25 testers and may expand to at most 100 only after measured
stability, isolation, deletion, and support thresholds pass.

This program is not general availability. It adds the minimum hosted control
plane, consumer identity, public conversation edge, lifecycle controls,
observability, legal metadata, and support process needed to learn whether the
product creates repeat use.

## External pilot product

External testers receive:

- authenticated Personal workspace;
- iPhone capture → process → memory;
- face-to-face conversation;
- remote QR conversation through a locked public edge;
- grounded memory search and recent results;
- scoped approval remote when a compatible Mac/Agent workspace is connected;
- export and delete controls;
- explicit service/offline states.

External testers do not receive:

- enterprise organization administration;
- OIDC/SCIM;
- billing or paywall;
- hardware recorder support;
- Windows release claims;
- general public signup;
- unlimited storage or unlimited model usage;
- public access to engine, admin, memory, capture, speech, translation, health,
  docs, or OpenAPI routes.

## Recommended hosted topology

The provider and region require an owner ADR. The recommended logical boundary
is:

```text
                         authenticated TLS
iPhone ──────────────────────────────────────────────────┐
                                                        ▼
                                               private API gateway
                                         identity + capture + memory
                                                        │
                                                        ▼
                                               Vox Agent services
                                                        │
                                                        ▼
                                          tenant-scoped encrypted data

remote guest ── TLS ──> conversation edge allowlist ──> session service
                            exactly claim/replay/
                            final publish/live read/
                            live publish after P3.3E
```

The engine itself is on a private network. The public edge performs exact
method/template allowlisting and strips every unapproved credential/header.

For P3.3E, the public allowlist becomes exactly five operations:

| Method | Path template |
| --- | --- |
| `POST` | `/public/v1/conversation-sessions/claim` |
| `GET` | `/public/v1/conversation-sessions/{id}/turns` |
| `POST` | `/public/v1/conversation-sessions/{id}/turns` |
| `GET` | `/public/v1/conversation-sessions/{id}/live` |
| `POST` | `/public/v1/conversation-sessions/{id}/live` |

No prefix match is permitted.

## Architecture decisions

- Use separate authenticated API and public conversation origins.
- Use Sign in with Apple or an owner-approved equivalent personal identity
  provider; do not expose raw long-lived engine bearer credentials as the user
  experience.
- Map every external user to a principal and Personal workspace before data
  access.
- Introduce a bounded conversation-session store abstraction before scaling
  beyond one process. Recommended pilot implementation is an encrypted
  in-memory/TTL service with persistence disabled; record the provider choice
  explicitly.
- All schema changes have backup, forward migration, compatibility window, and
  rollback evidence.
- Production builds have demo mode off and fixed HTTPS origins.
- Analytics record only bounded operational and product events; no content.
- The pilot uses invitation-only enrollment even though TestFlight supports a
  public link.

## Task list

### Task TFE-01: Approve hosted topology, provider, region, and data boundary

**Description:** Record the cloud/provider decision, threat boundaries, data
classes, residency, backup, deletion, and incident owners before provisioning
resources.

**Acceptance criteria:**

- [ ] ADR names provider, region, environments, DNS zones, and service owners.
- [ ] Data classification covers account, device, audio, transcript, memory,
      conversation capability, audit, and metrics.
- [ ] Audio/transcript storage and retention defaults are explicit.
- [ ] Public versus authenticated route inventory is complete.
- [ ] Conversation ephemeral-store persistence behavior is explicit.
- [ ] Estimated pilot cost and hard spend limit are approved.

**Verification:**

- [ ] Product, Security/Privacy, and Release owners sign the ADR.
- [ ] A route inventory script matches documented operations.

**Dependencies:** TFI exit.

**Files likely touched:**

- `docs/decisions/` new hosted-pilot ADR
- `docs/security/` threat model
- `docs/product/` pilot cost/limit note

**Estimated scope:** M.

### Task TFE-02: Provision staging and pilot infrastructure as code

**Description:** Create reproducible staging and pilot environments with
private service networking, TLS, DNS, secrets, database, ephemeral session
store, health checks, and backup policy.

**Acceptance criteria:**

- [ ] Staging and pilot are separate projects/accounts or equivalent hard
      boundaries.
- [ ] Engine and data services have no direct public listener.
- [ ] Secrets come from a managed secret store.
- [ ] TLS, DNS, database encryption, backup, and restore policies are encoded.
- [ ] Spend alerts and resource limits prevent unbounded pilot cost.
- [ ] Infrastructure can be destroyed and recreated from reviewed code.

**Verification:**

- [ ] Infrastructure plan has no unexpected public resources.
- [ ] Staging deploy reaches private health checks.
- [ ] Backup/restore drill succeeds with synthetic data.
- [ ] Secret scan finds no credential in state output or repository.

**Dependencies:** TFE-01.

**Files likely touched:**

- new owner-approved `infra/` or deployment directory
- `.github/workflows/` staging/pilot deploy workflow
- deployment runbook
- `.gitignore` for local/state artifacts

**Estimated scope:** Split networking, data, and deployment into separate M
PRs.

### Task TFE-03: Implement personal identity exchange

**Description:** Verify the selected identity-provider assertion, provision a
Personal workspace, and issue short-lived Vox Agent access plus rotating
refresh credentials.

**Acceptance criteria:**

- [ ] Issuer, audience, nonce, signature, expiry, and replay are validated.
- [ ] Stable provider identity maps to exactly one Vox Agent principal.
- [ ] Account creation is invitation-gated.
- [ ] Access tokens are short-lived; refresh rotation detects reuse.
- [ ] Suspension and revocation invalidate future access within the declared
      SLO.
- [ ] Auth audit stores actor/action metadata, not provider token bodies.

**Verification:**

- [ ] Unit tests cover invalid issuer/audience/signature/nonce/expiry/replay.
- [ ] Concurrent first login creates one user/workspace.
- [ ] Revocation test meets the declared SLO.
- [ ] Cross-account token substitution fails.

**Dependencies:** TFE-01.

**Files likely touched:**

- `engine/auth.py`
- `engine/org_store.py` and centralized org schema/migration
- new context-owned identity service
- `engine/api/` identity router
- `packages/contracts/src/` auth contracts
- `services/api-ts/src/routes/` auth gateway
- focused auth/adversarial tests

**Estimated scope:** Split verification/provisioning and token lifecycle into
separate M PRs.

### Task TFE-04: Add mobile account and session lifecycle

**Description:** Connect iOS onboarding to the hosted identity exchange and
store only rotating application credentials in SecureStore.

**Acceptance criteria:**

- [ ] Invitation, sign-in, signed-out, suspended, refresh, and revoked states
      render explicitly.
- [ ] Tokens never enter AsyncStorage, URL, logs, screenshots, or analytics.
- [ ] Refresh is single-flight and bounded.
- [ ] Logout clears credentials, conversation capabilities, and private caches.
- [ ] Account deletion entry point is visible from Settings.

**Verification:**

- [ ] Mobile tests cover refresh races, expired refresh, suspension, and logout.
- [ ] Device logs contain no credential.
- [ ] A revoked account returns to signed-out state without displaying cached
      private content.

**Dependencies:** TFE-03.

**Files likely touched:**

- mobile auth/session module
- mobile onboarding/settings screens
- `mobile/voxagent-companion/src/api/client.ts`
- secure storage dependency/config
- mobile auth tests

**Estimated scope:** M.

### Checkpoint TFE-A: Authenticated hosted staging

- [ ] A staging TestFlight/ad-hoc build signs in through the selected provider.
- [ ] Every protected request derives principal/workspace server-side.
- [ ] Suspension/revocation works.
- [ ] Engine and data stores remain private.
- [ ] No long-lived engine credential is delivered as a user workflow.

### Task TFE-05: Enforce tenant isolation across pilot routes

**Description:** Extend adversarial coverage to every external mobile route:
capture, audio, process, sessions, memory, Agent query, approvals, token
balance, conversation host operations, export, and delete.

**Acceptance criteria:**

- [ ] Mutation bodies cannot override actor, workspace, role, or tenant.
- [ ] IDs from another workspace return bounded not-found/denied responses.
- [ ] Search, recent lists, citations, and action items cannot leak counts or
      existence across users.
- [ ] Idempotency keys are principal-scoped.
- [ ] Audit actor/workspace derives from the verified principal.

**Verification:**

- [ ] Adversarial two-tenant suite covers every route in the mobile contract.
- [ ] Logs and metrics do not reveal foreign identifiers.
- [ ] Personal local-mode regression suite remains green.

**Dependencies:** Checkpoint TFE-A.

**Files likely touched:**

- `engine/api/memory.py`
- `engine/api/speech.py`
- `engine/api/translation.py`
- `engine/api/conversation_sessions.py`
- permission/task routes
- `tests/org_collab/` and mobile route tests

**Estimated scope:** Split by vertical route group into M PRs.

### Task TFE-06: Add the bounded ephemeral conversation store

**Description:** Move conversation session ownership behind an interface that
supports the approved pilot topology while preserving P3.3/P3.3E semantics.

**Acceptance criteria:**

- [ ] Invite, participant capability, live draft, final turn, expiry, and end
      semantics remain compatible.
- [ ] Store has hard limits per session, principal, and deployment.
- [ ] Expiry is authoritative even after process restart.
- [ ] Ephemeral provider persistence is disabled or explicitly bounded by the
      ADR.
- [ ] Token comparison remains constant-time; raw token is never stored.
- [ ] A provider outage fails closed without exposing another session.

**Verification:**

- [ ] Contract suite runs against in-memory test store and pilot adapter.
- [ ] Restart/expiry and concurrent-claim tests pass.
- [ ] Capacity tests return bounded errors.
- [ ] Storage inspection finds no raw token, audio, or unrelated account data.

**Dependencies:** TFE-02, TFE-05.

**Files likely touched:**

- `engine/conversation_sessions.py`
- new conversation store protocol/adapter
- `engine/app_context.py`
- centralized config
- conversation tests and migration/deployment docs

**Estimated scope:** Split store interface and provider adapter into separate M
PRs.

### Task TFE-07: Implement exact public conversation ingress

**Description:** Deploy a dedicated edge that permits exactly the approved
claim, replay, final publish, live read, and live publish operations.

**Acceptance criteria:**

- [ ] Match is method plus normalized path template, never prefix.
- [ ] Every `/v1/*`, `/health`, `/docs`, `/openapi.json`, and unlisted public
      route is denied before the gateway.
- [ ] Authorization, cookies, forwarded credentials, and unapproved headers are
      stripped.
- [ ] Body/header/path limits and no-cache behavior are enforced.
- [ ] Concrete session path, body, token, transcript, translation, IP, and
      identifier digest are absent from edge logs.

**Verification:**

- [ ] External-network allow/deny probe covers all five allowed operations and
      representative denied routes.
- [ ] Encoded slash/backslash, duplicate slash, dot segment, invalid UTF-8, and
      oversized input tests fail closed.
- [ ] Log-content scan passes.

**Dependencies:** TFE-02, TFE-06.

**Files likely touched:**

- infrastructure edge/proxy configuration
- `docs/security/p3.3-conversation-ingress.md`
- ingress conformance script/tests
- deployment runbook

**Estimated scope:** M.

### Task TFE-08: Add abuse controls and resource quotas

**Description:** Protect identity, capture, model, and public conversation
routes with independent rate, concurrency, size, and spend limits.

**Acceptance criteria:**

- [ ] Sign-in, claim, replay, final publish, live publish, upload, processing,
      Agent query, and translation have separate policies.
- [ ] Limits key on privacy-safe principal/session/edge buckets without logging
      raw identifiers.
- [ ] Audio duration/size and model/token spend have hard ceilings.
- [ ] `429` responses are generic and retry guidance is bounded.
- [ ] Admin can disable a user, build cohort, or feature without redeploying.

**Verification:**

- [ ] Burst, sustained, distributed, and retry-after tests pass.
- [ ] Limit state cannot be used to infer another account.
- [ ] Cost spike simulation triggers alert and kill switch.

**Dependencies:** TFE-03, TFE-07.

**Files likely touched:**

- gateway/edge rate-limit configuration
- engine quota/rate-limit services in `AppContext`
- shared error contracts
- adversarial/load tests
- operations runbook

**Estimated scope:** Split identity/conversation and model/upload controls into
separate M PRs.

### Checkpoint TFE-B: Public-edge security

- [ ] Only five public guest operations are reachable.
- [ ] Authenticated API routes require valid principal.
- [ ] Tenant, replay, expiry, normalization, quota, and log-redaction suites
      pass.
- [ ] Security owner signs the staging evidence.

### Task TFE-09: Implement user export and verified deletion

**Description:** Give external testers a complete lifecycle for their account,
audio, transcript, memory, credentials, sessions, and derived data.

**Acceptance criteria:**

- [ ] Export is principal-scoped, asynchronous/bounded, and auditable.
- [ ] Deletion provides preview/confirmation and revokes credentials first.
- [ ] Audio, transcript, memory, indices, caches, and provider-side references
      are covered.
- [ ] Legal/audit records retained after deletion contain no content.
- [ ] Backup deletion/tombstone behavior and maximum completion time are
      documented.
- [ ] Repeated deletion requests are idempotent.

**Verification:**

- [ ] Seeded-account export contains only that account.
- [ ] Post-delete search/list/direct-ID queries return no user content.
- [ ] Backup/restore drill cannot resurrect deleted content after the declared
      window.
- [ ] Audit proves who requested and completed deletion without storing content.

**Dependencies:** TFE-05.

**Files likely touched:**

- retention/export services and API routes
- storage schema/migrations
- mobile Settings/privacy UI
- contracts/gateway
- deletion and restore tests

**Estimated scope:** Split export and deletion into separate M PRs.

### Task TFE-10: Add privacy-safe observability and incident operations

**Description:** Monitor availability, latency, failure, abuse, spend, and
client health without collecting voice or memory content.

**Acceptance criteria:**

- [ ] Metrics cover auth, capture upload/process, memory, speech, translation,
      conversation, and approval outcomes.
- [ ] Dashboards include request/error rate, p50/p95/p99, queue depth, storage,
      provider cost, crash-free sessions, and cohort funnel.
- [ ] Correlation IDs are random and bounded.
- [ ] Logs have retention, access controls, and deletion policy.
- [ ] Alerts have named responders and severity-specific runbooks.
- [ ] Kill switches exist for remote conversation, processing providers, Agent
      actions, and new enrollment.

**Verification:**

- [ ] Synthetic failures trigger each critical alert.
- [ ] Log/metric samples pass content and secret scans.
- [ ] Incident drill disables one feature and restores it without data loss.

**Dependencies:** TFE-02, TFE-08.

**Files likely touched:**

- engine/gateway metrics and redaction
- infrastructure dashboards/alerts
- incident and rollback runbooks
- privacy-safe telemetry tests

**Estimated scope:** Split application instrumentation and operations
configuration into separate M PRs.

### Task TFE-11: Prepare production mobile profile and kill switches

**Description:** Point the external TestFlight profile at the hosted origins,
enable only approved features, and prove both feature-flag states.

**Acceptance criteria:**

- [ ] Production profile uses fixed HTTPS origins.
- [ ] Demo mode is off and development menus are unavailable.
- [ ] Feature flags have owner, default, cohort, expiry, and cleanup date.
- [ ] Disabled features show an honest unavailable state.
- [ ] Client retries are bounded and respect server retry guidance.

**Verification:**

- [ ] Config inspection contains no secret.
- [ ] Tests cover on/off for every pilot flag.
- [ ] Staging build passes all critical flows with flags at pilot defaults.

**Dependencies:** Checkpoint TFE-B, TFE-09, TFE-10.

**Files likely touched:**

- `mobile/voxagent-companion/eas.json`
- `mobile/voxagent-companion/app.config.ts`
- mobile capability/feature module
- mobile screens and tests

**Estimated scope:** M.

### Task TFE-12: Publish privacy, support, and beta metadata

**Description:** Prepare the public documents and App Store Connect information
required for an honest external beta.

**Acceptance criteria:**

- [ ] Public privacy policy describes audio, transcript, memory, analytics,
      providers, retention, export, and deletion.
- [ ] Terms/beta notice explains experimental behavior and prohibited use.
- [ ] Support URL/email and incident contact work.
- [ ] App Privacy answers match actual app and third-party SDK behavior.
- [ ] Beta description, “What to Test,” review notes, and demo instructions are
      complete.
- [ ] Export compliance and content-rights answers have named owners.

**Verification:**

- [ ] Every URL is publicly reachable over HTTPS.
- [ ] Privacy owner traces each App Privacy answer to implementation.
- [ ] Reviewer can complete sign-in and core flow with supplied instructions.

**Dependencies:** TFE-09, TFE-10.

**Files likely touched:**

- public privacy/support site or documents
- TestFlight metadata source document
- mobile Settings links
- support runbook

**Estimated scope:** M plus owner/legal review.

### Checkpoint TFE-C: External release candidate

- [ ] CI, audits, builds, contract tests, and staging E2E are green.
- [ ] Public-edge security evidence is signed.
- [ ] Export/delete and incident drills pass.
- [ ] Privacy/support URLs and metadata are live.
- [ ] Production build has demo mode off.
- [ ] Rollback and cohort kill switches are verified.

### Task TFE-13: Submit the first external build for Beta App Review

**Description:** Upload the exact candidate, create the external group, attach
review information, and submit only after Checkpoint TFE-C.

**Acceptance criteria:**

- [ ] Build commit, EAS build ID, bundle version, and build number are linked.
- [ ] Internal group exists before the external group.
- [ ] External group starts with a tester limit of 25.
- [ ] Reviewer account/invitation and backend are available for review.
- [ ] Known limitations do not contradict the implemented product.

**Verification:**

- [ ] App Store Connect build reaches `Ready to Test` or documents rejection.
- [ ] Review warnings and metadata are archived in the release record.
- [ ] Rejected builds are not distributed.

**Dependencies:** Checkpoint TFE-C.

**Files likely touched:**

- TestFlight release/evidence document
- App Store Connect metadata source

**Estimated scope:** S plus review wait/response.

### Task TFE-14: Roll out to the 25-tester canary

**Description:** Invite a deliberately small, known-use-case cohort and monitor
for at least seven days.

**Acceptance criteria:**

- [ ] Tester criteria and invitation list match the approved cohort.
- [ ] Daily health review covers crashes, latency, auth, capture, processing,
      conversation, deletion, support, and spend.
- [ ] New error types and every P0/P1 report are triaged the same day.
- [ ] No cohort expansion occurs during an unresolved red threshold.

**Verification:**

- [ ] Seven-day canary readout compares metrics with the internal cohort.
- [ ] At least ten testers complete one core workflow.
- [ ] Rollout decision is `ADVANCE`, `HOLD`, or `ROLLBACK`.

**Dependencies:** TFE-13 approval.

**Files likely touched:**

- privacy-safe pilot readout
- osstack defects and decision card

**Estimated scope:** Seven days plus daily operations.

### Task TFE-15: Expand to at most 100 testers

**Description:** Increase the invitation limit only after canary thresholds
pass, then hold long enough to measure repeated use.

**Acceptance criteria:**

- [ ] Canary has no open P0/P1 defect.
- [ ] Expansion uses the same or a separately reviewed build.
- [ ] Support capacity and spend budget cover 100 testers.
- [ ] At least four weeks of cohort data are retained in aggregate form.
- [ ] Growth readout can answer which workflows cause weekly return.

**Verification:**

- [ ] Crash-free, capture, processing, reconnect, deletion, and isolation
      thresholds pass.
- [ ] Four-week retention and workflow-frequency report is complete.
- [ ] Product owner signs the GROW gate decision.

**Dependencies:** TFE-14 `ADVANCE`.

**Files likely touched:**

- aggregate pilot readout
- GROW/P3.4/P3.5 osstack cards

**Estimated scope:** Four-week measurement window plus support.

## Release verification matrix

```bash
# Repository gates
.venv/bin/ruff check .
.venv/bin/python -m pytest tests \
  --ignore=tests/test_engine_e2e_claude.py \
  -W error::DeprecationWarning -q --tb=short
npm audit --audit-level=high
npm run build --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
(cd mobile/voxagent-companion &&
  npm audit --audit-level=high &&
  npm run typecheck &&
  npm test &&
  npx expo-doctor)

# Conversation and mobile preflight
uv run python scripts/verify_conversation_session.py \
  --evidence build/p3.3-evidence/external-preflight.md
uv run python scripts/verify_mobile_device.py \
  --platform iOS \
  --evidence build/mobile-evidence/external-ios.md

# Deployment-specific checks are defined by the approved TFE-01 ADR:
# infrastructure plan, staging deploy, route allow/deny probe,
# backup/restore, delete, alert, and rollback drills.
```

## Rollback plan

### Immediate triggers

- cross-user/workspace access;
- content or credential leakage;
- deletion failure or resurrected data;
- public exposure of a non-allowlisted route;
- refresh-token replay not detected;
- crash/error/latency red threshold;
- uncontrolled provider spend;
- inability to revoke a tester or disable a feature.

### Actions

1. Stop new enrollment.
2. Disable the affected feature or external group.
3. Revoke affected sessions/credentials.
4. Roll back client/server to the last green version.
5. Preserve data unless the incident response owner authorizes bounded cleanup.
6. Verify private Mac/local workflows remain available.
7. Notify affected testers and record incident scope without private content.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Local-first engine is exposed wholesale | Critical | Separate gateway and exact conversation edge allowlist |
| External identity is confused with admin credentials | Critical | Dedicated identity exchange and short-lived app tokens |
| In-memory sessions fail across replicas/restarts | High | Store abstraction and approved ephemeral adapter |
| Analytics collect sensitive voice content | Critical | Schema allowlist, redaction tests, aggregate metrics only |
| Beta review cannot exercise the backend | High | Reviewer invitation/account and stable staging/pilot service |
| Rapid cohort growth overwhelms support or spend | High | 25-person canary, hard budget, 100-person cap |
| Deletion misses derived data or backups | Critical | End-to-end deletion and restore-resurrection tests |

## Exit criteria

TFE is complete when:

- Beta App Review approves the build;
- 25-person canary passes before any expansion;
- the pilot reaches at most 100 testers with stable operations;
- isolation, ingress, export, deletion, observability, incident, and rollback
  evidence are signed;
- four-week aggregate data identifies repeat-use workflows;
- Product explicitly authorizes, holds, or cancels P3.4/P3.5;
- no general-availability claim is made.

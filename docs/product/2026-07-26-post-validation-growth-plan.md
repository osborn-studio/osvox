# Implementation Plan: Retention-Gated Personal Growth

- Program ID: `GROW`
- Status: Proposed; measurement-only until TFE exits
- Date: 2026-07-26
- Depends on: external TestFlight pilot with four-week aggregate evidence
- Primary deliverables: P3.4 language-learning memory and P3.5 Personal
  entitlements/billing
- Enterprise/hardware disposition: dependency-gated, not part of the initial
  Personal growth implementation
- Suggested effort after authorization: P3.4 8–12 focused sessions; P3.5
  10–15 focused sessions plus store review and sandbox qualification

## Overview

Use external-beta evidence to decide what deserves additional product
investment. The default is not to build the entire roadmap. The program first
measures which of capture, conversation, memory, and Agent approval causes
weekly return. Only then may it:

1. build opt-in language-learning memory when users repeatedly correct, save,
   or revisit multilingual phrases;
2. add Personal entitlements and billing when repeat value and willingness to
   pay are demonstrated;
3. prepare Enterprise identity/fleet work only after a named private pilot;
4. leave hardware productization in discovery until software retention and
   device-economics gates pass.

Personal local data remains usable if the user is offline, hosted services are
down, or a subscription expires.

## Decision framework

The following thresholds are hypotheses for owner review, not fabricated
current metrics.

### Authorize P3.4 when all are true

- at least 30 external testers are weekly active;
- week-four retained testers are at least 20% of activated testers;
- at least 20% of weekly active testers repeat a multilingual conversation or
  make a correction/save action in two separate weeks;
- qualitative feedback contains at least ten distinct requests to remember,
  practice, correct, or reuse phrases;
- capture/conversation privacy and deletion gates remain green.

### Authorize P3.5 when all are true

- P3.4 or another named core workflow increases repeat use in a measured cohort;
- week-four retention remains at least 20%;
- at least 30% of weekly active testers perform a core workflow at least three
  times per week;
- at least ten testers explicitly indicate willingness to pay for a defined
  benefit;
- model and hosted infrastructure costs are measured per active user;
- no subscription rule can destroy or lock the user's existing local data.

### Authorize P4 Enterprise work when all are true

- a named organization, sponsor, pilot owner, and private deployment target
  exist;
- pilot requirements need OIDC/SCIM, retention, audit, or fleet controls that
  Personal cannot satisfy;
- P4.1 tenant isolation remains green;
- support, security, deployment, and rollback owners are named.

### Keep P5 hardware in TRIAGE until all are true

- one software workflow has durable retention;
- capture frequency justifies a dedicated device;
- a versioned protocol and unit-economics owner are funded;
- manufacturing, security, support, return, and firmware-update responsibilities
  are accepted.

## Privacy-safe measurement model

Allowed events describe workflow state, not content:

```text
activation.completed
capture.started / uploaded / processed / failed
memory.opened / searched / result-opened
conversation.started / final-turn / ended / reconnect-failed
learning.opted-in / phrase-saved / review-completed / phrase-deleted
approval.opened / approved / denied
entitlement.paywall-viewed / purchase-started / activated / restored / failed
```

Allowed dimensions are bounded enumerations or coarse buckets:

- app/build version;
- platform/OS major;
- workflow/mode;
- language-pair code;
- success/failure code;
- duration and latency bucket;
- cohort and feature-flag assignment;
- anonymous rotating analytics identifier if explicitly approved.

Never collect:

- raw audio;
- transcript or translation text;
- memory titles/bodies;
- prompts or Agent outputs;
- contact information;
- precise timestamps linked to content;
- conversation capability, token, QR payload, session path, or resource ID.

## Task list

### Task GROW-01: Finalize the metric dictionary and consent boundary

**Description:** Define every retained product event, field, purpose, retention,
access role, and deletion behavior before adding new instrumentation.

**Acceptance criteria:**

- [ ] Every event has an owner and a product decision it supports.
- [ ] Event schemas reject unknown fields and free-form content.
- [ ] Analytics consent and operational telemetry are separated.
- [ ] Retention and deletion behavior is documented.
- [ ] App Privacy answers remain accurate.

**Verification:**

- [ ] Schema tests reject representative transcript, prompt, email, token, and
      identifier fields.
- [ ] Privacy owner signs the metric dictionary.
- [ ] Disabled analytics produces no product event.

**Dependencies:** TFE exit evidence available.

**Files likely touched:**

- new analytics contract under `packages/contracts/src/`
- engine/mobile analytics modules
- privacy/measurement documentation
- schema/redaction tests

**Estimated scope:** M.

### Task GROW-02: Produce the four-week workflow and retention readout

**Description:** Calculate activation, weekly use, workflow frequency, failure,
and retention cohorts without joining to private content.

**Acceptance criteria:**

- [ ] Activation denominator and cohort windows are explicit.
- [ ] Capture, conversation, memory, and approval funnels separate attempts,
      success, and repeat use.
- [ ] Failure and availability are shown next to engagement.
- [ ] Small cohorts are suppressed or aggregated to the approved minimum.
- [ ] The readout states limitations and missing data.

**Verification:**

- [ ] Metric calculations reproduce from a bounded, content-free snapshot.
- [ ] Product and Privacy owners review the report.
- [ ] The decision records `AUTHORIZE`, `HOLD`, or `STOP` for P3.4 and P3.5
      separately.

**Dependencies:** GROW-01.

**Files likely touched:**

- product analytics query/report source
- `docs/product/` decision readout
- osstack GROW/P3.4/P3.5 cards

**Estimated scope:** M.

### Checkpoint GROW-A: Investment decision

- [ ] P3.4 and P3.5 each have an independent written decision.
- [ ] A hold/stop decision does not trigger implementation tasks.
- [ ] Evidence contains no private content.
- [ ] The next feature has a measurable adoption/retention hypothesis.

## P3.4: Opt-in language-learning memory

P3.4 tasks remain blocked unless Checkpoint GROW-A authorizes P3.4.

### Task P34-01: Specify the learning-memory contract and algorithm

**Description:** Define a separate, opt-in learning record rather than
overloading generic memory nodes. Record provenance, user correction, language
pair, review state, and deletion semantics.

**Acceptance criteria:**

- [ ] Record distinguishes source phrase, translated phrase, user correction,
      and normalized searchable form.
- [ ] Provenance references an authorized final segment/turn without copying
      raw audio.
- [ ] Consent state and source workflow are required.
- [ ] Review scheduling algorithm and timezone behavior are deterministic.
- [ ] Schema is additive/versioned and rejects booleans as numeric ratings.
- [ ] Generic Agent memory cannot silently become learning memory.

**Verification:**

- [ ] Contract tests cover valid, invalid, legacy-absent, and deletion shapes.
- [ ] Example schedule is reproducible across Python and TypeScript.
- [ ] Product/Privacy approve the spec.

**Dependencies:** Checkpoint GROW-A authorizes P3.4.

**Files likely touched:**

- `docs/product/` P3.4 feature specification
- `packages/contracts/src/` learning contract
- contract tests

**Estimated scope:** M.

### Task P34-02: Add centralized learning schema and migration

**Description:** Store learning records in a principal/workspace-scoped schema
with explicit retention and no constructor-owned ad hoc migration.

**Acceptance criteria:**

- [ ] Migration is centralized, versioned, idempotent, and rollback-aware.
- [ ] User/workspace, language pair, source reference, review schedule, and
      consent are indexed appropriately.
- [ ] Existing installations migrate with zero learning records and no
      behavioral change.
- [ ] Delete-by-user and delete-by-source are supported.

**Verification:**

- [ ] Empty, populated, repeated, and rollback migration tests pass.
- [ ] Cross-user direct-ID reads fail.
- [ ] Backup/restore preserves authorized records only.

**Dependencies:** P34-01.

**Files likely touched:**

- centralized engine schema/migration files
- new context-owned learning store
- `engine/app_context.py`
- migration/store tests

**Estimated scope:** M.

### Task P34-03: Add explicit opt-in and learning controls

**Description:** Give users a clear consent surface before any phrase is saved
for learning and provide pause/disable/delete controls.

**Acceptance criteria:**

- [ ] Default is off for existing and new users.
- [ ] Opt-in explains what is saved, why, retention, export, and delete.
- [ ] Disable stops future saves without silently deleting existing records.
- [ ] Delete supports preview and confirmation.
- [ ] State syncs across authorized devices without overriding a newer local
      choice.

**Verification:**

- [ ] API and mobile tests cover off, opt-in, pause, disable, and delete.
- [ ] No learning record is created while off.
- [ ] Consent/audit contains metadata only.

**Dependencies:** P34-02.

**Files likely touched:**

- learning policy/service and API router
- contracts/gateway
- mobile Settings/learning screen
- consent and deletion tests

**Estimated scope:** Split backend and mobile UI into separate M PRs.

### Task P34-04: Save corrections and phrases with provenance

**Description:** Let a user save a final conversation/capture phrase or
correction into learning memory without trusting arbitrary tenant/source IDs
from the client.

**Acceptance criteria:**

- [ ] Server resolves the source reference within the principal's workspace.
- [ ] Correction preserves original, corrected, and translated roles.
- [ ] Duplicate save is idempotent.
- [ ] Unsupported or expired source fails with a bounded response.
- [ ] Save action updates no generic memory without explicit command.

**Verification:**

- [ ] Cross-user and forged-source tests fail.
- [ ] Duplicate and concurrent save tests create one record.
- [ ] Named-device flow saves from both capture and conversation.

**Dependencies:** P34-03.

**Files likely touched:**

- learning service/API
- capture/conversation source resolution
- contracts/gateway
- mobile capture/conversation actions
- adversarial and mobile tests

**Estimated scope:** Split capture-source and conversation-source slices into
separate M PRs.

### Task P34-05: Implement deterministic spaced review

**Description:** Produce a bounded daily review queue and update schedules from
simple remembered/forgotten/again ratings.

**Acceptance criteria:**

- [ ] Queue is principal-scoped and bounded.
- [ ] Same inputs produce the same next-review result.
- [ ] Timezone/day-boundary handling is explicit.
- [ ] Offline review operations are idempotently reconciled.
- [ ] No LLM call is required to schedule reviews.

**Verification:**

- [ ] Fake-clock tests cover intervals, day boundaries, overdue items, and
      repeated submissions.
- [ ] Offline reconciliation test preserves latest valid local response.
- [ ] Performance remains bounded at the pilot record limit.

**Dependencies:** P34-04.

**Files likely touched:**

- learning scheduler/service
- API/contracts/gateway
- fake-clock tests

**Estimated scope:** M.

### Task P34-06: Build the mobile review queue

**Description:** Add a focused Review surface for due phrases, context,
translation, correction, rating, and next-review state.

**Acceptance criteria:**

- [ ] Due/empty/offline/error states are distinct.
- [ ] Original, translation, and correction have accessible labels.
- [ ] User can edit, rate, delete, and leave without losing the queue.
- [ ] Status is not color-only and motion follows the mobile semantic grammar.
- [ ] Private text is not copied into notifications by default.

**Verification:**

- [ ] Component/state tests cover all review actions and offline recovery.
- [ ] VoiceOver and Dynamic Type manual checks pass.
- [ ] Named-device review produces the expected next schedule.

**Dependencies:** P34-05.

**Files likely touched:**

- `mobile/voxagent-companion/App.tsx`
- new learning/review screen and components
- `mobile/voxagent-companion/src/api/client.ts`
- `mobile/voxagent-companion/src/theme.ts`
- mobile tests

**Estimated scope:** M.

### Task P34-07: Complete export, deletion, retention, and isolation evidence

**Description:** Prove learning memory participates correctly in every data
lifecycle and privacy control.

**Acceptance criteria:**

- [ ] User export includes understandable learning records.
- [ ] Phrase, source, and account deletion remove learning derivatives.
- [ ] Retention sweeper handles learning policy without deleting unrelated
      memory.
- [ ] Recommendations never include another principal's phrase.
- [ ] Audit remains content-free.

**Verification:**

- [ ] Export/delete/retention tests pass.
- [ ] Adversarial two-user recommendation/review suite passes.
- [ ] Restore drill does not resurrect deleted learning data after the declared
      window.

**Dependencies:** P34-06.

**Files likely touched:**

- retention/export/deletion services
- learning store/query
- adversarial tests
- privacy and support documentation

**Estimated scope:** M.

### Checkpoint GROW-B: P3.4 pilot

- [ ] P3.4 is opt-in and default-off.
- [ ] Save/review/export/delete work on named devices.
- [ ] No cross-user or content-logging defect exists.
- [ ] A feature-flagged cohort runs for at least two weeks.
- [ ] Review completion and weekly retention improve or P3.4 is held.

## P3.5: Personal entitlements and billing

P3.5 tasks remain blocked unless Checkpoint GROW-A authorizes P3.5 and the
offered paid benefit is named. Payment is not a substitute for product value.

### Task P35-01: Define plans, entitlements, and offline guarantees

**Description:** Specify the smallest paid plan model and which capabilities
are local-free, hosted-quota, or unavailable. Protect existing local data from
subscription state.

**Acceptance criteria:**

- [ ] Each plan maps to explicit entitlements and quota units.
- [ ] Local capture/history/export/delete remain available after expiry.
- [ ] Hosted translation/processing/Agent limits have deterministic behavior.
- [ ] Grace, retry, expired, refunded, revoked, and unavailable-store states are
      defined.
- [ ] No paywall blocks privacy, export, delete, or account management.

**Verification:**

- [ ] Product, Finance, Support, and Privacy approve the plan matrix.
- [ ] Contract examples cover every entitlement state.

**Dependencies:** Checkpoint GROW-A authorizes P3.5.

**Files likely touched:**

- `docs/product/` P3.5 plan/entitlement specification
- `packages/contracts/src/` entitlement contracts
- contract tests

**Estimated scope:** M.

### Task P35-02: Choose and prove the iOS purchase integration

**Description:** Select the StoreKit/Expo-compatible purchase path with a
minimal native spike before building server billing.

**Acceptance criteria:**

- [ ] Decision covers SDK maintenance, receipt/transaction access, restore,
      server notifications, privacy manifests, and Expo compatibility.
- [ ] Sandbox product loads in a signed development build.
- [ ] Purchase result can be correlated by opaque transaction ID without
      logging receipt bodies.
- [ ] No production secret is bundled.

**Verification:**

- [ ] Named-device sandbox spike loads products and completes/cancels a test
      purchase.
- [ ] Dependency audit and privacy-manifest inspection pass.
- [ ] ADR records chosen SDK and fallback.

**Dependencies:** P35-01.

**Files likely touched:**

- `docs/decisions/` purchase integration ADR
- mobile package/config
- isolated purchase spike/module and tests

**Estimated scope:** M.

### Task P35-03: Add reconciled entitlement and transaction storage

**Description:** Store App Store transactions and effective entitlements
idempotently, separate from the existing usage token ledger.

**Acceptance criteria:**

- [ ] Original transaction and transaction IDs are unique/idempotent.
- [ ] Effective entitlement derives from verified store state, not client
      claims.
- [ ] Renewal, upgrade, downgrade, grace, billing retry, revoke, and refund are
      represented.
- [ ] Migration is centralized and rollback-aware.
- [ ] Existing token ledger entries remain intact.

**Verification:**

- [ ] Duplicate/out-of-order/concurrent transaction tests pass.
- [ ] Forged client entitlement is rejected.
- [ ] Migration and rollback tests pass.

**Dependencies:** P35-02.

**Files likely touched:**

- centralized billing schema/migration
- context-owned entitlement store/service
- `engine/app_context.py`
- billing tests

**Estimated scope:** M.

### Task P35-04: Verify transactions and App Store notifications

**Description:** Add server-side verification and notification reconciliation
with signature, environment, replay, ordering, and idempotency controls.

**Acceptance criteria:**

- [ ] Signed data is verified against the approved Apple trust path.
- [ ] Sandbox and production environments cannot be confused.
- [ ] Notification replay is idempotent.
- [ ] Out-of-order events converge to current verified state.
- [ ] Raw signed payloads and receipts are not written to general logs.
- [ ] Reconciliation job repairs missed notification state.

**Verification:**

- [ ] Valid/invalid signature, replay, environment, order, and refund tests
      pass.
- [ ] Scheduled reconciliation corrects a deliberately missed event.
- [ ] Audit records bounded transaction metadata and actor/service identity.

**Dependencies:** P35-03.

**Files likely touched:**

- billing verification/reconciliation services
- API/webhook route
- contracts/gateway
- notification and retry tests

**Estimated scope:** Split verification and reconciliation into separate M PRs.

### Task P35-05: Enforce entitlements and quota atomically

**Description:** Apply effective entitlements at hosted model/cost boundaries
without blocking local data access.

**Acceptance criteria:**

- [ ] Protected operations reserve and settle quota idempotently.
- [ ] Concurrent requests cannot overspend the same quota.
- [ ] Provider failure releases or reconciles reservations.
- [ ] Local capture, history, export, and delete remain available.
- [ ] Denials return stable reason codes and current entitlement summary.

**Verification:**

- [ ] Concurrency, retry, failure, refund, and rollover tests pass.
- [ ] Subscription expiry does not delete or hide local data.
- [ ] Cost/ledger reconciliation reaches zero unexplained drift.

**Dependencies:** P35-04.

**Files likely touched:**

- entitlement/quota service
- translation/processing/Agent boundaries
- token ledger integration
- adversarial/concurrency tests

**Estimated scope:** Split by one protected workflow per M PR.

### Task P35-06: Build purchase, restore, and entitlement UI

**Description:** Add an honest paywall and Settings surface that shows benefits,
price, status, renewal/grace state, restore, and support.

**Acceptance criteria:**

- [ ] Product/pricing comes from StoreKit, not source literals.
- [ ] Purchase, pending, cancelled, failed, activated, grace, expired, refunded,
      and restore states render explicitly.
- [ ] Restore is available without a paywall trap.
- [ ] Manage subscription, privacy, export, delete, and support links work.
- [ ] Paywall appears only at a gated hosted benefit, not at app launch.
- [ ] Status is accessible and not color-only.

**Verification:**

- [ ] Mobile state/component tests cover every declared store state.
- [ ] Named-device sandbox purchase and restore pass.
- [ ] Dynamic Type, VoiceOver, Reduce Motion, and network-failure checks pass.

**Dependencies:** P35-05.

**Files likely touched:**

- mobile purchase/entitlement module
- paywall and Settings screens
- mobile API client
- mobile tests and theme tokens

**Estimated scope:** Split state/service and UI into separate M PRs.

### Task P35-07: Run the complete sandbox billing matrix

**Description:** Qualify purchase lifecycle, webhook reconciliation, support,
and rollback before enabling a paid beta cohort.

**Acceptance criteria:**

- [ ] New purchase, renewal, upgrade, downgrade, billing retry, grace, expiry,
      refund, revoke, reinstall, and restore are tested.
- [ ] Duplicate/out-of-order server notifications are tested.
- [ ] Support can inspect bounded account/transaction state without receipts or
      content.
- [ ] Kill switch can disable new purchases while preserving entitlements.
- [ ] Refund/restore does not corrupt the usage ledger.

**Verification:**

- [ ] Named sandbox accounts/devices and build are recorded.
- [ ] Billing reconciliation report has no unexplained drift.
- [ ] Release decision is `GO`, `HOLD`, or `ROLLBACK`.

**Dependencies:** P35-06.

**Files likely touched:**

- billing evidence template/runbook
- support runbook
- osstack defects

**Estimated scope:** Named-operator matrix plus triage.

### Checkpoint GROW-C: P3.5 paid beta

- [ ] Purchase/restore/refund and notification matrices pass.
- [ ] Local-data guarantees are proven.
- [ ] No P0/P1 billing/security/privacy defect remains.
- [ ] A small paid cohort is separately approved; no automatic full rollout.

## Enterprise and hardware gates

### Task GROW-03: Prepare, but do not start, the P4 Enterprise decision

**Description:** Convert a named pilot's requirements into a gap analysis
against current P4.1 auth-bound organization capabilities.

**Acceptance criteria:**

- [ ] Named buyer/sponsor, users, deployment, identity provider, retention,
      audit, fleet, support, and SLO requirements exist.
- [ ] Gap analysis separates P4.2 OIDC/SCIM, P4.3 billing/fleet, and P4.4
      private-deployment work.
- [ ] No generic “enterprise” implementation begins without the pilot.

**Verification:**

- [ ] Product and Engineering sign `START`, `HOLD`, or `DECLINE`.
- [ ] START creates separate implementation plans rather than expanding this
      Personal document.

**Dependencies:** TFE exit and named enterprise pilot.

**Files likely touched:**

- `docs/product/` enterprise pilot brief
- osstack P4 cards

**Estimated scope:** M discovery.

### Task GROW-04: Keep P5 hardware discovery bounded

**Description:** Maintain protocol, security, user-value, and economics
questions without beginning EVT/DVT implementation.

**Acceptance criteria:**

- [ ] P5.1–P5.5 remain TRIAGE unless all hardware authorization gates pass.
- [ ] No manufacturing, firmware, or hardware purchase is implied by a mobile
      device simulation.
- [ ] Discovery records capture-frequency evidence and unit-economics
      assumptions.

**Verification:**

- [ ] Quarterly owner review records `CONTINUE DISCOVERY`, `START`, or `STOP`.
- [ ] START requires a new approved hardware plan and budget.

**Dependencies:** Software retention evidence.

**Files likely touched:**

- P5 discovery brief
- osstack P5 cards

**Estimated scope:** S recurring review.

## Rollout rules

### P3.4

1. Ship behind a default-off flag.
2. Enable for the owner and internal cohort.
3. Enable for at most 25 external testers for two weeks.
4. Advance only if privacy, deletion, quality, and repeat-use thresholds pass.
5. Remove the flag within two weeks of full rollout or stop the feature.

### P3.5

1. Sandbox only.
2. Internal purchase cohort.
3. Separately approved small paid beta.
4. Hold before broad availability and reconcile every transaction.
5. Disable new purchases immediately on billing integrity drift.

## Rollback triggers

- learning data appears without opt-in;
- another user's phrase or review appears;
- deleted learning data is resurrected;
- subscription state hides/destroys local data;
- entitlement or quota can be forged or double-spent;
- billing reconciliation has unexplained drift;
- receipt/token/content appears in logs;
- the feature reduces core retention or reliability beyond agreed thresholds.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Roadmap momentum substitutes for evidence | High | GROW-A authorization gate |
| Generic memory silently becomes learning data | High | Separate opt-in schema and provenance |
| Spaced review becomes an opaque LLM feature | Medium | Deterministic scheduler and fake-clock tests |
| Paywall blocks user-owned local data | Critical | Entitlement matrix and offline guarantees |
| Store/webhook ordering corrupts access | Critical | Verified state, idempotency, reconciliation |
| Enterprise/hardware distract from Personal retention | High | Separate named-pilot and funding gates |
| Analytics become content surveillance | Critical | Strict schema, consent, redaction, aggregate only |

## Exit criteria

The GROW program is complete when one of these evidence-backed outcomes is
recorded:

- P3.4 improves repeat multilingual use and passes privacy/lifecycle gates;
- P3.5 completes a reconciled paid-beta matrix without harming local data;
- one or both initiatives are held/stopped because thresholds were not met;
- Enterprise work starts only from a named pilot and separate approved plan;
- hardware remains explicitly deferred or receives a separately funded plan.

Completion is a product decision, not the number of roadmap items implemented.

# VOXAGENT Phase 3–5 execution roadmap

- Status: Approved for owner assignment; execution is dependency-gated
- Date: 2026-07-17
- Source: Personal/Enterprise master brief, roadmap phases 3–5
- Planning owners: Product and Engineering leads

This roadmap converts the master brief's outcome list into ordered milestones.
An owner label names the accountable function until a person is assigned.
Milestones may be staffed in parallel only after their listed dependencies are
green.

## Scope

Phase 3 proves multilingual Personal value, Phase 4 turns the shared core into
a defensible private Enterprise product, and Phase 5 productizes trusted
capture hardware. The shared contracts, local-first engine, sherpa ASR,
authenticated admin surface, durable retention, audit identities, platform
keyring, and canonical desktop shells are the starting foundation.

## Dependency order

```text
P3.1 streaming speech contract
  -> P3.2 translation pipeline
     -> P3.3 face-to-face + remote QR
        -> P3.4 learning memory
           -> P3.5 Personal entitlement/paywall

Phase 4 foundation already landed
  -> P4.1 auth-bound org mainline
     -> P4.2 enterprise identity + policy migration
        -> P4.3 billing/device fleet
           -> P4.4 signed private-deployment installer

P4.3 device identity/fleet + Mobile hardware evidence
  -> P5.1 protocol/SDK
     -> P5.2 secure EVT prototype
        -> P5.3 DVT/manufacturing gate
           -> P5.4 room-device pilot
           -> P5.5 personal-recorder pilot
```

## Phase 3: Translation and Personal growth

| ID | Owner | Deliverable | Dependencies | Acceptance evidence |
| --- | --- | --- | --- | --- |
| P3.1 | Speech/Engine | Versioned streaming speech events: partial/final transcript, language, speaker, monotonic timestamp, cancellation and reconnect semantics. | Current sherpa VAD/segmented ASR. | Contract tests; latency/error benchmark on a declared multilingual corpus; long-audio loss test. |
| P3.2 | Speech/ML | Realtime translation pipeline with explicit source/target language, confidence, glossary, and source-segment citations. | P3.1. | Chinese/Japanese/English quality report, p50/p95 latency, offline/failure behavior, privacy review. |
| P3.3 | Mobile/Web | Face-to-face two-pane mode and expiring remote QR conversation session. | P3.2; authenticated session capability. | iOS/Android real-device matrix, QR expiry/replay tests, background/network recovery evidence. |
| P3.4 | Memory/Product | Opt-in language-learning memory: corrections, saved phrases, spaced review, export/delete. | P3.2; retention/deletion coverage. | Consent UX, correction provenance, deletion test, no cross-user data in recommendations. |
| P3.5 | Growth/Billing | Personal plans, entitlements, quota display, purchase/restore/cancel flows. | P3.3 and P3.4 value metrics; token ledger reconciliation. | Sandbox-store purchase matrix, webhook/idempotency tests, refund/restore evidence, support runbook. |

Phase 3 exit requires a signed multilingual quality/latency baseline, two
physical-device passes per supported OS family, a privacy/deletion review, and
evidence that subscription failures never destroy local user data.

Implementation checkpoint (2026-07-18): P3.1 and P3.2 are shipped. P3.2's
versioned cited contract, strict provider path, privacy/failure review, synthetic
six-direction corpus, and 12/12 quality/latency report are linked from
`docs/realtime-translation-contract.md`. P3.3 is the next dependency-unblocked
milestone; its physical-device and QR evidence remains pending.

## Phase 4: Enterprise hardening

The first foundation slice is complete in code: authenticated admin RBAC,
actor-bearing audit writes, persistent retention plus sweeper, keyring-backed
desktop secrets, users/roles UI, CI surface coverage, and one canonical Windows
Tauri mainline. The following milestones turn those primitives into a
deployable organization product.

| ID | Owner | Deliverable | Dependencies | Acceptance evidence |
| --- | --- | --- | --- | --- |
| P4.1 | Engine/Security | Implement the org-collab ADR: AppContext-owned `/v1/org/*`, principal-derived tenancy, no trusted body requester IDs. | Current RBAC/audit foundation. | Cross-org/role adversarial suite, Personal-off regression, actor audit records. |
| P4.2 | Identity/Data | SSO OIDC first, then SCIM; centralized org schema migration and pilot import/rollback. | P4.1. | Metadata/key rotation tests, deprovision-within-SLO test, dry-run/backup/rollback evidence. |
| P4.3 | Billing/Devices | Reconciled token billing and device-fleet inventory, enrollment, revocation, firmware policy, and scoped MCP actions. | P4.1; stable device identity contract. | Idempotent ledger tests, revoked-device denial, fleet audit/export, abuse/rate-limit review. |
| P4.4 | Release/SRE | Signed private-deployment installer with secret-manager integration, backup/restore, upgrade/rollback, diagnostics and audit export. | P4.2 and P4.3. | Clean-host install matrix, signed artifacts/SBOM, restore drill, upgrade/rollback drill, operator runbook. |

Phase 4 exit requires one private single-team pilot to meet agreed availability,
permission-leak, retention/deletion, deprovisioning, backup/restore, and rollback
SLOs. Wider multi-team or hosted deployment remains gated on that evidence.

## Phase 5: Hardware productization

| ID | Owner | Deliverable | Dependencies | Acceptance evidence |
| --- | --- | --- | --- | --- |
| P5.1 | Hardware/Platform | Versioned device protocol and SDK: identity, secure pairing, capture chunks, retries, clock sync, battery/firmware telemetry, signed updates. | P4.3 device identity/fleet. | Protocol conformance suite, fuzz/replay tests, compatibility matrix, threat model. |
| P5.2 | Hardware/Security | EVT recorder prototype with physical trust indicator, encrypted storage/transport, offline queue and recoverable update path. | P5.1. | Security review, capture-loss benchmark, battery/thermal test, interrupted-update recovery. |
| P5.3 | Hardware/Ops | DVT design freeze and manufacturing partner gate: test fixture, calibration, provisioning, traceability, yield and RMA plan. | P5.2 exit metrics. | Pilot lot report, signed provisioning audit, yield threshold, supply/RMA risk review. |
| P5.4 | Enterprise Product | Room-device pilot with consent signal, shared identity, fleet policy, retention and admin audit. | P5.3; P4.4 private deployment. | Two-room pilot, consent/usability review, fleet/retention drill, support evidence. |
| P5.5 | Personal Product | Personal recorder pilot with phone handoff, local/offline capture, export/delete and subscription entitlement. | P5.3; P3.5 entitlement. | Named-user pilot, sync-loss/recovery, privacy/deletion test, support/return criteria. |

Phase 5 exit is a product gate, not a prototype demo: protocol compatibility,
security, capture reliability, battery/thermal, manufacturing yield,
provisioning traceability, update recovery, privacy, support, and unit economics
must all have named thresholds and signed evidence.

## Compatibility

- Every phase uses one shared Personal/Enterprise core and versioned contracts.
- New streaming, org, billing, and device contracts are additive for one
  compatibility window and publish a deprecation date before removal.
- Personal local data remains usable when cloud, subscription, organization,
  or hardware services are unavailable.
- Hardware protocol versions negotiate capability; server updates cannot
  strand a supported firmware cohort without a rollback path.

## Migration

Each milestone owns schema/config migration, dry-run where data is affected,
backup, rollback, and upgrade evidence. Phase 3 migrates opt-in learning and
entitlement state; Phase 4 follows the org-collab ADR and private-deployment
upgrade path; Phase 5 provisions device identity without copying human secrets
into firmware. No milestone may use a destructive one-way migration as its
first production rollout.

## Security

Threat modeling is required at P3.3 (remote QR), P3.5 (billing), P4.1
(tenancy), P4.2 (SSO/SCIM), P4.3 (device fleet), and P5.1/P5.2 (protocol and
physical device). Pairing codes are short-lived and replay-protected; actor,
tenant, device, billing, retention, and export actions are auditable; secrets
stay in platform/deployment secret stores; private audio/transcripts are never
release-test attachments.

## Exit criteria

- Every row has a named individual owner, target release, measurable threshold,
  linked test/evidence artifact, rollback owner, and support handoff before
  entering implementation.
- A phase closes only when all of its explicit exit evidence is attached and
  Product, Engineering, Security/Privacy, and Release owners sign it.
- Hardware-only and platform-only checks remain `PENDING`, never inferred from
  unit tests or source inspection.
- Scope changes update the master brief or a superseding ADR; they do not enter
  silently through implementation.

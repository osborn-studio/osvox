# Vox Agent Relaunch Program — Execution Index

- Status: Proposed for owner review
- Date: 2026-07-26
- Repository baseline: `main` at `3f2e3a9`
- Product boundary: Vox Agent, with legacy `VoxLog` names retained only where
  required for compatibility
- Planning rule: a checked box means implementation and its stated evidence are
  complete; a merged plan or passing simulator test does not satisfy a
  physical-device gate

## Outcome

Restart Vox Agent as a product program instead of a collection of partially
connected surfaces:

1. stabilize and personally qualify Vox Agent 4.1 on macOS;
2. ship a narrow, real iPhone companion to internal TestFlight testers;
3. add the hosted, identity, privacy, and operations controls required for an
   external TestFlight pilot;
4. build retention-driving Personal features only after the beta produces
   evidence, while keeping Enterprise and hardware work dependency-gated.

The intended product shape is:

```text
iPhone: capture + live multilingual conversation + approval remote
                              │
                              ▼
Mac: Mission Control + Agent execution + durable private memory
                              │
                              ▼
Optional hosted control plane: identity + sync + external conversation ingress
```

The iPhone app is not a complete port of the Mac cockpit. The Mac remains the
operations-grade control plane; mobile owns fast capture, conversation,
notification, review, and approval moments.

## Execution documents

| Order | Program | Document | Exit |
| --- | --- | --- | --- |
| 1 | Vox Agent 4.1 Relaunch | [2026-07-26-vox-agent-4.1-relaunch-plan.md](2026-07-26-vox-agent-4.1-relaunch-plan.md) | Owner can use the current Mac product for five working days; CI and release candidate are green |
| 2 | Internal iOS TestFlight | [2026-07-26-ios-internal-testflight-plan.md](2026-07-26-ios-internal-testflight-plan.md) | Named internal testers complete real capture, memory, conversation, reconnect, and approval flows |
| 3 | External TestFlight Pilot | [2026-07-26-external-testflight-pilot-plan.md](2026-07-26-external-testflight-pilot-plan.md) | A reviewed build rolls out to 25, then at most 100 external testers with production safeguards |
| 4 | Post-validation Growth | [2026-07-26-post-validation-growth-plan.md](2026-07-26-post-validation-growth-plan.md) | Retention evidence authorizes P3.4/P3.5; Enterprise and hardware remain behind explicit gates |

## Dependency graph

```text
R41: CI + Mac migration + owner dogfood
  │
  ├── proves current Vox Agent value and protects legacy VoxLog data
  │
  ▼
TFI: internal TestFlight companion
  ├── production-shaped mobile config
  ├── authenticated private connectivity
  ├── capture → process → memory
  ├── P3.3E live drafts + final convergence
  └── named-device evidence
  │
  ▼
TFE: external TestFlight
  ├── hosted topology
  ├── public ingress allowlist
  ├── account/workspace isolation
  ├── privacy/deletion/abuse controls
  └── staged rollout + rollback
  │
  ▼
GROW: retention-gated roadmap
  ├── P3.4 opt-in language learning
  ├── P3.5 entitlements and billing
  ├── P4 Enterprise decision gate
  └── P5 hardware remains discovery-only
```

The four programs are sequential at their exit gates. Documentation, legal
copy, device recruitment, and Apple account preparation may run early, but no
later program may claim release readiness before the preceding exit evidence
is signed.

## Program-level success measures

These are initial thresholds for owner review, not historical baselines.

| Measure | Internal target | External pilot target |
| --- | --- | --- |
| Crash-free sessions | At least 99% | At least 99.5% |
| Capture upload success | At least 95% on supported networks | At least 97% |
| Capture-to-memory completion | At least 90% | At least 95% |
| Conversation reconnect success | 100% in the declared device matrix | At least 98% |
| Unauthorized cross-user access | 0 | 0 |
| Data deletion verification | 100% of test cases | 100% of test cases |
| Weekly active testers | At least 5 named testers | At least 30% of enrolled testers |
| Four-week retained testers | Observe only | Target at least 20% before P3.5 |

No raw audio, transcript text, conversation capability, API token, or private
memory content may be included in analytics or release evidence.

## Suggested osstack structure

The following cards are proposed; this document does not mutate the board.

| Epic | Child ID prefix | Initial state |
| --- | --- | --- |
| `[vox-agents][R41] Relaunch Vox Agent 4.1` | `R41-*` | TODO |
| `[vox-agents][TFI] Internal iOS TestFlight` | `TFI-*` | BLOCKED until R41 exit and Apple access |
| `[vox-agents][TFE] External TestFlight pilot` | `TFE-*` | BLOCKED until TFI device evidence |
| `[vox-agents][GROW] Retention-gated Personal growth` | `GROW-*`, `P34-*`, `P35-*` | TRIAGE until external evidence |

Before importing these cards:

1. mark P3.2 implementation as done;
2. split WIN-2, WIN-3, WIN-4, and WIN-5 into implementation versus
   physical-qualification cards;
3. add P3.3E explicitly instead of treating its merged plan as implementation;
4. keep `REL-IOS` as the signed physical release decision, with `TFI-*` as its
   implementation dependencies;
5. leave P5 hardware cards in TRIAGE.

## Universal task rules

Every task in the four documents must:

- start from the latest `main` on a `codex/*` branch;
- add a failing test or evidence check before changing behavior;
- keep Personal local data usable when hosted services or subscriptions fail;
- use shared versioned contracts before changing wire behavior;
- keep credentials in Keychain, SecureStore, Credential Manager, or a
  deployment secret store;
- preserve exact, inline permission scope and actor-bearing audit records;
- avoid raw audio or transcript bodies in logs, metrics, audit, crash reports,
  and release artifacts;
- end with a focused verification command and explicit evidence path;
- ship through a PR small enough for one focused review;
- leave physical-device rows `PENDING` until a named operator tests the exact
  release build.

## Global stop conditions

Stop rollout and return to the last green checkpoint if any of these occur:

- data loss or corruption in legacy VoxLog migration;
- a secret, capability, transcript, or raw audio sample appears in logs;
- cross-user or cross-workspace access succeeds;
- crash rate doubles relative to the preceding rollout stage;
- p95 API latency grows by more than 50%;
- a high or critical dependency advisory has a reachable production path;
- capture or conversation falsely reports success while using mock data;
- rollback cannot restore the previous working client and data state.

## Owner decisions required

These decisions may be recorded before implementation begins:

- Apple Developer Team and App Store Connect owner;
- final iOS bundle identifier and whether `com.voxagent.companion` is available;
- internal connectivity: recommended private VPN/Tailscale origin versus
  trusted-LAN-only development;
- hosted provider and region for the external pilot;
- support email, privacy-policy domain, and incident owner;
- named iPhone/iPad models and OS versions for qualification;
- whether commercial macOS Developer ID signing is included in 4.1 or a
  subsequent 4.1.x release.

## Program completion

The relaunch program is complete only when:

- all four documents have an owner-reviewed disposition;
- completed tasks link to tests, builds, evidence, and PRs;
- release decisions distinguish `GO`, `HOLD`, and `ROLLBACK`;
- the owner has a repeatable local Mac workflow;
- internal and external TestFlight cohorts have measurable, privacy-safe usage;
- P3.4/P3.5 are started from observed user behavior, not roadmap momentum.

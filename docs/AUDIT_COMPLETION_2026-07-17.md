# Vox Agent audit backlog completion

- Date: 2026-07-17
- Upgrade review: 2026-07-18 (`codex/vox-agent-upgrade`)
- Audited baseline: `ff21885`
- Delivery branch: `codex/complete-audit-backlog`
- Scope authority: `docs/IMPLEMENTATION_PLAN_2026-07-17.md`
- Status: code and decision deliverables complete; physical-device evidence
  remains explicitly pending where hardware is required

This report records verification against the current delivery branch. It does
not treat old audit prose as evidence, and it does not convert source inspection
or a simulator/build result into a physical-device pass.

## Original backlog reconciliation

| Finding | Status | Delivered evidence |
| --- | --- | --- |
| Users & Roles plus unauthenticated control plane | DONE | Persistent users, roles, hashed credentials, bearer authentication, stable 401/403 behavior, actor-bearing audit writes, Admin CRUD UI, proxy credential forwarding, and fail-closed legacy task/memory/integration/WebSocket routes. See `engine/auth.py`, `engine/api/admin.py`, `tests/test_engine_admin_auth.py`, `tests/test_engine_control_plane_auth.py`, and Web/API tests. |
| Retention policy was memory-only; no deletion existed | DONE | Persistent overrides/status, transactional dry-run/execute sweeper, audio/transcript/memory/audit cleanup, scheduled lifecycle, trigger/status API, and actor audit. See `engine/policy_store.py`, `engine/retention.py`, and `tests/test_engine_retention_sweeper.py`. |
| Web retention editor absent; booleans accepted as integers | DONE | Authenticated editor with validation, confirmation, saving/error states; server and contract validators reject booleans and invalid ranges. |
| sherpa VAD missing; long recordings unreliable | DONE | Server-side Silero VAD, 16 kHz resampling/windowing, padded/merged bounded segments, timestamp preservation, model download, and lossless fallbacks. See `engine/vad.py`, `engine/asr_sherpa.py`, and `tests/test_engine_vad.py`. |
| Active `core/audio.py` imports and four Python entry points | DONE | Audio moved to `runtime/audio.py`; active imports migrated; frozen `core/`, old root CLI/spec and V1-only tests removed; wheel exposes only `vox-engine`. `tests/test_v1_convergence.py` protects the boundary. |
| Mobile real-device verification preparation | DONE; HARDWARE PENDING | Bundle-time `EXPO_PUBLIC_VOX_ENGINE_URL`, loopback rejection for physical targets, automated preflight, runbook, and evidence template cover connectivity, mic/upload, sherpa processing, backgrounding, failure recovery, pairing and MCP. Native rows remain `PENDING` until a named operator attaches physical-device evidence. |
| Delete `gilosbornhello/voxlog-v3` only with `delete_repo` scope | VERIFIED ABSENT | Auth has `delete_repo`; both GitHub GraphQL and REST return repository-not-found. Account listing shows `voxlog-sync` and `voxlog`, not `voxlog-v3`. No deletion call was needed and `voxlog-sync` was not touched. |
| `server.py` god module and mutable singleton/rebind hack | DONE | App-owned `AppContext`, application factory, context-bound route/service modules, independently isolated app tests; `engine/server.py` is 145 lines and contains no `rebind_store`. |
| Six managers created schema in constructors | DONE | DDL moved into versioned store migrations; manager constructors no longer own schema. Upgrade and schema-ownership tests are in the full Python suite. |
| Retry used wall time and was not on the production path | DONE | Injected clock/sleep with exact deterministic backoff tests; scheduler startup uses shared retry with cancellation and non-retryable semantics. |
| Swift 6 concurrency warnings | DONE | Timer/main-actor and continuation capture fixes landed; clean Swift debug/release builds and 220 tests pass with warnings treated as errors. |
| Secrets remained in plaintext `.env` despite Keychain code | DONE | macOS Keychain and Tauri stronghold/keyring migration are wired, allowlisted, failure-safe, and tested; doctor/install flow detects/migrates legacy plaintext. Fixed development tokens found during final review were replaced with per-run cryptographic tokens. |
| CI omitted product surfaces | DONE | CI covers Python/voice/org/security, contracts, API, Web, Mobile, Rust/Windows, and Swift gates, with external Claude E2E explicitly opt-in. |
| Windows had two Tauri candidates and hard-coded developer data | DONE; HARDWARE PENDING | `apps/desktop-tauri` is canonical; duplicate `app/frontend` was removed; workspaces/docs/builds point to one shell; fixed path/token/config problems are removed; Rust tests and release `.app`/DMG build pass. Physical Windows installer, audio, global input, tray and autostart remain pending under the Windows ADR's hardware evidence gate. |
| org-collab design package had no mainline decision | DONE; PILOT PENDING | Accepted ADR selects one shared mainline with Personal default. AppContext-owned `/v1/org/*`, authenticated-principal tenancy, centralized recoverable migration, and adversarial isolation have landed. The named signed private-team pilot remains an external evidence gate. |
| Master brief Phase 3–5 was an unowned outcome list | DONE | Execution roadmap orders translation, Enterprise and hardware milestones with accountable owner functions, dependencies, acceptance evidence, migration/security rules and exit criteria. It is planning authority, not a false claim that future hardware/manufacturing work has shipped. |

## Additional release-review fixes

The final Phase 0 smoke uncovered three latent failures and one credential
problem outside the original table; all were fixed before sign-off:

- `client.py`, `dev_phase0.sh`, and `smoke_phase0.sh` no longer embed predictable
  development bearer tokens. Scripts generate a cryptographically random token
  per run and never print it.
- AI Mate Memory export now returns the contract-required `bytes_written`.
- Digest uniqueness indexes are type-specific partial indexes, so unrelated
  empty fields cannot block a second session or project digest. Existing stores
  are upgraded idempotently, and upserts use deterministic IDs.
- Polishing with a cloud provider and no configured key now skips cleanly
  instead of attempting an invalid empty `Bearer` header.
- The merge review upgraded Fastify to 5.10.0, resolved `fast-uri` to 3.1.3,
  and upgraded Web/Mobile Vitest to 4.1.10. Production audit is clean, no
  High/Critical JavaScript advisories remain, and CI now enforces that threshold.
- The Vox Agent upgrade replaced the legacy bubble/floating-bar presentation
  with an agent timeline, inline scoped permission audit, operations inspector,
  and a real global voice HUD governed by `DESIGN.md`.
- Organization APIs now derive tenant/user/role from authenticated principals;
  recoverable pilot migration and cross-tenant adversarial tests have landed.
- Enterprise legacy control-plane routes now require an administrator, the
  engine event WebSocket fails closed during handshake, `/health` remains a
  deliberately public liveness endpoint, and permission/speech audit actors are
  derived from verified principals rather than request bodies.
- Streaming speech memory is bounded across streams as well as within each
  replay window; terminal/idle streams and evicted segment state are reclaimed.
- The accepted instruction-authority ADR preserves `AGENTS.md` as a small
  bootstrap into detailed `CLAUDE.md` context and the mandatory `DESIGN.md`
  contract. osstack's opposite-only mirror rule is documented as a tool
  limitation rather than used to overwrite user-owned instructions.
- CI now runs checksum-pinned cargo-audit 0.22.2 against a pinned, maximum
  14-day-old RustSec database. Six discovered vulnerabilities were remediated by
  lockfile upgrades; the baseline has zero vulnerabilities and zero exceptions.
- osstack CLI and daemon are aligned on 0.11.1 with the full 281-card board and
  global Neat command verified. Starlette TestClient now uses the official
  `httpx2` dependency, `tsx` is upgraded to its Node 26 `registerHooks()` path,
  and CI treats Python deprecations and Swift warnings as errors.
- The macOS coordinator now waits for a real engine health response instead of
  assuming a 1.5-second startup, covering cold starts of downloaded PyInstaller
  bundles. Official GitHub Actions are on their Node 24 runtime generations.
- P3.2 now ships a strict cited realtime translation contract and authenticated
  engine/gateway/mobile path. Source text is resolved only from retained final
  speech segments, remote processing requires explicit consent, audit/failure
  records omit content, and macOS bridges the selected Keychain provider to its
  child engine. The six-direction Chinese/Japanese/English synthetic benchmark
  passed 12/12 with 1.0 required-term recall and glossary pass rate, p50 2056ms
  and p95 2241ms. The coordinator also continuously drains bounded, redacted
  engine stderr so startup failures cannot deadlock or expose credentials.

## Remaining work and technical debt

This is the prioritized backlog that remains after the original audit closure.
Future product milestones are separated from defects so that an accepted roadmap
is not mistaken for shipped product behavior.

| Priority | Class | Remaining work | Exit evidence |
| --- | --- | --- | --- |
| P0 — platform release | Physical-device qualification | iOS, Android, and Windows evidence remains `PENDING`; simulator, macOS, and build results cannot substitute for target hardware. | Attach the named-device/run/operator artifacts required by the Mobile runbook and Windows ADR, including failure recovery and upgrade/rollback. Owners: Mobile/Desktop/Release. |
| P1 — external pilot | Org collaboration qualification | Production identity, migration, and isolation foundations are shipped; no named private-team operator has signed the install/capture/query/retention/rollback runbook. | Complete ORG-4 with a named team, signed build, attached audit/migration/rollback evidence, and Product/Security/Engine sign-off. Owner: Platform/Enterprise plus pilot owner. |
| P3 | JavaScript advisory residuals | The root audit has one Low dev-server advisory; Mobile has ten Moderate Expo-toolchain advisories and no High/Critical findings. npm proposes an invalid cross-generation downgrade from Expo 57 to 46 rather than a compatible fix. | Track upstream patched releases and keep the enforced High threshold; do not force-downgrade the product stack. Owner: Mobile/Developer Experience. |

The following are planned product scope, not technical-debt closure: Phase 3.1
streaming speech and Phase 3.2 cited realtime translation are shipped;
face-to-face/remote QR, learning/paywall, Phase 4 SSO/SCIM/billing/device fleet,
and Phase 5 hardware protocol, SDK, manufacturing, and room/personal devices
remain roadmap work.
Their acceptance and dependency order remains in the execution roadmap.

### Neat audit trace

The repository was checked in worktree mode with the local osstack Neat runtime:

```sh
osstack neat check \
  --repo /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents \
  --format json --fail-on none
```

The 2026-07-18 worktree inventory on osstack 0.11.1 was complete with zero
skipped surfaces, zero errors, and one warning: `instruction.mirror_drift` at fingerprint
`khf_11a6bf8b8cb9cd1f4014b55615a10edb6b3be46b1b073aeedbb6c79878751c7d`.
Its remediation class is `human_decision`. The accepted decision is now recorded
in `docs/decisions/2026-07-18-agent-instruction-authority.md` and protected by
tests: `AGENTS.md` intentionally bootstraps all agents into the detailed
`CLAUDE.md`/`DESIGN.md` context. The warning remains visible because this
osstack validator only models the opposite import direction; no protected file
was rewritten to manufacture a green result.

Recommended execution order is: finish the remaining automated upgrade cards,
run the branch CI/review gate, publish the signed Mac release, and then collect
the named external pilot/physical-device evidence. Phase 3.3–5 proceeds in the
dependency order of the product roadmap rather than being mislabeled as debt.

## Verification matrix

| Gate | Result |
| --- | --- |
| Ruff, entire repository | PASS |
| Python full suite | PASS — 1,159 passed, 4 skipped with deprecations treated as errors |
| Phase 0 bootstrapped end-to-end smoke | PASS |
| TypeScript contracts build | PASS |
| API TypeScript check/tests | PASS — 63 tests |
| Web typecheck/tests/build | PASS — 17 tests and production Vite bundle |
| Mobile typecheck/tests | PASS — 8 tests |
| JavaScript advisory gates | PASS — production 0; root and Mobile have no High/Critical findings |
| Canonical Tauri rustfmt/tests | PASS — 7 tests |
| Rust advisory audit | PASS — 0 vulnerabilities, 0 exceptions; 21 upstream informational warnings visible |
| Canonical Tauri release build | PASS — native binary and self-contained Vox Agent arm64 DMG generated |
| macOS Swift build/tests | PASS — 220 tests; debug/release warnings treated as errors |
| sherpa isolated install/import | PASS — pinned 1.13.4 with explicit core package and VAD model download path |
| Wheel entry-point inspection | PASS — only `vox-engine = engine.cli:main` |
| High-confidence tracked-secret scan | PASS — no token/private-key signatures found |
| Git whitespace/diff check | PASS |

Skipped Python tests are deliberate environment gates, including opt-in external
Claude E2E. They are not silently reported as passes.

## Pending evidence that requires external hardware

These are not code blockers and are not marked complete by automation:

1. Run `docs/mobile/REAL_DEVICE_RUNBOOK.md` on identified physical iOS and
   Android devices and attach a completed evidence sheet for the exact release
   build.
2. Run the Windows ADR/parity checklist on a Windows host and attach installer,
   audio, SendInput/global hotkey, tray/autostart, upgrade and rollback evidence.

Until those artifacts exist, release dashboards must display the corresponding
platform rows as `PENDING`, not `PASS`.

## Change safety and recovery

- Frozen `core/` and duplicate `app/frontend` removals remain recoverable from
  Git history.
- `voxlog-sync` was never modified or deleted.
- The pre-existing user changes in `AGENTS.md` and the untracked source handoff
  `docs/AUDIT_HANDOFF_2026-07-17.md` were not staged, edited, or claimed as
  delivery changes.

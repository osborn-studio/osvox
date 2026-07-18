# Vox Agents audit backlog completion

- Date: 2026-07-17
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
| Users & Roles plus unauthenticated `/v1/admin/*` | DONE | Persistent users, roles, hashed credentials, bearer authentication, stable 401/403 behavior, actor-bearing audit writes, Admin CRUD UI, and proxy credential forwarding. See `engine/auth.py`, `engine/api/admin.py`, `tests/test_engine_admin_auth.py`, and Web/API tests. |
| Retention policy was memory-only; no deletion existed | DONE | Persistent overrides/status, transactional dry-run/execute sweeper, audio/transcript/memory/audit cleanup, scheduled lifecycle, trigger/status API, and actor audit. See `engine/policy_store.py`, `engine/retention.py`, and `tests/test_engine_retention_sweeper.py`. |
| Web retention editor absent; booleans accepted as integers | DONE | Authenticated editor with validation, confirmation, saving/error states; server and contract validators reject booleans and invalid ranges. |
| sherpa VAD missing; long recordings unreliable | DONE | Server-side Silero VAD, 16 kHz resampling/windowing, padded/merged bounded segments, timestamp preservation, model download, and lossless fallbacks. See `engine/vad.py`, `engine/asr_sherpa.py`, and `tests/test_engine_vad.py`. |
| Active `core/audio.py` imports and four Python entry points | DONE | Audio moved to `runtime/audio.py`; active imports migrated; frozen `core/`, old root CLI/spec and V1-only tests removed; wheel exposes only `vox-engine`. `tests/test_v1_convergence.py` protects the boundary. |
| Mobile real-device verification preparation | DONE; HARDWARE PENDING | Bundle-time `EXPO_PUBLIC_VOX_ENGINE_URL`, loopback rejection for physical targets, automated preflight, runbook, and evidence template cover connectivity, mic/upload, sherpa processing, backgrounding, failure recovery, pairing and MCP. Native rows remain `PENDING` until a named operator attaches physical-device evidence. |
| Delete `gilosbornhello/voxlog-v3` only with `delete_repo` scope | VERIFIED ABSENT | Auth has `delete_repo`; both GitHub GraphQL and REST return repository-not-found. Account listing shows `voxlog-sync` and `voxlog`, not `voxlog-v3`. No deletion call was needed and `voxlog-sync` was not touched. |
| `server.py` god module and mutable singleton/rebind hack | DONE | App-owned `AppContext`, application factory, context-bound route/service modules, independently isolated app tests; `engine/server.py` is 111 lines and contains no `rebind_store`. |
| Six managers created schema in constructors | DONE | DDL moved into versioned store migrations; manager constructors no longer own schema. Upgrade and schema-ownership tests are in the full Python suite. |
| Retry used wall time and was not on the production path | DONE | Injected clock/sleep with exact deterministic backoff tests; scheduler startup uses shared retry with cancellation and non-retryable semantics. |
| Swift 6 concurrency warnings | DONE | Timer/main-actor and continuation capture fixes landed; clean Swift build and 185 tests pass without project-owned concurrency warnings. |
| Secrets remained in plaintext `.env` despite Keychain code | DONE | macOS Keychain and Tauri stronghold/keyring migration are wired, allowlisted, failure-safe, and tested; doctor/install flow detects/migrates legacy plaintext. Fixed development tokens found during final review were replaced with per-run cryptographic tokens. |
| CI omitted product surfaces | DONE | CI covers Python/voice/org/security, contracts, API, Web, Mobile, Rust/Windows, and Swift gates, with external Claude E2E explicitly opt-in. |
| Windows had two Tauri candidates and hard-coded developer data | DONE; HARDWARE PENDING | `apps/desktop-tauri` is canonical; duplicate `app/frontend` was removed; workspaces/docs/builds point to one shell; fixed path/token/config problems are removed; Rust tests and release `.app`/DMG build pass. Physical Windows installer, audio, global input, tray and autostart remain pending under the Windows ADR's hardware evidence gate. |
| org-collab design package had no mainline decision | DONE | Accepted ADR selects one shared mainline with Personal default, an auth-bound `/v1/org/*` migration, security constraints, compatibility/rollback, and pilot exit criteria. The insecure body-identity prototype stays a test harness until those criteria pass. |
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

## Remaining work and technical debt

This is the prioritized backlog that remains after the original audit closure.
Future product milestones are separated from defects so that an accepted roadmap
is not mistaken for shipped product behavior.

| Priority | Class | Remaining work | Exit evidence |
| --- | --- | --- | --- |
| P0 — platform release | Physical-device qualification | iOS, Android, and Windows evidence remains `PENDING`; simulator, macOS, and build results cannot substitute for target hardware. | Attach the named-device/run/operator artifacts required by the Mobile runbook and Windows ADR, including failure recovery and upgrade/rollback. Owners: Mobile/Desktop/Release. |
| P1 | Org collaboration mainline | The ADR is accepted, but the production `/v1/org/*` implementation, tenant migrations, pilot, and adversarial isolation tests are not shipped. The existing prototype remains a test harness and trusts requester identity in request bodies. | Move org services into `AppContext`, derive tenant/user identity from the authenticated principal, prove cross-tenant denial and rollback, and satisfy pilot exit criteria. Owner: Platform/Enterprise. |
| P2 — human decision | Instruction source and inventory drift | Neat reports `instruction.mirror_drift` because `CLAUDE.md` is not the exact import/mirror of canonical `AGENTS.md` (fingerprint `khf_11a6bf8b8cb9cd1f4014b55615a10edb6b3be46b1b073aeedbb6c79878751c7d`). `CLAUDE.md` also contains stale module/test counts and macOS-only framing. | A maintainer must choose the canonical instruction direction, preserve the required global/project rules, and only then refresh inventory. The safe default is to leave both user-owned instruction files unchanged. Owner: Maintainers. |
| P2 | Rust dependency audit coverage | Rust formatting/tests/builds pass, but `cargo-audit` is not installed or enforced in CI. | Add a pinned Rust advisory audit gate with an explicit exception/expiry process. Owner: Desktop/CI. |
| P3 | JavaScript advisory residuals | The root audit has one Low dev-server advisory; Mobile has ten Moderate Expo-toolchain advisories and no High/Critical findings. npm proposes an invalid cross-generation downgrade from Expo 57 to 46 rather than a compatible fix. | Track upstream patched releases and keep the enforced High threshold; do not force-downgrade the product stack. Owner: Mobile/Developer Experience. |
| P3 | Upstream/tooling warnings | Python emits one third-party Starlette `TestClient` deprecation warning, and API tests emit the `tsx` `module.register()` deprecation warning. The globally installed `osstack` 0.9.0 also lacks the local Neat command used for this review. | Upgrade or configure upstream tooling without project warnings, and publish/install one osstack build that exposes Neat consistently. Owner: Developer Experience. |

The following are planned product scope, not technical-debt closure: Phase 3
real-time translation and learning/paywall, Phase 4 SSO/SCIM/billing/device fleet,
and Phase 5 hardware protocol, SDK, manufacturing, and room/personal devices.
Their acceptance and dependency order remains in the execution roadmap.

### Neat audit trace

The repository was checked in worktree mode with the local osstack Neat runtime:

```sh
node /Volumes/AIMATE_WORK/Developer/CodeX/osstack/packages/cli/dist/bin.js neat check \
  --repo /Volumes/AIMATE_WORK/Developer/CodeX/vox-agents \
  --format json --fail-on none
```

The inventory was complete with no skipped surfaces and no errors. Neat found
the single high-confidence warning above; its remediation is explicitly
`human_decision`, so this audit does not silently select an instruction source or
rewrite user-owned files. Independent read-only checks found no tracked source
`TODO`, `FIXME`, `HACK`, `XXX`, or `NotImplemented` markers, no open GitHub
issues, and a green latest `main` CI run at the audited baseline. These negative
checks narrow the backlog but do not replace the release evidence listed here.

Recommended execution order is: land and run CI for this branch, collect
physical-device evidence, implement the org-collab security boundary, then
execute Phase 3–5. The instruction-source decision and audit-tooling
improvements can proceed independently.

## Verification matrix

| Gate | Result |
| --- | --- |
| Ruff, entire repository | PASS |
| Python full suite | PASS — 1080 passed, 4 skipped; one third-party Starlette TestClient deprecation warning |
| Phase 0 bootstrapped end-to-end smoke | PASS |
| TypeScript contracts build | PASS |
| API TypeScript check/tests | PASS — 52 tests |
| Web typecheck/tests/build | PASS — 17 tests and production Vite bundle |
| Mobile typecheck/tests | PASS — 6 tests |
| JavaScript advisory gates | PASS — production 0; root and Mobile have no High/Critical findings |
| Canonical Tauri rustfmt/tests | PASS — 4 tests |
| Canonical Tauri release build | PASS — native binary, `VoxLog2.app`, and arm64 DMG generated |
| macOS Swift build/tests | PASS — 185 tests |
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

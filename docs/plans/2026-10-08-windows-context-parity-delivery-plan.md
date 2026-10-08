# Windows Context parity delivery plan

Baseline: released macOS 4.2.7, source `36212e01810714583bc522eddd6b5b6d23436b52`; base main `46c874ae0a75500221a47e09e791593d75ca994e`. Windows mainline is exclusively `apps/desktop-tauri` (accepted ADR 2026-07-17). This plan records a new Windows scope; the preceding coordinator stop boundary applied to completed macOS publication, not a claim that Windows was delivered. Existing automation/instructions and the user task catalog are untouched.

## Verified checkpoint and release boundary

macOS 4.2.7 is publicly released and installed on the owner's MacBook Pro. Windows shell/package/Cargo/Tauri versions require reconciliation (Tauri and npm currently 4.1.0). Existing Windows CI runs Rust fmt/tests and a SQLite file-lock probe; it does not build/publish/install MSI or NSIS. `tauri.conf.json` bundles targets `all`, but has no engine `resources` or `externalBin` declaration. Engine supervision searches next to the desktop executable, then falls back to `vox-engine` on PATH. This is not a self-contained clean-machine installer.

The old July parity checklist describes implemented platform code, not October Context parity. Search of current Tauri sources finds no `/v1/input-backups`, `/v1/context-projects`, private-inbox or weekly-review client corresponding to the Swift Context consumer. Never count generic private capture mode, project digest or Git sync as the new Context features.

No qualified Windows device has been identified in this chat. Current build host is Darwin. Windows hardware, installers, Authenticode, WASAPI and upgrade/uninstall are **NOT_RUN**. No new runner/VM/device/account is provisioned. No Windows or paid CI is launched. Shared Actions budget constraints remain in effect; a new run requires a fresh posted-usage and in-flight/lag reservation reconciliation, not just subtraction from the $200 cap.

Published macOS tag/assets are immutable. Adding functionality changes source: a truthful dual-platform release will normally need a new tag (proposed 4.2.8) and macOS rebuild. An actual Windows binary from exact existing 4.2.7 can only be added after qualifying that immutable source; it cannot honestly claim missing Context functions. Version choice remains an owner decision before publication; do not retag 4.2.7 or label a new-source build as its existing source.

## Feature equivalence matrix

`CODE` means inspected implementation exists, never device acceptance. `MISSING` means no equivalent Context integration identified. Every row needs synthetic contract evidence plus named-device evidence before full equivalence.

| ID | macOS behavior / evidence source | Windows equivalent and current state | Acceptance evidence |
|---|---|---|---|
| W01 | Default Open Context Flow; five optional agents, ChatWindowView | MISSING: explicit group vs agent selection and stored migration | fresh install defaults; restart selection; no old data deletion |
| W02 | Group input records Context; no Agent execution, ChatWindowView | MISSING: separate record vs execute commands | group submit never calls agent; agent submit never posts team backup |
| W03 | Credential-scoped backup queue, InputBackupClient | MISSING: durable owner/endpoint/token scope; atomic local queue | offline submit/restart/retry; account A/B isolation; corrupt-store refusal |
| W04 | Receipt refresh with pending/sending/delivered/unknown/conflict | MISSING: authenticated receipt readback | accepted != delivered; unknown never automatically reposted; stable ID/digest |
| W05 | Project list and frozen attribution before input | MISSING: current authenticated Context project API | switch/draft freeze; deleted/stale project; slow load; reject cross-account response |
| W06 | Read-only local repository check | MISSING: shell-free Git path/worktree inspection | Windows spaces/UNC/errors; no git mutation; confirmation before binding |
| W07 | Private Context inbox and request outcomes | MISSING: typed client + right-sidebar UI | idempotency, unknown write recovery, response scope/revision guard |
| W08 | Own sources / weekly draft, InputBackupClient | MISSING: same owner-scoped API and draft states | source exclusion, revision stale, draft restart recovery, no team-wide accidental read |
| W09 | Retained original review, encrypted pending records | MISSING: authenticated local archive keyed to account/project | bounded paging, integrity failure, no silent delete; encryption/DPAPI key isolation |
| W10 | Right sidebar tools clear volatile plaintext on collapse/background | MISSING: implement matching lifecycle/security, not visual clone | collapse/blur/logout/switch clear snapshots; disclosure for unsaved input |
| W11 | Setup and permission hints | CODE: Tauri settings/setup | clean install without Python/Node; privacy permission denied/recovery |
| W12 | Mic capture and cancellation | CODE: cpal/WASAPI + WebView fallback | real device; mono16k WAV; cancel/stop/switch/exit; no stale transcript |
| W13 | Global hold/toggle hotkey and Escape | CODE: Rust shortcut lifecycle | physical keyboard release; competing shortcut; elevated target; cancelled capture |
| W14 | Floating voice HUD / target naming | CODE: hidden nonfocusable Tauri HUD | multi-monitor/DPI; foreground focus preserved; native levels; reduce motion |
| W15 | Tray, login startup, notifications | CODE: native plugins and commands | installed app lifecycle; disabled startup; permission denial; uninstall cleanup |
| W16 | Text injection and clipboard fallback | CODE: SendInput/UIPI-aware output | Notepad/browser/VS Code/elevated app; original clipboard/undo behavior |
| W17 | ASR providers / local inference | CODE: runtime discovery and fail-closed provider qualification | package readiness != inference; actual fixed audio; transcript digest-only report |
| W18 | External model lifecycle / offline import | PARTIAL: provider install/discovery, no proven macOS catalog/cache parity | hash-pinned download/import, interruption/resume, reuse across upgrade, corrupt cache refusal |
| W19 | LLM / translation / fallback settings | CODE for several routes; full provider set not qualified | deterministic sample corpus; explicit model failures; no silent unsupported provider |
| W20 | Credential storage | CODE: keyring/Credential Manager and migration | real Windows credential store, failed writes preserve originals, exports/logs omit secrets |
| W21 | History/vocabulary/modes/portable exports | CODE: contracts and Rust archive flow | Windows paths, restart, stable IDs/local-wins, export/import bounds, no raw logs |
| W22 | Engine supervision | CODE runtime resolver; bundle delivery MISSING | clean-machine packaged engine launch; loopback health; crash/exit cleanup; no PATH dependency |
| W23 | Install / uninstall / upgrade / rollback | PARTIAL Tauri bundle config; no tested installer | fresh MSI/NSIS, same-user upgrade, data/model preservation, rollback, retained-data uninstall policy |
| W24 | Signed distributable | MISSING qualified Windows artifact/signing evidence | trusted Authenticode publisher and timestamp on EXE/installer; SHA256 manifest; SmartScreen recorded |
| W25 | Keyboard/screen-reader behavior | CODE generic controls; actual acceptance NOT_RUN | focus order, status names/errors; Windows Narrator; real VoiceOver remains deferred on macOS |
| W26 | Public dual-platform release | MISSING Windows asset | tag/source/provenance binding; no weights/secrets; asset size/digest; installed artifact == published |

Minimum newly missing Context work is W01–W10. Packaging/ASR/update rows have independent delivery gaps even if native code exists. This is a 26-row acceptance inventory, not a percentage-complete claim.

## Design and implementation batches

A. Source/contract preparation: preserve unrelated work, bind exact released Swift consumer and cloud schemas, capture portable protocol fixture versions. Add fail-closed Windows release preflight. No source-count heuristics qualify functionality.

B. Context core: introduce an owned Rust Context client/service with OS credential access. The WebView receives typed summaries rather than tokens. Endpoint/credential/account generation binds requests and responses. Enforce HTTPS for remote services, no auth-bearing redirects, bounds/timeouts, stable event IDs, frozen project snapshot and durable unknown-write records. Use existing cloud API; do not mount it as an unauthenticated local substitute. Tests use synthetic transport fixtures and temp data only.

C. Queue/receipts: atomic append and restart hydration, explicit pending/unknown/conflict transitions, read-only unknown-result reconciliation and local encrypted archive. Windows data/key lifetime must be defined before implementing encryption. Token refresh cannot silently transfer old queue ownership. Exercise crash windows between request/receipt/store without sending actual Feishu messages.

D. Product UI: Open Context Flow group plus optional agent entries, center conversation/composer only, right-sidebar project/private/weekly/review tools. Read DESIGN.md fully before edits; reuse semantic tokens, status text and inline failures. Group record and Agent execution are distinct capabilities. Use generation guards for asynchronous browser updates. Collapse/blur/logout clears plaintext; persisted unknown mutations survive.

E. Native bundle: build a Windows-compatible engine/helper with pinned dependencies; place it where engine_supervisor resolves it; forbid developer absolute paths/PATH requirement. Qualify ASR backend appropriate to Windows; macOS MLX binary is not portable. Maintain equivalent user outcome and honest provider availability. Model manifests/caches stay outside application payload.

F. Installer/runtime acceptance: actual Windows target, signing credential retained on that target, production-signed MSI/NSIS, disposable user profile for synthetic data. Same-user update and explicit rollback preserve model cache and user data. No update-feed claims until trusted channel/signature/anti-rollback contract is implemented.

G. Audited publication: authorized Windows Opus review only when exact model/provider can be recorded; bounded verdict and byte hashes, no silent substitution. Record all excluded device gates. After synthetic checks, physical acceptance and signing pass, publish artifacts/provenance/checksums for the selected immutable source tag. Do not overwrite macOS 4.2.7.

## Executable validation plan

Current local baseline commands (run only when related code changes justify them):

```sh
node --test apps/desktop-tauri/test/*.test.mjs
cargo fmt --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --all -- --check
cargo test --manifest-path apps/desktop-tauri/src-tauri/Cargo.toml --locked
python3 scripts/verify_windows_release_preflight.py --version 4.2.7
```

Windows-only qualification, after a named device/runner is provided and budget permits:

```powershell
py scripts/verify_windows_sqlite.py --require-windows
py scripts/verify_windows_asr.py --require-windows
# Explicit test audio consent, with a known local fixture:
py scripts/verify_windows_asr.py --require-windows --provider sherpa-sensevoice --audio SAMPLE.wav --require-ready
# From repository root, build actual installable bundle (requires prepared bundled runtime):
npm run build --workspace apps/desktop-tauri
```

Add targeted synthetic tests per B–D: cross-account late response, auth redirect, lost receipt/no duplicate POST, full queue/corrupt data, stale project, retained snapshot mismatch, blur/close plaintext removal, private unknown write recovery, weekly source ownership. Each test should assert behavior, not only source strings. Existing cockpit contract tests do not prove Windows operations.

Device evidence table must include OS/build/architecture/device/operator, source+installer hashes, publisher/timestamp, clean-install launch, mic denied/granted/cancel, hotkey/focus/injection matrix, store/restart/account isolation, offline model reuse, upgrade/uninstall/rollback outcomes and logs sanitized of content/credentials. Failed or unrun rows remain failed/unrun; a CI green badge cannot promote them.

## Immediate dependencies and next action

First deliverable: this matrix and executable source/host preflight; run locally to expose the current version/bundle/platform blockers without creating an installer or provisioning an environment. Next implementation: Context wire fixture contract and owned client, then W01–W05 functional path. Blocking external inputs are a named Windows validation target, Windows signing readiness, fresh shared CI budget reservation and release-version choice. None is bypassed by republishing a macOS ZIP as Windows or changing a version string alone.

## First implementation result

Added `scripts/verify_windows_release_preflight.py`: read-only source/host gate, explicit version mismatches and missing bundled-runtime declaration; static success never upgrades installer, Authenticode, microphone or parity status. Four behavioral refusal/claim-boundary tests passed in `scripts/test_windows_release_preflight.py`. Actual current preflight correctly exits 2 with four blockers: npm/Tauri version 4.1.0 vs 4.2.7, runtime declaration absent, host is macOS. Raw checkpoint: `build/windows-context-parity-2026-10-08/preflight.json` and `checkpoint.json`. Local `.venv/bin/ruff` unavailable; no lint pass claimed. No installer build or paid CI was started.

Read-only October Actions billing readback: posted net $140.27; organization cap $200, stop enabled. In-flight/lag reserve has not been reconciled, therefore no new CI authorization follows from the nominal headroom. November budget was not changed or qualified by this readback.

## Explicit row acceptance and responsibility gates

Developer owns synthetic contracts and implementation; release operator owns installer/source/asset binding; named Windows operator owns hardware observations; credential owner owns signing access. No role may promote an unrun row on another role's behalf.

| Rows | Dependency | Required success | Failure / refusal evidence | Gate owner |
|---|---|---|---|---|
| W01 | B then D | launch defaults to group, five optional agents, selected scope survives restart | unsupported selection and old data preserved; never destructive migration | developer + Windows operator |
| W02 | B/C/D | group yields only Context request; agent yields only Agent command | ambiguous selection cannot dispatch either; transport spies show zero wrong-channel calls | developer |
| W03 | B/C/W20 | restart recovers scoped encrypted queue with same IDs | account switch/corrupt store/full queue cannot send; old ciphertext remains | developer + Windows operator |
| W04 | C | accepted stays pending until authenticated matching delivered receipt | dropped response remains unknown; spies prove no second POST; wrong event/project refused | developer |
| W05 | B/D | project snapshot frozen before text entry and checked by response | changed/missing catalog or account denies attribution; no auto-relabel draft | developer |
| W06 | D | selected repository inspected read-only with correct worktree root | missing Git/unsafe paths/UNC errors shown inline, zero mutation commands | developer + Windows operator |
| W07 | B/C/D | own inbox writes/readbacks reconcile stable request/revision IDs | lost response preserved as unknown; stale-owner/revision cannot apply | developer |
| W08 | B/C/D | weekly draft uses only authorized own sources, restart recovery | excluded sources absent, late refresh cannot overwrite newer draft | developer |
| W09 | C/W20 | verified scoped originals paginated, selected copy rechecks identity/digest | corrupt/mismatched snapshot refuses read, source ciphertext retained | developer |
| W10 | D | collapse/blur/logout removes volatile plaintext and shows clear warning | race completion after removal cannot repopulate; durable unknown writes not deleted | developer + Windows operator |
| W11 | E/F | clean user installs and completes setup without developer tools | denied mic/no backend produce actionable inline state, no false Ready | Windows operator |
| W12 | E/F | named WASAPI device produces real transcribed fixture, stop/cancel reliable | denial/no-device/switch/exit do not leak microphone or stale text | Windows operator |
| W13 | F | hold/toggle/release and scoped Esc work with focus elsewhere | shortcut conflict surfaced; cancelled recording never submitted | Windows operator |
| W14 | F | HUD follows correct monitor/DPI, levels actual, focus preserved | no background focus theft/fake waveform; reduced-motion works | Windows operator |
| W15 | F | installed tray/startup/notification lifecycle obeys user preference | denied notifications/disabled startup/uninstall do not retain hidden process | Windows operator |
| W16 | F | correct target receives exact fixture or explicit clipboard fallback | elevated/UIPI target refused safely; no wrong-target injection, recovery intact | Windows operator |
| W17 | E/F | pinned real audio reaches supported selected provider, digest evidence | missing model/runtime/empty output refuses success; no silent provider swap | developer + Windows operator |
| W18 | E/F | second install/upgrade reuses verified external model without download | interrupted/corrupt download cannot activate; offline known cache can work | developer + Windows operator |
| W19 | E/F | same supported translation corpus/settings and explicit fallback behavior | provider/model failure disclosed; unavailable provider not offered as qualified | developer + Windows operator |
| W20 | C/F | OS credential store reloads same-owner secret after restart | keyring failure preserves source, synthetic secrets absent from files/logs/exports | credential owner + Windows operator |
| W21 | F | archive/vocabulary/modes export/import respects stable IDs/local-wins | corrupt/bounded migration fails without altering source, ephemeral content excluded | developer + Windows operator |
| W22 | E/F | bundled engine launches on clean host, authenticated loopback healthy | removed runtime/crash produces fail-closed state and child cleanup; no PATH fallback dependency | release + Windows operator |
| W23 | E/F | clean install -> update -> rollback -> uninstall with same test records/model hash | denied permissions/interrupted install preserve prior app/data; record retention explicit | release + Windows operator |
| W24 | F | installer and executable Authenticode publisher/timestamp valid | invalid signature/checksum never installed or published as signed; SmartScreen actual outcome logged | credential + release owner |
| W25 | D/F | tab order/names/status/errors accessible on Narrator; no focus trap | keyboard-only paths cannot trigger hidden dispatch; unmet audible checks remain NOT_RUN | Windows operator |
| W26 | all applicable rows + chosen version | released assets install, source/tag/provenance/digests exact | mismatched source or unfinished equivalence prevents “fully aligned” claim | release owner |

## Existing CI and environment evidence

`.github/workflows/test-engine.yml` triggers on main push or pull_request. `windows-tauri-test` uses windows-latest and Python3.12, runs `verify_windows_sqlite.py --require-windows`, Rust fmt and locked Cargo tests. `typescript-test` runs canonical Tauri frontend contract tests on Ubuntu. Neither job builds or signs a Windows installer, installs it or exercises physical WASAPI/keyboard/Narrator. `.github/workflows/release-dmg.yml` is macOS distribution, not a Windows qualification channel. No current named physical Windows host has been supplied. Read-only inspection of workflow code is not a recent green-run or device claim.

## Context foundation batch (local, not shipped)

`context_delivery.rs` is an owned in-memory submission/receipt state core: account-generation leases, frozen payload/project snapshot, same-event conflicts, capacity/UTF8 limits, reserve-as-unknown before dispatch, no repeated POST reservation and terminal-result guards. `context_wire.rs` encodes exact server fields, checks bounded receipt event/project/message identity and constrains endpoint/redirect/timeout policy. `test/fixtures/context-backup-wire-v1.json` is synthetic and validated against actual Python BackupInput. These are exported Rust modules but have no Tauri command/UI wiring, authenticated keyring session owner, actual HTTP dispatch, disk encryption or restart hydration. The network and durable adapters must enforce these prerequisites before activation; W01–W10 remain incomplete.

A first core-only Opus invocation timed out at120 seconds with no parseable raw result/modelUsage; no approval claimed. A subsequent exact complete core/wire/fixture audit is bounded and kept separately. Do not infer actual model from requested alias or treat CLI exit alone as approval. Previous macOS Sonnet verdict does not qualify this Windows source.

Local first-batch verification: all70 Rust library tests passed on macOS, including16 Context ownership/wire tests; synthetic Python test compares two fixture requests/receipts with actual BackupStore in isolated temporary SQLite and verifies cross-actor/org read denial. Cargo fmt passed. No Windows pass inferred. No network requests, actual group messages, user data or credentials were used. Final code/test byte bindings are in `build/windows-context-parity-2026-10-08/first-batch-qualification.json`. Core/wire source frozen for bounded final Opus review; no approval or push until complete actual verdict is read.

Final bounded Opus result: APPROVE **foundation scope only**, elapsed129.03s, actual/canonical `claude-opus-5-5`, provider `firstParty`. Exact3 module/fixture input hashes remain unchanged. Full raw/report/execution/input bindings are in `build/windows-context-parity-2026-10-08/final-review`; first120s timeout preserved. This approves neither a Windows release nor the unfinished HTTP/persistence/UI integration.

Mandatory next integration tasks from review: (1) verified receipt bound to frozen event/project must be the only state-mutation input; (2) readback lease must own its payload instead of an external parallel store; (3) per-owner quota and terminal retention require explicit policy, definite-rejection handling and no blind unknown404 repost; (4) define intermediate-state ordering and retryable-blocked semantics; (5) actual Python store fixture test now independently passes, retain server status inventory evidence; (6) stream response with strict16KiB limit and authenticated HTTP status before decoder; (7) disable proxies for loopback or explicitly specify a secure proxy policy. Minor clippy/error classification should be fixed in that same source change. None is activated against a real account by this batch.

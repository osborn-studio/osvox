# Vox Agent Release And Deployment

> Status: Active | Date: 2026-07-18

This document describes the current production deployment path for the SwiftUI Vox Agent macOS app.

## Current Release Target

- App: `Vox Agent.app`
- Bundle ID: `com.osborn.voxagent`
- Version: `4.1.0`
- Local install path: `/Applications/Vox Agent.app`
- Source of truth: `main` on `gilosbornhello/vox-agents`

## Preflight

Run these checks before publishing a user-facing update:

```bash
cd macos
swift test
swift build -c release
```

Expected result:

- `swift test` passes all package tests.
- `swift build -c release` creates `.build/release/VoxLog`.
- The package builds in Swift 5 language mode under the Swift 6.2 toolchain without project-owned compiler warnings.
- The release bundle contains both the SwiftUI executable and the self-contained Python engine at `Contents/Resources/bin/voxagent-engine`.

### Legacy data inventory and rollback backup

Before replacing an owner installation, produce a read-only, secret-free
inventory:

```bash
.venv/bin/python scripts/legacy_release_preflight.py inspect \
  --output build/release-preflight.json
```

The manifest contains allowlisted paths, byte counts, hashes, JSON schema
versions/item counts, and SQLite table counts. It never includes file contents,
Keychain values, credentials files, environment files, models, caches, logs, or
unrelated home directories. An allowlisted JSON file with a secret-like key is
excluded as a whole.

After reviewing the manifest, create the rollback backup outside all product
data directories:

```bash
.venv/bin/python scripts/legacy_release_preflight.py backup \
  --backup-root "$HOME/Documents/Vox Agent Backups"
```

The command snapshots SQLite through its online backup API so committed WAL
pages are present without modifying the running source database. The generated
backup directory is owner-only (`0700`) and its files are `0600`. Close VoxLog
and Vox Agent before the install itself; the backup is a rollback guard, not
permission to run old and new clients against shared data concurrently.

Prove recovery into a new empty temporary home. Never point this command at the
owner's live home:

```bash
RESTORE_HOME="$(mktemp -d)"
.venv/bin/python scripts/legacy_release_preflight.py restore-test \
  --manifest "$HOME/Documents/Vox Agent Backups/<backup-id>/manifest.json" \
  --restore-home "$RESTORE_HOME"
```

The restore test verifies every copied hash and reopens each SQLite database to
match the table counts declared by the backup manifest. Delete the temporary
restore only after inspecting the result; retain the timestamped backup through
the owner dogfood period.

## Local Mac App Deployment

The current app bundle is installed by replacing the SwiftPM release binary inside `/Applications/Vox Agent.app`, refreshing app resources, and re-signing the bundle:

```bash
cd macos
swift build -c release

cp .build/release/VoxLog "/Applications/Vox Agent.app/Contents/MacOS/VoxLog"
cp VoxLog/Resources/Info.plist "/Applications/Vox Agent.app/Contents/Info.plist"
cp VoxLog/Resources/AppIcon.icns "/Applications/Vox Agent.app/Contents/Resources/AppIcon.icns"
chmod +x "/Applications/Vox Agent.app/Contents/MacOS/VoxLog"

codesign --force --deep --sign - "/Applications/Vox Agent.app"
codesign --verify --deep --strict "/Applications/Vox Agent.app"
```

After deployment, quit and reopen Vox Agent so the running process loads the new binary.

## GitHub Deployment

Publish the verified app source to GitHub:

```bash
git status --short --branch
git push origin main
```

## In-App Updates

Vox Agent checks GitHub Releases for:

```text
https://github.com/gilosbornhello/vox-agents/releases/latest/download/voxagent-updates.json
```

The manifest points to the latest DMG release asset and includes its SHA256. In the app, users can open Settings → About → Software Update, then click:

1. Check for Updates
2. Download Update
3. Install and Restart

The updater downloads the DMG into Application Support, verifies the SHA256 when present, replaces the current app bundle, preserves local ASR components, and relaunches Vox Agent.

Because `gilosbornhello/vox-agents` is currently private, the app also falls back to the local GitHub CLI for this repository when anonymous GitHub release URLs return 404. Private-release updates therefore require:

```bash
gh auth status
```

The public URL path works without `gh` after the release assets are hosted in a public repository or public object storage.

To publish an update:

```bash
cd macos
swift test
swift build -c release

git tag v4.1.0
git push origin main --tags
```

The `Release DMG` GitHub Action builds `VoxAgent-v<version>-cloud.dmg`, generates `voxagent-updates.json`, and uploads both to the GitHub release.

The current live source revision for the sidebar-toggle release is:

```text
Use `git log -1 --oneline` after each verified push.
```

## Vox Agent 4.1.0 Relaunch Candidate

Version 4.1.0 is the owner relaunch baseline. It preserves the Mission Control
product introduced in 4.0.0, pins the Python lint tool used locally and in CI,
and clears all high/critical JavaScript dependency advisories without taking an
incompatible Expo downgrade.

The release includes the P3.3 face-to-face and expiring QR session protocol
already merged into main. It does **not** claim P3.3E live interim transcript
drafts or phone-to-session streaming audio; those remain gated behind the
internal TestFlight plan and physical-device evidence.

## Vox Agent 4.0.0 Mission Control

Version 4.0.0 makes outcome-oriented multi-Agent operation the default macOS
experience. Vox Agent opens in Mission Control with live running, queued,
awaiting-approval, and failed aggregates; canonical task and approval data; an
Agent fleet overview; and the existing Operations inspector. The conversation
timeline remains available as the Command workspace with `Command-2`, while
`Command-1` returns to Mission Control.

This is the user-facing boundary between Vox Agent and the legacy VoxLog
experience. `VoxLog` remains only as the internal Swift module, executable, and
persistence namespace required to preserve existing installations and data.

## Vox Agent 3.5.0 Canonical Agent Operations

Version 3.5.0 makes the shipping SwiftUI Cockpit and the cross-platform Tauri
Cockpit clients of the same Python Agent Engine control plane. Agent rosters,
task IDs and lifecycle state, and pending approvals now reconcile from engine
snapshots. WebSocket events trigger low-latency refresh, with periodic snapshot
reconciliation after disconnects or missed events.

The SwiftUI `tasks.json` file is now an offline compatibility cache rather than
the authority. Typed commands use `/v1/message`, render the typed response, and
retain the canonical server `task_id`. The obsolete client-to-server WebSocket
task facade was removed. The task database also persists `source_agent` so the
origin survives reconciliation.

## Vox Agent 3.4.0 Cited Realtime Translation

Version 3.4.0 adds the privacy-gated, cited translation foundation for Vox
Agent's realtime multilingual workflow. Authenticated clients submit references
to final speech segments rather than arbitrary transcript text. The engine
resolves those references inside the caller's stream, enforces explicit
source/target languages and consent, applies glossary terms, and emits typed
final or failure events with confidence and citations.

Remote translation is disabled unless the caller opts in. Provider credentials
remain in macOS Keychain and are bridged only to the bundled engine process;
they are never returned through the API or written to audit events. The release
also scopes idempotency by principal, collapses concurrent duplicates, permits
safe retry of transient failures, and drains/redacts engine stderr.

The committed multilingual benchmark covers 12 cases across six directions
between Simplified Chinese, Japanese, and English. The qualified Qwen Plus run
achieved complete required-term recall and glossary compliance with a 2,241 ms
p95. UI presentation and citation interaction are tracked separately in P3.3.

## Vox Agent 3.3.1 Startup Hardening

Version 3.3.1 supersedes 3.3.0 as the MacBook Pro test release. The native app
now waits for the bundled engine's real `/health` response before reporting the
engine as running or opening its WebSocket. This covers the longer first launch
of a freshly downloaded PyInstaller bundle. Release and verification workflows
also use the current Node 24 generations of their official GitHub Actions.

## Vox Agent 3.3.0 Upgrade

Version 3.3.0 is the first release governed by the repository's Vox Agent product contract. It is not a VoxLog recorder reskin. The user-visible upgrade includes:

- a turn-based agent timeline for user, agent, tool, approval, result, and failure events;
- inline, scoped permission cards with explicit approve/deny actions and auditable request identifiers;
- a composer voice state machine covering idle, listening, countdown, processing, final, cancelled, and error states;
- a global push-to-talk HUD plus a live operations inspector with pause, resume, cancel, and retry controls;
- principal-bound organization collaboration endpoints with centralized schema migration and adversarial tenant-isolation tests;
- a versioned streaming-speech contract with partial/final events, replay, cancellation, language and speaker metadata;
- a bundled Python engine so the DMG runs without a source checkout or separately installed backend.

The legacy `VoxLog` Swift target and executable name remain internal compatibility details. The app bundle name, display name, bundle identifier, documentation, and release assets use **Vox Agent**.

### Release qualification

Before tagging 3.3.0, run the Python, Swift, TypeScript, web/mobile, Rust, dependency-audit, contract, and packaging gates documented in CI. Mount the generated DMG, launch the app from the mounted volume, and verify the bundled engine's `/health` endpoint from an isolated temporary home.

Physical iOS, Android, and Windows qualification, commercial signing/notarization, and the private organization pilot are separate release gates tracked in osstack. They are not represented as completed by the macOS 3.3.0 release.

## DMG Release Workflow Status

`.github/workflows/release-dmg.yml` now packages the SwiftUI Vox Agent app and publishes the in-app update manifest.

## Rollback

To roll back the local app, reinstall the previous GitHub release (`v4.0.0`) or
check out that tag, rebuild, and repeat the local deployment commands:

```bash
git checkout v4.0.0
cd macos
swift build -c release
```

Then reinstall and sign `/Applications/Vox Agent.app` using the deployment commands above.

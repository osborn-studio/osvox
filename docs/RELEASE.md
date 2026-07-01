# Vox Agent Release And Deployment

> Status: Active | Date: 2026-06-01

This document describes the current production deployment path for the SwiftUI Vox Agent macOS app.

## Current Release Target

- App: `Vox Agent.app`
- Bundle ID: `com.osborn.voxagent`
- Version: `3.2.14`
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
- Existing Swift 6 migration warnings may still appear; they are tracked separately and are not release blockers for the current 3.2 app.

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

git tag v3.2.14
git push origin main --tags
```

The `Release DMG` GitHub Action builds `VoxAgent-v<version>-cloud.dmg`, generates `voxagent-updates.json`, and uploads both to the GitHub release.

The current live source revision for the sidebar-toggle release is:

```text
Use `git log -1 --oneline` after each verified push.
```

## Latest Verified Local Deployment

On 2026-06-02, the local `/Applications/Vox Agent.app` build was refreshed with:

- Global three-column header removed from the main chat window.
- Left and right sidebar toggles moved into the center chat toolbar.
- Collapsed sidebars are fully hidden instead of leaving narrow icon rails.
- Sidebars keep independent minimum widths when visible, and the center chat content uses a Codex-style fluid column: 500px max reading width with compact centered compression.
- Conversation scrolling uses a single scroll container with a compact jump-to-bottom control and Codex-style edge scrollbar behavior.
- Chat input async ASR and LLM polish write-backs are guarded by an input generation token so stale tasks cannot restore sent text after the input is cleared.
- Language switching kept in Settings instead of the chat header.
- Accessibility permission status refreshes through `PermissionManager` on app activation and polls briefly after opening System Settings so the General settings card reflects newly granted access.
- The sidebar sync entry now prefers Notion sync when enabled and falls back to Git otherwise; Git sync commits this device's pending metadata before pull/rebase so stale local `manifest.json` changes cannot trigger `Pull failed`.
- Verification: `swift test` and `swift build -c release` should be re-run for each release; the latest collapsed-sidebar composer fix was verified with focused chat layout tests plus release build before publishing.

## DMG Release Workflow Status

`.github/workflows/release-dmg.yml` now packages the SwiftUI Vox Agent app and publishes the in-app update manifest.

## Rollback

To roll back the local app, check out the previous known-good commit, rebuild, and repeat the local deployment commands:

```bash
git checkout <known-good-commit>
cd macos
swift build -c release
```

Then reinstall and sign `/Applications/Vox Agent.app` using the deployment commands above.

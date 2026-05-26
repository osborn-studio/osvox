# Vox Agent macOS Login And UI Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a real login/organization entry screen with global Chinese/English switching, then refresh the macOS app UI-flow while preserving all chat history and configuration data.

**Architecture:** Add a small UserDefaults-backed session model that only stores login mode and active org metadata. Reuse the existing `tf_language`, `HistoryStore`, `KeychainService`, AgentStore, and settings storage without changing paths or clearing values. Refactor SwiftUI surfaces incrementally with shared components and existing data stores.

**Tech Stack:** SwiftUI, AppStorage/UserDefaults, SQLite-backed `HistoryStore`, macOS Keychain via `KeychainService`, Swift Package tests.

---

### Task 1: Login And Language Foundation

**Files:**
- Create: `macos/VoxLog/UI/Common/LanguageSwitcher.swift`
- Create: `macos/VoxLog/UI/Login/LoginSession.swift`
- Create: `macos/VoxLog/UI/Login/LoginView.swift`
- Modify: `macos/VoxLog/VoxLogApp.swift`
- Test: `macos/VoxLogTests/LoginSessionTests.swift`

- [ ] Add UserDefaults-backed login session keys that do not touch history or credentials.
- [ ] Add reusable language switcher using existing `tf_language`.
- [ ] Add first-screen login view with local team continuation and setup handoff.
- [ ] Route app launch to login before chat/setup.
- [ ] Run `cd macos && swift test`.

### Task 2: Setup Wizard UI And Language Refresh

**Files:**
- Modify: `macos/VoxLog/UI/Setup/SetupWizardView.swift`
- Reuse: `macos/VoxLog/UI/Common/LanguageSwitcher.swift`

- [ ] Add language switcher to setup wizard top bar.
- [ ] Refresh copy to Vox Agent naming while preserving ASR credential save behavior.
- [ ] Keep `tf_hasCompletedSetup` unchanged.
- [ ] Run targeted Swift tests or full `swift test`.

### Task 3: Main Chat UI Flow Refresh

**Files:**
- Modify: `macos/VoxLog/UI/Chat/ChatWindowView.swift`
- Modify: `macos/VoxLog/UI/Chat/ChatSidebar.swift`
- Modify: `macos/VoxLog/UI/Chat/ChatInputBar.swift`
- Modify: `macos/VoxLog/UI/DesignSystem.swift`

- [ ] Add app-level header with org context, language switcher, engine state, and settings access.
- [ ] Reframe sidebar as Agent/Team/Project navigation without changing selected agent persistence semantics.
- [ ] Add right inspector for tasks, status, summaries, and privacy indicators.
- [ ] Localize visible strings touched in these files.
- [ ] Preserve `HistoryStore.fetchByAgent`, insert, forward, recall, and task creation behavior.

### Task 4: Settings Information Architecture Refresh

**Files:**
- Modify: `macos/VoxLog/UI/Settings/SettingsView.swift`
- Modify: settings tabs only where needed for titles and entry points.

- [ ] Add language entry to settings navigation.
- [ ] Keep all existing settings keys and Keychain-backed credentials unchanged.
- [ ] Avoid deleting history or changing database schema.

### Task 5: Verification And Publish

- [ ] Run `cd macos && swift test`.
- [ ] Run secret/history safety scan.
- [ ] Commit and push.

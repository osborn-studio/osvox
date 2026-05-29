# Notion Cloud Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mirror VoxLog V3 chat history to Notion so another Mac can pull the same conversations into its local VoxLog database.

**Architecture:** Keep `HistoryStore` as the local cache and add a Notion adapter beside the existing Git sync engine. Store the Notion token in Keychain, store non-secret sync settings in UserDefaults, and use stable `HistoryRecord.id` values to deduplicate records across devices. The Notion API client owns payload shaping, pagination, 429 retry, and 2000-character rich text chunking.

**Tech Stack:** SwiftUI, Swift concurrency, URLSession, macOS Keychain, SQLite-backed `HistoryStore`, Notion REST API.

---

### Task 1: Notion Data Contract

**Files:**
- Create: `macos/VoxLog/Services/NotionSyncTypes.swift`
- Test: `macos/VoxLogTests/NotionSyncTypesTests.swift`

- [x] Define Notion settings, sync direction, result, payload mapping, and rich-text chunking.
- [x] Verify `HistoryRecord` maps to stable Notion properties without leaking secrets.

### Task 2: Notion API Client

**Files:**
- Create: `macos/VoxLog/Services/NotionAPIClient.swift`
- Test: `macos/VoxLogTests/NotionAPIClientTests.swift`

- [x] Build create/query payloads.
- [x] Parse Notion page responses back into `HistoryRecord`.
- [x] Keep request sizes below Notion limits and handle 429 retry semantics.

### Task 3: Notion Sync Engine

**Files:**
- Create: `macos/VoxLog/Services/NotionSyncEngine.swift`
- Modify: `macos/VoxLog/Services/KeychainService.swift`
- Modify: `macos/VoxLog/Database/HistoryStore.swift`
- Test: `macos/VoxLogTests/NotionSyncEngineTests.swift`

- [x] Add Keychain-backed token helpers.
- [x] Add updated-since fetch support for incremental upload.
- [x] Implement upload, download, and bidirectional sync.
- [x] Persist a local Notion sync cursor without touching `history.db`.

### Task 4: Sync Settings UI

**Files:**
- Modify: `macos/VoxLog/UI/Settings/SyncSettingsTab.swift`

- [x] Add Notion Cloud settings and a manual sync button.
- [x] Keep Git sync available.
- [x] Never show the stored token value after save.

### Task 5: Verification

- [x] Run `cd macos && swift test`.
- [x] Run secret scan.
- [x] Commit and push.

# Native chat send modes

Settings → Sync → Chat Send Mode contains one persisted local toggle, “Execute with Agent”. It defaults off for existing and new installations. Off saves submitted chat locally and uses the existing optional Feishu outbox without entering agent routing. Feishu backup remains separately opt-in. Already-running tasks are unaffected by switching modes; voice transcription/polishing preferences are unchanged.

When enabled, choose a local Git repository root with the folder picker (Git worktrees supported). Validation runs at every send. Missing directories and application-bundle locations fail inline and retain the input. The selected agent and canonical directory are captured at submission so changing selection while history saves cannot reroute it. The backend validates the directory, derives principal identity from authentication, persists it with the task, and passes cwd directly to the CLI subprocess without a shell or global chdir. Explicit execution bypasses intent classification; it does not silently interpret the input as a note. Old callers without the optional working_directory field retain their existing behavior.

Scope: the chat Send action only. Explicit task creation from history and previously running tasks are independent actions. Directory selection is a working directory, not a filesystem sandbox or a promise that Claude cannot access other paths. This feature targets the local native engine.

Task database migration v4→v5 adds nullable working_directory. Back up the task database before first launching the new preview against real data. The prior engine rejects schema v5: rollback requires restoring the pre-upgrade database, not simply opening the old app on the migrated database. Neither the running 4.1.1 app nor its database has been changed during verification.

Verification: osstack loop_32745d9f-1574-42c7-81c0-83c201d88a2c passed both focused Python regressions and the real Swift preference harness. API regression checks exercise explicit execution despite record-intent text, authenticated task attribution, worktree paths with spaces, and rejection of relative, absent, non-repository, app-bundle and symlink-to-app-bundle paths. Subprocess test verifies cwd propagation. Swift harness checks default recording, opt-in, missing/deleted repository rejection and switching back. Native SDK26.5 debug build passed; full XCTest unavailable in this CLT-only environment. No real Claude task or outbound Feishu message was sent for these tests.

This preview also includes the preceding Feishu-login changes. Their pending callback whitelist approval and real OAuth acceptance remain separate gates. Opening the preview does not itself complete SSO deployment.

Final Python full regression: 1372 passed, 4 skipped (99.31s).

Preview 4.2.1 (build 4.2.5) packaged at build/voxagent-chat-modes and dist/VoxAgent-v4.2.1-cloud.dmg. Ad-hoc signature verification and DMG checksum passed. Packaged engine health returned 200/ok using an isolated temporary HOME/data directory. Current app has not been replaced; real UI interaction remains unverified.

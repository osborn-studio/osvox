# Context delivery program: backup recovery execution

Date: 2026-10-04 Asia/Shanghai. Parent: PR #82 context delivery plan.

## R00 implementation and verification

Root cause: the service creates `input-backup.sqlite.worker.lock`. The old snapshot walker interpreted it as a database and failed. Exact root-level, empty worker lock is now excluded without replacing/unlinking its inode. Unknown files still fail closed, including symlinks, special files, orphan WAL/SHM and non-empty/lookalike locks. The backup verifies stopped service state before copying, and refuses an unresolved recovery marker.

25 tests pass for Linux backup and COS, including real SQLite/GPG, interrupted lifecycle, restart ownership and lock identity. Osstack task `task_90ff8153`, initial run `run_49d76d4e-86cd-463d-8867-5a29ace6998e`; post-audit run `run_046ec569-a9af-4627-a948-4a4c48558f9c` passed tests and Ruff. Claude CLI actual model `claude-opus-5-5` approved the narrow diff and flagged pre-existing marker/file-type weaknesses; both now have fixes/tests. This is static review, not proof of cloud behavior.

## Authorized operational hotfix

Under the user's instruction to deploy, only the backup maintenance script was installed. This is an explicit pre-merge operational hotfix, not a mainline application release. Existing application remains `/opt/vox-agent/releases/f492b2a`; no client update or main merge is implied. Source `2a321d8`, deployed script SHA-256 `0ecd5dc27de1892014d83017554a583ec6b14b70073f43c309a1b2fb47f2f5a5`.

- Script: `/opt/vox-agent/maintenance/2a321d8/backup-linux.py`
- Override: `/etc/systemd/system/vox-team-backup.service.d/20-worker-lock-recovery.conf`
- Overrides only backup ExecStart and ExecStopPost. Original application release and unit remain untouched.
- First attempt produced a good backup but probed HTTPS too soon after restart and saw 502. Its rollback removed the override and restored both timers; follow-up HTTPS was healthy. Not counted as successful deployment.
- Retried with bounded readiness polling; both local backup and COS units returned Result=success / ExecMainStatus=0. Runtime configuration hash stayed unchanged and delivery remained enabled.
- Database/sidecar/lock ownership remained 995:987, mode0600. Service KillMode is control-group. Timers were restored after the maintenance window.

Verified archive: `vox-20261004T054554Z.tar.gpg`, 9,720 bytes, SHA-256 `abb8e3dbebe1e307ffd285f0921429841692fc41d371963ad03a3d343c0036ce`. COS key: `vox-team/vox-20261004T054554Z.tar.gpg`, private bucket `vox-team-backups-1377872589`, ap-singapore. Existing uploader performed complete encrypted download/size/hash validation, not HEAD-only.

## Rollback and reconciliation

Stop backup/COS timers and ensure no backup jobs are active before changing the override. Remove only the named override, run systemctl daemon-reload, then restore the previously active timers. Keep maintenance files and encrypted archives. Old backup code will again fail on the lock; rollback restores the old implementation, not backup health. Do not change cloud runtime config or delete the lock. After this fix merges and a mainline service release contains it, remove the override in a tested maintenance window so future releases regain ownership of the backup executable.

## Remaining gates

R00 is live verified as the documented operational hotfix. R01 manual upload/readback passed; next scheduled run still needs observation. R02 storage restore verification is being added separately and must not be confused with full session-revocation/no-replay rehearsal or off-host key-loss recovery. External alert destination, second member/device, Apple signing/notarization, and upstream mobile security fixes remain external gates. No client has been newly installed and none of the 36-task program's other milestones are implied complete.


## R02 storage-only live restore check

Downloaded the named object afresh from COS under a sandboxed transient systemd unit with encrypted credentials. Compared it to the independently recorded local encrypted archive SHA-256, decrypted with checked GPG exit status, required the exact four database paths, and ran SQLite integrity_check against isolated copies. Runtime configuration was parsed only in memory; no worker, HTTP server or Feishu transport was started. Temporary plaintext was removed on exit.

Result: 4 databases, integrity=ok, production_modified=false; transient unit exited 0. This validates current snapshot storage integrity, not business completeness, restored session revocation or no-replay behavior. Those remain R02 gates. An archive count is not proof that the contents represent all desired application records.

A second Claude Opus 5.5 static review found no isolation blocker; inventory matching was added. Its public-key-sender hypothesis does not apply: the producer uses symmetric GPG encryption, not public-key encryption, and the wrapper verifies a separately captured encrypted-file hash before decrypting. Producer writes an uncompressed tar with runtime.json and SQLite snapshots, matching this verifier. No assertion of independently signed backups is made.

The verifier's synthetic tests cover real SQLite restoration, path traversal, links, duplicate/unknown members, inventory mismatch and cleanup after failure. The live run used the same logic before removing an unused import. Final local verification records 32 passing tests across backup, COS and restore verifier, plus Ruff.

## Manifest-v2 follow-up (development, not yet deployed)

The producer now records each closed database snapshot and copied runtime.json by relative path, byte count and SHA-256 in schemaVersion=2. The verifier requires exact equality with observed contents, including no missing/extra entries. Legacy count-only archives require explicit `--allow-legacy-manifest` plus repeated `--expected-database` arguments and report `manifest_verified=false`; old archives remain available and are not rewritten.

This closes the static review's content-binding concern. It does not authenticate an attacker-controlled manifest independently, prove business completeness, revoke recovered credentials, or implement the no-replay rehearsal. Continue to check the independently recorded encrypted archive hash and checked symmetric GPG decryption.

Osstack run `run_d98e0229-fc56-4e87-bc03-7bd7a4d8d8f8`: 39 tests and Ruff passed, including producer → real GPG → verifier integration, hash/size/path mismatch, modified config, unknown manifest version and explicit legacy acceptance. Claude CLI actual model claude-opus-5-5 found no introduced blocker; Python 3.11+ is required by hashlib.file_digest and the production interpreters are 3.12.3. The busboy 3.2.2 lockfile fix already verified in #82 is also included here; root lockfile audit has zero advisories. Mobile upstream advisories remain blocked.

Production still uses the earlier 2a321d8 backup-only override and earlier isolated verifier. These manifest-v2 changes are not a new deployment claim and do not change the previously recorded live evidence.

## Offline session and replay rehearsal

`tests/test_backup_recovery_rehearsal.py` now snapshots synthetic live databases with SQLite's backup API, then opens independent restored stores. It verifies:

- The restored old access token is initially valid: restoration is not revocation.
- Explicit per-user revocation rejects both access and refresh; rejection survives reopening the restored login database. The original database remains valid/unmodified.
- Delivered receipts survive snapshot restoration, are not sent by a recovered worker, and deduplicate a replayed event.
- Sending/unknown work outside the idempotency window remains unknown without a transport call. Pending work under withheld authorization becomes blocked, without delivery.

The test uses a transport that must never be invoked and a synthetic identity provider. It is not a live tenant or full production recovery test. All 44 targeted backup/COS/manifest/rehearsal tests and Ruff passed through osstack.

### Recovery release gate

Before exposing any recovered service, keep ingress and both delivery workers disabled. Verify the encrypted archive against separately retained evidence, decrypt, check inventory/content/integrity, then invalidate recovered login sessions AND refresh devices. Revoke recovered organization API credentials separately and invalidate old bootstrap authorization before provisioning a fresh administrative credential through the protected mechanism. The new tests cover login-session/device revocation, not the separate organization API credential or bootstrap lifecycle; those remain acceptance gates.

Do not automatically enable the restored worker. A snapshot predating an external delivery may contain pending work already delivered after the snapshot. Such records cannot be proven safe by SQLite integrity or the tests above. Reconcile them against authoritative delivery receipts before any requeue; uncertain work stays quarantined. Do not recreate event IDs or reset first-attempt times to force a retry. The synthetic expired-unknown case does not establish safety for every fresh in-flight job.

A full isolated runtime restart with all identity stores, a fake transport, a declared recovery cutoff and post-cutoff reconciliation is still required before claiming R02 complete. Never run this procedure against the production data directory as an experiment.

## Restored queue restart boundary follow-up

The synthetic restore rehearsal now closes and reopens each restored database
after the initial quarantine pass, re-enables worker authorization, and verifies
that delivered/unknown/blocked records remain unchanged with zero transport
calls and exactly one retained event. This covers a second worker lifetime, not
merely one in-memory quarantine check. The original database is unchanged.

2026-10-05 Beijing: osstack `task_b8bad31e`,
`run_6573b6bf-4f0b-4e7c-8b48-e06392c0f0c5`, passed 44 tests across recovery
rehearsal, restore verifier, Linux backup and COS uploader, plus Ruff/diff checks.
No cloud call, live credential, real Feishu transport or production mutation was
used. This test-only extension has host verification, not a new Claude audit.
The full off-host recovery/RPO/RTO/key-custody acceptance remains open.

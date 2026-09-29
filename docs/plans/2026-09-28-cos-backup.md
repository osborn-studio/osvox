# Tencent COS off-host backup

## Provisioned resource

Owner selected Tencent COS. Created private bucket
`vox-team-backups-1377872589` in `ap-singapore`, with SSE-COS enabled.
No public access, CDN, versioning, or broad CAM policy was enabled.

The uploaded content must already be a locally verified GPG encrypted archive.
SSE-COS is an additional server-side layer, not a replacement for that encryption.
The decrypt password stays separately in OS keychain escrow.

## Live acceptance (2026-09-29)

Owner completed the CAM CAPTCHA, created API-only user `vox-team-backup` with
`VoxTeamBackupReadWrite` policy (`287993249`), and entered its credentials through
a local hidden-input prompt. The payload went over SSH stdin into systemd
credential encryption; no plaintext credential was written to the repository,
command arguments or logs. The encrypted server file is root-owned, mode 0600.

Hash-pinned COS dependencies were installed in `/opt/vox-agent/cos-venv`;
`pip check`, SDK import and systemd unit validation passed. The first live
`vox-team-cos.service` invocation completed with Result=success and
ExecMainStatus=0, reporting `COS encrypted backup upload and read-back digest
verified`. The verifier downloaded the complete encrypted object and checked
both its byte count and SHA-256 against the local archive.

Only after this success was `vox-team-cos.timer` enabled and started. Its schedule
is 20:30 UTC daily (04:30 UTC+8), with up to 60 seconds randomized delay; the first
observed next trigger was 2026-09-30 04:30:40 UTC+8. Team service, local encrypted
backup timer and health timer remain active. Public `/healthz` still reports
`status=ok, enabled=false`; this acceptance did not enable Feishu delivery.

This establishes off-host encrypted backup in the same region, not cross-region
disaster recovery or a full database restore rehearsal. External alert destination
and remote retention policy remain unspecified.

## Exact deployment

1. Create a service-only CAM identity with `deploy/feishu-team/cos-policy.json`.
   Scope is PutObject/GetObject/HeadObject on this bucket's `vox-team/*` prefix.
   No DeleteObject, bucket permissions, other buckets or administrative access.
2. Transfer the credential JSON (`secret_id`, `secret_key`) over protected stdin
   into `systemd-creds encrypt --name=cos-backup - /etc/credstore.encrypted/vox-team-cos`.
   Do not place plaintext in source, shell arguments, environment, logs or chats.
3. Install hash-pinned `requirements-cos.lock` into `/opt/vox-agent/cos-venv`.
4. Install the COS service/timer units, daemon-reload, then run the service once.
   It uploads only the newest encrypted archive, rejects stale files (>26h),
   and downloads the object to check complete size and SHA-256 equality.
5. Only after successful read-back enable the timer (20:30 UTC / 04:30 Singapore).
   Verify next trigger and retain local encrypted snapshots on any failure.
6. Configure independent external monitoring when owner supplies destination.

The uploader has no delete authority. No remote lifecycle expiry is configured;
choose and document a retention period before treating recurring storage cost as
bounded. Local seven-archive retention remains independent of COS retention.

## Recovery acceptance

Download a named backup to an isolated recovery directory, decrypt with the
escrowed password, and check SQLite integrity before changing production.
Restore with traffic stopped and revoke restored login sessions before opening
traffic. Never replace the running database during a read-back test.

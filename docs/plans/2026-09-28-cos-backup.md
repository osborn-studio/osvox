# Tencent COS off-host backup

## Provisioned resource

Owner selected Tencent COS. Created private bucket
`vox-team-backups-1377872589` in `ap-singapore`, with SSE-COS enabled.
No public access, CDN, versioning, or broad CAM policy was enabled.

The uploaded content must already be a locally verified GPG encrypted archive.
SSE-COS is an additional server-side layer, not a replacement for that encryption.
The decrypt password stays separately in OS keychain escrow.

## Activation gate

CAM policy `VoxTeamBackupReadWrite` (`287993249`) was created and read back on
2026-09-28 with the exact three actions and prefix below. It is not associated
with any user, group or role. Dedicated identity creation is waiting at Tencent
Cloud's human CAPTCHA; credential creation and the final grant remain pending. No cloud COS
credential has been created or reused. No object has been uploaded and the timer
is not installed/enabled yet. Five fake-SDK tests pass; that is not live COS proof.
External alert destination is also still unspecified.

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

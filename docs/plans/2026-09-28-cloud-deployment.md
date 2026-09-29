# Vox cloud deployment record

## Current state

Infrastructure deployed to the existing OsborN Studio host on 2026-09-28 after
owner approval. Public origin: `https://api.osbornvox.com`. DNS points to the
approved Singapore instance. Native applications have not been replaced.

- Independent `vox-team` system user and systemd service, single worker on
  loopback port 8766, behind an added Nginx virtual host. Existing sites preserved.
- Application code release: `f492b2a`; deployment files in `deploy/feishu-team/`.
  Server release path: `/opt/vox-agent/releases/f492b2a` with `current` symlink.
  Dependencies installed from the hash-pinned Linux lockfile into a separate venv.
- Health endpoint returns 200. Unauthenticated identity and renewal endpoints
  return 401. Host-bound validation remains enabled. No Feishu API requests were
  made by these checks.
- Login configured for the existing single tenant. Backup and conversation delivery
  remain disabled, with no imported employee records. Feishu cloud callback
  `https://api.osbornvox.com/v1/auth/feishu/callback` was read back in the app
  console on 2026-09-28; no mutation was needed in this verification; real scan, membership
  scope verification and second-Mac acceptance are still pending.

## Secrets, service and HTTPS

The existing app secret was read from the Mac OS vault and transferred through SSH
stdin directly into `systemd-creds encrypt`, without printing or writing plaintext.
Each encrypted credential has an explicit `--name` matching its systemd credential
ID. Startup unlocks an isolated GNOME SecretService vault on a private D-Bus session
and seeds its two app credentials from the systemd credential mount. Runtime uses
its existing strict OS-keyring backend; no plaintext fallback was introduced.

The host encryption key lives in root-only systemd storage. This protects against
unprivileged access, not root compromise or possession of the full unencrypted disk.
Root filesystem encryption is not established by this deployment; SQLite data is
not independently encrypted. No production transcript ingestion has been enabled.
Never claim the whole server disk is encrypted merely because credentials are.

Service limits: 768 MB memory, zero swap allowance, 50% of one CPU, 128 tasks;
privilege and filesystem restrictions are in the service file. Start/restart and
vault recovery were verified. At verification, memory was about 45 MB and automatic
restart count was zero.

Let's Encrypt issued a certificate expiring 2026-12-27. Existing certbot timer and
its Nginx test/reload deploy hook are reused. HTTP bootstrap config is separate from
the TLS config to avoid referencing absent certificates. Nginx config tests passed;
certificate renewal dry-run with deploy hooks also passed.
new site uses the same HTTP/2 listen options as existing sites. Access/error request
logging is disabled for this site to avoid retaining OAuth codes. Request body
buffer is bounded at 1 MB, response temp files disabled, and an edge per-IP rate
limit is present. Application login-start quotas still aggregate behind the proxy;
trusted-proxy accounting remains a scaling limitation.

## Monitoring and backups

- Five-minute HTTPS and disk checks run via `vox-team-health.timer`; failures appear
  in systemd/journal. Three attempts tolerate brief startup gaps. This is host-local
  monitoring; an external alert recipient has not been configured.
- Daily 04:00 Singapore time backup briefly stops Vox for a cross-database snapshot,
  checks each SQLite file, restarts Vox, encrypts the archive with GPG AES256 and
  decrypts it to verify byte equality. Seven successful archives are retained.
  `ExecStopPost` restores the service even after a failed/timed-out backup run.
- Initial backup and decrypt verification passed. A copy of the encrypted archive
  was downloaded into ignored `build/cloud-deploy/`; recovery password escrowed in
  the Mac OS Keychain under service `vox-agent-backup`, account
  `cloud-backup-api.osbornvox.com`. Never print that value.
- Routine backups remain on the same host. Recurring off-host storage is still to
  be configured; the initial downloaded copy does not provide ongoing disaster recovery.
- Restore must happen with traffic stopped, and restored login sessions must be
  revoked before opening traffic, to avoid resurrecting previously revoked access.
- Vault password rotation must re-key the existing login vault, or regenerate this
  service-only vault from its protected seeded credentials. Replacing only the
  systemd password would make the encrypted vault inaccessible.

## Deployment verification and audit

Claude Opus 5.5 reviewed the deployment configuration. Explicit credential names
and staged HTTP/TLS installation already addressed its conditional startup findings.
Verified the existing renewal reload hook; added memory-only proxy buffering,
per-IP edge throttling, host health checks, vault rotation guidance, zero-swap and
additional systemd restrictions. Proxy headers remain untrusted by the application.
The final deployment additions have not had a second independent audit.

osstack task `task_630382f2` passed shell syntax, the actual Linux host's HTTPS/disk
probe, and the login/renewal/runtime test suites. An earlier verifier mistakenly ran
the host disk check on the Mac and failed its local free-space threshold; that is
recorded as a verifier-location error, not a successful cloud test. An initial
immediate post-restart health request returned 502 during startup; retries and
subsequent server checks passed. Logs and manifests are in `build/cloud-deploy/`.

## Owner-authorized image cleanup

Before: root filesystem 79 GiB, 59 GiB used, 17 GiB available (78%). Three running
healthy containers, Docker reported 60 image objects. An explicit manifest protected
every container-referenced image plus the newest unused version of each project.
46 obsolete image IDs (47 tags) were removed without force; no volumes, app data,
secrets, backups, or build cache were pruned. Tags and container use were rechecked
immediately before each removal; all 46 succeeded, none skipped.

After: 37 GiB used, 39 GiB available (49%), approximately 22 GiB recovered. Docker
reported 15 image objects and 12 tags; multi-platform/internal object counts differ
from tag and explicitly deleted ID counts. All three original containers stayed
healthy and retained their original images:

| Project | Current | Extra retained version |
| --- | --- | --- |
| OStag Work Monitor | `sha-06058ba28d71` | `sha-0bc3d88ffdb3` |
| OsbornFund | `aab1dc9` | `8731262` |
| OsbornModel Research Backend | `b26326a` | `f1c2f14` |

The 8 GiB `/var/lib/ostag-m0-cloud/arena.img` was not touched. OsbornFund's roughly
8 GiB data tree includes 3.9 GiB backups and 3.1 GiB restore drills; these were also
preserved. Research Backend's mounted data directory was about 19 MB. Inventory
and cleanup results were saved without recording file contents or secrets.

## Rollback

Stop `vox-team.service` and its health/backup timers, leave persistent databases and
encrypted backups in place. Remove only the new Nginx site symlink, run `nginx -t`
and reload Nginx. Existing sites and containers must remain running. DNS can be
disabled separately. Future version rollback changes the release symlink after
schema compatibility review; do not overwrite databases with old snapshots.

## Latest deployment verification

Release `f73daff` includes mainline PKCE login integration. A verified encrypted
snapshot was taken before the atomic release-symlink swap. Restart and HTTPS
health succeeded; prior release retained for rollback. COS bucket provisioned;
activation remains gated as recorded in [COS backup plan](2026-09-28-cos-backup.md).

Latest switch: `240b10c` stages COS uploader source without activating its timer.
A pre-switch encrypted backup succeeded. The first health check mistakenly used
`/health` and returned 404 after startup; deployment automatically rolled back.
The existing `/healthz` probe then verified both previous and new releases. Final
response: `{"status":"ok","enabled":false}`. This was a verifier-path error,
not a pass and not an application failure. No Feishu API was called.

## Backup reliability follow-up

Claude static review identified tmpfs staging pressure, acceptance of an empty
data directory and unconditional stop-post startup. The follow-up stages under
the private backup directory on disk, checks capacity on that filesystem, streams
decryption verification and refuses zero-database snapshots. A runtime marker
restricts recovery to service stops initiated by the backup. Failed encryption
removes partial output and preserves existing backups. Maintenance operators must
stop the backup timer and any running backup unit before stopping Vox, to avoid
competing restart ownership. SIGTERM unwinds normal cleanup; stop-post and the next run sweep only owned
`.work-*` and timestamped partial files, covering SIGKILL/power-loss leftovers.
The service refuses transitioning engine states; copied SQLite connections close
before restart, and verified archives are fsynced before retention.

The reviewer's unit-name and interpreter concerns were checked against the live
host: the installed unit is `vox-team.service`, Python is 3.12.3, release code is
root-owned 0755, and health/backup timers are present. These required no change.

Follow-up deployment `f492b2a` passed on the actual Ubuntu host: pre-switch
backup, service restart, HTTPS health, new backup encryption/decrypt verification,
and post-backup health. Backup Result=success / ExecMainStatus=0; service active.
Previous `240b10c` retained for rollback. Delivery remains disabled. Fifteen
backup/COS regression tests and osstack verification passed; Claude Opus 5.5
final static review found no blocking code issues. External alerting is still
a release gate, not an implemented guarantee.

## COS activation follow-up (2026-09-29)

Dedicated encrypted COS credentials are now installed, the hash-pinned uploader
runtime and units are deployed, and the first live upload/full read-back digest
verification succeeded. The daily COS timer is enabled and active. Existing
local backup and health timers and the team service stayed active; HTTPS health
returned `status=ok, enabled=false`. See the [COS acceptance record](2026-09-28-cos-backup.md).
External alerting, remote retention and a full restore rehearsal remain open.

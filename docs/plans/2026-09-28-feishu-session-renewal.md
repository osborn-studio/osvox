# Feishu durable login and cloud team endpoint

Deployment update: the infrastructure has since been deployed to the approved cloud
host. See [cloud deployment record](2026-09-28-cloud-deployment.md) for current state
and remaining real-login acceptance gates. The initial implementation record below
describes the state before that deployment.

Status: implemented and verified offline; cloud deployment and real-device acceptance pending. No cloud server, DNS,
TLS certificate, Feishu permission or installed desktop app changed. User confirmed
there is currently no shared HTTPS team endpoint. Translation live quality testing
remains separately pending the user's saved Polish configuration.

## Behavior and security bounds

- Access token: one hour. Keychain holds an origin-bound envelope containing access
  and device renewal credentials, identity and expiry. Server stores only hashes. Relative `expiresIn` controls client renewal timing; a data-plane 401 forces one renewal rather than deleting a valid device credential.
- Device credential: rolling 90-day idle lifetime, extended only after successful
  membership verification. It is stable within its device family so lost responses
  or Keychain write failures can retry without losing sign-in. This is deliberately
  not refresh-token rotation/replay detection. A stolen renewal credential can be
  used until revocation or idle expiry; administrator revocation remains necessary.
- Startup renews saved device credentials. Running app checks every 60 seconds and
  before conversation/backup access; normal renewal starts five minutes before
  access expiry. Concurrent renewal callers share one operation.
- Renewal checks current local organization/user and Feishu directory status via
  the custom application's tenant identity. Activated must be true; frozen, resigned,
  exited and unjoin must be false. Missing fields/permissions, mismatches or network
  failure grant no renewal. No directory calls run under the identity lock; state
  is checked again afterwards. Multi-tenant renewal is refused.
- Local disable/revocation invalidates API access on subsequent authentication.
  Feishu-only disable is detected at renewal, at most one access lifetime later;
  this is not an instantaneous Feishu event subscription.
- Temporary failures retain Keychain and pending records. Definitive invalidation
  clears authenticated views. A persistent sign-out marker prevents background restore even if Keychain deletion fails. Logout revokes the entire family and any retained legacy alias, including access
  tokens minted before or during renewal. Offline logout cannot promise remote
  revocation and directs the user to administrator revocation.
- Administrator-only same-org `POST /v1/auth/feishu/users/{user_id}/revoke` records an
  actor-bearing audit entry and revokes all the user's device families.
- Inherited access-only lifetimes are capped at one hour on upgrade and remain compatible until expiry. They require one
  new scan to acquire a device credential; no expired legacy bearer becomes a new
  login credential without authentication.

## Queues and migration

New backup records are scoped by origin, target and verified app/tenant/org/user,
not the changing access token. A protected legacy-token alias allows pre-upgrade
records to drain without rewriting their text or event ID. The server's authenticated
`link-previous` endpoint proves old/new ownership (including expired old sessions)
before an alias is saved. This requires a stored session identity snapshot; pre-upgrade rows without historical organization evidence are retained for manual reconciliation. A failed optional proof does not block sign-in. No alias is granted to another user's token. Different
accounts or origins retain inaccessible old queue rows for separate reconciliation.
Conversation outbox remains keyed by its existing verified identity.

The envelope is saved before replacing the in-memory session. Epoch checks and
serialized Keychain mutations (including manual credential replacement) prevent stale work after logout/origin changes.
Same-user sign-in/renewal retains enabled backup configuration. Membership renewals are limited to six per user per minute across all devices, and 120 globally; a user may have at most 20 active device sessions; a new confirmed login evicts the least recently renewed device instead of locking the user out. Old access rows and ownership proofs are pruned 90 days after expiry; revoked/idle devices are cleaned at startup and daily during activity. Data files never
contain the credential alias itself.

## Cross-Mac first installation

The former default `http://127.0.0.1:8766` addressed each employee's own Mac. It
requires a local preview backend and cannot be a shared team service. Endpoint
selection is saved valid choice, then bundled valid HTTPS origin, then unconfigured.
Loopback remains accepted only when explicitly entered/saved by a developer.

Build distribution with `VOX_TEAM_LOGIN_URL` set to the deployed HTTPS origin.
Packaging validates the origin and writes only public `VoxTeamLoginURL` metadata
before signing. No app secret or employee credential belongs in the DMG. Empty URL,
local server failure, remote failure, server login configuration and authentication
window failure now have distinct inline explanations; cancellation/failure releases
busy state so the operator can retry.

## Cloud deployment plan (not applied)

Topology: Macs -> stable HTTPS origin/Caddy -> one loopback backup-runtime process
-> Feishu. The server handles login, sessions, membership verification, queued backup
and conversation delivery, independently of all desktops. SQLite storage resides on
persistent encrypted server disk. This implementation is single-process, not a
multi-worker/ephemeral serverless deployment.

Templates are in `deploy/feishu-team/`: Caddy reverse proxy, service unit and runtime
JSON. All domains/app/tenant values are placeholders, backup/conversations default
off. Before deployment:

1. Select a dedicated cloud host and owned DNS name; open HTTPS and configure TLS.
   Keep port 8766 loopback-only. Preserve external Host through the proxy.
2. Install pinned project dependencies and provision the app/bootstrap secret in a
   supported OS vault under the service identity (`vox-agent-backup` keyring service).
   The existing runtime rejects plaintext keyring backends. On a headless Linux VM,
   SecretService/KWallet availability and unlock at boot must be verified; the example
   unit alone does not provision a vault. Do not place secrets in env files/JSON.
3. Set the exact public origin and tenant/org mapping. Register
   `https://<owned-domain>/v1/auth/feishu/callback` in the Feishu app. Grant reviewed
   contact read/employment-status scope and correct member visibility. Verify returned
   status fields; missing scope fails closed. Tenant changes require explicit approval.
4. Start one supervised runtime, validate `/healthz`, and proxy HTTPS. HTTP access logs
   stay disabled because OAuth callback queries contain codes. Existing runtime ignores
   forwarded headers, so login-start quotas currently aggregate at the proxy address
   (five outstanding attempts / 30 starts per minute). Validate team concurrency and
   implement trusted-proxy rate accounting before scaling beyond that limit.
5. With separate authorization, test real scan and renewal from a second Mac, revoke
   it, then test offline/restart recovery and queue identity separation. A passing
   mocked suite cannot establish these deployment properties.
6. Back up databases consistently (SQLite backup API or quiesced service), encrypt
   backups and test restoration. Restore of an old session database can resurrect
   formerly revoked devices; after disaster recovery force device reauthentication
   before reopening external traffic. Monitor health, disk and delivery failures.
7. Rebuild/sign distribution with the deployed URL. Existing local-origin sessions
   must sign in to the new origin; do not copy their credentials across origins.
   Preserve preview queues/database for a separately reviewed migration.

Rollback: stop new writes, preserve new DBs, redeploy the prior binary/config with
compatible schema. Revoke new device families if reverting to an access-only client.
Never restore an old database over current audit/queue data as routine rollback.

## Source contracts

- [Feishu user lookup](https://open.feishu.cn/document/server-docs/contact-v3/user/get)
- [Official SDK status fields](https://github.com/larksuite/oapi-sdk-python/blob/v2_main/lark_oapi/api/contact/v3/model/user_status.py)
- [Official SDK request contract](https://github.com/larksuite/oapi-sdk-python/blob/v2_main/lark_oapi/api/contact/v3/model/get_user_request.py)
- [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)

## Independent audit closure

Claude CLI `claude-opus-5-5` reviewed the diff without tools. Fixed clock-skew handling,
persistent sign-out suppression, optional legacy-link failures, legacy-token signout,
per-user rate limits, inherited-session lifetime, positive renewal route coverage,
single-read credential scope snapshots, current admin-role recheck, and valid-access
restore during a temporary membership outage. Existing Keychain writes already use
`kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`. Explicit loopback remains a local
development feature; remote HTTP is rejected and distribution URL injection is HTTPS-only.

Session revocation does not disable the person permanently: an active member can
explicitly authenticate again. Disable the organization account to block new login.
Unrecognized upstream deleted-user codes fail closed as unavailable, never extend
access or idle expiry, and need administrator diagnosis rather than guessed mappings.
Temporary `FEISHU_PRINCIPAL_REQUIRED` responses are resolved via renewal, and transient forced-renewal failures have a 60-second retry cooldown. Directory checks use a bounded short-lived client per renewal; tenant-token caching
across renewals remains a performance improvement, not an authorization bypass.

## Verification

Final verification on 2026-09-28:

- Targeted login, renewal, conversations, backup and runtime tests: **57 passed**.
- Full Python regression: **1,695 passed, 4 skipped, 1 failed**. The remaining
  pre-existing `test_claude_records_intentional_asymmetry_and_design_contract`
  failure expects an older README phrase. There is also an asyncio finalizer warning.
  Neither is reported as a pass or suppressed by this change.
- Production native account harness passed, including concurrent renewal, clock
  skew, transient membership/configuration failure, retry cooldown and logout races.
  Input-backup, conversation sending and reading harnesses passed with injected effects.
- Full native `swift build` passed against the MacOSX26.5 CLT SDK. Standalone
  harnesses are not XCTest: `swift test` was not verified on this CLT-only host.
- Ruff on changed Python files, shell syntax and `git diff --check` passed.
- Claude CLI Opus 5.5 performed two tool-less audits. The second reported no P1
  and three P2 findings: device-slot exhaustion, transient principal rejection,
  and unbounded session storage. These were fixed with least-recent-device eviction,
  renewal-based recovery and daily pruning, then covered by the final tests above.
  The final fixes were not subjected to a third independent audit.
- No real tenant, system Keychain, browser login or message delivery was exercised.
  Linux service startup, vault unlock, TLS and second-Mac login remain deployment gates.

osstack's first codex-cli run returned a read-only-policy blocker, not an implementation.
Its `git diff --check` verifier was insufficient to establish completion; subsequent
host implementation and substantive verifiers are the acceptance evidence.
An initial host verifier referenced a nonexistent test glob and exited 4; corrected
osstack task `task_4fc20aed` passed explicit server and native account/backup checks.
The final pruning and cooldown changes were subsequently verified by the host runs
listed above. Local logs and loop state reside under ignored `build/session-renewal/`.

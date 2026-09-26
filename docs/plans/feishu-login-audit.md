# Feishu login: Opus 5.5 audit

## vox-sso-review

Model: claude-opus-5-5

# Feishu OAuth Login: Security Audit

The review covers only the files shown. I can't cite line numbers without reading the files, so findings reference functions instead.

## Summary

| # | Severity | Issue | Where |
|---|----------|-------|-------|
| 1 | **High** (Critical once on HTTPS) | Login-link phishing lets an attacker take over a victim's account | `begin` / `browser` / `callback` / `redeem` design |
| 2 | **High** (preview) | No Host check, so DNS rebinding makes #1 a drive-by from any website | `create_backup_app` |
| 3 | Medium | Desktop sends its stored session token to whatever endpoint UserDefaults names | `FeishuAccountClient.restore` |
| 4 | Medium | Race between cancelling and confirming corrupts Keychain/backup state and orphans a session | `FeishuAccountClient.confirm` / `cancel` |
| 5 | Medium (HTTPS) / Low (preview) | One global, unauthenticated rate limit lets anyone block all logins | `FeishuLoginService.begin` |
| 6 | Low | A failed logout leaves a live token in Keychain, and `restore` silently signs back in | `FeishuAccountClient.logout` |
| 7 | Low | New users get their role from an unseen model default | `FeishuLoginService.redeem` |

---

## 1. Login-link phishing leads to account takeover

**Where:** `FeishuLoginService.begin`, `.browser`, `.callback`, `.redeem`

The cookie binds the browser that *opened* `browserURL` to the callback. Nothing binds that browser to the desktop that *holds `pollSecret`*. `/begin` is unauthenticated, so anyone can start an attempt.

The attack:
1. The attacker calls `POST /begin` and keeps `pollSecret`.
2. They send `browserURL` to a colleague, for example: "Vox login link, please sign in."
3. The victim opens it. `/browser` sets the cookie in the victim's browser, the victim authorizes on Feishu, and `/callback` accepts because the cookie matches. The status becomes `ready` with the victim's profile.
4. The attacker's `/poll` shows the victim's profile. The attacker "confirms" it, `/redeem` returns a 7-day `vox_sso_` token as the victim, and `targetIds`.

**Why the existing controls don't stop it:**
- The desktop confirmation step runs on the attacker's machine, so it protects nothing here.
- PKCE doesn't help, because the verifier belongs to the server, not the desktop.
- The victim's page says "Return to Vox Agent to confirm", which gives them no signal that anything is wrong.
- The tenant allowlist doesn't help, because the attacker is an insider or has an insider's link.

**Fix:** make the final hop land only on the device that started the login.
- Open the flow with `ASWebAuthenticationSession`, using a callback scheme such as `voxagent`.
- After a successful `/callback`, the server redirects to `voxagent://login-complete?requestId=…&completion=<random, one-use>` instead of rendering HTML. It stores only `digest(completion)` on the attempt.
- `/redeem` requires `pollSecret` **and** `completion`. On the victim's machine, the completion either goes to no pending session or is rejected because the `requestId` doesn't match. The attacker never receives it.
- A loopback redirect with a desktop-chosen port (RFC 8252 §7.3) is an alternative, with the same completion-secret requirement.
- Drop `/poll`'s profile disclosure, or keep it only as UX after the completion arrives.

## 2. DNS rebinding reaches the loopback service (preview)

**Where:** `create_backup_app`; `backup_runtime.main` binds to 127.0.0.1 without checking the Host header.

- There is no CORS, so a normal web page cannot read the `/begin` response.
- A DNS-rebinding page can read it. It then navigates the user to `browserURL` (`http://127.0.0.1:8766/...`, so the cookie is set correctly), and polls and redeems through the rebound origin.
- If Feishu skips the consent screen for an app the user already authorized, this is close to one click.
- Even without rebinding, any website can fire blind `POST /begin` requests and exhaust the limit in #5.

**Fix:**
- Add `TrustedHostMiddleware` allowing only `urlsplit(public_base_url).hostname`, including for `/v1/input-backups`.
- Reject `/begin`, `/poll` and `/redeem` when an `Origin` header is present. The native client doesn't send one.

## 3. Session token is not bound to the origin that issued it

**Where:** `FeishuAccountClient.restore`, `.baseURL`

- `restore()` reads the `vox_sso_` token from Keychain and sends it to `baseURL()`. That is derived from `endpoint`, which comes from the `vox_feishu_login_endpoint` UserDefaults key.
- Any same-user process can rewrite that key (`defaults write`). The app will then hand its Keychain-protected token to that host, which defeats the Keychain access control.
- On the loopback preview, a different local user who binds `127.0.0.1:8766` first receives the token the same way.
- The same Keychain slot (`InputBackupClient.credentialKey`) is read by the backup client. That client's endpoint handling isn't shown, so the same binding should apply there too.

**Fix:**
- Store `{token, origin}` together as one Keychain item.
- Send the token only to that exact origin (scheme, host and port).
- If the configured endpoint no longer matches, require a fresh login.

## 4. Race between cancelling and confirming

**Where:** `FeishuAccountClient.confirm` / `cancel`

- If `cancel()` or `begin()` runs while `confirm` is awaiting, the redeem can already have succeeded server-side.
  - If `generation` changed before the Keychain save, the token is dropped but the server session stays valid for 7 days.
  - If `generation` changed after the save, the method returns early. Keychain now holds the new account's token, but `backup.configure(nil)` never ran and `session`/`profile` still describe the old state.
- Separately, `backup.configure(nil)` runs *after* the Keychain overwrite. For that window, anything reading `credentialKey` sees the new identity while backup is still enabled. That conflicts with the plan's rule of not forwarding old pending records under a different identity.

**Fix:**
- Call `backup.configure(nil)` before the Keychain save.
- Once `/redeem` returns 200, treat the result as committed and ignore `generation`. Alternatively, on a generation mismatch, call `/logout` with the new token and restore the previous Keychain value.
- Disable Cancel and Sign-in while `busy` during confirm.

## 5. Global login rate limit is a denial-of-service lever

**Where:** `FeishuLoginService.begin`

- The limits are 30 starts per minute and 128 live attempts, shared by everyone, and `/begin` needs no authentication.
- One client sending about 30 requests per minute keeps every employee out indefinitely.
- `/browser` is also claimable by the first opener, so a leaked or prefetched `browserURL` burns that attempt.

**Fix:**
- Rate-limit per client address, using the proxy's `X-Forwarded-For` only from a trusted proxy.
- Keep the global cap as a backstop only.
- In the preview, #2's Origin rejection removes the drive-by version of this.

## 6. Failed logout keeps a live token

**Where:** `FeishuAccountClient.logout`, `.restore`

- The Keychain delete only happens if the server `/logout` succeeds. When offline, the 7-day token stays in Keychain.
- On the next launch, `restore()` signs the user back in without asking.
- `restore()` also leaves a token in Keychain after a 401 from `/me`.

**Fix:**
- Delete the Keychain item first, keep the token only in memory as a pending revocation, and retry revocation later.
- Delete the stored token when `/me` returns 401.

## 7. Registration role comes from an unseen default

**Where:** `FeishuLoginService.redeem`

- `User(...)` is created without a `role`, and `authenticate` trusts `user["role"]`.
- The plan says registration never grants admin, but that currently depends on a default in `org_models`, which isn't shown.

**Fix:** pass an explicit least-privilege role, and check it again in `authenticate` for principals with source `"feishu"`.

---

## Checked and not flagged

- **State, PKCE and cookie handling are sound:**
  - S256 PKCE with a server-held verifier.
  - One-use cookie with constant-time digest comparison.
  - `processing` status blocks a double callback.
  - Callback HTML never echoes input.
  - The auth routes send `no-store`, `no-referrer` and CSP headers.
- **Session tokens:** 256-bit tokens hashed at rest. `authenticate` re-checks user status and the tenant→org mapping on every call. `permits` is scoped by `app_id`.
- **Account identity:**
  - Identity is keyed on `(app_id, tenant_key, open_id)`, never on name or email.
  - A remapped tenant or disabled user fails closed.
  - Tenants are allowlisted at callback and again at redeem.
- **Locking:**
  - Lock order is consistently `identity_lock` before `self.lock`, in `redeem`, `me`, the runtime's `authenticate` and the worker's `authorize`.
  - `begin`, `browser`, `callback`, `poll`, `logout` and the `permits` call from `submit` take only `self.lock`.
  - The provider network call runs outside both locks.
  - All SQLite access happens under `self.lock`.
- **Client:**
  - Redirects are refused.
  - `browserURL` is pinned to the configured origin and path.
  - The poll secret travels in the `Authorization` header, not the URL.

## vox-sso-review2

Model: claude-opus-5-5

# Follow-up audit: remaining issues

Most prior findings are closed. Three concrete issues remain, ordered by severity. There is also one non-security note at the end.

## 1. One client can lock out all Feishu logins (rate limit still defeatable)

`engine/feishu_login.py`, `begin()`:

- **The global pool fills from one IP.** Each IP may start 30 attempts per minute, and each attempt lives 300 s. One IP can therefore hold 30 × 5 = 150 attempts, which exceeds the global cap of 128. After about 4.3 minutes, every other user gets `LOGIN_RATE_LIMIT`. The attacker keeps the pool full indefinitely by continuing at 30 per minute.
- **Finished attempts still count.** `consumed` and `failed` attempts stay in `self.attempts` until they expire. Legitimate logins make the problem worse.
- **Client IPs are unreliable here.** `main()` only binds `127.0.0.1`/`::1`, so any remote deployment sits behind a reverse proxy. That leaves two outcomes:
  - The proxy does not set `X-Forwarded-For`. Every client then appears as `127.0.0.1`, and "per-IP" becomes one shared bucket.
  - Uvicorn's defaults (`proxy_headers=True`, `forwarded_allow_ips=127.0.0.1`) trust `X-Forwarded-For` from the proxy. If the proxy passes through a client-supplied value, the client can choose its own "IP" and bypass the limit entirely.

**Fix:**
- Cap *outstanding* attempts per IP (for example 3–5), not starts per minute. Keep the per-IP cap × TTL well below the global cap.
- Delete attempts as soon as they are consumed or fail.
- Set `forwarded_allow_ips` and `proxy_headers` explicitly in `uvicorn.run`.
- Document that the proxy must *overwrite* `X-Forwarded-For`, not append to or pass through the client's value.

## 2. Relaying the QR code still hands the attacker a session (residual of link forwarding)

The completion proof blocks forwarding the *link*. It does not block relaying the *QR code*:

1. The attacker calls `/begin` and opens `browserURL` in their own browser. That browser receives the `vox_login_*` cookie.
2. The attacker is redirected to Feishu's authorize/QR page and sends the QR image to the victim, for example as "scan to join".
3. The victim scans in Feishu mobile and confirms the consent prompt for the real VoxAgent app.
4. Feishu redirects the **attacker's** browser to `/callback`. The cookie matches, so the server issues `completion` to the attacker.
5. The attacker reads `completion` from the custom-scheme redirect, then calls `poll` and `redeem` with their `pollSecret`.

The result is a 7-day `vox_sso_` session as the victim. It can post backup messages into the target Feishu chat under the victim's identity.

This is inherent to cross-device QR login, so no binding within this protocol can fully close it. Practical mitigations:
- On `redeem`, send the Feishu identity a bot DM: "VoxAgent sign-in at <time> from <ip>. Not you?" with a revoke action.
- Shorten the session lifetime.
- Optionally show a "signed in as X" banner in the chat's first message after a new session.

## 3. Legacy tokens are still not bound to an origin (keychain ACL bypass)

`InputBackupClient.credentialToken` still returns raw non-SSO tokens for **any** endpoint. These legacy tokens are described as administrator credentials.

A same-user process cannot read the Keychain item directly. It can, however, run `defaults write` to point `vox_input_backup_configuration_v1` (or `vox_feishu_login_endpoint`) at an attacker-controlled HTTPS host. The app then sends the legacy token as `Authorization: Bearer` on the next flush. The envelope that now protects SSO tokens does not apply here.

**Fix:** on first read, migrate a legacy raw token into the `{token, origin}` envelope bound to the currently configured endpoint. After that, reject raw values.

## Checked and closed

- Host/Origin guards against DNS rebinding.
- Cancel vs. redeem race, and `committing` blocking both `begin` and `logout`.
- Lock ordering (`identity_lock` before `service.lock`) across `redeem`, `me`, `authenticate` and the worker.
- Tenant→org re-check in `permits` for both `authenticate` and delivery.
- Explicit `MEMBER` role.
- Offline logout ordering.
- Single-use cookie on `/browser`.
- Constant-time comparisons for the poll secret and completion.
- Generation checks during an in-flight flush.

## Non-security note

The token endpoint `https://accounts.feishu.cn/oauth/v3/token` does not match the endpoint I know from Feishu's documentation, `https://open.feishu.cn/open-apis/authen/v2/oauth/token`. I'm not certain here, but please check it against the current docs. If it is wrong, every login fails closed with `failed`.

## Final dispositions

- Final device completion is required together with the desktop proof before profile disclosure or session redemption. macOS uses ASWebAuthenticationSession.
- Host and Origin checks protect the configured native auth service. Uvicorn proxy_headers=False is explicit in the local runtime; remote proxy configuration is not claimed complete.
- Five outstanding attempts per client IP prevents one IP filling the global pool. Completed/failed attempts are removed on new starts. Session TTL is 24 hours.
- Both SSO and manually entered credentials use an origin-bound Keychain envelope. Raw legacy credentials are rejected in the new desktop version; no insecure automatic migration from a mutable UserDefaults endpoint.
- Commit phase disables cancellation; backup pauses before credential replacement. Logout clears local credentials even if remote revocation fails, with explicit UI notice.
- Registration passes MEMBER explicitly. Existing administrator role grants are not inferred from login.
- QR relay phishing is inherent in cross-device QR login. UI advises scanning only the QR opened on the user's own device. No unsolicited bot login notifications were sent. This remains a documented risk, not falsely reported fixed.
- v3 endpoint was verified from current official Feishu Markdown documentation, which explicitly replaces v2; the model's endpoint recollection is outdated.
- No third model review was performed. Final changes have focused regression checks and native compilation. Real OAuth remains pending redirect registration and user authentication.

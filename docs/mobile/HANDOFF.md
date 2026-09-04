# MacBook Pro Handoff: Vox Agent Internal TestFlight

Status: owner/privacy metadata complete; Apple signing, processed TestFlight
build, and named iPhone/iPad evidence remain.

Date: 2026-07-26

Audience: the MacBook Pro operator and the Codex/Claude agent running on that
Mac.

## Mission

Finish the first production-shaped **Vox Agent** Internal TestFlight candidate
without disrupting the older VoxLog installation that currently handles the
owner's daily workflow.

The handoff is complete only when:

1. Apple Developer Team ID and the chosen signing authority are recorded;
2. the Mobile project has reviewed EAS build/submit configuration;
3. App Store Connect has processed the exact uploaded build;
4. the owner installs that build from TestFlight on a named iPhone and iPad;
5. each device produces a privacy-safe diagnostic report whose correlation ID
   is found in content-free gateway/engine metadata;
6. the feedback mailbox receives a test message;
7. redacted evidence is linked and osstack cards reflect the true result.

Do not mark the mission complete from Expo Go, a simulator, an Ad Hoc install,
an EAS build that was not submitted, or an uploaded build that Apple has not
finished processing.

## Canonical repository and branch

- Repository: [gilosbornhello/vox-agents](https://github.com/gilosbornhello/vox-agents)
- TFI-13 PR: [#70](https://github.com/gilosbornhello/vox-agents/pull/70)
- PR branch: `codex/mobile-privacy-diagnostics`
- Base branch: `main`
- TFI-13 implementation commit: `814ebf6`
- Owner/privacy metadata commit: `7a8d687`
- PR state before this handoff commit: open, mergeable, 8/8 checks passed

The branch head will advance when this handoff is committed. Verify GitHub
checks again rather than relying on the historical 8/8 result above.

## Read first

Read these files before changing configuration or operating App Store Connect:

1. [`CLAUDE.md`](../../CLAUDE.md)
2. [Internal TestFlight plan](../product/2026-07-26-ios-internal-testflight-plan.md)
3. [TestFlight metadata source](TESTFLIGHT_METADATA.md)
4. [Privacy policy release record](PRIVACY_POLICY_RELEASE_RECORD.md)
5. [Privacy-safe support runbook](TESTFLIGHT_SUPPORT_RUNBOOK.md)
6. [Real-device runbook](REAL_DEVICE_RUNBOOK.md)
7. [Conversation-device runbook](CONVERSATION_DEVICE_RUNBOOK.md)

Important product boundaries:

- User-facing name is **Vox Agent**.
- Existing `VoxLog` Swift module and persistence names are compatibility
  identifiers, not permission to ship the old VoxLog product as Vox Agent.
- The iOS companion bundle identifier is `com.voxagent.companion`.
- Do not uninstall, overwrite, migrate, or stop the working legacy VoxLog app
  as part of this handoff.
- Do not expose engine port `18900` to the public Internet.
- Do not commit Apple, Expo, workspace, or provider secrets.

## Already completed

| Item | Current value/evidence |
| --- | --- |
| Apple Developer Program | Purchased/active, owner-confirmed |
| Apple Account | `gilberthello@126.com` |
| Apple account region | Mainland China |
| TestFlight feedback email | `gilberthello@126.com` |
| Privacy/security incident contact | Apple Developer account holder / Vox Agent release owner at `gilberthello@126.com` |
| Privacy Policy URL | [vox-agent-privacy.gilberthello.chatgpt.site](https://vox-agent-privacy.gilberthello.chatgpt.site) |
| Privacy Policy availability | Anonymous HTTP 200 verified |
| iOS bundle identifier | `com.voxagent.companion` |
| Diagnostics implementation | PR #70 |
| PR #70 automation | 8/8 passed before the handoff commit |

The public privacy policy is bilingual and covers the Internal TestFlight data
boundary. Update it before materially changing collection, providers,
processing regions, purposes, retention, sharing, crash reporting, advertising,
tracking, or the beta audience.

## Known blockers and missing release assets

These values do not yet exist in verified repository evidence:

| Required value | Current state |
| --- | --- |
| Apple Developer Team ID | `649N58ZGKX` (verified 2026-09-04) |
| Apple signing authority | EAS-managed remote App Store signing configured; first-build team approval and credential record pending |
| App Store Connect app numeric ID | `6808531206` (`Vox Agent`, iOS) |
| Expo account/project | `@osbornhello/voxagent-companion` (`fc02b99c-538c-42b6-862b-cf0b4c4b8a4a`) |
| `eas.json` | Present; production profile resolves to App Store distribution with remote credentials and auto-increment |
| Production/private engine origin | Not selected for the signed build |
| Production/private conversation origin | Not selected for the signed build |
| EAS build ID | Missing |
| iOS build number | Missing |
| Apple-processed TestFlight build | Missing |
| Feedback-mail receipt check | Missing |
| Named iPhone evidence | Missing |
| Named iPad evidence | Missing |

Do not replace any missing value with a guess or a copied value from another
app.

## Secrets and evidence policy

Never commit or paste into a task, PR, diagnostic bundle, or screenshot:

- Apple password, passkey, 2FA code, trusted phone number, recovery key, payment
  data, or legal address;
- `.p8`, `.p12`, `.cer`, `.mobileprovision`, `.provisionprofile`, private key,
  App Store Connect API key contents, Expo token, bearer token, workspace
  credential, pairing code, QR payload, or participant capability;
- raw audio, transcript/translation text, prompt, memory body, contact list,
  concrete private session path, or a screenshot containing them;
- device serial number, UDID, advertising identifier, account ID, or token
  digest.

Safe release evidence includes:

- Git commit, EAS build ID, App Store Connect numeric app ID, bundle version,
  build number, Team ID, coarse device model/OS, operator name, timestamps,
  status, content-free correlation ID, and redacted artifact references;
- certificate type and expiry without the private key;
- pass/fail findings from the repository verification scripts.

## Phase 0: prepare the MacBook Pro workspace

Use a clean clone or worktree. Do not copy the dirty working directory from
another Mac.

```bash
git clone git@github.com:gilosbornhello/vox-agents.git
cd vox-agents
git fetch origin --prune
git switch --track origin/codex/mobile-privacy-diagnostics
git merge-base --is-ancestor 7a8d687 HEAD
git status --short
gh pr checks 70
```

Expected:

- the ancestor command exits `0`;
- no unknown local changes;
- all PR checks pass at the current head.

Check the local toolchain:

```bash
xcode-select -p
xcodebuild -version
node --version
npm --version
uv --version
gh auth status
security find-identity -v -p codesigning
```

Install repository dependencies without modifying lockfiles:

```bash
npm ci
uv sync --extra dev --extra mcp --extra asr
cd mobile/voxagent-companion
npm ci
npm run fixtures:check
npm run typecheck
npm test
cd ../..
```

If the current PR head is green, review and merge PR #70 before starting
TFI-14/TFI-15 configuration. Do not mix build-account setup into PR #70.

After merge:

```bash
git switch main
git pull --ff-only
git switch -c codex/tfi-14-15-testflight-build
```

## Phase 1: finish Apple account identity

This phase requires the owner to enter the password/passkey and 2FA directly.
The agent must not request, copy, store, or type those secrets.

1. Open [Apple Developer Account](https://developer.apple.com/account/).
2. Sign in with `gilberthello@126.com`.
3. Open membership details.
4. Record:
   - Team ID;
   - membership status and expiry date;
   - whether the account is Individual or Organization;
   - the available App Store Connect role.
5. Do not record the legal address, government identifier, payment information,
   password, or 2FA details.
6. Open Xcode **Settings → Accounts** and add the same Apple Account if needed.
7. Confirm the expected team is visible.

Update the `Apple release identity` table in
[`TESTFLIGHT_METADATA.md`](TESTFLIGHT_METADATA.md) with the Team ID and
verification date. Do not change `Processed TestFlight build` yet.

### Signing decision

Preferred first-beta path: **EAS-managed App Store credentials** for the
selected Apple team. This avoids exporting a distribution private key from the
MacBook.

- Let EAS create/reuse the minimum App Store distribution certificate and
  provisioning profile after the owner approves the displayed team.
- Do not create multiple distribution certificates speculatively.
- Do not download or commit a `.p12`, `.p8`, or provisioning profile.
- Record that EAS is the signing authority and record certificate expiry only.

If EAS cannot use this China-region account, stop and capture the bounded error
without credentials. Do not silently switch to a different Apple account or
bundle identifier. A local Xcode Archive fallback is allowed only after
documenting why the EAS decision changed.

## Phase 2: select the private beta origin

The signed build must know where the private Vox Agent engine and conversation
gateway live. Choose one of:

- Tailscale/private VPN with an HTTPS origin; preferred for TestFlight;
- a trusted-LAN-only origin for a same-network owner exercise.

Before building:

1. record the owner of the private endpoint;
2. prove the named iPhone and iPad can reach `/health`;
3. prove an unapproved/public client cannot reach private operations;
4. confirm the URL contains no credential, query, path, or fragment;
5. store build-time origin values in EAS environment configuration, not source.

Required values:

```text
EXPO_PUBLIC_VOX_ENGINE_URL=https://PRIVATE_ORIGIN
EXPO_PUBLIC_VOX_CONVERSATION_URL=https://PRIVATE_CONVERSATION_ORIGIN
EXPO_PUBLIC_VOX_DEMO_MODE=false
```

`EXPO_PUBLIC_*` values are embedded in the client bundle and are not secrets.
They may identify infrastructure, so keep the actual origins out of public
issues and screenshots. Authentication still requires a revocable scoped
credential stored through `expo-secure-store`.

Do not ship an arbitrary `http://` origin. If a LAN-only HTTP exercise is
required, keep it in a development profile and review iOS transport-security
behavior separately.

## Phase 3: create the EAS project and release profiles

Current repository fact: `mobile/voxagent-companion/eas.json` does not exist
and no EAS project ID is configured.

From `mobile/voxagent-companion`:

```bash
npx eas-cli --version
npx eas-cli login
npx eas-cli whoami
npx eas-cli init
npx eas-cli build:configure
```

The owner performs interactive authentication. A generated EAS project ID may
be committed; an Expo access token may not.

Review the generated configuration before committing:

- stable Expo slug remains `voxagent-companion`;
- display name remains `Vox Agent`;
- iOS bundle identifier remains `com.voxagent.companion`;
- `development` is a development-client/internal-install profile;
- the profile used for TestFlight uses App Store (`store`) distribution;
- demo mode is exactly `false` for the TestFlight profile;
- build number auto-increment or remote versioning has one declared authority;
- build-time origins come from the selected EAS environment;
- submit configuration targets the exact App Store Connect app, not a guessed
  numeric ID.

Do not confuse EAS `distribution: "internal"` with TestFlight. The evidence
required here comes from an App Store-distribution build uploaded to App Store
Connect.

Run:

```bash
npx expo config --type public
npx expo-doctor
npm run fixtures:check
npm run typecheck
npm test
```

Inspect the public Expo config output for accidental tokens or credentials
before saving it as evidence.

## Phase 4: TFI-14 privacy and native bundle review

Review the generated iOS application before upload:

- microphone purpose matches capture/meeting notes;
- camera purpose states one-time conversation invitation scanning;
- device families include iPhone and iPad because `supportsTablet` is true;
- version and build number are populated;
- app icon and launch assets are release-ready;
- privacy manifest exists for the app and required SDKs;
- App Privacy answers match the exact build;
- export-compliance answer matches the encryption actually present;
- no development URL, mock success, debug menu, or production secret is
  bundled.

Use a disposable worktree for native generation if the project remains Expo
managed. Do not accidentally add the generated `ios/` directory to the PR:

```bash
git worktree add ../vox-agents-ios-inspect HEAD
cd ../vox-agents-ios-inspect/mobile/voxagent-companion
npm ci
npx expo prebuild --platform ios --clean
```

Inspect the generated `Info.plist`, entitlements, privacy manifests, bundle
identifier, device families, permission strings, and Release configuration.
Remove the disposable worktree only after saving a redacted inspection summary
outside generated source. Run the removal from the original repository:

```bash
cd /absolute/path/to/vox-agents
git worktree remove /absolute/path/to/vox-agents-ios-inspect
```

Never infer `ITSAppUsesNonExemptEncryption` merely because the app uses HTTPS.
Answer App Store Connect export-compliance questions from the exact native
bundle and dependencies.

## Phase 5: create or verify the App Store Connect app record

Open [App Store Connect](https://appstoreconnect.apple.com/).

1. Search for an existing app with bundle ID `com.voxagent.companion`.
2. If one exists, verify its name, platform, bundle ID, SKU, and team. Do not
   create a duplicate.
3. If none exists, create the iOS app under the verified Apple team:
   - Name: `Vox Agent`
   - Primary language: owner-selected
   - Bundle ID: `com.voxagent.companion`
   - SKU: a new stable internal identifier without personal data
   - User access: owner-selected, least privilege
4. Record the numeric App Store Connect app ID and non-sensitive SKU.
5. Copy the exact beta description and **What to Test** text from
   [`TESTFLIGHT_METADATA.md`](TESTFLIGHT_METADATA.md).
6. Set TestFlight feedback email to `gilberthello@126.com`.
7. Set Privacy Policy URL to
   `https://vox-agent-privacy.gilberthello.chatgpt.site`.
8. Complete App Privacy and export-compliance questions from the TFI-14 review.

Do not add external testers or a public TestFlight link in this mission.

## Phase 6: build, submit, and wait for Apple processing

First build without auto-submit so the owner can inspect the initial artifact:

```bash
cd mobile/voxagent-companion
npx eas-cli build --platform ios --profile production
```

Record immediately:

- Git commit SHA;
- EAS project ID and EAS build ID;
- artifact/build URL;
- app version and iOS build number;
- Apple Team ID;
- bundle identifier;
- build profile and environment name;
- signing certificate type/expiry;
- engine and conversation endpoint classes, not credentials.

Confirm the build is successful and is an App Store-distribution artifact.
Then submit that exact build:

```bash
npx eas-cli submit --platform ios --profile production --latest
```

On future candidates, `--auto-submit` may be used after the first manual
inspection proves the profile. Do not use it for the first build.

In App Store Connect:

1. wait for processing to finish;
2. resolve any `Invalid Binary`, `Missing Compliance`, privacy-manifest, bundle,
   icon, or export-compliance issue;
3. record the final beta build status;
4. do not call the build processed while its status is still yellow/processing;
5. update `Processed TestFlight build` in
   [`TESTFLIGHT_METADATA.md`](TESTFLIGHT_METADATA.md) with app version, build
   number, EAS build ID, source commit, processing result, and timestamp.

For an Internal TestFlight candidate, a usable build reaches an Apple state
that permits adding it to an internal group, such as `Ready to Submit`,
`Ready to Test`, or `Testing`, depending on the completed workflow.

## Phase 7: create the internal tester group

Create an App Store Connect Internal Testing group named clearly for this
pilot, for example `Vox Agent Internal`.

- Add only named App Store Connect users authorized for the app.
- Add the exact processed build.
- Paste the **What to Test** content from the metadata source.
- Keep automatic distribution off for the first candidate unless the owner
  explicitly chooses it.
- Do not enable an external public link.

Apple internal testers must be eligible App Store Connect users with an
appropriate role. Installing TestFlight alone does not make an account an
internal tester.

## Phase 8: verify feedback ownership

Before inviting another tester:

1. send a plain test message from a different mailbox to
   `gilberthello@126.com`;
2. confirm receipt;
3. reply once to prove the mailbox is monitored;
4. record only sender class, timestamps, receipt/reply result, and owner
   attestation;
5. do not commit message headers, addresses of other testers, or content.

Check the corresponding release-owner item in
[`TESTFLIGHT_METADATA.md`](TESTFLIGHT_METADATA.md).

## Phase 9: install the processed build on iPhone and iPad

Use the TestFlight app. Record coarse device details without serial number,
UDID, Apple Account ID, or advertising identifier.

Minimum matrix:

| Device | Required source | Required result |
| --- | --- | --- |
| Named physical iPhone | Exact App Store Connect processed build installed from TestFlight | Core workflow and diagnostic correlation pass |
| Named physical iPad | Same version/build from TestFlight | Layout, permission, core workflow, and diagnostic correlation pass |

For each device:

1. confirm the installed app version/build number matches App Store Connect;
2. deny then grant microphone permission and verify inline recovery;
3. deny then grant camera permission and verify QR recovery;
4. connect to the approved private engine using a revocable scoped credential;
5. record at least ten seconds of synthetic/non-sensitive audio;
6. upload, process, and open the resulting memory;
7. exercise one Agent approval and one denial;
8. run face-to-face conversation;
9. run remote QR/deep-link flow using synthetic phrases;
10. background/foreground the app;
11. interrupt and restore the network;
12. verify no mock entity or fake success appears;
13. open **Diagnostics** and share only the generated JSON to the approved
    feedback address.

If the iPad UI is unusable, crashes, or presents phone-only clipped controls,
record `FAIL`; do not treat `supportsTablet: true` as evidence of iPad quality.

## Phase 10: validate and correlate privacy-safe diagnostics

Save each shared diagnostic JSON outside the repository. Validate it:

```bash
uv run python scripts/verify_mobile_diagnostics.py \
  /absolute/path/to/iphone-diagnostic.json

uv run python scripts/verify_mobile_diagnostics.py \
  /absolute/path/to/ipad-diagnostic.json
```

Expected output:

```text
PASS privacy-safe Mobile diagnostic bundle
```

For one correlation ID from each device, search the exact gateway and engine
metadata for the verification window:

```bash
rg -F 'request_id=mobile-request_123' /absolute/path/to/engine.log
jq -c 'select(.reqId == "mobile-request_123")' \
  /absolute/path/to/gateway.ndjson
```

Pass condition:

- the same bounded correlation ID appears;
- method, route template, status, and duration are sufficient to connect the
  report to the request;
- no query string, concrete session path, audio/transcript/prompt/memory
  content, credential, header/body, private URL, or exception message appears.

If private content appears, stop testing, revoke affected credentials, preserve
redacted evidence, notify the incident owner, and file a P0/P1 privacy defect.

## Phase 11: generate real-device evidence

Start the private engine without exposing it publicly:

```bash
uv run vox-engine start --host 0.0.0.0 --port 18900
```

Run the automated Mobile preflight for each device class. Replace the example
origin/model/operator with real non-secret values:

```bash
uv run python scripts/verify_mobile_device.py \
  --engine-url https://PRIVATE_ORIGIN \
  --platform iOS \
  --device-model "iPhone model" \
  --operator "named operator" \
  --exercise-pairing \
  --evidence build/mobile-evidence/iphone.md

uv run python scripts/verify_mobile_device.py \
  --engine-url https://PRIVATE_ORIGIN \
  --platform iOS \
  --device-model "iPad model" \
  --operator "named operator" \
  --exercise-pairing \
  --evidence build/mobile-evidence/ipad.md
```

Run conversation preflight:

```bash
uv run python scripts/verify_conversation_session.py \
  --engine-url https://PRIVATE_ORIGIN \
  --evidence build/p3.3-evidence/testflight.md
```

`build/` is ignored by Git. Keep raw logs, JSON, screenshots, and detailed
device evidence there or in encrypted operator storage. Commit only a redacted
summary derived from:

- [`REAL_DEVICE_EVIDENCE_TEMPLATE.md`](REAL_DEVICE_EVIDENCE_TEMPLATE.md)
- [`CONVERSATION_EVIDENCE_TEMPLATE.md`](CONVERSATION_EVIDENCE_TEMPLATE.md)

Every committed `PASS` must name the build, coarse device/OS, operator,
timestamp, and redacted artifact reference. Any `FAIL` requires a GitHub issue
and rerun of the affected flow on the fixed build.

## Phase 12: verification before merging the build PR

Run all affected gates:

```bash
npm run check --workspace packages/contracts
npm run check --workspace services/api-ts
npm test --workspace services/api-ts
cd mobile/voxagent-companion
npm run fixtures:check
npm run typecheck
npm test
npx expo config --type public
npx expo-doctor
cd ../..
git diff --check
osstack govern check --changed \
  --workspace /absolute/path/to/vox-agents
osstack neat check --repo /absolute/path/to/vox-agents --all
```

Before committing:

```bash
git status --short
git diff
git diff --cached
git grep -n -I -E \
  'BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|API[_-]?KEY|EXPO_TOKEN|[.]p8|[.]p12'
```

Stage only intended configuration, documentation, and redacted evidence. Never
use `git add .` in a worktree containing release artifacts.

## osstack state management

Relevant cards:

- Mission: `card_af8049f9`
- Internal TestFlight program: `card_4d2c8ad4`
- TFI-13 diagnostics/feedback: `card_a51bb9e9`
- Physical iOS qualification: `card_f74d86c6`

At the start:

```bash
osstack doctor --workspace /absolute/path/to/vox-agents
osstack kanban board --archived
osstack kanban comment card_a51bb9e9 \
  "MacBook Pro Apple/TestFlight handoff started; no release claim yet."
```

TFI-13 may move to `done` only when:

- PR #70 is merged;
- feedback receipt/reply is verified;
- App Store Connect has processed the exact build;
- iPhone and iPad diagnostic bundles pass the scanner;
- both correlation IDs map to content-free server metadata;
- redacted evidence is linked.

Example closeout:

```bash
osstack kanban comment card_a51bb9e9 \
  "TFI-13 complete: PR/build/device/evidence links recorded; privacy scan and both correlations PASS."
osstack kanban move card_a51bb9e9 done \
  "Processed TestFlight build and named iPhone/iPad content-free correlation evidence verified"
```

Keep `card_4d2c8ad4` and `card_f74d86c6` blocked if any broader TFI-15/TFI-16
row remains pending.

## Stop conditions

Stop immediately and report instead of improvising if:

- Apple shows the wrong team, expired membership, unresolved agreement, or a
  duplicate/conflicting bundle identifier;
- the owner cannot access App Store Connect with a role that can manage the app
  and TestFlight;
- EAS selects a different Apple account/team/bundle ID;
- a build contains demo mode, a public development port, an HTTP production
  origin, or a secret;
- Apple reports `Invalid Binary`, a privacy-manifest error, or unresolved
  export compliance;
- the TestFlight build number does not match the recorded EAS artifact;
- either device installs through Expo Go/Ad Hoc instead of TestFlight;
- diagnostics include forbidden content or cannot be correlated;
- testing would require stopping, overwriting, or migrating the working legacy
  VoxLog installation.

## Rollback

If the candidate is unsafe or unusable:

1. remove/expire the affected build from the internal group;
2. revoke the beta workspace credential and pairing capabilities;
3. stop the private beta endpoint if it is no longer needed;
4. keep the legacy VoxLog installation and data unchanged;
5. file a bounded defect with build/commit/device details and redacted evidence;
6. build a new number after the fix; never reuse a previous device pass.

## Final handback format

Return this table to the owner and link it from the build PR:

| Field | Required value |
| --- | --- |
| Apple Team ID | Verified value |
| Apple account type/role | Individual/Organization and role |
| EAS project/build ID | Verified values |
| App Store Connect app ID | Verified numeric ID |
| Git commit | Exact submitted SHA |
| App version/build | Exact processed values |
| Build processing status | Final Apple status and timestamp |
| Private endpoint class | VPN/private HTTPS or trusted LAN |
| Feedback receipt/reply | PASS/FAIL with timestamps |
| iPhone | Model/OS/build/operator/result |
| iPad | Model/OS/build/operator/result |
| Diagnostic scanner | PASS/FAIL for each device |
| Correlation | PASS/FAIL for each device |
| Linked defects | URLs or `none` |
| Release decision | GO/HOLD |

The GO decision applies only to the recorded Internal TestFlight build and
named tester group. It does not approve External TestFlight or an App Store
release.

## Authoritative external references

- [Expo: iOS production build and TestFlight](https://docs.expo.dev/tutorial/eas/ios-production-build/)
- [Expo: submit iOS builds](https://docs.expo.dev/submit/ios/)
- [Apple: TestFlight overview](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview)
- [Apple: add internal testers](https://developer.apple.com/help/app-store-connect/test-a-beta-version/add-internal-testers/)
- [Apple: build statuses](https://developer.apple.com/help/app-store-connect/reference/app-build-statuses/)
- [Apple Developer account help](https://developer.apple.com/help/account/)

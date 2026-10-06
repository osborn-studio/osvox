# Scoped xcode → uuid 11.1.1 compatibility fix

## Change and boundary

The mobile manifest explicitly overrides only xcode's uuid dependency to 11.1.1.
The lockfile's resolved tarball and integrity match that release. xcode 3.0.1
normally declares ^7.0.3: this is a tested, parent-scoped range exception, not a
silent global override. No Expo/React Native/framework or native OS changes.

Official advisory GHSA-w5hq-g745-h8pq lists 11.1.1 as patched:
https://github.com/advisories/GHSA-w5hq-g745-h8pq . xcode only calls argument-less
uuid.v4(), so the known buffer/offset flaw was not shown reachable through this
consumer. Removing vulnerable dependency versions is hygiene, not proof of a
previously exploitable application flaw. Do not inflate removed moderate counts
into seven independent mitigated exploits.

## Actual affected-surface evidence

Two copied, disposable projects under ignored build/context-projects/uuid-prebuild
had synthetic names/bundle identifiers, real installed Expo 57.0.25/RN 0.86.0 and
the app's audio/camera/secure-store/status-bar/asset plugins. Separate install and
`CI=1 npx expo prebuild --platform ios --no-install` completed on each.
Read actual resolution with createRequire(xcode entry): baseline uuid 7.0.3
(dist/index.js), candidate 11.1.1 (dist/cjs/index.js); xcode 3.0.1 in both.
Logs: uuid-prebuild-baseline.log and uuid-prebuild-candidate.log. No signing,
CocoaPods/native compilation, credentials, real messages or device calls.

Both produced exactly 17 files. The committed read-only comparator checks equal
paths, byte-equal nonproject files, and a bijective mapping of every 24-hex ID
occurrence in project.pbxproj. Repeated references must map consistently, and two
original IDs cannot collapse to one. This avoids the earlier weak blanket-ID
normalization. All remaining project text is exact, including plugin output.
This is scoped generated-output parity, not complete native runtime acceptance.

Commands:

```sh
node scripts/verify_mobile_prebuild_parity.cjs \
  build/context-projects/uuid-prebuild/baseline/mobile/voxagent-companion/ios \
  build/context-projects/uuid-prebuild/candidate/mobile/voxagent-companion/ios
(cd mobile/voxagent-companion && npm ci && npm run typecheck && npm test && npm run fixtures:check)
```

`verify_mobile_xcode_uuid.cjs` now runs in existing security:regression before CI's
unchanged audit gate. It verifies actual CommonJS subpath exports, 1,000 unique
24-hex IDs, synthetic add-group/serialization/reparse, exact xcode version and
its declared uuid range. The lock must contain only xcode as a uuid consumer and
one uuid location. A new parent/hoisting/version fails and requires review.
xcode uses `.replace(/-/g, '')`, not the audit prompt's mistaken non-global
paraphrase. The script invokes real xcode, not an imitation of its algorithm.

Four isolated comparator tests accept valid bijective renaming and reject wrong
references, changed nonproject output and changed file inventories. They are
wired into security:regression. The script deletes only its own fresh synthetic
test directory, never app histories/outboxes or installed apps.

osstack task_6a9a0081 / run_a00ab73e-67f3-44eb-b18b-1d0089bc7402 passed clean
install, typecheck, 22 suites / 152 tests, pinned installer/brace/RSA/asset checks,
contract fixtures, actual Expo prebuild config extraction and audit readback.
Actual audit: zero moderate/low/critical, 16 high propagated entries remain;
uuid and source-map-js absent. This still FAILS the high-audit release gate.
Final guard/comparator changes passed task_b2e88cd5 /
run_b54fc6d0-bf35-474d-975d-d4e03e54a78f: actual 17-file parity, clean npm ci,
typecheck, 152 tests, four comparator refusal/acceptance scenarios and fixtures.
MOBILE-UUID-FINAL.json/md and mobile-uuid-final.log were independently read.

## Independent review and maintenance

uuid-scoped-sonnet.json records explicit/actual/canonical claude-sonnet-5-5,
firstParty, is_error false, substantive scoped static review. No confirmed blocker
in supplied diff/script. Its concerns about hoisting, parent drift and weak ID
normalization have been addressed above and independently rerun. It did not
execute tests or review subsequent guard code; no complete second audit claimed.
The package's 2028 v11 maintenance/deprecation horizon is a revisit trigger.

S00 remains BLOCKED by official unpatched braces/node-forge. Current version
removal plan is mobile-security-next-steps-2026-10-06.md; no waiver, downgrade,
fake version or silent framework fork. No PR merge, installed client, production
service or release changed by this increment. Private request crash recovery and
GUI/VoiceOver remain independent unfinished tasks.

# Mobile dependency release gate — refreshed 2026-10-06

## Implemented compatible fix

Mobile lockfile source-map-js 1.2.1 → 1.2.2, within postcss ^1.2.1.
No manifest override or framework change. Root lockfile already had this fix;
the separately installed mobile tree did not. Official advisory:
https://github.com/advisories/GHSA-68fv-2mgg-jv7q .

osstack task_00fc4f1d, run_3a482a44-6e19-40e0-98ca-64c01e817e89:
clean npm ci (postinstall defenses applied), typecheck, 22 suites / 152 tests,
4 isolated installer scenarios, brace/RSA regressions, Metro asset parser and
contract fixture check all passed. State and actual log independently read:
build/context-projects/MOBILE-SOURCE-MAP.{json,md}, mobile-source-map.log.
Audit JSON after install: 16 high propagated entries, 7 moderate; source-map-js
absent. This deliberately does NOT claim the unchanged high-audit gate passes.

## Current roots and exact dependency paths

Registry queries and installed npm explain were repeated today, not inherited
from October 4. Initial combined registry parser failed on a scalar JSON result;
separate version/dependencies queries subsequently completed for all eight
packages, stored in build/context-projects/mobile-registry-current.json.

| Root | Installed / current published latest | Installed parent path | Result |
| --- | --- | --- | --- |
| braces | 3.0.3 / 3.0.3 | Expo/React Native → Metro file-map → micromatch 4.0.8 (^3.0.3) | No official patched release |
| node-forge | 1.4.0 / 1.4.0 | Expo 57.0.25 → CLI 57.0.27 (^1.3.3); code-signing-certificates (^1.4.0 in current latest 0.0.7) | No official patched release |
| uuid (moderate) | 7.0.3 / patched candidate 11.1.1 | Expo config-plugins → xcode 3.0.1 (^7.0.3) | Candidate exceeds parent's declared major range; not silently overridden |

Official high advisories still say patched versions None:
https://github.com/advisories/GHSA-vfj7-8cjw-p6xm (updated Oct 2),
https://github.com/advisories/GHSA-86w9-cpqp-85rv (updated Oct 1).
They are two roots propagated into 16 entries, not 16 independent flaws.
Existing pinned local defenses reduce known exploit behavior but do not change
npm's vulnerable-version findings. Keep the gate and no-release status.

## Verified upgrade options, rather than repeated failing runs

- Expo 57.0.26 is a compatible candidate, but its CLI ^57.0.27 still depends on
  node-forge ^1.3.3, and its Metro chain still reaches braces. Upgrading just Expo
  cannot clear this gate; no unrelated patch churn implemented.
- Expo 58.0.0 is published, but CLI 58.0.9 still directly depends on node-forge
  ^1.3.3 and @expo/metro-file-map ^58.0.3 still uses micromatch ^4.0.4.
  Thus a major Expo migration is NOT a verified security solution. Its Node
  requirement is ^22.13.0 || ^24.3.0 || ^26.0.0 || >=27.0.0; native minimum OS
  requirements have not been verified. Do not invent device compatibility.
- React Native latest 0.87.1 and Metro latest 0.87.1 do not remove braces:
  metro-file-map 0.87.1 still requires micromatch ^4.0.4. Do not force Metro to a
  version inconsistent with Expo's full Metro family.
- npm's suggested Expo 44.0.6 / RN 0.72.17 are downgrades, not validated fixes for
  the current voice/QR/secure-store companion. Do not apply --force.

## uuid experiment and next compatibility gate

Official advisory: https://github.com/advisories/GHSA-w5hq-g745-h8pq .
Published uuid 11.1.1 exposes both require and import entry points. It is NOT
ESM-only. Disposable ignored fixture installed actual xcode 3.0.1 with a scoped
uuid 11.1.1 override: CommonJS resolution, 1,000 unique 24-character Xcode IDs,
add group, serialize and reparse passed. Actual fixture and install log are in
build/context-projects/uuid-experiment, uuid-experiment-install.log.
No production override or claim of native prebuild/device success.
Next independent increment: retain this as a committed regression; exercise
Expo iOS prebuild/plugin modifications against a copied synthetic project, then
clean install + Expo config + typecheck + all mobile tests + audit. Only adopt a
scoped xcode override if that affected-surface verification passes and review
accepts the parent-range exception. Do not globally override uuid across packages.

## Necessary dependency removal plan for the two high roots

A framework version bump alone is insufficient. Two explicit paths remain:

1. Preferred: upstream releases fixing braces recursive depth and forge ASN.1
   validation, within the existing parent ranges. Re-query on a material release
   change, update lock, remove only corresponding local patch entry after fresh
   regression evidence, run clean install/full mobile checks/audit, then update
   PRs 82–85. Exit condition: high/critical count zero without exceptions.
2. If upstream remains unavailable: separately review replacements in the *parent*
   libraries. Replace micromatch/braces call sites in both Metro and Expo file-map
   with a tested bounded matcher preserving extglobs/brace expansion/negative
   globs/watch roots. Replace forge in Expo CLI HTTPS/dev certificate and code
   signing paths with Node crypto/X509 or a maintained certificate toolkit,
   including all code-signing-certificates/devcert consumers. These are framework
   forks/migrations, not a safe application-level one-line override.

Before option 2 code adoption, prepare exact pinned parent patches, API parity
fixtures (globs, watcher discovery, certificate parsing/signing/verification),
Metro bundle/export + iOS/Android prebuild diffs, native build/device matrix,
rollback lockfiles and maintenance ownership. Product decision needed if losing
Expo Go, OTA code-signing, local HTTPS, or increasing minimum OS is proposed.
No such feature loss is approved or implemented. A fork/version rename must not
be used merely to make npm stop recognizing a vulnerable package.

## Remaining gates

PR82–85 were each draft/open at inspection, seven success and mobile-test failure.
No new actionable inline review on PR82. This increment is not merge approval,
installed-client release or production deployment. Private immutable request
recovery, GUI/VoiceOver, genuine device and signing gates remain independent work.

Actual Sonnet5.5 static review completed with canonical/modelUsage checked; it
found a real stringify escapeInvalid parity bug in the temporary depth patch.
Fixed omitted-parent semantics and added invalid-brace/AST regressions; final
osstack task_a537e85a / run_73c951e1-cfed-4100-b851-421c21fcd0cd independently
passed clean installation, typecheck, 152 tests, installer/security/asset regressions
and fixtures. Actual state and mobile-stringify.log were read back. See context-project-audits/mobile-current-disposition.md for scope
limits, rejected gate-exemption suggestions and unfinished crypto/inventory work.

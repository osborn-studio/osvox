# Verdict: NOT_QUALIFIED

This is a static read of the supplied code and logs. I ran nothing and did not see the three untracked receipt/manifest files. A zero `npm audit` and the 152 passing tests do not change the verdict, because `security:regression` still exits 1.

Preserved as unresolved owner decisions, with no change recommended here:
- **Omitted-NULL legacy positive.** `verify_mobile_candidate_attacks.cjs` still requires it and fails on it. Do not flip it to expected-reject or skip it.
- **Issuer-pair check is not trust.** `validateDevelopmentCertificateChain` is signature-pair consistency only. Nothing anchors the chain to Expo's root.
- **No production adoption.**

## Prior findings, status with source evidence

| Prior | Status | Evidence |
|---|---|---|
| Cache-read fail-open (M1/#1) | Fixed in code | `codesigning.js`: the cache validator now runs the shared chain check inside try/catch, and `Number.isFinite` rejects Invalid Date. |
| Response-policy tests (#2) | Mostly fixed | `online_csr.cjs` covers expired, future, missing-KU, missing-EKU and wrong-issuer with exact messages. Equal, reversed and NaN dates are untested. A bad response with a valid cache is untested. |
| M2 two parsers, M7 non-RSA | Fixed in code, no committed test | `main.js` parses `native.raw` and checks `asymmetricKeyType`. See F5. |
| Unmatched `assert.rejects` (#3) | Open in one script | The last `assert.rejects` in `verify_mobile_candidate_cli.cjs` has no matcher. `online_csr.cjs` is fixed. |
| Hardcoded dates (#4) | Open in one script | `verify_mobile_candidate_attacks.cjs` still uses `2026-01-01` to `2027-01-01`. |
| Network guard (#5) | Mostly fixed | fetch, net, tls and http are blocked, and stub hits plus a counter are asserted. There is no `require.cache` assertion. |
| Gate scope (#6) | Partly fixed | 16 critical copies are now hashed. See F3 for what is still missing. |
| Weak provenance oracles (#7) | Mostly fixed | Messages are exact, the lock hash is recomputed, and the nlink probe is isolated. See F4. |
| Builder (#8) | Partly fixed | sha512 and the `expected-artifacts.json` identity are now checked. The `integrity` values in that file match `frozen-manifest.json` for all five (compared by eye). Receipts are still bare exit codes. |
| Apple parsing (#9) | Fixed synthetically | The full CN/O/OU subject is covered, but only with a certificate built by the same library. |
| Stale-map concern for `@expo/metro-file-map` | Not applicable | The frozen manifest lists no `.map` files for that package. |
| M5 malformed DigestInfo | Fixed | The attack script covers extra element, wrong OID, trailing bytes, non-minimal DER, zero padding and short padding. |
| L1, M3, M6, key policy | Open | See F6 and F10. |
| B1, B2, B3 | Open | See F1 and F9. |

## Findings, prioritized

**F1 (High). The single gate conflates "known unresolved" with "attack regression".**
- Files: `verify_mobile_candidate_attacks.cjs` and the `&&` chain in `security:regression`.
- A thrown assertion and the omitted-NULL failure both exit 1. The chain stops there, so the installer, uuid and prebuild checks never run inside `security:regression`. They appear only in `shared-cache-additional-stages.json`.
- Fix without touching the positive: use a distinct exit code for the omitted-NULL result, and run all stages with an aggregate non-zero result.
- Mutation: make `canonical.verify` fail. It must be distinguishable from the omitted-NULL failure.

**F2 (High). The chain check is signature-only and its name overstates it.**
- File: `codesigning.js`, `validateDevelopmentCertificateChain`.
- It does not check that the intermediate is a CA or has keyCertSign. It does not check that the leaf's issuer name equals the intermediate's subject. It does not bind the leaf's custom-OID `appId,scopeKey` to `easProjectId` or `scopeKey`.
- Mutation: return a leaf signed by key K plus a non-CA intermediate with an unrelated subject and the same key. It passes today.
- Fix: rename the function to state issuer-pair scope. Add name chaining and the CA check only after capturing a genuine public Expo response, so a real chain is not rejected.

**F3 (High). The provenance gate misses code on the signing path.**
- File: `provenance.cjs`.
- `node_modules/tsyringe` is absent from `criticalDependencies`; only its nested `tslib` is listed. `@peculiar/x509` uses tsyringe.
- Mutation: edit `node_modules/tsyringe/dist/cjs/index.js`. The gate passes.
- Legacy detection is by `package.json` name only, so a `node_modules/node-forge` directory whose package.json says another name passes. Dot-directories are skipped. Ancestor `node_modules` directories that Node resolution would reach are never scanned.
- Fix: derive the critical set from `npm ls --all --json` under the two cert packages and assert the sets are equal. Also detect legacy packages by directory name.

**F4 (Medium). Pins are unreconciled and partly self-referential.**
- `legacy-oracle-dispatch.patch` pins `5c0c2381…` for `security/candidate-provenance.json`. `verify_mobile_candidate_provenance.cjs` pins `0f1c1146…` for `frozen-manifest.json`.
- Both cannot pin the same bytes. I cannot tell from the material whether these are different files or one literal is stale.
- `verify_mobile_candidate_provenance_tests.cjs` derives its digest from disk. No test checks either literal against the manifest.
- The 'critical dependency inventory mismatch' branch is untested.
- Mutation: edit `frozen-manifest.json` and update only one pin.

**F5 (Medium). Source fixes with no committed test.**
- Mutation: delete the `asymmetricKeyType !== 'rsa'` check, the Invalid Date check in `validateSelfSignedCertificate`, or the `notAfter > notBefore` check in `generateSelfSignedCodeSigningCertificate`. No supplied script fails.
- Fix: commit negatives for non-RSA key, Invalid Date, and equal or reversed range.

**F6 (Medium). Matcher shim bug (L1), still unfixed.**
- Files: `metro0844.patch`, `metro0845.patch`, `expo5703.patch`.
- `[].concat(list).some(picomatch(...))` passes the array index as `returnObject`. micromatch wraps it as `item => isMatch(item)`.
- It is latent because `relativePath` is a single string.
- Mutation: `includedByGlob('f',['*.js'],false,['a.txt','b.js'])` would wrongly pass.
- Fixing it changes every hash, so batch it with F3, F4 and F7.

**F7 (Medium). Patch artifacts are not verified or reproducible.**
- `.patch` files are display copies of `source-patches.json`, and nothing compares them. Mutation: edit a `.patch`; nothing fails.
- `legacy-oracle-dispatch.patch` embeds an absolute local path on its `b/` side, so it will not apply in a clean clone.
- `frozen-manifest.json` `resolved` values are `file:../../../repro-cache-1/…`, which depends on an out-of-repo layout.
- The builder records Python/node/npm versions but does not enforce them. `extractall(filter='data')` needs Python 3.11.4 or later.

**F8 (Medium). Evidence is not reviewable yet.**
- `shared-cache-clean-clone-receipts.json`, its `.log` and the Sonnet input manifest are untracked.
- `shared-cache-additional-stages.json` has no hashes, versions or log paths.
- The three-family `FallbackWatcher` run is not in the shared-cache stage list.
- Do not count the clean-clone claim for the latest bytes until the receipts are committed and read.

**F9 (Medium). The omitted-NULL exposure is narrower than "any certificate" from the code, but unproven for real issuers.**
- `verify` on external bytes occurs only in `validateSelfSignedCertificate` (user-supplied project certificate) and in `leaf.verify(intermediate)` (server response).
- Genuine Expo responses were never exercised, so "no impact" cannot be claimed.
- B3 also remains: external callers of the three now-async exports.

**F10 (Low).**
- **Serial numbers.** Neither `X509CertificateGenerator` call sets a serial number, and no test checks that two issued certificates differ. The Forge original used random 9 bytes. Check what `@peculiar/x509` 2.1.0 defaults to.
- **PEM normalization.** `convertCertificateToCertificatePEM` returns the raw input. Validation parses only the first certificate, but the raw string is cached and served. Mutation: append junk or a second block to a chain PEM.
- **Issuer key.** `generateDevelopmentCertificateFromCSR` does not check that `key` matches `issuer.publicKey`.
- **Duplicate extensions.** There is no duplicate or unknown-critical extension rejection (M3).
- **Shipped upstream tests.** The cert package's `build/__tests__` are untouched and never run against the fork (M6).
- **Symlinked prefix.** `realpathSync(base)!==base` and the test's `startsWith(repo/build)` check fail closed on a symlinked prefix such as `~/Developer`.
- **Matcher timing.** There is no per-case time bound in the matcher tests beyond the 20-second dispatch timeout.

## Minimum next batch

1. Fix F3, F4, F6 and the F5 tests in one source change. This invalidates every pin, so regenerate the artifacts once.
2. Add the F1 exit-code split and the F2 rename.
3. Commit the receipts with hashes and tool versions (F8).
4. Record the omitted-NULL owner decision separately.
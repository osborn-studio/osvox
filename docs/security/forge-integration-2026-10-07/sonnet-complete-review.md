# Review: five private Expo/Metro parent forks

**Verdict: the full release gate does not qualify.** `typed-security` exits 1, the optional-NULL decision is open, and no test executes the changed signing callers. A zero `npm audit` says nothing about the replacements: the forks carry upstream version numbers, and audit cannot judge private tarballs or the correctness of what replaced the flagged code.

## Blockers

**B1. Full security suite fails (High).**
- `security:regression` → `verify_mobile_dependency_defenses` still imports the removed braces/forge.
- Passing Vitest, tsc and prebuild do not substitute for it.
- Remedy: replace the legacy oracles with candidate tests (items B2, B4, B6 and M5) and require exit 0.
- `additional-stage-receipts.json` still shows `typed-installer-legacy` exit 1. It predates the fixture repair, so a fresh receipt is needed.

**B2. Optional-NULL decision (High, needs an owner decision).**
- Evidence: Node and PKI.js both reject omitted-NULL (`pki-check.log`), and RFC 8017 §9.2 requires NULL when encoding DigestInfo.
- My recommendation is to adopt strict verification. Record it in a decision doc and turn the legacy positive fixture into an explicit expected-reject "behavior change" test.
- Do not relax the verifier, since that reopens the ambiguity class of the original attack.
- The in-repo signer is Node (`signBufferRSASHA256AndVerify`) and emits NULL. I could not verify from the files whether any other signer emits omitted-NULL.

**B3. Async API break with unenumerated callers (High).**
- `generateCSR`, `generateSelfSignedCodeSigningCertificate` and `generateDevelopmentCertificateFromCSR` in `@expo/code-signing-certificates/build/main.js` went from sync to Promise.
- Only `@expo/cli`'s `codesigning.js` is shown, and it awaits `generateCSR` correctly.
- Untyped JS dependents (for example an `expo-updates` codesigning CLI, if present) would receive a Promise silently, so `cert.pem` would be `undefined` with no throw.
- The tsc consumer probe covers only the app's own TypeScript.
- Remedy: run `npm ls @expo/code-signing-certificates --all`, grep every dependent for these three calls, and publish the fork under a distinct version.

**B4. Changed callers are never executed (High).**
- `expo prebuild --no-install` never touches `getCodeSigningInfoAsync`, `signManifestString` or `resolveCertificateSigningInfoAsync`.
- The receipt argv is bare `expo`, which is PATH-resolved. It may not have used the forked `@expo/cli` at all.
- Remedy: add tests that run `node_modules/.bin/expo` with a stub `security` binary on PATH printing a synthetic PEM, and that call `getCodeSigningInfoAsync` and `signManifestString` end to end.
- Include a corrupted-cache case: `validateStoredDevelopmentExpoRootCertificateCodeSigningInfo` is called outside any try/catch, so a bad cached PEM hard-fails.

**B5. Provenance is not reproducible (High).**
- The tarballs live outside the repo (`file:../../../typed-packs/…`, `metro-parent-experiment/…`), so a clean clone cannot run `npm ci`.
- No upstream tarball hash or reviewable patch is recorded.
- `main.js` is a wholesale hand-written single-line rewrite of build output with no source and no source maps.
- Remedy: commit patch files plus upstream integrity, build deterministically, and publish to a private registry with a `-vox.N` suffix.

**B6. Gate tests are not committed or runnable (High).**
- The six negative cases and the three filesystem probes are only described in the README.
- `replacement-attacks.cjs` resolves `app/mobile/...` relative to `docs/security/…`, where that directory does not exist. It either fails or silently resolves a different `picomatch`.
- Remedy: add committed tests in `security:regression` that exercise `candidate-guard.cjs` `verify()` via its injectable `read` parameter plus temp-dir fixtures.

## Medium

- **M1. Date checks fail open.**
  - `validateSelfSignedCertificate` in `main.js` and `validateStoredDevelopmentExpoRootCertificateCodeSigningInfo` in `codesigning.js` use `notBefore > now || notAfter < now`.
  - An Invalid Date makes both comparisons false, so the certificate is accepted.
  - Remedy: use `!(nb <= now && now <= na)` and prefer `validFromDate`/`validToDate`.
- **M2. Two parsers for one certificate.**
  - `convertCertificatePEMToCertificate` builds `native` (OpenSSL) and `parsed` (@peculiar) from the same PEM string.
  - Validity, issuer and key come from `native`. Key usage, extended key usage and subject fields come from `parsed`.
  - Remedy: build `parsed` from `native.raw`.
- **M3. Unknown critical extensions are not rejected.**
  - There is no policy anywhere and no test. `getExtension` finds only the first match, so duplicate extensions are unhandled.
  - This is low risk for a self-signed own certificate and would be High if chains from untrusted sources are ever validated.
  - Remedy: reject unknown critical extensions and duplicates, and add tests.
- **M4. The guard only checks the lockfile for legacy packages.**
  - `walk` skips nested `node_modules`, so a vendored or hoisted braces/micromatch/forge on disk is not detected.
  - Remedy: scan the real tree for those package names.
- **M5. Attack coverage is thin.**
  - Only extra-nested-element is covered.
  - The canonical-valid and omitted-NULL cases are recorded but not asserted, and matcher results are not asserted either.
  - Missing cases: trailing bytes, short or zero-containing padding, non-minimal DER length, and wrong hash OID.
  - Matcher tests use adversarial patterns, but patterns come from trusted config. Long adversarial paths are the realistic input.
- **M6. Upstream tests were not run against the fork.** `build/__tests__/main-test.js` ships in the tarball, but no receipt shows it running against the rewritten `main.js`.
- **M7. `signBufferRSASHA256AndVerify` accepts non-RSA keys.** Remedy: assert `key.asymmetricKeyType === 'rsa'`.
- **M8. Types diverge from forge.** `Certificate` is now a custom interface. Forge-specific fields (`serialNumber`, `issuer`, `extensions`) break for any consumer using them.

## Low

- **L1. Shim arity bug in the shared matcher shim.** In `includedByGlob`'s `_micromatch.default.some`, `[].concat(list).some(picomatch(p, o))` passes the array index as picomatch's `returnObject` argument.
  - With a list of two or more items, non-matches return a truthy object, which is a false positive.
  - It is unreachable today because `relativePath` is a single string.
  - Fix: `.some(s => m(s))`.
- **L2. Manifest shape mismatch.** `typed-five-parent-manifest.json` uses `installedPath` and package-relative keys, while the guard reads `p.path` and root-relative keys. I assume the pinned `candidate-provenance.json` is a transformed file that I did not see.
- **L3. Guard portability.** `realpathSync(base) !== base` falsely rejects callers that pass a symlinked prefix (macOS `/var` → `/private/var`). Windows separators also break the manifest key comparison.
- **L4. Vendored forge fixtures.** Vendoring node-forge test fixtures needs license notices (BSD-3-Clause OR GPL-2.0).

## Three matchers

- The two `metro-file-map` copies (0.84.4 and 0.84.5) have the identical `src/watchers/common.js` SHA in the manifest (`e60114d3…`).
- `@expo/metro-file-map` is a separate compiled file with the same shim.
- All three share the L1 arity bug.
- Otherwise the shim matches micromatch's `some` for `dot` and string inputs.
- I saw the 0.84.4 and `@expo` sources. I was shown the 0.84.4 file twice and never the 0.84.5 copy.
- I could not see any `package.json`, so I cannot confirm `picomatch` is declared as a dependency in each fork rather than resolved by hoisting.

## Maintenance

Five hand-edited same-version forks revert silently on any `expo` or `metro` bump unless overrides pin them. Before keeping all five, check whether current upstream releases have already dropped micromatch and forge.

## What looks sound

- The self-signed check still catches a mismatched private key through its extra `createPublicKey(privateKey)` comparison, which compensates for the tautological key pair the CLI passes.
- The guard fails closed, and its pinned manifest digest is checked before the manifest is parsed.
- Extra nested DigestInfo elements are rejected.

## Limits

- This is a static read of the pasted excerpts, with no tools or network. I did not recompute any hash or run any test.
- I did not see:
  - the pinned `candidate-provenance.json`
  - `patch_mobile_dependencies.cjs` in full
  - the legacy defense tests
  - any stage logs
  - any `package.json`
  - the CLI diffs, so I cannot tell which `@expo/cli` lines changed
- Device, Windows, Watchman and native paths are out of scope here.
- The two untracked evidence files (`sonnet-complete-input-manifest.json` and `sonnet-complete-input-sha256.txt`) should be committed or discarded before any gate claim.

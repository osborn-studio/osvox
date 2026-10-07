# Review: frozen code delta, five private Expo/Metro parent replacements

**Verdict: not qualified, and nothing here supports release approval.** The delta closes several earlier findings in code. It also leaves one prior finding half-fixed, and several of the new tests would still pass if the defense they target were removed. This is a static read only. I recomputed no hash and ran nothing. I did not see the `.patch` files, `frozen-manifest.json`, `security/legacy-defense-fixtures`, the isolated installer, or any logs.

## Closure evidence (accepted, with scope)

- **M2, two parsers:** closed in code. `convertCertificatePEMToCertificate` now builds `parsed` from `native.raw`.
- **M7, non-RSA keys:** closed in code. `signBufferRSASHA256AndVerify` checks both key types.
- **Date checks in the cert library:** `validateSelfSignedCertificate` and the generator now fail closed, and the generator rejects equal or reversed ranges.
- **Response checks in `fetchAndCacheNewDevelopmentCodeSigningInfoAsync`:** they run before `setAsync`. The order is visible in the code, and the two rejection cases leave the cache bytes and write count unchanged.
- **B4, changed callers never executed:** partly closed. Two scripts now run the forked CLI's `getCodeSigningInfoAsync`, `signManifestString`, `resolveCertificateSigningInfoAsync` and the online CSR path, resolved through `expo`. Account and API access is stubbed.
- **B6, gate tests not committed:** the tests are now committed, but see the discrimination problems below.
- **picomatch declaration:** the `package.json` text shows `picomatch: 2.3.2` declared in the three matcher parents and in the cert package.
- **B5, provenance:** the patch data, pre/post hashes, and the builder's archive and path checks are real. The clean-clone reproduction is local only.

## Remaining defects

### Medium

1. **`codesigning.js` (CLI fork): the stored-cache validator is still fail-open.**
   - `validateStoredDevelopmentExpoRootCertificateCodeSigningInfo` still uses `notBefore > now || notAfter < now`. My earlier M1 named this function. An Invalid Date passes.
   - The cache-read path also never checks that the private key matches `certificateChain[0]`, the issuer signature, or the key usage policy. The fetch path now checks all of these, but the cache is the file at rest.
   - A corrupt PEM in an otherwise valid cache throws outside the try/catch, so it blocks `expo start` instead of acting as a cache miss. Both scripts assert this hard failure as the desired behavior.
   - Remedy:
     - Extract one `assertDevelopmentChain(chain, privateKeyPEM, now)` using `!(nb<=now && now<=na)`.
     - Call it from both the fetch path and the cache-read path.
     - Treat a cache-read failure as a miss and return `null`.
     - Add positive and negative cached-path tests.

2. **`verify_mobile_candidate_online_csr.cjs`: most of the new policy is never executed.**
   - Only invalid PEM and wrong key are covered. The wrong-key case throws before any policy check.
   - Not covered: expired, not-yet-valid or Invalid Date certificates, missing keyUsage or EKU, a leaf not signed by the intermediate, and the invalid-response-with-valid-cache fallback (which only logs a warning).
   - Remedy: add those cases and inject the clock into the validator.

3. **Both CLI scripts: `assert.rejects` has no matcher at three sites.** Any error passes, including a wiring mistake. Remedy: match the expected message or code.

4. **Both CLI scripts: hard-coded `2026-01-01`..`2027-01-01` validity.** The issuer and signing certificates expire on 2027-01-01, so the tests fail then. Remedy: derive both dates from `Date.now()`.

5. **`verify_mobile_candidate_online_csr.cjs`: the "real network forbidden" guard does not work.**
   - It patches `http.request` and `https.request`, which global `fetch` and undici bypass.
   - "No network" therefore depends entirely on the specifier-keyed stubs matching. A renamed import loads the real module.
   - Remedy:
     - Stub `globalThis.fetch` and `net` connect.
     - Assert each stub was hit.
     - Assert that no real `../api/*` module appears in `require.cache`.

6. **`provenance.cjs`: the gate pins only the five parents.**
   - `walk` skips nested `node_modules`, and `scan` skips dot-directories.
   - Legacy detection is by `package.json` name only, so a renamed or vendored copy is missed.
   - The code now on the security path (`picomatch`, `@peculiar/x509`, `asn1`, `reflect-metadata`) is never compared with lock integrity.
   - Remedy: hash that critical set or verify the full tree against the lock, and detect legacy packages by directory name as well.
   - Also state plainly that this is drift detection, not tamper resistance.

7. **`verify_mobile_candidate_provenance_tests.cjs`: weak oracles.**
   - `/parent file/` matches all three filesystem messages. Removing the `nlink` defense would still pass, because the probe file becomes an "extra" file.
   - The `version='999'` case trips the earlier lock-hash check, so the per-parent lock check is never reached.
   - The test pins the digest from disk, so the literal `5c0c2381…` in the real CLI is never compared with the manifest. The boundary receipts do not run that CLI.
   - The pin and the manifest live in the same commit, so the pin is not independent.
   - Remedy:
     - Match exact messages.
     - Test the per-parent check with a manifest whose `lockSHA256` is recomputed.
     - Add the real CLI as a receipt stage.
     - Require review ownership on both files.

8. **`build_mobile_security_candidates.py` and `clean-clone-stage-receipts.json`.**
   - `upstreamIntegrity` (sha512) is recorded but never verified.
   - Builder output is not compared with lock integrity or the frozen manifest.
   - The receipt is two booleans, with no hashes, tool versions or logs, unlike the boundary receipts.
   - `.tgz` bytes can differ across npm or zlib versions.
   - `filter='data'` needs Python 3.11.4 or later.
   - Remedy:
     - Check sha512.
     - Emit and check an expected-artifact list against the lock.
     - Record node, npm and python versions.
     - Fall back to comparing unpacked file hashes.

9. **Apple parsing coverage (`verify_mobile_candidate_cli.cjs`).**
   - The test covers CN and a missing O. The positive `appleTeamName` and `appleTeamId` path is never run.
   - No Apple-shaped subject is parsed.
   - The new `native`/`parsed` pairing is untested on real certificate shapes.
   - Remedy: add a full-subject fixture built with `@peculiar/x509`, plus a public Apple Development certificate if one is available.

10. **Evidence staleness.** The rebuilt-artifact receipts omit prebuild, the three watcher families, the uuid verifier and the install-defense regression. Those receipts belong to earlier artifacts and should not be relabeled. Re-run or mark them. The post-review M1, M2 and M7 checks and the validity negatives are also not in any committed script, so the rebuilt artifacts have no repeatable test for them.

### Low

- **L1 is still unfixed in all three matcher shims.** `[].concat(list).some(picomatch(p,o))` passes the array index as `returnObject`, which is a false positive for a list of two or more items. It is unreachable today because `relativePath` is a single string. Fix: `.some(s=>m(s))`. micromatch wraps its callback this way, so the shim is not equivalent to micromatch `some`. This is cheap but cascades through every hash.
- **Key policy is thin.**
  - There is no modulus floor, no signature-hash allow-list, no unknown-critical or duplicate-extension rejection (M3), and no binding of the leaf's custom-OID `appId,scopeKey` to the project.
  - `generateDevelopmentCertificateFromCSR` issues for any CSR key type or size and never checks that `key` matches `issuer.publicKey`.
- **`provenance.cjs`: `realpathSync(base)!==base` false-rejects symlinked prefixes.** `~/Developer` is a symlink in this environment, and the test's `startsWith(repo/build)` check fails the same way. Windows separators also break the key comparison. Fix: realpath the root once and normalize to `/`.
- **`source-patches.json` loose ends.**
  - `@expo/metro-file-map` drops the `//# sourceMappingURL` line but never deletes `build/watchers/common.js.map`, while the cert and CLI patches do delete their maps. A stale map may ship.
  - `@types/micromatch` is still a devDependency there.
  - `metro-file-map` 0.84.5's repository URL is `react/metro`, against `facebook/metro` in 0.84.4. Confirm that is upstream's value and not an edit.
  - Whole-file one-line `afterText` for `main.js` is hard to review. Format it before the freeze.
- **L4 (fixture licensing) and M3, M5, M6, M8 from the prior audit are untouched.** M5 means no committed trailing-bytes, short or zero padding, non-minimal DER length or wrong hash OID cases. M6 means the upstream tests were never run against the fork. M8 means the forge-shaped types still diverge.

## Open gates, unchanged

- **B1:** `security:regression` exits 1 because the legacy dependency oracle has not been migrated.
- **B2:** the omitted-NULL decision is open. My recommendation stands: strict canonical-only verification, with the legacy positive turned into an expected-reject behavior-change test in a decision doc. The practical exposure looks narrow, since Node verification is only used on the self-signature and the leaf-by-intermediate check. Certificates from non-canonical issuers would be the casualty.
- **B3:** the runtime importers inside the installed graph are enumerated, but external downstream callers of the three now-async exports are not.

## Not defects in code, but not closed

- **Compatibility:**
  - The response policy was only exercised against certificates the same fork issued. Genuine server-issued leaf and intermediate encodings are unproven, so the strict check could reject real responses.
  - If a valid cache exists the CLI falls back to it, and with no cache the CLI now fails where it used to work.
  - Capture a public leaf and intermediate response as a fixture with an injectable clock.
- **Trust:** the response check is a consistency check, not authentication. A hostile API could mint its own intermediate and sign a leaf over your CSR key, and it would pass every check. Expo Go's embedded root remains the only trust anchor.
- **Audit and mocks:** zero `npm audit` cannot judge same-version private tarballs. Passing runs use stubbed account and API calls.
- **Native, device and Watchman:** nothing here covers them.
- **Maintenance:**
  - Five same-version private forks, with `^57.0.3` and `^0.0.6` ranges in the CLI that an update could satisfy from upstream.
  - There is no version identity or ownership (`-vox.N`), and no automation yet that applies or refreshes the patches.

## Minimal order of work

1. Fix items 1, 4, 7 and L1 in one source batch. Any `afterText` change regenerates every patch hash, tarball, lock, frozen manifest and the literal pin, and the earlier Sonnet audit will not cover the new bytes.
2. Add the missing negatives from items 2, 3 and 9, and stub network access at `fetch` and `net`.
3. Wire the committed scripts and the real pinned-digest CLI into `security:regression`.
4. Add builder-to-lock verification and a receipt that carries hashes and tool versions.
5. Re-run the stages named in item 10 against the final artifacts.
6. Take the owner decision on B2 and complete the migration for B1.

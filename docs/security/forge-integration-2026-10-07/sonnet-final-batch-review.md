# Verdict: NOT QUALIFIED (static code review, nothing executed)

F1, F3, F4, F5 and F6 are fixed in code and backed by retained logs. F7 is only partly fixed. `security:regression` is still nonzero by design (safety exit 2, omitted-NULL compatibility positive unresolved). Zero audit and 152 passing business tests don't change that. The three untracked files (`batch-clean-clone-receipts.json`, `batch-clean-clone.log`, `sonnet-final-batch-input-manifest.json`) were not supplied, so I can't credit clean-clone replay of these exact bytes.

Preserved as unresolved owner decisions, with no change proposed:
- The omitted-NULL positive is still required, and attacks still exits 2 on it.
- The aggregate exit stays 2.
- There is no production adoption.

## F1, F3–F7 status

| Fix | Status | Evidence |
|---|---|---|
| **F1** exit-code split | Fixed | `attacks.cjs` sets `exitCode=2` only on the final omitted-NULL check, and its catch handler sets 1. `safety.cjs` runs all five stages. `batch-safety.log` shows provenance=0, attacks=2, installer, uuid and prebuild=0, with `attackRegression:false` and `unresolvedCompatibility:true`. `gate_mutations` replaces the canonical assert and expects exit 1, with baseline at 2. The log is PASS, and its SHA matches the receipt. |
| **F3** gate scope | Fixed, bounded | The critical closure is derived from lock resolution and compared to the pinned `criticalDependencyClosure`. `tsyringe` and its nested `tslib@1.14.1` are now hashed. Legacy detection also matches directory name, and dot-directories containing a `package.json` are rejected. The provenance log shows 15 negatives passing, including renamed `node-forge`, hidden, and extra critical copy. |
| **F4** pins | Fixed | The `4dbf8afc…` literal is identical in `provenance.cjs`'s entrypoint and the dispatch patch. The gate passes at baseline, so the literal matches the manifest bytes. An appended newline gives "manifest provenance mismatch". The "critical dependency inventory mismatch" branch is now tested. The metadata probe uses a consistent lock digest, so it reaches "parent provenance mismatch". |
| **F5** source-fix tests | Fixed | `attacks.cjs` now covers: |
| | | - an EC key, which must match `/RSA/` and so distinguishes the guard from the generic verify failure; |
| | | - NaN `notBefore`; |
| | | - equal, reversed and NaN validity ranges on generation; |
| | | - serial numbers differing between two certificates. |
| | | Dates are now dynamic. All of these run before the final JSON line, which `batch-safety.log` shows. |
| **F6** matcher shim | Fixed | The wrapper `item => picomatch(...)(item)` is in all three patches, so the index is no longer passed as `returnObject`. It matches `micromatch.some` semantics. The log shows 21 checks, including array inputs in all three families. |
| **F7** patches and builder | Partial | The builder now regenerates the diff from `source-patches.json` and compares it to the `.patch` file. It checks SHA-512 and the artifact pins. The harness mutates all three, and the builder log is PASS. The absolute path is gone from the dispatch patch. The residual gaps are open items 1 and 2 below. |

## Open implementation flaws (minimal fixes)

1. **Artifact identity is toolchain-dependent.**
   - The builder records Python, node and npm versions but never enforces them, while `expected-artifacts.json` pins the `.tgz` sha256, which depends on npm and zlib output.
   - Fix: fail on a version mismatch, or pin the content-file inventory (already in the manifest) and treat the tgz hash as informational.
2. **Review patches are display-only, and the manifest depends on an out-of-repo layout.**
   - `difflib` omits no-newline markers, so you get lines like `-}+}` and `-//# sourceMappingURL…--- a/…`. These patches can't be applied with `git apply`.
   - `frozen-manifest.json` `resolved` is `file:../../../repro-batch-final/…`.
3. **The dispatch patch is unexercised in this batch.**
   - It reads `security/candidate-provenance.json` and `./candidate-provenance.cjs`. The repo files are `security/mobile-candidate/frozen-manifest.json` and `provenance.cjs`, so the patch is correct only in another branch layout.
   - No batch stage runs it.
   - `safety.cjs` stages 3–5 resolve to the fixture's `../../scripts/*`, which are not hash-pinned.
4. **Chain-date negatives are missing.**
   - `isFinite` is load-bearing in `validateDevelopmentCertificateChain`: with NaN dates, every other comparison is false and the check passes.
   - Equal, reversed and NaN dates are untested for responses and cache reads.
   - In `validateSelfSignedCertificate` the `isFinite` check is redundant, because the NaN comparison already throws.
5. **PEM canonicalization is open.**
   - `convertCertificateToCertificatePEM` returns the raw input, and the raw strings are cached and served.
   - Validation parses only the first block, so trailing junk or a second block passes.
   - Fix: serve `native.toString()` or a canonical re-encode.
6. **One `assert.rejects` has no matcher.** The last one in `verify_mobile_candidate_cli.cjs` still has none.
7. **Symlinked roots fail closed.**
   - `realpathSync(base)!==base` throws for a root under `~/Developer`, which is the canonical path.
   - `safety.cjs` realpaths only for its containment check and then passes the unresolved root to child scripts.
   - The receipts use the real `/Volumes/...` path.
   - Fix: realpath the root at entry.
8. **Receipts lack input binding.** They record log hashes and node/npm versions, but no commit, artifact or lock hashes.
9. **Lower-priority gaps.**
   - The closure follows `dependencies` only, not optional or peer dependencies.
   - Non-critical `@expo/cli` dependency code is unhashed beyond the lock's integrity.
   - Ancestor `node_modules` directories are not scanned.
   - Duplicate and unknown-critical extensions are not rejected.
   - `generateDevelopmentCertificateFromCSR` doesn't check that the issuer key matches the issuer certificate.
   - The shipped `build/__tests__/*` and `build/utils.*` are stale Forge-shaped files, are never run, and are not scanned for `node-forge` requires.

## Owner-only decisions (not defects to patch)

- **Omitted-NULL compatibility.** Options are canonical-only with migration messaging, a maintained compatible verifier, or waiting for upstream. Do not add a custom relaxed parser.
- **Fork public API.**
  - `generateCSR`, `generateSelfSignedCodeSigningCertificate` and `generateDevelopmentCertificateFromCSR` are now async.
  - Types changed to `KeyObject` and the shimmed `Certificate`.
  - Source maps were removed.
  - Fork identity and versioning are unassigned.
  - Five-parent maintenance cost.
  - External downstream callers.
- **Trust policy.**
  - The chain check is issuer-pair signature only: no trust anchor, no CA or name-chaining checks, and no binding of the leaf's `appId,scopeKey` to the project.
  - `length===2` is a hard availability assumption about Expo's response.
  - Any name-chaining or CA check needs a genuine Expo response captured first.

## Next batch

Do items 1, 3, 4 and 5 together, since they change pins. Then regenerate the artifacts once and commit the receipts with commit and artifact hashes. Record the owner decisions separately.
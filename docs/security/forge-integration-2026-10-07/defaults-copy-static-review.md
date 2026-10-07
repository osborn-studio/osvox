# Static audit verdict: mobile security candidate

**Verdict: NOT APPROVED for production adoption. Approved to continue as an isolated review candidate.**

- The `attacks` exit 2 (omitted-NULL Forge positive not preserved) stays a failing/unresolved result. Nothing below relaxes it, and no permissive cryptography is proposed.
- The reported isolated passes are plausible from the source. This review is static, so I cannot independently confirm them.
- The remaining blockers are the engineering defects below. The candidate is also a breaking fork of a public package, which only the owner can approve (section B).

## A. Independent engineering defects (fixable without an owner decision)

1. **Dead, fail-open oracle dispatch.** `legacy-oracle-dispatch.patch` guards on `../security/candidate-provenance.json` and requires `./candidate-provenance.cjs`.
   - Neither path exists. The actual files are `security/mobile-candidate/frozen-manifest.json` and `provenance.cjs`.
   - `existsSync` is false, so the branch is skipped and the legacy corpus runs. The candidate gate is silently bypassed.
   - Fix: point at the real paths and make a missing manifest a hard error when candidate mode is requested.

2. **Weak crypto acceptance in `validateDevelopmentIssuerPair` and `validateSelfSignedCertificate`.**
   - There is no minimum RSA modulus (≥2048) and no required signature algorithm (RSA-PKCS1-SHA256), on either the leaf or the intermediate.
   - `native.verify` does not enforce either. A 1024-bit or SHA-1 issuer pair would pass.
   - Fix: check `publicKey.asymmetricKeyDetails.modulusLength` and `parsed.signatureAlgorithm`, and add negative tests.

3. **Issuer binding is signature-only.**
   - `leaf.verify(intermediate)` does not check `leaf.issuer === intermediate.subject`.
   - The leaf's `expoProjectInformation` extension (`appId,scopeKey`) is never compared with `easProjectId` and `scopeKey`. The TODO is carried over from upstream.
   - Fix: add both checks, plus a negative test for each.

4. **Private-key cache permissions are untested.**
   - `verify_mobile_candidate_cache_file.cjs` never asserts file mode 0600 or directory mode 0700 for the cached leaf private key.
   - Fix: enforce the modes in `setAsync` and assert them in the test. This is pre-existing upstream behaviour, but the candidate rewrites that code path.

5. **Matcher shim semantics are not proven equivalent.**
   - The `micromatch.some` shim replaces micromatch's brace and extglob pre-expansion with raw `picomatch(...)` on 2.3.2.
   - The attack script covers only ReDoS-style inputs and `*.ts`. It has no parity cases for `{a,b}`, `{1..3}`, `!(x)`, `dot`, or negated patterns.
   - The shim also recompiles the matcher on every call. Metro runs this per file event, so this is a performance regression.
   - Fix: add parity tests against micromatch, and cache compiled matchers per pattern and options.

6. **The aggregate gate omits most verifiers.**
   - `verify_mobile_candidate_safety.cjs` runs only provenance, attacks, and three installer scripts.
   - Cache-file, online-CSR, CLI, gate-mutation, provenance-tests, and builder verifiers are not stages. Only the three installer scripts are hash-pinned. `attacks.cjs` and the other verifiers can drift unnoticed.
   - Fix: add all verifiers as stages and pin their hashes.

7. **Fixture path derived from `root`, not the repo.**
   - The safety script resolves `path.resolve(root,'../../scripts',name)`, which silently depends on the fixture layout.
   - It hash-checks at one time and executes later (TOCTOU, minor).
   - Fix: use `repo`/`__dirname`, and run the file from the same bytes that were hashed.

8. **Builder hermeticity gaps.**
   - `npm pack` inherits the environment and any `.npmrc` or `NPM_CONFIG_*` settings.
   - The toolchain pin (python 3.14.5 / node 26.5.0 / npm 11.17.0) makes the build non-portable.
   - Fix: pass a scrubbed environment, with `--userconfig`/`--globalconfig` pointing to empty files, and document that the pin is intentional.
   - The mutation test (`verify_mobile_candidate_builder.py`) also lacks cases for:
     - beforeSHA mismatch,
     - afterSHA mismatch,
     - unsafe archive member (symlink or `..`),
     - unsafe patch path.

9. **Patch noise.**
   - `metro0844` and `metro0845` rewrite the package.json description from a literal emoji to `\ud83d\ude87` escapes. This is a pointless byte change.
   - `metro0845` also changes the repository URL (`react/metro`). Confirm it matches upstream, since the diff hunk shows it as unchanged context.
   - Fix: restore the original bytes to shrink the reviewed surface.

10. **Hard-coded `m.parents.length!==5`, and `csrCalls===14/15` in the CSR test.** These are brittle counters that obscure intent. Replace them with derived expectations.

11. **Unverified `node-forge` removal.** `cli.patch` drops `node-forge` from `@expo/cli`'s dependencies, and provenance fails if forge is installed.
    - I cannot see whether any other `@expo/cli` module still `require`s it.
    - Fix: grep the extracted `build/` tree for `node-forge`, and add that grep to the builder.

## B. Owner decisions (not engineering defects)

1. **Omitted-NULL Forge positive.** Candidate verification (OpenSSL via `native.verify`) rejects `AlgorithmIdentifier` with omitted NULL. Forge accepted it.
   - Keep the exit 2 as unresolved compatibility, and do not add a permissive decoder.
   - The owner must decide whether strictness is an accepted, documented break.

2. **Public API break in `@expo/code-signing-certificates`.**
   - Sync-to-async changes: `generateCSR`, `generateSelfSignedCodeSigningCertificate`, and `generateDevelopmentCertificateFromCSR` now return Promises.
   - Type changes: forge `pki.*` types are replaced by `KeyObject` and a custom `Certificate` shape.
   - The package ships under the same version, `0.0.6`.
   - The owner decides whether to ship a fork under a new name or version, pursue an upstream change, or pin and override.

3. **Chain trust model.** The intermediate is checked only as an issuer signature pair. There is no CA/`keyCertSign` or basicConstraints enforcement and no root anchoring.
   - The test fixtures use a non-CA self-signed issuer, so enforcing this would change the fixtures.
   - The owner decides whether the real Expo chain is expected to meet it.

4. **Client compatibility of the `expoProjectInformation` extension encoding** (raw `Buffer` value, non-critical) with real Expo Go.
   - This needs named-device or real-service evidence. Simulated results are not that.

5. **Expiry window.** The development certificate gets `notBefore = now-1d` and `notAfter = notBefore+30d`, effectively 29 days. This matches the upstream quirk. The owner decides whether to preserve or fix it.

6. **Production adoption, registry publication, and lifecycle of the `repro-defaults-copy` `file:` resolutions.** These remain unauthorized by design.

## C. Confirmed positives (from source)

- Provenance is strong: manifest and lock hashes, parent and critical-closure inventories, and hardlink, symlink, hidden-directory, and extra-file rejection.
- The builder verifies upstream SHA-512 and SHA-256, applies patches deterministically, and cross-checks the review diff and frozen artifact identity.
- Cache safety is demonstrated: no destructive write on read, corrupt bytes preserved, four invalid project IDs rejected.
- Network and auth are stubbed with counters.
- The exit-code design in `gate_mutations` and `safety` keeps compatibility failure (2) distinct from regression (1) and never reports it as success.

## Required before re-review

Fix items A1–A3, A5 and A6, with new negative tests, and re-run the full safety gate with every verifier as a stage. Section B decisions must be recorded by the owner. Until then, production adoption is NOT qualified.

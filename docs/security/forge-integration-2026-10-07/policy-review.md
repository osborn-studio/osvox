# Static Audit Verdict

**Verdict: the private candidate is acceptable as a review artifact. It is NOT adoptable.** I found no remaining engineering defect that blocks it as a private candidate. Adoption stays blocked on owner and compatibility gates. The 13-stage receipt supports this: `attackRegression:false`, `unresolvedCompatibility:true`, and exit 2 is only the omitted-NULL positive. That positive is deliberately not flipped and no relaxed DER/crypto was added.

## A. Independently fixable engineering findings (minor, none blocking)

1. **Receipt/log hash drift.** `policy-final-inputs.json` hashes `verify_mobile_candidate_safety.cjs` as `60dee…` and `safety-verifiers.json` as `d3429…`. `policy-frozen-inputs.json` has `12b02…` and `2ce4e…` for the same files, and it predates the dispatch stage. `safety.cjs` pins itself through `safety-verifiers.json`, whose hash is literal in code. The older frozen-inputs file is therefore stale, and its `policy-full-safety.log` has 12 stages and 19 CSR calls. Label it "superseded" or delete it so a reader does not take it as final. Dispositions already say historical logs are retained, so this is a labeling risk only.
2. **Self-hash gap in the verifier manifest.** `safety-verifiers.json` does not list `verify_mobile_candidate_safety.cjs`, which does the checking. Its hash is covered only by the external `policy-final-inputs.json`. Within the repo, a modified runner is not detected by itself. This is acceptable under the stated trusted-repo scope, but it should be stated.
3. **Hardcoded CSR call count.** `expectedCSRCalls=1+3+1+1+1+responseCases.length+1+1` is a hand-derived count, and dispositions acknowledge it is derived from scenarios, not observed. A scenario edit forces a manual update. This is fine, but the counter stays a derived assertion and is not independent evidence. The 19→20 change in the logs matches the two added cases, `wrong-issuer-name` and `sha1`, which fits.
4. **Self-referential negative tests.** The `online_csr` negatives are built with the same `@peculiar/x509` the candidate uses, and the stubbed API returns them. This is adequate for policy checks. It is not independent validation of the parser, and the log's own `limitation` field says so.
5. **Signature-padding probes.** `short-padding` builds a block with a 7-byte `0xFF` run followed by trailing zeros. This tests that Node rejects the layout, not Forge specifically. Acceptable, and the canonical and omitted-NULL cases anchor the behavior.
6. **Shim semantic difference, `micromatch.some` vs. the picomatch shim.** The shim does not replicate micromatch's `ignore`, `nonegate`, or `onMatch` options, and `String(pattern)` coerces non-string input. The 42 parity checks cover only the argument shapes `common.js` actually passes (list, `{dot}`). That is correct for the caller. Document that the shim is call-site-specific.
7. **Cache directory handling.** `setAsync` does `mkdir` then `lstat`, then `chmod` on directories it just created or already owned. This is a time-of-check/time-of-use window. It is out of scope under the "no privileged concurrent modification" claim, so it is only noted.
8. **Builder stage.** `verify_mobile_candidate_builder.py` runs `extractall(filter='data')` on upstream tarballs in `git-applied-*` directories. The tarballs are hash-pinned, so this is acceptable. Run the tool with `python -I` per the untrusted-data guidance, if you want hygiene. This is optional.

## B. Owner / compatibility / API / fork-maintenance / trust / service qualification (not engineering defects)

1. **Omitted-NULL positive (exit 2).** Forge accepts `DigestInfo` with the NULL parameter omitted. The candidate rejects it. The decision to keep strictness or to widen it is an owner compatibility decision. Do not relax it unilaterally.
2. **Public API break.** The candidate changes `@expo/code-signing-certificates` from synchronous to async (`generateCSR`, `generateSelfSigned…`, `generateDevelopment…`). The return types change from Forge to Node/peculiar objects. The same version, 0.0.6, carries a different prototype and API. This is a semver and fork-maintenance matter. It needs a version bump or a named fork, and downstream consumers have to be audited. Shipped tests in `build/__tests__` remain Forge-shaped and stale.
3. **Stricter-than-upstream crypto policy.** The candidate requires RSA ≥2048 plus SHA-256 PKCS1, issuer-name equality, and an exact `projectId,scopeKey` extension match. The real Expo service might issue certificates that violate any one of these. It needs qualification against the actual service and public API before adoption. The stubs prove only the internal logic.
4. **Trust root.** The `leaf.verify(intermediate)` check verifies only the issuer signature pair. There is no chain anchoring to the embedded Expo root, and no revocation, basicConstraints, or pathlen check. Real root/CA validation and device qualification are owner gates, as the log's `limitation` field says.
5. **Fork provenance and maintenance.** Five hand-patched forks of upstream packages need an ongoing re-verification process on every upstream release. Package metadata (description, repository) is confirmed unchanged for all five in `policy-package-metadata.json`.
6. **Toolchain pin.** The exact versions Python 3.14.5, Node v26.5.0, and npm 11.17.0 fail closed. That is intentional, but it means reproducibility holds on one toolchain only.
7. **Zero audit.** The local `npm audit` result of 0 vulnerabilities is not the four-PR CI qualification.

## C. Evidence check

- The clean-clone receipt is consistent with the logs: all five artifacts matched, `npm ci` ran against the same lock hash `bb1f46…`, and 13 stages ran. Only `attacks` has status 2.
- The attack log shows 7 malformed signatures rejected and 21 matcher checks per run. Matcher parity shows 42 comparisons with 0 mismatches. The weak-key and SHA1 negatives are present in `attacks.cjs` and `online_csr.cjs`.
- The vitest results (22 files, 152 tests) and the typecheck are clean.
- Earlier failed intermediate runs, such as task_1eae48fd, are retained in the loop state and are not counted as passes.

## D. Scope limits

The claims hold for a trusted repository and an owned private fixture only. They make no claim against privileged concurrent disk modification, against production acceptance, or against real accounts or networks. I read all of the current code statically and executed nothing.

**Disposition:** accept as a private candidate. Block adoption until the owner decides on items B1–B4.

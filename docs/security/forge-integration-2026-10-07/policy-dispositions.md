# Final batch dispositions (pending independent review)

- Dispatch: explicit candidate mode requires repository; real legacy entry executes
  current provenance+attack gates. Missing argument/gate rejects. Actual dispatch
  preserves exit2. Legacy mode remains original; no implicit candidate skip.
- Crypto: self-signed/development inputs require RSA >=2048 and PKCS1 SHA256.
  Real 1024-bit and SHA1 certificate negatives reject. Development caller now
  checks issuer-name plus exact project/scope extension; wrong-name/project/scope
  and SHA1/weak-key responses reject before cache. This stricter private policy
  requires actual service/public API qualification before adoption.
- Cache: 0600 file, 0700 directories, symlink-directory rejection, real files,
  no write on miss, corrupt bytes preserved and recovery. Account directory is
  stubbed; actual account/auth/network counts zero.
- Matcher: 42 actual micromatch4.0.8 comparisons (braces, ranges, extglob,
  dot/negated/list semantics), no mismatch. Original micromatch.some index.js
  lines264–273 recompiles each pattern on each call too, so caching per call is
  not an introduced regression. Shim now compiles once per pattern for arrays.
- Full gate: 13 stages including CLI/cache/CSR/provenance mutation/gate mutation/
  dispatch/builder/parity all run. Verifier source hashes and manifest literal
  pinned; fixture helper hashes pinned. Only attacks compatibility positive exit2.
- Fixture path: explicitly isolated owned build layout; source identity enforced.
  Not a production launcher or claim to resist concurrent privileged file writes.
- Builder: exact toolchain intentionally fail-closed; hermetic npm configs/HOME,
  upstream SHA512+SHA256, review git-apply, exact artifacts, malformed input/output
  hashes and paths, unsafe archive traversal/symlink tests. Runtime CLI build tree
  scan rejects any remaining node-forge reference.
- Package noise: emoji restored; repository/description semantic equality with
  supplied upstream archive recorded. Five-parent count intentionally binds this
  fixed graph; CSR expected counts derived from defined scenarios, not actual calls.
- Earlier F7, invalid-date/PEM normalization, reproducibility and real-file shared
  defaults defects have corrective code plus preserved positive/negative evidence.
- Public package async/API break, stale Forge-shaped shipped tests/utilities,
  same-version prototype identities, real trusted root/CA/service validation and
  omitted-NULL compatibility remain adoption/owner gates. They are not silently
  accepted. No permissive DER/RSA, real service call, registry publish or production
  install. Local zero audit is not four-PR CI qualification.

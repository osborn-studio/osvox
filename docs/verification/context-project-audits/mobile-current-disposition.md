# Actual Sonnet 5.5 mobile static audit disposition

mobile-current-sonnet.json: explicit --model claude-sonnet-5-5, sole modelUsage /
canonicalModel claude-sonnet-5-5, firstParty, is_error false, substantive result.
141-second bounded static review of installer, manifest and regression scripts;
not a live/device/whole-repository security pass.

1. Confirmed stringify behavior regression: passing the parent changed
   escapeInvalid for `{a}` from `{a}` to `\{a\}` and synthetic invalid ASTs.
   Repair passes undefined while retaining depth. Added parsed and direct-AST
   parity cases, re-hashed the pinned actual patch. Clean installation tested.
2. Lockfile copy check does not detect arbitrary vendored/bundled or other-project
   copies. Scope remains installed mobile pinned source files; no whole ecosystem
   defense claim. A broader inventory/replacement is part of the migration gate.
3. Read .github/workflows/test-engine.yml lines 111–124: CI already runs
   security:regression after npm ci and before
   unchanged high audit. Tests also enforce it. EAS/archive packaging outside this
   repo is not verified; do not release from omitted scripts or ignore-scripts.
4. RSA regression demonstrates ASN.1 leniency only; not practical forgery proof
   nor comprehensive crypto audit. Other ASN.1 cases/low exponents remain review
   scope for a replacement, not silently claimed covered.
5. Brace expansion combinatorics outside this recursion-depth mitigation remain
   an explicit limitation. No assertion of general denial-of-service immunity.
6. Installer validates before writes but interruption can leave a partial install.
   Subsequent check fails closed; clean npm ci restores dependencies. No atomic
   node_modules transaction or crash resilience claim.

Rejected recommendations: npm advisory expiry/allowlist risk acceptance and
version-renamed forks to green the gate conflict with this task's constraints.
No audit policy exemption added. uuid scoped candidate is only synthetic tested;
real Expo prebuild parity is required before production override. Retain 16-high
release block until verified upstream fix or reviewed dependency removal.

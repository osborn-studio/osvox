# Release dependency repair — 2026-09-28

Fresh CI installation exposed three independent baseline failures:

- The MCP optional extra allowed SDK 2, which removed `mcp.server.fastmcp`.
  Existing engine integration implements SDK 1; constrain the extra to `<2`.
  A major API migration is a separate change, not an accidental resolver update.
- npm lockfiles contained newly disclosed high advisories. Compatible lockfile
  updates clear the root workspace audit. Metro still requires image-size 1;
  its malformed ICNS/JXL/HEIF parsing has high denial-of-service advisories.
  Scope an exact `image-size: 2.0.4` override to Metro. The code calls the default
  export with a Buffer, supported by v2. A bounded child-process regression
  exercises Metro itself with a valid PNG and malformed zero-length ICNS entry.
- RustSec policy aged beyond its enforced 14-day lifetime. Refresh its exact
  revision separately from product features; never weaken the age or audit gate.

Verified locally: root API/web/desktop contract checks and web build; mobile
152 tests and typecheck; Metro parser compatibility/regression; 30 MCP/policy
unit tests. Root npm audit reports zero vulnerabilities; mobile reports zero
high/critical and 10 moderate dependency nodes rooted in old uuid/xcode.
No force downgrade of Expo was accepted. Those moderate advisories remain debt;
physical mobile-device verification is not implied by these tests.

RustSec pinned revision: `ef03605143a913024f864d2edf476adad5720c93`, committed
2026-09-28T09:30:11Z. cargo-audit remains 0.22.2; local Apple Silicon archive
SHA-256 `ec7ca4263769593df4d909be85b94a6b79efa2897be5d2bb8ebd516e823175af`
was verified against the official release asset digest before execution.

New audit found RUSTSEC-2026-0285 in rustls 0.23.37. Updated rustls to 0.23.45
and rustls-webpki to 0.103.15. Live gate now passes: 588 crates, one lockfile,
zero vulnerability exceptions. Twelve allowed warnings remain (unmaintained or
unsound dependency advisories); passing the vulnerability gate does not clear
those warnings. Full platform compilation is tracked by PR CI.

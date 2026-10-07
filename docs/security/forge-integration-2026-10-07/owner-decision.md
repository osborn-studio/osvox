# Private mobile security candidate: remaining owner decisions

This is a proposal, not authorization to adopt or publish a fork.

## Signature compatibility

The retained positive checks that a legacy SHA-256 DigestInfo signature with
omitted algorithm NULL is accepted. Original Forge accepts it; the replacement
Node/OpenSSL verifier rejects it. Seven malformed signature negatives reject,
and the canonical NULL positive passes. RFC 8017 requires NULL in this use;
that fact does not authorize silently changing the existing compatibility gate.

Choices:

1. Preserve current compatibility: wait for an official patched dependency or
   select a maintained verifier demonstrated to preserve this positive. The
   current private candidate cannot ship while waiting.
2. Authorize canonical-only migration: explicitly change supported signature
   semantics, document the breaking boundary, prove actual consumers do not need
   legacy signatures, and separately review the migration. Do not simply flip
   the existing positive assertion or weaken verification.

No custom relaxed RSA/DER implementation is proposed. The current aggregate
safety result remains exit 2. Audit zero applies only to the isolated candidate,
not the four production PRs.

## Fork ownership / trusted service compatibility

Private packages currently retain upstream versions solely for isolated tests.
Adoption requires distinct maintained artifact identities, dependency update
ownership, supported public API migration (old Forge-shaped tests/utilities are
not qualified), and a rollback/release policy. Synthetic issuer-pair verification
is not trusted chain, CA, project identity, or real Expo service qualification.
Real service/account capture requires separate explicit authorization.

## Four PRs

PR82 e7eca2669b998e906e0e4b9c486ae3d969623ce4
PR83 f92760758cf7caf9b7ec21ec62f04b847f5904a3
PR84 aba479abac660acc3561597ce3aa7540bb35c2b0
PR85 48a9dd9024e5dc1d42b2578199ef4be48755d7ec

Read-only GitHub checks: each Draft, REVIEW_REQUIRED, seven successful checks and
mobile-test failed. Local candidate bytes have not been pushed to those heads.
No PR is declared merge-ready. Compatible dependency updates already recorded
locally do not remove the unpatched Forge/braces ancestry by themselves. Do not
bypass audit, force an unsupported major, merge automatically, or trigger paid
CI before qualification and verified budget eligibility.

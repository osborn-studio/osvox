# Canonical signature migration: implementation and acceptance proposal

Status: owner-authorized implementation route. Direct read of thread
01a10c38-df1e-7211-9e07-13b23510503b verified user message
01a115ad-df5e-713d-8735-f7ee93dba67a (delivery Sentinel_998f6412517c81918362a621b0a8d99d):
“接受可能需要重新签名的迁移路线”. Authorization covers the compatibility
choice and implementation/testing, not real credentials, signing, publication
or merge. Production and the historical compatibility gate are intact.

## Contract

New contract version 1 requires RSA >=2048, PKCS1 v1.5 SHA-256, canonical
DigestInfo with NULL, valid dates and required code-signing usages. Existing
project/scope and issuer-name binding remains required. Unsupported signatures
fail closed with an actionable error explaining supported re-signing; never
attempt relaxed RSA recovery or ad hoc DER repair. A generic signature failure
must not claim the precise omitted-NULL cause unless independently established.

Keep the original Forge compatibility corpus immutable and explicitly labeled
historical. Add a separate new-contract suite: canonical positive passes;
omitted-NULL is rejected with the unsupported-signature error; all seven malformed
signatures, SHA1 and weak keys remain rejected. Report historical incompatibility
separately instead of deleting its positive or calling the old contract passing.

## Packaging and API work

Five derivatives need distinct artifact identities/versions, an upstream-source
and patch manifest, a declared maintainer, reproducible archives and update
ownership. No registry publication is implied. Remove absolute fixture paths
from a proposed deliverable. Audit every synchronous Forge-shaped caller,
exported utility and shipped test: awaited CSR/certificate generation and native
key/certificate objects must be an explicit supported API contract. Do not claim
an untested upstream public API remains compatible.

## Required acceptance sequence

1. Confirm the breaking contract, then implement error handling and both suites.
2. Rebuild all five packages from pinned upstream inputs; regenerate reviewed
   source, archive, lock, closure and verifier pins together.
3. Run clean-clone install and the full 13-stage safety gate, actual parent
   entrypoints, matcher parity, cache/CSR tests, typecheck, all mobile tests,
   synthetic iOS prebuild and zero-high audit. Mutations must still fail closed.
4. Have actual Claude Sonnet 5.5 audit the final bytes and record canonical model
   usage. A prior candidate review cannot qualify changed bytes.
5. Verify Actions budget eligibility before synchronizing bounded changes to the
   four open PR branches. Run their final CI; request human approval/merge only
   when qualified. No automatic merge, paid run or production install implied.

## Re-signing and rollback boundary

Affected historical certificate count is unknown; no real key/certificate has
been inspected. Authorized inventory and supported issuer tooling are separate
steps. Reissue a supported certificate and re-sign dependent artifacts through
official tooling; changing PEM presentation or outer fields cannot repair the
inner signed encoding. Do not revoke, overwrite or delete existing material.

Rollback restores unchanged production dependency locks/build artifacts and
their previous supported contract. Preserve queued/user data. Re-signing is not
automatically undone by rolling back code; retain original artifacts and record
their provenance before any separately authorized real migration. Apple signing,
real service calls, credentials and registry publication remain outside this
implementation proposal.

# Append-only offline model store — 2026-10-04

`ModelStore.importModel` accepts a trusted App-owned manifest, a bounded model ID,
a source tree, and an existing canonical owned store root. It returns a verified
model directory. It is not wired into ASR or settings yet and does not select a
catalog, download files, activate a helper, delete models or replace an App.

## Transaction

- Acquire a checked regular single-link 0600 writer lock with nonblocking flock.
  A busy writer is reported, never bypassed or waited on indefinitely.
- Reverify an existing `models/<model-id>/<manifest-digest>` before reuse; a
  source that no longer exists is acceptable in this case. Receipts never bypass
  hashing. Missing receipts are recreated after full model verification.
- Check free capacity for the projection, missing unique blobs, source staging
  only when needed, and 64 MiB headroom,
  preserving all existing data if insufficient. This is not a reservation.
- Copy and verify source entries into owned staging only when a blob is missing.
  Publish 0444 files under `blobs/sha256/<hash>` using exclusive same-volume
  rename. Existing blobs are reverified and never overwritten, even if corrupt.
- Build an independent copied model projection from verified blobs, hash it,
  sync files/directories, exclusively rename it, then atomically create a receipt.
  Files are read-only; private directories remain owner-writable for transaction
  cleanup. Cooperating store code treats published models as append-only.

Copies avoid hard-link sharing and keep nlink=1 verification. A changed or corrupt
projection cannot mutate another projection or its backing blob. Same content
across model IDs reuses blobs, though projections still consume separate copies.
All writes occur under the supplied root. The caller must choose a persistent
model-volume root separate from legacy `Updates`/cleanup paths; no default root
or migration of user data is installed by this patch.

## Recovery and limits

A failure can leave verified orphan blobs or a complete model without a receipt;
retry revalidates and reuses these. Partial trees remain in `staging` and are never
selected as a model. Normal errors attempt to remove invocation-owned temporary
trees. Killed processes may leave staging for a future bounded recovery tool;
there is no automatic deletion or garbage collector. Corrupt published data is
reported for explicit recovery, not silently overwritten.

File/directory fsync improves ordering, but no power-loss/hardware flush guarantee
or simulated disk-failure acceptance is claimed. No same-uid adversarial mutation
is covered; callers own the root and its ancestry exclusively. No ASR read lease
is implemented here. There is no writer that removes/replaces published paths,
so adding garbage collection later requires leases first. Source symbolic links and group/world write remain rejected. Source copies now
allow foreign owners and hard links; stored cache verification still requires
current ownership and single links. HF symbolic-link snapshots remain unsupported.

## Verification

The CLT harness passes 67 checks, including first import, missing-source reuse,
receipt recovery, same-blob second projection, empty staging after success,
invalid IDs, same-process and actual second-process lock contention, corruption
rejection, independent projection preservation and symlink-lock rejection.
Full App compilation passes using macOS 26.5 SDK. No XCTest, real-model import,
installed-client acceptance or production model activation is claimed.

Claude CLI was requested with `claude-opus-5-5`, tools disabled and source-only
input, but returned no result within the 120-second bound. The process was
terminated. This is an incomplete audit, not a pass or confirmation of the
served model. Host verification above remains the evidence for this change.

## Capacity reuse correction

Verified cached hashes now reduce the preflight estimate. Fully cached imports
need only projection bytes plus headroom; missing blobs are counted once per
hash even when several manifest paths share them. Cached entries are validated
before they affect the estimate, and newly published hashes join the set while
the same writer lock is held. Tests cover no-cache/all-cache/empty/duplicate
content estimates and real duplicate-content import and source-free reuse.
The estimate remains conservative and is not a reservation; write failures still
preserve previous models. 67 harness checks and macOS 26.5 compilation passed.

A second narrowly scoped Claude CLI request for the capacity correction also
returned no output within 60 seconds and was terminated. No model review pass
is claimed for this correction; the executed harness and build are its evidence.

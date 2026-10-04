# Pure model validation — 2026-10-04

Scope: U03 validation primitives only. These are compiled into the App but are
not wired into ModelManager, ASR launch, or settings yet. U03 and U04 are not
complete; this does not deliver model reuse or automatic updates to users.

## Contract

`ModelManifest` accepts typed, App-owned entries and an expected digest. It is
not a downloaded JSON decoder. A digest is not a signature; a future trusted
catalog must select the permitted model and revision. Entries reject unsafe
paths, duplicates, case-colliding ancestor directories, file/directory conflicts,
invalid SHA-256, negative/oversized files, and excessive total size or entry count.
Canonical bytes match the Python evidence tool, including sorting, nested paths,
nonzero lengths and key order.

`ModelTreeVerifier` checks listed files through descriptors opened with
O_NOFOLLOW on every component. It rejects non-regular files, hard links,
foreign-owned/group-writable/world-writable staging files and directories, size
changes and same-size content corruption. O_NONBLOCK prevents FIFO hangs and
O_NOCTTY avoids acquiring a terminal before type inspection. Streaming SHA-256
uses bounded memory. It does not enumerate extra files.

The root must be canonical and symlink-free. macOS /var and /tmp aliases are
rejected rather than silently followed. The caller must populate and own the
staging tree, copy only catalog-listed files, and hold its write lock through
publication. Verification is point-in-time and is not a persistent trust receipt;
it does not protect against a same-uid process rewriting a file afterward.
Future immutable store publication and read leases remain mandatory.

## Verification and review

osstack task `task_e6a0d444` runs the CLT harness, Ruff, diff checks and full Swift
build. The standalone harness exercises 32 checks; it is not an XCTest run.
The macOS CI job now runs this harness after its existing XCTest and release
build steps. Local full compilation succeeded with the existing CLT linker
search-path warning; no Apple signing/notarization claim is made.

Claude CLI returned an actual `claude-opus-5-5` audit with tools disabled. It
reported no exploitable traversal/overflow/FIFO defect within the stated scope,
and identified staging ownership/hardlink enforcement and test coverage gaps.
Those were fixed, along with O_NOCTTY and explicit root-path documentation.
The harness wrapper creates its build directory and sets cwd explicitly.
Darwin-special names are not additionally forbidden: the existing trusted
catalog boundary plus directory-only traversal blocks file resource-fork paths.
More specific missing-file diagnostics remain a resolver/UI integration task.
The audit was static; post-fix checks were executed by the host through osstack.

## Still required before activation

- Embed the reviewed, revision-pinned catalog and select the correct model format.
- Implement verified copying, cross-process locks, immutable blobs/projections,
  atomic receipts, recovery and space handling (U04).
- Unify settings and actual ASR launch resolution, disable production developer
  and external cache fallback, and enforce explicit offline helper loading.
- Complete lease/process lifecycle, download/import UI, real-model and device
  acceptance. No installed App, model cache, user data or production service was
  changed by this tranche.

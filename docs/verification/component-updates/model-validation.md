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

## Verified temporary copying — 2026-10-04

`ModelTreeVerifier.stage` now returns a private, independently copied temporary
model tree beneath a caller-supplied canonical, owned staging parent on the intended
model volume. A capacity check requires model bytes plus 64 MiB headroom (not
a reservation; later write failures remain possible). It reads only catalog-listed entries using the existing no-follow
file descriptors and streams into exclusive 0600 files beneath a 0700 random
`mkdtemp` directory. Each file is hashed during copying, flushed, and the complete
copy is verified again before return. Original files are never altered. Unlisted
files are not copied; a later source edit does not change the copied bytes.
Failure triggers best-effort removal of only this invocation's temporary tree.
The caller owns cleanup after success. A process crash can leave a temporary
tree; this is not a persistent cache receipt or a publication transaction.

The initial default system-temporary path was rejected because Foundation retained
`/var` on this Mac. The final API instead requires an explicit symlink-free parent,
so it neither chooses the internal disk nor silently follows aliases. The `mkdtemp`
result is converted inside the buffer's valid lifetime. Same-user malicious mutation remains outside the owned-staging
contract. Source restrictions are unchanged: symlinks, hard links and writable
shared source trees are rejected, so this is not yet an importer for arbitrary
Hugging Face caches or foreign-owned installed Apps.

The CLT harness now passes 46 checks, including empty/nested copies, ignoring
extra files, source independence, failed-hash cleanup and source preservation, multi-chunk bytes, permissions and late-entry failure cleanup.
Full App compilation passed using the repository's macOS 26.5 SDK. The default
27.0 SDK build failed because its SwiftUI macro plugin was unavailable; that run
is not counted as passing. No XCTest, installed App, real model, download, ASR
activation or production deployment is claimed by this addition.

Still pending: same-volume persistent store, locks and leases, capacity reservation,
crash recovery, trusted catalog integration, resolver wiring and real-model
acceptance. Temporary copying alone does not complete U03/U04 or model reuse.

Claude CLI returned actual model `claude-opus-5-5` for a source-only review of the
initial addition. Its path and volume findings were addressed with explicit
parent selection and preflight; write/staging errors now have distinct types.
Nested, empty, multi-chunk and late-failure tests were added. Host tests/build
validate these post-review edits; a second model audit is not claimed. The second
read pass intentionally checks persisted copy bytes. Per-file fsync is not a
power-loss durability guarantee; atomic persistent publication remains pending.
Cleanup is best-effort on errors and not a crash reaper. Destination path-based
writes rely on the documented private, exclusively owned staging contract.

Persistent append-only store primitives have since been added; see [model-store.md](model-store.md) for the current scope, 60-check harness and remaining activation/recovery gates. Earlier pending lists describe their original tranche.

## Source ownership boundary follow-up

`stage` now distinguishes a read-only source from the owned cache being verified.
Source descriptors may refer to foreign-owned regular files or hard links, while
still refusing symbolic links on every path component and group/world-writable
source nodes. Copied bytes must match the App's trusted manifest. Returned cache
files are newly created, owned, single-linked and independently reverified; no
source inode is ever published into the store. `openRoot` remains owned-only for
store/lock callers; the relaxed directory path is private to staging inspection.

osstack task `task_c39e0272`, run `run_7719e344-a355-4ae7-a775-6f18f6f16407`,
passed the 89-check harness, full macOS 26.5 build and diff verification. The new
foreign-owner fixture is the public OS ASCII table `/usr/share/misc/ascii`; no
employee data or system file is modified. Tests also confirm source hard-link
independence, strict cache rejection, source-write rejection and symlink rejection.
The root-owned fixture rejection assertion is skipped only when running as root.
This addresses the ownership gate, not the separate DMG mounting permission issue.

Claude CLI returned actual model `claude-opus-5-5` for the focused source-boundary
audit (tools and MCP servers disabled). It found no concrete new integrity bypass.
Manifest construction already rejects traversal and unsafe components; a new
no-follow fstatat precheck rejects obvious special files before open, while fstat
still checks the opened inode. This does not defend against a privileged attacker
swapping device nodes between syscalls. The permissions filter is input policy,
not the trust anchor: matching copied bytes to the compiled manifest is the anchor.
Blocking reads on remote/dataless sources still need cancellation/isolation before
general UI import. Post-audit host checks, not the reviewer, verify the final patch.

Final verification: osstack task `task_11fc8a40`, run
`run_ac8a437c-94db-4d70-bfce-68ed7efaaf96`, passed the same harness, full build
and diff check after the special-file precheck. A final targeted rerun passed
89 checks after restoring valid source bytes before the unsafe-permission test,
so that rejection cannot be explained by a content mismatch.

# Static audit: complete-file checkpoint reuse in the Qwen download

I read only the four pasted files. I did not read `ModelStore`, `ModelManifest`, `ModelComponentJob` or the UI, and I ran nothing.

## Blockers

1. **`retain` leaks a partial temp file when the copy fails.** `ownsTemporary = true` is set after `copyItem` returns. If the copy fails partway, for example with ENOSPC, the half-written `.partial-<uuid>` stays in the cache root. Nothing sweeps `.partial-*` at `init`, so the leak is permanent.
   - Fix: set the flag before the copy (`removeItem` on a missing file is harmless under `try?`) and sweep stale `.partial-*` at `init` while holding the lease.
2. **No checkpoint lifecycle is visible.** The cache has no delete, evict or "install succeeded" cleanup.
   - After a successful import, the multi-GB checkpoint stays next to the installed store.
   - A new mirror or manifest digest creates a new `.qwen-checkpoint-*` directory, and the old ones are orphaned.
   - Treat this as a blocker unless a caller outside these files removes them under the lease.

## High (should fix, not a safety hole)

3. **One bad checkpoint file blocks every download, with no recovery path.**
   - `download()` calls `contains()`, which throws `hashMismatch` or `sizeMismatch` and aborts the whole job.
   - The fixture asserts this refusal and file preservation, but not the user-visible consequence.
   - Fail-closed is correct. Recovery is missing: for size or hash mismatch only, unlink via `unlinkat(rootFD, …)` and redownload. Keep rejecting symlinks, hardlinks and foreign owners.
4. **File mode is checked inconsistently.** `contains` accepts mode `&0o022 == 0`, but `emit` requires `&077 == 0`. A 0o640 checkpoint passes `contains` and then makes `emit` throw `unavailable`, which aborts the job. Align the two checks.

## Medium and limits

- **Path and descriptor are mixed.**
  - `contains` and `retain` verify by re-walking the path from `/`, while `emit` and `rename` use `rootFD`.
  - An attacker would have to be the same user or root.
  - The final `ModelTreeVerifier.verify(root:manifest:)` on the staging tree is the real trust anchor. Cache bytes are never trusted, so this is a hardening item only.
  - A `verify(entry:rootFD:)` overload would remove the mismatch.
- **Redundant hashing.**
  - A reused file is hashed in `download`'s `contains`, again in `emit`'s `contains`, read once more in `emit`, and hashed again in `retain`'s `contains`, before the final tree verify.
  - A network file is hashed in `retain` on the source, hashed on the temp copy, and copied, before the final tree verify.
  - Hashing while streaming into `output` and comparing at the end would cut the cache reads to one.
- **Disk budget.**
  - It is checked once, before downloading, and 2× `totalBytes` is assumed.
  - It does not subtract bytes already retained, so a resume on a tight disk may be refused even though the bytes exist. That errs on the safe side.
  - It ignores orphaned temp files and old checkpoints.
  - `copyItem` is a clone on APFS but a full copy elsewhere. The 2× assumption covers both cases.
- **Cancellation.**
  - `copyItem` cannot be cancelled.
  - `contains`, `emit` and `retain` block a cooperative thread, although they check cancellation per 1 MiB chunk.
  - After cancel, retained files are kept by design, and partial files are never retained.
- **Lock file.**
  - It is never removed, so one stray file remains per identifier.
  - Cache-key identity uses the raw `absoluteString`, so a trailing slash creates a separate cache.

## Checked and sound

- **fd lifetime:** `lockFD` and `rootFD` are closed on every `init` error path, and `deinit` closes both. Both are `O_CLOEXEC`. `flock` is released on close. The `checkpoint` parameter stays alive for the whole `await download`.
- **Output fd:** `output` is closed exactly once on all paths. `Transfer.cancel` takes the lock that `didReceive` holds during `emit`, so no write can happen after `close`.
- **Lock and root:** the lock file must be a regular file, owned, single-link and mode 0600. The root is `O_NOFOLLOW|O_DIRECTORY`, owned and 0700.
- **Retention:** a file is retained only after `count == size`, `fsync`, hash verification, and an exclusive rename. Unfinished files are therefore never reused.
- **Activation:** nothing here writes an activation receipt. `download` returns only a fully verified staging directory. `ModelStore.importModel` and `ASRComponentResolver` were not supplied, so importer verification is unconfirmed here.

## Fixture gaps

- **Not covered:**
  - `qwen()` with a real checkpoint.
  - `download()` over a corrupt checkpoint.
  - `copyItem` failure and `.partial-*` leftovers.
  - Symlink, hardlink, foreign-owner, truncated or 0o640 cache files.
  - Task cancellation on the cache-emit path.
  - A cross-process lease. The busy test is in-process only, though `flock` is per open file description, so it is a reasonable proxy.
  - A checkpoint-doubled space guard. The space test passes no checkpoint.
- **Swift mode:** the harness compiles with `-swift-version 5`, while the project targets Swift 6.2, so Swift 6 concurrency diagnostics are unverified.
- **CI:** CI wiring for the script is not shown.

I make no claims about runtime behaviour, network, devices, or real-size throughput.

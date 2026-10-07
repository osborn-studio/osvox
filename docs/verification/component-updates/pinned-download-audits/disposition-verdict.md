**Verdict: conditional pass for B1, B2, B4, F1, F2 and F3 at the scope you stated.** I found no trust or data-integrity regression, and no remaining blocker in F1/F2/F3. I found two low-severity items and one thing the harness does not cover. This is not release approval.

I read the attached code only; I did not run the harness or `swift build`.

## Regressions, trust, thread and fd state: holds

- **Trust:** the hash in the compiled catalog remains the only anchor. Redirects, non-200 responses, non-identity encodings, a mismatched `Content-Length` and oversize or truncated bodies are all rejected before anything is published.
- **Transfer locking:**
  - Every path out of the delegate callbacks goes through `finish`, which unlocks before resuming the continuation. Cancelling before `start` is handled by the `cancelled` flag.
  - `emit` throws with the lock held and `finish` releases it, so no path leaks the lock.
  - After `cancel()` returns, no writer can still be running. A late `didReceive` sees `finished` and returns.
  - Hence `close(output)` in `download` cannot race a write, and I found no double-close path.
- **Descriptors:** the parent descriptor closes via `defer`. The output descriptor closes once on every path, and failed opens leak nothing.
- **Job owner:** `start` is atomic on the main actor, so duplicate starts are refused. Busy, worker, `cancelling` and `completionRevision` are reset together in one main-actor block.
- **F1:** `installedModel` swallows only `missingModel`. `unsafeRoot` and `hashMismatch` propagate, and your tests exercise exactly those cases.
- **F2:** the capacity guard runs before any directory or request. Its estimate is 4× the model size (download, source stage, blob, projection), which matches the real peak of `ModelStore.importModel`.
- **F3:** `completionRevision` drives `.onChange`, and `.task` covers a view that was recreated. That is sound given you claim no GUI recreation test.

## Findings

1. **Main-thread lock wait on Cancel (low–medium).**
   - `ModelComponentJob.cancel` runs on the main actor, and `worker?.cancel()` runs the `onCancel` handler synchronously on that thread.
   - `Transfer.cancel()` then takes the lock, which `didReceive` holds across a disk write.
   - A stalled volume could therefore freeze the UI, for the length of one write.
   - Fix: dispatch `transfer.cancel()` to a background queue from `onCancel`. The "no writer after await" guarantee is unchanged, because the continuation still resumes only after the lock is taken.

2. **Preflight can pass for a broken store (low).**
   - `verifiedModel` uses `fileExists`, which follows symlinks. A dangling symlink at `models/<id>/<digest>` becomes `missingModel`, which `installedModel` reads as installable.
   - Broken sibling directories such as `blobs` or `staging` are never checked at preflight either.
   - In both cases the download completes and the import then fails, wasting about 1.9 GB of transfer. No unverified bytes are installed.
   - Fix: decide absence by `lstat` returning `ENOENT`, and keep `missingModel` for that case only.

3. **Harness compiles with `-swift-version 5` only.** The Swift 6.2 strict-concurrency compile of `Transfer` (`@unchecked Sendable`) and `ModelComponentJob` is not covered here. The real gate is `cd macos && swift build && swift test`. Treat that as required evidence.

## Minor notes, no action needed for this disposition

- **Overflow:** the sum of `totalBytes` and `additionalBytes` uses `+` and would trap on a huge value. It is internal-only today; checked arithmetic would be tidier.
- **Cancellation test:** the job test maps every error to `"cancelled"`, so it does not prove the error was a `CancellationError`. The downloader-level test does prove that.
- **No-op check:** `Task.checkCancellation()` inside `emit` is a no-op in delegate context. Your comment already says so.
- **Rehash cost:** `refreshModelStatus` after success rehashes 1.9 GB. That is cost only, not a correctness problem.

Pre-header failure, disk-full, real throughput, resume, multi-process capacity, crash cleanup and GUI recreation remain not done, as you stated.

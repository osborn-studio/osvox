# Verdict: conditional pass

B1, B2 and B4 are closed on the source. B3 is only half closed. The capacity math is sound, but the new preflight can permanently block a legitimate download (F1). Fix F1 and add the missing tests, and I would call all four closed.

This is a static review of the pasted source. I did not run the build, the harness, or Ruff, so I'm taking those results from your report.

## Original blockers

**B1, redirect: closed.**
- `willPerformHTTPRedirection` finishes the transfer with `Failure.response` and passes `nil` to the completion handler.
- The test uses a real URLProtocol redirect event. It asserts the exact failure kind, exactly one request, and an empty parent directory.
- Real CFNetwork and TLS redirects are still NOT_RUN.
- Mirrors that redirect to a CDN are unusable. The UI copy discloses this.

**B2, per-byte loop: closed.**
- Chunks come from the delegate, and the write loop handles `EINTR` and partial writes.
- Delegate callbacks are serialized (`delegateQueue: nil` gives a serial queue), so ordering holds.
- Data tasks have no backpressure. If the disk is slower than the network, buffering is unbounded. The large-throughput run is NOT_RUN, so this is unmeasured.

**B3, capacity and corrupt-store preflight: capacity is closed, the preflight regresses (F1).**
- The reservation is `total + (3×total + 64 MiB) + 64 MiB`, about 4× plus 128 MiB.
- The real peak is about 3×, namely the download directory, blobs and projection. The staged copy is renamed into blobs, not duplicated. The estimate is conservative, which is the right direction.
- A corrupt or unsafe store now fails before any HTTP request, and the sentinel test covers that.

**B4, orphaned worker: closed for Cancel reachability.**
- The Cancel row sits above the provider branch and is driven by `ModelComponentJob.shared`.
- The job-start sequence has no suspension point, so the window between setting busy and storing the worker is safe.
- The post-modal recheck is present.
- Caveats are F3 and F2c below.

## fd and thread lifecycle

I traced every path through `Transfer` and found no bug.
- `finish` is the only exit. It unlocks before resuming the continuation, and `finished` guards against resuming twice.
- `emit` runs only under the lock and only while `!finished`. A continuation resumes only after `finish` has taken the lock, so no write can be in flight when `download` closes `output`. That makes `close(output)` safe.
- There is no double close. `fsync` failure goes to the catch, which closes once.
- `start` and `cancel` are ordered through the `cancelled` flag, so a cancel before `start` is handled.
- Every `lock()` has exactly one matching unlock, including the guard-else paths.
- One cost: `cancel()` blocks on the lock for the duration of one chunk write. That is bounded and acceptable.
- `Task.checkCancellation()` inside the real `emit` is a no-op, because the delegate queue has no current task. Cancellation actually works through `transfer.cancel()`. The check only fires in the synthetic transport. Remove it or comment it.

## Findings

**F1, must fix: a store without Qwen blocks the download forever.**
- `qwen()` calls `managedModelIfPresent`, which calls `verifiedModel`. That throws `ASRComponentResolver.Failure.missingModel` when `Components` exists but `models/qwen3-asr-0.6b/<digest>` does not.
- This happens with an interrupted second import that left blobs behind, or a store holding a different model. The download then fails with the generic "unconfirmed" message and never reaches the network. Folder import still works, so there is a workaround.
- Fix: in `qwen()`, catch `Failure.missingModel` and continue, and let unsafe or hash errors propagate. An existing but incomplete store can then proceed.
- Add a test for this case. The current corrupt-store test cannot catch it.

**F2, test gaps. The claims are stronger than the tests.**
- **a.** `insufficientSpace` is never exercised, so the capacity half of B3 has no executed test. Calling `download(additionalBytes: 1 << 60)` should give `insufficientSpace`, zero requests and an empty parent. It stays below the `UInt64` overflow.
- **b.** The corrupt-store test uses `catch {}`. Assert `ModelTreeVerifier.Failure.unsafeRoot` so it cannot pass for the wrong reason.
- **c.** `job === recreated` compares `shared` with itself, so it is tautological. It proves nothing about view recreation. Keep the `cancel()` propagation assertion, but don't describe it as shared-owner survival. The view reading `ModelComponentJob.shared` is covered only by GUI work, which is NOT_RUN.

**F3, should fix: completion logic lives in the view.**
- The success, reset and `refreshModelStatus()` logic runs in a `Task` created by the view that started the job. If settings are recreated mid-job, `busy` resets correctly through the shared owner. But the refresh updates the old view's `@State`, so the new view shows stale availability until the user rechecks.
- Move completion into `ModelComponentJob`, for example `start(work:)`. Have it publish a completion counter that views observe.

**F4, disclosed but worth noting: orphaned data.**
- A quit or crash mid-download leaves `.qwen-download-<uuid>` (up to about 1.9 GB) in Application Support, which is on the internal disk. Nothing sweeps it. You list crash cleanup as unimplemented, so this is accurate. The impact is real disk growth with no recovery path.

**F5, minor.**
- `timeoutIntervalForResource = 3600` sets a floor of about 530 KB/s with no resume. Slow mirrors fail with the same generic message as hash mismatches.

## Swift mode

- The harness uses `-swift-version 5`, which matches the package's `.swiftLanguageMode(.v5)` on a 6.2 toolchain, so nothing is misstated.
- Do not claim Swift 6 concurrency safety. The correctness here rests on `@unchecked Sendable` and manual lock discipline, and the capture of mutable `count` in a non-`@Sendable` closure would not pass strict mode.

## Still unverified

These match your own list: real GUI, TLS, large throughput, pre-header stalled cancel, disk full, multi-process reservation, resume and crash cleanup. The suspended fixture proves cancel during a stalled body, not before headers. `cancel()` does not depend on connection state, so I expect the same behavior, but that is reasoning, not evidence.

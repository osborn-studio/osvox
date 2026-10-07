# Static audit: byte progress and job token fencing

Scope is static only. I did not run anything. I did not review the checkpoint lifecycle, which stays NOT_PASS, and I make no claims about `backgroundURLSession`, GUI or VoiceOver.

**Verdict:** I found no blocking defect in the provided source for this slice. The fixture proves less than its pass message claims (F1, F2, F3).

## Counter meaning (sound)
- `received` counts bytes from the transport written to the temp file, `reused` counts bytes emitted from the checkpoint, and `verified` counts whole entries. They are incremented in separate branches, so they don't alias.
- `Progress.valid` is overflow-safe. The `received <= total` check short-circuits before `total - received`, and totals are capped at 16 GiB.
- `verified` advances only after `ModelTreeVerifier.verify(entry:)` on the non-checkpoint path, so hash comes before verified there. On the checkpoint path this depends on `checkpoint.retain` hashing, and that code isn't in the provided material, so I can't confirm it.
- The UI is in-progress only, with no install receipt. See F4 for the wording gap.
- The throttle is correct: the 4 MiB or 0.25 s condition applies to data callbacks, and the post-entry report is forced. Between the last chunk and the end of hashing a large file, `received` can lag by up to 4 MiB because no forced report precedes the hash. That is cosmetic.

## Token fencing and races (sound)
- `startDownload` assigns `progressToken = token` synchronously after `start()`. A report hops via `Task { @MainActor }`, so it cannot run before that assignment. This relies on there being no suspension point, so keep it that way.
- Completion resets the token and `busy`. Late hops are rejected by `busy`, `downloading` and the token. Reports cannot originate after the worker returns, because `Transfer.finish` sets `finished` under the lock before the continuation resumes.
- Reordered hops are safe. The per-field monotonic guard plus the same-total check drop the older snapshot. Invalid, negative and regressive snapshots are rejected before assignment.
- The `received`, `reused` and `verified` vars are touched from the delegate queue and then the download task. This is serialized only because transport returns after `finish`. A custom `Transport` that emits concurrently or after returning would race, and Swift 5 mode gives no diagnostic.

## Findings
- **F1 (fixture, medium): the rejection check is racy.** The first job breaks out of the poll as soon as `downloadProgress == expected`, then asserts equality immediately. The invalid and regressive hops may not have run yet, so this can't distinguish "rejected" from "not yet delivered". Re-assert `== expected` after the 150 ms job completes, or after a main-actor drain.
- **F2 (fixture, medium): the stale-token test can be masked.** The old snapshot is `6/0/6/6` and the new job's is `0/3/0/6`. If the new one lands first, the old one is rejected by the regression guard (`reused 0 < 3`) rather than the token. Use an old snapshot that dominates the new one in every counter and is delivered after it, such as `3/3/3/6` or higher. That isolates token fencing.
- **F3 (fixture gaps, low):** no test covers:
  - throttle behavior (0.25 s or 4 MiB);
  - `Progress.valid` boundaries (`reused > total - received`, `verified > received + reused`);
  - a differing `totalBytes` mid-job;
  - a late callback after completion with no job running;
  - a `downloading: false` job;
  - verify failure leaving `verified` unchanged;
  - reuse-path counters through `download()`.

  I haven't seen `verify_pinned_model_download.py` or `ProgressCapture`, so some of these may be covered there.
- **F4 (UI wording, low):** the caveat says only that received bytes don't mean installed. `verified == total` before the tree check and import still isn't installed. If `qwenAndImport` runs under the same job, the UI sits at 100% verified during import. Extend the caveat to verified bytes, or clear or relabel progress at the import phase.
- **F5 (hygiene, low):** `downloadProgress` is not cleared on completion. The `busy` gate hides it, but resetting it in the completion task is cheaper than reasoning about it.
- **F6 (progress Task accumulation, low):** each report spawns one unstructured Task. On the reuse path at high throughput that can reach hundreds per second at 4 MiB granularity. Each is short-lived and ordering-safe, but a stalled main actor lets them queue without a bound. If you want a cap, coalesce into a lock-protected latest-snapshot box with a single pending drain. I don't see this as blocking.

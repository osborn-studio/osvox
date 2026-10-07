Static review of the attached code only. I ran nothing, so the points about CFNetwork behavior come from API knowledge and are marked where they matter.

## Blockers

**B1. "Redirects denied" is not tested.**
- The fixture returns a 302 through `didReceive`, which is just a non-200 response. `NoRedirect.willPerformHTTPRedirection` is never invoked, and the 302 case would pass with the delegate deleted.
- Fix: have the fixture call `client?.urlProtocol(self, wasRedirectedTo:redirectResponse:)`. Assert the redirect target is never requested (`requests` unchanged) and that the error is `Failure.response`.
- Until then, the claim rests on code reading.

**B2. Per-byte `AsyncBytes` loop over 1.88 GB.**
- `stream` does an `await`, a `chunk.append` and two checks for each of about 1.9 billion bytes. This is the most likely functional failure of the real path, and the real download is NOT_RUN.
- It can be CPU-bound and could approach the 3600 s `timeoutIntervalForResource` on slower machines.
- You can measure it without a network: push a 256 MB payload through the existing `URLProtocol` fixture and record MB/s.
- The likely fix is a `URLSessionDataDelegate` that receives chunks, or a bulk read path.

**B3. Preflight under-reserves, and the failure arrives after the full transfer.**
- `download` requires 1× `totalBytes` + 64 MiB. The importer then needs `requiredImportBytes` (about 3×: stage + blob + projection) on top of the 1× download directory, so peak usage is about 4× (~7.5 GB).
- A user with 3–7 GB free passes the preflight, downloads 1.9 GB, then fails in the importer.
- The same happens with a broken existing store. `ModelStore` finds `target`, verifies it, throws `hashMismatch`, and that is only discovered after the download.
- Fix: preflight with `requiredImportBytes(manifest, []) + totalBytes`, and check the store state (`ASRComponentResolver.managedModelIfPresent`) before any network request.

**B4. Cancel and state live in view `@State`.**
- `modelWorker`, `modelImporting` and the status text belong to the card instance. `Task.detached` is not tied to the view's lifetime.
- If the card is torn down and recreated (the settings section is switched, or the window closes), a multi-GB download keeps running with no Cancel, and `modelImporting` resets to false. A second download can then start.
- Even without recreation, switching the provider away from `.sherpa` hides `localModelSection`, and the Cancel button goes with it, while the download continues.
- GUI is NOT_RUN, so either prove the card is never recreated or move the worker and its state to a long-lived owner.
- Until then, "explicit cancel" is not established.

## Should fix (not blocking)

**Tests**
- `rejects` accepts any error, so the 503, gzip, oversize, truncation and hash cases can pass for the wrong reason. Assert the specific `Failure` case or `hashMismatch`.
- The oversize and truncation fixtures send `Content-Length: 3` with 6 or 1 byte payloads. Which layer rejects them (CFNetwork or your count guards) is undetermined.
- The "pending" cancel test is really a stalled body. `didReceive` runs before `if Self.suspended { return }`, so cancelling before headers (`bytes(for:)` itself) is untested. `stopLoading` is a no-op with no counter, so the test doesn't show the session actually cancelled the request.
- Add an fd-count check (`/dev/fd` before and after the failure and cancel cases).
- The gzip case only exercises your header guard. CFNetwork's real auto-decode path is not covered. The hash and byte bound are the real control there, so this is defense in depth.
- The harness compiles with `-swift-version 5`, but the project is Swift 6.2. `ASRSettingsCard` is not compiled by the script. Confirm `swift build` passes in Swift 6 mode and that CI actually runs this script.

**UI**
- `downloadModel`'s generic catch drops the `busy` and `installed` messages that `chooseModelImport` distinguishes. `installed` ("may be installed, durability unconfirmed") is shown as "unconfirmed, existing cache remains".
- The Download button isn't gated on `qwen3Toggling`, while Import is.
- A failed `URL(string:)` returns silently. A whitespace-only mirror enables the button because `isEmpty` isn't trimmed.
- Cancellation lags during `FileManager.copyItem` in `ModelStore`, which is uninterruptible. There is no "cancelling…" state.
- The copy omits the ~1.9 GB size, the `<mirror>/<file>` layout, and that the mirror operator sees the request. "逐个校验" ("verified one by one") is inexact, because the tree hash runs after all files download.
- I don't have `DESIGN.md`, so I did not check the design contract. Check the indeterminate `ProgressView` against "animation only on voice surfaces", and `.font(.caption)` against the `TF` tokens.

**Minor**
- `ProxyBypassMode` is ignored by this session.
- The per-file `fsync` is redundant, since the importer re-stages and re-hashes.
- Path-based `createDirectory` and `open` after `openRoot(parent)` doesn't follow the `openat` discipline used elsewhere. Only a same-user attacker matters here.

## Checked and fine

- **fd lifecycle in `download`:** I traced every path (open failure, write failure, `fsync` failure, emit-time cancel, success). `close(output)` runs exactly once, with no leak or double-close.
- **Cleanup:** the `complete` defer removes the directory on every failure. The UI's `defer` is registered with no suspension between the return and the defer.
- **Cancellation:** `URLError(.cancelled)` from `bytes` is normalized to `CancellationError` by the `Task.isCancelled` check in the catch.
- **Bounds:** size is checked before every write and per byte in `stream`.
- **Paths:** paths come only from the compiled manifest, and `safePath` is strict. `O_EXCL|O_NOFOLLOW` plus a 0700 UUID directory is sound.
- **Session hygiene:** `Accept-Encoding: identity`, cache, cookies and credentials are nil, `invalidateAndCancel` runs in a defer, and no URL is logged.
- **Post-download TOCTOU:** the importer stages a copy and re-verifies it, so swapping the downloaded tree afterwards is harmless.

## Scope truthfulness

The NOT_RUN list is honest and I agree with it. Two consequences to document:
- A crash leaves a `.qwen-download-*` directory of about 1.9 GB directly in Application Support. Any sweep must check ownership and age before deleting.
- Two app instances can each download 1.9 GB. The importer lock only serializes publication.

I'd describe the current state as "opt-in downloader with unit-level synthetic coverage". Redirect denial, cancel UX and real throughput are unproven.

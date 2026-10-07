# Static audit: archive authentication UI and async consumer

This is static only, from the snippets you pasted. I did not run anything, and I make no GUI, VoiceOver or runtime claim. The truncated tail of `ContextPrivateInbox` and the definition of `currentScope()` were not in the paste.

## Passes in `authenticateArchive`
- **Off-main work:** the store call runs in `Task.detached(priority: .utility)`. Only `Bool` comes back, so no metadata or plaintext reaches the main actor.
- **Frozen inputs:** `owner`, `label`, `token` and `epoch` are captured before the first `await`.
- **Duplicates:** same-label re-entry is blocked by the `"checking"` guard, and the button is disabled for the same condition.
- **Stale results:** the token/epoch check runs first and discards the result. A scope mismatch wipes the files and status rather than delivering.
- **Status wording:** it only claims "this file snapshot", and says nothing about delivery or restore.
- **Lifecycle:** `reset()`, `suspend()` and `browseArchiveFiles` all bump the token and clear status.

## Findings
1. **Blocker (consistency): other Keychain and file I/O still runs synchronously on the main actor.** `inspectArchiveKey` calls `requestStore.inspectArchiveKey` directly, and its UI label says it may require unlock. `inspectArchiveFingerprint` hashes a file inline, and `listArchiveFiles` also runs inline. If "off-main" is required for Keychain and disk work, these three fail it.
2. **Unverified: stuck `"checking"`.** On an epoch mismatch the function returns without touching status. That is safe only if every `generation += 1` also clears `archiveAuthenticationStatus`. `reset` and `suspend` do, but the truncated remainder may increment `generation` elsewhere. Any such path leaves the label disabled until the next browse.
3. **Unverified: `currentScope()` liveness.** The post-await check `(try? scope()) == owner` only works if the closure reads live state. If `currentScope()` reads a value captured when the button was clicked, the check is vacuous.
4. **Medium: authenticated status is not bound to the file.** It persists in a dictionary and is shown whenever `archiveFilesAreCurrent` is true. The file can be replaced after authentication, and an A→B→A account flip can re-show a stale "authenticated". Clear it on scope change, or bind it to size and mtime, or to a timestamp.
5. **Medium: no cancellation propagation.** The detached task does not inherit cancellation, and there is no `withTaskCancellationHandler`. `Task.isCancelled` only reflects the outer task, so Keychain and decrypt work continues and its result is discarded. Concurrency across different labels is also unbounded, so several unlock prompts are possible.
6. **Low:** `identity == nil || identity == owner` is not re-checked after the `await`, unlike the pre-check. Token and epoch probably cover it, so re-check it for parity. `inspectArchiveFingerprint`'s catch path also does not bump the auth token or clear `archiveKeyStatus`. The UI hides them, but they resurface if the scope matches again.
7. **Unverified:** the `requestStore` capture needs Swift 6 `Sendable` conformance. If it is `@unchecked Sendable`, confirm that its Keychain and file access is safe alongside the main-actor calls in finding 1.

## Not assessed
- VoiceOver: the status text has an identifier but no announcement of state changes.
- Whether `scripts/verify_context_private_inbox.py` covers the stale, cancel and epoch paths.

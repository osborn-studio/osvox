**Static review only.** Nothing was compiled or run, and I did not read `KeychainService`, so Keychain behavior is unverified.

## Blockers

**1. `inspectAuthenticatedArchive` computes a different `eventFingerprint` from the rest of the store.**
- It returns `digest(Data(saved.pending.eventId.utf8))`.
- `reviewArchive`, `archive` and `holdArchived` use `digest(eventId + "|" + (mutationId ?? ""))`, and that value is what `writeDecision` persists.
- The two values never match, even for plain creates with a nil `mutationId`, because the `"|"` separator is always appended on the other side.
- Any consumer that compares an inspected archive against an `ArchiveReview` or a decision will always see a mismatch. The harness never asserts `checked.eventFingerprint`, which is why this isn't caught.
- Fix: add one private `eventFingerprint(_ pending:)` helper, use it in all four places, and assert it in the harness.

**2. The cross-scope AAD and schema checks in the harness don't exercise what they claim.**
- `inspectAuthenticatedArchive(scope: other, label: cipherLabel)` fails because no `other.<label>.v1.aes` file exists. It throws at the `listArchiveFiles` membership check, before any decryption, so the AAD is never tested.
- Missing fixtures, each stored under the correct filename and label:
  - Ciphertext sealed with scope A's AAD but placed under scope B's filename.
  - Correct AAD but an inner `scope` field that doesn't match.
  - Extra top-level key, `version: 2`, and a pending payload that fails `valid`.
  - A well-formed key that is the wrong key.
  - A tampered ciphertext whose digest was recomputed to match the label.
- The code paths look correct on reading. Until those fixtures exist, though, "cross-scope AAD/schema verified" isn't supported by the tests.

## Non-blocking

- **Keychain prompt.** `decode` and `inspectArchiveKey` call `readKey()` outside the lock, which is right. The strict Keychain read can show an unlock prompt and block the calling thread. Keep these calls off the main actor when the GUI is wired.
- **One bad sibling blocks inspection.** The caps (256 entries, 64 snapshots, 64 MB) and the unsafe-file rejection apply across the whole `Archived` directory, so one unsafe same-scope file makes every label for that scope fail. This is fail-closed and consistent, but worth knowing for the UI.
- **Unsalted fingerprint.** `eventFingerprint` is an unsalted SHA-256 of the event id, so it is the same across scopes and accounts. Don't log it or show it outside the originating scope.
- **Writable boundary directory.** `validateDirectoryChain` exempts the boundary directory from the `0o022` check, and the root is then opened by path. If that directory were group- or world-writable, there is a small window between the `lstat` and the `open`. This is low risk in practice.
- **Confirmed-to-unconfirmed overwrite (outside the inspection path).** `save` lets an unconfirmed record overwrite a confirmed one with the same pending, because a confirmed prior skips both guards. Confirm that is intended.

## Checked and clean

- **Key creation:** the inspection path calls `key(create: false)`. A missing key throws before any directory scan, and `saveKey` is unreachable. `inspectArchiveKey` only reads.
- **Writes:** `listArchiveFiles`, `archiveBytes`, `archiveFingerprintMatches`, `inspectArchiveKey` and `inspectAuthenticatedArchive` never reach `processLock` (the only `O_CREAT`), `mkstemp`, `rename`, `unlink`, `createDirectory` or any fsync.
- **Path safety:** the label is regex-validated and the scope is validated through `file()` before any path is built, so there is no traversal.
- **Bounded descriptor reading:**
  - It uses `openat` on the opened `Archived` directory with `O_NOFOLLOW | O_NONBLOCK`.
  - It checks regular file, owner, `nlink == 1`, mode `0o077`, and size between 1 and 2,000,000 bytes.
  - It allocates exactly `st_size` bytes and handles `EINTR` and short reads.
  - It compares size, mtime and ctime after the read, so growth, truncation and replacement all fail.
  - FIFOs are rejected after a non-blocking open.
- **Directory scan:** it streams with `fdopendir` on a duplicated descriptor, and the entry and snapshot caps are enforced before any `fstatat`, so at most 64 stat calls happen. Other-scope files are never stat'ed or opened.
- **AAD and schema (code only):**
  - The AAD is `vox-private-request/v1|<scope>`.
  - The prefix is distinct from the decision and draft prefixes.
  - The inner `scope` must equal the requested scope.
  - Top-level and `selected` key sets are exact, and `pending` keys must be a subset of the allowed set.
  - `valid` re-derives the expected body.
- **Plaintext exposure:** `AuthenticatedArchive` holds only two hashes and a Bool. `Failure` carries no payload. No path logs or returns decrypted text.

Fix item 1 and add the item 2 fixtures before wiring any GUI.

I read the sources only and ran nothing, so none of this counts as test evidence. Under your stated trust model (trusted operator paths, no hostile concurrent mutation, no signing/authenticity/runtime/license-completeness claims), B1-B3 are closed in the code as written. I see no remaining blocker in the preparer/producer safety logic itself. Items 1-3 below should be settled before you call this final.

**Fix or decide before final**

1. **The record vs. signing order is a workflow conflict.**
   - `helper_sha256` is taken from the pre-signing helper, and the producer requires the helper to match it.
   - Signing rewrites the helper's Mach-O signature, so a signed App will fail `verify_runtime_preparation`.
   - Adding `_CodeSignature` also changes the bundle.
   - So the producer only accepts the unsigned Common.app. Anything signed afterward is a different payload from what the producer verified.
   - Pick one:
     - The producer runs pre-signing, and you document that the staged App is re-signed later and must be re-verified by the later signing/DMG gate.
     - Or the record is explicitly pre-signing and the signing step must handle it.
   - Also decide whether a `PREPARED_REQUIRES_SIGNING` marker file should ship inside the released App.

2. **The "explicit 755 dirs" claim isn't true as coded.**
   - `mkdir(mode=0o755)` is filtered by the umask. Under `umask 077` you get 700 dirs, which are unreadable to other users of an installed App.
   - Add an explicit `chmod(0o755)` after each `mkdir`.
   - The regression test uses `umask 0o002`, which leaves 755 unchanged, so it can't catch this. Use `0o077` and assert the dir modes equal 755.

3. **`shutil.copy2` for the helper carries over xattrs and flags.**
   - On macOS this includes `com.apple.quarantine` and any `uchg` flag from a downloaded helper.
   - Use `copyfile` plus an explicit `chmod`, or strip the xattrs deliberately.

**Smaller hardening**

4. **The producer's catalog check lacks the `isinstance(dict)` guard.**
   - A JSON list of the three key names passes `set(expected)`, then dies with `AttributeError` on `.values()`. It still fails closed, but not with a clean error.
   - Mirror the preparer's check.

5. **The record binds only the helper, notices and model identity.**
   - Other post-prepare changes to the App (extra files, a modified `VoxLog`) aren't detected by the record. Only the later source/copy equivalence check covers that.
   - This is fine under your non-claims, but state it.
   - Optionally, after writing the record, assert that the set of new paths in `inventory(output)` equals exactly helper + notices + record.

6. **The producer should `lstat` the record as a regular file**, not follow an internal symlink.

7. **Notice edge cases.**
   - A file `NOTICE` plus a directory `notice/` collides on a case-insensitive volume but isn't caught by the file-path collision set. It fails loudly at `mkdir(exist_ok=True)`, so the effect is only an incomplete retained tree.
   - There is no file-count or total-size bound.
   - Notice ownership isn't checked, unlike the helper.
   - The name filter rejects `COPYRIGHT`/`AUTHORS`, which is a usability issue, not a safety one.

8. **Cosmetic.** `prepare` prints "Incomplete common App retained" even if `ditto` failed before anything existed. The final print in `verify_model_import_cli.py` doesn't mention the common-App flow.

**Test gaps**

- The preparer happy-path test doesn't read the record or round-trip it through `verify_runtime_preparation`. Add both.
- `test_split_model_media.py` has no negative tests for the record: missing, wrong status, wrong model identity, helper hash mismatch, changed or extra notice. The "producer requires and rehashes" claim is currently untested there.
- There are no tests for notice case-collision, oversize, non-UTF8, or nested directories.
- A producer-side catalog-shape test is missing (list and empty-string cases).
- `verify_model_import_cli.py` hand-writes the record, so it doesn't prove the preparer's output format is what the producer accepts. The preparer-to-producer chain there needs `swiftc` and the built CLI, and I didn't run it.

**Unaffected by this review.** Torn or partial records fail JSON parsing and the producer rejects them. A crash before the record leaves it absent and rejected. Record fsync without helper fsync is safe because the producer rehashes the helper.

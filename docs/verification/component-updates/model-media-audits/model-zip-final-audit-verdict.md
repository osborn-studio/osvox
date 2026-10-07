**B1 is closed, and I see no remaining blocker within your stated scope.** This is a static read of the three files. I haven't run the tests.

**Why B1 holds**
- `os.walk(..., onerror=walk_error)` re-raises every scandir failure, top-level or nested, so a partial scan can't produce an archive.
- If `is_dir()` fails inside `os.walk`, it silently treats the entry as a non-directory. The later `path.lstat()` on the same entry then raises, so that case still fails closed.
- Symlinks to directories show up in `directories` and are rejected by the `S_ISDIR or S_ISREG` check after `lstat`, so there is no recursion through them.
- Empty media raises `ValueError('Empty model media')` before the temp file is created. Both failure paths are tested and assert that nothing is left in the output directory.

**Publication path**
- The temp file is created with `O_EXCL|O_NOFOLLOW` at 0o600, and the archive is fsynced before `os.link`.
- `os.link` fails if the output already exists, and the `finally` always unlinks the temp file. The race test covers the case where another writer wins.
- Because the tests call the real `os.link(..., follow_symlinks=False)`, they exercise the macOS support for it. On a volume without hardlinks, such as exFAT, it fails closed with the temp file cleaned up, which is acceptable.

**Non-blocking nits**
1. **Retained path not reported on early failure:** the `Retained verified media` line prints only after the receipt checks pass. If `json.loads` fails, or the receipt check raises, a staged directory may exist that the operator isn't told about. Moving the print right after the path is derived, or catching those cases, would match the stated "retained path reporting" intent.
2. **Tracebacks instead of messages:** relative or non-canonical paths, and receipt mismatches, surface as raw `ValueError` tracebacks rather than `parser.error`. This is cosmetic.
3. **Dropped entries:** empty directories aren't archived, since only regular files are included. This is fine if the pinned tree has none, and the receiver's hash verification would catch it if it did.
4. **Size changes during packaging:** the file size is taken from `fstat` and the copy reads to EOF. A file that grows or shrinks mid-copy isn't flagged, but that is the excluded same-UID mutation case, and the receiver verifies hashes anyway.
5. **Style:** `import sys` inside `main()` and inside the tests could move to module level.

The scoped claims (create-only, private preflight, trusted CLI, no release or power-loss guarantee) match what the code does. The wording "Archive hash is not model authenticity" in the docstring is accurate and worth keeping.

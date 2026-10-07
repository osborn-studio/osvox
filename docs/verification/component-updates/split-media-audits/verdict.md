**No blockers within the stated scope.** I read the two files statically and did not run anything.

**What holds up**
- **Fail-closed scanning:** `os.walk` errors raise through `onerror`. `lstat`, `readlink`, `open` and `resolve` errors propagate, and `test_scan_failure_is_not_identity` exercises the `onerror` path.
- **No symlink following:** `followlinks=False`, `lstat` classification, and `O_NOFOLLOW` plus an `fstat` regular-file check keep the walk from escaping. Directory symlinks show up in `directories` but are recorded as links and never descended.
- **Link policy:** absolute targets are rejected and resolved targets must stay inside the bundle. Dangling in-bundle links pass but their target strings are compared. A `..` path that leaves and re-enters the bundle resolves to the other copy's directory, so it is rejected or mismatches.
- **Completeness:** empty directories, kind swaps, and setuid/setgid/sticky bits (`S_IMODE`) are all compared. Dict comparison ignores walk order.
- **Python version:** `hashlib.file_digest` needs 3.11, which matches the project baseline.

**Non-blocking hardening (your call)**
1. **Same-path vacuous pass:** `--online-app X --offline-app X`, or two paths that resolve to the same directory, returns PASS. A `samefile` guard would stop a misconfigured CI invocation from passing trivially.
2. **Hardlinks not recorded:** an online tree with hardlinked files and an offline tree with independent copies compare equal. That is probably acceptable for payload identity, but your PASS text doesn't say so.
3. **Symlink mode comparison:** `lstat` modes on links can differ across filesystems or copy tools, which gives false mismatches. This fails closed, so it is a nuisance rather than a risk.
4. **Diagnostics:** `ValueError('App link escapes bundle')` and `'payloads differ'` name no path or entry. A symmetric-difference summary would make CI failures actionable without changing the gate's verdict.
5. **Missing test cases:** the suite has none for these:
   - same-size different-content files (the `bytes` case also changes size, so the hash path is untested in isolation)
   - a directory mode change
   - a link whose target string differs between the two trees
   - absolute link targets
   - a file-vs-link kind swap
   - a FIFO or other unsupported entry
   - a missing executable
   - a symlinked root
6. **Executable check:** `is_file()` follows symlinks, so `Contents/MacOS/VoxLog` can be an in-bundle link. This is harmless because the link scan still applies and both trees are compared.

I did not review the `.github/workflows/test-engine.yml` change. Make sure it collects `scripts/test_app_equivalence.py`, since the test file lives outside the usual `engine` test directory.

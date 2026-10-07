## Verdict

One blocker, the rest should-fix. I found no path-safety or create-only violation within your stated threat model. This is a static read of the three files; I ran nothing.

## Blocker

**B1. `os.walk` swallows errors, so the packager can report success on a truncated or empty archive** (`package_directory`, the walk loop)

`os.walk(..., onerror=None)` silently skips any directory whose `scandir` fails. An unreadable subdirectory, such as one with mode `0o000`, passes the uid and `0o022` checks. Its files are then omitted from `entries`. If the root itself can't be scanned, or the directory has no regular files, `entries` is empty. The result is a valid but empty or short ZIP, exit 0, and a printed `digest` and `revision`.

The receiver's reverification catches the integrity impact. The tool still fails open and hands the operator a successful-looking artifact.

Fix:
- Pass `onerror=` a function that raises.
- Reject `not entries`.

## Should-fix

1. **Final-name publication before the archive is complete.** The file is created at `output` and written in place. Cleanup runs only for Python exceptions, including `KeyboardInterrupt`. SIGTERM, SIGKILL, or power loss leaves a truncated `.zip` at the final name, and `O_EXCL` then blocks reruns. A truncated ZIP has no end-of-central-directory record, so the receiver rejects it, but the name still looks like a finished artifact. Write to a sibling temp name with `O_EXCL`, fsync, then publish with `os.link` (fails if the target exists) and unlink the temp. Also fsync the parent directory.

2. **Validation runs after the expensive CLI staging.** In `main`, the path checks inside `package_directory` happen after `subprocess.run`. A relative `--output` or `--staging-parent` fails `parent != parent.resolve()`. A non-canonical `--staging-parent` fails the `staged.parent != args.staging_parent` comparison. A group-writable output parent fails the privacy check. In every case the full model copy has already been made. Canonicalize and check the output parent and `--staging-parent` before invoking the CLI.

3. **Orphaned verified media with no reported path on failure.** The comment says media is kept when packaging fails. But `retained_media` is only printed after success, so a failure leaves a multi-GB directory the operator isn't told about. Each retry stages another copy. Emit the staged path to stderr right after the receipt is parsed, or in an `except` handler.

4. **CLI diagnostics are lost.** `check=True` with `capture_output=True` raises `CalledProcessError`, whose message omits stderr. The Swift CLI's `[space]`, `[integrity]`, and `[unsafe-path]` guidance never reaches the user. Catch the error, print `e.stderr`, and exit non-zero.

5. **Receipt handling is thin.** `receipt['operation']` and `receipt['verified_path']` raise `KeyError` or `JSONDecodeError` tracebacks on malformed output. `model_id`, `revision`, and `digest` are echoed without any comparison. That is acceptable under your stated trust model, but the output should say these are CLI-reported, not independently checked.

## Minor

- `fdopen` failure after `os.open` leaks the descriptor.
- Use `os.fstat(...).st_size` instead of the path `stat()` for `file_size`. The path form is a second lookup that follows symlinks.
- `st_nlink` is not rechecked here. The verifier enforces it upstream.
- Empty directories and directory modes are not archived. This matters only if the manifest ever requires empty directories.
- `force_zip64=True` on every entry is valid but limits which extractors can read the archive. Confirm the receiver's reader supports it.

## Test gaps (`scripts/test_package_model_media.py`)

- No test for the B1 behavior: an unreadable subdirectory or an empty source.
- No test that a mid-write failure unlinks the partial output, or that a pre-existing output is never unlinked.
- No test for FIFO or socket entries, `output` inside `source`, a group-writable source root, or relative and non-canonical paths.
- `main()` has no coverage: receipt mismatch, nonzero CLI exit, and output-exists precheck. A fake CLI script returning canned JSON would cover these.

## Swift CLI

No blockers for this purpose. The `media` branch only stages and verifies against `QwenModelCatalog.manifest()`, and diagnostics avoid interpolating paths. Authenticity rests entirely on that compiled catalog, and the Python side adds nothing to it. That matches your premise.

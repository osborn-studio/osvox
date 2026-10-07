## Disposition

Non-destructive safety holds: nothing deletes, executes, signs, or downloads, and the source is re-inventoried at the end. I'd fix three bounded items before this feeds signing.

### Blockers

1. **Additions are never checked for group/world-writable bits** (`prepare_common_asr_app.py`, `licenses` loop).
   - `mkdir(parents=True)` modes depend on the umask. Under `002`, `QwenRuntimeLicenses/` and its subdirectories come out `775`.
   - The `& 0o022` check runs only on the source snapshot, and `verify_small_app(output)` doesn't look at modes. The report would say success on an App that `build_split_model_media` later rejects.
   - Fix: run the same writable-bit scan on `inventory(output)` after the additions, and set directory modes explicitly to `0o755`.

2. **A failed prepare leaves a final-named, unmarked `.app`.**
   - If it fails after the helper copy but before the licenses finish, `Common.app` is retained.
   - `build_split_model_media` only requires the catalog, a non-Models layout, and an executable helper, so it would stage that half-prepared App.
   - The success report is also only printed, never persisted next to the App.
   - Fix: build into a sibling `.Common.app.partial` and rename without replacing it on success. Or write a completion marker, as the split-media script does.

3. **"License-only" and "model identity" are shape checks, not what the claims say.**
   - Notices only need `license`, `copying` or `notice` as a substring of the name. `license.sh`, an executable `NOTICE`, or `notice.bin` all pass and get copied into a bundle that will be signed.
   - Fix: require non-executable modes, an extension allowlist (none, `.txt`, `.md`, `.html`), and a size cap.
   - `set(expected) != {...}` accepts a JSON list like `["model_id","revision","digest"]`, and accepts empty or non-string values. Require a dict with non-empty strings, as `build_split_model_media` does. "Build-generated" can't be proven here, so word it as "shape-validated".

### Non-blocking

- **`shutil.copy2` carries extended attributes and flags from the helper and notices.** That includes `com.apple.quarantine`. Use `copyfile` plus an explicit `chmod`, or state the behavior.
- **Evidence in the report is thin.**
  - There is no notice inventory hash, and the copied license bytes are never compared to the originals; only the helper is.
  - The helper is not checked to be a Mach-O or for its architecture.
  - Add `signing_verified: False` for parity with the split-media report.
  - The stale `_CodeSignature` copied from the source is not mentioned.
- **Test gaps:**
  - The "rejects existing runtime" claim is untested for the source; only the existing-output case is covered.
  - There is no test of failure after ditto, which would show what is retained.
  - There are no cases for a non-dict catalog, a non-owned helper, or a non-`022` umask.
  - `helper-link` is rejected by the `resolve()` guard, not the `lstat` regular-file check.
  - The fixture's source dirs fail the writable check under umask `002`, so the tests depend on the environment.
- **Destination copies aren't create-only.** If a case-sensitive notices tree is copied onto a case-insensitive volume, `LICENSE` and `license` would silently overwrite each other.

I only read the source you pasted and ran nothing, so none of this is test-verified.

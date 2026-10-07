# Static review: split-media staging producer

This is a read-only review of the pasted source. Nothing was executed, so every runtime claim below is marked unverified.

## Blockers

**1. The staged model is never bound to the App's pinned catalog.**
`build()` records `receipt['revision']` and `['digest']` as "CLI reported" but never compares them to anything, and never checks `model_id`. `--cli` is also unvalidated: it needn't be a regular file, owned by the caller, or non-group/world-writable. A CLI built from a different catalog revision than the App would pass the producer and write `STAGING_VERIFIED_NOT_RELEASED`, then fail at the receiving App. The "verified" status therefore overclaims.
- Fix: derive the expected modelID, revision and digest from the same source as the App build (or require `--expected-digest` from build metadata) and assert equality.
- Fix: validate the CLI file (ordinary file, owner, mode).
- Fix: assert `OfflineAssets` contains exactly the one receipt directory.

**2. "Copied unmodified" is not established for extended attributes.**
`shutil.copytree` on macOS has no `os.listxattr`, so as I read it `copystat` does not carry xattrs, ACLs or provenance data. `inventory()` doesn't compare them either, so equivalence passes while that metadata is dropped. The verifier's own PASS message admits "xattrs not verified", but the build report and the "unmodified" claim don't.
- Fix: copy with `ditto` (or `cp -c` on the same APFS volume), or add xattr comparison to the inventory.
- Runtime check: confirm the copytree behavior on the target macOS before relying on it.

**3. The success marker is neither bound to content nor durable.**
- `STAGING-VERIFIED.json` has no inventory digest of the App and no model file list or digests. A later edit, re-sign or partial copy leaves a valid-looking marker.
- Only the marker is `fsync`'d. The App copy, model, guide and directories are not, and on macOS plain `fsync` isn't `F_FULLFSYNC`. After a crash the marker can outlive the data it vouches for, which defeats "never trust an incomplete directory".
- Fix: embed the App inventory digest and model manifest digest in the marker, and fsync the files and directories (with `F_FULLFSYNC`) before linking it.
- Fix: the DMG step must re-verify rather than trust the marker.
- Sequencing: signing or notarizing after staging invalidates both the equivalence result and the marker. Sign first, or re-run this tool afterwards.

## Should fix

- **Late preflight.** A missing CLI or model source, or insufficient space for the App copy, is only discovered after the full App copy. That leaves a retained incomplete directory for an avoidable failure. Check `cli` and `model_source` before `output.mkdir`; the existing missing-helper precondition already works this way.
- **`verify_small_app_bundle.py` weaknesses.**
  - `os.walk` has no `onerror`, so an unreadable subdirectory is silently skipped. `build()` is partly covered because `inventory()` raises on scan errors, but the script's standalone PASS isn't.
  - The check is an extension denylist (`.safetensors`, `.gguf`). Renamed or other-format weights (`.bin`, `.pt`, `.npz`, `.onnx`) pass.
  - Add a per-file or total size ceiling.
- **Opaque model directory name.** The staged model is `vox-model-stage-XXXXXX` (from `mkdtemp`). That random name appears in the user guide and the marker. Renaming it to a stable name after the receipt check, then re-checking, would be friendlier.
- **Marker cleanup.** If `temporary_marker.unlink()` fails after the link succeeds, the success marker exists but stderr says "Incomplete staging retained". A crash between the two leaves a stray `.staging-marker.tmp`.
- **Subprocess hygiene.** `subprocess.run` has no `timeout` or `stdin=DEVNULL`; a hung CLI blocks forever.
- **Report wording.** `signing_verified: False` and `runtime_executed: False` are hardcoded literals. `signing_checked: false` would avoid reading as "verification failed".
- **Path and ownership constraints on the SSD.**
  - `private_parent` rejects symlinked paths, so `~/Developer/...` fails and callers must pass the `/Volumes/AIMATE_WORK/...` path.
  - The `st_uid` checks in Python and in the CLI's `openRoot` could fail closed on a volume with ownership ignored (unverified).
  - The tests use `tmp_path` on the internal disk, so neither case is covered.
- **Owner-only modes.** Staged model dirs and files are `0700`/`0600`. When this goes into a DMG, check that a receiving user can read them.

## Test gaps

Unrun, and these paths have no coverage:
- Model-in-App rejection (`Resources/Models`, loose weights, model-directory symlinks).
- Output inside the source App or model.
- Non-private or non-physical output parent.
- Group/world-writable App entries.
- App symlink escapes.
- Receipt with the wrong `model.parent`, a symlink, or extra entries.
- The `inventory(source) != before` branch (the `copy-change` fault only mutates the copy).
- Marker content and `os.link` failure.
- `os.link(..., follow_symlinks=False)` support on macOS (unverified).

## No blockers found in

`ModelManifest`, `ModelTreeVerifier.stage`, and `ModelImportCLI` for the `media` path. That covers the descriptor walk, `O_NOFOLLOW`, listed-files-only copy, hash and size checks, cleanup on failure, and path-free diagnostics. `ModelStore` and `ASRComponentResolver` aren't on the media path, so I only skimmed them.

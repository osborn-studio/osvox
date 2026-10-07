Static read only. I executed nothing and ran no tests, so everything below is about what the code says, not what it does.

## Verdict

All three prior blockers are closed in source, with the scoped limits noted below. I found **one small remaining blocker**, which is a claim-accuracy problem in the renderer. Everything else I'd disposition as scoped or external.

## Prior blockers

1. **CLI catalog bound to App: closed, but weaker than the wording suggests.**
   - `write_app_model_catalog.py` reads the same Swift file `swift build` compiled in `build_voxagent_dmg.sh`, and writes the JSON before `codesign`. The exactly-one-literal regex fails closed.
   - The builder compares the CLI's *self-reported* `model_id`/`revision`/`digest` to that JSON. That proves the CLI claims the same identity, not that it was built from the same source. The CLI is only checked as an owned, ordinary, non-group/world-writable file.
   - Cheap hardening: record `cli_sha256` in the marker, and ideally build the CLI in the same script invocation as the App. The receiving App's compiled-catalog check remains the real authenticity anchor, and the guide says so.
2. **xattrs: closed for the producer copy, partially.**
   - `ditto --rsrc --extattr --acl` is used, and `verify_model_import_cli.py` runs it for real and reads back one xattr on one file.
   - `inventory()` ignores xattrs, ACLs and flags, as `verify_app_equivalence.py` honestly states. Nothing checks them on the DMG-mounted copy.
   - Python's `os.getxattr` is Linux-only, so a real comparison would need `xattr`/ctypes. The practical gate is `codesign --verify --deep --strict` on the staged and mounted App after signing. That is already one of your external gates; keep it named.
3. **Marker stale/durability: closed.**
   - The marker is written last with `x`, fsynced, and hard-linked into place. It binds the App inventory hash and the per-file model hashes, and states `durability_guaranteed: False`.
   - The renderer re-hashes both before creating the image, and stale-marker tests cover both the app and model cases.
   - There is no directory fsync, which is consistent with the stated non-claim.

## Renderer safety

The state machine is sound:
- The work directory is a private `mkdtemp` beside the output, so the final hard link stays on one filesystem.
- Nothing is published unless create, read-only attach, mount-point match, mounted App and assets verification, and detach all succeed.
- `attached` is set before attach, so a partial mount is treated as mounted.
- A detach that can't be confirmed retains the work, and there is no `-force` and no `rmtree` through a mount.
- Publishing by hard link means the digest and the published file are the same inode.

### Remaining blocker

**`mounted_payload_verified: True` overclaims.**
- `hdiutil create -srcfolder staging` packages the whole staging root, but only `Vox Agent.app` and `OfflineAssets` are verified, before and after mounting.
- A stray `.DS_Store`, a leftover `.staging-marker.tmp` from a failed run, or any operator-dropped file would ship unchecked. `IMPORT-INSTRUCTIONS.txt` is also not bound by the marker.
- Fix: before `create`, require the staging top level to be exactly `{Vox Agent.app, OfflineAssets, IMPORT-INSTRUCTIONS.txt, STAGING-VERIFIED.json}`, and add the guide's sha256 to the marker.
- On the mounted view, check the same set but tolerate the macOS volume metadata entries (`.fseventsd`, `.Spotlight-V100`, `.Trashes`, `.DS_Store`).
- Alternatively, rename the field to say it covers App and assets only.

### Non-blocking (fail-closed, but worth tightening)

- **Attach failure with no mount.** The real `detach` of an unmounted path will fail, so the work directory, including the full image, is retained. The pytest stub makes that detach succeed, so the test's "cleaned up" expectation differs from real behavior. This is the safe direction.
- **Timeouts.** `attach` checksum-verifies a compressed image by default. At 120s it may time out on a ~2 GB image on a slow disk, and `create` at 600s may too. Both fail closed. Also consider `-nobrowse` to reduce Spotlight/Finder-caused busy detaches, and a bounded detach retry.
- **`rmtree(work)` after the DMG is published.** An exception there would hide the report even though the DMG exists. Wrap it, and assert `not os.path.ismount(mount)` first.
- **`assets_inventory` ignores modes and empty directories.** The receiving importer re-checks ownership and writability, so I'd call this acceptable.
- **Umask.** Fixtures and the group/world-writable check assume a 022-style umask. A umask of 002 would make the tests and the producer fail closed.

## Integration question

`build_voxagent_dmg.sh` never places `Contents/MacOS/qwen3-asr-server`, but the producer requires it. The App fed to the producer must come from some other flow, or the producer will refuse the standard build. I can't tell which from what you sent.

## Not reviewed

I did not have `.github/workflows/test-engine.yml`, `package_model_media.py`, `verify_update_assets.py`, or the importer UI, so I make no statement about them. Swift files were read only for the catalog and manifest contract.

## Disposition

- **Fix before relying on the mounted-verification claim:** the exact-listing check and the guide hash.
- **Scoped, no code needed:** the CLI self-report limit (add `cli_sha256` if you like) and the xattr/ACL gap on the mounted copy.
- **External gates, unchanged:** source signing, `codesign --verify` on the staged and mounted App, real model, runtime, Finder/mounted-DMG acceptance, hardware, and durability or power-loss behavior.

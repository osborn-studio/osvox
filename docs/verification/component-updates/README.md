# Update foundation verification — 2026-10-04

Scope: U00 implementation and U01 provenance/inventory tooling. This is not a
released auto-updater or a completed external model store.

## Implemented

- The cloud DMG builder no longer generates the legacy unsigned update feed.
  A pre-existing feed (including a dangling symlink) blocks the build before
  destructive build steps. The publication workflow independently rejects it.
- Cloud releases include SHA256SUMS.txt. Existing release preservation and
  create-only draft publication remain unchanged. No offline model is uploaded
  to GitHub and no historical release assets are changed.
- `scripts/inspect_update_installation.py` inventories explicit App paths without
  running helper binaries, selecting a preferred copy, or reading credentials.
- `scripts/build_legacy_model_manifest.py` copies media into a private inspection
  directory, verifies the published checksum, mounts read-only, rejects bundle
  symlinks, hashes every model file, and detaches. Failed detach preserves the
  inspection directory for operator cleanup. Evidence publication is atomic and
  cannot overwrite an existing file.

## Real media evidence

The offline v4.2.3 DMG was obtained from the existing IP mirror, with its SHA-256
compared to the checksum file from the GitHub v4.2.3 release over HTTPS:

- Media SHA-256: `7f0ad1e2809c27416edd9ca966133420b986185b4f188fb9152737b024c9d4fb`
- Canonical 11-file model digest: `f994c877d42136fb0442160eba8e6bd54185e7aa01f84e737b3564fd0b692004`
- Model weight SHA-256: `79d6cbd4c98c7bbffe9db2edac07f56cd6637d0d5944b27f6c2b8353840323ea`

See `v4.2.3-model-evidence.json`. This proves correspondence to that published
media, not a signed runtime allowlist. Additional upstream verification in
`v4.2.3-upstream-evidence.json` matches all nine upstream model files to revision
`5eb144179a02acc5e5ba31e748d22b0cf3e303b0`: eight small files were downloaded over
HTTPS and hashed, and the weight digest/size matched that revision's LFS metadata.
The model card declares Apache-2.0, but LICENSE and SOURCE.txt in the DMG are
bundler-added and absent from that revision; their notice review remains open.
Signed App embedding remains required. The
large DMG stays on local SSD; only file metadata is committed.

Read-only local installation inspection found `/Applications/Vox Agent.app`
4.2.4 (build 20261001.2), and a development build copy 4.1.0. Neither inspected
copy bundled the model/helper. No installation was changed. The local signing
identity query returned zero valid identities; production trusted updates remain
gated on Developer ID, notarization, and updater trust configuration.

## Verification

osstack task `task_8d4acc70`, run
`run_13bd9feb-4c6d-4ecf-8b35-0ca4b0bcd1f5`: 26 tests passed, covering publication,
model inspection, installation inventory, frozen engine and runtime dependencies;
Ruff and build-script shell syntax passed. Real read-only DMG inspection and
successful detach also completed. The broader Python run passed 1,754 tests
with 4 skips and one asyncio subprocess-finalizer warning (`Event loop is closed`);
that warning remains unresolved and is not a clean-warning claim. Root npm audit
reported zero vulnerabilities after the compatible busboy 3.2.2 lockfile patch;
API tests passed 87/87 and Web tests 17/17. Web typecheck initially lacked the
built contracts package, then passed after the required contracts build. macOS emitted hdiutil deprecation notices;
future migration to diskutil image requires compatibility validation.

Claude CLI requested model `claude-opus-5-5`. First static audit identified
Python hashing compatibility, snapshot TOCTOU, ancestor symlinks, failed-detach
cleanup, and atomic evidence publication. These were addressed with regression
coverage. The tool-less review is independent static analysis, not a runtime test.
The second requested review produced no stdout or stderr after more than ten
minutes and was terminated; it is not counted as a pass. First-review metadata
confirmed the actual model as `claude-opus-5-5`. Post-fix validation above was
performed by the host and osstack, not by the incomplete second review.

## Remaining gates

U00 requires merge/publication; U01 still needs bundler-added notice review and broader
fixture/device coverage. U02 signing/Sparkle spike and U03–U14 model store,
resumable transfer, bridge migration, differential updates, rollback and hardware
acceptance are not implemented by this tranche. Existing mobile dependency
advisories still block required CI; no security gate is disabled. No production
service, installed App, user history, or Feishu tenant was changed by this work.


2026-10-07 incremental evidence: [pinned downloader full audit snapshots](pinned-download-audits/README.md) retain historical blockers, complete verdicts and scope hashes. [Optional manual model archive](model-media-archive.md) is a separate operator transport aid, not a ZIP downloader or completed signed DMG release. Earlier inventory/remaining-gate statements above describe their dated tranche.

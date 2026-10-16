# Final engineering review — 2026-10-16

Verdict: PASS for preparing the six-asset additive native-source/object-code
replacement kit with the bounded claims below. It is ready for a concrete
upload decision, not already delivered or a legal certification. Publication
still depends on historical audio rights and applicable repository gates.

## Findings fixed from v3

1. Each tag's local manifest omitted build_voxagent_dmg.sh although the file was
   in the ZIP/global manifest. All 47 tag-input files were compared byte-for-byte
   with their stated immutable Git tag commit; all match. Per-tag manifests now
   list all actual files. The two historical server-source byte patterns match
   the corresponding frozen code as recorded, not an inferred source label.
2. Historical scripts/specs were insufficiently distinguished from an executable
   modern procedure. The onedir spec is not the actual historical onefile spec;
   version ranges and older freezes do not reconstruct newer helpers. Their
   original bytes are preserved only as provenance. A separately documented
   offline native adapter now builds the seven included sources, preserving the
   upstream libvorbis configure edit. All adapter changes are recorded: local
   verified archives instead of network downloads; automatic archive compression
   detection; static-only Ogg; current CMake policy compatibility; fresh scratch
   path; optional version-string test patch. It neither changes system settings
   nor installs packages. Full adapter build passed on this Mac mini.
3. Reproduction instructions lacked a complete diagnostic-generation utility and
   exact source patch/raw logs. They are now included. The generator requires
   CPython 3.12, creates separate library-only and diagnostic copies, verifies
   signatures and confirms non-server members of the diagnostic stay identical.
4. Relinker accepted a thin arm64 Mach-O executable as if it were a dylib, and a
   short header could raise struct.error. It now requires at least a 32-byte
   header and MH_DYLIB. Two regression cases pass; all six relinker tests pass.
   This remains an input-format check, not proof of API/behavior compatibility.
5. “No audio in the package” was too broad: original native source archives have
   14 upstream test fixtures. They are inventoried and retained unchanged with
   complete upstream sources. Neither former osvox test_audio blob nor the new
   synthetic pair is included. Only text reports go to Library.
6. Source/wheel/build-recipe provenance lived outside the kit. The six original
   asset hashes/sizes, helper hashes, tag commits, exact source correspondences,
   published-wheel native comparison, pinned upstream tree/blob evidence and
   source-notice comparison are now inside the kit. Four retained upstream build
   files match their pinned Git blobs; component notices match archive members.

## Verification performed or retained

- Seven source archives: current official HTTPS downloads/mirrors match local
  SHA256; no detached-signature authentication claim. Tar paths checked; no
  absolute or parent traversal paths. Native notice texts match exact archive
  members. All 47 tag inputs match immutable Git commit bytes. Eight unique
  historical code/shell inputs passed syntax/compile checks without execution.
- Earlier three-helper object replacement, signature, unchanged-server --help
  and minimal modified-library PCM tests retained with exact coverage. The
  initial wrong-Python diagnostic crashes/sandbox failures are labeled, not
  counted as passes. Earlier complete v4.2.8.1 app-copy signing/bootstrap retained.
- New full native build from all seven archives succeeded. Result SHA256:
  27726b66d144ee21e7e38627cb04e3d8d23d97c0623d7baec9f0d0da995a26d8.
  Only libSystem is an external dependency; 40 public sf_* symbols equal the
  original. This is a new modified build, not a historical bit-identical rebuild.
- New full-codec diagnostic succeeded in all three frozen helper environments:
  WAV PCM16 and FLAC PCM16 exact sample roundtrips; Vorbis, Opus and MP3 encode/
  decode succeeded with 12,288 decoded frames at 16 kHz. Fifteen format cases,
  generated data only. No model, GUI, microphone, listener or provider involved.
- New scripts: relevant six unit tests and scoped Ruff passed. Previous 32 Qwen
  boundary tests and synthetic-fixture repeatability checks remain applicable;
  unrelated suites were not rerun. No paid CI was requested.

## Claims deliberately excluded

No claim of arbitrary library modification compatibility, exhaustive codec/ABI
coverage, inference quality, all-app/version qualification, notarization or
bit-for-bit historical reproducibility. No recovery of newer full pip locks,
exact historical Python patch/build or actual generated PyInstaller spec/hooks
is asserted. These are provenance limitations; the tested object-code route
preserves the embedded interpreter/modules and does not need their reconstruction
merely to replace this native library. No three-year source offer is made.

LGPL-2.1 6(a)/(d) is the chosen source/object-code and same-download-place route.
The original assets supply unchanged frozen objects; this kit supplies complete
versioned native sources, recorded modifications/build utilities and a practical
replacement path. Prompt license/copyright notices and applicable permissions
remain required. The final upload/download verification is still unexecuted;
engineering PASS does not by itself certify every legal issue or audio right.
A Git-bundle recovery drill is relevant only before a separately authorized
history rewrite, not a prerequisite for adding these materials.

## Repository gate snapshot

PR99 was Draft, conflict-free/mergeable=true but mergeable_state=blocked at head
63ccd0982f6d90d983c1291f2ea04d51e61c0734 before this review's code/doc update.
No reviews, no check-runs or statuses were reported. Main protection requires
one approving review, dismisses stale reviews, requires last-push approval,
enforces rules for admins, requires conversation resolution, and disallows
force pushes/deletions. No required_status_checks field was returned in that
protection object. Missing/skipped CI is not a successful CI result. Do not
self-approve or bypass these gates. A fresh post-push snapshot belongs in the
handoff; ready-for-review and a qualifying latest-push approval are still needed.

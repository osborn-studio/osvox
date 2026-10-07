# Native offline model import — 2026-10-07

## Product behavior

The local ASR settings page offers an explicit directory picker for a previously downloaded Qwen model. No network download occurs. Source files remain unchanged; accepted verified cache is reused even if the source is subsequently unavailable. Import does not select a provider, start or restart ASR, or enable a final-pass setting.

The compiled Qwen catalog pins the revision and hashes. First installation validates in a private staging store, then exclusively renames it to Components. A failed first import leaves Components absent, preserving the legacy resolver path. Existing caches retain ModelStore verification and locking. The parent import lock prevents concurrent GUI imports; exclusive publication also rejects concurrent root creation.

The UI runs verification off the main thread and shows an indeterminate progress indicator and bounded error text. Closing settings does not cancel the detached import. There is no byte progress or cancellation control yet. A crash before publication can leave staging residue; no automatic deletion is performed. An fsync failure after publication reports unconfirmed durability and preserves the installed root.

## Validation

osstack task `task_3caaf3f5`, final run `run_2e980e78-fa0c-4fe0-86c7-c0806ddb7c74`: execution and diff verification exit 0. Production importer harness uses isolated tiny synthetic files: wrong source, first atomic publication, verified reuse, writer contention, tampered-cache preservation, unsafe parent permissions, symlink rejection, regular-file root rejection, and cancellation before writes. Existing manifest verifier and native Swift build passed; Ruff passed. CLT linker warnings remain; this is not a full XCTest claim.

Two failed Loop attempts remain recorded. The first harness contained throwing expressions in nonthrowing assertion autoclosures. The retry exposed Foundation path normalization to a symlinked ancestor. Tests now pass Python-canonicalized paths directly and explicitly make the synthetic read-only projection writable before tampering it. Production filesystem security was not relaxed.

Real folder-picker interaction, VoiceOver, physical microphone, full-size model import, interruption/power loss and second-device installation are NOT_RUN. This implements offline import UI; it does not complete background downloads, signed updates, delta updates or release qualification.

## Audit

Bounded Claude CLI completed: sole modelUsage/canonicalModel claude-sonnet-5-5, firstParty, is_error false. Static verdict: no blockers for the attached snapshot; not GUI or release approval. Raw result and frozen source hashes remain under ignored build/. List-price estimate USD 0.2309198 is not an actual subscription charge. Two nonblocking error-mapping findings were subsequently corrected and independently recompiled/retested; these small follow-up changes were not part of that frozen audit. Other findings remain explicit limitations: post-publication cancellation/error retains the published root, strict symlink/permission source rejection, settings closure does not cancel, crash residue and no power-loss durability proof. The harness uses Swift language mode 5, matching the production package language mode despite the Swift 6.2 toolchain. No production deployment or CI-triggering push occurred in this batch.

Follow-up Sonnet5.5 static review in build/small-bundle-sonnet.json covers the final importer error mapping and UI catch changes with unchanged source hashes; no blockers in shown code. Dependency sources were omitted from this follow-up and remain covered only by the earlier complete snapshot review plus actual final compile. This is not a fresh full implementation audit or GUI acceptance.

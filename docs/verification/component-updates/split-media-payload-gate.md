# Split-media App equivalence gate — 2026-10-07

T07 requires online and offline media to carry the same App bytes, with model data outside the App. `scripts/verify_app_equivalence.py` now provides a read-only comparison gate: complete relative paths, entry kinds, POSIX modes (including App root), ordinary file sizes/SHA-256 and relative symlink targets must match. Absolute and escaping bundle links, special entries, missing executable and failed directory scans reject the comparison. Framework-style internal links are compared without following them during the walk.

```sh
python3 scripts/verify_small_app_bundle.py --app /absolute/online/Vox\ Agent.app
python3 scripts/verify_small_app_bundle.py --app /absolute/offline/Vox\ Agent.app
python3 scripts/verify_app_equivalence.py --online-app /absolute/online/Vox\ Agent.app --offline-app /absolute/offline/Vox\ Agent.app
```

This gate does not create media, copy Apps, mount images, sign anything, execute either App or inspect credentials. The small-App guard is separate; equality alone does not prove absence of bundled models. Model assets are separately verified against the compiled catalog before native import. A trusted local operator controls these paths; hostile concurrent same-UID mutation is outside this snapshot's guarantee. Extended attributes, ACLs, hardlink topology, timestamps, signing validity, notarization and mount/Finder behavior are not compared. Matching payloads are not evidence of a trustworthy or runnable App.

## Remaining production sequence

1. Produce and verify a small App, provide a final pre-signed helper and validated notices, prepare the common App, then sign the outer App without changing that helper. Revalidate the preparation record and complete signing before media generation. Developer ID/notarization and the approved bridge identity are prerequisites for a production package; never re-sign a copied App ad hoc to make the comparison pass.
2. Use that exact approved App tree in both staging roots. Keep all model media under offline `OfflineAssets`, outside `.app`; preserve original model and installed App until import/recognition is confirmed.
3. Run both small-App guards and this complete payload comparison. Verify signing on both staged copies independently. Do not rebuild or modify one copy after comparing it.
4. Build online/offline DMGs, mount both read-only and repeat payload/signing comparisons against the mounted App copies. Record artifact digests, operator, OS, pinned model/catalog revision and retained source location.
5. On an authorized test device, import the model from `OfflineAssets` using the existing native folder importer, confirm compiled hash validation without network, then follow the approved export→quit→replace→recognition sequence. A microphone, login, outbox and original-data preservation check is required. Keep rollback media; no automated cleanup is introduced.

The repository's old `build_qwen_offline_dmg.sh` still embeds a model and changes/re-signs the copied App. It is a legacy path, not the compliant T07 producer; this new verifier would reject equivalence after those changes. Replacing that producer and delivering signed runtime-complete, byte-identical DMGs remain implementation/acceptance tasks, not complete merely because this verifier passes fixtures.

Thirteen isolated fixtures cover equal payloads with external assets, changed bytes/modes/added or missing entries, link mismatch, matching internal links, escape rejection and scan failure. Together with archive/small-App fixtures, osstack runs 26 packaging cases. GitHub workflow explicitly selects these tests; no push or CI run is claimed. Real App trees, mounted DMGs, installed GUI and device flow remain NOT_RUN; specialist VoiceOver DEFERRED.


Initial osstack task_c1b2c290/run_d4bd9e7d-c288-4ade-a069-1431c098584e passed the eight-case gate. Actual Sonnet5.5 firstParty static review returned no scope blocker (is_error=false, sole canonical/modelUsage match; USD0.0866398 list estimate, not a paid receipt). Original complete verdict and frozen two-file manifest are in split-media-audits. After that frozen review, a distinct-copy guard and five regressions were added: same-copy rejection, same-sized changed bytes, directory mode, absolute link and FIFO. These subsequent changes passed independent osstack task_fba43e53/run_7328cd48-5151-4f71-b903-527e98819cfc with all 26 combined packaging cases, Ruff and diff. They are not claimed to be in the frozen audit. Workflow YAML parsed locally; no CI triggered. Both app roots must exist and be independent; missing paths fail closed. This advances a T07 validation prerequisite, not the DMG producer or release acceptance.

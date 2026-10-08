# Read-only model checkpoint capacity diagnostics

Date: 2026-10-08 (Asia/Shanghai). This completes the operator diagnosis slice;
bounded cache reclamation, background/range downloads, and release acceptance remain separate.

When a model download refuses admission after four mirror jobs, four quarantines,
four retained jobs, or a full checkpoint container, inspect the **private parent
directory used by the model downloader**:

```sh
python3 scripts/inspect_model_checkpoints.py --parent /absolute/private/model-cache-parent
```

The command looks only for `VoxAgentModelDownloadCheckpoints` directly below the
provided parent. It does not create a missing container, acquire or replace locks,
open model payloads, hash their content, move files, fix permissions, or delete anything.
It makes no HTTP or model requests. Exit 0 means a diagnostic report was produced;
exit 2 means inspection is unconfirmed. It does not mean a model or download is healthy.

The JSON includes opaque entry IDs, name-category counts, file counts, logical
byte totals, and four independent capacity-pressure signals matching the current
runtime thresholds. Unknown names are never printed. Logical bytes are neither
allocated disk usage nor reclaimable space. An entry's category follows its name;
it does not establish provenance, verified content, age, lease ownership, or deletion safety.
An already-existing job may still work when `newMirrorJob` is true. Existing-only
post-install cleanup remains separate and does not allocate an unused mirror job.

Inspection uses descriptor-relative metadata and rejects symlink components,
foreign/group-readable entries, multi-linked files, special files, nested directory
trees and more than 128 entries per directory. It scans only the container and one
child level. Directory replacement/change detected during a scan is unconfirmed.
Because no leases are taken, this is a best-effort observation, **not an atomic snapshot**:
concurrent same-inode payload changes or a mutation after a check can remain undetected.
Close Vox before using the report for manual recovery planning; preserve data and
obtain explicit deletion approval before any separate reclamation operation.

Automated acceptance covers missing-container noncreation, four-job/quarantine/
retained pressure, byte preservation, payload-open refusal, opaque unknown names,
symlink/hardlink/FIFO/public-mode refusal, excessive entries, nested directories,
and absolute nontraversing input. Synthetic fixtures do not establish real-device
cache health or deterministic race coverage.

```sh
python3 -m pytest -q tests/test_model_checkpoint_inspection.py
ruff check scripts/inspect_model_checkpoints.py tests/test_model_checkpoint_inspection.py
```

osstack verification and the source-bound Sonnet 5.5 audit are recorded alongside
this document in `model-checkpoint-diagnostics/`. Their scope is this utility and
its tests; they do not approve installation, publishing, or cloud activation.

Local result: 12 tests passed, Ruff and the isolated osstack verifiers exited 0,
and the CLI missing-container smoke passed without creation. The Sonnet request
reached its 150-second bound without a terminal verdict or modelUsage; audit is
**NOT_PASSED / actual model unconfirmed**. No repeated audit was started.

# Preserved checkpoint archive recovery

Date: 2026-10-08 (Asia/Shanghai). This is an **operator-invoked quota recovery**
tool, not an automatic garbage collector or disk cleanup task. No real-user cache
was moved by this implementation's tests.

The runtime preserves corrupt complete files as `.quarantine-UUID`, and keeps
nonempty post-install jobs as `.retained-job-UUID`. Four of either category can
block a subsequent preservation operation. The tool previews specific opaque IDs
from `inspect_model_checkpoints.py`, then moves those selected artifacts into a
fresh private sibling `VoxAgentModelRecovery-UUID` directory. Bytes stay on the
same filesystem. It releases container entry/quarantine/retained quotas, **not
disk space**, and never touches installed model directories or active checkpoint
jobs. Historical lock files remain; a lock-heavy container may still be blocked.

## Explicit two-step workflow

Close Vox first. Inspect and choose only the relevant opaque entry IDs. Save the
preview with a private umask; review it before requesting an actual operation:

```sh
umask 077
python3 scripts/archive_model_checkpoints.py --parent /absolute/private/model-cache-parent \
  --preview-id <opaque-id> > /private/plan.json
# Only after approving the exact selection and archive operation:
python3 scripts/archive_model_checkpoints.py --parent /absolute/private/model-cache-parent \
  --apply-plan /private/plan.json
```

Preview is read-only and acquires no leases. Apply requires the existing admission
lock plus **every** observed historical job lease exclusively and nonblocking.
Vox's current runtime never unlinks those job locks, so taking all of them covers
a retained directory whose original name was renamed. Missing admission locks,
no job-lock provenance, an active lease, changed metadata, unsafe entries or
unsupported exclusive rename prevent application. This is a cooperative-runtime
contract; it is not a defense against malicious concurrent code using the same
OS account, ignoring leases, deleting old lock inodes, or mutating source data.

The plan binds the container identity, complete bounded top-level roster, selected
entries and their flat children using inode, owner, mode, link count, size and
nanosecond times. It does **not** hash payload bytes or establish model validity.
Unknown filenames are opaque in the preview. Only exact UUID-form quarantines
(regular files) and retained jobs (flat directories) are selectable. Maximum eight
entries per operation, 128 top-level entries, 128 children per selected directory.
Symlinks, hardlinks, foreign owners, public permissions and special files are rejected.

## Failure and recovery

The archive directory is create-only; an existing destination is never overwritten.
A private `receipt.json` with the complete intent and selected generated names is
flushed before any rename. Each move uses the platform's no-overwrite rename.
The archive and source directories are flushed before success is reported.

If an error or crash occurs, **do not replay the original plan automatically**.
Some selected entries may already be in the sibling archive; others may remain in
the checkpoint container. Application returns `unconfirmed` plus the archive ID
and moves confirmed in memory when available. After a process crash, compare the
durable intent with both locations manually. Preserve both directories. Get a new
preview before any further move. The receipt is intent, not an atomic transaction
commit or a claim that all moves occurred. No automatic rollback, deletion, restore
or quota bypass runs on failure.

After successful archival, retry the explicit model operation in Vox. If its quota
is still blocked, inspect again; active mirror jobs, accumulated historical locks,
unknown files or other limits are separate conditions and are not silently swept.
Archive deletion and restoration require separate user authorization. This utility
is not called by startup, the downloader, the GUI or a timer.

## Verification scope

Synthetic verification exercises intact payload preservation, read-only preview,
admission/job lease refusal, stale metadata/roster, unselectable active and unknown
names, partial rename failure with durable intent, collision refusal, missing-lock
noncreation, private plan input and invalid selection/symlink rejection. An actual synthetic child is SIGKILLed after the first rename: intent and bytes survive, stale replay is refused, and a fresh remaining selection obtains the released leases. It does not
establish receiving-device GUI acceptance, hostile same-user race safety, power-loss
durability or real-user cache recovery. CI and audit evidence are source-bound;
the previous diagnosis-only audit timeout remains recorded, not relabeled as passed.

Local result: 25 tests and Ruff passed via the final osstack run; the real CLI
preview/apply smoke preserved synthetic bytes. Claude Code 2.1.291 responded to
`--version`, but the requested Sonnet 5.5 medium-effort audit produced zero stdout
and stderr before the 240-second limit. Actual provider/model and verdict remain
UNCONFIRMED; audit NOT_PASSED. The subprocess group was stopped at the bound.
Later defensive unsupported-symbol handling and SIGKILL validation were checked
independently and have separate final source hashes. This code is held locally,
not pushed or included in the previous remote CI pass.

"""Conservative orphan workspace recovery, under the server-wide VM slot lock.

Never kill a process by a saved PID. A live reference or unverifiable process
inventory blocks cleanup. Workspaces without our durable ownership receipt are
quarantined for operator inspection. Guests have no host filesystem mounts.
"""

import json
import os
from pathlib import Path
import re
import shutil
import stat


def owned_directory(path, uid):
    st = path.lstat()
    return stat.S_ISDIR(st.st_mode) and st.st_uid == uid and not st.st_mode & 0o077


def live_references(folder, proc=Path("/proc")):
    """Linux-only, fail closed if any same-user process cannot be inspected."""
    references = []
    for entry in proc.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if entry.stat().st_uid != os.getuid():
                continue
            command = (entry / "cmdline").read_bytes()
            if os.fsencode(str(folder)) in command:
                references.append(int(entry.name))
        except FileNotFoundError:
            continue  # Process exited during inventory.
        except PermissionError as error:
            raise RuntimeError("Cannot verify owned process inventory") from error
    return references


def recover(work_root, references=live_references):
    """Caller MUST hold the same global lock used by every VM launcher."""
    work_root = Path(work_root)
    uid = os.getuid()
    if work_root.resolve() != work_root.absolute() or not owned_directory(work_root, uid):
        raise ValueError("Untrusted dedicated workspace root")
    plans = []
    # Preflight all entries before deleting anything. Unknown entries are preserved.
    for folder in work_root.iterdir():
        if not re.fullmatch("probe-[0-9a-f]{32}", folder.name) or not owned_directory(folder, uid):
            raise ValueError("Unknown workspace: operator reconciliation required")
        receipt = folder / "lease-owner.json"
        st = receipt.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != uid or st.st_mode & 0o077:
            raise ValueError("Untrusted ownership receipt")
        value = json.loads(receipt.read_text())
        if value != {"schema": 1, "owner_uid": uid, "workspace": str(folder)}:
            raise ValueError("Ownership receipt mismatch")
        if references(folder):
            raise RuntimeError("Workspace still referenced by a live process")
        plans.append(folder)
    for folder in plans:
        # Recheck immediately; no new controller may launch while caller holds lock.
        if references(folder):
            raise RuntimeError("Live process appeared; cleanup stopped")
        shutil.rmtree(folder)
    return {
        "recovered": [p.name for p in plans],
        "workspaces_remaining": len(list(work_root.iterdir())),
    }


def record_owner(folder):
    folder = Path(folder)
    value = {"schema": 1, "owner_uid": os.getuid(), "workspace": str(folder)}
    fd = os.open(
        folder / "lease-owner.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(fd, "w") as stream:
        json.dump(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

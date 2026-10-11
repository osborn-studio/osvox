"""Fresh, bounded host evidence for a quarantined dispatcher lease.

Installed root-owned beside dispatch.py; runs as the dedicated repository UID.
The global VM lock must remain held while orphan recovery and inventory run.
No process is killed, no GitHub API is called, and unknown workspaces fail closed.
"""

import fcntl
import json
import os
from pathlib import Path
import re
import sys
import time

from linux_runtime_recovery import live_references, recover


def reconcile(root, nonce, lock_path, recovery=recover, references=live_references):
    if not re.fullmatch(r"[0-9a-f]{32}", nonce):
        raise ValueError("Invalid reconciliation nonce")
    root = Path(root)
    with Path(lock_path).open("r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if references(root / "work"):
            raise RuntimeError("Owned VM processes remain; keep lease quarantined")
        receipt = recovery(root / "work")
        if receipt["workspaces_remaining"] != 0 or references(root / "work"):
            raise RuntimeError("Incomplete cleanup; keep lease quarantined")
        return {
            "status": "QUIESCENT_RECONCILED",
            "nonce": nonce,
            "root": str(root),
            "owner_uid": os.getuid(),
            "observed_at": time.time(),
            "remote_processes_absent": True,
            "owned_workspace_absent": True,
            "recovery": receipt,
        }


if __name__ == "__main__":
    print(json.dumps(reconcile(
        Path(__file__).resolve().parent.parent,
        sys.argv[1],
        "/var/lock/osborn-ci-vm-capacity.lock",
    )), flush=True)

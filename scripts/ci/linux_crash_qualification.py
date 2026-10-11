"""Bounded KVM controller-death probe. No GitHub credentials or network."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

from linux_jit_lease import BASE, PIN, ROOT, forbid_new_privileges
from linux_runtime_recovery import record_owner, recover

LOCK = Path("/var/lock/osborn-ci-vm-capacity.lock")


def child(folder):
    with LOCK.open("r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder.mkdir(mode=0o700)
        record_owner(folder)
        subprocess.run(
            [
                "qemu-img",
                "create",
                "-q",
                "-f",
                "qcow2",
                "-F",
                "qcow2",
                "-b",
                str(BASE),
                str(folder / "disk.qcow2"),
            ],
            check=True,
            timeout=30,
        )
        expected_parent = os.getpid()

        def prepare():
            forbid_new_privileges()
            if os.getppid() != expected_parent:
                os._exit(125)

        vm = subprocess.Popen(
            [
                "qemu-system-x86_64",
                "-enable-kvm",
                "-cpu",
                "host",
                "-smp",
                "1",
                "-m",
                "256",
                "-S",
                "-display",
                "none",
                "-monitor",
                "none",
                "-serial",
                "none",
                "-nic",
                "none",
                "-drive",
                f"file={folder}/disk.qcow2,format=qcow2,if=virtio",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=prepare,
        )
        time.sleep(2)
        if vm.poll() is not None:
            raise RuntimeError("KVM process did not remain alive")
        print(json.dumps({"vm_pid": vm.pid, "folder": str(folder)}), flush=True)
        time.sleep(90)  # Outer process deliberately SIGKILLs this controller.


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        folder = Path(sys.argv[2])
        if (
            folder.parent != ROOT / "work"
            or folder.name != "probe-" + uuid.UUID(folder.name[6:]).hex
        ):
            raise ValueError("Invalid owned probe path")
        child(folder)
        return
    if len(sys.argv) != 1:
        raise ValueError("No arguments accepted")
    if hashlib.sha256(BASE.read_bytes()).hexdigest() != PIN:
        raise ValueError("Image digest mismatch")
    folder = ROOT / "work" / ("probe-" + uuid.uuid4().hex)
    controller = subprocess.Popen(
        [sys.executable, __file__, "--child", str(folder)], stdout=subprocess.PIPE, text=True
    )
    vm_handle = None
    result = {
        "status": "FAILED",
        "scope": "dedicated_uid_kvm_controller_death",
        "cross_repository": "NOT_TESTED",
        "guest_boot": "NOT_TESTED",
    }
    try:
        import select

        if not select.select([controller.stdout], [], [], 40)[0]:
            raise RuntimeError("Controller readiness timeout")
        ready = json.loads(controller.stdout.readline())
        vm_handle = os.pidfd_open(ready["vm_pid"])
        with LOCK.open("r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                result["concurrent_lease_refused"] = True
            else:
                raise RuntimeError("Controller did not hold shared slot")
        controller.kill()
        controller.wait(timeout=10)
        if not select.select([vm_handle], [], [], 15)[0]:
            raise RuntimeError("QEMU survived controller death")
        result["qemu_parent_death_cleanup"] = True
        with LOCK.open("r+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result["global_slot_reacquired"] = True
            result["recovery"] = recover(ROOT / "work")
        if folder.exists():
            raise RuntimeError("Owned workspace survived reconciliation")
        result["status"] = "KVM_CONTROLLER_CRASH_RECOVERY_PASSED"
    finally:
        if controller.poll() is None:
            controller.kill()
            controller.wait(timeout=10)
        if vm_handle is not None:
            # pidfd binds cleanup to this exact owned process, never a reused PID.
            try:
                signal.pidfd_send_signal(vm_handle, signal.SIGTERM)
            except ProcessLookupError:
                pass
            os.close(vm_handle)
        path = ROOT / "evidence/controller-crash-qualification.json"
        path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()

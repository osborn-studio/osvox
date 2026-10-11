"""Forced SSH entry point: no interactive shell or arbitrary host command."""

import os
import pathlib
import re

command = os.environ.get("SSH_ORIGINAL_COMMAND", "")
match = re.fullmatch(r"lease ([1-9][0-9]{0,19}) (420|1500)", command)
if not match and command not in ("status", "qualify"):
    raise SystemExit("Denied: expected a bounded single-use lease")
uid = os.getuid()
if uid == 0:
    raise SystemExit("Denied: unprivileged identity required")
# PAM must place every controller/VM child under the dedicated aggregate slice.
entry = next(
    (
        x.split(":", 2)[2]
        for x in pathlib.Path("/proc/self/cgroup").read_text().splitlines()
        if x.startswith("0::")
    ),
    "",
)
marker = "/user-" + str(uid) + ".slice"
if marker not in entry:
    raise SystemExit("Denied: dedicated resource slice missing")
slice_path = pathlib.Path("/sys/fs/cgroup" + entry.split(marker)[0] + marker)
if int((slice_path / "memory.max").read_text()) > 20 * 1024**3:
    raise SystemExit("Denied: memory limit missing")
if int((slice_path / "pids.max").read_text()) > 512:
    raise SystemExit("Denied: process limit missing")
quota, period = (slice_path / "cpu.max").read_text().split()
if quota == "max" or int(quota) > 8 * int(period):
    raise SystemExit("Denied: CPU limit missing")
if command == "status":
    import json
    import fcntl

    with open("/var/lock/osborn-ci-vm-capacity.lock", "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            available = True
        except BlockingIOError:
            available = False
    print(
        json.dumps(
            {"identity": "osvoxci", "resource_limits_verified": True, "slot_available": available}
        )
    )
    raise SystemExit(0)
if command == "qualify":
    os.execve(
        "/usr/bin/timeout",
        [
            "timeout",
            "--kill-after=30",
            "650",
            "/usr/bin/python3",
            "/var/lib/osvox-ci/controller/linux_vm_probe.py",
        ],
        {"PATH": "/usr/bin:/bin", "HOME": "/var/lib/osvox-ci", "LANG": "C.UTF-8"},
    )
env = {"PATH": "/usr/bin:/bin", "HOME": "/var/lib/osvox-ci", "LANG": "C.UTF-8"}
os.execve(
    "/usr/bin/timeout",
    [
        "timeout",
        "--kill-after=30",
        "1750",
        "/usr/bin/python3",
        "/var/lib/osvox-ci/controller/linux_jit_lease.py",
        match[1],
        match[2],
    ],
    env,
)

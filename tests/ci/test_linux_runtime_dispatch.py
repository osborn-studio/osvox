"""The host SSH capability is bounded; guest jobs cannot request arbitrary commands."""

import os
from pathlib import Path
import runpy

import pytest

SOURCE = Path(__file__).resolve().parents[2] / "scripts/ci/linux_runtime_dispatch.py"


@pytest.mark.parametrize(
    "command",
    [
        "bash",
        "lease 123 9999",
        "lease 123 420; id",
        "lease ../1 420",
        "lease 1 420\nid",
        "scp -t /tmp",
        "",
    ],
)
def test_arbitrary_host_commands_are_denied(monkeypatch, command):
    monkeypatch.setenv("SSH_ORIGINAL_COMMAND", command)
    with pytest.raises(SystemExit, match="Denied"):
        runpy.run_path(str(SOURCE))


def configure_limits(monkeypatch, *, memory="21474836480", cpu="800000 100000", pids="512"):
    monkeypatch.setattr(os, "getuid", lambda: 1234)
    values = {
        "/proc/self/cgroup": "0::/user.slice/user-1234.slice/session-1.scope\n",
        "/sys/fs/cgroup/user.slice/user-1234.slice/memory.max": memory,
        "/sys/fs/cgroup/user.slice/user-1234.slice/cpu.max": cpu,
        "/sys/fs/cgroup/user.slice/user-1234.slice/pids.max": pids,
    }
    original = Path.read_text
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda self, *a, **kw: (
            values[str(self)] if str(self) in values else original(self, *a, **kw)
        ),
    )


def test_exact_lease_executes_fixed_program_with_clean_environment(monkeypatch):
    configure_limits(monkeypatch)
    monkeypatch.setenv("SSH_ORIGINAL_COMMAND", "lease 123 1500")
    monkeypatch.setenv("UNTRUSTED_HOST_VARIABLE", "must not reach controller")
    calls = []
    monkeypatch.setattr(os, "execve", lambda *args: calls.append(args))
    runpy.run_path(str(SOURCE))
    program, args, env = calls[0]
    assert program == "/usr/bin/timeout"
    assert args[-3:] == ["/var/lib/osvox-ci/controller/linux_jit_lease.py", "123", "1500"]
    assert env == {"PATH": "/usr/bin:/bin", "HOME": "/var/lib/osvox-ci", "LANG": "C.UTF-8"}


@pytest.mark.parametrize("limit", ["memory", "cpu", "pids"])
def test_missing_or_excessive_resource_limits_block_launch(monkeypatch, limit):
    config = {"memory": "21474836481", "cpu": "max 100000", "pids": "513"}
    configure_limits(monkeypatch, **{limit: config[limit]})
    monkeypatch.setenv("SSH_ORIGINAL_COMMAND", "lease 123 420")
    with pytest.raises(SystemExit, match="Denied"):
        runpy.run_path(str(SOURCE))

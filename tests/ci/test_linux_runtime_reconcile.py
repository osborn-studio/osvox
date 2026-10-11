import fcntl
import importlib.util
from pathlib import Path
import sys

import pytest

SOURCE = Path(__file__).parents[2] / "scripts/ci"
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location("reconcile", SOURCE / "linux_runtime_reconcile.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_busy_global_slot_never_recovers(tmp_path):
    lock_path = tmp_path / "lock"
    lock_path.touch()
    with lock_path.open("r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            m.reconcile(tmp_path, "a" * 32, lock_path,
                        recovery=lambda _: pytest.fail("Must not clean a busy VM"))


def test_unknown_workspace_preserved(tmp_path):
    work = tmp_path / "work"
    work.mkdir(mode=0o700)
    (work / "user-file").write_text("keep")
    lock = tmp_path / "lock"
    lock.touch()
    with pytest.raises(ValueError):
        m.reconcile(tmp_path, "a" * 32, lock, references=lambda _: [])
    assert (work / "user-file").read_text() == "keep"


def test_live_process_blocks_recovery(tmp_path):
    lock = tmp_path / "lock"
    lock.touch()
    with pytest.raises(RuntimeError):
        m.reconcile(tmp_path, "a" * 32, lock, references=lambda _: [123],
                    recovery=lambda _: pytest.fail("Live process must block cleanup"))


def test_empty_private_workspace_has_nonce_bound_proof(tmp_path):
    (tmp_path / "work").mkdir(mode=0o700)
    lock = tmp_path / "lock"
    lock.touch()
    proof = m.reconcile(tmp_path, "b" * 32, lock, references=lambda _: [])
    assert proof["nonce"] == "b" * 32
    assert proof["remote_processes_absent"] is True
    assert proof["owned_workspace_absent"] is True
    with pytest.raises(ValueError):
        m.reconcile(tmp_path, "../../work", lock)

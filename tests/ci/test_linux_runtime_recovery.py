import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "recovery", Path(__file__).parents[2] / "scripts/ci/linux_runtime_recovery.py"
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def workspace(tmp_path):
    tmp_path.chmod(0o700)
    folder = tmp_path / ("probe-" + "a" * 32)
    folder.mkdir(mode=0o700)
    m.record_owner(folder)
    (folder / "owned.qcow2").write_bytes(b"synthetic")
    return tmp_path, folder


def test_owned_dead_workspace_recovered(workspace):
    root, folder = workspace
    result = m.recover(root, lambda _: [])
    assert not folder.exists() and result["workspaces_remaining"] == 0


def test_live_reference_blocks_without_killing(workspace):
    root, folder = workspace
    with pytest.raises(RuntimeError):
        m.recover(root, lambda _: [42])
    assert (folder / "owned.qcow2").exists()


def test_unknown_directory_preserves_everything(workspace):
    root, folder = workspace
    (root / "unrelated-user-data").mkdir()
    with pytest.raises(ValueError):
        m.recover(root, lambda _: [])
    assert folder.exists()


def test_missing_receipt_is_quarantined(workspace):
    root, folder = workspace
    (folder / "lease-owner.json").unlink()
    with pytest.raises(FileNotFoundError):
        m.recover(root, lambda _: [])
    assert folder.exists()


def test_symlink_receipt_and_directory_rejected(workspace):
    root, folder = workspace
    (folder / "lease-owner.json").unlink()
    (folder / "lease-owner.json").symlink_to(root / "missing")
    with pytest.raises(ValueError):
        m.recover(root, lambda _: [])
    assert folder.exists()


def test_late_process_reference_prevents_delete(workspace):
    root, folder = workspace
    calls = iter([[], [42]])
    with pytest.raises(RuntimeError):
        m.recover(root, lambda _: next(calls))
    assert folder.exists()

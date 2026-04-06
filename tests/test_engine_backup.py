"""Tests for engine.backup — automated data backup."""

import pytest
from pathlib import Path
from engine.backup import BackupManager


@pytest.fixture
def mgr(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    # Create fake data files
    (data_dir / "tasks.db").write_text("fake db")
    (data_dir / "agents.json").write_text('[]')

    return BackupManager(data_dir=data_dir, backup_dir=tmp_path / "backups")


class TestBackup:
    def test_create(self, mgr):
        result = mgr.create("test")
        assert result["files"] >= 2
        assert "test" in result["name"]

    def test_list(self, mgr):
        mgr.create("first")
        mgr.create("second")
        backups = mgr.list_backups()
        assert len(backups) == 2

    def test_restore(self, mgr, tmp_path):
        manifest = mgr.create("restore-test")
        # Delete original
        (tmp_path / "data" / "tasks.db").unlink()
        assert not (tmp_path / "data" / "tasks.db").exists()
        # Restore
        assert mgr.restore(manifest["name"])
        assert (tmp_path / "data" / "tasks.db").exists()

    def test_delete(self, mgr):
        manifest = mgr.create("delete-me")
        assert mgr.delete(manifest["name"])
        assert len(mgr.list_backups()) == 0

    def test_cleanup(self, mgr):
        for i in range(8):
            mgr.create(f"b{i}")
        removed = mgr.cleanup(keep_latest=3)
        assert removed == 5
        assert len(mgr.list_backups()) == 3

    def test_restore_nonexistent(self, mgr):
        assert not mgr.restore("nope")

    def test_empty_list(self, tmp_path):
        mgr = BackupManager(tmp_path / "data", tmp_path / "empty")
        assert mgr.list_backups() == []

from __future__ import annotations

import json
import shutil

from scripts.verify_windows_sqlite import build_evidence, run_lock_probe


def test_lock_probe_proves_waiting_writer_and_integrity(tmp_path) -> None:
    result = run_lock_probe(tmp_path / "probe", hold_seconds=0.15)

    assert result["status"] == "passed"
    assert result["journal_mode"] == "wal"
    assert result["busy_timeout_ms"] == 5000
    assert result["integrity_check"] == "ok"
    assert result["records_expected"] == result["records_actual"] == 2
    assert result["contender_wait_ms"] >= 100
    assert "probe" not in json.dumps(result)


def test_evidence_records_platform_without_paths_or_row_content() -> None:
    evidence = build_evidence(
        {
            "status": "passed",
            "journal_mode": "wal",
            "busy_timeout_ms": 5000,
            "integrity_check": "ok",
            "records_expected": 2,
            "records_actual": 2,
            "contender_wait_ms": 120,
        },
        platform_name="win32",
        generated_at="2026-07-19T00:00:00+00:00",
    )

    assert evidence["contract_version"] == "2026-07-19.windows-sqlite.1"
    assert evidence["windows_host"] is True
    assert evidence["host_platform"] == "windows"
    assert "path" not in json.dumps(evidence).lower()
    assert "holder" not in json.dumps(evidence).lower()


def test_lock_probe_releases_files_for_windows_cleanup(tmp_path) -> None:
    root = tmp_path / "cleanup"
    root.mkdir()

    assert run_lock_probe(root / "data", hold_seconds=0.05)["status"] == "passed"
    shutil.rmtree(root)

    assert not root.exists()

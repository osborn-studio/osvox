import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "scripts/ci"))
import linux_dispatch_service as service
from linux_dispatch_journal import LeaseJournal


def journal(tmp_path):
    tmp_path.chmod(0o700)
    return LeaseJournal(tmp_path / "journal.sqlite")


def test_disabled_does_not_query_or_start(tmp_path):
    j = journal(tmp_path)
    request = Mock()
    discover = Mock()
    lease = Mock()
    assert service.cycle({}, j, request, Mock(), discover, lease) == "DISABLED"
    request.assert_not_called()
    discover.assert_not_called()
    lease.assert_not_called()
    j.close()


def test_active_lease_quarantines_other_jobs(tmp_path, monkeypatch):
    j = journal(tmp_path)
    j.reserve("1-1-1", "osvox-prod-" + "a" * 32)
    monkeypatch.setattr(service, "reconcile_pending", lambda *args: [])
    discover = Mock()
    lease = Mock()
    assert (
        service.cycle({"routing_approved": True}, j, Mock(), Mock(), discover, lease)
        == "QUARANTINED"
    )
    discover.assert_not_called()
    lease.assert_not_called()
    j.close()


def test_unknown_registration_is_durable_and_not_retried(tmp_path, monkeypatch):
    j = journal(tmp_path)
    monkeypatch.setattr(service, "admit", lambda *args: (True, "admitted"))
    responses = [
        {"head_sha": "a" * 40, "run_attempt": 1},
        {"labels": ["bound"]},
        {"content": "eA=="},
    ]

    def request(path, **kwargs):
        if kwargs.get("method") == "POST":
            raise RuntimeError("unknown external outcome")
        return responses.pop(0)

    discover = Mock(return_value={"jobs": [{"admitted": True, "key": "1-1-1"}]})
    with pytest.raises(RuntimeError):
        service.cycle({"routing_approved": True}, j, request, Mock(), discover, Mock())
    assert len(j.pending()) == 1 and j.pending()[0][1] == "registration_unknown"
    j.close()
    restored = journal(tmp_path)
    with pytest.raises(RuntimeError, match="Unresolved lease"):
        restored.reserve("2-1-2", "wiki-prod-" + "b" * 32)
    restored.close()


def test_revalidate_stale_job_before_registration(tmp_path, monkeypatch):
    j = journal(tmp_path)
    monkeypatch.setattr(service, "admit", lambda *args: (False, "stale_job"))
    request = Mock(side_effect=[{"head_sha": "a" * 40}, {}, {"content": "eA=="}])
    lease = Mock()
    assert (
        service.cycle(
            {"routing_approved": True},
            j,
            request,
            Mock(),
            Mock(return_value={"jobs": [{"admitted": True, "key": "1-1-1"}]}),
            lease,
        )
        == "IDLE"
    )
    assert not j.pending()
    lease.assert_not_called()
    j.close()

from datetime import datetime, timezone
import json
import pytest
from engine.backup_alerts import AlertOutbox, CHECKS


def report(now, **overrides):
    return {"schema_version": 1, "checked_at_utc": datetime.fromtimestamp(now, timezone.utc).isoformat(),
            "checks": [{"name": name, "status": overrides.get(name, "ok"), "body": "private-marker"} for name in CHECKS - {"telemetry"}]}


def test_persistent_health_delay_dedup_recovery_and_failed_sender(tmp_path):
    path = tmp_path / "alerts.sqlite"
    store = AlertOutbox(path)
    store.observe(report(1000, https_delivery="unknown"), now=1000)
    assert store.pending(now=1000) == []
    store.close()
    store = AlertOutbox(path)
    store.observe(report(1300, https_delivery="attention"), now=1300)
    store.observe(report(1310, https_delivery="unknown"), now=1310)
    assert len(store.pending(now=1310)) == 1
    failed = []
    store.deliver(lambda body: failed.append(body), now=1310)
    assert store.pending(now=1311) == []
    received = []
    store.deliver(lambda body: received.append(body) or True, now=1371)
    assert failed == received
    assert "private-marker" not in received[0]
    store.observe(report(1380), now=1380)
    assert store.pending(now=1380)[0]["kind"] == "recovered"
    store.close()


def test_stale_missing_duplicate_and_bad_checks_are_not_healthy(tmp_path):
    store = AlertOutbox(tmp_path / "alerts.sqlite")
    store.observe(report(100), now=1000)
    assert "telemetry" in {x["name"] for x in store.pending(now=1000)}
    bad = report(1001)
    bad["checks"].append(bad["checks"][0])
    store.observe(bad, now=1001)
    assert len([x for x in store.pending(now=1001) if x["name"] == "telemetry"]) == 1
    with pytest.raises(ValueError):
        store.observe({}, now=float("nan"))
    assert all(set(json.loads(json.dumps(x))) == {"id", "name", "kind", "created"} for x in store.pending(now=1001))
    store.close()


def test_sender_exception_keeps_same_event_for_restart_retry(tmp_path):
    path = tmp_path / "alerts.sqlite"
    store = AlertOutbox(path)
    store.observe(report(1000, queue="attention"), now=1000)
    event = store.pending(now=1000)[0]
    def broken(_):
        raise RuntimeError("never retain private receiver detail")
    store.deliver(broken, now=1000)
    store.close()
    store = AlertOutbox(path)
    assert store.pending(now=1061)[0] == event
    store.close()


def test_full_outbox_refuses_new_observation_without_losing_pending(tmp_path):
    store = AlertOutbox(tmp_path / "alerts.sqlite")
    with store.db:
        store.db.executemany("INSERT INTO events(name,kind,created) VALUES ('queue','attention',?)", [(n,) for n in range(256)])
    with pytest.raises(RuntimeError, match="outbox full"):
        store.observe(report(1000), now=1000)
    assert store.db.execute("SELECT COUNT(*) FROM events WHERE sent=0").fetchone()[0] == 256
    store.close()


def test_local_event_log_is_durable_ack_and_refuses_unsafe_or_full_sink(tmp_path):
    from engine.backup_alerts import export_local_events
    store = AlertOutbox(tmp_path / "alerts.sqlite")
    store.observe(report(1000, queue="attention"), now=1000)
    log = tmp_path / "events.jsonl"
    assert export_local_events(store, log, now=1000) == 1
    assert store.pending(now=1000) == []
    assert export_local_events(store, log, now=1001) == 0
    event = json.loads(log.read_text())
    assert event["name"] == "queue" and "private-marker" not in log.read_text()
    assert log.stat().st_mode & 0o077 == 0
    store.observe(report(1002), now=1002)
    link = tmp_path / "link.jsonl"
    link.symlink_to(log)
    with pytest.raises(ValueError):
        export_local_events(store, link, now=1002)
    assert len(store.pending(now=1002)) == 1
    with log.open("ab") as file:
        file.truncate(8 * 1024 * 1024)
    assert export_local_events(store, log, now=1002) == 0
    assert len(store.pending(now=1063)) == 1
    store.close()


def test_interrupted_jsonl_tail_is_preserved_and_retry_starts_new_line(tmp_path):
    from engine.backup_alerts import export_local_events
    store = AlertOutbox(tmp_path / "alerts.sqlite")
    store.observe(report(1000, queue="attention"), now=1000)
    log = tmp_path / "events.jsonl"
    log.write_bytes(b'{"id":')
    log.chmod(0o600)
    assert export_local_events(store, log, now=1000) == 1
    lines = log.read_text().splitlines()
    assert lines[0] == '{"id":'
    assert json.loads(lines[1])["name"] == "queue"
    assert store.pending(now=1000) == []
    store.close()

"""Runtime integration, using only fake transport and synthetic credentials."""

import time

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from engine.backup_runtime import RuntimeSettings, create_runtime_app


def settings(tmp_path, **updates):
    return RuntimeSettings.model_validate(
        {
            "data_dir": str(tmp_path),
            "app_id": "cli_test",
            "bootstrap_secret_ref": "bootstrap",
            "app_secret_ref": "feishu",
            "targets": [
                {
                    "id": "archive",
                    "version": 1,
                    "org_id": "default-org",
                    "chat_id": "oc_test",
                    "allowed_users": ["bootstrap-admin"],
                }
            ],
            **updates,
        }
    )


def secret(reference):
    return "test-bootstrap-credential-long-enough" if reference == "bootstrap" else "test-secret"


def test_disabled_runtime_never_reads_feishu_secret(tmp_path):
    calls = []

    def reader(ref):
        calls.append(ref)
        return secret(ref)

    app = create_runtime_app(settings(tmp_path), read_secret=reader)
    with TestClient(app) as client:
        assert client.get("/healthz").json()["enabled"] is False
        assert calls == ["bootstrap"]
    assert not app.state.runtime.worker_alive


def test_lifespan_worker_delivers_and_stops(tmp_path):
    class FakeTransport:
        def send(self, job):
            return "delivered", "om_test"

    app = create_runtime_app(
        settings(tmp_path, enabled=True),
        read_secret=secret,
        transport_factory=lambda client, reader: FakeTransport(),
    )
    headers = {"Authorization": "Bearer test-bootstrap-credential-long-enough"}
    with TestClient(app) as client:
        assert (
            client.post(
                "/v1/input-backups",
                headers=headers,
                json={"eventId": "event-test", "targetId": "archive", "text": "synthetic test"},
            ).status_code
            == 202
        )
        for _ in range(100):
            response = client.get("/v1/input-backups/event-test", headers=headers)
            if response.json()["status"] == "delivered":
                break
            time.sleep(0.02)
        assert response.json()["status"] == "delivered"
        assert app.state.runtime.worker_alive
    assert not app.state.runtime.worker_alive


def test_rejects_secrets_in_configuration(tmp_path):
    with pytest.raises(ValidationError):
        settings(tmp_path, app_secret="do-not-store-here")
    with pytest.raises(ValidationError):
        settings(tmp_path, enabled="true")


def test_worker_start_failure_closes_store_and_releases_lock(tmp_path):
    from engine.input_backup import BackupStore
    from engine.input_backup_worker import BackupWorker

    store = BackupStore(tmp_path / "input-backup.sqlite")
    with BackupWorker(store, None, authorize=lambda job: True):
        app = create_runtime_app(
            settings(tmp_path, enabled=True),
            read_secret=secret,
            transport_factory=lambda client, reader: None,
        )
        with pytest.raises(RuntimeError, match="BACKUP_WORKER_START_FAILED"):
            with TestClient(app):
                pass
        assert not app.state.runtime.worker_alive
    store.close()
    # The failed startup didn't leak an owning worker handle.
    with TestClient(
        create_runtime_app(
            settings(tmp_path, enabled=True),
            read_secret=secret,
            transport_factory=lambda client, reader: None,
        )
    ) as client:
        assert client.get("/healthz").status_code == 200


def test_missing_secret_fails_before_worker_starts(tmp_path):
    def unavailable(ref):
        if ref == "bootstrap":
            return secret(ref)
        raise RuntimeError("BACKUP_SECRET_UNAVAILABLE")

    app = create_runtime_app(settings(tmp_path, enabled=True), read_secret=unavailable)
    with pytest.raises(RuntimeError, match="BACKUP_SECRET_UNAVAILABLE"):
        with TestClient(app):
            pass
    assert not app.state.runtime.worker_alive


def test_worker_failure_disables_ingest_and_health(tmp_path):
    app = create_runtime_app(
        settings(tmp_path, enabled=True),
        read_secret=secret,
        transport_factory=lambda client, reader: None,
    )
    with TestClient(app) as client:

        def fail():
            raise RuntimeError("private details must not appear")

        app.state.context.backup_store.claim = fail
        assert app.state.runtime.failed.wait(2)
        response = client.get("/healthz")
        assert response.status_code == 503
        assert "private details" not in response.text
        headers = {"Authorization": "Bearer test-bootstrap-credential-long-enough"}
        assert (
            client.post(
                "/v1/input-backups",
                headers=headers,
                json={"eventId": "after-failure", "targetId": "archive", "text": "test"},
            ).status_code
            == 503
        )


def test_rejects_public_data_directory(tmp_path):
    root = tmp_path / "public"
    root.mkdir(mode=0o755)
    root.chmod(0o755)
    with pytest.raises(RuntimeError, match="PRIVATE"):
        with TestClient(create_runtime_app(settings(root), read_secret=secret)):
            pass


def test_bootstrap_secret_only_read_on_first_initialization(tmp_path):
    with TestClient(create_runtime_app(settings(tmp_path), read_secret=secret)):
        pass

    def never_read(ref):
        pytest.fail("existing identity must not reload bootstrap secret")

    with TestClient(create_runtime_app(settings(tmp_path), read_secret=never_read)) as client:
        assert client.get("/healthz").status_code == 200

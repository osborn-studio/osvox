"""Offline restore rehearsals with synthetic identities and a no-network transport.

These tests exercise copied databases, never production stores or live Feishu.
Revocation must be performed explicitly before restored login service is exposed.
"""

import sqlite3

import pytest
from fastapi import HTTPException

from engine.feishu_login import FeishuLoginService
from engine.input_backup import BackupInput, BackupStore, Target
from engine.input_backup_worker import BackupWorker
from tests.test_feishu_login import service as service_fixture, login

service = service_fixture


def snapshot(connection, path):
    with sqlite3.connect(path) as destination:
        connection.backup(destination)
    path.chmod(0o600)


def test_restored_access_and_refresh_are_revoked_without_touching_original(service, tmp_path):
    original = login(service)
    path = tmp_path / "restored-login.sqlite"
    snapshot(service.db, path)
    restored = FeishuLoginService(
        service.settings,
        service.app_id,
        service.auth,
        path,
        service.provider,
        clock=service.clock,
    )
    try:
        # A copied pre-revocation session is live until the recovery procedure
        # explicitly revokes it. Do not put the recovered server on the network.
        assert restored.authenticate(original["token"]) is not None
        restored.revoke_user(original["profile"]["userId"])
        assert restored.authenticate(original["token"]) is None
        with pytest.raises(HTTPException) as error:
            restored.renew(original["refreshToken"])
        assert error.value.status_code == 401
        assert service.authenticate(original["token"]) is not None
    finally:
        restored.close()
    restarted = FeishuLoginService(
        service.settings,
        service.app_id,
        service.auth,
        path,
        service.provider,
        clock=service.clock,
    )
    try:
        assert restarted.authenticate(original["token"]) is None
        with pytest.raises(HTTPException):
            restarted.renew(original["refreshToken"])
    finally:
        restarted.close()


@pytest.mark.parametrize("status", ["delivered", "unknown", "sending", "pending"])
def test_copied_queue_never_replays_delivered_or_expired_ambiguous_jobs(tmp_path, status):
    original = BackupStore(tmp_path / "original.sqlite")
    target = Target("archive", 1, "org", "oc_synthetic", frozenset({"actor"}))
    value = BackupInput(eventId="synthetic-event", targetId="archive", text="synthetic")
    original.accept("org", "actor", value, target, now=1)
    if status != "pending":
        job = original.claim(now=2)
        if status != "sending":
            original.finish(
                job["id"],
                status,
                message_id="om_synthetic" if status == "delivered" else None,
                now=3,
            )
    path = tmp_path / "restored.sqlite"
    snapshot(original.db, path)
    restored = BackupStore(path)
    sends = []

    class Transport:
        def send(self, job):
            sends.append(job["id"])
            raise AssertionError("Recovery must not send")

    try:
        # Recovery starts with authorization withheld; pending work is quarantined.
        with BackupWorker(restored, Transport(), authorize=lambda _: False) as worker:
            worker.run_once()
        assert sends == []
        actual = restored.status("org", "actor", "synthetic-event")["status"]
        assert (
            actual
            == {
                "delivered": "delivered",
                "unknown": "unknown",
                "sending": "unknown",
                "pending": "blocked",
            }[status]
        )
        assert original.status("org", "actor", "synthetic-event")["status"] == status
        if status == "delivered":
            # Client replay after restore resolves to the retained record.
            assert restored.accept("org", "actor", value, target, now=100)["status"] == "delivered"
            assert restored.count() == 1
    finally:
        restored.close()
        original.close()

    # Quarantine and final states must survive a second process opening the
    # restored database. Re-enabling authorization alone must not replay them.
    reopened = BackupStore(path)
    try:
        before = reopened.status("org", "actor", "synthetic-event")
        with BackupWorker(reopened, Transport(), authorize=lambda _: True) as worker:
            worker.run_once()
        assert sends == []
        assert reopened.status("org", "actor", "synthetic-event") == before
        assert reopened.count() == 1
    finally:
        reopened.close()


def test_full_restored_runtime_revokes_all_identity_types_and_never_replays(tmp_path):
    from fastapi.testclient import TestClient
    from engine.backup_runtime import create_runtime_app
    from engine.backup_restore_fence import fence_restored_runtime
    from tests.test_backup_runtime import settings, secret
    from tests.test_feishu_login import ready, Provider
    from engine.feishu_login import FeishuLoginSettings
    from engine.feishu_conversation_store import ConversationStore, SendInput

    source = tmp_path / "source"
    source.mkdir(mode=0o700)
    original_app = create_runtime_app(settings(source, feishu_login=FeishuLoginSettings(
        public_base_url="http://127.0.0.1:8766", tenant_orgs={"team": "default-org"}, backup_target_ids=["archive"])), read_secret=secret)
    with TestClient(original_app):
        original = original_app.state.context
        original_login = original_app.state.feishu_login
        original_login.provider = Provider()
        attempt = ready(original_login)
        session = original_login.redeem(attempt["requestId"], attempt["pollSecret"], attempt["completion"])
        _, member_token = original.auth_service.issue_credential(session["profile"]["userId"], "synthetic")
        value = BackupInput(eventId="post-cutoff", targetId="archive", text="synthetic after-cutoff uncertainty")
        original.backup_store.accept("default-org", "bootstrap-admin", value, original.targets[0], now=1)
        restored_root = tmp_path / "restored"
        restored_root.mkdir(mode=0o700)
        (restored_root / "identity").mkdir(mode=0o700)
        snapshot(original.auth_service.org_store._db, restored_root / "identity" / original.auth_service.org_store._db.execute("PRAGMA database_list").fetchone()[2].split("/")[-1])
        snapshot(original_login.db, restored_root / "feishu-login.sqlite")
        snapshot(original.backup_store.db, restored_root / "input-backup.sqlite")
        original_conversations = ConversationStore(source / "conversation-outbox.sqlite")
        identity = {"app_id": "cli_test", "tenant": "team", "org_id": "default-org", "user_id": "bootstrap-admin", "open_id": "ou_test", "name": "Synthetic"}
        original_conversations.accept(identity, "fc_test", "oc_test", SendInput(eventId="conversation-1", text="synthetic"))
        snapshot(original_conversations.db, restored_root / "conversation-outbox.sqlite")
        restored_conversations = ConversationStore(restored_root / "conversation-outbox.sqlite")

        restored_app = create_runtime_app(settings(restored_root, feishu_login=original_login.settings), read_secret=lambda _: pytest.fail("restored active store must not reload old bootstrap"), transport_factory=lambda *_: pytest.fail("no recovery transport"))
        with TestClient(restored_app, base_url="http://127.0.0.1:8766") as client:
            ctx, svc = restored_app.state.context, restored_app.state.feishu_login
            assert ctx.auth_service.authenticate(member_token) is not None
            assert svc.authenticate(session["token"]) is not None
            with pytest.raises(ValueError, match="mixed recovery stores"):
                fence_restored_runtime(ctx, svc, cutoff=2, conversation_store=original_conversations)
            with pytest.raises(ValueError, match="conversation store required"):
                fence_restored_runtime(ctx, svc, cutoff=2)
            ctx.enabled = True
            with pytest.raises(ValueError):
                fence_restored_runtime(ctx, svc, cutoff=2)
            ctx.enabled = False
            with BackupWorker(ctx.backup_store, object(), authorize=lambda _: False):
                with pytest.raises(ValueError, match="worker still running"):
                    fence_restored_runtime(ctx, svc, cutoff=2, conversation_store=restored_conversations)
            assert ctx.auth_service.authenticate(member_token) is not None
            with pytest.raises(ValueError):
                fence_restored_runtime(ctx, svc, cutoff=1e100)
            # Even sessions missing the discovery identity row must be revoked.
            with svc.db:
                svc.db.execute("DELETE FROM feishu_identity")
            result = fence_restored_runtime(ctx, svc, cutoff=2, conversation_store=restored_conversations)
            assert result["conversation_quarantined"] == 1
            assert restored_conversations.next_job() is None
            assert result["api_credentials_revoked"] == 2
            assert ctx.auth_service.authenticate(member_token) is None
            assert ctx.auth_service.authenticate(secret("bootstrap")) is None
            assert svc.authenticate(session["token"]) is None
            with pytest.raises(HTTPException):
                svc.renew(session["refreshToken"])
            assert not restored_app.state.runtime.worker_alive
            assert ctx.enabled is False
            assert client.post("/v1/input-backups", json=value.model_dump(), headers={"Authorization": "Bearer " + secret("bootstrap")}).status_code == 401
            # Only a newly issued credential permits a future disabled restart.
            _, fresh = ctx.auth_service.issue_credential("bootstrap-admin", "post-restore")
            assert ctx.backup_store.status("default-org", "bootstrap-admin", "post-cutoff")["status"] == "blocked"
        assert original_conversations.db.execute("SELECT status FROM submissions").fetchone()[0] == "pending"
        restored_conversations.close()
        original_conversations.close()
        assert original.auth_service.authenticate(member_token) is not None
        assert original_login.authenticate(session["token"]) is not None
        assert original.backup_store.status("default-org", "bootstrap-admin", "post-cutoff")["status"] == "pending"
    restarted = create_runtime_app(settings(restored_root, feishu_login=original_login.settings), read_secret=lambda _: pytest.fail("no old bootstrap resurrection"))
    with TestClient(restarted):
        assert restarted.state.context.auth_service.authenticate(fresh) is not None
        assert restarted.state.context.auth_service.authenticate(secret("bootstrap")) is None
        assert restarted.state.feishu_login.authenticate(session["token"]) is None
        assert restarted.state.context.backup_store.claim(now=3) is None

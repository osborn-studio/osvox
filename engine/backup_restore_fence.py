"""Explicit offline recovery fence. Never installs, enables, sends or requeues.

Caller must supply an isolated restored runtime with both delivery modes disabled.
This is not a live-service credential rotation API. Multi-store writes are not
atomic: on any error keep ingress/workers disabled and rerun the fence.
"""
from __future__ import annotations

import math
import fcntl
from contextlib import ExitStack
from pathlib import Path
from datetime import datetime, timezone


def fence_restored_runtime(context, login, *, cutoff: float, conversation_store=None):
    if context.enabled or context.conversations_enabled:
        raise ValueError("restore requires disabled delivery")
    if type(cutoff) not in (int, float) or not math.isfinite(cutoff) or cutoff < 0:
        raise ValueError("invalid recovery cutoff")
    try:
        cutoff_stamp = datetime.fromtimestamp(cutoff, timezone.utc).isoformat()
    except (OverflowError, ValueError, OSError):
        raise ValueError("invalid recovery cutoff") from None
    auth = context.auth_service
    if login is None or login.auth is not auth:
        raise ValueError("restored identity stores required")
    root = context.backup_store.path.parent.resolve()
    login_path = Path(login.db.execute("PRAGMA database_list").fetchone()[2])
    if login_path.parent.resolve() != root or auth.org_store.data_dir.resolve().parent != root:
        raise ValueError("mixed recovery stores")
    if conversation_store is None and (root / "conversation-outbox.sqlite").exists():
        raise ValueError("conversation store required")
    if conversation_store is not None and conversation_store.path.parent.resolve() != root:
        raise ValueError("mixed recovery stores")
    # Runtime is offline and has no worker threads. Revoke every recovered
    # access/refresh identity and API credential, including bootstrap.
    with ExitStack() as guards:
        paths = [str(context.backup_store.path) + ".worker.lock"]
        if conversation_store is not None:
            paths.append(str(conversation_store.path) + ".lock")
        for path in paths:
            if Path(path).is_symlink():
                raise ValueError("unsafe worker lock")
            handle = guards.enter_context(open(path, "a"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise ValueError("restore worker still running") from None
        guards.enter_context(auth.identity_lock)
        guards.enter_context(login.lock)
        users = [row[0] for row in login.db.execute("SELECT user_id FROM feishu_identity UNION SELECT user_id FROM login_session UNION SELECT user_id FROM login_device")]
        for user in users:
            login.revoke_user(user)
        credentials = auth.org_store.list_active_auth_candidates()
        for credential in credentials:
            auth.revoke_credential(credential["credential_id"])
        with context.backup_store.lock, context.backup_store.db:
            # Includes fresh pending work: the external delivery may postdate
            # the snapshot. Never infer safety from SQLite integrity or age.
            quarantined = context.backup_store.db.execute(
                "UPDATE backup_outbox SET status='blocked' WHERE status IN ('pending','sending','unknown')"
            ).rowcount
        conversations = 0
        if conversation_store is not None:
            with conversation_store.lock, conversation_store.db:
                conversations = conversation_store.db.execute(
                    "UPDATE submissions SET status='unknown', reason='RESTORE_RECONCILIATION_REQUIRED', final=1, ambiguous=1 WHERE final=0"
                ).rowcount
        auth.audit_log.record("backup.restore.fenced", actor_id="offline-recovery-operator",
                              metadata={"cutoff": cutoff_stamp,
                                        "api_credentials": len(credentials), "login_users": len(users),
                                        "backup_quarantined": quarantined, "conversation_quarantined": conversations})
    return {"cutoff": cutoff, "api_credentials_revoked": len(credentials), "login_users_revoked": len(users),
            "backup_quarantined": quarantined, "conversation_quarantined": conversations,
            "ingress_allowed": False, "delivery_allowed": False}

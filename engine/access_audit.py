"""Access audit storage for permissioned work-context queries."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .store import DEFAULT_DATA_DIR


def _new_id() -> str:
    return uuid4().hex[:12]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AccessAuditRecord:
    org_id: str
    requester_user_id: str
    target_actor_id: str
    decision: str
    reason: str
    source_ids: list[str]
    target_scope: str = ""
    id: str = field(default_factory=_new_id)
    created_at: str = field(default_factory=_now_iso)


class AccessAuditStore:
    """Manages audit records for work-context access decisions."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or DEFAULT_DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._db: sqlite3.Connection | None = None

    def connect(self) -> None:
        self._db = self._open(self.data_dir / "access_audit.db")
        self._migrate()

    def close(self) -> None:
        if self._db:
            self._db.close()
            self._db = None

    def insert_audit_record(self, record: AccessAuditRecord) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO access_audit
               (id, org_id, requester_user_id, target_actor_id, target_scope,
                decision, reason, source_ids, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                record.id,
                record.org_id,
                record.requester_user_id,
                record.target_actor_id,
                record.target_scope,
                record.decision,
                record.reason,
                json.dumps(record.source_ids),
                record.created_at,
            ),
        )
        self._db.commit()

    def list_audit_records(self, org_id: str, limit: int = 100) -> list[dict]:
        self._ensure_connected()
        rows = self._db.execute(
            """SELECT * FROM access_audit
               WHERE org_id = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (org_id, limit),
        ).fetchall()
        records = []
        for row in rows:
            record = dict(row)
            record["source_ids"] = json.loads(record["source_ids"] or "[]")
            records.append(record)
        return records

    @staticmethod
    def _open(path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(str(path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _ensure_connected(self) -> None:
        if self._db is None:
            self.connect()

    def _migrate(self) -> None:
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS access_audit (
                id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL,
                requester_user_id TEXT NOT NULL,
                target_actor_id TEXT NOT NULL,
                target_scope TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL,
                source_ids TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_access_audit_org_created
                ON access_audit(org_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_access_audit_requester
                ON access_audit(requester_user_id, decision, created_at);
            """
        )

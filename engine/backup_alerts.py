"""Metadata-only alert outbox for an independent observer; no built-in sender."""
from __future__ import annotations

from datetime import datetime
import json
import math
import os
from pathlib import Path
import sqlite3

CHECKS = frozenset({"https_delivery", "service", "disk", "backup_disk", "data_disk", "queue", "local_snapshot", "backup_last_run", "cos_last_run", "backup_timer", "cos_timer", "telemetry"})


class AlertOutbox:
    def __init__(self, path: Path):
        path = Path(path)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if path.is_symlink():
            raise ValueError("unsafe alert store")
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.fchmod(fd, 0o600)
        os.close(fd)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
          PRAGMA synchronous=FULL;
          PRAGMA busy_timeout=5000;
          CREATE TABLE IF NOT EXISTS checks(name TEXT PRIMARY KEY, status TEXT, since REAL, alerted INTEGER);
          CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, created REAL,
            sent INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0, retry_at REAL DEFAULT 0);
        """)

    def close(self):
        self.db.close()

    def observe(self, report: dict, *, now: float):
        if type(now) not in (int, float) or not math.isfinite(now):
            raise ValueError("invalid clock")
        states = {name: "unknown" for name in CHECKS - {"telemetry"}}
        try:
            stamp = datetime.fromisoformat(report["checked_at_utc"])
            age = now - stamp.timestamp()
            if stamp.tzinfo is None or not -60 <= age <= 120 or report["schema_version"] != 1:
                raise ValueError("stale report")
            entries = report["checks"]
            if not isinstance(entries, list) or not 1 <= len(entries) <= 32:
                raise ValueError("invalid checks")
            seen = set()
            for entry in entries:
                name, status = entry["name"], entry["status"]
                if name not in states or name in seen or status not in {"ok", "attention", "unknown"}:
                    raise ValueError("invalid check")
                states[name] = status
                seen.add(name)
            states["telemetry"] = "ok"
        except (KeyError, TypeError, ValueError, OverflowError):
            states = {name: "unknown" for name in CHECKS - {"telemetry"}}
            states["telemetry"] = "unknown"
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("DELETE FROM events WHERE sent=1 AND id NOT IN (SELECT id FROM events ORDER BY id DESC LIMIT 1024)")
            # Refuse growth instead of dropping an undelivered incident.
            if self.db.execute("SELECT COUNT(*) FROM events WHERE sent=0").fetchone()[0] >= 256:
                raise RuntimeError("alert outbox full")
            def emit(name, kind):
                if self.db.execute("SELECT COUNT(*) FROM events WHERE sent=0").fetchone()[0] >= 256:
                    raise RuntimeError("alert outbox full")
                self.db.execute("INSERT INTO events(name,kind,created) VALUES (?,?,?)", (name, kind, now))

            for name, status in sorted(states.items()):
                old = self.db.execute("SELECT * FROM checks WHERE name=?", (name,)).fetchone()
                since = old["since"] if old and old["status"] != "ok" and status != "ok" else now
                if since > now:
                    since = now  # clock rollback cannot suppress indefinitely
                alerted = bool(old and old["alerted"])
                if status == "ok":
                    if alerted:
                        emit(name, "recovered")
                    alerted = False
                elif not alerted and now - since >= (300 if name == "https_delivery" else 0):
                    emit(name, "attention")
                    alerted = True
                self.db.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?)", (name, status, since, int(alerted)))

    def pending(self, *, now: float):
        return [dict(row) for row in self.db.execute(
            "SELECT id,name,kind,created FROM events WHERE sent=0 AND retry_at<=? ORDER BY id LIMIT 32", (now,))]

    def deliver(self, sender, *, now: float):
        """One designated delivery owner. Ack only after sender confirms success.

        A crash after delivery and before ack may repeat the same event ID;
        receivers must deduplicate it. No exactly-once claim.
        """
        for event in self.pending(now=now):
            try:
                confirmed = sender(json.dumps(event, sort_keys=True)) is True
            except Exception:
                confirmed = False  # do not retain upstream text/credentials
            with self.db:
                if confirmed:
                    self.db.execute("UPDATE events SET sent=1 WHERE id=?", (event["id"],))
                else:
                    self.db.execute("UPDATE events SET attempts=attempts+1,retry_at=? WHERE id=?", (now + 60, event["id"]))


def export_local_events(store: AlertOutbox, path: Path, *, now: float) -> int:
    """Append metadata to a private local JSONL and ack only after fsync.

    One stable log per observer. File lock serializes local exporters. A crash
    before SQLite ack may repeat the same event; readers deduplicate the ID.
    Full logs leave incidents pending; operator chooses archival/rotation.
    """
    import fcntl
    import stat
    path = Path(path)
    if path.is_symlink():
        raise ValueError("unsafe event log")
    fd = os.open(path, os.O_CREAT | os.O_APPEND | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("event log must be owned and private")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        written = 0
        def append(body):
            nonlocal written
            data = (body + "\n").encode()
            if os.fstat(fd).st_size + len(data) > 8 * 1024 * 1024:
                return False
            # Preserve an interrupted tail but start the retried event on a new line.
            size = os.fstat(fd).st_size
            if size and os.pread(fd, 1, size - 1) != b"\n":
                data = b"\n" + data
            view = memoryview(data)
            while view:
                count = os.write(fd, view)
                if count <= 0:
                    return False
                view = view[count:]
            os.fsync(fd)
            parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(parent_fd)
            finally:
                os.close(parent_fd)
            written += 1
            return True
        store.deliver(append, now=now)
        return written
    finally:
        os.close(fd)

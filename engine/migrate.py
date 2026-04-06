"""Config Migration — migrate from VoxLog V2 data to Vox Agents format.

Handles:
- V2 SQLite history → messages.db format
- V2 terms.json → Skills + HotwordStorage
- V2 .env API keys → Keychain format reference
- V2 agent configs → ~/.osborn/config/agents/ format
"""

from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class MigrationResult:
    records_migrated: int = 0
    terms_migrated: int = 0
    agents_migrated: int = 0
    errors: list[str] = None

    def __post_init__(self):
        if self.errors is None:
            self.errors = []

    @property
    def success(self) -> bool:
        return len(self.errors) == 0


class V2Migrator:
    """Migrate VoxLog V2 data to Vox Agents format."""

    def __init__(
        self,
        v2_data_dir: Path | None = None,
        vox_data_dir: Path | None = None,
    ) -> None:
        self.v2_dir = v2_data_dir or Path.home() / ".voxlog2"
        self.vox_dir = vox_data_dir or (
            Path.home() / "Library" / "Application Support" / "VoxLog"
        )

    def needs_migration(self) -> bool:
        """Check if V2 data exists and hasn't been migrated yet."""
        v2_db = self.v2_dir / "history.db"
        marker = self.vox_dir / ".v2-migrated"
        return v2_db.exists() and not marker.exists()

    def migrate(self) -> MigrationResult:
        """Run the full migration."""
        result = MigrationResult()

        if not self.needs_migration():
            logger.info("no migration needed")
            return result

        logger.info("starting V2 → Vox Agents migration")

        # 1. Migrate history
        try:
            result.records_migrated = self._migrate_history()
        except Exception as e:
            result.errors.append(f"history: {e}")
            logger.exception("history migration failed")

        # 2. Migrate terms/dictionary
        try:
            result.terms_migrated = self._migrate_terms()
        except Exception as e:
            result.errors.append(f"terms: {e}")
            logger.exception("terms migration failed")

        # 3. Mark as migrated
        if result.success:
            self.vox_dir.mkdir(parents=True, exist_ok=True)
            (self.vox_dir / ".v2-migrated").write_text(
                f"migrated: {result.records_migrated} records, "
                f"{result.terms_migrated} terms"
            )
            logger.info(
                "migration complete: %d records, %d terms",
                result.records_migrated, result.terms_migrated,
            )

        return result

    def _migrate_history(self) -> int:
        """Migrate V2 history.db → Vox Agents messages.db."""
        v2_db = self.v2_dir / "history.db"
        if not v2_db.exists():
            return 0

        target_db = self.vox_dir / "messages.db"
        self.vox_dir.mkdir(parents=True, exist_ok=True)

        # Open V2 database
        v2_conn = sqlite3.connect(str(v2_db))
        v2_conn.row_factory = sqlite3.Row

        # Open/create target database
        target_conn = sqlite3.connect(str(target_db))
        target_conn.execute("PRAGMA journal_mode=WAL")
        target_conn.execute("""
            CREATE TABLE IF NOT EXISTS recognition_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                raw_text TEXT,
                processed_text TEXT,
                final_text TEXT,
                character_count INTEGER,
                duration_seconds REAL,
                asr_provider TEXT,
                agent TEXT,
                audio_path TEXT,
                session_type TEXT
            )
        """)

        # Read V2 records
        try:
            rows = v2_conn.execute(
                "SELECT * FROM voice_log ORDER BY created_at"
            ).fetchall()
        except sqlite3.OperationalError:
            # V2 might use different table name
            try:
                rows = v2_conn.execute(
                    "SELECT * FROM voice_events ORDER BY created_at"
                ).fetchall()
            except sqlite3.OperationalError:
                v2_conn.close()
                target_conn.close()
                return 0

        count = 0
        for row in rows:
            row_dict = dict(row)
            target_conn.execute(
                """INSERT OR IGNORE INTO recognition_history
                   (created_at, raw_text, processed_text, final_text,
                    character_count, duration_seconds, asr_provider, agent)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    row_dict.get("created_at", ""),
                    row_dict.get("raw_text", ""),
                    row_dict.get("processed_text", row_dict.get("display_text", "")),
                    row_dict.get("polished_text", row_dict.get("final_text", "")),
                    len(row_dict.get("polished_text", row_dict.get("final_text", ""))),
                    row_dict.get("duration_seconds", 0),
                    row_dict.get("stt_provider", row_dict.get("asr_provider", "")),
                    row_dict.get("agent", "general"),
                ),
            )
            count += 1

        target_conn.commit()
        target_conn.close()
        v2_conn.close()

        return count

    def _migrate_terms(self) -> int:
        """Migrate V2 terms.json → hotwords + snippets."""
        terms_path = Path.home() / "voxlog" / "terms.json"
        if not terms_path.exists():
            terms_path = self.v2_dir / "terms.json"
        if not terms_path.exists():
            return 0

        terms = json.loads(terms_path.read_text())
        count = 0

        # Export corrections as snippets
        corrections = terms.get("corrections", {})
        if corrections:
            snippets = [
                {"trigger": k, "value": v}
                for k, v in corrections.items()
            ]
            snippets_path = self.vox_dir / "migrated-snippets.json"
            self.vox_dir.mkdir(parents=True, exist_ok=True)
            snippets_path.write_text(json.dumps(snippets, ensure_ascii=False, indent=2))
            count += len(snippets)

        # Export preserve list as hotwords
        preserve = terms.get("preserve", [])
        if preserve:
            hotwords_path = self.vox_dir / "migrated-hotwords.json"
            hotwords_path.write_text(json.dumps(preserve, ensure_ascii=False, indent=2))
            count += len(preserve)

        return count

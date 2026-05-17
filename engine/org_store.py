"""SQLite storage for organization collaboration identity data."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from .store import DEFAULT_DATA_DIR
from .org_models import AgentIdentity, Organization, Team, TeamMember, User


class OrgStore:
    """Manages organization, team, user, and agent identity records."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or DEFAULT_DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._db: sqlite3.Connection | None = None

    def connect(self) -> None:
        self._db = self._open(self.data_dir / "org.db")
        self._migrate()

    def close(self) -> None:
        if self._db:
            self._db.close()

    def insert_organization(self, org: Organization) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO organization (id, name, created_at)
               VALUES (?, ?, ?)""",
            (org.id, org.name, org.created_at),
        )
        self._db.commit()

    def get_organization(self, org_id: str) -> dict | None:
        self._ensure_connected()
        row = self._db.execute(
            "SELECT * FROM organization WHERE id = ?", (org_id,)
        ).fetchone()
        return dict(row) if row else None

    def insert_user(self, user: User) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO user
               (id, org_id, email, display_name, role, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                user.id,
                user.org_id,
                user.email,
                user.display_name,
                user.role.value,
                user.status,
                user.created_at,
            ),
        )
        self._db.commit()

    def get_user(self, user_id: str) -> dict | None:
        self._ensure_connected()
        row = self._db.execute(
            "SELECT * FROM user WHERE id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_user_by_email(self, org_id: str, email: str) -> dict | None:
        self._ensure_connected()
        row = self._db.execute(
            "SELECT * FROM user WHERE org_id = ? AND email = ?",
            (org_id, email),
        ).fetchone()
        return dict(row) if row else None

    def insert_team(self, team: Team) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO team (id, org_id, name, created_at)
               VALUES (?, ?, ?, ?)""",
            (team.id, team.org_id, team.name, team.created_at),
        )
        self._db.commit()

    def get_team(self, team_id: str) -> dict | None:
        self._ensure_connected()
        row = self._db.execute(
            "SELECT * FROM team WHERE id = ?", (team_id,)
        ).fetchone()
        return dict(row) if row else None

    def insert_team_member(self, member: TeamMember) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO team_member (team_id, user_id, role, created_at)
               VALUES (?, ?, ?, ?)""",
            (member.team_id, member.user_id, member.role.value, member.created_at),
        )
        self._db.commit()

    def list_team_members(self, team_id: str) -> list[dict]:
        self._ensure_connected()
        return [
            dict(row)
            for row in self._db.execute(
                "SELECT * FROM team_member WHERE team_id = ? ORDER BY created_at",
                (team_id,),
            ).fetchall()
        ]

    def get_team_role(self, user_id: str, team_id: str) -> str | None:
        self._ensure_connected()
        row = self._db.execute(
            """SELECT role FROM team_member
               WHERE user_id = ? AND team_id = ?""",
            (user_id, team_id),
        ).fetchone()
        return row["role"] if row else None

    def resolve_user_role(self, user_id: str, team_id: str | None = None) -> str | None:
        self._ensure_connected()
        if team_id:
            team_role = self.get_team_role(user_id, team_id)
            if team_role:
                return team_role

        user = self.get_user(user_id)
        return user["role"] if user else None

    def insert_agent_identity(self, agent: AgentIdentity) -> None:
        self._ensure_connected()
        self._db.execute(
            """INSERT INTO agent_identity
               (id, org_id, provider, display_name, owner_user_id,
                visibility_scope, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                agent.id,
                agent.org_id,
                agent.provider,
                agent.display_name,
                agent.owner_user_id,
                agent.visibility_scope.value,
                agent.created_at,
            ),
        )
        self._db.commit()

    def get_agent_identity(self, agent_id: str) -> dict | None:
        self._ensure_connected()
        row = self._db.execute(
            "SELECT * FROM agent_identity WHERE id = ?", (agent_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_agents(self, org_id: str | None = None) -> list[dict]:
        self._ensure_connected()
        sql = "SELECT * FROM agent_identity"
        params: list[Any] = []
        if org_id:
            sql += " WHERE org_id = ?"
            params.append(org_id)
        sql += " ORDER BY created_at"
        return [dict(row) for row in self._db.execute(sql, params).fetchall()]

    @staticmethod
    def _open(path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _ensure_connected(self) -> None:
        if self._db is None:
            self.connect()

    def _migrate(self) -> None:
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS organization (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user (
                id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL REFERENCES organization(id),
                email TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL,
                UNIQUE(org_id, email)
            );
            CREATE INDEX IF NOT EXISTS idx_user_org_role
                ON user(org_id, role, status);

            CREATE TABLE IF NOT EXISTS team (
                id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL REFERENCES organization(id),
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(org_id, name)
            );
            CREATE INDEX IF NOT EXISTS idx_team_org ON team(org_id);

            CREATE TABLE IF NOT EXISTS team_member (
                team_id TEXT NOT NULL REFERENCES team(id),
                user_id TEXT NOT NULL REFERENCES user(id),
                role TEXT NOT NULL DEFAULT 'member',
                created_at TEXT NOT NULL,
                PRIMARY KEY(team_id, user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_team_member_user
                ON team_member(user_id, team_id);

            CREATE TABLE IF NOT EXISTS agent_identity (
                id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL REFERENCES organization(id),
                provider TEXT NOT NULL,
                display_name TEXT NOT NULL,
                owner_user_id TEXT REFERENCES user(id),
                visibility_scope TEXT NOT NULL DEFAULT 'team',
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_agent_identity_org
                ON agent_identity(org_id, visibility_scope);
            """
        )

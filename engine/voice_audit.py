"""In-memory VOXAGENT audit log (enterprise audit surface, master brief §18).

Mirrors the TokenLedger pattern: a module-global instance in engine.server,
resettable per-test. Records bounded, structured events; never stores raw
transcript or unbounded text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class VoiceAuditLog:
    events: list = field(default_factory=list)

    def record(
        self,
        action: str,
        actor_id: str | None = None,
        workspace_id: str | None = None,
        target_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        event = {
            "id": f"aud_{uuid4().hex[:12]}",
            "action": action,
            "actorId": actor_id,
            "workspaceId": workspace_id,
            "targetId": target_id,
            "metadata": metadata or {},
            "createdAt": _now_iso(),
        }
        self.events.append(event)
        return event

    def list_events(self, limit: int = 50) -> list:
        return list(reversed(self.events))[:limit]

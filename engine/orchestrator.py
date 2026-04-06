"""Orchestrator — the central coordinator that ties voice input to agent execution.

This is the "brain" of Vox Agents. It receives user messages (from SwiftUI via API),
classifies intent, and routes to the appropriate handler:

  voice/text → IntentParser → route:
    record  → store message only
    task    → create Task → dispatch to Agent Engine
    query   → look up task status → respond
    confirm → mark task as accepted
    cancel  → cancel running task
    chat    → forward to agent for conversational reply
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from .intent import IntentParser, Intent
from .scheduler import TaskScheduler
from .events import EventBus
from .store import StoreManager
from .models import Task, TaskPriority, ActivityEntry

logger = logging.getLogger(__name__)


@dataclass
class OrchestratorResponse:
    """Response sent back to SwiftUI after processing a message."""
    action: str  # "recorded" | "task_created" | "status" | "confirmed" | "cancelled" | "chat"
    message: str = ""
    task_id: str | None = None
    data: dict[str, Any] | None = None


class Orchestrator:
    """Routes user messages based on classified intent."""

    def __init__(
        self,
        intent_parser: IntentParser,
        scheduler: TaskScheduler,
        event_bus: EventBus,
        store: StoreManager,
    ) -> None:
        self.intent = intent_parser
        self.scheduler = scheduler
        self.event_bus = event_bus
        self.store = store

    async def process_message(
        self,
        text: str,
        agent_id: str | None = None,
        provider: str = "claude",
    ) -> OrchestratorResponse:
        """Process a user message and route to the appropriate handler."""
        result = self.intent.parse(text, agent_id=agent_id)
        logger.info(
            "intent: %s (%.0f%%) for agent=%s text=%s...",
            result.intent.value, result.confidence * 100,
            agent_id, text[:50],
        )

        match result.intent:
            case Intent.RECORD:
                return self._handle_record(text, agent_id)

            case Intent.TASK:
                return await self._handle_task(
                    text, agent_id, result.extracted_title,
                    result.extracted_priority, provider,
                )

            case Intent.QUERY:
                return self._handle_query(agent_id)

            case Intent.CONFIRM:
                return await self._handle_confirm(agent_id)

            case Intent.CANCEL:
                return await self._handle_cancel(agent_id)

            case Intent.CHAT:
                return await self._handle_chat(text, agent_id, provider)

            case _:
                return OrchestratorResponse(
                    action="recorded",
                    message="Message saved.",
                )

    # -- Handlers ------------------------------------------------------------

    def _handle_record(self, text: str, agent_id: str | None) -> OrchestratorResponse:
        self.store.insert_activity(ActivityEntry(
            actor_type="user",
            actor_id="gilbert",
            action="message:recorded",
            details={"text": text[:200], "agent": agent_id or "notes"},
        ))
        return OrchestratorResponse(
            action="recorded",
            message="Noted.",
        )

    async def _handle_task(
        self,
        text: str,
        agent_id: str | None,
        title: str,
        priority: str,
        provider: str,
    ) -> OrchestratorResponse:
        if not agent_id:
            return OrchestratorResponse(
                action="recorded",
                message="No agent selected. Please choose an agent first.",
            )

        priority_map = {
            "low": TaskPriority.LOW,
            "medium": TaskPriority.MEDIUM,
            "high": TaskPriority.HIGH,
            "urgent": TaskPriority.URGENT,
        }

        task = await self.scheduler.create_task(
            agent_id=agent_id,
            title=title or text[:50],
            prompt=text,
            priority=priority_map.get(priority, TaskPriority.MEDIUM),
            provider=provider,
        )

        return OrchestratorResponse(
            action="task_created",
            message=f"Task dispatched to {agent_id}.",
            task_id=task.id,
            data={"title": task.title, "status": task.status.value},
        )

    def _handle_query(self, agent_id: str | None) -> OrchestratorResponse:
        if not agent_id:
            all_tasks = self.store.list_tasks()
            active = [t for t in all_tasks if t["status"] in ("running", "assigned")]
            if not active:
                return OrchestratorResponse(action="status", message="No active tasks.")
            summaries = [f"• {t['title']} ({t['status']})" for t in active[:5]]
            return OrchestratorResponse(
                action="status",
                message=f"{len(active)} active tasks:\n" + "\n".join(summaries),
            )

        tasks = self.store.list_tasks(agent_id=agent_id)
        active = [t for t in tasks if t["status"] in ("running", "assigned")]
        if not active:
            return OrchestratorResponse(
                action="status",
                message=f"No active tasks for {agent_id}.",
            )

        latest = active[0]
        msgs = self.store.list_task_messages(latest["id"])
        last_msg = msgs[-1]["content"] if msgs else "no updates yet"
        return OrchestratorResponse(
            action="status",
            message=f"{latest['title']}: {latest['status']}. Last: {last_msg[:100]}",
            task_id=latest["id"],
        )

    async def _handle_confirm(self, agent_id: str | None) -> OrchestratorResponse:
        if not agent_id:
            return OrchestratorResponse(action="confirmed", message="Nothing to confirm.")

        tasks = self.store.list_tasks(agent_id=agent_id)
        completed = [t for t in tasks if t["status"] == "completed"]
        if not completed:
            return OrchestratorResponse(
                action="confirmed",
                message="No completed tasks to confirm.",
            )

        # Confirm the most recent completed task
        latest = completed[0]
        self.store.insert_activity(ActivityEntry(
            actor_type="user",
            actor_id="gilbert",
            action="task:confirmed",
            target_type="task",
            target_id=latest["id"],
        ))
        return OrchestratorResponse(
            action="confirmed",
            message=f"Confirmed: {latest['title']}",
            task_id=latest["id"],
        )

    async def _handle_cancel(self, agent_id: str | None) -> OrchestratorResponse:
        if not agent_id:
            return OrchestratorResponse(action="cancelled", message="No agent selected.")

        tasks = self.store.list_tasks(agent_id=agent_id)
        active = [t for t in tasks if t["status"] in ("running", "assigned")]
        if not active:
            return OrchestratorResponse(
                action="cancelled",
                message="No active tasks to cancel.",
            )

        latest = active[0]
        ok = await self.scheduler.cancel_task(latest["id"])
        if ok:
            return OrchestratorResponse(
                action="cancelled",
                message=f"Cancelled: {latest['title']}",
                task_id=latest["id"],
            )
        return OrchestratorResponse(
            action="cancelled",
            message="Could not cancel task.",
        )

    async def _handle_chat(
        self, text: str, agent_id: str | None, provider: str
    ) -> OrchestratorResponse:
        # For now, create a low-priority task for conversational responses
        if not agent_id:
            return OrchestratorResponse(action="chat", message="Select an agent to chat with.")

        task = await self.scheduler.create_task(
            agent_id=agent_id,
            title=f"Chat: {text[:40]}",
            prompt=text,
            priority=TaskPriority.LOW,
            provider=provider,
        )
        return OrchestratorResponse(
            action="chat",
            message="Thinking...",
            task_id=task.id,
        )

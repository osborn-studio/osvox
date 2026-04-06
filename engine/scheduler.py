"""Task Scheduler — manages task lifecycle (Multica-style state machine)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from .models import (
    Task, TaskMessage, TaskStatus, TaskPriority,
    ActivityEntry, EngineEvent, EventType,
)
from .events import EventBus
from .engine import AgentEngine
from .store import StoreManager
from .concurrency import ConcurrencyController

logger = logging.getLogger(__name__)


class TaskScheduler:
    """Create, dispatch, and track tasks through the state machine.

    State flow: draft → planned → assigned → running → completed/failed/blocked/cancelled
    """

    def __init__(
        self,
        event_bus: EventBus,
        engine: AgentEngine,
        store: StoreManager,
        concurrency: ConcurrencyController | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.engine = engine
        self.store = store
        self.concurrency = concurrency or ConcurrencyController(global_max=10)
        self._msg_seq: dict[str, int] = {}  # task_id → next seq number

    async def create_task(
        self,
        agent_id: str,
        title: str,
        prompt: str,
        *,
        description: str = "",
        priority: TaskPriority = TaskPriority.MEDIUM,
        trigger_message_id: str | None = None,
        source_agent: str | None = None,
        provider: str = "claude",
        auto_dispatch: bool = True,
    ) -> Task:
        task = Task(
            agent_id=agent_id,
            title=title,
            prompt=prompt,
            description=description,
            priority=priority,
            trigger_message_id=trigger_message_id,
            source_agent=source_agent,
        )
        self.store.insert_task(task)
        await self.event_bus.emit("task:created", task, actor_type="system")

        self.store.insert_activity(ActivityEntry(
            actor_type="system",
            actor_id="scheduler",
            action="task:created",
            target_type="task",
            target_id=task.id,
            details={"title": title, "agent_id": agent_id},
        ))

        if auto_dispatch:
            asyncio.create_task(self._dispatch(task, provider))

        return task

    async def cancel_task(self, task_id: str) -> bool:
        from .models import VALID_TRANSITIONS

        row = self.store.get_task(task_id)
        if not row:
            return False
        status = TaskStatus(row["status"])
        allowed = VALID_TRANSITIONS.get(status, set())
        if TaskStatus.CANCELLED not in allowed:
            return False
        await self._transition_task(task_id, TaskStatus.CANCELLED)
        await self.engine.stop(task_id)
        return True

    # -- internal dispatch ---------------------------------------------------

    async def _dispatch(self, task: Task, provider: str) -> None:
        task_id = task.id
        try:
            await self._transition_task(task_id, TaskStatus.ASSIGNED)

            # Acquire concurrency slot (global + per-agent limit)
            async with self.concurrency.acquire(task.agent_id):
                await self._transition_task(
                    task_id, TaskStatus.RUNNING,
                    started_at=datetime.now(timezone.utc).isoformat(),
                )

                async for event in self.engine.run(
                    task.agent_id, task.prompt, provider=provider
                ):
                    await self._handle_event(task_id, task.agent_id, event)

            await self._transition_task(
                task_id, TaskStatus.COMPLETED,
                completed_at=datetime.now(timezone.utc).isoformat(),
            )

        except asyncio.CancelledError:
            await self._transition_task(task_id, TaskStatus.CANCELLED)
        except Exception as e:
            logger.exception("task %s failed", task_id)
            await self._transition_task(
                task_id, TaskStatus.FAILED,
                error=str(e),
                completed_at=datetime.now(timezone.utc).isoformat(),
            )

    async def _handle_event(
        self, task_id: str, agent_id: str, event: EngineEvent
    ) -> None:
        seq = self._next_seq(task_id)

        match event.type:
            case EventType.TEXT_DELTA:
                msg = TaskMessage(
                    task_id=task_id, seq=seq,
                    author_type="agent", author_id=agent_id,
                    type="text", content=event.data,
                )
                self.store.insert_task_message(msg)
                await self.event_bus.emit("task:message", msg)

            case EventType.TOOL_USE:
                msg = TaskMessage(
                    task_id=task_id, seq=seq,
                    author_type="agent", author_id=agent_id,
                    type="tool_use", tool=event.tool, input=event.input,
                )
                self.store.insert_task_message(msg)
                await self.event_bus.emit("task:message", msg)

            case EventType.TOOL_DONE:
                msg = TaskMessage(
                    task_id=task_id, seq=seq,
                    author_type="agent", author_id=agent_id,
                    type="tool_result", tool=event.tool, output=event.output,
                )
                self.store.insert_task_message(msg)
                await self.event_bus.emit("task:message", msg)

            case EventType.ERROR:
                msg = TaskMessage(
                    task_id=task_id, seq=seq,
                    author_type="system", author_id="engine",
                    type="error", content=event.data,
                )
                self.store.insert_task_message(msg)
                await self.event_bus.emit("task:message", msg)

            case EventType.DONE:
                await self.event_bus.emit(
                    "task:progress",
                    {"task_id": task_id, "status": "done", "result": event.result},
                )

    async def _transition_task(
        self, task_id: str, status: TaskStatus, **kwargs: Any
    ) -> None:
        self.store.update_task_status(task_id, status, **kwargs)
        event_map = {
            TaskStatus.ASSIGNED: "task:dispatched",
            TaskStatus.RUNNING: "task:progress",
            TaskStatus.COMPLETED: "task:completed",
            TaskStatus.FAILED: "task:failed",
            TaskStatus.CANCELLED: "task:cancelled",
        }
        event_type = event_map.get(status, "task:progress")
        await self.event_bus.emit(
            event_type,
            {"task_id": task_id, "status": status.value, **kwargs},
        )

        self.store.insert_activity(ActivityEntry(
            actor_type="system",
            actor_id="scheduler",
            action=event_type,
            target_type="task",
            target_id=task_id,
            details={"status": status.value},
        ))

    def _next_seq(self, task_id: str) -> int:
        seq = self._msg_seq.get(task_id, 0) + 1
        self._msg_seq[task_id] = seq
        return seq

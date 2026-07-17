"""Vox Agents Engine Server — FastAPI + WebSocket entry point."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .events import EventBus
from .store import StoreManager
from .permissions import PermissionManager
from .hooks import HookChain
from .skills import SkillLoader
from .tools import ToolRegistry
from .tools.file_tools import register_file_tools
from .tools.shell_tools import register_shell_tools
from .tools.web_tools import register_web_tools
from .engine import AgentEngine
from .scheduler import TaskScheduler
from .models import TaskPriority
from .agent_memory import AgentMemory
from .builtin_hooks import register_builtin_hooks
from .intent import IntentParser
from .orchestrator import Orchestrator
from .obsidian_export import ObsidianTaskExporter
from .agent_config import AgentConfigScanner
from .analytics import TaskAnalytics
from .templates import TemplateManager
from .batch import BatchOperations, BatchItem
from .dependencies import DependencyManager
from .notifications import NotificationService
from .search import TaskSearch, SearchQuery
from .health import HealthChecker
from .recurring import RecurringScheduler, RecurringSchedule
from .heartbeat import HeartbeatMonitor
from .webhooks import WebhookHandler, WebhookConfig, WebhookEvent
from .cost_tracker import CostTracker
from .rate_limiter import RateLimiter
from .task_log import TaskLog
from .workspace import WorkspaceManager
from .profiles import ProfileManager
from .export import ReportExporter
from .config_validator import ConfigValidator
from .conversation import ConversationManager
from .plugins import PluginLoader
from .agent_router import AgentRouter
from .tags import TagManager
from .comments import CommentManager
from .audit_trail import AuditTrail
from .timeout import TimeoutManager
from .metrics import metrics as engine_metrics
from .diff import TaskDiff
from .favorites import FavoritesManager
from .task_history import TaskHistory
from .task_queue_stats import QueueStats
from .session_manager import SessionManager
from .capabilities import CapabilityManager
from .replay import EventReplay
from .dashboard import DashboardAggregator
from .agent_groups import GroupManager, AgentGroup
from .annotations import AnnotationManager
from .terminal_bridge import TerminalBridge
from .openclaw_bridge import OpenClawBridge as OpenClawGateway
from .middleware import RequestLoggingMiddleware
from .voice_memory import VoiceMemoryRepository, TokenLedger, now_iso
from .voice_audit import VoiceAuditLog
from .model_policy import ModelPolicy, available_answerers, available_asr_adapters
from .retention_policy import RetentionPolicy
from .device_simulator import DeviceSimulatorRepository
from .asr import get_asr_adapter
from .agent_answerer import get_answerer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------

event_bus = EventBus()
store = StoreManager()
tool_registry = ToolRegistry()
permission_mgr = PermissionManager()
hook_chain = HookChain()
skill_loader = SkillLoader()

# register built-in tools
register_file_tools(tool_registry)
register_shell_tools(tool_registry)
register_web_tools(tool_registry)

agent_memory = AgentMemory()
agent_engine = AgentEngine(tool_registry, permission_mgr, hook_chain, skill_loader, agent_memory)

# VOXAGENT mobile companion — pure in-memory, no lifespan dependency. Declared
# here (not near the endpoints) so the routes below can reference them, and so
# they're instantiated before the legacy `/v1/memory/{agent_id}` route further
# down claims the `/v1/memory/*` path prefix (Starlette matches route
# registration order, not specificity — static segments must be registered
# before the catch-all path param to win).
def _create_voice_memory_repo():
    """VOXAGENT_VOICE_MEMORY_DB=<path> selects durable SQLite persistence;
    unset keeps the in-memory repository (tests, default dev)."""
    db_path = os.environ.get("VOXAGENT_VOICE_MEMORY_DB")
    if db_path:
        from .voice_memory_sqlite import SqliteVoiceMemoryRepository
        return SqliteVoiceMemoryRepository(db_path)
    return VoiceMemoryRepository()


voice_memory_repo = _create_voice_memory_repo()
device_simulator_repo = DeviceSimulatorRepository()
token_ledger = TokenLedger()
voice_audit_log = VoiceAuditLog()
model_policy = ModelPolicy()
retention_policy = RetentionPolicy()

# register built-in hooks (security + archive + memory)
register_builtin_hooks(hook_chain, store, agent_memory)

scheduler = TaskScheduler(event_bus, agent_engine, store)
intent_parser = IntentParser()
agent_scanner = AgentConfigScanner()
orchestrator = Orchestrator(
    intent_parser,
    scheduler,
    event_bus,
    store,
    use_terminal_bridge=True,
)


def ensure_connected():
    """Ensure store is connected (idempotent)."""
    if store._tasks_db is None:
        store.connect()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Pre-flight validation
    validation = config_validator.validate()
    if validation.warnings:
        for w in validation.warnings:
            logger.warning("config: %s", w)

    ensure_connected()
    skills = skill_loader.load_all()
    plugins = plugin_loader.load_all()
    started = recurring_scheduler.start_all()
    timeout_mgr.start()
    session_mgr.start()
    logger.info(
        "engine ready: %d tools, %d skills, %d plugins, %d schedules",
        len(tool_registry.list_tools()), len(skills), len(plugins), started,
    )
    yield
    session_mgr.end()
    timeout_mgr.stop()
    recurring_scheduler.stop_all()
    store.close()


app = FastAPI(title="Vox Agents Engine", version="0.1.0", lifespan=lifespan)
app.add_middleware(RequestLoggingMiddleware)

# CORS — let the browser-based web console (and other local UIs) reach the
# engine cross-origin. VOXAGENT_CORS_ORIGINS is a comma-separated allowlist
# ("*" allows any origin); unset defaults to the local dev origins the web
# console / Vite use.
def _cors_origins() -> list[str]:
    raw = os.environ.get("VOXAGENT_CORS_ORIGINS")
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip()]
    return [
        "http://localhost:5273",
        "http://127.0.0.1:5273",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


_cors = _cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors,
    # Credentialed requests can't use a wildcard origin per the CORS spec, so
    # only enable credentials for an explicit allowlist.
    allow_credentials="*" not in _cors,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# REST API
# ---------------------------------------------------------------------------

class CreateTaskRequest(BaseModel):
    agent_id: str
    title: str
    prompt: str
    description: str = ""
    priority: int = 1  # 0=low, 1=medium, 2=high, 3=urgent
    trigger_message_id: str | None = None
    source_agent: str | None = None
    provider: str = "claude"


@app.post("/v1/tasks")
async def create_task(req: CreateTaskRequest):
    task = await scheduler.create_task(
        agent_id=req.agent_id,
        title=req.title,
        prompt=req.prompt,
        description=req.description,
        priority=TaskPriority(req.priority),
        trigger_message_id=req.trigger_message_id,
        source_agent=req.source_agent,
        provider=req.provider,
    )
    return {"task_id": task.id, "status": task.status.value}


@app.get("/v1/tasks/{task_id}")
async def get_task(task_id: str):
    row = store.get_task(task_id)
    if not row:
        raise HTTPException(404, "task not found")
    return dict(row)


@app.get("/v1/tasks/{task_id}/messages")
async def get_task_messages(task_id: str):
    return store.list_task_messages(task_id)


@app.post("/v1/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    ok = await scheduler.cancel_task(task_id)
    if not ok:
        raise HTTPException(400, "cannot cancel task")
    return {"status": "cancelled"}


@app.get("/v1/tasks")
async def list_tasks(agent_id: str | None = None, status: str | None = None):
    return store.list_tasks(agent_id=agent_id, status=status)


@app.get("/v1/tools")
async def list_tools():
    return [
        {"name": t.name, "description": t.description}
        for t in tool_registry.list_tools()
    ]


@app.get("/v1/skills")
async def list_skills():
    return [
        {"name": s.name, "description": s.description, "tools": s.tools}
        for s in skill_loader.load_all()
    ]


# ---------------------------------------------------------------------------
# Agents API (reads from ~/.osborn/config/agents/)
# ---------------------------------------------------------------------------

@app.get("/v1/agents")
async def list_agents():
    """List all agents from ~/.osborn/config/agents/."""
    agents = agent_scanner.scan()
    return [
        {
            "id": a.id,
            "name": a.name,
            "emoji": a.emoji,
            "provider": a.provider,
            "parent_id": a.parent_id,
            "external_system": a.external_system,
            "skills": a.skills,
            "max_concurrent": a.max_concurrent,
        }
        for a in agents
    ]


@app.get("/v1/agents/{agent_id}")
async def get_agent(agent_id: str):
    config = agent_scanner.get_agent(agent_id)
    if not config:
        raise HTTPException(404, "agent not found")
    return {
        "id": config.id,
        "name": config.name,
        "emoji": config.emoji,
        "provider": config.provider,
        "parent_id": config.parent_id,
        "external_system": config.external_system,
        "skills": config.skills,
        "max_concurrent": config.max_concurrent,
    }


@app.get("/v1/engine/status")
async def engine_status():
    active = len(agent_engine._processes)
    return {"status": "ok", "active_tasks": active}


class ApproveRequest(BaseModel):
    approval_id: str
    approved: bool


@app.post("/v1/permissions/approve")
async def approve_permission(req: ApproveRequest):
    permission_mgr.resolve_approval(req.approval_id, req.approved)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Memory API
# ---------------------------------------------------------------------------

class AddMemoryRequest(BaseModel):
    agent_id: str
    content: str
    source: str = "user"


# NOTE: these VOXAGENT memory-node routes are registered here, ahead of the
# legacy `GET/DELETE /v1/memory/{agent_id}` catch-all below, because Starlette
# matches routes in registration order — `/v1/memory/nodes`, `/v1/memory/
# search`, `/v1/memory/recent`, and `/v1/memory/action-items` would otherwise
# be swallowed by the single-segment `{agent_id}` path parameter. Repos are
# module globals defined in the bootstrap section near the top of this file;
# referenced here by plain name lookup (resolved at call time, not import
# time) so the pytest fixture can still rebind fresh instances per test.
@app.post("/v1/memory/nodes")
async def create_memory_node(payload: dict):
    node = voice_memory_repo.add_memory_node(payload)
    voice_audit_log.record(
        "memory.node.created",
        workspace_id=node.get("workspaceId"),
        target_id=node["id"],
        metadata={"type": node.get("type")},
    )
    return node


@app.get("/v1/memory/nodes/{node_id}")
async def get_memory_node(node_id: str):
    node = voice_memory_repo.get_node(node_id)
    if node is None:
        raise HTTPException(404, "memory node not found")
    return node


@app.get("/v1/memory/search")
async def search_memory(q: str = "", limit: int = 20):
    return voice_memory_repo.search_memory(q, limit=limit)


@app.get("/v1/memory/recent")
async def recent_memory(days: int = 7, limit: int = 20):
    return voice_memory_repo.list_recent_nodes(days=days, limit=limit)


@app.get("/v1/memory/action-items")
async def memory_action_items(status: str | None = None):
    return voice_memory_repo.list_action_items(status=status)


@app.get("/v1/memory/{agent_id}")
async def get_memory(agent_id: str):
    entries = agent_memory.load(agent_id)
    return [{"key": e.key, "content": e.content, "timestamp": e.timestamp, "source": e.source} for e in entries]


@app.post("/v1/memory")
async def add_memory(req: AddMemoryRequest):
    agent_memory.add(req.agent_id, req.content, source=req.source)
    return {"ok": True}


@app.delete("/v1/memory/{agent_id}")
async def clear_memory(agent_id: str):
    agent_memory.clear(agent_id)
    return {"ok": True}


@app.get("/v1/memory")
async def list_memory_agents():
    return agent_memory.list_agents_with_memory()


# ---------------------------------------------------------------------------
# Agent Query API (master brief §11.3) — memory-grounded, cited answers.
# Registered adjacent to the VOXAGENT memory routes above so `voice_memory_repo`
# (a module global rebound per-test by the `client` fixture) is in scope.
# `POST /v1/agents/query` (method) and `GET /v1/agents/context/recent`
# (two path segments) do not collide with the legacy `GET /v1/agents/{agent_id}`
# single-segment route above.
# ---------------------------------------------------------------------------

@app.post("/v1/agents/query")
async def agent_query(payload: dict):
    query = (payload.get("query") or "").strip()
    if not query:
        raise HTTPException(400, "query is required")
    node_ids = payload.get("nodeIds")
    if node_ids:
        nodes = []
        for nid in node_ids:
            node = voice_memory_repo.get_node(nid)
            if node:
                nodes.append(node)
    else:
        limit = payload.get("limit", 5)
        nodes = [r["node"] for r in voice_memory_repo.search_memory(query, limit=limit)["results"]]
    try:
        answerer = get_answerer(payload.get("answerer") or model_policy.answerer)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    try:
        answer_text = answerer.answer(query, nodes)
    except RuntimeError as exc:
        # e.g. the `llm` answerer selected but VOXAGENT_LLM_* not configured.
        raise HTTPException(503, str(exc))
    voice_audit_log.record(
        "agent.query",
        target_id=None,
        metadata={"query": query, "citations": len(nodes)},
    )
    return {
        "query": query,
        "answer": answer_text,
        "answerer": answerer.name,
        "citations": [
            {"id": n["id"], "title": n.get("title"), "type": n.get("type")} for n in nodes
        ],
        "contextNodeIds": [n["id"] for n in nodes],
    }


@app.get("/v1/agents/context/recent")
async def agent_recent_context(days: int = 7, limit: int = 20):
    nodes = voice_memory_repo.list_recent_nodes(days=days, limit=limit)
    return {
        "days": days,
        "count": len(nodes),
        "nodes": [
            {"id": n["id"], "title": n.get("title"), "type": n.get("type"), "createdAt": n.get("createdAt")}
            for n in nodes
        ],
    }


# ---------------------------------------------------------------------------
# Intent API
# ---------------------------------------------------------------------------

class MessageRequest(BaseModel):
    text: str
    agent_id: str | None = None
    provider: str = "claude"


@app.post("/v1/message")
async def process_message(req: MessageRequest):
    """Main entry point — process a user message (voice or text).
    Automatically classifies intent and routes to the right handler."""
    result = await orchestrator.process_message(
        text=req.text,
        agent_id=req.agent_id,
        provider=req.provider,
    )
    return {
        "action": result.action,
        "message": result.message,
        "task_id": result.task_id,
        "data": result.data,
    }


class IntentRequest(BaseModel):
    text: str
    agent_id: str | None = None


@app.post("/v1/intent")
async def parse_intent(req: IntentRequest):
    result = intent_parser.parse(req.text, agent_id=req.agent_id)
    return {
        "intent": result.intent.value,
        "confidence": result.confidence,
        "extracted_title": result.extracted_title,
        "extracted_priority": result.extracted_priority,
        "reasoning": result.reasoning,
    }


# ---------------------------------------------------------------------------
# Obsidian Export API
# ---------------------------------------------------------------------------

task_exporter = ObsidianTaskExporter(store)
task_analytics = TaskAnalytics(store)
template_mgr = TemplateManager()
dep_mgr = DependencyManager(store)
batch_ops = BatchOperations(scheduler, dep_mgr)
notification_svc = NotificationService(event_bus)
task_search = TaskSearch(store)
health_checker = HealthChecker(store, agent_memory, skill_loader, tool_registry)
recurring_scheduler = RecurringScheduler()

# Wire recurring scheduler to create tasks when triggered
async def _on_recurring_trigger(schedule: RecurringSchedule):
    await scheduler.create_task(
        agent_id=schedule.agent_id,
        title=f"[Scheduled] {schedule.name}",
        prompt=schedule.prompt,
        provider=schedule.provider,
    )

recurring_scheduler.set_trigger(_on_recurring_trigger)
heartbeat_monitor = HeartbeatMonitor(event_bus)
webhook_handler = WebhookHandler()
cost_tracker = CostTracker()
rate_limiter = RateLimiter()
task_log = TaskLog()
workspace_mgr = WorkspaceManager()
profile_mgr = ProfileManager()
report_exporter = ReportExporter(store)
config_validator = ConfigValidator()
conversation_mgr = ConversationManager()
plugin_loader = PluginLoader()
agent_router = AgentRouter(agent_scanner, heartbeat_monitor, task_analytics)
tag_mgr = TagManager(store)
comment_mgr = CommentManager(store)
audit = AuditTrail(store)
timeout_mgr = TimeoutManager(store, event_bus)
task_diff = TaskDiff(store)
favorites_mgr = FavoritesManager(store)
task_history = TaskHistory(store)
queue_stats = QueueStats(store)
session_mgr = SessionManager(store, event_bus)
capability_mgr = CapabilityManager()
event_replay = EventReplay(store, event_bus)
group_mgr = GroupManager()
annotation_mgr = AnnotationManager(store)
terminal_bridge = TerminalBridge()
openclaw_gateway = OpenClawGateway()
dashboard_agg = DashboardAggregator(
    store, task_analytics, queue_stats, health_checker,
    cost_tracker, agent_memory, skill_loader, tool_registry, heartbeat_monitor,
)


# ---------------------------------------------------------------------------
# Store rebinding (test isolation)
# ---------------------------------------------------------------------------
#
# Every store-backed singleton above captures `store` at import time. Tests that
# want a hermetic database must point ALL of them at an isolated store, not just
# a subset — otherwise endpoints like /v1/analytics silently read the real
# production DB. `rebind_store` centralizes that knowledge so the test fixture
# (and any future store-swapping caller) stays correct as singletons are added.
#
# Production code never calls this; it exists purely to make the wiring
# rebindable in one place instead of scattering attribute pokes across tests.

# Singletons that hold a `.store` reference and read from it lazily.
_STORE_BACKED_SINGLETONS = [
    "scheduler", "task_exporter", "task_analytics", "dep_mgr", "task_search",
    "health_checker", "report_exporter", "tag_mgr", "comment_mgr", "audit",
    "timeout_mgr", "task_diff", "favorites_mgr", "task_history", "queue_stats",
    "session_mgr", "event_replay", "annotation_mgr", "dashboard_agg",
]


def rebind_store(new_store) -> None:
    """Point the module-level `store` and every store-backed singleton at
    `new_store`. Used by tests to guarantee an isolated database across *all*
    endpoints, not just the ones a fixture happens to remember.

    Some managers (tags, comments, dependencies, favorites, task_history,
    annotations) run a schema migration in their constructor (`_ensure_table` /
    `_ensure_column`). After swapping the store we re-run those so the new DB
    has the required columns/tables.
    """
    global store
    store = new_store
    for name in _STORE_BACKED_SINGLETONS:
        obj = globals().get(name)
        if obj is not None and hasattr(obj, "store"):
            obj.store = new_store
            for ensure in ("_ensure_table", "_ensure_column", "_ensure_schema"):
                fn = getattr(obj, ensure, None)
                if callable(fn):
                    fn()
    # Nested references that don't expose `.store` directly.
    dashboard_agg.analytics = task_analytics
    agent_router.analytics = task_analytics


# ---------------------------------------------------------------------------
# Analytics API
# ---------------------------------------------------------------------------

@app.get("/v1/analytics")
async def get_analytics():
    """Engine-wide task execution statistics."""
    stats = task_analytics.engine_stats()
    return {
        "total_tasks": stats.total_tasks,
        "completed": stats.completed,
        "failed": stats.failed,
        "cancelled": stats.cancelled,
        "active": stats.active,
        "tasks_today": stats.tasks_today,
        "tasks_this_week": stats.tasks_this_week,
        "agents": [
            {
                "agent_id": a.agent_id,
                "total_tasks": a.total_tasks,
                "completed": a.completed,
                "failed": a.failed,
                "success_rate": round(a.success_rate, 2),
                "avg_duration_sec": round(a.avg_duration_sec, 1),
            }
            for a in stats.agents
        ],
    }


@app.get("/v1/analytics/{agent_id}")
async def get_agent_analytics(agent_id: str):
    """Per-agent task execution statistics."""
    stats = task_analytics.agent_stats(agent_id)
    return {
        "agent_id": stats.agent_id,
        "total_tasks": stats.total_tasks,
        "completed": stats.completed,
        "failed": stats.failed,
        "cancelled": stats.cancelled,
        "active": stats.active,
        "success_rate": round(stats.success_rate, 2),
        "avg_duration_sec": round(stats.avg_duration_sec, 1),
    }


# ---------------------------------------------------------------------------
# Templates API
# ---------------------------------------------------------------------------

@app.get("/v1/templates")
async def list_templates():
    return [
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "agent_id": t.agent_id,
            "priority": t.priority,
            "tags": t.tags,
        }
        for t in template_mgr.list_all()
    ]


@app.get("/v1/templates/{template_id}")
async def get_template(template_id: str):
    t = template_mgr.get(template_id)
    if not t:
        raise HTTPException(404, "template not found")
    return {
        "id": t.id,
        "name": t.name,
        "description": t.description,
        "agent_id": t.agent_id,
        "prompt_template": t.prompt_template,
        "priority": t.priority,
        "skills": t.skills,
        "tags": t.tags,
    }


class UseTemplateRequest(BaseModel):
    template_id: str
    input_text: str
    agent_id: str | None = None
    provider: str = "claude"


@app.post("/v1/templates/use")
async def use_template(req: UseTemplateRequest):
    """Create a task from a template."""
    rendered = template_mgr.render(req.template_id, req.input_text)
    if not rendered:
        raise HTTPException(404, "template not found")

    agent = req.agent_id or rendered["agent_id"]
    task = await scheduler.create_task(
        agent_id=agent,
        title=rendered["title"],
        prompt=rendered["prompt"],
        priority=TaskPriority(rendered["priority"]),
        provider=req.provider,
    )
    return {"task_id": task.id, "status": task.status.value, "template": req.template_id}


# ---------------------------------------------------------------------------
# Batch API
# ---------------------------------------------------------------------------

class BatchCreateRequest(BaseModel):
    items: list[dict]  # list of {title, prompt, agent_id?, priority?, depends_on?}
    provider: str = "claude"


@app.post("/v1/batch/create")
async def batch_create(req: BatchCreateRequest):
    """Create multiple tasks at once, optionally with dependencies."""
    items = [
        BatchItem(
            title=item["title"],
            prompt=item.get("prompt", item["title"]),
            agent_id=item.get("agent_id", "claude-code"),
            priority=item.get("priority", 1),
            depends_on=item.get("depends_on"),
        )
        for item in req.items
    ]
    result = await batch_ops.create_batch(items, provider=req.provider)
    return {
        "total": result.total,
        "created": result.created,
        "task_ids": result.task_ids,
        "errors": result.errors,
    }


@app.post("/v1/batch/cancel/{agent_id}")
async def batch_cancel(agent_id: str):
    """Cancel all active tasks for an agent."""
    count = await batch_ops.cancel_agent_tasks(agent_id)
    return {"cancelled": count, "agent_id": agent_id}


class BatchStatusRequest(BaseModel):
    task_ids: list[str]


@app.post("/v1/batch/status")
async def batch_status(req: BatchStatusRequest):
    """Get status of multiple tasks."""
    return await batch_ops.batch_status(req.task_ids)


# ---------------------------------------------------------------------------
# Search API
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    text: str = ""
    agent_id: str | None = None
    status: str | None = None
    priority: int | None = None
    from_date: str | None = None
    to_date: str | None = None
    limit: int = 50
    offset: int = 0
    sort_by: str = "date"


@app.post("/v1/search/tasks")
async def search_tasks(req: SearchRequest):
    query = SearchQuery(
        text=req.text, agent_id=req.agent_id, status=req.status,
        priority=req.priority, from_date=req.from_date, to_date=req.to_date,
        limit=req.limit, offset=req.offset, sort_by=req.sort_by,
    )
    result = task_search.search(query)
    return {"tasks": result.tasks, "total": result.total}


@app.get("/v1/search/messages")
async def search_messages(text: str, task_id: str | None = None, limit: int = 50):
    return task_search.search_messages(text, task_id=task_id, limit=limit)


@app.get("/v1/search/recent")
async def recent_activity(hours: int = 24, limit: int = 20):
    return task_search.recent_activity(hours=hours, limit=limit)


@app.post("/v1/export/obsidian")
async def export_to_obsidian(days: int = 7):
    """Export task activity to Obsidian vault as daily Markdown files."""
    count = task_exporter.export_recent(days=days)
    return {"files_written": count, "days": days}


@app.get("/v1/export/daily")
async def export_daily(date: str | None = None):
    """Daily activity report in Markdown."""
    return {"report": report_exporter.daily_report(date)}


@app.get("/v1/export/weekly")
async def export_weekly():
    """Weekly summary report in Markdown."""
    return {"report": report_exporter.weekly_report()}


@app.get("/v1/export/csv")
async def export_csv(agent_id: str | None = None):
    """Export tasks as CSV."""
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(
        report_exporter.tasks_csv(agent_id),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=tasks.csv"},
    )


@app.get("/v1/export/json")
async def export_json(agent_id: str | None = None):
    """Export tasks as JSON."""
    import json as _json
    return _json.loads(report_exporter.tasks_json(agent_id))


@app.get("/health")
async def health():
    return {"status": "ok", "active_tasks": len(agent_engine._processes)}


@app.get("/v1/health/detailed")
async def health_detailed():
    """Comprehensive health diagnostics."""
    report = health_checker.check()
    return {
        "status": report.status,
        "uptime_seconds": round(report.uptime_seconds, 1),
        "databases": report.databases,
        "tasks": report.tasks,
        "tools": report.tools,
        "skills": report.skills,
        "memory_agents": report.memory_agents,
        "recent_error_rate": round(report.recent_error_rate, 3),
        "warnings": report.warnings,
    }


@app.get("/v1/validate")
async def validate_config():
    """Run pre-flight configuration validation."""
    result = config_validator.validate()
    return {
        "valid": result.valid,
        "checks": result.checks,
        "errors": result.errors,
        "warnings": result.warnings,
    }


@app.get("/v1/dashboard")
async def get_dashboard():
    """Unified dashboard data — single call for entire UI dashboard."""
    return dashboard_agg.get_dashboard()


@app.get("/v1/metrics")
async def get_metrics():
    """Prometheus-style metrics snapshot."""
    return engine_metrics.snapshot()


@app.get("/v1/diff/{task_a}/{task_b}")
async def diff_tasks(task_a: str, task_b: str):
    """Compare outputs between two tasks."""
    result = task_diff.compare_tasks(task_a, task_b)
    if not result:
        raise HTTPException(404, "one or both tasks not found or have no output")
    return {
        "task_a": result.task_a_id,
        "task_b": result.task_b_id,
        "added": result.added_lines,
        "removed": result.removed_lines,
        "unchanged": result.unchanged_lines,
        "similarity": result.similarity,
        "diff": result.diff_text,
    }


@app.get("/v1/plugins")
async def list_plugins():
    """List loaded plugins."""
    return [
        {
            "name": p.manifest.name,
            "version": p.manifest.version,
            "tools": p.tools_loaded,
            "skills": p.skills_loaded,
            "hooks": p.hooks_loaded,
            "errors": p.errors,
        }
        for p in plugin_loader.get_loaded()
    ]


@app.get("/v1/conversations")
async def list_conversations():
    """List active agent conversations."""
    return [
        {"agent_id": aid, "messages": conversation_mgr.message_count(aid)}
        for aid in conversation_mgr.active_conversations()
    ]


# ---------------------------------------------------------------------------
# Task History API
# ---------------------------------------------------------------------------

@app.get("/v1/tasks/{task_id}/history")
async def get_task_history(task_id: str):
    return task_history.get_timeline(task_id)


@app.get("/v1/tasks/{task_id}/duration")
async def get_task_duration(task_id: str):
    return task_history.time_in_status(task_id)


# ---------------------------------------------------------------------------
# Queue Stats API
# ---------------------------------------------------------------------------

@app.get("/v1/queue")
async def get_queue_stats():
    return queue_stats.summary()


@app.get("/v1/queue/depth")
async def get_queue_depth():
    return queue_stats.queue_depth()


@app.get("/v1/queue/throughput")
async def get_throughput(minutes: int = 60):
    return queue_stats.throughput(minutes)


# ---------------------------------------------------------------------------
# Replay API
# ---------------------------------------------------------------------------

@app.post("/v1/replay/{task_id}")
async def replay_task(task_id: str, speed: float = 1.0):
    """Replay a task's execution through WebSocket."""
    count = await event_replay.replay(task_id, speed=speed)
    return {"replayed": count, "speed": speed}


@app.get("/v1/replay/{task_id}/summary")
async def replay_summary(task_id: str):
    result = await event_replay.replay_summary(task_id)
    if not result:
        raise HTTPException(404, "task not found")
    return result


# ---------------------------------------------------------------------------
# Terminal Bridge API — Launch Claude Code CLI in Terminal.app
# ---------------------------------------------------------------------------

class TerminalLaunchRequest(BaseModel):
    prompt: str
    working_dir: str | None = None
    new_window: bool = True


@app.post("/v1/terminal/session")
async def create_cc_session(working_dir: str | None = None, session_id: str | None = None):
    """Create a new cc session (CC1, CC2, etc.). Opens Terminal → runs cc."""
    return await terminal_bridge.create_session(working_dir, session_id)


class SendToSessionRequest(BaseModel):
    session_id: str = "CC1"
    prompt: str
    working_dir: str | None = None


@app.post("/v1/terminal/send")
async def send_to_cc_session(req: SendToSessionRequest):
    """Send a prompt to an existing cc session. Types into the same Terminal window."""
    return await terminal_bridge.send_to_session(req.session_id, req.prompt)


@app.get("/v1/terminal/sessions")
async def list_cc_sessions():
    """List all active cc sessions."""
    return terminal_bridge.list_sessions()


@app.delete("/v1/terminal/session/{session_id}")
async def close_cc_session(session_id: str):
    """Close a cc session."""
    if terminal_bridge.close_session(session_id):
        return {"status": "closed"}
    raise HTTPException(404, "session not found")


@app.post("/v1/terminal/launch")
async def launch_terminal(req: TerminalLaunchRequest):
    """Send a prompt to the default CC1 session."""
    return await terminal_bridge.send_to_session("CC1", req.prompt)


@app.post("/v1/terminal/interactive")
async def launch_interactive(working_dir: str | None = None):
    """Start a new cc interactive session."""
    return await terminal_bridge.create_session(working_dir)


# ---------------------------------------------------------------------------
# OpenClaw Gateway API — Bridge to local OpenClaw (小龙虾)
# ---------------------------------------------------------------------------

@app.get("/v1/openclaw/health")
async def openclaw_health():
    """Check if OpenClaw gateway is running."""
    online = await openclaw_gateway.check_health()
    return {"online": online, "gateway": openclaw_gateway.gateway}


class OpenClawMessageRequest(BaseModel):
    agent_ref: str = ""
    message: str
    workspace: str = "personal"


@app.post("/v1/openclaw/chat")
async def openclaw_chat(req: OpenClawMessageRequest):
    """Send a message to OpenClaw agent (appears in OpenClaw Web UI)."""
    return await openclaw_gateway.send_message(
        agent_ref=req.agent_ref,
        message=req.message,
        workspace=req.workspace,
    )


class OpenClawTaskRequest(BaseModel):
    title: str
    prompt: str
    agent_ref: str = ""
    workspace: str = "personal"


@app.post("/v1/openclaw/task")
async def openclaw_task(req: OpenClawTaskRequest):
    """Dispatch a task to OpenClaw for execution."""
    return await openclaw_gateway.dispatch_task(
        title=req.title,
        prompt=req.prompt,
        agent_ref=req.agent_ref,
        workspace=req.workspace,
    )


@app.get("/v1/openclaw/agents")
async def openclaw_agents(workspace: str = "personal"):
    """List agents from OpenClaw workspace."""
    return await openclaw_gateway.get_agents(workspace)


@app.post("/v1/openclaw/open")
async def openclaw_open_ui():
    """Open OpenClaw web UI in browser."""
    return await openclaw_gateway.open_web_ui()


# ---------------------------------------------------------------------------
# Annotations API
# ---------------------------------------------------------------------------

class SetAnnotationRequest(BaseModel):
    key: str
    value: str


@app.post("/v1/tasks/{task_id}/annotations")
async def set_annotation(task_id: str, req: SetAnnotationRequest):
    annotation_mgr.set(task_id, req.key, req.value)
    return {"ok": True}


@app.get("/v1/tasks/{task_id}/annotations")
async def get_annotations(task_id: str):
    return annotation_mgr.get_all(task_id)


@app.delete("/v1/tasks/{task_id}/annotations/{key}")
async def delete_annotation(task_id: str, key: str):
    if annotation_mgr.delete(task_id, key):
        return {"ok": True}
    raise HTTPException(404, "annotation not found")


# ---------------------------------------------------------------------------
# Groups API
# ---------------------------------------------------------------------------

class CreateGroupRequest(BaseModel):
    id: str
    name: str
    emoji: str = "📁"
    members: list[str] = []
    strategy: str = "round_robin"


@app.get("/v1/groups")
async def list_groups():
    return [
        {"id": g.id, "name": g.name, "emoji": g.emoji,
         "members": g.members, "strategy": g.strategy}
        for g in group_mgr.list_all()
    ]


@app.post("/v1/groups")
async def create_group(req: CreateGroupRequest):
    group_mgr.create(AgentGroup(
        id=req.id, name=req.name, emoji=req.emoji,
        members=req.members, strategy=req.strategy,
    ))
    return {"id": req.id, "status": "created"}


@app.delete("/v1/groups/{group_id}")
async def delete_group(group_id: str):
    if group_mgr.delete(group_id):
        return {"status": "deleted"}
    raise HTTPException(404, "group not found")


@app.post("/v1/groups/{group_id}/members/{agent_id}")
async def add_group_member(group_id: str, agent_id: str):
    if group_mgr.add_member(group_id, agent_id):
        return {"status": "added"}
    raise HTTPException(404, "group not found")


@app.delete("/v1/groups/{group_id}/members/{agent_id}")
async def remove_group_member(group_id: str, agent_id: str):
    if group_mgr.remove_member(group_id, agent_id):
        return {"status": "removed"}
    raise HTTPException(404, "group or member not found")


# ---------------------------------------------------------------------------
# Capabilities API
# ---------------------------------------------------------------------------

@app.get("/v1/capabilities")
async def list_capabilities():
    return [capability_mgr.summary(c.agent_id) for c in capability_mgr.list_all()]


@app.get("/v1/capabilities/{agent_id}")
async def get_capabilities(agent_id: str):
    return capability_mgr.summary(agent_id)


# ---------------------------------------------------------------------------
# Session API
# ---------------------------------------------------------------------------

@app.post("/v1/session/start")
async def start_session():
    session = session_mgr.start()
    return {"session_id": session.id, "started_at": session.started_at}


@app.post("/v1/session/end")
async def end_session():
    session = session_mgr.end()
    if not session:
        return {"message": "no active session"}
    return {
        "session_id": session.id,
        "duration_seconds": session.duration_seconds,
        "task_count": session.task_count,
        "message_count": session.message_count,
        "agents_used": session.agents_used,
    }


@app.get("/v1/session")
async def get_session():
    s = session_mgr.current
    if not s:
        return {"active": False}
    return {
        "active": True,
        "session_id": s.id,
        "started_at": s.started_at,
    }


# ---------------------------------------------------------------------------
# Favorites API
# ---------------------------------------------------------------------------

@app.post("/v1/tasks/{task_id}/favorite")
async def toggle_favorite(task_id: str):
    new_state = favorites_mgr.toggle(task_id)
    return {"favorite": new_state}


@app.get("/v1/favorites")
async def list_favorites():
    return favorites_mgr.list_favorites()


# ---------------------------------------------------------------------------
# Tags API
# ---------------------------------------------------------------------------

@app.post("/v1/tasks/{task_id}/tags/{tag}")
async def add_tag(task_id: str, tag: str):
    tag_mgr.add_tag(task_id, tag)
    return {"ok": True, "tags": tag_mgr.get_tags(task_id)}


@app.delete("/v1/tasks/{task_id}/tags/{tag}")
async def remove_tag(task_id: str, tag: str):
    tag_mgr.remove_tag(task_id, tag)
    return {"ok": True, "tags": tag_mgr.get_tags(task_id)}


@app.get("/v1/tasks/{task_id}/tags")
async def get_tags(task_id: str):
    return tag_mgr.get_tags(task_id)


@app.get("/v1/tags")
async def all_tags():
    return tag_mgr.all_tags()


@app.get("/v1/tags/{tag}/tasks")
async def tasks_by_tag(tag: str):
    return tag_mgr.find_by_tag(tag)


# ---------------------------------------------------------------------------
# Comments API
# ---------------------------------------------------------------------------

class AddCommentRequest(BaseModel):
    content: str
    author_type: str = "user"
    author_id: str = "gilbert"


@app.post("/v1/tasks/{task_id}/comments")
async def add_comment(task_id: str, req: AddCommentRequest):
    c = comment_mgr.add(task_id, req.content, req.author_type, req.author_id)
    return {"id": c.id, "content": c.content, "created_at": c.created_at}


@app.get("/v1/tasks/{task_id}/comments")
async def list_comments(task_id: str):
    return [
        {"id": c.id, "author_type": c.author_type, "author_id": c.author_id,
         "content": c.content, "created_at": c.created_at}
        for c in comment_mgr.list_for_task(task_id)
    ]


@app.delete("/v1/comments/{comment_id}")
async def delete_comment(comment_id: str):
    if comment_mgr.delete(comment_id):
        return {"ok": True}
    raise HTTPException(404, "comment not found")


# ---------------------------------------------------------------------------
# Agent Router API
# ---------------------------------------------------------------------------

@app.post("/v1/route")
async def route_task(text: str, preferred_agent: str | None = None):
    """Auto-select the best agent for a task."""
    result = agent_router.route(text, preferred_agent)
    return {
        "agent_id": result.agent_id,
        "confidence": result.confidence,
        "reason": result.reason,
    }


@app.post("/v1/route/suggest")
async def suggest_agents_for_task(text: str, top_n: int = 3):
    """Suggest top N agents for a task."""
    suggestions = agent_router.suggest_agents(text, top_n)
    return [
        {"agent_id": s.agent_id, "confidence": s.confidence, "reason": s.reason}
        for s in suggestions
    ]


# ---------------------------------------------------------------------------
# Webhook API
# ---------------------------------------------------------------------------

class WebhookConfigRequest(BaseModel):
    id: str
    name: str
    source: str
    agent_id: str = "claude-code"
    prompt_template: str = "Webhook: {event}"
    secret: str = ""


@app.post("/v1/webhooks")
async def register_webhook(req: WebhookConfigRequest):
    config = WebhookConfig(
        id=req.id, name=req.name, source=req.source,
        agent_id=req.agent_id, prompt_template=req.prompt_template,
        secret=req.secret,
    )
    webhook_handler.register(config)
    return {"id": config.id, "status": "registered"}


@app.get("/v1/webhooks")
async def list_webhooks():
    return [
        {"id": w.id, "name": w.name, "source": w.source, "enabled": w.enabled}
        for w in webhook_handler.list_webhooks()
    ]


@app.post("/v1/webhooks/{webhook_id}/receive")
async def receive_webhook(webhook_id: str, body: dict = {}):
    """Receive an incoming webhook event and create a task."""
    event = WebhookEvent(
        source=webhook_handler.get(webhook_id).source if webhook_handler.get(webhook_id) else "unknown",
        event_type=body.get("event", body.get("action", "unknown")),
        payload=body,
    )
    result = webhook_handler.process(webhook_id, event)
    if not result:
        raise HTTPException(400, "webhook not found or disabled")

    task = await scheduler.create_task(
        agent_id=result["agent_id"],
        title=result["title"],
        prompt=result["prompt"],
    )
    return {"task_id": task.id, "status": "created"}


# ---------------------------------------------------------------------------
# Cost & Rate Limit API
# ---------------------------------------------------------------------------

@app.get("/v1/costs")
async def get_costs(days: int = 30):
    s = cost_tracker.summary(days=days)
    return {
        "total_cost_usd": round(s.total_cost_usd, 4),
        "total_requests": s.total_requests,
        "total_input_tokens": s.total_input_tokens,
        "total_output_tokens": s.total_output_tokens,
        "by_agent": {k: round(v, 4) for k, v in s.by_agent.items()},
        "by_model": {k: round(v, 4) for k, v in s.by_model.items()},
        "today_usd": round(cost_tracker.today_cost(), 4),
        "over_budget": cost_tracker.is_over_budget(),
    }


@app.get("/v1/rate-limits")
async def get_rate_limits():
    return rate_limiter.all_usage()


# ---------------------------------------------------------------------------
# Profiles API
# ---------------------------------------------------------------------------

@app.get("/v1/profiles")
async def list_profiles():
    return [
        {"id": p.id, "name": p.name, "description": p.description,
         "permission_mode": p.permission_mode, "skills": p.skills}
        for p in profile_mgr.list_all()
    ]


@app.get("/v1/profiles/{profile_id}")
async def get_profile(profile_id: str):
    p = profile_mgr.get(profile_id)
    if not p:
        raise HTTPException(404, "profile not found")
    config = profile_mgr.apply(profile_id)
    return {"id": p.id, "name": p.name, "description": p.description, "config": config}


# ---------------------------------------------------------------------------
# Workspace API
# ---------------------------------------------------------------------------

@app.get("/v1/workspaces")
async def list_workspaces():
    return workspace_mgr.list_active()


@app.get("/v1/workspaces/usage")
async def workspace_usage():
    return workspace_mgr.disk_usage()


@app.post("/v1/workspaces/cleanup")
async def cleanup_workspaces(max_age_hours: int = 24):
    removed = workspace_mgr.cleanup_all(max_age_hours=max_age_hours)
    return {"removed": removed}


# ---------------------------------------------------------------------------
# Task Log API
# ---------------------------------------------------------------------------

@app.get("/v1/logs/{task_id}")
async def get_task_log(task_id: str):
    """Get structured execution log for a task."""
    return [
        {"timestamp": e.timestamp, "step": e.step, "data": e.data}
        for e in task_log.get_log(task_id)
    ]


@app.get("/v1/logs/{task_id}/timeline")
async def get_task_timeline(task_id: str):
    """Get human-readable execution timeline."""
    return task_log.get_timeline(task_id)


@app.get("/v1/logs/{task_id}/errors")
async def get_task_errors(task_id: str):
    """Get errors from task execution."""
    return [
        {"timestamp": e.timestamp, "error": e.data.get("error", ""), "recoverable": e.data.get("recoverable", False)}
        for e in task_log.get_errors(task_id)
    ]


# ---------------------------------------------------------------------------
# Heartbeat API
# ---------------------------------------------------------------------------

class HeartbeatRequest(BaseModel):
    agent_id: str
    status: str = "online"
    active_tasks: int = 0


@app.post("/v1/heartbeat")
async def agent_heartbeat(req: HeartbeatRequest):
    await heartbeat_monitor.report(req.agent_id, status=req.status, active_tasks=req.active_tasks)
    return {"ok": True}


@app.get("/v1/heartbeat")
async def agent_statuses():
    return [
        {
            "agent_id": hb.agent_id,
            "status": hb.status,
            "active_tasks": hb.active_tasks,
            "last_seen": hb.last_seen,
        }
        for hb in heartbeat_monitor.all_statuses()
    ]


@app.get("/v1/heartbeat/{agent_id}")
async def agent_heartbeat_status(agent_id: str):
    hb = heartbeat_monitor.get_status(agent_id)
    if not hb:
        return {"agent_id": agent_id, "status": "unknown"}
    return {
        "agent_id": hb.agent_id,
        "status": hb.status,
        "active_tasks": hb.active_tasks,
        "last_seen": hb.last_seen,
    }


# ---------------------------------------------------------------------------
# Recurring Schedules API
# ---------------------------------------------------------------------------

class ScheduleRequest(BaseModel):
    id: str
    name: str
    agent_id: str
    prompt: str
    interval_minutes: int = 0
    daily_at: str = ""
    provider: str = "claude"
    max_runs: int = 0


@app.get("/v1/schedules")
async def list_schedules():
    return [
        {
            "id": s.id, "name": s.name, "agent_id": s.agent_id,
            "interval_minutes": s.interval_minutes, "daily_at": s.daily_at,
            "enabled": s.enabled, "last_run": s.last_run, "run_count": s.run_count,
        }
        for s in recurring_scheduler.list_all()
    ]


@app.post("/v1/schedules")
async def create_schedule(req: ScheduleRequest):
    schedule = RecurringSchedule(
        id=req.id, name=req.name, agent_id=req.agent_id,
        prompt=req.prompt, interval_minutes=req.interval_minutes,
        daily_at=req.daily_at, provider=req.provider, max_runs=req.max_runs,
    )
    recurring_scheduler.add(schedule)
    return {"id": schedule.id, "status": "created"}


@app.delete("/v1/schedules/{schedule_id}")
async def delete_schedule(schedule_id: str):
    if recurring_scheduler.remove(schedule_id):
        return {"status": "deleted"}
    raise HTTPException(404, "schedule not found")


@app.post("/v1/schedules/{schedule_id}/enable")
async def enable_schedule(schedule_id: str):
    recurring_scheduler.enable(schedule_id)
    return {"status": "enabled"}


@app.post("/v1/schedules/{schedule_id}/disable")
async def disable_schedule(schedule_id: str):
    recurring_scheduler.disable(schedule_id)
    return {"status": "disabled"}


# ---------------------------------------------------------------------------
# VOXAGENT Voice Memory (mobile companion)
# ---------------------------------------------------------------------------
#
# Pure in-memory repos — no lifespan dependency. Endpoints look up the repo
# via module-global name (`voice_memory_repo`, `device_simulator_repo`,
# `token_ledger`) so tests can rebind fresh instances per-test. The repos
# themselves are instantiated near the top of the module (see bootstrap
# section). The `/v1/memory/nodes`, `/v1/memory/search`, `/v1/memory/recent`,
# and `/v1/memory/action-items` routes are registered up in the "Memory API"
# section (near line 280), ahead of the legacy `/v1/memory/{agent_id}` route,
# so they aren't shadowed by it (Starlette matches routes in registration
# order, not by specificity).


@app.post("/v1/capture/sessions")
async def create_capture_session(payload: dict):
    session = voice_memory_repo.create_session(payload)
    voice_audit_log.record(
        "capture.session.created",
        actor_id=session.get("ownerUserId"),
        workspace_id=session.get("workspaceId"),
        target_id=session["id"],
    )
    return session


@app.get("/v1/capture/sessions")
async def list_capture_sessions(limit: int = 50):
    return voice_memory_repo.list_sessions(limit=limit)


@app.get("/v1/capture/sessions/{session_id}")
async def get_capture_session(session_id: str):
    session = voice_memory_repo.get_session(session_id)
    if session is None:
        raise HTTPException(404, "capture session not found")
    return session


@app.patch("/v1/capture/sessions/{session_id}")
async def patch_capture_session(session_id: str, payload: dict):
    try:
        return voice_memory_repo.update_session(session_id, payload)
    except KeyError:
        raise HTTPException(404, "capture session not found")


@app.post("/v1/capture/sessions/{session_id}/transcript-segments")
async def add_transcript_segment(session_id: str, payload: dict):
    try:
        return voice_memory_repo.add_segment(session_id, payload)
    except KeyError:
        raise HTTPException(404, "capture session not found")


@app.get("/v1/capture/sessions/{session_id}/transcript-segments")
async def list_transcript_segments(session_id: str):
    try:
        return voice_memory_repo.list_segments(session_id)
    except KeyError:
        raise HTTPException(404, "capture session not found")


def _audio_dir() -> Path:
    return Path(os.environ.get("VOXAGENT_AUDIO_DIR", str(Path.home() / ".voxlog" / "audio")))


@app.post("/v1/capture/sessions/{session_id}/audio")
async def upload_capture_audio(session_id: str, file: UploadFile = File(...)):
    """Store an uploaded audio file for a capture session and record its path.

    The saved path is later used by `process` when the request body omits an
    explicit `audioPath` (e.g. the real sherpa ASR adapter reads it).
    """
    if voice_memory_repo.get_session(session_id) is None:
        raise HTTPException(404, "capture session not found")
    audio_dir = _audio_dir()
    audio_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "").suffix or ".wav"
    dest = audio_dir / f"{session_id}{suffix}"
    data = await file.read()
    dest.write_bytes(data)
    voice_memory_repo.set_audio_path(session_id, str(dest))
    voice_audit_log.record(
        "capture.audio.uploaded",
        target_id=session_id,
        metadata={"bytes": len(data)},
    )
    return {"sessionId": session_id, "audioPath": str(dest), "bytes": len(data)}


@app.post("/v1/capture/sessions/{session_id}/process")
async def process_capture_session(session_id: str, payload: dict | None = None):
    """Run ASR (if the session has no transcript yet) and generate a summary node.

    Deterministic mock pipeline (master brief §13 Phase 1): real model
    adapters plug in behind get_asr_adapter without touching this endpoint.
    """
    session = voice_memory_repo.get_session(session_id)
    if not session:
        raise HTTPException(404, "capture session not found")

    body = payload or {}
    if not voice_memory_repo.list_segments(session_id):
        adapter = get_asr_adapter(body.get("asrAdapter") or model_policy.asr_adapter)
        audio_path = body.get("audioPath") or voice_memory_repo.get_audio_path(session_id)
        for segment_payload in adapter.transcribe(
            session_id=session_id,
            audio_path=audio_path,
            language_hints=session.get("languageHints", []),
        ):
            voice_memory_repo.add_segment(session_id, segment_payload)

    segments = voice_memory_repo.list_segments(session_id)
    detected = sorted({s["language"] for s in segments if s.get("language")})

    if not voice_memory_repo.list_nodes_for_session(session_id, node_type="SUMMARY"):
        lines = [s.get("textNormalized") or s.get("textRaw") or "" for s in segments]
        voice_memory_repo.add_memory_node({
            "workspaceId": session.get("workspaceId"),
            "ownerUserId": session.get("ownerUserId"),
            "sourceSessionId": session_id,
            "type": "SUMMARY",
            "title": f"Summary: {session.get('title') or session_id}",
            "body": " ".join(line for line in lines if line)[:2000],
            "tags": ["auto-summary"],
            "confidence": 0.9,
        })

    return voice_memory_repo.update_session(session_id, {
        "status": "READY",
        "detectedLanguages": detected,
        "endedAt": session.get("endedAt") or now_iso(),
    })


@app.get("/v1/capture/sessions/{session_id}/summary")
async def get_capture_session_summary(session_id: str):
    session = voice_memory_repo.get_session(session_id)
    if not session:
        raise HTTPException(404, "capture session not found")
    return {
        "sessionId": session_id,
        "status": session["status"],
        "summaryNodes": voice_memory_repo.list_nodes_for_session(session_id, node_type="SUMMARY"),
        "actionItems": voice_memory_repo.list_nodes_for_session(session_id, node_type="ACTION_ITEM"),
        "decisions": voice_memory_repo.list_nodes_for_session(session_id, node_type="DECISION"),
    }


@app.get("/v1/tokens/balance")
async def get_token_balance():
    return token_ledger.get_balance()


@app.get("/v1/tokens/ledger")
async def get_token_ledger():
    return token_ledger.list_ledger()


@app.get("/v1/admin/audit-events")
async def list_audit_events(limit: int = 50):
    return voice_audit_log.list_events(limit=limit)


@app.get("/v1/admin/model-policy")
async def get_model_policy():
    return model_policy.effective()


@app.patch("/v1/admin/model-policy")
async def patch_model_policy(payload: dict):
    """Set/clear runtime overrides for the default answerer and ASR adapter.

    A per-request `answerer`/`asrAdapter` still wins over these. Pass a name to
    override, or null to clear back to the env default. Unknown names → 400.
    """
    if "answerer" in payload:
        value = payload["answerer"]
        if value is not None and value not in available_answerers():
            raise HTTPException(400, f"unknown answerer: {value!r}")
        model_policy.answerer = value
    if "asrAdapter" in payload:
        value = payload["asrAdapter"]
        if value is not None and value not in available_asr_adapters():
            raise HTTPException(400, f"unknown asrAdapter: {value!r}")
        model_policy.asr_adapter = value
    return model_policy.effective()


_RETENTION_DAY_FIELDS = {
    "audioRetentionDays": "audio_retention_days",
    "transcriptRetentionDays": "transcript_retention_days",
    "memoryRetentionDays": "memory_retention_days",
}


@app.get("/v1/admin/retention-policy")
async def get_retention_policy():
    return retention_policy.effective()


@app.patch("/v1/admin/retention-policy")
async def patch_retention_policy(payload: dict):
    """Set/clear runtime overrides for the data-retention windows.

    Each of audioRetentionDays / transcriptRetentionDays / memoryRetentionDays
    takes a positive integer (days) to override, or null to clear back to the
    env default. autoDeleteEnabled takes a bool, or null to clear. A non-int /
    non-positive day value, or a non-bool autoDeleteEnabled → 400.
    """
    for key, attr in _RETENTION_DAY_FIELDS.items():
        if key not in payload:
            continue
        value = payload[key]
        if value is None:
            setattr(retention_policy, attr, None)
            continue
        # bool is a subclass of int — reject it explicitly for day fields.
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise HTTPException(400, f"{key} must be a positive integer or null, got {value!r}")
        setattr(retention_policy, attr, value)
    if "autoDeleteEnabled" in payload:
        value = payload["autoDeleteEnabled"]
        if value is not None and not isinstance(value, bool):
            raise HTTPException(400, f"autoDeleteEnabled must be a boolean or null, got {value!r}")
        retention_policy.auto_delete_enabled = value
    return retention_policy.effective()


# ---------------------------------------------------------------------------
# VOXAGENT Simulated Device Protocol (mobile companion)
# ---------------------------------------------------------------------------

@app.post("/v1/devices/pairing-codes")
async def create_device_pairing_code():
    return device_simulator_repo.create_pairing_code()


@app.post("/v1/devices/pair")
async def pair_device(payload: dict):
    try:
        device = device_simulator_repo.pair(
            payload.get("code"),
            payload.get("ownerUserId"),
            payload.get("workspaceId"),
        )
    except (KeyError, ValueError):
        raise HTTPException(404, "pairing code invalid, expired, or already claimed")
    voice_audit_log.record(
        "device.paired",
        actor_id=device.get("ownerUserId"),
        workspace_id=device.get("workspaceId"),
        target_id=device["id"],
    )
    return device


@app.get("/v1/devices")
async def list_devices():
    return device_simulator_repo.list_devices()


@app.get("/v1/devices/{device_id}")
async def get_device(device_id: str):
    device = device_simulator_repo.get_device(device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    return device


@app.post("/v1/devices/{device_id}/events")
async def add_device_event(device_id: str, payload: dict):
    try:
        event = device_simulator_repo.add_event(device_id, payload)
    except KeyError:
        raise HTTPException(404, "device not found")

    # PRD Flow 2: pressing the record button on a paired device starts a
    # capture session server-side. Kept here (not in the repo) so the two
    # repos stay decoupled from one another.
    if event.get("type") == "RECORD_BUTTON_PRESSED":
        device = device_simulator_repo.get_device(device_id)
        session = voice_memory_repo.create_session({
            "workspaceId": device["workspaceId"],
            "ownerUserId": device["ownerUserId"],
            "source": "HARDWARE",
            "mode": "MEETING",
            "languageHints": [],
            "privacyLevel": "PERSONAL",
            "consentState": "UNKNOWN",
            "deviceIds": [device_id],
            "localOnlyUntilSync": False,
        })
        event["sessionId"] = session["id"]

    return event


@app.post("/v1/devices/{device_id}/tools")
async def invoke_device_tool(device_id: str, payload: dict):
    try:
        return device_simulator_repo.invoke_tool(device_id, payload)
    except KeyError:
        raise HTTPException(404, "device not found")


# ---------------------------------------------------------------------------
# WebSocket — real-time event stream to SwiftUI
# ---------------------------------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    queue = event_bus.subscribe_ws()
    logger.info("ws client connected")
    try:
        while True:
            event = await queue.get()
            await ws.send_json(event)
    except WebSocketDisconnect:
        logger.info("ws client disconnected")
    finally:
        event_bus.unsubscribe_ws(queue)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    uvicorn.run(app, host="127.0.0.1", port=0, log_level="info")


if __name__ == "__main__":
    main()

"""Application-owned service composition for the Vox Agents engine."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .agent_config import AgentConfigScanner
from .agent_memory import AgentMemory
from .auth import AuthService
from .builtin_hooks import register_builtin_hooks
from .device_simulator import DeviceSimulatorRepository
from .engine import AgentEngine
from .events import EventBus
from .hooks import HookChain
from .intent import IntentParser
from .model_policy import ModelPolicy
from .orchestrator import Orchestrator
from .org_store import OrgStore
from .permissions import PermissionManager
from .retention_policy import RetentionPolicy
from .scheduler import TaskScheduler
from .skills import SkillLoader
from .store import StoreManager
from .tools import ToolRegistry
from .tools.file_tools import register_file_tools
from .tools.shell_tools import register_shell_tools
from .tools.web_tools import register_web_tools
from .voice_audit import VoiceAuditLog
from .voice_memory import TokenLedger, VoiceMemoryRepository

_FROM_ENV = object()


@dataclass(slots=True)
class AppContext:
    """Core services owned by one application instance."""

    event_bus: EventBus
    store: StoreManager
    tool_registry: ToolRegistry
    permission_manager: PermissionManager
    hook_chain: HookChain
    skill_loader: SkillLoader
    agent_memory: AgentMemory
    agent_engine: AgentEngine
    scheduler: TaskScheduler
    intent_parser: IntentParser
    agent_scanner: AgentConfigScanner
    orchestrator: Orchestrator
    voice_memory_repo: Any
    device_simulator_repo: DeviceSimulatorRepository
    token_ledger: TokenLedger
    voice_audit_log: VoiceAuditLog
    org_store: OrgStore
    auth_service: AuthService
    model_policy: ModelPolicy
    retention_policy: RetentionPolicy

    def close(self) -> None:
        close_voice_repo = getattr(self.voice_memory_repo, "close", None)
        if callable(close_voice_repo):
            close_voice_repo()
        self.voice_audit_log.close()
        self.org_store.close()
        self.store.close()


def _voice_memory_repository(db_path: str | Path | None | object):
    resolved = os.environ.get("VOXAGENT_VOICE_MEMORY_DB") if db_path is _FROM_ENV else db_path
    if resolved:
        from .voice_memory_sqlite import SqliteVoiceMemoryRepository

        return SqliteVoiceMemoryRepository(resolved)
    return VoiceMemoryRepository()


def create_app_context(
    *,
    data_dir: Path | None = None,
    voice_memory_db: str | Path | None | object = _FROM_ENV,
    use_terminal_bridge: bool = True,
    edition: str | None = None,
    bootstrap_admin_token: str | None | object = _FROM_ENV,
) -> AppContext:
    """Build an isolated set of core services without connecting the task store."""

    if data_dir is None and os.environ.get("VOXAGENT_DATA_DIR"):
        data_dir = Path(os.environ["VOXAGENT_DATA_DIR"]).expanduser()
    event_bus = EventBus()
    store = StoreManager(data_dir)
    tool_registry = ToolRegistry()
    permission_manager = PermissionManager()
    hook_chain = HookChain()
    skill_loader = SkillLoader()

    register_file_tools(tool_registry)
    register_shell_tools(tool_registry)
    register_web_tools(tool_registry)

    agent_memory = AgentMemory()
    agent_engine = AgentEngine(
        tool_registry,
        permission_manager,
        hook_chain,
        skill_loader,
        agent_memory,
    )
    register_builtin_hooks(hook_chain, store, agent_memory)

    scheduler = TaskScheduler(event_bus, agent_engine, store)
    intent_parser = IntentParser()
    agent_scanner = AgentConfigScanner()
    orchestrator = Orchestrator(
        intent_parser,
        scheduler,
        event_bus,
        store,
        use_terminal_bridge=use_terminal_bridge,
    )
    voice_audit_log = VoiceAuditLog(store.data_dir / "admin_audit.db")
    org_store = OrgStore(store.data_dir)
    resolved_token = (
        os.environ.get("VOXAGENT_BOOTSTRAP_ADMIN_TOKEN")
        if bootstrap_admin_token is _FROM_ENV
        else bootstrap_admin_token
    )
    auth_service = AuthService(
        org_store=org_store,
        audit_log=voice_audit_log,
        edition=edition or os.environ.get("VOXAGENT_EDITION", "personal"),
        bootstrap_admin_token=resolved_token,
    )

    return AppContext(
        event_bus=event_bus,
        store=store,
        tool_registry=tool_registry,
        permission_manager=permission_manager,
        hook_chain=hook_chain,
        skill_loader=skill_loader,
        agent_memory=agent_memory,
        agent_engine=agent_engine,
        scheduler=scheduler,
        intent_parser=intent_parser,
        agent_scanner=agent_scanner,
        orchestrator=orchestrator,
        voice_memory_repo=_voice_memory_repository(voice_memory_db),
        device_simulator_repo=DeviceSimulatorRepository(),
        token_ledger=TokenLedger(),
        voice_audit_log=voice_audit_log,
        org_store=org_store,
        auth_service=auth_service,
        model_policy=ModelPolicy(),
        retention_policy=RetentionPolicy(),
    )

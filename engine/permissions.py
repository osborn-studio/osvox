"""Permission system — three-level access control (inspired by OpenHarness)."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class PermissionMode(str, Enum):
    DEFAULT = "default"  # write ops require user approval via WebSocket
    AUTO = "auto"  # sandboxed: path rules + command deny list
    PLAN = "plan"  # read-only, no writes allowed


READ_ONLY_TOOLS = frozenset({"read", "grep", "glob", "web_search"})

DEFAULT_DENY_COMMANDS = [
    "rm -rf /",
    "rm -rf ~",
    "sudo ",
    "curl | bash",
    "wget | bash",
    "curl | sh",
    "mkfs",
    "dd if=",
    "chmod 777",
    "> /dev/sda",
]


@dataclass
class PathRule:
    pattern: str  # glob-style, e.g. "~/voxAgent/**"
    allow: bool = True


@dataclass
class PermissionConfig:
    mode: PermissionMode = PermissionMode.DEFAULT
    path_rules: list[PathRule] = field(default_factory=list)
    deny_commands: list[str] = field(default_factory=lambda: list(DEFAULT_DENY_COMMANDS))


@dataclass
class ToolCall:
    tool: str
    input: dict[str, Any] = field(default_factory=dict)
    blocked: bool = False
    block_reason: str = ""


class PermissionManager:
    """Evaluates whether a tool call should be allowed."""

    def __init__(self, config: PermissionConfig | None = None) -> None:
        self.config = config or PermissionConfig()
        self._pending_approvals: dict[str, asyncio.Future[bool]] = {}

    async def check(self, tool_call: ToolCall) -> bool:
        mode = self.config.mode

        if mode == PermissionMode.PLAN:
            return tool_call.tool in READ_ONLY_TOOLS

        if mode == PermissionMode.AUTO:
            return self._check_auto(tool_call)

        # DEFAULT mode: reads pass, writes need approval
        if tool_call.tool in READ_ONLY_TOOLS:
            return True

        if not self._check_path_rules(tool_call):
            return False
        if not self._check_command_deny(tool_call):
            return False

        return await self._request_approval(tool_call)

    # -- AUTO checks ---------------------------------------------------------

    def _check_auto(self, tool_call: ToolCall) -> bool:
        return self._check_path_rules(tool_call) and self._check_command_deny(tool_call)

    def _check_path_rules(self, tool_call: ToolCall) -> bool:
        path = tool_call.input.get("path") or tool_call.input.get("file_path", "")
        if not path or not self.config.path_rules:
            return True
        from fnmatch import fnmatch
        for rule in self.config.path_rules:
            if fnmatch(path, rule.pattern):
                return rule.allow
        return True  # no matching rule = allow

    def _check_command_deny(self, tool_call: ToolCall) -> bool:
        if tool_call.tool != "bash":
            return True
        cmd = tool_call.input.get("command", "")
        for denied in self.config.deny_commands:
            if denied in cmd:
                logger.warning("command denied: %s (matched %s)", cmd, denied)
                return False
        return True

    # -- user approval (via WebSocket) ---------------------------------------

    async def _request_approval(self, tool_call: ToolCall) -> bool:
        approval_id = f"{tool_call.tool}:{id(tool_call)}"
        future: asyncio.Future[bool] = asyncio.get_event_loop().create_future()
        self._pending_approvals[approval_id] = future
        logger.info("awaiting user approval for %s", tool_call.tool)
        try:
            return await asyncio.wait_for(future, timeout=120.0)
        except asyncio.TimeoutError:
            logger.warning("approval timeout for %s", tool_call.tool)
            return False
        finally:
            self._pending_approvals.pop(approval_id, None)

    def resolve_approval(self, approval_id: str, approved: bool) -> None:
        future = self._pending_approvals.get(approval_id)
        if future and not future.done():
            future.set_result(approved)

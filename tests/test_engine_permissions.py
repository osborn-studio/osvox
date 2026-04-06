"""Tests for engine.permissions — three-level access control."""

import pytest
from engine.permissions import (
    PermissionManager, PermissionConfig, PermissionMode,
    ToolCall, PathRule,
)


@pytest.fixture
def default_mgr():
    return PermissionManager(PermissionConfig(mode=PermissionMode.DEFAULT))


@pytest.fixture
def auto_mgr():
    return PermissionManager(PermissionConfig(
        mode=PermissionMode.AUTO,
        path_rules=[
            PathRule(pattern="/safe/*", allow=True),
            PathRule(pattern="/secret/*", allow=False),
        ],
    ))


@pytest.fixture
def plan_mgr():
    return PermissionManager(PermissionConfig(mode=PermissionMode.PLAN))


class TestPlanMode:
    @pytest.mark.asyncio
    async def test_read_allowed(self, plan_mgr):
        assert await plan_mgr.check(ToolCall(tool="read"))

    @pytest.mark.asyncio
    async def test_grep_allowed(self, plan_mgr):
        assert await plan_mgr.check(ToolCall(tool="grep"))

    @pytest.mark.asyncio
    async def test_glob_allowed(self, plan_mgr):
        assert await plan_mgr.check(ToolCall(tool="glob"))

    @pytest.mark.asyncio
    async def test_write_blocked(self, plan_mgr):
        assert not await plan_mgr.check(ToolCall(tool="write"))

    @pytest.mark.asyncio
    async def test_bash_blocked(self, plan_mgr):
        assert not await plan_mgr.check(ToolCall(tool="bash"))

    @pytest.mark.asyncio
    async def test_edit_blocked(self, plan_mgr):
        assert not await plan_mgr.check(ToolCall(tool="edit"))


class TestAutoMode:
    @pytest.mark.asyncio
    async def test_safe_path_allowed(self, auto_mgr):
        tc = ToolCall(tool="write", input={"file_path": "/safe/test.txt"})
        assert await auto_mgr.check(tc)

    @pytest.mark.asyncio
    async def test_secret_path_denied(self, auto_mgr):
        tc = ToolCall(tool="write", input={"file_path": "/secret/key.pem"})
        assert not await auto_mgr.check(tc)

    @pytest.mark.asyncio
    async def test_dangerous_command_denied(self, auto_mgr):
        tc = ToolCall(tool="bash", input={"command": "rm -rf /"})
        assert not await auto_mgr.check(tc)

    @pytest.mark.asyncio
    async def test_sudo_denied(self, auto_mgr):
        tc = ToolCall(tool="bash", input={"command": "sudo apt install"})
        assert not await auto_mgr.check(tc)

    @pytest.mark.asyncio
    async def test_safe_command_allowed(self, auto_mgr):
        tc = ToolCall(tool="bash", input={"command": "ls -la"})
        assert await auto_mgr.check(tc)

    @pytest.mark.asyncio
    async def test_no_path_allowed_by_default(self, auto_mgr):
        tc = ToolCall(tool="write", input={"content": "hello"})
        assert await auto_mgr.check(tc)


class TestDefaultMode:
    @pytest.mark.asyncio
    async def test_read_auto_pass(self, default_mgr):
        assert await default_mgr.check(ToolCall(tool="read"))

    @pytest.mark.asyncio
    async def test_grep_auto_pass(self, default_mgr):
        assert await default_mgr.check(ToolCall(tool="grep"))

    @pytest.mark.asyncio
    async def test_write_requires_approval_timeout(self, default_mgr):
        """Write in default mode should timeout (no user to approve)."""
        # Override timeout to be fast for test
        import asyncio
        tc = ToolCall(tool="write", input={"file_path": "/tmp/test"})
        # Patch the timeout
        original = default_mgr._request_approval

        async def fast_timeout(tool_call):
            try:
                return await asyncio.wait_for(
                    asyncio.get_event_loop().create_future(), timeout=0.1
                )
            except asyncio.TimeoutError:
                return False

        default_mgr._request_approval = fast_timeout
        result = await default_mgr.check(tc)
        assert not result  # times out = denied


class TestApprovalResolution:
    @pytest.mark.asyncio
    async def test_resolve_approval(self):
        mgr = PermissionManager(PermissionConfig(mode=PermissionMode.DEFAULT))
        import asyncio

        tc = ToolCall(tool="write")
        approval_id = f"write:{id(tc)}"

        # simulate approval in background
        async def approve_later():
            await asyncio.sleep(0.05)
            mgr.resolve_approval(approval_id, True)

        future = asyncio.get_event_loop().create_future()
        mgr._pending_approvals[approval_id] = future
        asyncio.create_task(approve_later())

        result = await asyncio.wait_for(future, timeout=1.0)
        assert result is True

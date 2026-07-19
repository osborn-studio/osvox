"""Tests for engine.permissions — three-level access control."""

import asyncio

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
    async def test_write_fails_closed_without_approval_notifier(self, default_mgr):
        tool_call = ToolCall(tool="write", input={"file_path": "/tmp/test"})

        assert await default_mgr.check(tool_call) is False


class TestApprovalResolution:
    @pytest.mark.asyncio
    async def test_pending_requests_are_available_for_reconciliation(self):
        request_published = asyncio.Event()

        async def notify(_request):
            request_published.set()

        manager = PermissionManager(
            PermissionConfig(mode=PermissionMode.DEFAULT),
            on_request=notify,
            approval_timeout_seconds=5,
        )
        pending_check = asyncio.create_task(
            manager.check(
                ToolCall(tool="write", input={"file_path": "/tmp/reconcile.txt"}),
                task_id="task-reconcile",
                agent_id="codex",
            )
        )
        await request_published.wait()

        pending = manager.list_pending_requests()

        assert len(pending) == 1
        assert pending[0].task_id == "task-reconcile"
        assert pending[0].agent_id == "codex"
        assert pending[0].tool == "write"
        assert manager.resolve_approval(pending[0].approval_id, False)
        assert await pending_check is False
        assert manager.list_pending_requests() == []

    @pytest.mark.asyncio
    async def test_request_emits_exact_scope_and_resolves(self):
        requests = []

        async def notify(request):
            requests.append(request)
            assert manager.resolve_approval(request.approval_id, True)

        manager = PermissionManager(
            PermissionConfig(mode=PermissionMode.DEFAULT),
            on_request=notify,
        )
        tool_call = ToolCall(
            tool="write",
            input={"file_path": "/tmp/vox-agent.txt", "content": "hello"},
        )

        allowed = await manager.check(
            tool_call,
            task_id="task-123",
            agent_id="codex",
        )

        assert allowed is True
        assert len(requests) == 1
        request = requests[0]
        assert request.task_id == "task-123"
        assert request.agent_id == "codex"
        assert request.tool == "write"
        assert request.scope == {
            "content": "hello",
            "file_path": "/tmp/vox-agent.txt",
        }
        assert request.requested_at < request.expires_at

    def test_unknown_or_expired_approval_cannot_be_resolved(self):
        manager = PermissionManager(PermissionConfig(mode=PermissionMode.DEFAULT))

        assert manager.resolve_approval("missing", True) is False

    @pytest.mark.asyncio
    async def test_always_for_file_persists_an_exact_tool_and_path_rule(self, tmp_path):
        requests = []
        rules_path = tmp_path / "permission_rules.json"

        async def notify(request):
            requests.append(request)
            assert manager.resolve_approval(
                request.approval_id,
                True,
                remember_scope=True,
            )

        manager = PermissionManager(
            PermissionConfig(mode=PermissionMode.DEFAULT),
            on_request=notify,
            rules_path=rules_path,
        )

        assert await manager.check(ToolCall(
            tool="write",
            input={"file_path": "/tmp/report.md", "content": "first"},
        ))
        assert rules_path.exists()

        restarted = PermissionManager(
            PermissionConfig(mode=PermissionMode.DEFAULT),
            rules_path=rules_path,
        )
        assert await restarted.check(ToolCall(
            tool="write",
            input={"file_path": "/tmp/report.md", "content": "second"},
        ))
        assert not await restarted.check(ToolCall(
            tool="write",
            input={"file_path": "/tmp/other.md", "content": "second"},
        ))
        assert not await restarted.check(ToolCall(
            tool="edit",
            input={"file_path": "/tmp/report.md", "content": "second"},
        ))
        assert len(requests) == 1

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

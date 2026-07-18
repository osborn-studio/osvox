"""Integration tests for engine.server — full API surface."""

import asyncio
import pytest

from httpx import AsyncClient, ASGITransport

from engine import server as srv
from engine.app_context import create_app_context
from engine.models import EngineEvent, EventType


@pytest.fixture
def context(tmp_path):
    """Each test gets its own complete application context."""
    isolated = create_app_context(data_dir=tmp_path, voice_memory_db=None)
    isolated.store.connect()

    async def instant_done(agent_id, prompt, **kwargs):
        yield EngineEvent(type=EventType.DONE, result={})

    isolated.scheduler.engine.run = instant_done
    yield isolated
    isolated.close()


@pytest.fixture
def client(context):
    transport = ASGITransport(app=srv.create_app(context))
    return AsyncClient(transport=transport, base_url="http://test")


# -- Health & Status ---------------------------------------------------------

class TestHealth:
    @pytest.mark.asyncio
    async def test_health(self, client):
        r = await client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert "active_tasks" in data

    @pytest.mark.asyncio
    async def test_engine_status(self, client):
        r = await client.get("/v1/engine/status")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


# -- Tools -------------------------------------------------------------------

class TestToolsAPI:
    @pytest.mark.asyncio
    async def test_list_tools(self, client):
        r = await client.get("/v1/tools")
        assert r.status_code == 200
        tools = r.json()
        names = {t["name"] for t in tools}
        assert "read" in names
        assert "bash" in names
        assert "web_search" in names
        assert "web_fetch" in names
        assert len(tools) == 8


# -- Skills ------------------------------------------------------------------

class TestSkillsAPI:
    @pytest.mark.asyncio
    async def test_list_skills_empty(self, client):
        r = await client.get("/v1/skills")
        assert r.status_code == 200
        assert r.json() == []

    @pytest.mark.asyncio
    async def test_list_skills_with_file(self, client, context, tmp_path):
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        (skills_dir / "test-skill.md").write_text(
            "---\nname: test-skill\ndescription: A test skill\ntools: [read, grep]\n---\nYou are a test agent."
        )
        context.skill_loader.skills_dir = skills_dir
        r = await client.get("/v1/skills")
        assert r.status_code == 200
        skills = r.json()
        assert len(skills) == 1
        assert skills[0]["name"] == "test-skill"
        assert "read" in skills[0]["tools"]


# -- Tasks CRUD --------------------------------------------------------------

class TestTasksAPI:
    @pytest.mark.asyncio
    async def test_create_task(self, client):
        r = await client.post("/v1/tasks", json={
            "agent_id": "claude-code",
            "title": "Write tests",
            "prompt": "write unit tests",
        })
        assert r.status_code == 200
        data = r.json()
        assert "task_id" in data
        assert data["status"] == "draft"

    @pytest.mark.asyncio
    async def test_get_task(self, client):
        r1 = await client.post("/v1/tasks", json={
            "agent_id": "claude", "title": "test", "prompt": "test",
        })
        tid = r1.json()["task_id"]
        await asyncio.sleep(0.3)
        r2 = await client.get(f"/v1/tasks/{tid}")
        assert r2.status_code == 200
        assert r2.json()["id"] == tid

    @pytest.mark.asyncio
    async def test_get_nonexistent_task(self, client):
        r = await client.get("/v1/tasks/nonexistent")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_list_tasks(self, client):
        for i in range(3):
            await client.post("/v1/tasks", json={
                "agent_id": "claude", "title": f"task-{i}", "prompt": "x",
            })
        await asyncio.sleep(0.1)
        r = await client.get("/v1/tasks")
        assert r.status_code == 200
        assert len(r.json()) == 3

    @pytest.mark.asyncio
    async def test_list_tasks_by_agent(self, client):
        await client.post("/v1/tasks", json={
            "agent_id": "claude", "title": "a", "prompt": "x",
        })
        await client.post("/v1/tasks", json={
            "agent_id": "codex", "title": "b", "prompt": "x",
        })
        await asyncio.sleep(0.1)
        r = await client.get("/v1/tasks?agent_id=claude")
        assert len(r.json()) == 1

    @pytest.mark.asyncio
    async def test_get_task_messages_empty(self, client):
        r1 = await client.post("/v1/tasks", json={
            "agent_id": "claude", "title": "test", "prompt": "test",
            "provider": "noop",
        })
        tid = r1.json()["task_id"]
        r2 = await client.get(f"/v1/tasks/{tid}/messages")
        assert r2.status_code == 200
        assert isinstance(r2.json(), list)

    @pytest.mark.asyncio
    async def test_create_task_with_priority(self, client):
        r = await client.post("/v1/tasks", json={
            "agent_id": "claude", "title": "urgent", "prompt": "fix now",
            "priority": 3,
        })
        assert r.status_code == 200
        await asyncio.sleep(0.1)
        tid = r.json()["task_id"]
        r2 = await client.get(f"/v1/tasks/{tid}")
        assert r2.json()["priority"] == 3


# -- Cancel ------------------------------------------------------------------

class TestCancelAPI:
    @pytest.mark.asyncio
    async def test_cancel_nonexistent(self, client):
        r = await client.post("/v1/tasks/nope/cancel")
        assert r.status_code == 400


# -- Permissions -------------------------------------------------------------

class TestPermissionsAPI:
    @pytest.mark.asyncio
    async def test_approve_endpoint(self, client):
        r = await client.post("/v1/permissions/approve", json={
            "approval_id": "test:123",
            "approved": True,
        })
        assert r.status_code == 200
        assert r.json()["ok"] is True

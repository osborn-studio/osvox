"""Tests for engine.store — three-database storage manager."""

import pytest
import tempfile
from pathlib import Path

from engine.store import StoreManager
from engine.models import Task, TaskStatus, TaskPriority, TaskMessage, ActivityEntry


@pytest.fixture
def store():
    with tempfile.TemporaryDirectory() as td:
        s = StoreManager(Path(td))
        s.connect()
        yield s
        s.close()


class TestTaskCRUD:
    def test_insert_and_get(self, store):
        t = Task(agent_id="claude", title="write tests")
        store.insert_task(t)
        row = store.get_task(t.id)
        assert row is not None
        assert row["title"] == "write tests"
        assert row["status"] == "draft"

    def test_get_nonexistent(self, store):
        assert store.get_task("nope") is None

    def test_update_status(self, store):
        t = Task(agent_id="claude", title="test")
        store.insert_task(t)
        store.update_task_status(t.id, TaskStatus.PLANNED)
        row = store.get_task(t.id)
        assert row["status"] == "planned"

    def test_update_with_kwargs(self, store):
        t = Task(agent_id="claude", title="test")
        store.insert_task(t)
        store.update_task_status(t.id, TaskStatus.FAILED, error="timeout")
        row = store.get_task(t.id)
        assert row["status"] == "failed"
        assert row["error"] == "timeout"

    def test_list_tasks_all(self, store):
        for i in range(3):
            store.insert_task(Task(agent_id="claude", title=f"task-{i}"))
        assert len(store.list_tasks()) == 3

    def test_list_tasks_by_agent(self, store):
        store.insert_task(Task(agent_id="claude", title="a"))
        store.insert_task(Task(agent_id="codex", title="b"))
        assert len(store.list_tasks(agent_id="claude")) == 1

    def test_list_tasks_by_status(self, store):
        t = Task(agent_id="claude", title="a")
        store.insert_task(t)
        store.update_task_status(t.id, TaskStatus.PLANNED)
        store.insert_task(Task(agent_id="claude", title="b"))
        assert len(store.list_tasks(status="planned")) == 1
        assert len(store.list_tasks(status="draft")) == 1


class TestTaskMessageCRUD:
    def test_insert_and_list(self, store):
        t = Task(agent_id="claude", title="test")
        store.insert_task(t)

        for i in range(5):
            store.insert_task_message(TaskMessage(
                task_id=t.id, seq=i + 1,
                author_type="agent", author_id="claude",
                type="text", content=f"msg-{i}",
            ))

        msgs = store.list_task_messages(t.id)
        assert len(msgs) == 5
        assert msgs[0]["seq"] == 1
        assert msgs[4]["content"] == "msg-4"

    def test_messages_ordered_by_seq(self, store):
        t = Task(agent_id="claude", title="test")
        store.insert_task(t)
        # insert out of order
        store.insert_task_message(TaskMessage(
            task_id=t.id, seq=3, author_type="agent", author_id="claude",
            type="text", content="third",
        ))
        store.insert_task_message(TaskMessage(
            task_id=t.id, seq=1, author_type="agent", author_id="claude",
            type="text", content="first",
        ))
        msgs = store.list_task_messages(t.id)
        assert msgs[0]["content"] == "first"
        assert msgs[1]["content"] == "third"

    def test_empty_messages(self, store):
        assert store.list_task_messages("nonexistent") == []


class TestActivityLog:
    def test_insert(self, store):
        entry = ActivityEntry(
            actor_type="system", actor_id="scheduler",
            action="task:created",
            target_type="task", target_id="t1",
            details={"title": "test"},
        )
        store.insert_activity(entry)
        # no crash = pass (no list method yet, just verify write)


class TestDatabaseIsolation:
    def test_separate_files(self, store):
        """tasks.db and activity.db should be separate files."""
        files = list(store.data_dir.glob("*.db"))
        db_names = {f.name for f in files}
        assert "tasks.db" in db_names
        assert "activity.db" in db_names

    def test_wal_mode(self, store):
        """Both databases should use WAL journal mode."""
        mode = store._tasks_db.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode == "wal"
        mode = store._activity_db.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode == "wal"

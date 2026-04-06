"""Tests for engine.quickstart — one-function bootstrap."""

import pytest
from pathlib import Path
from engine.quickstart import create_engine


class TestQuickstart:
    def test_create(self, tmp_path):
        engine = create_engine(data_dir=tmp_path / "data")
        assert engine.store is not None
        assert engine.scheduler is not None
        assert engine.orchestrator is not None
        assert engine.event_bus is not None
        assert len(engine.tool_registry.list_tools()) == 8
        engine.store.close()

    def test_components_accessible(self, tmp_path):
        engine = create_engine(data_dir=tmp_path / "data")
        # Verify all major components exist
        attrs = [
            "store", "event_bus", "scheduler", "agent_engine",
            "orchestrator", "intent_parser", "analytics",
            "health_checker", "cost_tracker", "heartbeat",
            "search", "tag_mgr", "comment_mgr",
            "router", "dashboard", "metrics",
        ]
        for attr in attrs:
            assert hasattr(engine, attr), f"missing: {attr}"
        engine.store.close()

    @pytest.mark.asyncio
    async def test_create_and_use(self, tmp_path):
        engine = create_engine(data_dir=tmp_path / "data")
        result = await engine.orchestrator.process_message(
            "记一下：明天开会", agent_id=None,
        )
        assert result.action == "recorded"
        engine.store.close()

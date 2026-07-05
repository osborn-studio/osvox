"""Tests for engine.agent_answerer — the pluggable answer seam."""

import pytest

from engine.agent_answerer import MockAnswerer, get_answerer


def _node(nid, title, body, ntype="DECISION"):
    return {"id": nid, "title": title, "body": body, "type": ntype}


class TestMockAnswerer:
    def test_name(self):
        assert MockAnswerer().name == "mock"

    def test_deterministic(self):
        nodes = [_node("mem_1", "Launch in Japan", "We will launch in July.")]
        a = MockAnswerer().answer("japan launch", nodes)
        b = MockAnswerer().answer("japan launch", nodes)
        assert a == b
        assert isinstance(a, str) and a

    def test_grounded_in_context(self):
        nodes = [_node("mem_1", "Launch in Japan", "We will launch in July.")]
        answer = MockAnswerer().answer("when do we launch", nodes)
        # references the actual matched memory (title or body), not a canned stub
        assert "Launch in Japan" in answer or "July" in answer

    def test_no_context(self):
        answer = MockAnswerer().answer("anything", [])
        assert "no" in answer.lower() or "0" in answer  # signals empty, no crash


class TestRegistry:
    def test_default_is_mock(self, monkeypatch):
        monkeypatch.delenv("VOXAGENT_ANSWERER", raising=False)
        assert get_answerer().name == "mock"

    def test_env_selection(self, monkeypatch):
        monkeypatch.setenv("VOXAGENT_ANSWERER", "mock")
        assert get_answerer().name == "mock"

    def test_unknown_raises(self):
        with pytest.raises(ValueError, match="unknown answerer"):
            get_answerer("does-not-exist")

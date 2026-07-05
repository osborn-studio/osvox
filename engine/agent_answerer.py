"""Pluggable answer seam for the agent-query endpoint.

Mirrors engine.asr: a Protocol + a deterministic mock (default) + an
env-selected registry (VOXAGENT_ANSWERER). The mock produces a real,
grounded, cited answer by synthesizing over the matched memory nodes — no
LLM required, fully deterministic for tests. A real LLM/orchestrator-backed
answerer plugs in behind this same seam later without touching the endpoint.
"""

from __future__ import annotations

import os
from typing import Protocol

_PREVIEW_CHARS = 200
_ALSO_LIMIT = 3


class AnswererAdapter(Protocol):
    name: str

    def answer(self, query: str, context_nodes: list[dict]) -> str:
        """Return a natural-language answer grounded in the context nodes."""
        ...


class MockAnswerer:
    """Deterministic extractive answerer over the matched memory nodes."""

    name = "mock"

    def answer(self, query: str, context_nodes: list[dict]) -> str:
        if not context_nodes:
            return f"No memory found for “{query}”."
        lead = context_nodes[0]
        title = lead.get("title") or ""
        body = (lead.get("body") or "")[:_PREVIEW_CHARS]
        answer = f"Based on {len(context_nodes)} memory item(s) for “{query}”: {title} — {body}"
        others = [n.get("title") or "" for n in context_nodes[1:1 + _ALSO_LIMIT]]
        others = [t for t in others if t]
        if others:
            answer += f" (also: {', '.join(others)})"
        return answer


_ANSWERER_FACTORIES = {
    "mock": MockAnswerer,
}


def get_answerer(name: str | None = None) -> AnswererAdapter:
    resolved = name or os.environ.get("VOXAGENT_ANSWERER", "mock")
    try:
        return _ANSWERER_FACTORIES[resolved]()
    except KeyError:
        raise ValueError(
            f"unknown answerer: {resolved!r} (available: {sorted(_ANSWERER_FACTORIES)})"
        ) from None

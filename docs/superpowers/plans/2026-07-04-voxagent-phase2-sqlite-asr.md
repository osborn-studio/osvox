# VOXAGENT Phase 2 Slice 1: SQLite Persistence + ASR Adapter + Process/Summary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Durable SQLite persistence for the voice-memory layer behind the existing repository surface, an ASR adapter abstraction (deterministic mock first, sherpa-onnx later), and the deferred `POST /v1/capture/sessions/:id/process` + `GET /v1/capture/sessions/:id/summary` endpoints end-to-end (Python engine + contracts + TS gateway).

**Architecture:** Extract pure dict-builder functions from `VoiceMemoryRepository` so a new `SqliteVoiceMemoryRepository` (stdlib `sqlite3`, WAL, JSON-blob rows with indexed columns) exposes the exact same duck-typed surface; the whole existing contract-flow test suite is parametrized to run against both implementations. ASR sits behind `AsrAdapter` (protocol + registry, env-selectable); `process` transcribes via the adapter and generates a deterministic summary node; `summary` returns session-scoped nodes grouped by type.

**Tech Stack:** Python 3.14 (stdlib sqlite3, FastAPI, pytest), Zod + node:test (contracts/gateway).

**Spec sources:** master brief §13 (ASR strategy: adapter interface, mock first) and §21 Phase 2; CLAUDE_BUILD_INSTRUCTIONS §7 (process/summary endpoints) and §11 (deterministic mock ASR).

**Conventions that bind every task** (established in the merged mobile-foundation pass):
- All JSON responses camelCase, matching `packages/contracts/src/*.ts` — the TS gateway `schema.parse`s Python responses directly.
- Engine tests: `TestClient(server.app)` WITHOUT context manager (lifespan never runs); fixtures rebind module globals (`server.voice_memory_repo` etc.).
- Static `/v1/memory/*` routes must stay registered before legacy `/v1/memory/{agent_id}` (Starlette matches in registration order).
- Never create a top-level `mcp/` directory (shadows the MCP SDK); the MCP package is `voxagent_mcp/`.
- After editing `packages/contracts`: `npm --prefix packages/contracts run build` (api-ts resolves built dist).
- TS tests: node:test + assert/strict; run `npm --prefix services/api-ts test` (no filter args).
- Ruff is CI-gated: `.venv/bin/ruff check <files>` must pass on every Python file you touch.
- Commits: conventional style, trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`, never `git add -A`.

---

## File Structure

Create:
- `engine/asr.py` — `AsrAdapter` protocol, `MockAsrAdapter`, `get_asr_adapter()` registry (env `VOXAGENT_ASR_ADAPTER`, default `mock`).
- `engine/voice_memory_sqlite.py` — `SqliteVoiceMemoryRepository`, same duck-typed surface as `VoiceMemoryRepository`.
- `tests/test_engine_asr_adapter.py` — adapter unit tests.
- `tests/test_voice_memory_sqlite.py` — SQLite-specific tests (schema bootstrap, reconnect persistence).

Modify:
- `engine/voice_memory.py` — extract `build_session/build_segment/build_node` module functions; repo delegates to them; add `list_nodes_for_session`.
- `engine/server.py` — process/summary endpoints; env-var repo selection at bootstrap.
- `tests/test_voice_memory_contract_flow.py` — parametrize the `client` fixture over both repo implementations; add process/summary flow tests.
- `packages/contracts/src/capture.ts` + `src/index.ts` — `captureSummarySchema`.
- `services/api-ts/src/routes/capture.ts` — proxy the two new endpoints.
- `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` — route tests.
- `docs/demos/mobile-killer-workflow.md` — document process/summary + SQLite env var.

---

## Task 1: Extract shared dict builders + `list_nodes_for_session`

**Files:**
- Modify: `engine/voice_memory.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing test**

Append to the existing `TestMemoryNodes` class (reuse the existing `client` fixture):

```python
    def test_list_nodes_for_session(self, client):
        session = client.post("/v1/capture/sessions", json=_session_payload()).json()
        other = client.post("/v1/capture/sessions", json=_session_payload()).json()
        import engine.server as server
        a = server.voice_memory_repo.add_memory_node(
            {"workspaceId": "ws_test", "sourceSessionId": session["id"],
             "type": "SUMMARY", "title": "s", "body": "b", "tags": [], "confidence": 0.9})
        server.voice_memory_repo.add_memory_node(
            {"workspaceId": "ws_test", "sourceSessionId": other["id"],
             "type": "SUMMARY", "title": "s2", "body": "b2", "tags": [], "confidence": 0.9})
        b = server.voice_memory_repo.add_memory_node(
            {"workspaceId": "ws_test", "sourceSessionId": session["id"],
             "type": "ACTION_ITEM", "title": "a", "body": "b", "tags": [], "confidence": 0.9})

        nodes = server.voice_memory_repo.list_nodes_for_session(session["id"])
        assert {n["id"] for n in nodes} == {a["id"], b["id"]}
        summaries = server.voice_memory_repo.list_nodes_for_session(session["id"], node_type="SUMMARY")
        assert [n["id"] for n in summaries] == [a["id"]]
```

(If the file has no `_session_payload()` helper, use the same inline session-payload dict its other tests use — match the file's existing style.)

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k list_nodes_for_session`
Expected: FAIL with `AttributeError: ... 'VoiceMemoryRepository' object has no attribute 'list_nodes_for_session'`

- [ ] **Step 3: Extract builders and add the method**

In `engine/voice_memory.py`, move the dict-construction bodies of `create_session`, `add_segment`, `add_memory_node` into module-level functions (identical field logic, just relocated):

```python
def build_session(payload: dict) -> dict:
    session_id = f"cap_{uuid4().hex[:12]}"
    timestamp = now_iso()
    return {
        "id": session_id,
        "workspaceId": payload.get("workspaceId"),
        "ownerUserId": payload.get("ownerUserId"),
        "edition": payload.get("edition", "PERSONAL"),
        "source": payload.get("source"),
        "mode": payload.get("mode"),
        "title": payload.get("title"),
        "startedAt": timestamp,
        "endedAt": None,
        "languageHints": payload.get("languageHints", []),
        "detectedLanguages": payload.get("detectedLanguages", []),
        "privacyLevel": payload.get("privacyLevel"),
        "consentState": payload.get("consentState"),
        "deviceIds": payload.get("deviceIds", []),
        "localOnlyUntilSync": payload.get("localOnlyUntilSync", False),
        "status": "RECORDING",
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }


def build_segment(session_id: str, payload: dict) -> dict:
    return {
        "id": f"seg_{uuid4().hex[:12]}",
        "sessionId": session_id,
        "speakerId": payload.get("speakerId"),
        "speakerLabel": payload.get("speakerLabel"),
        "startMs": payload.get("startMs"),
        "endMs": payload.get("endMs"),
        "language": payload.get("language"),
        "textRaw": payload.get("textRaw"),
        "textNormalized": payload.get("textNormalized"),
        "textTranslated": payload.get("textTranslated"),
        "translationTargetLanguage": payload.get("translationTargetLanguage"),
        "confidence": payload.get("confidence"),
        "model": payload.get("model"),
        "isUserMarked": payload.get("isUserMarked", False),
        "embeddingId": payload.get("embeddingId"),
    }


def build_node(payload: dict) -> dict:
    timestamp = now_iso()
    return {
        "id": f"mem_{uuid4().hex[:12]}",
        "workspaceId": payload.get("workspaceId"),
        "ownerUserId": payload.get("ownerUserId"),
        "sourceSessionId": payload.get("sourceSessionId"),
        "type": payload.get("type"),
        "title": payload.get("title"),
        "body": payload.get("body"),
        "language": payload.get("language"),
        "importance": payload.get("importance", "MEDIUM"),
        "visibility": payload.get("visibility", "PRIVATE"),
        "tags": payload.get("tags", []),
        "metadata": payload.get("metadata", {}),
        "confidence": payload.get("confidence"),
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }
```

The repository methods become thin: `create_session` calls `build_session(payload)`, stores it, initializes the segment list, returns it — same for the other two. Also extract the search-match logic so both repos share it:

```python
def node_matches(node: dict, needle: str) -> bool:
    haystack = " ".join(
        [node.get("title", ""), node.get("body", ""), *node.get("tags", [])]
    ).lower()
    return needle in haystack
```

(`search_memory` uses `node_matches(node, query.lower())`.) Then add the new method to `VoiceMemoryRepository`:

```python
    def list_nodes_for_session(self, session_id: str, node_type: str | None = None) -> list:
        nodes = [
            n for n in self.memory_nodes.values()
            if n.get("sourceSessionId") == session_id
        ]
        if node_type is not None:
            nodes = [n for n in nodes if n["type"] == node_type]
        nodes.sort(key=lambda n: n["createdAt"])
        return nodes
```

- [ ] **Step 4: Run tests to verify pass + no regression**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q`
Expected: all pass (29 = 28 existing + 1 new)

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/voice_memory.py tests/test_voice_memory_contract_flow.py
git add engine/voice_memory.py tests/test_voice_memory_contract_flow.py
git commit -m "refactor: extract voice memory dict builders and add list_nodes_for_session"
```

## Task 2: ASR adapter abstraction with mock adapter

**Files:**
- Create: `engine/asr.py`
- Test: `tests/test_engine_asr_adapter.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_engine_asr_adapter.py`:

```python
"""Tests for engine.asr — ASR adapter abstraction."""

import pytest

from engine.asr import MockAsrAdapter, get_asr_adapter


class TestMockAsrAdapter:
    def test_name(self):
        assert MockAsrAdapter().name == "mock"

    def test_transcribe_returns_deterministic_segments(self):
        adapter = MockAsrAdapter()
        first = adapter.transcribe(session_id="cap_x", audio_path=None, language_hints=["zh", "ja", "en"])
        second = adapter.transcribe(session_id="cap_x", audio_path=None, language_hints=["zh", "ja", "en"])
        assert first == second
        assert len(first) >= 6

    def test_segments_are_camelcase_payloads(self):
        segments = MockAsrAdapter().transcribe(session_id="cap_x", audio_path=None, language_hints=[])
        for seg in segments:
            for key in ("speakerId", "startMs", "endMs", "textRaw", "textNormalized", "model", "language"):
                assert key in seg, f"missing {key}"
            assert "id" not in seg  # repository assigns ids
            assert "sessionId" not in seg  # endpoint supplies the session
        assert segments[0]["model"] == "mock-asr"

    def test_timestamps_increase(self):
        segments = MockAsrAdapter().transcribe(session_id="cap_x", audio_path=None, language_hints=[])
        for prev, cur in zip(segments, segments[1:]):
            assert cur["startMs"] >= prev["endMs"]

    def test_covers_three_languages(self):
        segments = MockAsrAdapter().transcribe(session_id="cap_x", audio_path=None, language_hints=[])
        assert {"zh", "ja", "en"} <= {s["language"] for s in segments}


class TestRegistry:
    def test_default_is_mock(self, monkeypatch):
        monkeypatch.delenv("VOXAGENT_ASR_ADAPTER", raising=False)
        assert get_asr_adapter().name == "mock"

    def test_env_selection(self, monkeypatch):
        monkeypatch.setenv("VOXAGENT_ASR_ADAPTER", "mock")
        assert get_asr_adapter().name == "mock"

    def test_unknown_adapter_raises(self):
        with pytest.raises(ValueError, match="unknown ASR adapter"):
            get_asr_adapter("does-not-exist")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_adapter.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.asr'`

- [ ] **Step 3: Implement `engine/asr.py`**

```python
"""ASR adapter abstraction (master brief §13).

Business logic never binds to a concrete ASR engine. Adapters implement the
``AsrAdapter`` protocol; ``get_asr_adapter`` resolves one by name (or the
``VOXAGENT_ASR_ADAPTER`` env var, default ``mock``). Phase 2 adds a
sherpa-onnx adapter behind this same seam; the deterministic mock unblocks
UI/API/workflow tests without model packaging.

Adapters return transcript-segment PAYLOADS (camelCase, matching
``transcriptSegmentSchema`` minus ``id``/``sessionId``, which the repository
and endpoint assign).
"""

from __future__ import annotations

import os
from typing import Protocol

from .mock_asr import MOCK_TRANSCRIPT_SEGMENTS


class AsrAdapter(Protocol):
    name: str

    def transcribe(
        self,
        session_id: str,
        audio_path: str | None,
        language_hints: list[str],
    ) -> list[dict]:
        """Return transcript-segment payload dicts for the given audio."""
        ...


class MockAsrAdapter:
    """Deterministic mock: always yields the sample multilingual meeting."""

    name = "mock"

    def transcribe(
        self,
        session_id: str,
        audio_path: str | None,
        language_hints: list[str],
    ) -> list[dict]:
        return [dict(segment) for segment in MOCK_TRANSCRIPT_SEGMENTS]


_ADAPTERS: dict[str, type] = {
    "mock": MockAsrAdapter,
}


def get_asr_adapter(name: str | None = None) -> AsrAdapter:
    resolved = name or os.environ.get("VOXAGENT_ASR_ADAPTER", "mock")
    try:
        return _ADAPTERS[resolved]()
    except KeyError:
        raise ValueError(
            f"unknown ASR adapter: {resolved!r} (available: {sorted(_ADAPTERS)})"
        ) from None
```

NOTE: inspect `engine/mock_asr.py` first — `MOCK_TRANSCRIPT_SEGMENTS` entries must NOT contain `id`/`sessionId` keys (they are payloads posted to the segments endpoint, so they should already be clean). If any entry carries keys the test forbids, strip them in `transcribe()` with a dict comprehension instead of `dict(segment)`.

- [ ] **Step 4: Run tests to verify pass**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_adapter.py -q`
Expected: 8 passed

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/asr.py tests/test_engine_asr_adapter.py
git add engine/asr.py tests/test_engine_asr_adapter.py
git commit -m "feat: add ASR adapter abstraction with deterministic mock"
```

## Task 3: Process + summary endpoints

**Files:**
- Modify: `engine/server.py` (new endpoints in the "VOXAGENT Voice Memory" section, near the other capture-session routes)
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing tests**

Add a new class to `tests/test_voice_memory_contract_flow.py`:

```python
class TestProcessAndSummary:
    def _create_session(self, client):
        return client.post("/v1/capture/sessions", json={
            "workspaceId": "ws_test", "ownerUserId": "user_test",
            "source": "MOBILE", "mode": "MEETING",
            "languageHints": ["zh", "ja", "en"], "privacyLevel": "PERSONAL",
            "consentState": "GRANTED", "deviceIds": [],
            "localOnlyUntilSync": False,
        }).json()

    def test_process_transcribes_and_summarizes(self, client):
        session = self._create_session(client)
        r = client.post(f"/v1/capture/sessions/{session['id']}/process", json={})
        assert r.status_code == 200
        processed = r.json()
        assert processed["status"] == "READY"
        assert set(processed["detectedLanguages"]) == {"zh", "ja", "en"}

        segments = client.get(f"/v1/capture/sessions/{session['id']}/transcript-segments").json()
        assert len(segments) >= 6
        assert all(seg["sessionId"] == session["id"] for seg in segments)

        summary = client.get(f"/v1/capture/sessions/{session['id']}/summary").json()
        assert summary["sessionId"] == session["id"]
        assert summary["status"] == "READY"
        assert len(summary["summaryNodes"]) == 1
        node = summary["summaryNodes"][0]
        assert node["type"] == "SUMMARY"
        assert node["sourceSessionId"] == session["id"]
        assert node["body"]  # non-empty deterministic summary

    def test_process_is_idempotent_for_segments(self, client):
        session = self._create_session(client)
        client.post(f"/v1/capture/sessions/{session['id']}/process", json={})
        first = client.get(f"/v1/capture/sessions/{session['id']}/transcript-segments").json()
        client.post(f"/v1/capture/sessions/{session['id']}/process", json={})
        second = client.get(f"/v1/capture/sessions/{session['id']}/transcript-segments").json()
        assert len(second) == len(first)
        summary = client.get(f"/v1/capture/sessions/{session['id']}/summary").json()
        assert len(summary["summaryNodes"]) == 1  # no duplicate summaries either

    def test_process_respects_existing_segments(self, client):
        session = self._create_session(client)
        client.post(f"/v1/capture/sessions/{session['id']}/transcript-segments", json={
            "speakerId": "spk_1", "startMs": 0, "endMs": 1000,
            "textRaw": "manual", "textNormalized": "Manual.",
            "confidence": 0.9, "model": "manual", "language": "en",
        })
        client.post(f"/v1/capture/sessions/{session['id']}/process", json={})
        segments = client.get(f"/v1/capture/sessions/{session['id']}/transcript-segments").json()
        assert len(segments) == 1  # adapter did not run over existing transcript

    def test_process_unknown_session_404(self, client):
        assert client.post("/v1/capture/sessions/cap_missing/process", json={}).status_code == 404

    def test_summary_unknown_session_404(self, client):
        assert client.get("/v1/capture/sessions/cap_missing/summary").status_code == 404

    def test_summary_before_process_is_empty(self, client):
        session = self._create_session(client)
        summary = client.get(f"/v1/capture/sessions/{session['id']}/summary").json()
        assert summary["summaryNodes"] == []
        assert summary["actionItems"] == []
        assert summary["decisions"] == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k "ProcessAndSummary"`
Expected: FAIL — 404s from missing routes (FastAPI returns 404 for unregistered paths, so the two 404 tests may pass vacuously; the substantive tests must fail with 404/405 where 200 was expected)

- [ ] **Step 3: Implement the endpoints**

In `engine/server.py`, add `from .asr import get_asr_adapter` next to the other engine imports, and add to the "VOXAGENT Voice Memory" section (after the transcript-segments routes):

```python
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
        adapter = get_asr_adapter(body.get("asrAdapter"))
        for segment_payload in adapter.transcribe(
            session_id=session_id,
            audio_path=body.get("audioPath"),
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
```

Notes: `now_iso` — import from `engine.voice_memory` if not already imported in server.py (`from .voice_memory import VoiceMemoryRepository, TokenLedger, now_iso`). `endedAt` must be added to the update only because `_SESSION_PATCHABLE_FIELDS` already whitelists it. `"endedAt": session.get("endedAt") or now_iso()` preserves an existing end time.

- [ ] **Step 4: Run the flow tests**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py tests/test_engine_asr_adapter.py -q`
Expected: all pass (29 + 6 new + 8 adapter = 43 total across the two files)

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/server.py tests/test_voice_memory_contract_flow.py
git add engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add capture session process and summary endpoints"
```

## Task 4: SQLite repository

**Files:**
- Create: `engine/voice_memory_sqlite.py`
- Test: `tests/test_voice_memory_sqlite.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_voice_memory_sqlite.py`:

```python
"""SQLite-specific tests for SqliteVoiceMemoryRepository.

Contract parity with the in-memory repo is covered by the parametrized
fixture in test_voice_memory_contract_flow.py (Task 5); this file tests
what only SQLite has: durability across reconnect and schema bootstrap.
"""

from engine.voice_memory_sqlite import SqliteVoiceMemoryRepository


def _payload():
    return {
        "workspaceId": "ws_t", "ownerUserId": "u_t", "source": "MOBILE",
        "mode": "MEETING", "languageHints": ["en"], "privacyLevel": "PERSONAL",
        "consentState": "GRANTED", "deviceIds": [], "localOnlyUntilSync": False,
    }


class TestDurability:
    def test_data_survives_reconnect(self, tmp_path):
        db = tmp_path / "vm.db"
        repo = SqliteVoiceMemoryRepository(db)
        session = repo.create_session(_payload())
        repo.add_segment(session["id"], {"speakerId": "s", "startMs": 0, "endMs": 5,
                                         "textRaw": "hi", "textNormalized": "Hi.",
                                         "confidence": 0.9, "model": "m", "language": "en"})
        node = repo.add_memory_node({"workspaceId": "ws_t", "sourceSessionId": session["id"],
                                     "type": "DECISION", "title": "T", "body": "B",
                                     "tags": ["x"], "confidence": 0.8})
        repo.close()

        reopened = SqliteVoiceMemoryRepository(db)
        assert reopened.get_session(session["id"])["mode"] == "MEETING"
        assert len(reopened.list_segments(session["id"])) == 1
        assert reopened.get_node(node["id"])["tags"] == ["x"]
        assert reopened.search_memory("T")["results"][0]["node"]["id"] == node["id"]
        reopened.close()

    def test_update_session_persists(self, tmp_path):
        db = tmp_path / "vm.db"
        repo = SqliteVoiceMemoryRepository(db)
        session = repo.create_session(_payload())
        repo.update_session(session["id"], {"status": "READY", "detectedLanguages": ["en"]})
        repo.close()
        reopened = SqliteVoiceMemoryRepository(db)
        stored = reopened.get_session(session["id"])
        assert stored["status"] == "READY"
        assert stored["detectedLanguages"] == ["en"]
        reopened.close()

    def test_segment_order_preserved(self, tmp_path):
        repo = SqliteVoiceMemoryRepository(tmp_path / "vm.db")
        session = repo.create_session(_payload())
        for i in range(5):
            repo.add_segment(session["id"], {"speakerId": "s", "startMs": i * 10,
                                             "endMs": i * 10 + 5, "textRaw": f"t{i}",
                                             "textNormalized": f"T{i}", "confidence": 0.9,
                                             "model": "m", "language": "en"})
        texts = [s["textRaw"] for s in repo.list_segments(session["id"])]
        assert texts == ["t0", "t1", "t2", "t3", "t4"]
        repo.close()


class TestSchema:
    def test_bootstrap_is_idempotent(self, tmp_path):
        db = tmp_path / "vm.db"
        SqliteVoiceMemoryRepository(db).close()
        SqliteVoiceMemoryRepository(db).close()  # second open migrates cleanly
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_sqlite.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.voice_memory_sqlite'`

- [ ] **Step 3: Implement `engine/voice_memory_sqlite.py`**

```python
"""SQLite-backed voice memory repository.

Same duck-typed surface as engine.voice_memory.VoiceMemoryRepository —
endpoints in engine/server.py call either implementation interchangeably
(selection via VOXAGENT_VOICE_MEMORY_DB, see server bootstrap).

Rows store the full camelCase dict as a JSON blob plus a few indexed
columns; list/search semantics reuse the shared helpers from
engine.voice_memory so both implementations stay behavior-identical.
Follows engine/store.py conventions: stdlib sqlite3, WAL, no ORM.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .voice_memory import build_node, build_segment, build_session, node_matches, now_iso

_SCHEMA = """
CREATE TABLE IF NOT EXISTS capture_sessions (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transcript_segments (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_segments_session ON transcript_segments(session_id, seq);
CREATE TABLE IF NOT EXISTS memory_nodes (
    id TEXT PRIMARY KEY,
    node_type TEXT NOT NULL,
    source_session_id TEXT,
    created_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_nodes_session ON memory_nodes(source_session_id);
CREATE INDEX IF NOT EXISTS idx_nodes_type ON memory_nodes(node_type);
"""

_SESSION_PATCHABLE_FIELDS = (
    "title", "status", "endedAt", "detectedLanguages", "privacyLevel",
    "consentState", "languageHints", "localOnlyUntilSync",
)


class SqliteVoiceMemoryRepository:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.db_path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.executescript(_SCHEMA)
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    # -- Capture sessions -------------------------------------------------

    def create_session(self, payload: dict) -> dict:
        session = build_session(payload)
        self._db.execute(
            "INSERT INTO capture_sessions (id, created_at, data) VALUES (?, ?, ?)",
            (session["id"], session["createdAt"], json.dumps(session)),
        )
        self._db.commit()
        return session

    def get_session(self, session_id: str) -> dict | None:
        row = self._db.execute(
            "SELECT data FROM capture_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return json.loads(row[0]) if row else None

    def update_session(self, session_id: str, payload: dict) -> dict:
        session = self.get_session(session_id)
        if session is None:
            raise KeyError(session_id)
        for key in _SESSION_PATCHABLE_FIELDS:
            if key in payload:
                session[key] = payload[key]
        session["updatedAt"] = now_iso()
        self._db.execute(
            "UPDATE capture_sessions SET data = ? WHERE id = ?",
            (json.dumps(session), session_id),
        )
        self._db.commit()
        return session

    # -- Transcript segments ----------------------------------------------

    def add_segment(self, session_id: str, payload: dict) -> dict:
        if self.get_session(session_id) is None:
            raise KeyError(session_id)
        segment = build_segment(session_id, payload)
        (next_seq,) = self._db.execute(
            "SELECT COALESCE(MAX(seq), -1) + 1 FROM transcript_segments WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        self._db.execute(
            "INSERT INTO transcript_segments (id, session_id, seq, data) VALUES (?, ?, ?, ?)",
            (segment["id"], session_id, next_seq, json.dumps(segment)),
        )
        self._db.commit()
        return segment

    def list_segments(self, session_id: str) -> list:
        if self.get_session(session_id) is None:
            raise KeyError(session_id)
        rows = self._db.execute(
            "SELECT data FROM transcript_segments WHERE session_id = ? ORDER BY seq",
            (session_id,),
        ).fetchall()
        return [json.loads(r[0]) for r in rows]

    # -- Memory nodes -------------------------------------------------------

    def add_memory_node(self, payload: dict) -> dict:
        node = build_node(payload)
        self._db.execute(
            "INSERT INTO memory_nodes (id, node_type, source_session_id, created_at, data)"
            " VALUES (?, ?, ?, ?, ?)",
            (node["id"], node["type"], node.get("sourceSessionId"),
             node["createdAt"], json.dumps(node)),
        )
        self._db.commit()
        return node

    def get_node(self, node_id: str) -> dict | None:
        row = self._db.execute(
            "SELECT data FROM memory_nodes WHERE id = ?", (node_id,)
        ).fetchone()
        return json.loads(row[0]) if row else None

    def list_recent_nodes(self, days: int = 7, limit: int = 20) -> list:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        rows = self._db.execute(
            "SELECT data FROM memory_nodes WHERE created_at >= ?"
            " ORDER BY created_at DESC LIMIT ?",
            (cutoff, limit),
        ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def list_action_items(self, status: str | None = None) -> list:
        rows = self._db.execute(
            "SELECT data FROM memory_nodes WHERE node_type = 'ACTION_ITEM'"
        ).fetchall()
        items = [json.loads(r[0]) for r in rows]
        if status is not None:
            items = [n for n in items if n.get("metadata", {}).get("status") == status]
        return items

    def list_nodes_for_session(self, session_id: str, node_type: str | None = None) -> list:
        if node_type is None:
            rows = self._db.execute(
                "SELECT data FROM memory_nodes WHERE source_session_id = ? ORDER BY created_at",
                (session_id,),
            ).fetchall()
        else:
            rows = self._db.execute(
                "SELECT data FROM memory_nodes WHERE source_session_id = ? AND node_type = ?"
                " ORDER BY created_at",
                (session_id, node_type),
            ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def search_memory(self, query: str, limit: int = 20) -> dict:
        needle = query.lower()
        rows = self._db.execute("SELECT data FROM memory_nodes").fetchall()
        results = []
        for row in rows:
            node = json.loads(row[0])
            if node_matches(node, needle):
                results.append({"node": node, "score": 1.0, "highlights": [node["body"]]})
        return {"query": query, "results": results[:limit]}
```

IMPORTANT: `list_recent_nodes` compares ISO strings; `created_at` and `cutoff` are both timezone-aware UTC isoformat strings from the same generator, so lexicographic order equals chronological order. Do not "fix" this with datetime parsing in SQL.

- [ ] **Step 4: Run tests to verify pass**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_sqlite.py -q`
Expected: 4 passed

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/voice_memory_sqlite.py tests/test_voice_memory_sqlite.py
git add engine/voice_memory_sqlite.py tests/test_voice_memory_sqlite.py
git commit -m "feat: add sqlite voice memory repository"
```

## Task 5: Contract-parity parametrization + env-var wiring

**Files:**
- Modify: `tests/test_voice_memory_contract_flow.py` (fixture only)
- Modify: `engine/server.py` (bootstrap repo selection)

- [ ] **Step 1: Parametrize the client fixture**

Replace the existing `client` fixture in `tests/test_voice_memory_contract_flow.py` with:

```python
@pytest.fixture(params=["memory", "sqlite"])
def client(request, tmp_path):
    """Fresh repos per test, parametrized over both persistence backends."""
    if request.param == "memory":
        server.voice_memory_repo = VoiceMemoryRepository()
    else:
        from engine.voice_memory_sqlite import SqliteVoiceMemoryRepository
        server.voice_memory_repo = SqliteVoiceMemoryRepository(tmp_path / "voice_memory.db")
    server.device_simulator_repo = DeviceSimulatorRepository()
    server.token_ledger = TokenLedger()
    yield TestClient(server.app)
    if request.param == "sqlite":
        server.voice_memory_repo.close()
    server.voice_memory_repo = VoiceMemoryRepository()
```

(Keep all imports/other fixtures as they are; note the fixture changes from `return` to `yield` for cleanup.)

- [ ] **Step 2: Run the full flow suite against both backends**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q`
Expected: every test now runs twice (memory + sqlite), all pass — 70 total (35 tests × 2). If any test fails only under sqlite, the two repos have diverged: fix the SQLite repo (never the test) unless the test hardcodes in-memory internals (e.g. reaching into `server.voice_memory_repo.sessions`) — adapt such tests to use the HTTP API or repo methods available on both.

KNOWN TRAP: any test that manipulates `server.device_simulator_repo.pairing_codes[...]` directly (the expiry test) is fine — devices stay in-memory. Tests reaching into `voice_memory_repo.sessions`/`memory_nodes` dicts directly must be rewritten to use repo methods.

- [ ] **Step 3: Wire env-var selection in the server bootstrap**

In `engine/server.py`, replace the plain instantiation at the singleton block (~line 97):

```python
def _create_voice_memory_repo():
    """VOXAGENT_VOICE_MEMORY_DB=<path> selects durable SQLite persistence;
    unset keeps the in-memory repository (tests, default dev)."""
    db_path = os.environ.get("VOXAGENT_VOICE_MEMORY_DB")
    if db_path:
        from .voice_memory_sqlite import SqliteVoiceMemoryRepository
        return SqliteVoiceMemoryRepository(db_path)
    return VoiceMemoryRepository()


voice_memory_repo = _create_voice_memory_repo()
```

(Ensure `import os` exists in server.py; add if missing.)

- [ ] **Step 4: Prove the env var works end-to-end**

```bash
cd /Volumes/AIMATE_WORK/Developer/ClaudeCode/01_active/voxAgent
VOXAGENT_VOICE_MEMORY_DB=/tmp/vox_vm_test.db .venv/bin/python -c "
import engine.server as server
from engine.voice_memory_sqlite import SqliteVoiceMemoryRepository
assert isinstance(server.voice_memory_repo, SqliteVoiceMemoryRepository), type(server.voice_memory_repo)
print('sqlite selected OK')
"
rm -f /tmp/vox_vm_test.db*
.venv/bin/python -c "
import engine.server as server
from engine.voice_memory import VoiceMemoryRepository
assert isinstance(server.voice_memory_repo, VoiceMemoryRepository)
print('default in-memory OK')
"
```

Expected: both print OK.

- [ ] **Step 5: Full engine regression + ruff + commit**

```bash
.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py tests/test_voice_memory_sqlite.py tests/test_engine_asr_adapter.py tests/test_mcp_voxagent_server.py tests/test_engine_cli.py -q
.venv/bin/ruff check engine/server.py tests/test_voice_memory_contract_flow.py
git add engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: run contract flow against both backends and add sqlite env selection"
```

Expected: all green (70 flow + 4 sqlite + 8 asr + 20 mcp + 15 cli = 117).

## Task 6: Contracts + TS gateway for process/summary

**Files:**
- Modify: `packages/contracts/src/capture.ts`
- Modify: `services/api-ts/src/routes/capture.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Write the failing tests**

Append to `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` (inside/alongside the existing route-test section; extend the existing mobile mock client):

In the mock client's `postJsonToPython`, add a branch:

```ts
    if (path === "/v1/capture/sessions/cap_123/process") {
      return {
        ...baseSession,
        status: "READY",
        detectedLanguages: ["zh", "ja", "en"]
      };
    }
```

(`baseSession` = the same session object the mock already returns for `/v1/capture/sessions/cap_123` — reuse/extract it rather than duplicating.) In `getJsonFromPython`, add:

```ts
    if (path === "/v1/capture/sessions/cap_123/summary") {
      return {
        sessionId: "cap_123",
        status: "READY",
        summaryNodes: [
          {
            id: "mem_sum",
            workspaceId: "ws_123",
            sourceSessionId: "cap_123",
            type: "SUMMARY",
            title: "Summary: cap_123",
            body: "Deterministic summary.",
            tags: ["auto-summary"],
            confidence: 0.9,
            createdAt: "2026-07-04T08:30:00+09:00",
            updatedAt: "2026-07-04T08:30:00+09:00"
          }
        ],
        actionItems: [],
        decisions: []
      };
    }
```

Then the tests:

```ts
test("POST /v1/capture/sessions/:id/process returns processed session", async () => {
  const app = await createApp(mobileMockClient);
  const response = await app.inject({
    method: "POST",
    url: "/v1/capture/sessions/cap_123/process",
    payload: {}
  });
  assert.equal(response.statusCode, 200);
  assert.equal(response.json().status, "READY");
  assert.deepEqual(response.json().detectedLanguages, ["zh", "ja", "en"]);
});

test("GET /v1/capture/sessions/:id/summary returns grouped nodes", async () => {
  const app = await createApp(mobileMockClient);
  const response = await app.inject("/v1/capture/sessions/cap_123/summary");
  assert.equal(response.statusCode, 200);
  const body = response.json();
  assert.equal(body.sessionId, "cap_123");
  assert.equal(body.summaryNodes.length, 1);
  assert.equal(body.summaryNodes[0].type, "SUMMARY");
  assert.deepEqual(body.actionItems, []);
});
```

(Match the file's actual mock-client variable name and helper structure — read it first.)

- [ ] **Step 2: Run tests to verify they fail**

Run: `npm --prefix services/api-ts test`
Expected: the two new tests FAIL (404 — routes not registered); all previously passing tests stay green.

- [ ] **Step 3: Add `captureSummarySchema` to contracts**

In `packages/contracts/src/capture.ts`, add at the bottom (imports: it needs `memoryNodeListSchema` — import from `./memory-node.js`):

```ts
import { memoryNodeListSchema } from "./memory-node.js";

export const captureSummarySchema = z.object({
  sessionId: z.string().min(1),
  status: captureStatusSchema,
  summaryNodes: memoryNodeListSchema,
  actionItems: memoryNodeListSchema,
  decisions: memoryNodeListSchema
});

export type CaptureSummary = z.infer<typeof captureSummarySchema>;
```

(Put the import at the top of the file with the zod import.) Then rebuild:

```bash
npm --prefix packages/contracts run build
```

- [ ] **Step 4: Add the gateway routes**

In `services/api-ts/src/routes/capture.ts`, import `captureSummarySchema` from `@voxlog/contracts` and add inside `registerCaptureRoutes`:

```ts
  app.post("/v1/capture/sessions/:id/process", async (request) => {
    const params = request.params as { id: string };
    const json = await client.postJsonToPython(
      `/v1/capture/sessions/${encodeURIComponent(params.id)}/process`,
      request.body ?? {}
    );
    return captureSessionSchema.parse(json);
  });

  app.get("/v1/capture/sessions/:id/summary", async (request) => {
    const params = request.params as { id: string };
    const json = await client.getJsonFromPython(
      `/v1/capture/sessions/${encodeURIComponent(params.id)}/summary`
    );
    return captureSummarySchema.parse(json);
  });
```

- [ ] **Step 5: Run tests to verify pass**

Run: `npm --prefix packages/contracts run check && npm --prefix services/api-ts run check && npm --prefix services/api-ts test`
Expected: typechecks clean; 37 tests pass (35 + 2 new).

- [ ] **Step 6: Commit**

```bash
git add packages/contracts/src/capture.ts services/api-ts/src/routes/capture.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: expose capture process and summary through the gateway"
```

## Task 7: Docs

**Files:**
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: Document the new capabilities**

Add two short sections to `docs/demos/mobile-killer-workflow.md` (match its existing tone/format — read it first):

1. **"Automatic processing (mock ASR)"** — after creating a session, `curl -X POST http://127.0.0.1:18900/v1/capture/sessions/<id>/process` transcribes it with the deterministic mock ASR adapter and generates a summary node; `curl http://127.0.0.1:18900/v1/capture/sessions/<id>/summary` returns summary/action-items/decisions. Mention `VOXAGENT_ASR_ADAPTER` (default `mock`; sherpa-onnx planned behind the same adapter seam).
2. **"Durable persistence"** — start the engine with `VOXAGENT_VOICE_MEMORY_DB=~/.voxlog/voice_memory.db vox-engine start` to persist sessions/segments/memory nodes across restarts (default remains in-memory).

- [ ] **Step 2: Verify commands + commit**

Spot-check the documented curl paths against `engine/server.py` route decorators, then:

```bash
git add docs/demos/mobile-killer-workflow.md
git commit -m "docs: document process/summary endpoints and sqlite persistence"
```

---

## Self-Review

**Spec coverage:**
- Master brief §13 Phase 1 (mock ASR behind adapter interface, deterministic zh/ja/en output, don't bind business logic to a concrete engine) → Tasks 2–3.
- Master brief §13 suggested `AsrAdapter` interface shape (name + transcribe(sessionId, audioPath, languageHints)) → Task 2 mirrors it in Python.
- CLAUDE_BUILD_INSTRUCTIONS §7 Capture API `POST .../process` + `GET .../summary` → Tasks 3 (engine) and 6 (gateway), completing the §7 endpoint list.
- Phase 2 roadmap "SQLite/Python store extensions" → Tasks 4–5 with parity guarantee.
- Out of scope by design (later Phase 2 slices): sherpa-onnx model adapter, local vector index, object storage, private-deployment config, enterprise workspace mode.

**Placeholder scan:** no TBDs; every code step carries full code; commands carry expected outputs.

**Type consistency:** `list_nodes_for_session(session_id, node_type=None)` used identically in Tasks 1, 3, 4; builders `build_session/build_segment/build_node` defined in Task 1, consumed in Task 4; `node_matches` defined Task 1, consumed Task 4; `captureSummarySchema` defined Task 6 Step 3, used Step 4; `get_asr_adapter` defined Task 2, used Task 3.

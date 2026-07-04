"""Contract flow tests for VOXAGENT mobile companion endpoints.

Covers Task 5 (capture sessions / memory nodes / token ledger). Endpoints are
pure in-memory (no lifespan dependency), so we use TestClient(app) WITHOUT
the `with` context manager — lifespan never runs, and each test gets fresh
repos via the fixture below.
"""

import pytest
from fastapi.testclient import TestClient

import engine.server as server
from engine.voice_memory import VoiceMemoryRepository


@pytest.fixture
def client():
    """Fresh in-memory repo per test + a TestClient that never runs lifespan."""
    server.voice_memory_repo = VoiceMemoryRepository()
    return TestClient(server.app)


# ---------------------------------------------------------------------------
# Gateway-contract guards — required camelCase keys per packages/contracts/src
# ---------------------------------------------------------------------------

REQUIRED_SESSION_KEYS = {
    "id", "workspaceId", "ownerUserId", "source", "mode", "startedAt",
    "endedAt", "languageHints", "privacyLevel", "consentState", "deviceIds",
    "localOnlyUntilSync", "status",
}

REQUIRED_SEGMENT_KEYS = {
    "id", "sessionId", "speakerId", "speakerLabel", "startMs", "endMs",
    "language", "textRaw", "textNormalized", "textTranslated",
    "translationTargetLanguage", "confidence", "model", "isUserMarked",
    "embeddingId",
}

REQUIRED_NODE_KEYS = {
    "id", "workspaceId", "sourceSessionId", "type", "title", "body", "tags",
    "confidence", "createdAt", "updatedAt",
}


SESSION_PAYLOAD = {
    "workspaceId": "ws_1",
    "ownerUserId": "user_1",
    "source": "MOBILE",
    "mode": "MEETING",
    "languageHints": ["en"],
    "privacyLevel": "PERSONAL",
    "consentState": "UNKNOWN",
    "deviceIds": [],
    "localOnlyUntilSync": False,
}


# ---------------------------------------------------------------------------
# 1. Capture session lifecycle
# ---------------------------------------------------------------------------

class TestCaptureSessions:
    def test_create_session(self, client):
        r = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD)
        assert r.status_code == 200
        body = r.json()
        assert body["id"].startswith("cap_")
        assert body["status"] == "RECORDING"
        assert REQUIRED_SESSION_KEYS <= body.keys()

    def test_get_session(self, client):
        created = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        r = client.get(f"/v1/capture/sessions/{created['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == created["id"]

    def test_patch_session_status(self, client):
        created = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        r = client.patch(f"/v1/capture/sessions/{created['id']}", json={"status": "READY"})
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "READY"
        assert body["updatedAt"]


# ---------------------------------------------------------------------------
# 2. Transcript segments
# ---------------------------------------------------------------------------

class TestTranscriptSegments:
    def test_add_and_list_segment(self, client):
        session = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        segment_payload = {
            "speakerId": "spk_1",
            "startMs": 0,
            "endMs": 2400,
            "textRaw": "hello world",
            "textNormalized": "Hello world.",
            "confidence": 0.92,
            "model": "mock-asr",
        }
        r = client.post(
            f"/v1/capture/sessions/{session['id']}/transcript-segments",
            json=segment_payload,
        )
        assert r.status_code == 200
        body = r.json()
        assert body["id"].startswith("seg_")
        assert REQUIRED_SEGMENT_KEYS <= body.keys()

        r2 = client.get(f"/v1/capture/sessions/{session['id']}/transcript-segments")
        assert r2.status_code == 200
        assert len(r2.json()) == 1


# ---------------------------------------------------------------------------
# 3. Memory nodes
# ---------------------------------------------------------------------------

class TestMemoryNodes:
    def test_add_and_get_node(self, client):
        session = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        node_payload = {
            "type": "DECISION",
            "title": "Ship the mobile companion",
            "body": "We decided to ship the mobile companion feature this quarter.",
            "tags": ["roadmap"],
            "confidence": 0.9,
            "workspaceId": "ws_1",
            "sourceSessionId": session["id"],
        }
        r = client.post("/v1/memory/nodes", json=node_payload)
        assert r.status_code == 200
        node = r.json()
        assert node["id"].startswith("mem_")
        assert REQUIRED_NODE_KEYS <= node.keys()

        r2 = client.get(f"/v1/memory/nodes/{node['id']}")
        assert r2.status_code == 200
        assert r2.json()["id"] == node["id"]

    def test_search_memory(self, client):
        node_payload = {
            "type": "DECISION",
            "title": "Ship the mobile companion",
            "body": "Decided to ship it.",
            "tags": ["roadmap"],
            "confidence": 0.9,
            "workspaceId": "ws_1",
            "sourceSessionId": None,
        }
        client.post("/v1/memory/nodes", json=node_payload)
        r = client.get("/v1/memory/search", params={"q": "mobile"})
        assert r.status_code == 200
        results = r.json()["results"]
        assert len(results) == 1
        assert results[0]["node"]["title"] == "Ship the mobile companion"

    def test_recent_nodes(self, client):
        node_payload = {
            "type": "DECISION",
            "title": "Recent node",
            "body": "body",
            "tags": [],
            "confidence": 0.5,
            "workspaceId": "ws_1",
            "sourceSessionId": None,
        }
        node = client.post("/v1/memory/nodes", json=node_payload).json()
        r = client.get("/v1/memory/recent")
        assert r.status_code == 200
        ids = [n["id"] for n in r.json()]
        assert node["id"] in ids

    def test_action_items(self, client):
        r = client.get("/v1/memory/action-items")
        assert r.status_code == 200
        assert r.json() == []

        action_payload = {
            "type": "ACTION_ITEM",
            "title": "Follow up with customer",
            "body": "body",
            "tags": [],
            "confidence": 0.8,
            "workspaceId": "ws_1",
            "sourceSessionId": None,
        }
        node = client.post("/v1/memory/nodes", json=action_payload).json()
        r2 = client.get("/v1/memory/action-items")
        ids = [n["id"] for n in r2.json()]
        assert node["id"] in ids


# ---------------------------------------------------------------------------
# 4. Token ledger
# ---------------------------------------------------------------------------

class TestTokens:
    def test_balance(self, client):
        r = client.get("/v1/tokens/balance")
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body["balance"], int)
        assert body["balance"] > 0
        assert body["currency"] == "TOKENS"

    def test_ledger(self, client):
        r = client.get("/v1/tokens/ledger")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ---------------------------------------------------------------------------
# 5. 404 checks
# ---------------------------------------------------------------------------

class TestNotFound:
    def test_get_unknown_session(self, client):
        assert client.get("/v1/capture/sessions/unknown").status_code == 404

    def test_patch_unknown_session(self, client):
        r = client.patch("/v1/capture/sessions/unknown", json={"status": "READY"})
        assert r.status_code == 404

    def test_get_segments_unknown_session(self, client):
        assert client.get("/v1/capture/sessions/unknown/transcript-segments").status_code == 404

    def test_add_segment_unknown_session(self, client):
        r = client.post(
            "/v1/capture/sessions/unknown/transcript-segments",
            json={
                "speakerId": "spk_1", "startMs": 0, "endMs": 100,
                "textRaw": "x", "textNormalized": "x",
                "confidence": 0.5, "model": "mock-asr",
            },
        )
        assert r.status_code == 404

    def test_get_unknown_node(self, client):
        assert client.get("/v1/memory/nodes/unknown").status_code == 404

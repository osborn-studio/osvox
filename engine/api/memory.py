"""Voice-memory, capture, query, token, and companion-device routes."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from ..agent_answerer import get_answerer
from ..app_context import AppContext
from ..asr import get_asr_adapter
from ..auth import Principal, require_principal
from ..voice_memory import now_iso


class AddMemoryRequest(BaseModel):
    agent_id: str
    content: str
    source: str = "user"


def create_router(context: AppContext) -> APIRouter:
    """Bind memory and companion routes to one isolated context."""

    router = APIRouter(tags=["memory"])
    repo = context.voice_memory_repo
    audit = context.voice_audit_log

    # Keep specific memory-node routes ahead of the legacy {agent_id} route;
    # Starlette resolves equal-method paths in registration order.
    @router.post("/v1/memory/nodes")
    async def create_memory_node(payload: dict):
        node = repo.add_memory_node(payload)
        audit.record(
            "memory.node.created",
            workspace_id=node.get("workspaceId"),
            target_id=node["id"],
            metadata={"type": node.get("type")},
        )
        return node

    @router.get("/v1/memory/nodes/{node_id}")
    async def get_memory_node(node_id: str):
        node = repo.get_node(node_id)
        if node is None:
            raise HTTPException(404, "memory node not found")
        return node

    @router.get("/v1/memory/search")
    async def search_memory(q: str = "", limit: int = 20):
        return repo.search_memory(q, limit=limit)

    @router.get("/v1/memory/recent")
    async def recent_memory(days: int = 7, limit: int = 20):
        return repo.list_recent_nodes(days=days, limit=limit)

    @router.get("/v1/memory/action-items")
    async def memory_action_items(status: str | None = None):
        return repo.list_action_items(status=status)

    @router.get("/v1/memory/{agent_id}")
    async def get_memory(agent_id: str):
        return [
            {
                "key": entry.key,
                "content": entry.content,
                "timestamp": entry.timestamp,
                "source": entry.source,
            }
            for entry in context.agent_memory.load(agent_id)
        ]

    @router.post("/v1/memory")
    async def add_memory(req: AddMemoryRequest):
        context.agent_memory.add(req.agent_id, req.content, source=req.source)
        return {"ok": True}

    @router.delete("/v1/memory/{agent_id}")
    async def clear_memory(agent_id: str):
        context.agent_memory.clear(agent_id)
        return {"ok": True}

    @router.get("/v1/memory")
    async def list_memory_agents():
        return context.agent_memory.list_agents_with_memory()

    @router.post("/v1/agents/query")
    async def agent_query(payload: dict):
        query = (payload.get("query") or "").strip()
        if not query:
            raise HTTPException(400, "query is required")
        node_ids = payload.get("nodeIds")
        if node_ids:
            nodes = [node for node_id in node_ids if (node := repo.get_node(node_id))]
        else:
            limit = payload.get("limit", 5)
            nodes = [
                result["node"]
                for result in repo.search_memory(query, limit=limit)["results"]
            ]
        try:
            answerer = get_answerer(
                payload.get("answerer") or context.model_policy.answerer
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        try:
            answer_text = answerer.answer(query, nodes)
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc
        audit.record(
            "agent.query",
            target_id=None,
            metadata={"query": query, "citations": len(nodes)},
        )
        return {
            "query": query,
            "answer": answer_text,
            "answerer": answerer.name,
            "citations": [
                {"id": node["id"], "title": node.get("title"), "type": node.get("type")}
                for node in nodes
            ],
            "contextNodeIds": [node["id"] for node in nodes],
        }

    @router.get("/v1/agents/context/recent")
    async def agent_recent_context(days: int = 7, limit: int = 20):
        nodes = repo.list_recent_nodes(days=days, limit=limit)
        return {
            "days": days,
            "count": len(nodes),
            "nodes": [
                {
                    "id": node["id"],
                    "title": node.get("title"),
                    "type": node.get("type"),
                    "createdAt": node.get("createdAt"),
                }
                for node in nodes
            ],
        }

    @router.post("/v1/capture/sessions")
    async def create_capture_session(
        payload: dict,
        principal: Principal = Depends(require_principal),
    ):
        trusted_payload = {
            **payload,
            "workspaceId": principal.org_id,
            "ownerUserId": principal.user_id,
            "edition": context.auth_service.edition.value.upper(),
        }
        session = repo.create_session(trusted_payload)
        audit.record(
            "capture.session.created",
            actor_id=session.get("ownerUserId"),
            workspace_id=session.get("workspaceId"),
            target_id=session["id"],
        )
        return session

    @router.get("/v1/capture/sessions")
    async def list_capture_sessions(limit: int = 50):
        return repo.list_sessions(limit=limit)

    @router.get("/v1/capture/sessions/{session_id}")
    async def get_capture_session(session_id: str):
        session = repo.get_session(session_id)
        if session is None:
            raise HTTPException(404, "capture session not found")
        return session

    @router.patch("/v1/capture/sessions/{session_id}")
    async def patch_capture_session(session_id: str, payload: dict):
        try:
            return repo.update_session(session_id, payload)
        except KeyError as exc:
            raise HTTPException(404, "capture session not found") from exc

    @router.post("/v1/capture/sessions/{session_id}/transcript-segments")
    async def add_transcript_segment(session_id: str, payload: dict):
        try:
            return repo.add_segment(session_id, payload)
        except KeyError as exc:
            raise HTTPException(404, "capture session not found") from exc

    @router.get("/v1/capture/sessions/{session_id}/transcript-segments")
    async def list_transcript_segments(session_id: str):
        try:
            return repo.list_segments(session_id)
        except KeyError as exc:
            raise HTTPException(404, "capture session not found") from exc

    @router.post("/v1/capture/sessions/{session_id}/audio")
    async def upload_capture_audio(
        session_id: str,
        file: UploadFile = File(...),
    ):
        if repo.get_session(session_id) is None:
            raise HTTPException(404, "capture session not found")
        audio_dir = _audio_dir()
        audio_dir.mkdir(parents=True, exist_ok=True)
        suffix = Path(file.filename or "").suffix or ".wav"
        destination = audio_dir / f"{session_id}{suffix}"
        data = await file.read()
        destination.write_bytes(data)
        repo.set_audio_path(session_id, str(destination))
        audit.record(
            "capture.audio.uploaded",
            target_id=session_id,
            metadata={"bytes": len(data)},
        )
        return {
            "sessionId": session_id,
            "audioPath": str(destination),
            "bytes": len(data),
        }

    @router.post("/v1/capture/sessions/{session_id}/process")
    async def process_capture_session(
        session_id: str,
        payload: dict | None = None,
    ):
        session = repo.get_session(session_id)
        if not session:
            raise HTTPException(404, "capture session not found")

        body = payload or {}
        if not repo.list_segments(session_id):
            adapter = get_asr_adapter(
                body.get("asrAdapter") or context.model_policy.asr_adapter
            )
            audio_path = body.get("audioPath") or repo.get_audio_path(session_id)
            for segment_payload in adapter.transcribe(
                session_id=session_id,
                audio_path=audio_path,
                language_hints=session.get("languageHints", []),
            ):
                repo.add_segment(session_id, segment_payload)

        segments = repo.list_segments(session_id)
        detected = sorted(
            {segment["language"] for segment in segments if segment.get("language")}
        )
        if not repo.list_nodes_for_session(session_id, node_type="SUMMARY"):
            lines = [
                segment.get("textNormalized") or segment.get("textRaw") or ""
                for segment in segments
            ]
            repo.add_memory_node({
                "workspaceId": session.get("workspaceId"),
                "ownerUserId": session.get("ownerUserId"),
                "sourceSessionId": session_id,
                "type": "SUMMARY",
                "title": f"Summary: {session.get('title') or session_id}",
                "body": " ".join(line for line in lines if line)[:2000],
                "tags": ["auto-summary"],
                "confidence": 0.9,
            })
        return repo.update_session(session_id, {
            "status": "READY",
            "detectedLanguages": detected,
            "endedAt": session.get("endedAt") or now_iso(),
        })

    @router.get("/v1/capture/sessions/{session_id}/summary")
    async def get_capture_session_summary(session_id: str):
        session = repo.get_session(session_id)
        if not session:
            raise HTTPException(404, "capture session not found")
        return {
            "sessionId": session_id,
            "status": session["status"],
            "summaryNodes": repo.list_nodes_for_session(session_id, node_type="SUMMARY"),
            "actionItems": repo.list_nodes_for_session(session_id, node_type="ACTION_ITEM"),
            "decisions": repo.list_nodes_for_session(session_id, node_type="DECISION"),
        }

    @router.get("/v1/tokens/balance")
    async def get_token_balance():
        return context.token_ledger.get_balance()

    @router.get("/v1/tokens/ledger")
    async def get_token_ledger():
        return context.token_ledger.list_ledger()

    @router.post("/v1/devices/pairing-codes")
    async def create_device_pairing_code():
        return context.device_simulator_repo.create_pairing_code()

    @router.post("/v1/devices/pair")
    async def pair_device(payload: dict):
        try:
            device = context.device_simulator_repo.pair(
                payload.get("code"),
                payload.get("ownerUserId"),
                payload.get("workspaceId"),
            )
        except (KeyError, ValueError) as exc:
            raise HTTPException(
                404, "pairing code invalid, expired, or already claimed"
            ) from exc
        audit.record(
            "device.paired",
            actor_id=device.get("ownerUserId"),
            workspace_id=device.get("workspaceId"),
            target_id=device["id"],
        )
        return device

    @router.get("/v1/devices")
    async def list_devices():
        return context.device_simulator_repo.list_devices()

    @router.get("/v1/devices/{device_id}")
    async def get_device(device_id: str):
        device = context.device_simulator_repo.get_device(device_id)
        if device is None:
            raise HTTPException(404, "device not found")
        return device

    @router.post("/v1/devices/{device_id}/events")
    async def add_device_event(device_id: str, payload: dict):
        try:
            event = context.device_simulator_repo.add_event(device_id, payload)
        except KeyError as exc:
            raise HTTPException(404, "device not found") from exc
        if event.get("type") == "RECORD_BUTTON_PRESSED":
            device = context.device_simulator_repo.get_device(device_id)
            session = repo.create_session({
                "workspaceId": device["workspaceId"],
                "ownerUserId": device["ownerUserId"],
                "source": "HARDWARE",
                "mode": "MEETING",
                "languageHints": [],
                "privacyLevel": "PERSONAL",
                "consentState": "UNKNOWN",
                "deviceIds": [device_id],
                "localOnlyUntilSync": False,
            })
            event["sessionId"] = session["id"]
        return event

    @router.post("/v1/devices/{device_id}/tools")
    async def invoke_device_tool(device_id: str, payload: dict):
        try:
            return context.device_simulator_repo.invoke_tool(device_id, payload)
        except KeyError as exc:
            raise HTTPException(404, "device not found") from exc

    return router


def _audio_dir() -> Path:
    from runtime.data_paths import resolve_vox_agent_data_dir

    return Path(
        os.environ.get(
            "VOXAGENT_AUDIO_DIR", str(resolve_vox_agent_data_dir() / "audio")
        )
    )

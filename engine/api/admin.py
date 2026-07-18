"""Administrative policy and audit routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from ..app_context import AppContext
from ..model_policy import available_answerers, available_asr_adapters

router = APIRouter(prefix="/v1/admin", tags=["admin"])

_RETENTION_DAY_FIELDS = {
    "audioRetentionDays": "audio_retention_days",
    "transcriptRetentionDays": "transcript_retention_days",
    "memoryRetentionDays": "memory_retention_days",
}


def _context(request: Request) -> AppContext:
    context = getattr(request.app.state, "context", None)
    if not isinstance(context, AppContext):
        raise RuntimeError("Vox Agents AppContext is not configured")
    return context


@router.get("/audit-events")
async def list_audit_events(request: Request, limit: int = 50):
    return _context(request).voice_audit_log.list_events(limit=limit)


@router.get("/model-policy")
async def get_model_policy(request: Request):
    return _context(request).model_policy.effective()


@router.patch("/model-policy")
async def patch_model_policy(request: Request, payload: dict):
    """Set or clear runtime model-routing overrides."""
    policy = _context(request).model_policy
    if "answerer" in payload:
        value = payload["answerer"]
        if value is not None and value not in available_answerers():
            raise HTTPException(400, f"unknown answerer: {value!r}")
        policy.answerer = value
    if "asrAdapter" in payload:
        value = payload["asrAdapter"]
        if value is not None and value not in available_asr_adapters():
            raise HTTPException(400, f"unknown asrAdapter: {value!r}")
        policy.asr_adapter = value
    return policy.effective()


@router.get("/retention-policy")
async def get_retention_policy(request: Request):
    return _context(request).retention_policy.effective()


@router.patch("/retention-policy")
async def patch_retention_policy(request: Request, payload: dict):
    """Set or clear validated runtime data-retention overrides."""
    policy = _context(request).retention_policy
    for key, attr in _RETENTION_DAY_FIELDS.items():
        if key not in payload:
            continue
        value = payload[key]
        if value is None:
            setattr(policy, attr, None)
            continue
        # bool is a subclass of int; accepting True would silently mean one day.
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise HTTPException(400, f"{key} must be a positive integer or null, got {value!r}")
        setattr(policy, attr, value)
    if "autoDeleteEnabled" in payload:
        value = payload["autoDeleteEnabled"]
        if value is not None and not isinstance(value, bool):
            raise HTTPException(400, f"autoDeleteEnabled must be a boolean or null, got {value!r}")
        policy.auto_delete_enabled = value
    return policy.effective()

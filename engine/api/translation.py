"""HTTP transport for cited realtime translation events."""

from __future__ import annotations

from typing import Annotated, Callable

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..app_context import AppContext
from ..auth import Principal, require_principal
from ..translation import (
    TranslationError,
    TranslationIdempotencyConflict,
)

LanguageCode = Annotated[
    str,
    Field(min_length=2, max_length=35, pattern=r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$"),
]
Confidence = Annotated[float, Field(ge=0, le=1, strict=True)]
NonnegativeInt = Annotated[int, Field(ge=0, strict=True)]
PositiveInt = Annotated[int, Field(gt=0, strict=True)]


def _to_camel(value: str) -> str:
    head, *tail = value.split("_")
    return head + "".join(part.capitalize() for part in tail)


class ContractModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class TranslationSourceSegment(ContractModel):
    stream_id: Annotated[str, Field(min_length=1, max_length=128)]
    segment_id: Annotated[str, Field(min_length=1, max_length=128)]
    revision: PositiveInt
    text: Annotated[str, Field(min_length=1, max_length=32_000)]
    language_confidence: Confidence
    audio_start_ms: NonnegativeInt
    audio_end_ms: NonnegativeInt

    @field_validator("language_confidence", mode="before")
    @classmethod
    def reject_boolean_confidence(cls, value):
        if isinstance(value, bool):
            raise ValueError("languageConfidence cannot be boolean")
        return value

    @model_validator(mode="after")
    def validate_audio_range(self):
        if self.audio_end_ms < self.audio_start_ms:
            raise ValueError("audioEndMs must be >= audioStartMs")
        return self


class TranslationGlossaryEntry(ContractModel):
    source_text: Annotated[str, Field(min_length=1, max_length=256)]
    target_text: Annotated[str, Field(min_length=1, max_length=256)]


class TranslationRequest(ContractModel):
    source_language: LanguageCode
    target_language: LanguageCode
    segments: Annotated[list[TranslationSourceSegment], Field(min_length=1, max_length=8)]
    glossary: Annotated[list[TranslationGlossaryEntry], Field(max_length=128)] = Field(
        default_factory=list
    )
    allow_remote: bool = False
    idempotency_key: Annotated[str, Field(min_length=1, max_length=160)]

    @field_validator("allow_remote", mode="before")
    @classmethod
    def reject_non_boolean_consent(cls, value):
        if not isinstance(value, bool):
            raise ValueError("allowRemote must be a boolean")
        return value

    @model_validator(mode="after")
    def validate_combined_text(self):
        if sum(len(segment.text) for segment in self.segments) > 32_000:
            raise ValueError("combined source text must not exceed 32000 characters")
        return self


def create_router(context: AppContext) -> APIRouter:
    router = APIRouter(prefix="/v1/translations", tags=["translation"])

    @router.post("")
    async def translate(
        payload: TranslationRequest,
        principal: Principal = Depends(require_principal),
    ):
        event = _call(
            lambda: context.translation_pipeline.translate(
                source_language=payload.source_language,
                target_language=payload.target_language,
                segments=[segment.model_dump(by_alias=True) for segment in payload.segments],
                glossary=[entry.model_dump(by_alias=True) for entry in payload.glossary],
                allow_remote=payload.allow_remote,
                idempotency_key=payload.idempotency_key,
            )
        )
        event_payload = event["payload"]
        metadata = {
            "source_language": payload.source_language,
            "target_language": payload.target_language,
            "source_segment_ids": [segment.segment_id for segment in payload.segments],
            "source_stream_ids": sorted({segment.stream_id for segment in payload.segments}),
            "allow_remote": payload.allow_remote,
            "event_type": event["type"],
        }
        if event["type"] == "translation.final":
            metadata.update(
                {
                    "provider": event_payload["provider"],
                    "model": event_payload["model"],
                    "confidence": event_payload["confidence"],
                }
            )
            action = "translation.completed"
        else:
            metadata.update(
                {
                    "failure_code": event_payload["code"],
                    "retriable": event_payload["retriable"],
                }
            )
            action = "translation.failed"
        context.voice_audit_log.record(
            action,
            actor_id=principal.user_id,
            workspace_id=principal.org_id,
            target_id=event["translationId"],
            metadata=metadata,
        )
        return event

    return router


def _call(operation: Callable[[], dict]) -> dict:
    try:
        return operation()
    except TranslationIdempotencyConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except TranslationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

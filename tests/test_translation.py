"""Realtime translation pipeline contract and privacy tests."""

from __future__ import annotations

import pytest

from engine.translation import (
    TranslationIdempotencyConflict,
    TranslationPipeline,
    TranslationProviderError,
    TranslationResult,
)


def source_segment(text: str = "明日の会議は十時です") -> dict:
    return {
        "streamId": "speech_123",
        "segmentId": "segment-1",
        "revision": 2,
        "text": text,
        "languageConfidence": 0.98,
        "audioStartMs": 1_200,
        "audioEndMs": 2_400,
    }


class FakeTranslator:
    name = "fake-local"
    model = "fake-v1"
    is_remote = False

    def __init__(self, text: str = "Tomorrow's meeting is at ten.") -> None:
        self.text = text
        self.calls: list[dict] = []

    def translate(
        self,
        *,
        source_text: str,
        source_language: str,
        target_language: str,
        glossary: list[dict],
    ) -> TranslationResult:
        self.calls.append(
            {
                "sourceText": source_text,
                "sourceLanguage": source_language,
                "targetLanguage": target_language,
                "glossary": glossary,
            }
        )
        return TranslationResult(text=self.text, confidence=0.94)


def translate(pipeline: TranslationPipeline, **overrides) -> dict:
    payload = {
        "source_language": "ja",
        "target_language": "en",
        "segments": [source_segment()],
        "glossary": [{"sourceText": "会議", "targetText": "meeting"}],
        "allow_remote": False,
        "idempotency_key": "translation-request-1",
    }
    payload.update(overrides)
    return pipeline.translate(**payload)


def test_local_translation_returns_confidence_glossary_hits_and_source_citations():
    adapter = FakeTranslator()
    pipeline = TranslationPipeline(adapter, clock_ms=lambda: 83.7)

    event = translate(pipeline)

    assert event["schema"] == "voxagent.translation.event"
    assert event["schemaVersion"] == 1
    assert event["type"] == "translation.final"
    assert event["latencyMs"] == 0
    assert event["payload"] == {
        "sourceLanguage": "ja",
        "targetLanguage": "en",
        "text": "Tomorrow's meeting is at ten.",
        "confidence": 0.94,
        "provider": "fake-local",
        "model": "fake-v1",
        "sourceSegments": [
            {
                "streamId": "speech_123",
                "segmentId": "segment-1",
                "revision": 2,
                "audioStartMs": 1_200,
                "audioEndMs": 2_400,
            }
        ],
        "glossaryHits": [{"sourceText": "会議", "targetText": "meeting"}],
    }
    assert adapter.calls[0]["sourceText"] == "明日の会議は十時です"


def test_remote_translation_requires_explicit_per_request_consent():
    adapter = FakeTranslator()
    adapter.name = "remote-provider"
    adapter.is_remote = True
    pipeline = TranslationPipeline(adapter)

    event = translate(pipeline)

    assert event["type"] == "translation.failed"
    assert event["payload"]["code"] == "REMOTE_DISABLED"
    assert event["payload"]["retriable"] is False
    assert "text" not in event["payload"]
    assert "sourceText" not in event["payload"]
    assert adapter.calls == []


def test_provider_failures_are_structured_and_do_not_echo_source_text():
    class OfflineTranslator(FakeTranslator):
        def translate(self, **_kwargs) -> TranslationResult:
            raise TranslationProviderError(
                "PROVIDER_UNAVAILABLE",
                "Translation provider is not configured.",
                retriable=True,
            )

    pipeline = TranslationPipeline(OfflineTranslator())

    event = translate(pipeline)

    assert event["type"] == "translation.failed"
    assert event["payload"]["code"] == "PROVIDER_UNAVAILABLE"
    assert event["payload"]["message"] == "Translation provider is not configured."
    assert event["payload"]["retriable"] is True
    assert "明日の会議" not in repr(event)


def test_same_language_translation_is_a_local_identity_operation():
    adapter = FakeTranslator()
    adapter.is_remote = True
    pipeline = TranslationPipeline(adapter)

    event = translate(
        pipeline,
        source_language="en",
        target_language="en",
        segments=[source_segment("Keep this local.")],
        glossary=[],
    )

    assert event["type"] == "translation.final"
    assert event["payload"]["text"] == "Keep this local."
    assert event["payload"]["provider"] == "identity"
    assert event["payload"]["confidence"] == 0.98
    assert adapter.calls == []


def test_idempotency_replays_the_same_event_and_rejects_key_reuse():
    adapter = FakeTranslator()
    pipeline = TranslationPipeline(adapter)

    first = translate(pipeline)
    replayed = translate(pipeline)

    assert replayed == first
    assert len(adapter.calls) == 1
    with pytest.raises(TranslationIdempotencyConflict):
        translate(
            pipeline,
            segments=[source_segment("別の内容")],
        )


def test_glossary_hit_must_be_present_in_provider_output():
    pipeline = TranslationPipeline(FakeTranslator(text="Tomorrow at ten."))

    event = translate(pipeline)

    assert event["type"] == "translation.failed"
    assert event["payload"]["code"] == "INVALID_RESPONSE"
    assert event["payload"]["retriable"] is True

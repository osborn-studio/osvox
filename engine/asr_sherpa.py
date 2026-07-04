"""Sherpa-ONNX ASR adapter (SenseVoice) — the first real local ASR path.

Design (master brief §13 Phase 2): business logic stays behind the
AsrAdapter seam. This module is imported lazily by engine.asr's factory so
the sherpa_onnx package is only required when the adapter is actually used.

API-COMPAT: sherpa-onnx 1.13.x exposes the decoded transcript via
``OfflineStream.result`` (populated in-place by
``OfflineRecognizer.decode_stream``); there is no ``get_result``/
``get_result_all`` method. ``result.text`` holds the transcript and
``result.lang`` a ``<|xx|>``-wrapped language tag.

Model setup:
    .venv/bin/pip install sherpa-onnx          # or: pip install '.[asr]'
    .venv/bin/python scripts/fetch_sherpa_model.py
Model dir override: VOXAGENT_SHERPA_MODEL_DIR.
"""

from __future__ import annotations

import array
import os
import wave
from pathlib import Path

DEFAULT_MODEL_DIR = (
    Path.home() / ".voxlog" / "models" / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
)

_INSTALL_HINT = (
    "sherpa-onnx model not found at {model_dir}. Install the package with "
    "`.venv/bin/pip install sherpa-onnx` and download the SenseVoice model with "
    "`.venv/bin/python scripts/fetch_sherpa_model.py` (or set VOXAGENT_SHERPA_MODEL_DIR)."
)


def _read_wav(audio_path: str) -> tuple[list[float], int, int]:
    """Return (mono float32 samples in [-1,1], sample_rate, duration_ms)."""
    with wave.open(audio_path, "rb") as w:
        rate = w.getframerate()
        channels = w.getnchannels()
        width = w.getsampwidth()
        frames = w.readframes(w.getnframes())
    if width != 2:
        raise RuntimeError(f"only 16-bit PCM wav supported, got sample width {width}")
    pcm = array.array("h")
    pcm.frombytes(frames)
    if channels > 1:
        pcm = pcm[::channels]  # take first channel
    samples = [s / 32768.0 for s in pcm]
    duration_ms = int(len(samples) / rate * 1000) if rate else 0
    return samples, rate, duration_ms


class SherpaOnnxAsrAdapter:
    """Offline SenseVoice recognition; one transcript segment per file (v1)."""

    name = "sherpa"

    def __init__(self) -> None:
        self._recognizer = None

    def _model_dir(self) -> Path:
        return Path(os.environ.get("VOXAGENT_SHERPA_MODEL_DIR", str(DEFAULT_MODEL_DIR)))

    def _load(self):
        if self._recognizer is not None:
            return self._recognizer
        model_dir = self._model_dir()
        model_file = model_dir / "model.int8.onnx"
        tokens_file = model_dir / "tokens.txt"
        if not (model_file.exists() and tokens_file.exists()):
            raise RuntimeError(_INSTALL_HINT.format(model_dir=model_dir))
        try:
            import sherpa_onnx
        except ImportError as exc:
            raise RuntimeError(
                "sherpa_onnx package not installed — run `.venv/bin/pip install sherpa-onnx`"
            ) from exc
        self._recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=str(model_file),
            tokens=str(tokens_file),
            use_itn=True,
        )
        return self._recognizer

    def transcribe(
        self,
        session_id: str,
        audio_path: str | None,
        language_hints: list[str],
    ) -> list[dict]:
        if not audio_path:
            raise ValueError("sherpa adapter requires an audioPath in the process request body")
        recognizer = self._load()
        if not Path(audio_path).exists():
            raise RuntimeError(f"audio file not found: {audio_path}")
        samples, rate, duration_ms = _read_wav(audio_path)
        stream = recognizer.create_stream()
        stream.accept_waveform(rate, samples)
        recognizer.decode_stream(stream)
        result = stream.result
        text = (getattr(result, "text", "") or "").strip()
        language = (getattr(result, "lang", "") or "").strip("<|>") or None
        return [
            {
                "speakerId": "speaker_1",
                "speakerLabel": None,
                "startMs": 0,
                "endMs": duration_ms,
                "language": language,
                "textRaw": text,
                "textNormalized": text,
                "textTranslated": None,
                "translationTargetLanguage": None,
                "confidence": 1.0,
                "model": "sherpa-onnx-sense-voice",
                "isUserMarked": False,
                "embeddingId": None,
            }
        ]

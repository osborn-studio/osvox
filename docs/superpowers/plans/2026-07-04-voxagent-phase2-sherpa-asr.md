# VOXAGENT Phase 2 Slice 2: Sherpa-ONNX Real ASR Adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A real local ASR path — `SherpaOnnxAsrAdapter` (SenseVoice model) behind the existing `AsrAdapter` seam, selectable per-request or via env, with a model-fetch script, a `capture process` CLI command, and tests that pass with or without the model present.

**Architecture:** The adapter lazily imports `sherpa_onnx` and lazily loads the model from `VOXAGENT_SHERPA_MODEL_DIR` (default `~/.voxlog/models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17`), raising a clear RuntimeError with install/download instructions when either is missing. The registry in `engine/asr.py` maps names to factories so importing `engine.asr` never imports sherpa. Unit tests fake the `sherpa_onnx` module via `sys.modules` monkeypatching; a real-model integration test auto-skips when the model dir is absent.

**Tech Stack:** Python 3.14, sherpa-onnx 1.13.x (already installed in `.venv`; also added as an optional dependency group), stdlib `wave` for duration, pytest.

**Environment facts (verified):**
- `.venv/bin/python -c "import sherpa_onnx"` works (1.13.3 installed).
- Real test audio exists at `/Volumes/AIMATE_WORK/Developer/ClaudeCode/01_active/voxlog/sensevoice-server/test_audio.wav` (do NOT copy it into this repo; reference it only from the optional integration test via env var).
- The model bundle may already be downloading to `~/.voxlog/models/` — check before re-downloading.

**Binding conventions** (same as slice 1): camelCase payloads; adapter returns segment payloads WITHOUT `id`/`sessionId`; ruff clean on touched files; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A`; do not touch `packages/contracts` or `services/api-ts` (a parallel session owns those files right now).

---

## File Structure

Create:
- `engine/asr_sherpa.py` — the adapter (lazy import, lazy model load, wav decoding, segment payload construction).
- `scripts/fetch_sherpa_model.py` — idempotent model downloader/extractor.
- `tests/test_engine_asr_sherpa.py` — fake-module unit tests + skip-if-no-model integration test.

Modify:
- `engine/asr.py` — factory-based registry so "sherpa" is available without eager import.
- `engine/cli.py` — `capture process <session_id> [--audio PATH] [--asr NAME]` subcommand.
- `tests/test_engine_cli.py` — CLI test for the new subcommand.
- `pyproject.toml` — `[project.optional-dependencies] asr = ["sherpa-onnx>=1.12"]`.
- `docs/demos/mobile-killer-workflow.md` — "Real ASR (sherpa-onnx)" section.

---

## Task 1: Factory-based adapter registry

**Files:**
- Modify: `engine/asr.py`
- Test: `tests/test_engine_asr_adapter.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_engine_asr_adapter.py`:

```python
class TestSherpaRegistration:
    def test_sherpa_is_registered(self):
        from engine.asr import _ADAPTER_FACTORIES
        assert "sherpa" in _ADAPTER_FACTORIES

    def test_importing_asr_does_not_import_sherpa_module(self):
        import importlib
        import sys
        saved = {k: v for k, v in sys.modules.items() if k.startswith("engine.asr")}
        for k in saved:
            del sys.modules[k]
        try:
            importlib.import_module("engine.asr")
            assert "engine.asr_sherpa" not in sys.modules
        finally:
            sys.modules.update(saved)

    def test_get_sherpa_adapter_returns_named_adapter(self):
        from engine.asr import get_asr_adapter
        adapter = get_asr_adapter("sherpa")
        assert adapter.name == "sherpa"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_adapter.py -q`
Expected: 3 new FAIL (`_ADAPTER_FACTORIES` missing / `engine.asr_sherpa` missing), 8 existing pass.

- [ ] **Step 3: Convert the registry to factories**

In `engine/asr.py`, replace the `_ADAPTERS` dict and `get_asr_adapter` with:

```python
def _make_mock() -> "AsrAdapter":
    return MockAsrAdapter()


def _make_sherpa() -> "AsrAdapter":
    from .asr_sherpa import SherpaOnnxAsrAdapter

    return SherpaOnnxAsrAdapter()


_ADAPTER_FACTORIES = {
    "mock": _make_mock,
    "sherpa": _make_sherpa,
}


def get_asr_adapter(name: str | None = None) -> AsrAdapter:
    resolved = name or os.environ.get("VOXAGENT_ASR_ADAPTER", "mock")
    try:
        return _ADAPTER_FACTORIES[resolved]()
    except KeyError:
        raise ValueError(
            f"unknown ASR adapter: {resolved!r} (available: {sorted(_ADAPTER_FACTORIES)})"
        ) from None
```

(Keep `AsrAdapter`, `MockAsrAdapter` unchanged. `engine/asr_sherpa.py` does not exist yet — that is fine because the import is inside `_make_sherpa`; the `test_get_sherpa_adapter_returns_named_adapter` test will still fail until Task 2. That is expected: run only the first two new tests here.)

- [ ] **Step 4: Run the two registry tests**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_adapter.py -q -k "registered or does_not_import"`
Expected: 2 passed. (`test_get_sherpa_adapter_returns_named_adapter` stays red until Task 2 — do NOT commit yet; Task 1 and Task 2 land as one commit at the end of Task 2.)

## Task 2: Sherpa adapter

**Files:**
- Create: `engine/asr_sherpa.py`
- Test: `tests/test_engine_asr_sherpa.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_engine_asr_sherpa.py`:

```python
"""Tests for engine.asr_sherpa — real ASR adapter.

Unit tests fake the sherpa_onnx module so they run without the package/model.
The integration test at the bottom runs only when a real model dir exists.
"""

import os
import sys
import types
import wave
from pathlib import Path

import pytest

from engine.asr_sherpa import SherpaOnnxAsrAdapter, DEFAULT_MODEL_DIR


def _write_wav(path: Path, seconds: float = 1.0, rate: int = 16000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))


class _FakeStream:
    def __init__(self):
        self.result = types.SimpleNamespace(text="你好 world", lang="zh", timestamps=[])

    def accept_waveform(self, sample_rate, samples):
        self.accepted = (sample_rate, len(samples))


class _FakeRecognizer:
    @classmethod
    def from_sense_voice(cls, **kwargs):
        inst = cls()
        inst.kwargs = kwargs
        return inst

    def create_stream(self):
        return _FakeStream()

    def decode_stream(self, stream):
        pass

    def get_result_all(self, stream):
        return stream.result


@pytest.fixture
def fake_sherpa(monkeypatch, tmp_path):
    fake = types.ModuleType("sherpa_onnx")
    fake.OfflineRecognizer = _FakeRecognizer
    monkeypatch.setitem(sys.modules, "sherpa_onnx", fake)
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "model.int8.onnx").touch()
    (model_dir / "tokens.txt").touch()
    monkeypatch.setenv("VOXAGENT_SHERPA_MODEL_DIR", str(model_dir))
    return fake


class TestSherpaAdapter:
    def test_name(self):
        assert SherpaOnnxAsrAdapter().name == "sherpa"

    def test_missing_model_dir_raises_helpful_error(self, monkeypatch, tmp_path):
        monkeypatch.setenv("VOXAGENT_SHERPA_MODEL_DIR", str(tmp_path / "nope"))
        adapter = SherpaOnnxAsrAdapter()
        with pytest.raises(RuntimeError, match="fetch_sherpa_model"):
            adapter.transcribe(session_id="cap_x", audio_path="/tmp/a.wav", language_hints=[])

    def test_missing_audio_path_raises(self, fake_sherpa):
        adapter = SherpaOnnxAsrAdapter()
        with pytest.raises(ValueError, match="audioPath"):
            adapter.transcribe(session_id="cap_x", audio_path=None, language_hints=[])

    def test_missing_audio_file_raises(self, fake_sherpa, tmp_path):
        adapter = SherpaOnnxAsrAdapter()
        with pytest.raises(RuntimeError, match="audio file not found"):
            adapter.transcribe(session_id="cap_x", audio_path=str(tmp_path / "missing.wav"), language_hints=[])

    def test_transcribe_returns_contract_payload(self, fake_sherpa, tmp_path):
        wav = tmp_path / "a.wav"
        _write_wav(wav, seconds=2.0)
        adapter = SherpaOnnxAsrAdapter()
        segments = adapter.transcribe(session_id="cap_x", audio_path=str(wav), language_hints=["zh"])
        assert len(segments) == 1
        seg = segments[0]
        assert seg["textRaw"] == "你好 world"
        assert seg["textNormalized"] == "你好 world"
        assert seg["language"] == "zh"
        assert seg["model"].startswith("sherpa-onnx")
        assert seg["startMs"] == 0
        assert seg["endMs"] == 2000
        assert seg["speakerId"] == "speaker_1"
        assert 0 <= seg["confidence"] <= 1
        assert "id" not in seg and "sessionId" not in seg

    def test_model_loaded_once(self, fake_sherpa, tmp_path):
        wav = tmp_path / "a.wav"
        _write_wav(wav)
        adapter = SherpaOnnxAsrAdapter()
        adapter.transcribe(session_id="cap_x", audio_path=str(wav), language_hints=[])
        first = adapter._recognizer
        adapter.transcribe(session_id="cap_x", audio_path=str(wav), language_hints=[])
        assert adapter._recognizer is first


_REAL_MODEL = Path(os.environ.get("VOXAGENT_SHERPA_MODEL_DIR", str(DEFAULT_MODEL_DIR)))
_REAL_AUDIO = os.environ.get("VOXAGENT_SHERPA_TEST_WAV", "")


@pytest.mark.skipif(
    not (_REAL_MODEL.exists() and _REAL_AUDIO and Path(_REAL_AUDIO).exists()),
    reason="real sherpa model or test wav not available",
)
class TestSherpaRealModel:
    def test_real_transcription_produces_text(self):
        adapter = SherpaOnnxAsrAdapter()
        segments = adapter.transcribe(session_id="cap_real", audio_path=_REAL_AUDIO, language_hints=[])
        assert segments and segments[0]["textRaw"].strip()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_sherpa.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'engine.asr_sherpa'`

- [ ] **Step 3: Implement `engine/asr_sherpa.py`**

```python
"""Sherpa-ONNX ASR adapter (SenseVoice) — the first real local ASR path.

Design (master brief §13 Phase 2): business logic stays behind the
AsrAdapter seam. This module is imported lazily by engine.asr's factory so
the sherpa_onnx package is only required when the adapter is actually used.

Model setup:
    .venv/bin/pip install sherpa-onnx          # or: pip install '.[asr]'
    .venv/bin/python scripts/fetch_sherpa_model.py
Model dir override: VOXAGENT_SHERPA_MODEL_DIR.
"""

from __future__ import annotations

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
    import array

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
        result = recognizer.get_result_all(stream)
        text = (result.text or "").strip()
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
```

API-COMPAT NOTE: sherpa-onnx's result API differs across versions. Before finalizing, check the installed version's surface with `.venv/bin/python -c "import sherpa_onnx, inspect; print([m for m in dir(sherpa_onnx.OfflineRecognizer) if not m.startswith('_')])"`. If `get_result_all` does not exist (some versions expose `stream.result.text` after `decode_stream`, or `recognizer.get_result(stream)` returning a str), adapt `_load`/`transcribe` AND the fake in the test file to the REAL installed API — the fake must mirror the real surface, that is the point of it. Same for `from_sense_voice` argument names (`model`, `tokens`, `use_itn` — verify against `inspect.signature`). Record what you found in the commit message body.

- [ ] **Step 4: Run tests**

Run: `.venv/bin/python -m pytest tests/test_engine_asr_sherpa.py tests/test_engine_asr_adapter.py -q`
Expected: all unit tests pass; `TestSherpaRealModel` SKIPPED unless a real model dir + `VOXAGENT_SHERPA_TEST_WAV` are present.

- [ ] **Step 5: Ruff + commit (Tasks 1+2 together)**

```bash
.venv/bin/ruff check engine/asr.py engine/asr_sherpa.py tests/test_engine_asr_adapter.py tests/test_engine_asr_sherpa.py
git add engine/asr.py engine/asr_sherpa.py tests/test_engine_asr_adapter.py tests/test_engine_asr_sherpa.py
git commit -m "feat: add sherpa-onnx sensevoice ASR adapter behind lazy registry"
```

## Task 3: Model fetch script + optional dependency

**Files:**
- Create: `scripts/fetch_sherpa_model.py`
- Modify: `pyproject.toml`

- [ ] **Step 1: Implement the fetch script**

Create `scripts/fetch_sherpa_model.py` (no test file — this is a network utility; verify by running it):

```python
"""Download the SenseVoice model bundle for the sherpa ASR adapter.

Usage: .venv/bin/python scripts/fetch_sherpa_model.py [--dest DIR]
Idempotent: skips download when the model files already exist.
"""

from __future__ import annotations

import argparse
import sys
import tarfile
import urllib.request
from pathlib import Path

BUNDLE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{BUNDLE}.tar.bz2"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", default=str(Path.home() / ".voxlog" / "models"))
    args = parser.parse_args()

    dest = Path(args.dest).expanduser()
    model_dir = dest / BUNDLE
    if (model_dir / "model.int8.onnx").exists() and (model_dir / "tokens.txt").exists():
        print(f"model already present: {model_dir}")
        return 0

    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"{BUNDLE}.tar.bz2"
    print(f"downloading {URL} ...")
    urllib.request.urlretrieve(URL, archive)
    print("extracting ...")
    with tarfile.open(archive, "r:bz2") as tar:
        tar.extractall(dest, filter="data")
    archive.unlink()
    if not (model_dir / "model.int8.onnx").exists():
        print(f"extraction did not produce {model_dir}/model.int8.onnx", file=sys.stderr)
        return 1
    print(f"model ready: {model_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: Add the optional dependency group**

In `pyproject.toml`, add to (or create) `[project.optional-dependencies]`:

```toml
asr = ["sherpa-onnx>=1.12"]
```

(Read the file first — if the table exists, append the key; keep formatting.)

- [ ] **Step 3: Verify the script (model may already be downloaded)**

Run: `.venv/bin/python scripts/fetch_sherpa_model.py`
Expected: either `model already present: ...` (a background download may have completed earlier — check `ls ~/.voxlog/models/`) or a successful download+extract. If the network blocks the download after 2 retries, note it in your report and move on — the code path is exercised by the idempotency check regardless.

- [ ] **Step 4: If the model IS present, run the real integration test**

```bash
VOXAGENT_SHERPA_TEST_WAV=/Volumes/AIMATE_WORK/Developer/ClaudeCode/01_active/voxlog/sensevoice-server/test_audio.wav \
  .venv/bin/python -m pytest tests/test_engine_asr_sherpa.py -q
```

Expected: `TestSherpaRealModel::test_real_transcription_produces_text` PASSES (not skipped) and prints real recognized text if you add `-s`. Record the transcribed text in your report. If the model is absent, record the skip and move on.

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check scripts/fetch_sherpa_model.py
git add scripts/fetch_sherpa_model.py pyproject.toml
git commit -m "feat: add sensevoice model fetch script and asr extra"
```

## Task 4: CLI `capture process` command

**Files:**
- Modify: `engine/cli.py`
- Test: `tests/test_engine_cli.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_engine_cli.py` (follow the file's existing httpx_mock/pattern — read the existing `memory search` tests and mirror their structure exactly):

```python
class TestCaptureProcess:
    def test_capture_process_posts_and_prints_json(self, capsys, httpx_mock):
        httpx_mock.add_response(
            url="http://127.0.0.1:18900/v1/capture/sessions/cap_1/process",
            json={"id": "cap_1", "status": "READY", "detectedLanguages": ["zh"]},
        )
        with patch("sys.argv", ["vox-engine", "capture", "process", "cap_1",
                                "--audio", "/tmp/a.wav", "--asr", "sherpa"]):
            main()
        out = capsys.readouterr().out
        assert '"READY"' in out

    def test_capture_process_sends_body(self, capsys, httpx_mock):
        httpx_mock.add_response(
            url="http://127.0.0.1:18900/v1/capture/sessions/cap_1/process",
            json={"id": "cap_1", "status": "READY", "detectedLanguages": []},
        )
        with patch("sys.argv", ["vox-engine", "capture", "process", "cap_1",
                                "--audio", "/tmp/a.wav", "--asr", "sherpa"]):
            main()
        request = httpx_mock.get_requests()[0]
        import json as _json
        body = _json.loads(request.content)
        assert body == {"audioPath": "/tmp/a.wav", "asrAdapter": "sherpa"}

    def test_capture_process_defaults_to_empty_body(self, capsys, httpx_mock):
        httpx_mock.add_response(
            url="http://127.0.0.1:18900/v1/capture/sessions/cap_1/process",
            json={"id": "cap_1", "status": "READY", "detectedLanguages": []},
        )
        with patch("sys.argv", ["vox-engine", "capture", "process", "cap_1"]):
            main()
        import json as _json
        assert _json.loads(httpx_mock.get_requests()[0].content) == {}
```

(Adapt fixture/assertion mechanics to the file's real conventions if they differ — behavior must stay the same.)

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_engine_cli.py -q`
Expected: 3 new FAIL (argparse rejects `capture`), existing tests pass.

- [ ] **Step 3: Implement the subcommand**

In `engine/cli.py`, add a `capture` parser with nested subcommands (mirror the existing `memory`/`device` nested-subparser style, `required=True`):

- `capture process <session_id> [--audio PATH] [--asr NAME] [--pretty]` → POST `{base}/v1/capture/sessions/{session_id}/process` with a JSON body containing only the provided keys (`audioPath` if `--audio`, `asrAdapter` if `--asr`; `{}` when neither). Reuse the shared non-200 error handling (`_error_body` + exit 1) and JSON-default/`--pretty` output exactly like the other new-style commands (pretty: print `id`, `status`, `detectedLanguages`).

- [ ] **Step 4: Run tests**

Run: `.venv/bin/python -m pytest tests/test_engine_cli.py -q`
Expected: all pass (existing + 3 new).

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/cli.py tests/test_engine_cli.py
git add engine/cli.py tests/test_engine_cli.py
git commit -m "feat: add capture process cli command"
```

## Task 5: Docs

**Files:**
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: Add a "Real ASR (sherpa-onnx)" subsection**

Extend the existing "Automatic processing (mock ASR)" section (read it first; keep its tone/numbering):

- Install: `.venv/bin/pip install 'sherpa-onnx>=1.12'` (or `pip install '.[asr]'`), then `.venv/bin/python scripts/fetch_sherpa_model.py` (~230 MB, once).
- Use per request: `vox-engine capture process <session_id> --audio /path/to/audio.wav --asr sherpa` — or set `VOXAGENT_ASR_ADAPTER=sherpa` to make it the default; `VOXAGENT_SHERPA_MODEL_DIR` overrides the model location.
- Note: 16 kHz/16-bit mono WAV recommended; SenseVoice covers zh/en/ja/ko/yue; the mock adapter remains the default so tests and demos never require the model.

- [ ] **Step 2: Verify + commit**

Spot-check the documented flags against `engine/cli.py` and env names against `engine/asr_sherpa.py`, then:

```bash
git add docs/demos/mobile-killer-workflow.md
git commit -m "docs: document sherpa-onnx real ASR setup and usage"
```

---

## Self-Review

**Spec coverage:** master brief §13 Phase 2 (sherpa-onnx adapter, ASR/language-detect, replaceable behind interface, local inference for private deployment) → Tasks 1–3; §13 "do not bind business logic to Sherpa-ONNX" → lazy factory registry (Task 1) and untouched process endpoint; CLAUDE_BUILD_INSTRUCTIONS §6 "replaceable adapter for sherpa-onnx / do not block MVP on model packaging" → skip-if-absent test design; CLI §9 style → Task 4. Deliberately out of scope: VAD-based multi-segment splitting, speaker diarization, audio upload endpoint (comes with web shell slice), streaming.

**Placeholder scan:** none; the one intentional degree of freedom (sherpa result-API variance) has explicit discovery instructions and a requirement to mirror the real API in the fake.

**Type consistency:** `DEFAULT_MODEL_DIR` defined in asr_sherpa (Task 2), imported by its test; `_ADAPTER_FACTORIES` (Task 1) referenced by registry test; segment payload keys match `build_segment` inputs from slice 1; CLI body keys (`audioPath`, `asrAdapter`) match the process endpoint's `body.get(...)` reads from slice 1.

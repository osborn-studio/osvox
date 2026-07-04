# VOXAGENT Capture Audio Upload Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a client deliver audio to the engine so the real-ASR pipeline is reachable end-to-end: `POST /v1/capture/sessions/:id/audio` (multipart) saves the file and records its path on the session; `process` falls back to that stored path when the request body omits `audioPath`.

**Architecture:** Audio paths live in a dedicated per-repo store (in-memory dict / SQLite table), NOT on the session dict — the wire contract stays pure and no `packages/contracts` change is needed. The upload endpoint saves bytes under a configurable dir (`VOXAGENT_AUDIO_DIR`, default `~/.voxlog/audio`) and calls `set_audio_path`. `process` reads `body.get("audioPath") or repo.get_audio_path(id)`. Both persistence backends (in-memory + SQLite) implement the same two methods and are exercised by the existing parametrized contract-flow fixture.

**Tech Stack:** Python 3.14, FastAPI `UploadFile` (python-multipart is already installed), pytest.

**Why not VAD (context):** the VAD multi-segment path was scoped and de-risked but deferred — silero VAD is speech-trained and the only on-disk speech fixture triggers it poorly (164 ms of a 6 s clip), so VAD would degrade short-clip results versus the robust whole-file transcription and its real value (long meetings) can't be demonstrated with available audio. `~/.voxlog/models/silero_vad.onnx` is downloaded for a future slice with good multi-utterance audio.

**Binding conventions:** camelCase responses; both-backend parity via the parametrized `client` fixture; ruff clean; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A`. **A parallel session owns `packages/contracts/src/capture.ts`, `memory-node.ts`, `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` uncommitted in this shared tree — NEVER stage/edit/revert them; this slice touches none of them.**

---

## File Structure

Modify:
- `engine/voice_memory.py` — `VoiceMemoryRepository`: `audio_paths` dict + `set_audio_path`/`get_audio_path`.
- `engine/voice_memory_sqlite.py` — same two methods backed by a `session_audio` table.
- `engine/server.py` — `POST .../audio` endpoint; `process` audio-path fallback; import `UploadFile`/`File`.
- `tests/test_voice_memory_contract_flow.py` — upload + fallback tests (parametrized both backends).
- `docs/demos/mobile-killer-workflow.md` — document upload → process.

No new files.

---

## Task 1: Repo `set_audio_path`/`get_audio_path` (both backends)

**Files:**
- Modify: `engine/voice_memory.py`, `engine/voice_memory_sqlite.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing tests**

Append a class to `tests/test_voice_memory_contract_flow.py` (uses the existing parametrized `client` fixture so it runs on both backends; grab a session via the HTTP API, then reach the repo through `server.voice_memory_repo`):

```python
class TestAudioPathStore:
    def _session(self, client):
        return client.post("/v1/capture/sessions", json={
            "workspaceId": "ws_test", "ownerUserId": "user_test",
            "source": "MOBILE", "mode": "MEETING", "languageHints": [],
            "privacyLevel": "PERSONAL", "consentState": "GRANTED",
            "deviceIds": [], "localOnlyUntilSync": False,
        }).json()

    def test_set_and_get_audio_path(self, client):
        import engine.server as server
        s = self._session(client)
        assert server.voice_memory_repo.get_audio_path(s["id"]) is None
        server.voice_memory_repo.set_audio_path(s["id"], "/tmp/a.wav")
        assert server.voice_memory_repo.get_audio_path(s["id"]) == "/tmp/a.wav"

    def test_set_audio_path_unknown_session_raises(self, client):
        import engine.server as server
        import pytest
        with pytest.raises(KeyError):
            server.voice_memory_repo.set_audio_path("cap_missing", "/tmp/a.wav")

    def test_get_audio_path_unknown_session_returns_none(self, client):
        import engine.server as server
        assert server.voice_memory_repo.get_audio_path("cap_missing") is None
```

- [ ] **Step 2: Run to verify fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k AudioPathStore`
Expected: FAIL (`get_audio_path` missing) — twice (both fixture params).

- [ ] **Step 3: Implement in-memory version**

In `engine/voice_memory.py`, add to `VoiceMemoryRepository`: a field `audio_paths: dict = field(default_factory=dict)` (place with the other `field(default_factory=dict)` declarations), and:

```python
    def set_audio_path(self, session_id: str, path: str) -> None:
        if session_id not in self.sessions:
            raise KeyError(session_id)
        self.audio_paths[session_id] = path

    def get_audio_path(self, session_id: str) -> str | None:
        return self.audio_paths.get(session_id)
```

- [ ] **Step 4: Implement SQLite version**

In `engine/voice_memory_sqlite.py`: add to `_SCHEMA` a table:

```sql
CREATE TABLE IF NOT EXISTS session_audio (
    session_id TEXT PRIMARY KEY,
    path TEXT NOT NULL
);
```

and methods on `SqliteVoiceMemoryRepository`:

```python
    def set_audio_path(self, session_id: str, path: str) -> None:
        if self.get_session(session_id) is None:
            raise KeyError(session_id)
        self._db.execute(
            "INSERT OR REPLACE INTO session_audio (session_id, path) VALUES (?, ?)",
            (session_id, path),
        )
        self._db.commit()

    def get_audio_path(self, session_id: str) -> str | None:
        row = self._db.execute(
            "SELECT path FROM session_audio WHERE session_id = ?", (session_id,)
        ).fetchone()
        return row[0] if row else None
```

- [ ] **Step 5: Run to verify pass**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k AudioPathStore`
Expected: PASS (both backends → 6 test instances).

- [ ] **Step 6: Ruff + commit**

```bash
.venv/bin/ruff check engine/voice_memory.py engine/voice_memory_sqlite.py tests/test_voice_memory_contract_flow.py
git add engine/voice_memory.py engine/voice_memory_sqlite.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add audio path store to voice memory repositories"
```

## Task 2: Upload endpoint + process fallback

**Files:**
- Modify: `engine/server.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_voice_memory_contract_flow.py`. These need a small real wav and a per-test audio dir via `VOXAGENT_AUDIO_DIR` (monkeypatch to `tmp_path` so nothing litters `~/.voxlog`). Add a module-level helper (or reuse one if present):

```python
import wave as _wave

def _tiny_wav_bytes(seconds=0.2, rate=16000) -> bytes:
    import io
    buf = io.BytesIO()
    with _wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))
    return buf.getvalue()


class TestAudioUpload:
    def _session(self, client):
        return client.post("/v1/capture/sessions", json={
            "workspaceId": "ws_test", "ownerUserId": "user_test",
            "source": "MOBILE", "mode": "MEETING", "languageHints": [],
            "privacyLevel": "PERSONAL", "consentState": "GRANTED",
            "deviceIds": [], "localOnlyUntilSync": False,
        }).json()

    def test_upload_saves_file_and_records_path(self, client, tmp_path, monkeypatch):
        monkeypatch.setenv("VOXAGENT_AUDIO_DIR", str(tmp_path))
        import engine.server as server
        s = self._session(client)
        r = client.post(
            f"/v1/capture/sessions/{s['id']}/audio",
            files={"file": ("clip.wav", _tiny_wav_bytes(), "audio/wav")},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["sessionId"] == s["id"]
        assert body["bytes"] > 0
        from pathlib import Path
        assert Path(body["audioPath"]).exists()
        assert server.voice_memory_repo.get_audio_path(s["id"]) == body["audioPath"]

    def test_upload_unknown_session_404(self, client, tmp_path, monkeypatch):
        monkeypatch.setenv("VOXAGENT_AUDIO_DIR", str(tmp_path))
        r = client.post(
            "/v1/capture/sessions/cap_missing/audio",
            files={"file": ("clip.wav", _tiny_wav_bytes(), "audio/wav")},
        )
        assert r.status_code == 404

    def test_process_uses_uploaded_audio_when_body_omits_path(self, client, tmp_path, monkeypatch):
        monkeypatch.setenv("VOXAGENT_AUDIO_DIR", str(tmp_path))
        # Register a recording adapter that captures the audio_path it receives.
        import engine.asr as asr
        captured = {}

        class _RecordingAdapter:
            name = "record"

            def transcribe(self, session_id, audio_path, language_hints):
                captured["audio_path"] = audio_path
                return [{
                    "speakerId": "s", "startMs": 0, "endMs": 100,
                    "textRaw": "x", "textNormalized": "X", "confidence": 0.9,
                    "model": "record", "language": "en",
                }]

        monkeypatch.setitem(asr._ADAPTER_FACTORIES, "record", lambda: _RecordingAdapter())
        s = self._session(client)
        upload = client.post(
            f"/v1/capture/sessions/{s['id']}/audio",
            files={"file": ("clip.wav", _tiny_wav_bytes(), "audio/wav")},
        ).json()
        # process WITHOUT audioPath in the body — must fall back to the uploaded file
        client.post(f"/v1/capture/sessions/{s['id']}/process", json={"asrAdapter": "record"})
        assert captured["audio_path"] == upload["audioPath"]
```

NOTE on the recording-adapter test: verify `engine/asr.py`'s registry dict is named `_ADAPTER_FACTORIES` and maps name→factory-callable (it is, from the sherpa slice). If the process endpoint reads the adapter name from a different body key than `asrAdapter`, align the test with the endpoint (it's `asrAdapter`).

- [ ] **Step 2: Run to verify fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k AudioUpload`
Expected: FAIL (upload route 404/unregistered → the save/path assertions fail).

- [ ] **Step 3: Implement the endpoint + fallback**

In `engine/server.py`:

- Extend the FastAPI import: `from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File`.
- Add `import os` and `from pathlib import Path` if not already imported at the top (check first).
- Add the endpoint near the other capture routes (after transcript-segments, before/after process):

```python
def _audio_dir() -> Path:
    return Path(os.environ.get("VOXAGENT_AUDIO_DIR", str(Path.home() / ".voxlog" / "audio")))


@app.post("/v1/capture/sessions/{session_id}/audio")
async def upload_capture_audio(session_id: str, file: UploadFile = File(...)):
    """Store an uploaded audio file for a capture session and record its path.

    The saved path is later used by `process` when the request body omits an
    explicit `audioPath` (e.g. the real sherpa ASR adapter reads it).
    """
    if voice_memory_repo.get_session(session_id) is None:
        raise HTTPException(404, "capture session not found")
    audio_dir = _audio_dir()
    audio_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "").suffix or ".wav"
    dest = audio_dir / f"{session_id}{suffix}"
    data = await file.read()
    dest.write_bytes(data)
    voice_memory_repo.set_audio_path(session_id, str(dest))
    return {"sessionId": session_id, "audioPath": str(dest), "bytes": len(data)}
```

- In `process_capture_session`, change the adapter call's audio path to fall back to the stored path:

```python
        adapter = get_asr_adapter(body.get("asrAdapter"))
        audio_path = body.get("audioPath") or voice_memory_repo.get_audio_path(session_id)
        for segment_payload in adapter.transcribe(
            session_id=session_id,
            audio_path=audio_path,
            language_hints=session.get("languageHints", []),
        ):
            voice_memory_repo.add_segment(session_id, segment_payload)
```

- [ ] **Step 4: Run to verify pass + full flow suite**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q`
Expected: all pass (both backends), including the new AudioUpload + AudioPathStore classes.

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/server.py tests/test_voice_memory_contract_flow.py
git add engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add capture audio upload endpoint and process fallback"
```

## Task 3: Docs

**Files:**
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: Document upload → process**

In the real-ASR section (read it first, match tone), add that a client uploads audio before processing:

```bash
curl -F "file=@meeting.wav" http://127.0.0.1:18900/v1/capture/sessions/<id>/audio
curl -X POST http://127.0.0.1:18900/v1/capture/sessions/<id>/process \
  -H 'content-type: application/json' -d '{"asrAdapter":"sherpa"}'
```

Note: the upload records the file so `process` picks it up automatically when `audioPath` is omitted; `VOXAGENT_AUDIO_DIR` overrides the storage dir (default `~/.voxlog/audio`).

- [ ] **Step 2: Commit**

```bash
git add docs/demos/mobile-killer-workflow.md
git commit -m "docs: document capture audio upload before process"
```

---

## Self-Review

**Spec coverage:** master brief §11.1 lists `POST /v1/capture/sessions/:id/audio` — implemented (engine side; gateway route deferred until the contended contract files unblock). Closes the real-ASR usability gap (audio had no delivery path). Out of scope by design: gateway/contract exposure, CLI `capture upload` (follow-up when contracts unblock), audio format validation/transcoding, VAD segmentation.

**Placeholder scan:** none; every step has full code + expected outcomes. The one registry-name check (`_ADAPTER_FACTORIES`) has an explicit verify instruction.

**Type consistency:** `set_audio_path(session_id, path)` / `get_audio_path(session_id)` identical across both repos (Task 1) and consumed by the endpoint + process fallback (Task 2); `VOXAGENT_AUDIO_DIR` used identically in `_audio_dir()` and the tests' monkeypatch.

# Killer Workflow Demo: Mobile Companion

This walks through the "killer workflow" seed (CLAUDE_BUILD_INSTRUCTIONS
§11–12): a deterministic, multilingual (Chinese / Japanese / English) mock
meeting that proves the full loop — capture session -> transcript segments
-> memory nodes -> search -> agent-queryable (MCP) -> mobile shell.

All fixture data lives in `engine/mock_asr.py`
(`MOCK_MEETING_SESSION`, `MOCK_TRANSCRIPT_SEGMENTS`, `MOCK_MEMORY_NODES`,
`seed_workflow`). The steps below exercise it against a real running engine;
`tests/test_voice_memory_contract_flow.py::TestKillerWorkflow` exercises the
same seed function in-process against `TestClient`, with no server required.

## 1. Start the engine

```bash
.venv/bin/vox-engine start
# or, equivalently:
.venv/bin/python -m engine.cli start
```

This starts the FastAPI app (`engine/server.py`) on `127.0.0.1:18900` by
default (`--host` / `--port` to override). It logs the REST base URL and the
`/docs` OpenAPI page.

## 2. Seed the mock meeting

In another terminal:

```bash
.venv/bin/python scripts/seed_mobile_mvp.py
# or against a different port:
.venv/bin/python scripts/seed_mobile_mvp.py --base-url http://127.0.0.1:18999
```

This creates one `CaptureSession` ("Japan launch sync", `ws_demo` /
`user_demo`), marks it `READY` with `detectedLanguages: ["zh", "ja", "en"]`,
posts 7 timestamped transcript segments across 3 speakers and 3 languages,
and posts 7 memory nodes: 3 `SUMMARY` nodes (formal meeting minutes in
Chinese, Japanese, and English), 1 `DECISION` node ("Launch in Japan in
July"), and 3 `ACTION_ITEM` nodes (each `OPEN` with an owner). It then prints
a summary plus the three verification searches from §12.

Expected output shape:

```text
Seeded killer workflow:
  session:       cap_xxxxxxxxxxxx
  segments:      7
  memory nodes:  7

Verification searches:
  [OK] "Japan launch" -> N result(s)
  [OK] "follow up" -> N result(s)
  [OK] "正式会议纪要" -> N result(s)

Action items: 3
Token balance: 100000 TOKENS
```

If the engine is not reachable, the script prints
`Engine not reachable at <url>. Start with: vox-engine start` and exits 1
rather than hanging or throwing a raw traceback.

## 3. Search from the CLI

```bash
.venv/bin/vox-engine memory search "Japan launch" --pretty
.venv/bin/vox-engine memory search "正式会议纪要" --pretty
.venv/bin/vox-engine memory recent --pretty
```

`memory search` hits `GET /v1/memory/search`; `--pretty` prints
`[id] title (score=...)` lines instead of raw JSON. `memory recent` hits
`GET /v1/memory/recent` and should list the summary/decision/action-item
nodes seeded above.

## 4. Query through MCP

Install the optional `mcp` extra (the official MCP Python SDK — FastMCP),
if not already installed:

```bash
.venv/bin/pip install '.[mcp]'
# or: .venv/bin/pip install mcp
```

Then start the server:

```bash
.venv/bin/vox-engine serve-mcp
```

This builds a real `mcp.server.fastmcp.FastMCP("voxagent")` server (via
`voxagent_mcp.voxagent_server.build_mcp_server`) and runs it over stdio
transport, exposing `vox.search_memory`, `vox.get_session`,
`vox.get_recent_context`, `vox.create_capture_note`, `vox.list_devices`,
`vox.invoke_device_tool`, `vox.get_token_balance`, and
`vox.get_action_items` as MCP tools (the full set is in
`voxagent_mcp.voxagent_server.TOOL_REGISTRY`). An MCP client (Claude,
Codex, Cursor, etc.) configured to launch `vox-engine serve-mcp` as a
stdio MCP server can then call these tools directly — e.g.
`vox.search_memory({"query": "Japan launch", "limit": 5})`.

If the `mcp` SDK is not installed, `serve-mcp` prints an actionable
`pip install mcp` hint and exits nonzero instead of crashing; the pure
tool functions underneath (below) have zero SDK dependency and are fully
tested without it — see `tests/test_mcp_voxagent_server.py`.

Every tool's output stays bounded and read-only over the protocol: no
tool returns a full transcript or unbounded text, and `search_memory` /
`get_recent_context` always respect their `limit` argument.

Example of the underlying pure function an MCP client would call
(`vox.search_memory`), if driving it directly in Python against a running
engine:

```python
import asyncio
from voxagent_mcp.voxagent_server import VoxAgentApiClient, search_memory

async def main():
    client = VoxAgentApiClient("http://127.0.0.1:18900")
    result = await search_memory(client, "Japan launch", limit=5)
    print(result)

asyncio.run(main())
```

`vox.get_session` is deliberately bounded: it never returns the full
transcript, only session metadata, a `segmentCount`, and up to 3 truncated
segment previews.

## 4a. Ask an agent (query loop)

Beyond the raw MCP tools above, the engine also exposes a higher-level
"ask an agent" loop that turns a natural-language query into a grounded,
cited answer over the seeded memory — no MCP client required:

```bash
curl -X POST http://127.0.0.1:18900/v1/agents/query \
  -H 'content-type: application/json' \
  -d '{"query":"Japan launch"}'
```

This resolves the query against `search_memory` (or, if the request
includes an explicit `nodeIds` array, exactly those memory nodes — never
unbounded transcript text), then synthesizes an answer over the matched
nodes. The response is bounded and cited:

```json
{
  "query": "Japan launch",
  "answer": "Based on 5 memory item(s) for “Japan launch”: ...",
  "answerer": "mock",
  "citations": [
    { "id": "mem_...", "title": "Launch in Japan in July", "type": "DECISION" }
  ],
  "contextNodeIds": ["mem_...", "..."]
}
```

`GET /v1/agents/context/recent?days=7&limit=20` returns the same kind of
bounded preview for "what's been happening lately" without a query — each
node carries only `id`, `title`, `type`, and `createdAt` (no body text).

The answer is produced by a pluggable answerer behind a seam
(`engine/agent_answerer.py`), mirroring the `AsrAdapter` pattern used for
transcription:

- `mock` (the default, `VOXAGENT_ANSWERER` unset) is a deterministic,
  extractive synthesizer over the matched memory nodes — a real answer,
  grounded and testable, with no LLM call.
- `llm` synthesizes a real answer via an OpenAI-compatible
  `chat/completions` endpoint (ARK / 硅基流动 / DeepSeek / OpenAI all work).
  Select and configure it with:

  ```bash
  export VOXAGENT_ANSWERER=llm
  export VOXAGENT_LLM_BASE_URL=https://api.siliconflow.cn/v1   # or your provider
  export VOXAGENT_LLM_API_KEY=sk-...
  export VOXAGENT_LLM_MODEL=deepseek-chat
  ```

  The prompt is bounded — only the matched memory nodes' titles and
  truncated bodies (never raw transcript), capped to a handful of nodes —
  and the model is instructed to answer only from that context and cite the
  item numbers it used. If `llm` is selected but the `VOXAGENT_LLM_*` vars
  are missing, `POST /v1/agents/query` returns `503` (not a 500) with a
  clear "not configured" message.

Either answerer plugs in behind the same seam with no change to the endpoint
or its callers.

The web console's **Agents** tab drives this same endpoint: typing a
question (or picking a suggested prompt) and hitting **Ask** calls
`POST /v1/agents/query` through the typed client and renders the returned
answer plus its citations (title, type badge, memory id) inline. If the
engine isn't reachable, the tab falls back to an honest "(offline) engine
unreachable" message rather than fabricating an answer.

## 4b. Admin audit log

Every mutating VOXAGENT action records a structured, bounded audit event
(master brief §18): creating a capture session, creating a memory node,
running an agent query, pairing a device, and uploading audio. Read them
newest-first:

```bash
curl "http://127.0.0.1:18900/v1/admin/audit-events?limit=50"
```

Each event is `{id, action, actorId, workspaceId, targetId, metadata,
createdAt}` — e.g. `capture.session.created` targets the session id,
`agent.query` carries `{query, citations: <count>}`. Events are bounded
(no raw transcript or unbounded text) and, in this build, kept in memory
(reset on restart, like the token ledger). The web console's **Admin** tab
surfaces token usage today; wiring the audit feed into it is a follow-up.

## 5. Simulated device flow

The seed above uses `MOBILE` as the capture source. To see the `HARDWARE`
path (a paired device's record button starting a session) instead:

```bash
.venv/bin/vox-engine device pairing-code --pretty
.venv/bin/vox-engine device pair <code> --owner user_demo --workspace ws_demo --pretty
.venv/bin/vox-engine device simulate-record <device-id> --pretty
```

`simulate-record` posts a `RECORD_BUTTON_PRESSED` event
(`POST /v1/devices/{id}/events`), which server-side creates a new
`CaptureSession` with `source: "HARDWARE"` and the device's id in
`deviceIds` (see `engine/server.py`'s `add_device_event`).

## 6. Automatic processing (mock ASR)

The seed script above posts transcript segments and memory nodes directly.
The `process`/`summary` endpoints instead let a session process itself —
useful for a client that only ever records audio and never talks to ASR or
summarization directly:

```bash
curl -X POST http://127.0.0.1:18900/v1/capture/sessions/<id>/process
curl http://127.0.0.1:18900/v1/capture/sessions/<id>/summary
```

`process` runs ASR (only if the session has no transcript segments yet, so
it's safe to call repeatedly) via the adapter selected by
`VOXAGENT_ASR_ADAPTER` (default `mock`; see `engine/asr.py`), then generates
one deterministic `SUMMARY` memory node from the resulting transcript and
marks the session `READY` with `detectedLanguages` populated. The mock
adapter always returns the same multilingual (zh/ja/en) transcript, so
`process` is deterministic and idempotent. A real sherpa-onnx adapter is
available behind the same `AsrAdapter` seam — see the next section — and
swapping it in requires no changes to the `process` endpoint or its callers.

`summary` returns the session's memory nodes grouped by type:

```json
{
  "sessionId": "cap_xxxxxxxxxxxx",
  "status": "READY",
  "summaryNodes": [ { "type": "SUMMARY", "...": "..." } ],
  "actionItems": [],
  "decisions": []
}
```

Before `process` has run, `summary` returns empty arrays for all three
groups rather than 404ing (only an unknown `session_id` 404s).

## 6a. Real ASR (sherpa-onnx)

The mock adapter above is deterministic on purpose — it's what the demo
script and test suite rely on. For real transcription, a `sherpa`
adapter (SenseVoice, via [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx))
is available behind the same `AsrAdapter` seam (`engine/asr_sherpa.py`):

```bash
.venv/bin/pip install '.[asr]'
.venv/bin/python scripts/fetch_sherpa_model.py   # ASR + VAD, ~231 MB, one-time
```

Use it for a single request with `--asr sherpa`:

```bash
.venv/bin/vox-engine capture process <session_id> --audio /path/to/audio.wav --asr sherpa
```

Or make it the default for every request by setting `VOXAGENT_ASR_ADAPTER=sherpa`
before starting the engine:

```bash
VOXAGENT_ASR_ADAPTER=sherpa .venv/bin/vox-engine start
```

`VOXAGENT_SHERPA_MODEL_DIR` overrides where the model bundle is loaded from
(default `~/.voxagent/models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17`).
An existing complete bundle under the legacy `~/.voxlog/models` path remains a
read-only compatibility fallback, so upgrades do not force a second download.
Recordings over 30 seconds are resampled to 16 kHz and split with sherpa's
Silero VAD before per-segment SenseVoice decoding. `VOXAGENT_SHERPA_VAD_MODEL`
overrides the VAD model path (default `~/.voxagent/models/silero_vad.onnx`, with
the same legacy fallback). If
VAD is unavailable or detects no speech, an energy detector and then lossless
fixed windows ensure the recording is never silently discarded. Input must be
16-bit PCM WAV; SenseVoice covers zh/en/ja/ko/yue.
The mock adapter remains the default (`VOXAGENT_ASR_ADAPTER` unset), so
tests and demos never require the model to be present.

## 6b. Uploading audio to the engine

The `--audio` flag above points at a file on the engine host. A remote
client (mobile, web, hardware) instead uploads the recording to the session,
then processes it — `process` picks up the uploaded file automatically when
the request body omits `audioPath`:

```bash
# 1. deliver the audio (multipart) — stored and recorded on the session
curl -F "file=@meeting.wav" \
  http://127.0.0.1:18900/v1/capture/sessions/<session_id>/audio

# 2. process without repeating the path — it falls back to the uploaded file
curl -X POST http://127.0.0.1:18900/v1/capture/sessions/<session_id>/process \
  -H 'content-type: application/json' -d '{"asrAdapter":"sherpa"}'
```

The CLI wraps the upload step:

```bash
.venv/bin/vox-engine capture upload <session_id> --file meeting.wav --pretty
.venv/bin/vox-engine capture process <session_id> --asr sherpa
```

`VOXAGENT_AUDIO_DIR` overrides where uploads are stored (default
`~/.voxlog/audio`; each file is saved as `<session_id><ext>`).

## 7. Durable persistence

By default the engine keeps all capture sessions, transcript segments, and
memory nodes in memory — restarting `vox-engine start` loses everything.
Set `VOXAGENT_VOICE_MEMORY_DB` to a file path to persist them in SQLite
instead:

```bash
VOXAGENT_VOICE_MEMORY_DB=~/.voxlog/voice_memory.db .venv/bin/vox-engine start
```

Sessions, segments, and memory nodes then survive engine restarts (WAL-mode
SQLite; see `engine/voice_memory_sqlite.py`). The env var is read once at
process startup (`engine/server.py`'s `_create_voice_memory_repo`); leaving
it unset keeps the default in-memory repository, which is what the rest of
this demo (and the test suite) assumes.

## 8. Mobile shell

The seeded data (sessions, transcript segments, memory nodes, action items,
token balance) is visible in the Expo mobile shell's Capture / Memory /
Agents tabs once the engine above is running. See
[`docs/mobile/README.md`](../mobile/README.md) for how to run it and what is
live-vs-mocked in the app.

## 9. Web console

The same seeded data is browsable from a desktop-oriented web console
(`apps/web-console`, Vite + React + TS), once the engine above is running:

```bash
npm --prefix packages/contracts run build
npm install
npm --prefix apps/web-console run dev
```

Open **http://localhost:5273**. The Sessions tab lists the seeded "Japan
launch sync" session and its transcript/summary; the Memory tab's Recent and
Action Items views show the seeded memory nodes; searching `Japan launch`
in the Memory tab's search box surfaces the seeded `SUMMARY` and `DECISION`
nodes from §2/§12. See [`apps/web-console/README.md`](../../apps/web-console/README.md)
for the full command reference and what falls back to mock data when the
engine isn't reachable.

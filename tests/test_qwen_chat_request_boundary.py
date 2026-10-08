"""Synthetic ASGI boundary checks; no models, sockets, audio devices or network."""
import base64
import json
import os
from pathlib import Path
import subprocess

import pytest


@pytest.mark.parametrize("body", [
    {"messages": [{"content": [{"input_audio": None}]}]},
    {"messages": [{"content": [{"input_audio": {"data": 123}}]}]},
    {"messages": [{"content": [{"input_audio": {"data": "!!bad"}}]}]},
    {"messages": [{"content": [{"input_audio": {
        "data": base64.b64encode(bytes(121)).decode()}}]}]},
    {"messages": [{"role": "user", "content": {}}]},
    {"messages": [{"role": "user"}]},
    {"messages": [{"content": [{"input_audio": {"data": ""}}]},
                  {"content": None}]},
    {"messages": [], "stream": "false"},
])
def test_invalid_input_returns_400_before_inference(body):
    python = os.environ.get("QWEN_RUNTIME_TEST_PYTHON")
    if not python:
        pytest.skip("Requires explicitly selected existing Qwen runtime environment")
    server = Path(__file__).resolve().parents[1] / "macos/qwen3-asr-server/server.py"
    code = r'''
import asyncio, importlib.util, json, sys
spec = importlib.util.spec_from_file_location("qwen_boundary", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
def forbidden(*args, **kwargs):
    raise AssertionError("Invalid input must not initialize inference")
m.get_session = forbidden
m._load_llm = forbidden
m._llm_model_path = "synthetic"
async def main():
    sent = []
    raw = sys.argv[2].encode()
    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}
    async def send(value): sent.append(value)
    scope = {"type": "http", "asgi": {"version": "3.0"}, "method": "POST",
             "path": "/v1/chat/completions", "raw_path": b"/v1/chat/completions",
             "query_string": b"", "headers": [(b"content-type", b"application/json")],
             "scheme": "http", "server": ("test", 80), "client": ("test", 1)}
    await m.app(scope, receive, send)
    assert next(v["status"] for v in sent if v["type"] == "http.response.start") == 400
    payload = b"".join(v.get("body", b"") for v in sent if v["type"] == "http.response.body")
    assert json.loads(payload) == {"error": "Invalid request"}
asyncio.run(main())
'''
    result = subprocess.run([python, "-c", code, str(server), json.dumps(body)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr

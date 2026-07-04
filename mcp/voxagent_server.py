"""VOXAGENT MCP tool server — thin client over the engine's voice-memory,
device, and token HTTP API.

NAMING CAVEAT: this module lives in the local `mcp/` package, which shares
its name with the upstream Model Context Protocol Python SDK (`pip install
mcp`). That SDK is intentionally NOT declared as a project dependency (see
`serve()` below) and is not installed in this environment. Because of the
name collision, a bare `import mcp` anywhere in this module — or anywhere
this package's parent directory is on `sys.path` ahead of site-packages —
would resolve to *this* local package, not the SDK, even once the SDK is
pip-installed. To sidestep that entirely:

  * The pure tool functions and `VoxAgentApiClient` below have zero
    dependency on the SDK and are fully testable without it (see
    tests/test_mcp_voxagent_server.py).
  * `serve()` imports the SDK lazily, by fully-qualified dotted path via
    `importlib.import_module`, only at call time, and only after checking
    `find_spec` so we can print a clear, actionable error instead of
    crashing into an ImportError (or worse, silently binding to ourselves).
    If you ever see a `serve()` call resolve to this file instead of the
    real SDK, that's this name shadow — rename this package or install the
    SDK in an environment where this repo isn't on `sys.path`.

Design mirrors the plan (VOXAGENT Mobile Companion, Task 7 / build
instructions §8): pure async functions taking `(client, ...)` and returning
JSON-compatible dicts, wrapped by `serve()` into MCP tools named
`vox.search_memory`, `vox.get_session`, `vox.get_recent_context`,
`vox.create_capture_note`, `vox.list_devices`, `vox.invoke_device_tool`,
`vox.get_token_balance`, and `vox.get_action_items`.

Bounded output requirement: `get_session` never returns the full transcript.
It returns session metadata plus a segment count and a small number of
truncated segment previews. `search_memory` / `get_recent_context` respect
their `limit` parameters. Every tool returns IDs and short summaries, never
unbounded text.
"""

from __future__ import annotations

import importlib
import importlib.util
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:18900"

# How many transcript segments to preview in get_session, and how long each
# preview's normalized text is truncated to. Keeps tool output bounded no
# matter how long the underlying capture session is.
_SESSION_PREVIEW_SEGMENT_COUNT = 3
_SESSION_PREVIEW_TEXT_CHARS = 200


def _truncate(text: str | None, limit: int = _SESSION_PREVIEW_TEXT_CHARS) -> str | None:
    if text is None:
        return None
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


class VoxAgentApiClient:
    """Async HTTP client over the vox-engine's REST API.

    Matches the base-URL convention used by `engine/cli.py`'s
    `_run_client_command` (`http://127.0.0.1:18900`, the engine's default
    CLI start port). One `httpx.AsyncClient` per call, per the plan.
    """

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def search_memory(self, query: str, limit: int = 10) -> dict:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get("/v1/memory/search", params={"q": query, "limit": limit})
            r.raise_for_status()
            return r.json()

    async def get_session(self, session_id: str) -> dict:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get(f"/v1/capture/sessions/{session_id}")
            r.raise_for_status()
            session = r.json()
            r2 = await client.get(f"/v1/capture/sessions/{session_id}/transcript-segments")
            r2.raise_for_status()
            segments = r2.json()
        return {"session": session, "segments": segments}

    async def get_recent_context(self, days: int = 7, limit: int = 20) -> list:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get("/v1/memory/recent", params={"days": days, "limit": limit})
            r.raise_for_status()
            return r.json()

    async def create_capture_note(
        self,
        title: str,
        body: str,
        tags: list[str] | None = None,
        source: str | None = None,
    ) -> dict:
        payload: dict[str, Any] = {
            "type": "FACT",
            "title": title,
            "body": body,
            "tags": tags or [],
        }
        if source is not None:
            payload["metadata"] = {"source": source}
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.post("/v1/memory/nodes", json=payload)
            r.raise_for_status()
            return r.json()

    async def list_devices(self) -> list:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get("/v1/devices")
            r.raise_for_status()
            return r.json()

    async def invoke_device_tool(self, device_id: str, tool: str, args: dict | None = None) -> dict:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.post(
                f"/v1/devices/{device_id}/tools",
                json={"tool": tool, "args": args or {}},
            )
            r.raise_for_status()
            return r.json()

    async def get_token_balance(self) -> dict:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get("/v1/tokens/balance")
            r.raise_for_status()
            return r.json()

    async def get_action_items(self, status: str | None = None) -> list:
        params = {"status": status} if status else {}
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
            r = await client.get("/v1/memory/action-items", params=params)
            r.raise_for_status()
            return r.json()


# ---------------------------------------------------------------------------
# Pure tool functions — (client, ...) -> dict. No MCP SDK dependency here.
# ---------------------------------------------------------------------------


async def search_memory(client: Any, query: str, limit: int = 10) -> dict:
    """Search memory nodes. Respects `limit`; returns IDs + short summaries."""
    result = await client.search_memory(query, limit=limit)
    results = result.get("results", [])[:limit]
    return {
        "query": result.get("query", query),
        "count": len(results),
        "results": [
            {
                "id": item["node"]["id"],
                "type": item["node"].get("type"),
                "title": item["node"].get("title"),
                "score": item.get("score"),
                "highlights": item.get("highlights", [])[:1],
            }
            for item in results
        ],
    }


async def get_session(client: Any, session_id: str) -> dict:
    """Fetch a capture session's metadata + bounded segment previews.

    Never returns the full transcript: only `segmentCount` plus at most
    `_SESSION_PREVIEW_SEGMENT_COUNT` previews, each truncated to
    `_SESSION_PREVIEW_TEXT_CHARS` characters.
    """
    data = await client.get_session(session_id)
    session = data["session"]
    segments = data.get("segments", [])
    previews = [
        {
            "id": seg.get("id"),
            "speakerLabel": seg.get("speakerLabel"),
            "startMs": seg.get("startMs"),
            "endMs": seg.get("endMs"),
            "textNormalized": _truncate(seg.get("textNormalized")),
        }
        for seg in segments[:_SESSION_PREVIEW_SEGMENT_COUNT]
    ]
    return {
        "id": session.get("id"),
        "workspaceId": session.get("workspaceId"),
        "title": session.get("title"),
        "status": session.get("status"),
        "source": session.get("source"),
        "mode": session.get("mode"),
        "startedAt": session.get("startedAt"),
        "endedAt": session.get("endedAt"),
        "segmentCount": len(segments),
        "segmentPreviews": previews,
    }


async def get_recent_context(client: Any, days: int = 7, limit: int = 20) -> dict:
    """Recent memory nodes (bounded by `limit`), as IDs + summaries."""
    nodes = await client.get_recent_context(days=days, limit=limit)
    nodes = nodes[:limit]
    return {
        "days": days,
        "count": len(nodes),
        "nodes": [
            {
                "id": n["id"],
                "type": n.get("type"),
                "title": n.get("title"),
                "createdAt": n.get("createdAt"),
            }
            for n in nodes
        ],
    }


async def create_capture_note(
    client: Any,
    title: str,
    body: str,
    tags: list[str] | None = None,
    source: str | None = None,
) -> dict:
    """Create a memory node of type FACT from title/body/tags."""
    node = await client.create_capture_note(title=title, body=body, tags=tags, source=source)
    return {
        "id": node["id"],
        "type": node.get("type"),
        "title": node.get("title"),
        "tags": node.get("tags", []),
        "createdAt": node.get("createdAt"),
    }


async def list_devices(client: Any) -> dict:
    """List paired devices as IDs + short summaries."""
    devices = await client.list_devices()
    return {
        "count": len(devices),
        "devices": [
            {
                "id": d["id"],
                "kind": d.get("kind"),
                "displayName": d.get("displayName"),
                "status": d.get("status"),
                "batteryPercent": d.get("batteryPercent"),
            }
            for d in devices
        ],
    }


async def invoke_device_tool(client: Any, device_id: str, tool: str, args: dict | None = None) -> dict:
    """Invoke a tool call on a paired device."""
    result = await client.invoke_device_tool(device_id, tool, args or {})
    return {
        "id": result.get("id"),
        "deviceId": result.get("deviceId"),
        "tool": result.get("tool"),
        "status": result.get("status"),
        "requestedAt": result.get("requestedAt"),
    }


async def get_token_balance(client: Any) -> dict:
    """Current token balance for the local scope."""
    balance = await client.get_token_balance()
    return {
        "scopeId": balance.get("scopeId"),
        "scopeType": balance.get("scopeType"),
        "balance": balance.get("balance"),
        "currency": balance.get("currency"),
        "updatedAt": balance.get("updatedAt"),
    }


async def get_action_items(client: Any, status: str | None = None) -> dict:
    """List action-item memory nodes, optionally filtered by status."""
    items = await client.get_action_items(status=status)
    return {
        "status": status,
        "count": len(items),
        "items": [
            {
                "id": n["id"],
                "title": n.get("title"),
                "status": n.get("metadata", {}).get("status"),
                "createdAt": n.get("createdAt"),
            }
            for n in items
        ],
    }


# ---------------------------------------------------------------------------
# MCP SDK wrapper — lazily imported so this module is importable (and fully
# testable) without the SDK installed.
# ---------------------------------------------------------------------------

_MCP_INSTALL_HINT = (
    "MCP SDK not installed — pip install mcp\n"
    "(the VOXAGENT tool functions in mcp/voxagent_server.py work standalone; "
    "only `serve()` needs the SDK to expose them over the MCP protocol.)"
)


def _load_mcp_sdk():
    """Import the real `mcp` SDK package, distinct from this local package.

    Returns the imported SDK module, or None if it isn't installed. Uses
    `importlib.util.find_spec` purely as an installed-or-not probe; the
    actual import goes through `importlib.import_module` so any ImportError
    surfaces normally rather than being masked.
    """
    spec = importlib.util.find_spec("mcp.server")
    if spec is None:
        return None
    return importlib.import_module("mcp.server")


TOOL_REGISTRY: dict[str, Any] = {
    "vox.search_memory": search_memory,
    "vox.get_session": get_session,
    "vox.get_recent_context": get_recent_context,
    "vox.create_capture_note": create_capture_note,
    "vox.list_devices": list_devices,
    "vox.invoke_device_tool": invoke_device_tool,
    "vox.get_token_balance": get_token_balance,
    "vox.get_action_items": get_action_items,
}


def serve(base_url: str = DEFAULT_BASE_URL) -> None:
    """Start the MCP server, wrapping the pure tool functions above.

    Raises RuntimeError with an actionable install hint if the `mcp` SDK
    is not installed. Never adds the SDK as a project dependency.
    """
    mcp_server_mod = _load_mcp_sdk()
    if mcp_server_mod is None:
        print(_MCP_INSTALL_HINT)
        raise RuntimeError(_MCP_INSTALL_HINT)

    # The SDK's precise API (FastMCP / Server / decorators) varies by
    # version; import lazily and construct the server generically so this
    # module doesn't hard-code a signature we can't test against here.
    server_cls = getattr(mcp_server_mod, "FastMCP", None) or getattr(mcp_server_mod, "Server", None)
    if server_cls is None:
        raise RuntimeError(
            "mcp SDK installed but no recognizable server class (FastMCP/Server) found"
        )

    client = VoxAgentApiClient(base_url=base_url)
    app = server_cls("voxagent")

    for name, fn in TOOL_REGISTRY.items():
        # Bind client + tool function into an MCP tool. Exact registration
        # call depends on the installed SDK version's decorator surface.
        tool_decorator = getattr(app, "tool", None)
        if tool_decorator is None:
            continue

        def _make_wrapper(bound_fn):
            async def _wrapper(*args, **kwargs):
                return await bound_fn(client, *args, **kwargs)

            return _wrapper

        tool_decorator(name=name)(_make_wrapper(fn))

    run = getattr(app, "run", None)
    if run is None:
        raise RuntimeError("mcp SDK server object has no run() method")
    run()

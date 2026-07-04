# VOXAGENT MCP `serve()` Real FastMCP Wiring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn `voxagent_mcp.voxagent_server.serve()` from an untested generic stub into a real, tested MCP server that exposes the 8 `vox.*` tools over the official MCP Python SDK (FastMCP), while keeping the pure tool functions SDK-free and the "SDK missing" path deterministic.

**Architecture:** Extract a `build_mcp_server(client)` factory that constructs a `FastMCP("voxagent")` and registers each pure tool function through an explicitly-signed wrapper (FastMCP derives each tool's input schema from the wrapper signature — `*args/**kwargs` would produce empty schemas, so wrappers must name their parameters). `serve()` builds the server and calls `app.run()`. Tests exercise `build_mcp_server` directly (list tools, call a tool through a fake client) without ever starting the blocking `run()` loop; the SDK-missing tests force the `_load_mcp_sdk()->None` branch by monkeypatch so they're environment-independent.

**Tech Stack:** Python 3.14, mcp SDK 1.28.x (FastMCP), pytest (+ asyncio_mode=auto, already configured).

**Environment facts (verified):**
- `mcp` 1.28.1 is installed in `.venv`; `from mcp.server.fastmcp import FastMCP` works; `find_spec("mcp.server")` is True (the `voxagent_mcp` rename cleared the old shadow).
- Real API: `FastMCP(name).tool(name=..., description=...)` returns a decorator that introspects the wrapped function's signature; `await app.list_tools()` returns `Tool` objects (each has `.name`, `.inputSchema`); `await app.call_tool(name, arguments_dict)` invokes a tool; `app.run(transport="stdio")` blocks.
- Two existing tests currently assume the SDK is ABSENT and will break once it's present — they are rewritten in Task 3:
  - `tests/test_mcp_voxagent_server.py::TestServeWithoutSdk::test_serve_raises_clear_error_when_sdk_missing`
  - `tests/test_engine_cli.py::TestServeMcp` (or similar) `test_serve_mcp_prints_hint_when_sdk_missing` (asserts "pip install mcp" in output).

**Binding conventions:** ruff clean on touched files; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A` — **a parallel session concurrently owns `packages/contracts/src/capture.ts`, `packages/contracts/src/memory-node.ts`, `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` (uncommitted in this shared tree); NEVER stage/edit/revert them; only `git add` your exact files.**

---

## File Structure

Modify:
- `voxagent_mcp/voxagent_server.py` — add `build_mcp_server`, concrete wrappers, real `serve()`; update the two now-stale docstring paragraphs (module + serve) that claim the SDK is deliberately absent.
- `tests/test_mcp_voxagent_server.py` — rewrite the SDK-missing test to monkeypatch; add FastMCP wiring tests.
- `tests/test_engine_cli.py` — make the serve-mcp CLI test force the missing-SDK branch by monkeypatch (no blocking run).
- `pyproject.toml` — add a `mcp` optional-dependencies extra.
- `docs/demos/mobile-killer-workflow.md` — update the MCP section to say `serve-mcp` is functional.

No new files.

---

## Task 1: `build_mcp_server` factory + concrete wrappers

**Files:**
- Modify: `voxagent_mcp/voxagent_server.py`
- Test: `tests/test_mcp_voxagent_server.py`

- [ ] **Step 1: Write the failing tests**

Append a new class to `tests/test_mcp_voxagent_server.py` (it already imports from the module and uses a `FakeApiClient` — reuse that fake; read the top of the file to get its exact name and shape before writing):

```python
class TestBuildMcpServer:
    async def test_registers_all_eight_vox_tools(self):
        from voxagent_mcp.voxagent_server import build_mcp_server, TOOL_REGISTRY
        app = build_mcp_server(client=_FakeApiClient())  # use the file's real fake client name
        tools = await app.list_tools()
        names = {t.name for t in tools}
        assert names == set(TOOL_REGISTRY.keys())
        assert len(names) == 8

    async def test_search_memory_tool_has_query_param_in_schema(self):
        from voxagent_mcp.voxagent_server import build_mcp_server
        app = build_mcp_server(client=_FakeApiClient())
        tools = {t.name: t for t in await app.list_tools()}
        schema = tools["vox.search_memory"].inputSchema
        assert "query" in schema.get("properties", {})

    async def test_call_tool_routes_through_client(self):
        from voxagent_mcp.voxagent_server import build_mcp_server
        fake = _FakeApiClient()  # returns canned search results
        app = build_mcp_server(client=fake)
        result = await app.call_tool("vox.search_memory", {"query": "mobile", "limit": 5})
        # FastMCP returns (content, structured) or a content list depending on
        # version — assert the underlying fake was invoked and data surfaced.
        # Inspect what call_tool returns in THIS sdk version and assert on it
        # concretely (e.g. the structured dict contains "results"/"count").
        assert result is not None
```

IMPLEMENTATION NOTE for the third test: `FastMCP.call_tool` in 1.28.x returns a tuple/list — discover the exact return shape with a quick REPL (`.venv/bin/python -c "import asyncio; from mcp.server.fastmcp import FastMCP; ..."`) and assert on the real structure (the point is proving the wrapper actually calls the pure function → client). If the fake client doesn't yet support `search_memory`, extend it minimally in the test file.

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_mcp_voxagent_server.py -q -k BuildMcpServer`
Expected: FAIL (`build_mcp_server` not defined).

- [ ] **Step 3: Implement `build_mcp_server` + wrappers**

In `voxagent_mcp/voxagent_server.py`, replace the body of `serve()` and add the factory. Keep `_load_mcp_sdk`, `_MCP_INSTALL_HINT`, `TOOL_REGISTRY`, and all pure functions unchanged. Add:

```python
def build_mcp_server(client: "VoxAgentApiClient | Any", name: str = "voxagent"):
    """Construct a FastMCP server exposing the 8 vox.* tools, bound to `client`.

    Wrappers carry explicit signatures so FastMCP derives correct input
    schemas (a generic *args/**kwargs wrapper yields empty schemas). Raises
    RuntimeError with an install hint when the SDK is missing.
    """
    if _load_mcp_sdk() is None:
        raise RuntimeError(_MCP_INSTALL_HINT)
    from mcp.server.fastmcp import FastMCP

    app = FastMCP(name)

    @app.tool(name="vox.search_memory", description="Search voice memory nodes.")
    async def _search_memory(query: str, limit: int = 10) -> dict:
        return await search_memory(client, query, limit=limit)

    @app.tool(name="vox.get_session", description="Get a capture session with bounded segment previews.")
    async def _get_session(session_id: str) -> dict:
        return await get_session(client, session_id)

    @app.tool(name="vox.get_recent_context", description="List recent memory nodes.")
    async def _get_recent_context(days: int = 7, limit: int = 20) -> dict:
        return await get_recent_context(client, days=days, limit=limit)

    @app.tool(name="vox.create_capture_note", description="Create a FACT memory node.")
    async def _create_capture_note(
        title: str, body: str, tags: list[str] | None = None, source: str | None = None
    ) -> dict:
        return await create_capture_note(client, title=title, body=body, tags=tags, source=source)

    @app.tool(name="vox.list_devices", description="List paired devices.")
    async def _list_devices() -> dict:
        return await list_devices(client)

    @app.tool(name="vox.invoke_device_tool", description="Invoke a tool on a paired device.")
    async def _invoke_device_tool(device_id: str, tool: str, args: dict | None = None) -> dict:
        return await invoke_device_tool(client, device_id, tool, args or {})

    @app.tool(name="vox.get_token_balance", description="Get the local token balance.")
    async def _get_token_balance() -> dict:
        return await get_token_balance(client)

    @app.tool(name="vox.get_action_items", description="List action-item memory nodes.")
    async def _get_action_items(status: str | None = None) -> dict:
        return await get_action_items(client, status=status)

    return app
```

VERIFY the tool names here exactly match `TOOL_REGISTRY` keys (the `test_registers_all_eight_vox_tools` test enforces this). If FastMCP rejects `.` in tool names in this SDK version (some MCP validators restrict tool-name charset), discover it now: if rejected, the plan's fallback is to register with underscore names (`vox_search_memory`) AND update `TOOL_REGISTRY` keys + the test's expectation together, documenting the change in the commit body. Check with a quick REPL before committing.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_mcp_voxagent_server.py -q -k BuildMcpServer`
Expected: PASS.

- [ ] **Step 5: (No commit yet — serve() rewrite + docstring lands with Task 2.)**

## Task 2: Rewrite `serve()` on the factory + fix docstrings

**Files:**
- Modify: `voxagent_mcp/voxagent_server.py`

- [ ] **Step 1: Rewrite `serve()`**

Replace the current `serve()` implementation with:

```python
def serve(base_url: str = DEFAULT_BASE_URL, transport: str = "stdio") -> None:
    """Start the MCP server over the given transport (default stdio).

    Builds the FastMCP server via build_mcp_server and runs it. Raises
    RuntimeError with an actionable install hint if the `mcp` SDK is not
    installed (the pure tool functions above work without it).
    """
    if _load_mcp_sdk() is None:
        print(_MCP_INSTALL_HINT)
        raise RuntimeError(_MCP_INSTALL_HINT)
    client = VoxAgentApiClient(base_url=base_url)
    app = build_mcp_server(client)
    app.run(transport=transport)
```

- [ ] **Step 2: Update the two stale docstring paragraphs**

The module docstring (top of file) and `_load_mcp_sdk`'s docstring currently claim the SDK "is not installed in this environment (by design)". That is no longer true — the SDK is now an optional extra (`pip install '.[mcp]'`). Update the module docstring's bullet about `serve()` to describe the real wiring (build_mcp_server → FastMCP tools → app.run) and that the SDK is an OPTIONAL dependency; keep the crucial naming-shadow explanation intact. Do not overclaim — pure functions remain SDK-free.

- [ ] **Step 3: Run the full MCP suite**

Run: `.venv/bin/python -m pytest tests/test_mcp_voxagent_server.py -q`
Expected: the BuildMcpServer tests pass; `TestServeWithoutSdk::test_serve_raises_clear_error_when_sdk_missing` now FAILS (SDK present → serve() no longer raises; it would try to run). That failure is fixed in Task 3.

- [ ] **Step 4: Ruff (commit at end of Task 3 to keep tests green per-commit)**

Run: `.venv/bin/ruff check voxagent_mcp/voxagent_server.py`
Expected: clean.

## Task 3: Make SDK-missing tests deterministic

**Files:**
- Modify: `tests/test_mcp_voxagent_server.py`
- Modify: `tests/test_engine_cli.py`

- [ ] **Step 1: Rewrite the module-level SDK-missing test**

Replace `TestServeWithoutSdk::test_serve_raises_clear_error_when_sdk_missing` with a monkeypatched version that forces the missing-SDK branch regardless of whether the SDK is installed:

```python
class TestServeWithoutSdk:
    def test_serve_raises_clear_error_when_sdk_missing(self, monkeypatch):
        # Force the "SDK absent" branch deterministically (the real SDK may or
        # may not be installed in a given environment).
        import voxagent_mcp.voxagent_server as srv
        monkeypatch.setattr(srv, "_load_mcp_sdk", lambda: None)
        with pytest.raises(RuntimeError, match="MCP SDK not installed"):
            srv.serve()
```

Add a companion test proving serve() builds and runs when the SDK IS present, without blocking (monkeypatch the built app's `run`):

```python
    def test_serve_builds_and_runs_when_sdk_present(self, monkeypatch):
        import voxagent_mcp.voxagent_server as srv
        if srv._load_mcp_sdk() is None:
            pytest.skip("mcp SDK not installed")
        ran = {}
        real_build = srv.build_mcp_server
        def spy_build(client, *a, **k):
            app = real_build(client, *a, **k)
            monkeypatch.setattr(app, "run", lambda *a, **k: ran.setdefault("ran", True))
            return app
        monkeypatch.setattr(srv, "build_mcp_server", spy_build)
        srv.serve()
        assert ran.get("ran") is True
```

- [ ] **Step 2: Fix the CLI serve-mcp test**

In `tests/test_engine_cli.py`, the serve-mcp test must force the missing-SDK branch (otherwise `serve()` would start a blocking server). Change it to monkeypatch `voxagent_mcp.voxagent_server._load_mcp_sdk` to return None so the CLI prints the hint and exits nonzero deterministically:

```python
    def test_serve_mcp_prints_hint_when_sdk_missing(self, capsys, monkeypatch):
        import voxagent_mcp.voxagent_server as srv
        monkeypatch.setattr(srv, "_load_mcp_sdk", lambda: None)
        with patch("sys.argv", ["vox-engine", "serve-mcp"]):
            with pytest.raises(SystemExit) as exc:
                main()
        assert exc.value.code == 1
        assert "pip install mcp" in capsys.readouterr().out
```

(Match the file's actual test-class placement, imports, and whether it uses `pytest.raises(SystemExit)` — read the current version first and preserve its assertion style; the key change is the monkeypatch so it no longer depends on the SDK being absent and never blocks.)

- [ ] **Step 3: Run both affected suites**

Run: `.venv/bin/python -m pytest tests/test_mcp_voxagent_server.py tests/test_engine_cli.py -q`
Expected: all pass (SDK-missing tests deterministic; new present-SDK test passes or skips).

- [ ] **Step 4: Ruff + commit (Tasks 1–3)**

```bash
.venv/bin/ruff check voxagent_mcp/voxagent_server.py tests/test_mcp_voxagent_server.py tests/test_engine_cli.py
git add voxagent_mcp/voxagent_server.py tests/test_mcp_voxagent_server.py tests/test_engine_cli.py
git commit -m "feat: wire serve() to real FastMCP server with per-tool schemas"
```

## Task 4: `mcp` optional extra + docs

**Files:**
- Modify: `pyproject.toml`
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: Add the optional extra**

In `pyproject.toml` `[project.optional-dependencies]`, add:

```toml
mcp = [
    "mcp>=1.0",
]
```

(Read the file first; append the key alongside the existing `asr`/`local`/`dev` extras, keeping style.)

- [ ] **Step 2: Update the docs**

In `docs/demos/mobile-killer-workflow.md`, find the MCP section (it currently notes `serve-mcp` requires the SDK / is a stub). Update it to: install with `.venv/bin/pip install '.[mcp]'` (or `pip install mcp`), then `vox-engine serve-mcp` starts a stdio MCP server exposing the 8 `vox.*` tools (list them or point to `TOOL_REGISTRY`); an MCP client (Claude/Codex/Cursor) can then call `vox.search_memory` etc. Keep it accurate — stdio transport, tools are read/bounded.

- [ ] **Step 3: Verify + commit**

```bash
.venv/bin/python -c "import tomllib; tomllib.load(open('pyproject.toml','rb')); print('pyproject OK')"
git add pyproject.toml docs/demos/mobile-killer-workflow.md
git commit -m "feat: add mcp optional extra and document functional serve-mcp"
```

---

## Self-Review

**Spec coverage:** master brief §12 (MCP is strategically important, tools must be bounded/permission-filtered, first-class agent surface) + CLAUDE_BUILD_INSTRUCTIONS §8 (MCP min tools, structured dict outputs, bounded) → the pure functions already satisfy bounds; this slice makes them actually reachable over the protocol. The original "do NOT add mcp as a dependency" constraint existed only to avoid the `mcp/` name shadow — now resolved by the `voxagent_mcp` rename, so an OPTIONAL `mcp` extra is the correct, spirit-preserving way to ship it (default install stays SDK-free). Out of scope: SSE/HTTP transports, auth, tool-level permission scoping beyond what the engine already enforces.

**Placeholder scan:** none; the two SDK-API discovery points (call_tool return shape, dotted tool-name acceptance) have explicit REPL-verify instructions with documented fallbacks.

**Type consistency:** wrapper signatures mirror each pure function's params minus `client`; `build_mcp_server(client)` used by both `serve()` (Task 2) and tests (Task 1/3); tool names in wrappers == `TOOL_REGISTRY` keys (asserted by test).

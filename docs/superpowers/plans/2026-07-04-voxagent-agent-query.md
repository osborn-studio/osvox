# VOXAGENT Agent Query Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the MVP "ask an agent" loop — `POST /v1/agents/query` returns a memory-grounded, cited answer (not a stub), plus `GET /v1/agents/context/recent` for bounded recent context; exposed through contracts + gateway and wired into the web console's Agents view (replacing its stub).

**Architecture:** A pluggable answerer behind a seam, exactly like the ASR adapter (mock-first, real behind a flag): `get_answerer()` selects `MockAnswerer` by default (deterministic extractive synthesis over matched memory nodes — real, grounded, cited, testable) and a real LLM/orchestrator-backed answerer plugs in later via `VOXAGENT_ANSWERER` without touching the endpoint. Query context is memory-ID-bounded per the master brief (§: "Task request references memory IDs rather than copying unbounded transcript text"): the endpoint resolves either explicit `nodeIds` or a bounded `search_memory(query, limit)`, never dumps raw transcript. New camelCase contracts back the gateway routes; the web console consumes them through its typed client.

**Tech Stack:** Python 3.14 (FastAPI, pytest), Zod + node:test (contracts/gateway), Vite/React (web console).

**Environment facts:** the tree is clean and contracts are canonical (the abandoned workspaceId edits were reverted) — this slice may freely add contracts + gateway files. Legacy `GET /v1/agents` and `GET /v1/agents/{agent_id}` already exist; the new `POST /v1/agents/query` (different method) and `GET /v1/agents/context/recent` (two path segments vs the one-segment `{agent_id}`) do not collide, but register them adjacent to the legacy agents routes for locality. Repo methods available on both backends: `search_memory(query, limit)`, `get_node(id)`, `list_recent_nodes(days, limit)`.

**Binding conventions:** camelCase responses; both-backend parity via the parametrized `client` fixture; TS tests node:test + assert/strict; after editing `packages/contracts` run `npm --prefix packages/contracts run build`; ruff clean; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A`.

---

## File Structure

Create:
- `engine/agent_answerer.py` — `AnswererAdapter` protocol, `MockAnswerer`, `get_answerer` registry.
- `tests/test_engine_agent_answerer.py` — answerer unit tests.
- `packages/contracts/src/agent.ts` — agent query/answer/recent-context schemas.
- `services/api-ts/src/routes/agents-query.ts` — gateway routes.

Modify:
- `engine/server.py` — `POST /v1/agents/query`, `GET /v1/agents/context/recent`.
- `tests/test_voice_memory_contract_flow.py` — agent-query flow tests.
- `packages/contracts/src/index.ts` — export `./agent.js`.
- `services/api-ts/src/app.ts` — register the new routes.
- `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` — contract + route tests.
- `apps/web-console/src/api/client.ts`, `src/api/client.test.ts`, `src/views/AgentsView.tsx` — consume the query endpoint.
- `docs/demos/mobile-killer-workflow.md` — document the agent query loop.

---

## Task 1: Answerer adapter (mock-first seam)

**Files:**
- Create: `engine/agent_answerer.py`, `tests/test_engine_agent_answerer.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_engine_agent_answerer.py`:

```python
"""Tests for engine.agent_answerer — the pluggable answer seam."""

import pytest

from engine.agent_answerer import MockAnswerer, get_answerer


def _node(nid, title, body, ntype="DECISION"):
    return {"id": nid, "title": title, "body": body, "type": ntype}


class TestMockAnswerer:
    def test_name(self):
        assert MockAnswerer().name == "mock"

    def test_deterministic(self):
        nodes = [_node("mem_1", "Launch in Japan", "We will launch in July.")]
        a = MockAnswerer().answer("japan launch", nodes)
        b = MockAnswerer().answer("japan launch", nodes)
        assert a == b
        assert isinstance(a, str) and a

    def test_grounded_in_context(self):
        nodes = [_node("mem_1", "Launch in Japan", "We will launch in July.")]
        answer = MockAnswerer().answer("when do we launch", nodes)
        # references the actual matched memory (title or body), not a canned stub
        assert "Launch in Japan" in answer or "July" in answer

    def test_no_context(self):
        answer = MockAnswerer().answer("anything", [])
        assert "no" in answer.lower() or "0" in answer  # signals empty, no crash


class TestRegistry:
    def test_default_is_mock(self, monkeypatch):
        monkeypatch.delenv("VOXAGENT_ANSWERER", raising=False)
        assert get_answerer().name == "mock"

    def test_env_selection(self, monkeypatch):
        monkeypatch.setenv("VOXAGENT_ANSWERER", "mock")
        assert get_answerer().name == "mock"

    def test_unknown_raises(self):
        with pytest.raises(ValueError, match="unknown answerer"):
            get_answerer("does-not-exist")
```

- [ ] **Step 2: Run to verify fail**

Run: `.venv/bin/python -m pytest tests/test_engine_agent_answerer.py -q`
Expected: FAIL (`ModuleNotFoundError: engine.agent_answerer`).

- [ ] **Step 3: Implement `engine/agent_answerer.py`**

```python
"""Pluggable answer seam for the agent-query endpoint.

Mirrors engine.asr: a Protocol + a deterministic mock (default) + an
env-selected registry (VOXAGENT_ANSWERER). The mock produces a real,
grounded, cited answer by synthesizing over the matched memory nodes — no
LLM required, fully deterministic for tests. A real LLM/orchestrator-backed
answerer plugs in behind this same seam later without touching the endpoint.
"""

from __future__ import annotations

import os
from typing import Protocol

_PREVIEW_CHARS = 200
_ALSO_LIMIT = 3


class AnswererAdapter(Protocol):
    name: str

    def answer(self, query: str, context_nodes: list[dict]) -> str:
        """Return a natural-language answer grounded in the context nodes."""
        ...


class MockAnswerer:
    """Deterministic extractive answerer over the matched memory nodes."""

    name = "mock"

    def answer(self, query: str, context_nodes: list[dict]) -> str:
        if not context_nodes:
            return f"No memory found for “{query}”."
        lead = context_nodes[0]
        title = lead.get("title") or ""
        body = (lead.get("body") or "")[:_PREVIEW_CHARS]
        answer = f"Based on {len(context_nodes)} memory item(s) for “{query}”: {title} — {body}"
        others = [n.get("title") or "" for n in context_nodes[1:1 + _ALSO_LIMIT]]
        others = [t for t in others if t]
        if others:
            answer += f" (also: {', '.join(others)})"
        return answer


_ANSWERER_FACTORIES = {
    "mock": MockAnswerer,
}


def get_answerer(name: str | None = None) -> AnswererAdapter:
    resolved = name or os.environ.get("VOXAGENT_ANSWERER", "mock")
    try:
        return _ANSWERER_FACTORIES[resolved]()
    except KeyError:
        raise ValueError(
            f"unknown answerer: {resolved!r} (available: {sorted(_ANSWERER_FACTORIES)})"
        ) from None
```

- [ ] **Step 4: Run to verify pass**

Run: `.venv/bin/python -m pytest tests/test_engine_agent_answerer.py -q`
Expected: 7 passed.

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/agent_answerer.py tests/test_engine_agent_answerer.py
git add engine/agent_answerer.py tests/test_engine_agent_answerer.py
git commit -m "feat: add pluggable agent answerer seam with deterministic mock"
```

## Task 2: Agent query + recent-context endpoints

**Files:**
- Modify: `engine/server.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_voice_memory_contract_flow.py` (parametrized both backends):

```python
class TestAgentQuery:
    def _node(self, client, title, body, ntype="DECISION"):
        return client.post("/v1/memory/nodes", json={
            "type": ntype, "title": title, "body": body, "tags": [],
            "confidence": 0.9, "workspaceId": "ws_test", "sourceSessionId": None,
        }).json()

    def test_query_returns_grounded_cited_answer(self, client):
        node = self._node(client, "Launch in Japan", "We will launch in July.")
        r = client.post("/v1/agents/query", json={"query": "japan launch"})
        assert r.status_code == 200
        body = r.json()
        assert body["query"] == "japan launch"
        assert body["answerer"] == "mock"
        assert node["id"] in body["contextNodeIds"]
        assert any(c["id"] == node["id"] for c in body["citations"])
        assert body["answer"]  # non-empty grounded answer

    def test_query_with_explicit_node_ids(self, client):
        a = self._node(client, "Alpha decision", "alpha body")
        self._node(client, "Beta decision", "beta body")
        r = client.post("/v1/agents/query", json={"query": "anything", "nodeIds": [a["id"]]})
        body = r.json()
        assert body["contextNodeIds"] == [a["id"]]

    def test_query_empty_query_400(self, client):
        assert client.post("/v1/agents/query", json={"query": "   "}).status_code == 400

    def test_query_no_matches_returns_empty_context(self, client):
        r = client.post("/v1/agents/query", json={"query": "zzz-nomatch"})
        body = r.json()
        assert body["contextNodeIds"] == []
        assert body["answer"]  # still a (no-memory) answer, not a crash

    def test_recent_context(self, client):
        node = self._node(client, "Recent decision", "body")
        r = client.get("/v1/agents/context/recent")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] >= 1
        assert any(n["id"] == node["id"] for n in body["nodes"])
        # bounded: nodes carry id/title/type/createdAt only, not full body
        for n in body["nodes"]:
            assert set(n.keys()) == {"id", "title", "type", "createdAt"}
```

- [ ] **Step 2: Run to verify fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k AgentQuery`
Expected: FAIL (routes 404/405) — both params.

- [ ] **Step 3: Implement the endpoints**

In `engine/server.py`: add `from .agent_answerer import get_answerer` near the other engine imports. Add, right after the legacy `GET /v1/agents/{agent_id}` route (or adjacent to the VOXAGENT memory section — anywhere the `voice_memory_repo` global is in scope):

```python
@app.post("/v1/agents/query")
async def agent_query(payload: dict):
    query = (payload.get("query") or "").strip()
    if not query:
        raise HTTPException(400, "query is required")
    node_ids = payload.get("nodeIds")
    if node_ids:
        nodes = []
        for nid in node_ids:
            node = voice_memory_repo.get_node(nid)
            if node:
                nodes.append(node)
    else:
        limit = payload.get("limit", 5)
        nodes = [r["node"] for r in voice_memory_repo.search_memory(query, limit=limit)["results"]]
    answerer = get_answerer(payload.get("answerer"))
    return {
        "query": query,
        "answer": answerer.answer(query, nodes),
        "answerer": answerer.name,
        "citations": [
            {"id": n["id"], "title": n.get("title"), "type": n.get("type")} for n in nodes
        ],
        "contextNodeIds": [n["id"] for n in nodes],
    }


@app.get("/v1/agents/context/recent")
async def agent_recent_context(days: int = 7, limit: int = 20):
    nodes = voice_memory_repo.list_recent_nodes(days=days, limit=limit)
    return {
        "days": days,
        "count": len(nodes),
        "nodes": [
            {"id": n["id"], "title": n.get("title"), "type": n.get("type"), "createdAt": n.get("createdAt")}
            for n in nodes
        ],
    }
```

- [ ] **Step 4: Run to verify pass + full flow suite**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q`
Expected: all pass (both backends).

- [ ] **Step 5: Ruff + commit**

```bash
.venv/bin/ruff check engine/server.py tests/test_voice_memory_contract_flow.py
git add engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add agent query and recent-context endpoints"
```

## Task 3: Contracts for agent query

**Files:**
- Create: `packages/contracts/src/agent.ts`
- Modify: `packages/contracts/src/index.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Write failing contract tests**

Append to `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` (node:test style — read the file's imports/style first):

```ts
import { agentAnswerSchema, agentRecentContextSchema } from "@voxlog/contracts";

test("parses an agent answer", () => {
  const parsed = agentAnswerSchema.parse({
    query: "japan launch",
    answer: "Based on 1 memory item...",
    answerer: "mock",
    citations: [{ id: "mem_1", title: "Launch in Japan", type: "DECISION" }],
    contextNodeIds: ["mem_1"]
  });
  assert.equal(parsed.citations[0].id, "mem_1");
});

test("parses recent agent context", () => {
  const parsed = agentRecentContextSchema.parse({
    days: 7,
    count: 1,
    nodes: [{ id: "mem_1", title: "T", type: "DECISION", createdAt: "t" }]
  });
  assert.equal(parsed.nodes.length, 1);
});
```

- [ ] **Step 2: Run to verify fail**

Run: `npm --prefix services/api-ts test`
Expected: the two new tests FAIL (schemas not exported); existing green.

- [ ] **Step 3: Create `packages/contracts/src/agent.ts`**

```ts
import { z } from "zod";

export const agentQueryRequestSchema = z.object({
  query: z.string().min(1),
  nodeIds: z.array(z.string().min(1)).optional(),
  limit: z.number().int().positive().optional(),
  answerer: z.string().min(1).optional()
});

export const agentCitationSchema = z.object({
  id: z.string().min(1),
  title: z.string().nullable(),
  type: z.string().nullable()
});

export const agentAnswerSchema = z.object({
  query: z.string(),
  answer: z.string(),
  answerer: z.string().min(1),
  citations: z.array(agentCitationSchema),
  contextNodeIds: z.array(z.string().min(1))
});

export const agentRecentContextNodeSchema = z.object({
  id: z.string().min(1),
  title: z.string().nullable(),
  type: z.string().nullable(),
  createdAt: z.string()
});

export const agentRecentContextSchema = z.object({
  days: z.number().int().nonnegative(),
  count: z.number().int().nonnegative(),
  nodes: z.array(agentRecentContextNodeSchema)
});

export type AgentQueryRequest = z.infer<typeof agentQueryRequestSchema>;
export type AgentAnswer = z.infer<typeof agentAnswerSchema>;
export type AgentRecentContext = z.infer<typeof agentRecentContextSchema>;
```

Add `export * from "./agent.js";` to `packages/contracts/src/index.ts`. Then `npm --prefix packages/contracts run build`.

- [ ] **Step 4: Run to verify pass**

Run: `npm --prefix packages/contracts run check && npm --prefix services/api-ts test`
Expected: contracts typecheck clean; all api-ts tests pass (existing + 2 new).

- [ ] **Step 5: Commit**

```bash
git add packages/contracts/src/agent.ts packages/contracts/src/index.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add agent query contracts"
```

## Task 4: Gateway routes

**Files:**
- Create: `services/api-ts/src/routes/agents-query.ts`
- Modify: `services/api-ts/src/app.ts`
- Test: `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`

- [ ] **Step 1: Write failing route tests**

Extend the mobile mock client + add tests (read the existing fake-client/route-test pattern first and match it):

- add to the fake `postJsonToPython`: for `/v1/agents/query` return a valid agentAnswer object.
- add to the fake `getJsonFromPython`: for a path starting `/v1/agents/context/recent` return a valid agentRecentContext object.
- tests: `POST /v1/agents/query` (payload `{query:"x"}`) → 200 with `answerer:"mock"`; `GET /v1/agents/context/recent` → 200 with `count`.

- [ ] **Step 2: Run to verify fail**

Run: `npm --prefix services/api-ts test`
Expected: new route tests FAIL (routes unregistered).

- [ ] **Step 3: Create `services/api-ts/src/routes/agents-query.ts`**

Follow the house pattern (see `routes/memory.ts`): default `client = pythonBackendClient`.

```ts
import type { FastifyInstance } from "fastify";
import { agentAnswerSchema, agentRecentContextSchema } from "@voxlog/contracts";
import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerAgentQueryRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.post("/v1/agents/query", async (request) => {
    const json = await client.postJsonToPython("/v1/agents/query", request.body);
    return agentAnswerSchema.parse(json);
  });

  app.get("/v1/agents/context/recent", async (request) => {
    const query = request.query as Record<string, string | undefined>;
    const days = query.days || "7";
    const limit = query.limit || "20";
    const json = await client.getJsonFromPython(
      `/v1/agents/context/recent?days=${encodeURIComponent(days)}&limit=${encodeURIComponent(limit)}`
    );
    return agentRecentContextSchema.parse(json);
  });
}
```

Register in `services/api-ts/src/app.ts` after the other `register*Routes(app, client)` calls.

- [ ] **Step 4: Run to verify pass**

Run: `npm --prefix services/api-ts run check && npm --prefix services/api-ts test`
Expected: typecheck clean; all pass.

- [ ] **Step 5: Commit**

```bash
git add services/api-ts/src/routes/agents-query.ts services/api-ts/src/app.ts services/api-ts/src/test/voxagent-mobile-contracts.test.ts
git commit -m "feat: add agent query gateway routes"
```

## Task 5: Web console — wire the Agents view

**Files:**
- Modify: `apps/web-console/src/api/client.ts`, `src/api/client.test.ts`, `src/views/AgentsView.tsx`

- [ ] **Step 1: Add client methods + failing test**

In `apps/web-console/src/api/client.ts`, import `agentAnswerSchema` and `agentRecentContextSchema` from `@voxlog/contracts` and add to `createClient`:

```ts
    askAgent: (query: string, opts?: { nodeIds?: string[]; limit?: number }) =>
      safePost(base, "/v1/agents/query", { query, ...opts }, agentAnswerSchema,
        () => ({ query, answer: "(offline) engine unreachable — no answer.", answerer: "mock", citations: [], contextNodeIds: [] }), timeoutMs),
    getAgentContext: (days = 7, limit = 20) =>
      safeGet(base, `/v1/agents/context/recent?days=${days}&limit=${limit}`, agentRecentContextSchema,
        () => ({ days, count: 0, nodes: [] }), timeoutMs),
```

Add a `safePost` helper mirroring `safeGet` but with `method: "POST"`, `headers: {"content-type":"application/json"}`, `body: JSON.stringify(payload)` (same AbortController timeout + fallback + `z.output<S>` generic). Add a client test: stub fetch to return a valid agentAnswer and assert `askAgent("x")` parses; stub a throw and assert the fallback answer is returned.

- [ ] **Step 2: Run to verify fail then pass**

Run: `npm --prefix apps/web-console test`
Expected: FAIL first (askAgent undefined), then PASS after implementing.

- [ ] **Step 3: Wire AgentsView**

Replace the stubbed submit in `apps/web-console/src/views/AgentsView.tsx`: on submit, call `client.askAgent(query)`, show a loading state, then render the returned `answer` plus a citations list (title + type badge, id). Keep the suggested-prompt chips (fill input) and the MCP status row. Remove the "not wired up" stub copy now that it IS wired. Handle the empty-citations case gracefully. Keep the token-balance line and Recent-context preview (switch the preview to `client.getAgentContext()` if desired, or leave `getRecent()` — pick one, be consistent).

- [ ] **Step 4: Gate**

Run:
```bash
npm --prefix packages/contracts run build
npm --prefix apps/web-console run typecheck
npm --prefix apps/web-console test
npm --prefix apps/web-console run build
```
Expected: all clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web-console/src/api/client.ts apps/web-console/src/api/client.test.ts apps/web-console/src/views/AgentsView.tsx
git commit -m "feat: wire web console agents view to the query endpoint"
```

## Task 6: Docs

**Files:**
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: Document the agent query loop**

Add a section (after the MCP section, matching tone): `POST /v1/agents/query` with `{"query":"Japan launch"}` returns a grounded, cited answer over the seeded memory; `GET /v1/agents/context/recent` returns bounded recent context; the answerer is `mock` by default (deterministic, memory-grounded) with a real LLM answerer selectable via `VOXAGENT_ANSWERER`; the web console Agents tab drives the same endpoint. Include a curl example.

- [ ] **Step 2: Commit**

```bash
git add docs/demos/mobile-killer-workflow.md
git commit -m "docs: document the agent query loop"
```

---

## Self-Review

**Spec coverage:** master brief §11.3 Agent API (`POST /v1/agents/query`, `GET /v1/agents/context/recent`) → Tasks 2–4; "bounded, permission-filtered, reference memory IDs not raw transcript" → the endpoint returns citations + contextNodeIds and the recent-context nodes carry id/title/type/createdAt only (no body) → asserted in tests; "mock-first, real behind a seam" (the codebase's established ASR-adapter discipline) → Task 1's `get_answerer`. The Agents-view stub called out in the web-console slice is now replaced with a real call → Task 5. Out of scope: real LLM/orchestrator answerer implementation (seam is ready; `VOXAGENT_ANSWERER` selects it), MCP `vox.ask` tool, mobile (Expo) wiring, multi-turn conversation, auth/permission scoping beyond current single-scope.

**Placeholder scan:** none; all code is complete. The answerer's real-LLM variant is a deliberate future seam, not a placeholder — the default mock returns a genuine grounded answer.

**Type consistency:** `get_answerer(name)` (Task 1) consumed by the endpoint (Task 2); response shape `{query, answer, answerer, citations:[{id,title,type}], contextNodeIds}` matches `agentAnswerSchema` (Task 3) parsed by the gateway (Task 4) and the web client (Task 5); `agentRecentContextSchema` shape `{days,count,nodes:[{id,title,type,createdAt}]}` matches the endpoint's recent-context response exactly; `askAgent`/`getAgentContext` client method names (Task 5) are self-consistent.

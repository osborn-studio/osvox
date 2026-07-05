# VOXAGENT Admin Audit Log Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** The first concrete enterprise-admin surface (master brief §18): a VOXAGENT audit log that records key actions (capture session created, memory node created, agent query, device paired, audio uploaded) and exposes them via `GET /v1/admin/audit-events`, through contracts + gateway.

**Architecture:** A lightweight in-memory `VoiceAuditLog` module global in `engine/server.py` (mirrors the existing `token_ledger` pattern — resettable per-test), appended to from the VOXAGENT endpoints. A read-only bounded admin endpoint returns events newest-first. New camelCase contract + gateway route back it. No web/mobile client changes (the web AdminView wiring is deferred — a parallel session owns `apps/web-console/src/api/client.ts`).

**Tech Stack:** Python 3.14 (FastAPI, pytest), Zod + node:test (contracts/gateway).

**Binding conventions:** camelCase responses; ruff clean; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A`. **Do NOT touch `apps/web-console/**` or `mobile/**` (a parallel session owns those client files).** Do NOT touch `packages/contracts/src/{capture,memory-node,device,token-ledger,agent}.ts` beyond `index.ts`.

---

## File Structure

Create:
- `engine/voice_audit.py` — `VoiceAuditLog` recorder.
- `packages/contracts/src/admin.ts` — audit event schemas.
- `services/api-ts/src/routes/admin.ts` — gateway route.

Modify:
- `engine/server.py` — instantiate `voice_audit_log`, record into 5 endpoints, add `GET /v1/admin/audit-events`.
- `tests/test_voice_memory_contract_flow.py` — reset `voice_audit_log` in the `client` fixture; audit flow tests.
- `packages/contracts/src/index.ts` — export `./admin.js`.
- `services/api-ts/src/app.ts` — register admin routes.
- `services/api-ts/src/test/voxagent-mobile-contracts.test.ts` — contract + route tests.

---

## Task 1: `VoiceAuditLog` recorder

**Files:** Create `engine/voice_audit.py`; test in `tests/test_voice_memory_contract_flow.py`.

- [ ] **Step 1: failing tests** — append to `tests/test_voice_memory_contract_flow.py`:

```python
class TestAuditRecorder:
    def test_record_and_list_newest_first(self):
        from engine.voice_audit import VoiceAuditLog
        log = VoiceAuditLog()
        a = log.record("capture.session.created", actor_id="u", workspace_id="ws", target_id="cap_1")
        b = log.record("memory.node.created", target_id="mem_1", metadata={"type": "DECISION"})
        assert a["id"].startswith("aud_")
        assert set(a.keys()) >= {"id", "action", "actorId", "workspaceId", "targetId", "metadata", "createdAt"}
        events = log.list_events()
        assert [e["action"] for e in events] == ["memory.node.created", "capture.session.created"]  # newest first
        assert events[0]["metadata"] == {"type": "DECISION"}

    def test_list_limit(self):
        from engine.voice_audit import VoiceAuditLog
        log = VoiceAuditLog()
        for i in range(5):
            log.record("x", target_id=str(i))
        assert len(log.list_events(limit=2)) == 2
```

- [ ] **Step 2: run → fail** `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k AuditRecorder`

- [ ] **Step 3: implement `engine/voice_audit.py`**

```python
"""In-memory VOXAGENT audit log (enterprise audit surface, master brief §18).

Mirrors the TokenLedger pattern: a module-global instance in engine.server,
resettable per-test. Records bounded, structured events; never stores raw
transcript or unbounded text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class VoiceAuditLog:
    events: list = field(default_factory=list)

    def record(
        self,
        action: str,
        actor_id: str | None = None,
        workspace_id: str | None = None,
        target_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict:
        event = {
            "id": f"aud_{uuid4().hex[:12]}",
            "action": action,
            "actorId": actor_id,
            "workspaceId": workspace_id,
            "targetId": target_id,
            "metadata": metadata or {},
            "createdAt": _now_iso(),
        }
        self.events.append(event)
        return event

    def list_events(self, limit: int = 50) -> list:
        return list(reversed(self.events))[:limit]
```

- [ ] **Step 4: run → pass**; **Step 5:** ruff + commit `feat: add voice audit log recorder`.

## Task 2: Wire recording + admin endpoint

**Files:** Modify `engine/server.py`; test in `tests/test_voice_memory_contract_flow.py`.

- [ ] **Step 1: failing flow tests** — append a class (uses the parametrized `client` fixture; NOTE Step 3 adds the fixture reset):

```python
class TestAuditEndpoint:
    def test_actions_are_audited(self, client):
        session = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        client.post("/v1/memory/nodes", json={
            "type": "DECISION", "title": "T", "body": "b", "tags": [],
            "confidence": 0.9, "workspaceId": "ws_1", "sourceSessionId": None,
        })
        client.post("/v1/agents/query", json={"query": "t"})
        events = client.get("/v1/admin/audit-events").json()
        actions = [e["action"] for e in events]
        assert "capture.session.created" in actions
        assert "memory.node.created" in actions
        assert "agent.query" in actions
        # newest-first: the agent query (last action) is at or near the top
        assert events[0]["action"] == "agent.query"
        # bounded event shape — no raw transcript / unbounded text
        for e in events:
            assert set(e.keys()) == {"id", "action", "actorId", "workspaceId", "targetId", "metadata", "createdAt"}

    def test_audit_events_limit(self, client):
        for _ in range(4):
            client.post("/v1/capture/sessions", json=SESSION_PAYLOAD)
        assert len(client.get("/v1/admin/audit-events?limit=2").json()) == 2

    def test_capture_session_audit_targets_the_session(self, client):
        session = client.post("/v1/capture/sessions", json=SESSION_PAYLOAD).json()
        events = client.get("/v1/admin/audit-events").json()
        created = [e for e in events if e["action"] == "capture.session.created"]
        assert created and created[0]["targetId"] == session["id"]
        assert created[0]["workspaceId"] == SESSION_PAYLOAD["workspaceId"]
```

- [ ] **Step 2: run → fail** (endpoint 404).

- [ ] **Step 3: implement in `engine/server.py`**
  - `from .voice_audit import VoiceAuditLog` next to the other imports.
  - Near `token_ledger = TokenLedger()`: `voice_audit_log = VoiceAuditLog()`.
  - Record calls (use the module global `voice_audit_log`):
    - in `create_capture_session`, after creating: `voice_audit_log.record("capture.session.created", actor_id=session.get("ownerUserId"), workspace_id=session.get("workspaceId"), target_id=session["id"])`
    - in `add_memory_node` handler, after creating: `voice_audit_log.record("memory.node.created", workspace_id=node.get("workspaceId"), target_id=node["id"], metadata={"type": node.get("type")})`
    - in `agent_query`, before returning: `voice_audit_log.record("agent.query", target_id=None, metadata={"query": query, "citations": len(nodes)})`
    - in `pair_device`, after pairing: `voice_audit_log.record("device.paired", actor_id=..., workspace_id=..., target_id=device["id"])` (use the fields available in that handler; read it first)
    - in `upload_capture_audio`, after saving: `voice_audit_log.record("capture.audio.uploaded", target_id=session_id, metadata={"bytes": len(data)})`
  - New endpoint (place it in the VOXAGENT section; `/v1/admin/audit-events` has no collision):

```python
@app.get("/v1/admin/audit-events")
async def list_audit_events(limit: int = 50):
    return voice_audit_log.list_events(limit=limit)
```

- [ ] **Step 4: reset the audit log in the `client` fixture** — add `server.voice_audit_log = VoiceAuditLog()` alongside the other rebinds in the `client` fixture (import `VoiceAuditLog` at the top of the test file). This keeps each test isolated.

- [ ] **Step 5: run** `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q` → all pass (both backends). **Step 6:** ruff + commit `feat: audit voxagent actions and expose GET /v1/admin/audit-events`.

## Task 3: Contract + gateway

**Files:** Create `packages/contracts/src/admin.ts`, `services/api-ts/src/routes/admin.ts`; modify `packages/contracts/src/index.ts`, `services/api-ts/src/app.ts`, `services/api-ts/src/test/voxagent-mobile-contracts.test.ts`.

- [ ] **Step 1: failing contract + route tests** (node:test) — append to the api-ts test file:

```ts
import { auditEventListSchema } from "@voxlog/contracts";

test("parses an audit event list", () => {
  const parsed = auditEventListSchema.parse([
    { id: "aud_1", action: "agent.query", actorId: null, workspaceId: "ws",
      targetId: null, metadata: { query: "x" }, createdAt: "t" }
  ]);
  assert.equal(parsed[0].action, "agent.query");
});
```
Plus a route test: extend the mobile mock client's `getJsonFromPython` with a branch for `/v1/admin/audit-events` returning a valid list, and assert `GET /v1/admin/audit-events` → 200 with the event.

- [ ] **Step 2: run → fail** `npm --prefix services/api-ts test`.

- [ ] **Step 3: create `packages/contracts/src/admin.ts`**

```ts
import { z } from "zod";

export const auditEventSchema = z.object({
  id: z.string().min(1),
  action: z.string().min(1),
  actorId: z.string().nullable(),
  workspaceId: z.string().nullable(),
  targetId: z.string().nullable(),
  metadata: z.record(z.string(), z.unknown()),
  createdAt: z.string().min(1)
});

export const auditEventListSchema = z.array(auditEventSchema);

export type AuditEvent = z.infer<typeof auditEventSchema>;
```

Add `export * from "./admin.js";` to `index.ts`; `npm --prefix packages/contracts run build`.

- [ ] **Step 4: create `services/api-ts/src/routes/admin.ts`** (house pattern, mirror `routes/tokens.ts`):

```ts
import type { FastifyInstance } from "fastify";
import { auditEventListSchema } from "@voxlog/contracts";
import { pythonBackendClient, type BackendClient } from "../lib/backend-client.js";

export async function registerAdminRoutes(
  app: FastifyInstance,
  client: BackendClient = pythonBackendClient
) {
  app.get("/v1/admin/audit-events", async (request) => {
    const query = request.query as Record<string, string | undefined>;
    const limit = query.limit || "50";
    const json = await client.getJsonFromPython(
      `/v1/admin/audit-events?limit=${encodeURIComponent(limit)}`
    );
    return auditEventListSchema.parse(json);
  });
}
```

Register in `services/api-ts/src/app.ts` (import + `await registerAdminRoutes(app, client);` after the others).

- [ ] **Step 5: run** `npm --prefix packages/contracts run check && npm --prefix services/api-ts run check && npm --prefix services/api-ts test` → all pass. **Step 6:** commit `feat: add admin audit-events contract and gateway route`.

## Task 4: Docs

- [ ] Add a short "Admin audit log" note to `docs/demos/mobile-killer-workflow.md` (curl `GET /v1/admin/audit-events`, what actions are recorded, bounded/no-transcript). Commit `docs: document the admin audit log`.

---

## Self-Review

**Spec coverage:** master brief §18 (enterprise audit: recording creation, memory, agent context, device pairing, export) → Tasks 1–2 record capture/memory/agent/device/upload actions; §11.6 admin API (`GET /v1/admin/audit-events`) → Task 2/3. Out of scope: users/roles/retention/model-policy endpoints (no engine backing yet — honest placeholders remain in the web AdminView), SQLite persistence for the audit log (in-memory like the token ledger; note it), web AdminView wiring (parallel session owns the client).

**Placeholder scan:** none; all code complete.

**Type consistency:** `record(action, actor_id, workspace_id, target_id, metadata)` → dict keys `actorId/workspaceId/targetId/metadata/createdAt` match `auditEventSchema` (Task 3) parsed by the gateway; `list_events(limit)` shape matches the endpoint and `auditEventListSchema`.

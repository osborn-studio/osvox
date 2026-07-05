# VOXAGENT Web Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The last Phase-1 surface — a web console (`apps/web-console`, Vite + React + TS) that consumes the shared `@voxlog/contracts` package directly and gives Sessions / Memory / Agents views against the running engine, with a `GET /v1/capture/sessions` list endpoint added to back the Sessions view.

**Architecture:** New npm-workspace app under `apps/` (the monorepo already lists `apps/desktop-tauri`, `packages/contracts`, `services/api-ts` in root `workspaces`). Unlike the mobile shell (which duplicated types), the web console **imports the real Zod schemas/types from `@voxlog/contracts`** — single source of truth, per the product owner's directive. A typed fetch client hits the engine REST API (default `http://127.0.0.1:18900`) with an AbortController timeout and typed mock fallback so the UI renders standalone. Hand-rolled tab navigation (no router lib), consistent with the mobile shell. A small engine addition (`list_sessions` on both repos + `GET /v1/capture/sessions`) backs the Sessions view; it returns the already-existing `captureSessionListSchema`, so no contract change.

**Tech Stack:** Vite 8, React 18, TypeScript (strict), vitest, `@voxlog/contracts` (workspace), FastAPI (engine list endpoint), pytest.

**Environment facts:** monorepo root `package.json` has `"workspaces": ["apps/desktop-tauri","packages/contracts","services/api-ts"]`. `@voxlog/contracts` builds to `dist/` (ESM; `exports["."]` → `./dist/index.js`, types `./dist/index.d.ts`) — run `npm --prefix packages/contracts run build` before typechecking the web app. `captureSessionListSchema` is already exported from `@voxlog/contracts`. Engine endpoints backing the views (all live): `GET /v1/capture/sessions/:id`, `/transcript-segments`, `/summary`, `/v1/memory/search|recent|action-items`, `/v1/tokens/balance`.

**Binding conventions:** TypeScript strict; typecheck + build are the web gates (no browser run required this pass); Python engine tests run on both backends via the parametrized fixture; ruff clean; conventional commits + trailing `Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>`; never `git add -A`. (The earlier shared-tree contract contention is resolved — the abandoned workspaceId edits were reverted; the tree is clean.)

---

## File Structure

Create (web app):
- `apps/web-console/package.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.node.json`, `index.html`, `.gitignore`
- `apps/web-console/src/main.tsx`, `src/App.tsx`, `src/theme.css`
- `apps/web-console/src/api/client.ts`, `src/api/client.test.ts`
- `apps/web-console/src/views/SessionsView.tsx`, `src/views/MemoryView.tsx`, `src/views/AgentsView.tsx`
- `apps/web-console/README.md`

Modify:
- root `package.json` — add `apps/web-console` to `workspaces`.
- `engine/voice_memory.py`, `engine/voice_memory_sqlite.py` — `list_sessions()`.
- `engine/server.py` — `GET /v1/capture/sessions`.
- `tests/test_voice_memory_contract_flow.py` — list-sessions tests.
- `docs/demos/mobile-killer-workflow.md` — mention the web console.

---

## Task 1: Engine `list_sessions` + `GET /v1/capture/sessions`

**Files:**
- Modify: `engine/voice_memory.py`, `engine/voice_memory_sqlite.py`, `engine/server.py`
- Test: `tests/test_voice_memory_contract_flow.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_voice_memory_contract_flow.py` (parametrized `client` → both backends):

```python
class TestListSessions:
    def _mk(self, client, title):
        return client.post("/v1/capture/sessions", json={
            "workspaceId": "ws_test", "ownerUserId": "user_test",
            "source": "MOBILE", "mode": "MEETING", "title": title,
            "languageHints": [], "privacyLevel": "PERSONAL",
            "consentState": "GRANTED", "deviceIds": [], "localOnlyUntilSync": False,
        }).json()

    def test_list_sessions_empty(self, client):
        assert client.get("/v1/capture/sessions").json() == []

    def test_list_sessions_returns_created_sessions(self, client):
        a = self._mk(client, "A")
        b = self._mk(client, "B")
        listed = client.get("/v1/capture/sessions").json()
        assert {s["id"] for s in listed} == {a["id"], b["id"]}
        # newest first
        assert listed[0]["id"] == b["id"]
        # each item has the capture-session required keys
        for s in listed:
            for key in ("id", "workspaceId", "ownerUserId", "source", "mode",
                        "status", "startedAt", "createdAt"):
                assert key in s

    def test_list_sessions_limit(self, client):
        for i in range(3):
            self._mk(client, f"S{i}")
        listed = client.get("/v1/capture/sessions?limit=2").json()
        assert len(listed) == 2
```

- [ ] **Step 2: Run to verify fail**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q -k ListSessions`
Expected: FAIL (route returns 404 / method mismatch) — both params.

- [ ] **Step 3: Implement `list_sessions` (in-memory)**

In `engine/voice_memory.py` `VoiceMemoryRepository`:

```python
    def list_sessions(self, limit: int = 50) -> list:
        sessions = sorted(
            self.sessions.values(), key=lambda s: s["createdAt"], reverse=True
        )
        return sessions[:limit]
```

- [ ] **Step 4: Implement `list_sessions` (SQLite)**

In `engine/voice_memory_sqlite.py`:

```python
    def list_sessions(self, limit: int = 50) -> list:
        rows = self._db.execute(
            "SELECT data FROM capture_sessions ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [json.loads(r[0]) for r in rows]
```

- [ ] **Step 5: Add the endpoint**

In `engine/server.py`, near the other capture routes (before `/v1/capture/sessions/{session_id}`):

```python
@app.get("/v1/capture/sessions")
async def list_capture_sessions(limit: int = 50):
    return voice_memory_repo.list_sessions(limit=limit)
```

NOTE ordering: FastAPI matches routes in registration order; ensure `GET /v1/capture/sessions` (static) is declared BEFORE `GET /v1/capture/sessions/{session_id}` — otherwise `{session_id}` could capture the empty path. Place the new route immediately above the `{session_id}` GET.

- [ ] **Step 6: Run to verify pass + full flow suite**

Run: `.venv/bin/python -m pytest tests/test_voice_memory_contract_flow.py -q`
Expected: all pass (both backends).

- [ ] **Step 7: Ruff + commit**

```bash
.venv/bin/ruff check engine/voice_memory.py engine/voice_memory_sqlite.py engine/server.py tests/test_voice_memory_contract_flow.py
git add engine/voice_memory.py engine/voice_memory_sqlite.py engine/server.py tests/test_voice_memory_contract_flow.py
git commit -m "feat: add list capture sessions endpoint"
```

## Task 2: Scaffold `apps/web-console` workspace

**Files:**
- Create: package.json, vite.config.ts, tsconfig.json, tsconfig.node.json, index.html, .gitignore, src/main.tsx, src/App.tsx, src/theme.css
- Modify: root `package.json`

- [ ] **Step 1: Create the workspace files**

`apps/web-console/package.json`:

```json
{
  "name": "voxlog2-web-console",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "typecheck": "tsc --noEmit",
    "test": "vitest run"
  },
  "dependencies": {
    "@voxlog/contracts": "*",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.12",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.4",
    "typescript": "^5.9.3",
    "vite": "^8.1.3",
    "vitest": "^2.1.8"
  }
}
```

`apps/web-console/vite.config.ts`:

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5273 }
});
```

`apps/web-console/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "useDefineForClassFields": true,
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": false,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

`apps/web-console/tsconfig.node.json`:

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "noEmit": true
  },
  "include": ["vite.config.ts"]
}
```

`apps/web-console/index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>VOXAGENT Console</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

`apps/web-console/.gitignore`:

```
node_modules/
dist/
*.tsbuildinfo
```

`apps/web-console/src/main.tsx`:

```tsx
import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./theme.css";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

`apps/web-console/src/App.tsx` (hand-rolled tabs; views land in Task 4 — stub imports for now):

```tsx
import { useState } from "react";
import { SessionsView } from "./views/SessionsView";
import { MemoryView } from "./views/MemoryView";
import { AgentsView } from "./views/AgentsView";

type Tab = "sessions" | "memory" | "agents";

const TABS: { key: Tab; label: string }[] = [
  { key: "sessions", label: "Sessions" },
  { key: "memory", label: "Memory" },
  { key: "agents", label: "Agents" }
];

export function App() {
  const [tab, setTab] = useState<Tab>("memory");
  return (
    <div className="app">
      <header className="topbar">
        <span className="brand">VOXAGENT Console</span>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.key}
              className={t.key === tab ? "tab tab--active" : "tab"}
              onClick={() => setTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>
      <main className="content">
        {tab === "sessions" && <SessionsView />}
        {tab === "memory" && <MemoryView />}
        {tab === "agents" && <AgentsView />}
      </main>
    </div>
  );
}
```

`apps/web-console/src/theme.css`: a small, clean stylesheet (CSS custom properties for a light palette; `.app`, `.topbar`, `.brand`, `.tabs`, `.tab`, `.tab--active`, `.content`, plus card/list/input/badge classes the views will use). Keep it functional and readable — not a marketing page.

Modify root `package.json`: add `"apps/web-console"` to the `workspaces` array (keep the others).

- [ ] **Step 2: Create placeholder views so typecheck compiles**

Create minimal `src/views/SessionsView.tsx`, `MemoryView.tsx`, `AgentsView.tsx` each exporting a named component returning a simple `<section>` placeholder. (Real content in Task 4.)

```tsx
export function SessionsView() {
  return <section>Sessions</section>;
}
```

- [ ] **Step 3: Install + typecheck + build**

Run:
```bash
npm --prefix packages/contracts run build
npm install
npm --prefix apps/web-console run typecheck
npm --prefix apps/web-console run build
```
Expected: install links the workspace; typecheck clean; `vite build` produces `dist/`. (If `npm install` at root is heavy/slow, `npm install --workspace apps/web-console` also works.)

- [ ] **Step 4: Commit**

```bash
git add apps/web-console/package.json apps/web-console/vite.config.ts apps/web-console/tsconfig.json apps/web-console/tsconfig.node.json apps/web-console/index.html apps/web-console/.gitignore apps/web-console/src package.json package-lock.json
git commit -m "feat: scaffold voxagent web console workspace"
```

(Do NOT commit `apps/web-console/node_modules` or `dist` — the .gitignore covers them. Only add `package-lock.json` if the root one changed as part of workspace linking.)

## Task 3: Typed API client (imports `@voxlog/contracts`)

**Files:**
- Create: `apps/web-console/src/api/client.ts`, `src/api/client.test.ts`

- [ ] **Step 1: Write the failing tests**

`apps/web-console/src/api/client.test.ts` (vitest; stub global `fetch`):

```ts
import { afterEach, describe, expect, it, vi } from "vitest";
import { createClient } from "./client";

afterEach(() => vi.restoreAllMocks());

describe("web console api client", () => {
  it("returns parsed sessions on success", async () => {
    vi.stubGlobal("fetch", vi.fn(async () =>
      new Response(JSON.stringify([
        { id: "cap_1", workspaceId: "ws", ownerUserId: "u", edition: "PERSONAL",
          source: "MOBILE", mode: "MEETING", title: "T", startedAt: "t", endedAt: null,
          languageHints: [], detectedLanguages: [], privacyLevel: "PERSONAL",
          consentState: "GRANTED", deviceIds: [], localOnlyUntilSync: false,
          status: "READY", createdAt: "t", updatedAt: "t" }
      ]), { status: 200 })
    ));
    const client = createClient("http://127.0.0.1:18900");
    const sessions = await client.listSessions();
    expect(sessions[0].id).toBe("cap_1");
  });

  it("falls back to mock data on network failure", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("refused"); }));
    const client = createClient("http://127.0.0.1:18900");
    const result = await client.searchMemory("anything");
    expect(Array.isArray(result.results)).toBe(true); // mock shape, no throw
  });

  it("aborts a hung request and falls back", async () => {
    vi.stubGlobal("fetch", vi.fn((_url: string, init?: RequestInit) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
      })
    ));
    const client = createClient("http://127.0.0.1:18900", 20); // 20ms timeout
    const devices = await client.listDevices();
    expect(Array.isArray(devices)).toBe(true); // fell back, didn't hang
  });
});
```

- [ ] **Step 2: Run to verify fail**

Run: `npm --prefix apps/web-console test`
Expected: FAIL (`createClient` not found).

- [ ] **Step 3: Implement the client**

`apps/web-console/src/api/client.ts` — import runtime schemas from `@voxlog/contracts` and parse responses; every method has an AbortController timeout and a typed mock fallback. Sketch:

```ts
import {
  captureSessionListSchema,
  captureSessionSchema,
  transcriptSegmentListSchema,
  memorySearchResponseSchema,
  memoryNodeListSchema,
  captureSummarySchema,
  tokenBalanceSchema,
  type CaptureSession,
  type MemoryNode
} from "@voxlog/contracts";
import { z } from "zod";

const DEFAULT_TIMEOUT_MS = 4000;

async function safeGet<T>(
  base: string, path: string, schema: z.ZodType<T>, fallback: () => T, timeoutMs: number
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${base}${path}`, { signal: controller.signal });
    if (!res.ok) return fallback();
    return schema.parse(await res.json());
  } catch {
    return fallback();
  } finally {
    clearTimeout(timer);
  }
}

export function createClient(baseUrl = "http://127.0.0.1:18900", timeoutMs = DEFAULT_TIMEOUT_MS) {
  const base = baseUrl.replace(/\/$/, "");
  return {
    listSessions: () =>
      safeGet(base, "/v1/capture/sessions", captureSessionListSchema, () => MOCK_SESSIONS, timeoutMs),
    getSession: (id: string) =>
      safeGet(base, `/v1/capture/sessions/${encodeURIComponent(id)}`, captureSessionSchema, () => MOCK_SESSIONS[0], timeoutMs),
    getSegments: (id: string) =>
      safeGet(base, `/v1/capture/sessions/${encodeURIComponent(id)}/transcript-segments`, transcriptSegmentListSchema, () => [], timeoutMs),
    getSummary: (id: string) =>
      safeGet(base, `/v1/capture/sessions/${encodeURIComponent(id)}/summary`, captureSummarySchema,
        () => ({ sessionId: id, status: "READY", summaryNodes: [], actionItems: [], decisions: [] }), timeoutMs),
    searchMemory: (q: string, limit = 20) =>
      safeGet(base, `/v1/memory/search?q=${encodeURIComponent(q)}&limit=${limit}`, memorySearchResponseSchema,
        () => ({ query: q, results: [] }), timeoutMs),
    getRecent: (days = 7, limit = 20) =>
      safeGet(base, `/v1/memory/recent?days=${days}&limit=${limit}`, memoryNodeListSchema, () => MOCK_NODES, timeoutMs),
    getActionItems: (status?: string) =>
      safeGet(base, `/v1/memory/action-items${status ? `?status=${encodeURIComponent(status)}` : ""}`, memoryNodeListSchema, () => [], timeoutMs),
    getTokenBalance: () =>
      safeGet(base, "/v1/tokens/balance", tokenBalanceSchema,
        () => ({ scopeId: "user_local", scopeType: "USER" as const, balance: 0, currency: "TOKENS" as const, updatedAt: "" }), timeoutMs),
    listDevices: () =>
      safeGet(base, "/v1/devices", z.array(z.unknown()), () => [], timeoutMs)
  };
}

export type VoxClient = ReturnType<typeof createClient>;
```

Define `MOCK_SESSIONS: CaptureSession[]` and `MOCK_NODES: MemoryNode[]` as small seed arrays built to satisfy the imported schemas (so the mock fallback renders a believable console offline). Keep them realistic (one meeting session; a SUMMARY + a DECISION + an ACTION_ITEM node). IMPORTANT: because these are typed as the contract types, `tsc` enforces they stay contract-valid — if a schema field is required, the mock must include it. This is the single-source-of-truth payoff the product owner asked for.

- [ ] **Step 4: Run tests to verify pass**

Run: `npm --prefix apps/web-console test && npm --prefix apps/web-console run typecheck`
Expected: 3 client tests pass; typecheck clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web-console/src/api/client.ts apps/web-console/src/api/client.test.ts
git commit -m "feat: add web console api client with contract-typed mock fallback"
```

## Task 4: Sessions / Memory / Agents views

**Files:**
- Modify: `apps/web-console/src/views/SessionsView.tsx`, `MemoryView.tsx`, `AgentsView.tsx`

- [ ] **Step 1: SessionsView**

Replace the placeholder. On mount (`useEffect`, with a `mounted` guard) call `client.listSessions()`. Render a two-pane layout: left = session list (title/mode/status badge/startedAt); clicking one loads detail on the right via `client.getSession(id)`, `client.getSegments(id)`, `client.getSummary(id)` — show status, detected languages, a transcript-segment list (speaker + textNormalized), and the summary/action-items/decisions from the summary. Use a module-level `const client = createClient()` (or a shared `src/api/index.ts` singleton). Handle empty/loading states so the pane never looks broken.

- [ ] **Step 2: MemoryView**

Search input → `client.searchMemory(q)`; a Recent/Action-items segmented control switching between `client.getRecent()` and `client.getActionItems()`; render result cards (type badge, title, body snippet). Debounce or search-on-submit (submit is fine). Group recent nodes by `type`.

- [ ] **Step 3: AgentsView**

Query input + suggested-prompt chips ("What were the decisions this week?", "Summarize the Japan launch", "Draft a follow-up email"); a static MCP status row ("MCP: 8 vox.* tools — run `vox-engine serve-mcp`"); a token-balance line via `client.getTokenBalance()`; a "Recent context" preview via `client.getRecent()` (IDs + titles). The query submit is a stubbed placeholder (no agent execution wired in this shell) — say so explicitly in the UI, don't fake a response.

- [ ] **Step 4: Typecheck + build + test**

Run:
```bash
npm --prefix apps/web-console run typecheck
npm --prefix apps/web-console test
npm --prefix apps/web-console run build
```
Expected: all clean; `vite build` succeeds. (This is the acceptance gate — no browser run required.)

- [ ] **Step 5: Commit**

```bash
git add apps/web-console/src/views
git commit -m "feat: add sessions, memory, and agents views to web console"
```

## Task 5: Docs

**Files:**
- Create: `apps/web-console/README.md`
- Modify: `docs/demos/mobile-killer-workflow.md`

- [ ] **Step 1: README**

`apps/web-console/README.md`: what it is (web console for the VOXAGENT engine), run steps (`npm --prefix packages/contracts run build`, `npm install`, `npm --prefix apps/web-console run dev` → http://localhost:5273), pointing at a running engine (`vox-engine start`, port 18900), that it imports `@voxlog/contracts` directly (single source of truth), what's mocked (falls back to seed data when the engine is unreachable), and the typecheck/build/test commands.

- [ ] **Step 2: Demo doc**

Add a short "Web console" section to `docs/demos/mobile-killer-workflow.md`: after seeding the killer workflow and starting the engine, `npm --prefix apps/web-console run dev` opens a console where the seeded sessions/memory/action-items are browsable; searching `Japan launch` surfaces the seeded nodes.

- [ ] **Step 3: Commit**

```bash
git add apps/web-console/README.md docs/demos/mobile-killer-workflow.md
git commit -m "docs: document the voxagent web console"
```

---

## Self-Review

**Spec coverage:** master brief §8.1 / §9.2 (web shell: session list, memory search, meeting detail, agent query panel) → Tasks 2–4; §5 "one shared technical core" / product-owner directive to consume `@voxlog/contracts` directly → Task 3 imports the real schemas (mocks are contract-typed, so drift fails `tsc`). The missing sessions-list endpoint (also absent for mobile) → Task 1, returning the pre-existing `captureSessionListSchema`. Out of scope: real agent execution from the Agents panel, auth/workspace switching, admin/devices/enterprise sections, browser-run verification (typecheck+build is the gate, matching the mobile shell's discipline).

**Placeholder scan:** none; scaffold/config/client code is complete. The three view components are specified by concrete data calls + required elements (same granularity the merged mobile-shell plan used for its screens), not full JSX — deliberate, so the implementer writes idiomatic React against the exact client methods named here.

**Type consistency:** client method names (`listSessions`/`getSession`/`getSegments`/`getSummary`/`searchMemory`/`getRecent`/`getActionItems`/`getTokenBalance`/`listDevices`) are defined in Task 3 and consumed verbatim in Task 4; `createClient(baseUrl, timeoutMs)` signature used in both the tests and the views; engine `list_sessions(limit)` (Task 1) is what `GET /v1/capture/sessions?limit=` calls, which `client.listSessions()` (Task 3) fetches and parses with `captureSessionListSchema`.

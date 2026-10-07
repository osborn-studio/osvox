# Archive static audit disposition

Both JSONs have sole actual/canonical `claude-sonnet-5-5`, firstParty, is_error=false,
terminal_reason=completed. Reviews are static only; no model execution pass claimed.

- Foreign/crash-temp wedge: bounded enumeration now separates strict snapshot names
  from preserved foreign entries; normal .DS_Store/temp does not consume snapshot
  quota, 256 total entries still bounds scans. Synthetic scenario passed.
- Malformed hold fields: compare event/nonce hash to authenticated original;
  decision writer validates scope/hash/state before encrypting. Rejection leaves
  the old valid decision intact; later valid hold/release passed.
- Scope flip after successful release: reset old UI; only same-current scope gets
  an undo action/status. A real model callback flip after disk success passed;
  subsequent original-scope replacement proves success, without exposing old UI.
- Same-unknown resave: authenticated same pending is a flush-checked no-op preserving
  cipher binding; confirmed transitions still rewrite. Byte equality tested.
- Bootstrap persistence: missing chain flushes each created directory/parent and
  every write reflushed the declared provisioned chain. Same/cold-store retries
  under continuing parent failure produced zero key writes/HTTP. Default Library
  boundary must exist and be owned; injected layouts can explicitly provide it.

Second review's conditional Swift shadow-name compilation doubt is disproved by
actual production harness/full SDK26.5 build. Local variable shadowing is valid.
Its boundary-layout warning is accepted/documented, with an additional ancestor/
existing-owner guard added after that snapshot. Staged-original undo is permitted
and remains explicit, immutable, scope-bound and offline; no automatic replay.
TOCTOU against malicious same-OS/root actors remains outside this private process
locking boundary. Full browsing/key recovery/retention, GUI and release stay open.

Initial fault fixture compared macOS resolved `/private/var` descriptor paths
against `/var` paths, so it failed to inject the intended marker flush error.
It was corrected to match the unique fixture folder suffix; actual copy/marker
parent failures were then exercised. Failed log retained; not counted as a pass.

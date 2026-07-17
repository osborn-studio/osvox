# core/ is V1 legacy — do not add new code here

`core/` is the original (V1) voice-log implementation, superseded by
`runtime/` (V2 voice pipeline) and `engine/` (V3 agent engine). Its sibling
V1 components — `server/` and `server_main.py` — were deleted in the 2026-07
cleanup (see `docs/REFACTOR_AUDIT.md` §5). Note: `apps/gateway/` was listed
as V1 in the audit but is in fact live — the alpha bundle freezes it
(scripts/build_alpha.sh) and installs it as a LaunchAgent proxying to the
api-ts service — so it stays.

**Why this directory still exists:** active V2 code imports `core.audio`
(`runtime/fastpath/pipeline.py`, `runtime/fastpath/stt.py`,
`apps/desktop/server.py`). Until `core/audio.py` is relocated into
`runtime/`, the package must stay importable.

Rules:
- No new modules or features in `core/`.
- `core.audio` is the only module with live callers; treat everything else
  (`asr_router`, `polisher`, `archive`, `exporter`, `dictionary`, …) as
  frozen V1 history awaiting removal.
- Follow-up (P1): move `core/audio.py` → `runtime/audio.py`, update the three
  import sites, then delete this directory and its `tests/test_*.py` V1 tests.

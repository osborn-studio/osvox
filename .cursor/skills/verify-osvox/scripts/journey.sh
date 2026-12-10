#!/usr/bin/env bash
# Runs inside the session namespace from the WORK copy: launch --console, doctor, every mapped journey, gates, guard, cleanup.
# Writes $VOX_VERIFY_EVIDENCE/$RUN_ID/results.tsv (status<TAB>feature<TAB>check<TAB>detail) and prints PASS/FAIL/BLOCKED counts.
set -uo pipefail
mkdir -p "$TMPDIR" "$HOME"
V="$(cd "$(dirname "$0")" && pwd)/verify-osvox.sh"
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
EV="$VOX_VERIFY_EVIDENCE/$RUN_ID"; mkdir -p "$EV"; R="$EV/results.tsv"; : >"$R"
rec() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "${4:-}" >>"$R"; printf '[%s] %s: %s %s\n' "$1" "$2" "$3" "${4:+- $4}"; }
ok() { if eval "$3"; then rec PASS "$1" "$2"; else rec FAIL "$1" "$2" "${4:-}"; fi; }
j() { python3 -c "import json,sys;d=json.load(sys.stdin);print($1)"; }
trap '"$V" cleanup >/dev/null 2>&1' EXIT
ip -o link show 2>/dev/null | grep -qv ' lo:' && { echo "refusing: network interfaces other than lo are visible" >&2; exit 1; }

"$V" launch --console >"$EV/launch.out" 2>&1; ok launch "engine + console launch from empty scratch (engine ready, /health, /v1/capture/sessions)" 'grep -q "^ready:" "$EV/launch.out"' "$(tail -3 "$EV/launch.out")"
grep -q '^ready:' "$EV/launch.out" || { rec FAIL launch "launch output" "$(tail -3 "$EV/launch.out")"; exit 1; }
"$V" doctor >"$EV/doctor.out" 2>&1; ok doctor "doctor healthy" 'grep -q "doctor: healthy" "$EV/doctor.out"' "$(grep FAIL "$EV/doctor.out" | head -3)"

# console-sessions: empty state before any capture
"$V" ui sessions-empty '[{"click":"Sessions"},{"waitText":"No sessions yet."}]' >/dev/null 2>&1; ok console-sessions "fresh run shows 'No sessions yet.' from the real engine" '[ $? -eq 0 ] && grep -q "/v1/capture/sessions" "$EV/ui/sessions-empty.network.json"'
"$V" ui devices-empty '[{"click":"Devices"},{"waitText":"No devices paired yet."}]' >/dev/null 2>&1; ok devices "fresh run shows 'No devices paired yet.'" '[ $? -eq 0 ]'

# capture-pipeline
"$V" db empty "select count(*) n from capture_sessions" >/dev/null 2>&1; ok capture "scratch DB starts empty" '[ "$(sed -n 2p "$EV/db/empty.txt")" = 0 ]'
out=$("$V" cli process-missing -- capture process cap_nosuch 2>&1); rc=$?; ok capture "process unknown session -> exit 1, 'capture session not found'" '[ $rc -eq 1 ] && grep -q "capture session not found" <<<"$out"' "$rc $out"
CODE=$("$V" cli pairing-code -- device pairing-code 2>/dev/null | j 'd["code"]'); ok capture "device pairing-code -> 8 hex code" '[[ "$CODE" =~ ^[0-9A-F]{8}$ ]]' "$CODE"
DEV=$("$V" cli pair -- device pair "$CODE" --owner user_local --workspace ws_demo 2>/dev/null | j 'd["id"]'); ok capture "device pair -> dev_<12 hex>" '[[ "$DEV" =~ ^dev_[0-9a-f]{12}$ ]]' "$DEV"
out=$("$V" cli pair-again -- device pair "$CODE" --owner user_local --workspace ws_demo 2>&1); rc=$?; ok capture "re-using the code -> exit 1 (already claimed)" '[ $rc -eq 1 ] && grep -qi "invalid, expired, or already claimed" <<<"$out"' "$rc $out"
SES=$("$V" cli record -- device simulate-record "$DEV" 2>/dev/null | j 'd["sessionId"]'); ok capture "simulate-record -> cap_<12 hex> session" '[[ "$SES" =~ ^cap_[0-9a-f]{12}$ ]]' "$SES"
WAV=$("$V" wav tone 1); out=$("$V" cli upload -- capture upload "$SES" -f "$WAV" --pretty 2>&1); ok capture "upload synthetic WAV (32044 bytes)" 'grep -q "Uploaded 32044 bytes" <<<"$out"' "$out"
out=$("$V" cli process -- capture process "$SES" --pretty 2>&1); ok capture "process -> READY, languages en, ja, zh (mock ASR)" 'grep -q "status=READY" <<<"$out" && grep -q "Detected languages: en, ja, zh" <<<"$out"' "$out"
"$V" api summary GET "/v1/capture/sessions/$SES/summary" >/dev/null 2>&1; ok capture "API summary: READY + 'Summary: <SES>' node" 'python3 -c "import json,sys;d=json.load(open(sys.argv[1]));assert d[\"status\"]==\"READY\" and d[\"summaryNodes\"][0][\"title\"]==\"Summary: \"+sys.argv[2]" "$EV/api/summary.json" "$SES"'
"$V" db rows "select s.id, json_extract(s.data,'\$.status') status, (select count(*) from transcript_segments t where t.session_id=s.id) segs, (select group_concat(node_type) from memory_nodes m where m.source_session_id=s.id) nodes, (select count(*) from session_audio a where a.session_id=s.id) audio from capture_sessions s" >/dev/null 2>&1
ok capture "DB side effects: 1 session READY, 7 segments, SUMMARY node, audio row" '[ "$(sed -n 2p "$EV/db/rows.txt")" = "$(printf "%s\tREADY\t7\tSUMMARY\t1" "$SES")" ]' "$(sed -n 2p "$EV/db/rows.txt")"
"$V" keep audio "$VOX_VERIFY_SCRATCH/$RUN_ID/data/audio/$SES.wav" >/dev/null 2>&1

# memory-search
out=$("$V" cli search -- memory search "Japan launch" --pretty 2>&1); ok memory "CLI search 'Japan launch' finds Summary: <SES>" 'grep -q "Summary: $SES" <<<"$out"' "$out"
out=$("$V" cli search-none -- memory search "zzqqxx" --pretty 2>&1); ok memory "CLI search with no match -> 'No matches.'" 'grep -q "No matches." <<<"$out"' "$out"
"$V" ui memory '[{"click":"Memory"},{"fill":{"placeholder":"Search memory (e.g. Japan launch)","value":"Japan launch"}},{"submit":"Search memory (e.g. Japan launch)"},{"waitText":"Search results for \"Japan launch\""}]' >/dev/null 2>&1
ok memory "console search shows this run's node (not mock data)" '[ $? -eq 0 ] && grep -q "Summary: $SES" "$EV/ui/memory.text.txt"'

# console-sessions detail
"$V" ui sessions '[{"click":"Sessions"},{"click":"Untitled session"},{"waitText":"Summary: cap_"},{"waitText":"Alex (PM)"}]' >/dev/null 2>&1
ok console-sessions "console session detail: READY, transcript, Summary: <SES>, engine requests 2xx" '[ $? -eq 0 ] && grep -q "Summary: $SES" "$EV/ui/sessions.text.txt" && grep -q "我们决定七月启动日本发布" "$EV/ui/sessions.text.txt"'

# agent-query
"$V" ui agents '[{"click":"Agents"},{"fill":{"placeholder":"Ask a question about your memory…","value":"When do we launch in Japan?"}},{"click":"Ask"},{"waitNoText":"Asking the agent"},{"waitText":"Based on 1 memory item(s)"}]' >/dev/null 2>&1
ok agent "console Ask -> mock answer citing Summary: <SES>" '[ $? -eq 0 ] && grep -q "Summary: $SES" "$EV/ui/agents.text.txt"'
"$V" db agent-audit "select action, metadata from audit.admin_audit_event where action='agent.query'" >/dev/null 2>&1
ok agent "audit row agent.query with citations 1" 'grep -q "\"citations\": *1" "$EV/db/agent-audit.txt"' "$(sed -n 2p "$EV/db/agent-audit.txt")"
"$V" api empty-query POST /v1/agents/query '{"query":"  "}' >/dev/null 2>&1; ok agent "blank query -> 400" '[ "$(cat "$EV/api/empty-query.status")" = 400 ]' "$(cat "$EV/api/empty-query.status")"

# devices (console)
"$V" ui devices-code '[{"click":"Devices"},{"click":"Generate pairing code"},{"waitText":"Code: "}]' >/dev/null 2>&1; ok devices "console generates a pairing code" '[ $? -eq 0 ] && grep -q "voxagent://pair?code=" "$EV/ui/devices-code.text.txt"'
C2=$("$V" cli pc -- device pairing-code 2>/dev/null | j 'd["code"]')
"$V" ui devices-pair "[{\"click\":\"Devices\"},{\"fill\":{\"placeholder\":\"Pairing code\",\"value\":\"$C2\"}},{\"click\":\"Pair device\"},{\"waitNoText\":\"Pairing…\"},{\"waitText\":\"Simulated VOXPIN\"}]" >/dev/null 2>&1; ok devices "console pairs a device with a fresh code" '[ $? -eq 0 ]'
"$V" ui devices-bad '[{"click":"Devices"},{"fill":{"placeholder":"Pairing code","value":"NOPE0000"}},{"click":"Pair device"},{"waitText":"Pairing failed (server responded 404)"}]' >/dev/null 2>&1; ok devices "console shows 'Pairing failed (server responded 404)' for a bad code" '[ $? -ne 2 ] && grep -q "Pairing failed (server responded 404)" "$EV/ui/devices-bad.text.txt"'
"$V" db audit-all "select action, count(*) from audit.admin_audit_event group by action order by action" >/dev/null 2>&1
ok audit "audit has device.paired, capture.session.created, capture.audio.uploaded, agent.query" 'for a in device.paired capture.session.created capture.audio.uploaded agent.query; do grep -q "^$a" "$EV/db/audit-all.txt" || exit 1; done' "$(tr '\n' ' ' <"$EV/db/audit-all.txt")"

# gates (CI: ruff check . ; python -m pytest tests)
if [ "${SKIP_GATES:-0}" != 1 ]; then
  ( cd "$ROOT" && .venv/bin/python -m ruff check . ) >"$EV/gate-ruff.log" 2>&1; ok gates "ruff check . (repo CI)" '[ $? -eq 0 ]' "$(tail -1 "$EV/gate-ruff.log")"
  ( cd "$ROOT" && .venv/bin/python -m pytest tests -q -p no:cacheprovider ) >"$EV/gate-pytest.log" 2>&1; ok gates "python -m pytest tests (repo CI)" '[ $? -eq 0 ]' "$(tail -1 "$EV/gate-pytest.log")"
fi

for b in "native macOS cockpit (macos/, SwiftUI): needs macOS" "Tauri desktop shell + Windows voice sidecar: needs a display, Rust/WebView, Windows" \
         "real microphone, sherpa local ASR models, LLM answerer / paid providers: hardware, models, keys" \
         "Feishu backup service + login, Notion/Obsidian sync, vox-engine task (Claude/Codex CLIs): external services and logins" \
         "mobile companion (Expo), DMG / Windows installer packaging, deploy scripts: devices, macOS/Windows runners"; do rec BLOCKED blocked "$b"; done

st=$(git -C "$ROOT" status --porcelain --untracked-files=no); ok guard "work copy has no tracked changes after the drive" '[ -z "$st" ]' "$st"
"$V" cleanup >"$EV/cleanup.out" 2>&1; trap - EXIT
ok cleanup "cleanup stopped our pids, removed scratch, kept evidence" '[ ! -d "$VOX_VERIFY_SCRATCH/$RUN_ID" ] && [ -f "$EV/engine-final.log" ] && ! ss -ltnH "sport = :18900" | grep -q .'
P=$(grep -c '^PASS' "$R"); F=$(grep -c '^FAIL' "$R"); B=$(grep -c '^BLOCKED' "$R")
echo; echo "PASS $P / FAIL $F / BLOCKED $B  evidence: $EV"
[ "$F" -eq 0 ] && [ "$B" -eq 0 ]

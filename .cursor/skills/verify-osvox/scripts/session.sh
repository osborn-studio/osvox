#!/usr/bin/env bash
# Full proof run in a private copy, offline after setup.
#   1. network phase: copy the checkout (keeps .git and .cursor; drops .venv/node_modules) to $VERIFY_ROOT/work and run `verify-osvox.sh setup` there
#   2. inside `unshare -rn` (loopback only) as a mapped non-root user, with a rebuilt env: journey.sh (launch --console, doctor, mapped journeys, gates, guard)
#   3. cleanup (verify-osvox.sh cleanup inside; work copy removed here). Evidence stays.
# Usage: session.sh            Env: VERIFY_ROOT (default /tmp/verify-osvox), SKIP_GATES=1 to skip ruff + pytest.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../../.." && pwd)"
VERIFY_ROOT="${VERIFY_ROOT:-${TMPDIR:-/tmp}/verify-osvox}"
WORK="$VERIFY_ROOT/work"
export RUN_ID="${RUN_ID:-verify-$(date +%Y%m%d-%H%M%S)}"
export VOX_VERIFY_SCRATCH="$VERIFY_ROOT/scratch" VOX_VERIFY_EVIDENCE="$VERIFY_ROOT/evidence"
for t in git python3 node npm curl ss setsid unshare tar; do command -v "$t" >/dev/null || { echo "missing tool: $t" >&2; exit 1; }; done
mkdir -p "$VERIFY_ROOT/logs" "$VOX_VERIFY_EVIDENCE/$RUN_ID"
chmod -R u+rwX "$WORK" 2>/dev/null; rm -rf "$WORK"; mkdir -p "$WORK"
tar -C "$REPO_ROOT" --exclude=./.venv --exclude=./node_modules --exclude='./apps/*/node_modules' --exclude='./packages/*/node_modules' --exclude='./services/*/node_modules' -cf - . | tar -C "$WORK" -xf -
( cd "$WORK" && PIP_CACHE_DIR="$VERIFY_ROOT/cache/pip" npm_config_cache="$VERIFY_ROOT/cache/npm" .cursor/skills/verify-osvox/scripts/verify-osvox.sh setup ) >"$VERIFY_ROOT/logs/setup.log" 2>&1 \
  || { echo "setup failed; see $VERIFY_ROOT/logs/setup.log" >&2; tail -5 "$VERIFY_ROOT/logs/setup.log" >&2; exit 1; }
git -C "$WORK" status --porcelain --untracked-files=no | grep -q . && { echo "work copy has tracked changes after setup:" >&2; git -C "$WORK" status --short --untracked-files=no >&2; exit 1; }
unshare -rn bash -c 'ip link set lo up && exec unshare --user --map-user="$1" --map-group="$2" env -i PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 TMPDIR="$3/tmp" RUN_ID="$4" VOX_VERIFY_SCRATCH="$5" VOX_VERIFY_EVIDENCE="$6" SKIP_GATES="$7" HOME="$3/tmp/home" bash "$8"' \
  _ "$(id -u)" "$(id -g)" "$VERIFY_ROOT" "$RUN_ID" "$VOX_VERIFY_SCRATCH" "$VOX_VERIFY_EVIDENCE" "${SKIP_GATES:-0}" "$WORK/.cursor/skills/verify-osvox/scripts/journey.sh"
rc=$?
chmod -R u+rwX "$WORK" "$VERIFY_ROOT/tmp" 2>/dev/null; rm -rf "$WORK" "$VERIFY_ROOT/tmp"
echo "work copy removed; evidence kept: $VOX_VERIFY_EVIDENCE/$RUN_ID"
exit $rc

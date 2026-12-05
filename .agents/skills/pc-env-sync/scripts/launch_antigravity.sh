#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/.gemini/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

TARGET="ide"
SKIP_UPDATE="${SKIP_UPDATE:-0}"
SKIP_SYNC="${SKIP_SYNC:-0}"
FORCE_SYNC="${FORCE_SYNC:-0}"
DOCTOR_ONLY=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    ide|app|auto) TARGET="$1"; shift ;;
    --skip-update) SKIP_UPDATE=1; shift ;;
    --skip-sync) SKIP_SYNC=1; shift ;;
    --force-sync) FORCE_SYNC=1; shift ;;
    --doctor-only) DOCTOR_ONLY=1; shift ;;
    *) shift ;;
  esac
done

STATE_DIR="$HOME/Library/Application Support/agy"
mkdir -p "$STATE_DIR"
STAMP_FILE="$STATE_DIR/last_auto_sync.txt"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCTOR_JS="$SCRIPT_DIR/env_doctor.js"
SYNC_SH="$SCRIPT_DIR/sync_mac_env.sh"
NODE_BIN="$(command -v node || true)"

NEED_SYNC=1
HAS_LOCK=0
if [[ -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
  echo "=== [1/4] Preflight Env Doctor (4-Machine Fleet & Diff Check) ==="
  "$NODE_BIN" "$DOCTOR_JS" check --fetch || true
  DOC_FLAGS="$("$NODE_BIN" -e '
    const { spawnSync } = require("child_process");
    const r = spawnSync(process.execPath, [process.argv[1], "check", "--json"], { encoding: "utf8" });
    try {
      const d = JSON.parse(r.stdout || "{}");
      console.log(`${d.needsSync ? 1 : 0}|${d.hasIndexLock ? 1 : 0}|${d.conflictWarning || ""}`);
    } catch (_) {
      console.log("1|0|");
    }
  ' "$DOCTOR_JS" 2>/dev/null || echo "1|0|")"
  IFS='|' read -r NEED_SYNC HAS_LOCK CONFLICT_WARN <<< "$DOC_FLAGS"
  if [[ -n "$CONFLICT_WARN" ]]; then
    echo "  [WARN] FLEET WARNING: $CONFLICT_WARN" >&2
  fi
fi

if [[ "$DOCTOR_ONLY" -eq 1 ]]; then
  exit 0
fi

if [[ "$HAS_LOCK" -eq 1 ]]; then
  echo "  [WARN] Detected .git/index.lock. Skipping auto-sync to protect Git index." >&2
  SKIP_SYNC=1
fi

if [[ "$SKIP_UPDATE" != "1" ]]; then
  echo ""
  echo "=== [2/4] Checking agy CLI updates ==="
  for bin in "$HOME/.gemini/bin/agy" "$HOME/.local/bin/agy" "$(command -v agy 2>/dev/null || true)"; do
    if [[ -n "$bin" && -x "$bin" ]]; then
      echo "  Checking: $bin"
      "$bin" update || true
      break
    fi
  done
fi

if [[ "$SKIP_SYNC" != "1" ]]; then
  if [[ "$FORCE_SYNC" == "1" || "$NEED_SYNC" == "1" ]]; then
    echo ""
    echo "=== [3/4] Running pc-env-sync (changes detected) ==="
    if [[ -f "$SYNC_SH" ]]; then
      bash "$SYNC_SH" || true
    fi
  else
    echo ""
    echo "=== [3/4] Environment already up to date (fast launch) ==="
  fi
fi

date +%s > "$STAMP_FILE"

if [[ -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
  "$NODE_BIN" "$DOCTOR_JS" record --event launcher_start >/dev/null 2>&1 || true
fi

echo ""
echo "=== [4/4] Launching Antigravity ($TARGET) ==="
launch_app() {
  local app_name="$1"
  if [[ -d "/Applications/$app_name" ]]; then
    open -a "/Applications/$app_name"
    return 0
  elif [[ -d "$HOME/Applications/$app_name" ]]; then
    open -a "$HOME/Applications/$app_name"
    return 0
  fi
  return 1
}

if [[ "$TARGET" == "app" ]]; then
  launch_app "Antigravity.app" || launch_app "Antigravity IDE.app" || { echo "Antigravity app not found." >&2; exit 1; }
else
  launch_app "Antigravity IDE.app" || launch_app "Antigravity.app" || { echo "Antigravity IDE app not found." >&2; exit 1; }
fi

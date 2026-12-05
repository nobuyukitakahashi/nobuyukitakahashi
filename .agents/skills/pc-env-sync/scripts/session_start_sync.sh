#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/.gemini/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

DEBOUNCE_SEC="${DEBOUNCE_SEC:-120}"
FETCH_INTERVAL_SEC="${FETCH_INTERVAL_SEC:-1800}"
LOGON_MODE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --logon) LOGON_MODE=1; shift ;;
    *) shift ;;
  esac
done

if [[ "$LOGON_MODE" -eq 0 ]]; then
  # Drain stdin JSON required by Antigravity hook contract
  cat >/dev/null 2>&1 || true
fi

STATE_DIR="$HOME/Library/Application Support/agy"
mkdir -p "$STATE_DIR"
STAMP_FILE="$STATE_DIR/last_auto_sync.txt"
FETCH_STAMP_FILE="$STATE_DIR/last_fetch_check.txt"
LOG_FILE="$STATE_DIR/$( [[ "$LOGON_MODE" -eq 1 ]] && echo logon_sync.log || echo auto_sync.log )"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SYNC_SH="$SCRIPT_DIR/sync_mac_env.sh"
DOCTOR_JS="$SCRIPT_DIR/env_doctor.js"
NODE_BIN="$(command -v node || true)"
NOW_EPOCH="$(date +%s)"

# OS Logon Mode (LaunchAgent): wait briefly for Google Drive CloudStorage mount, fetch & sync if needed
if [[ "$LOGON_MODE" -eq 1 ]]; then
  exec >"$LOG_FILE" 2>&1
  if [[ -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
    NEED_SYNC=0
    HAS_LOCK=0
    for _ in 1 2 3 4 5 6; do
      DOC_FLAGS="$("$NODE_BIN" -e '
        const { spawnSync } = require("child_process");
        const r = spawnSync(process.execPath, [process.argv[1], "check", "--fetch", "--json"], { encoding: "utf8" });
        try {
          const d = JSON.parse(r.stdout || "{}");
          console.log(`${d.workspaceRoot ? 1 : 0}|${d.needsSync ? 1 : 0}|${d.hasIndexLock ? 1 : 0}|${(d.syncReasons || []).join(",")}`);
        } catch (_) {
          console.log("0|0|0|");
        }
      ' "$DOCTOR_JS" 2>/dev/null || echo "0|0|0|")"
      IFS='|' read -r HAS_WS NEED_SYNC HAS_LOCK REASONS <<< "$DOC_FLAGS"
      if [[ "$HAS_WS" == "1" ]]; then break; fi
      sleep 5
    done
    if [[ "$NEED_SYNC" == "1" && "$HAS_LOCK" == "0" && -f "$SYNC_SH" ]]; then
      echo "Logon auto-sync triggered: $REASONS"
      bash "$SYNC_SH" || true
      echo "$NOW_EPOCH" > "$STAMP_FILE"
    else
      echo "Logon env check: already up to date (or lock present)."
    fi
    echo "$NOW_EPOCH" > "$FETCH_STAMP_FILE"
  fi
  exit 0
fi

# SessionStart Hook Mode: fast diff-based smart sync + inline notice
NEED_BG_SYNC=0
NEED_BG_FETCH=0

if [[ -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
  DOC_FLAGS="$("$NODE_BIN" -e '
    const { spawnSync } = require("child_process");
    const r = spawnSync(process.execPath, [process.argv[1], "check", "--json"], { encoding: "utf8" });
    try {
      const d = JSON.parse(r.stdout || "{}");
      console.log(`${d.needsSync ? 1 : 0}|${d.hasIndexLock ? 1 : 0}`);
    } catch (_) {
      console.log("0|0");
    }
  ' "$DOCTOR_JS" 2>/dev/null || echo "0|0")"
  IFS='|' read -r NS HL <<< "$DOC_FLAGS"
  if [[ "$NS" == "1" && "$HL" == "0" ]]; then
    NEED_BG_SYNC=1
  fi
fi

if [[ "$NEED_BG_SYNC" -eq 1 && -f "$STAMP_FILE" ]]; then
  LAST_RAW="$(cat "$STAMP_FILE" 2>/dev/null || echo 0)"
  if [[ "$LAST_RAW" =~ ^[0-9]+$ ]] && [[ $((NOW_EPOCH - LAST_RAW)) -lt "$DEBOUNCE_SEC" ]]; then
    NEED_BG_SYNC=0
  fi
fi

if [[ "$NEED_BG_SYNC" -eq 0 ]]; then
  NEED_BG_FETCH=1
  if [[ -f "$FETCH_STAMP_FILE" ]]; then
    LAST_FETCH="$(cat "$FETCH_STAMP_FILE" 2>/dev/null || echo 0)"
    if [[ "$LAST_FETCH" =~ ^[0-9]+$ ]] && [[ $((NOW_EPOCH - LAST_FETCH)) -lt "$FETCH_INTERVAL_SEC" ]]; then
      NEED_BG_FETCH=0
    fi
  fi
fi

BG_SYNC_TRIGGERED=0
if [[ "$NEED_BG_SYNC" -eq 1 ]]; then
  echo "$NOW_EPOCH" > "$STAMP_FILE"
  echo "$NOW_EPOCH" > "$FETCH_STAMP_FILE"
  nohup bash -c "
    exec >'$LOG_FILE' 2>&1
    for bin in \"\$HOME/.gemini/bin/agy\" \"\$HOME/.local/bin/agy\" \"\$(command -v agy 2>/dev/null || true)\"; do
      if [ -n \"\$bin\" ] && [ -x \"\$bin\" ]; then
        \"\$bin\" update || true
        break
      fi
    done
    if [ -f '$SYNC_SH' ]; then
      bash '$SYNC_SH' || true
    fi
  " >/dev/null 2>&1 &
  BG_SYNC_TRIGGERED=1
elif [[ "$NEED_BG_FETCH" -eq 1 && -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
  echo "$NOW_EPOCH" > "$FETCH_STAMP_FILE"
  nohup bash -c "
    DOC_NEED=\"\$('$NODE_BIN' -e '
      const { spawnSync } = require(\"child_process\");
      const r = spawnSync(process.execPath, [process.argv[1], \"check\", \"--fetch\", \"--json\"], { encoding: \"utf8\" });
      try { const d = JSON.parse(r.stdout || \"{}\"); console.log(d.needsSync && !d.hasIndexLock ? \"1\" : \"0\"); } catch (_) { console.log(\"0\"); }
    ' '$DOCTOR_JS' 2>/dev/null || echo 0)\"
    if [ \"\$DOC_NEED\" = \"1\" ] && [ -f '$SYNC_SH' ]; then
      exec >'$LOG_FILE' 2>&1
      bash '$SYNC_SH' || true
    fi
  " >/dev/null 2>&1 &
fi

# Emit official SessionStart hook JSON BEFORE overwriting active_machine.json so conflictWarning is preserved
if [[ -n "$NODE_BIN" && -f "$DOCTOR_JS" ]]; then
  if [[ "$BG_SYNC_TRIGGERED" -eq 1 ]]; then
    HOOK_JSON="$("$NODE_BIN" "$DOCTOR_JS" hook-json --bg-sync-triggered 2>/dev/null || true)"
  else
    HOOK_JSON="$("$NODE_BIN" "$DOCTOR_JS" hook-json 2>/dev/null || true)"
  fi
  "$NODE_BIN" "$DOCTOR_JS" record --event start >/dev/null 2>&1 || true
  if [[ -n "$HOOK_JSON" && "$HOOK_JSON" == \{* ]]; then
    echo "$HOOK_JSON"
    exit 0
  fi
fi

echo "{}"

#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

COOLDOWN_SEC="${COOLDOWN_SEC:-60}"

# Drain stdin JSON required by Antigravity hook contract
cat >/dev/null 2>&1 || true

STATE_DIR="$HOME/Library/Application Support/agy"
mkdir -p "$STATE_DIR"
STAMP_FILE="$STATE_DIR/last_stop_auth_backup.txt"

NOW_EPOCH="$(date +%s)"
SHOULD_RUN=1
if [[ -f "$STAMP_FILE" ]]; then
  LAST_RAW="$(cat "$STAMP_FILE" 2>/dev/null || echo 0)"
  if [[ "$LAST_RAW" =~ ^[0-9]+$ ]] && (( NOW_EPOCH - LAST_RAW < COOLDOWN_SEC )); then
    SHOULD_RUN=0
  fi
fi

if [[ "$SHOULD_RUN" -eq 1 ]] && command -v node >/dev/null 2>&1; then
  echo "$NOW_EPOCH" > "$STAMP_FILE"
  node -e '
    const fs = require("fs");
    const path = require("path");
    const os = require("os");

    function findDriveRoot() {
      for (const cfg of [
        path.join(os.homedir(), ".gemini/antigravity/mcp_config.json"),
        path.join(os.homedir(), ".gemini/config/mcp_config.json")
      ]) {
        if (!fs.existsSync(cfg)) continue;
        try {
          const j = JSON.parse(fs.readFileSync(cfg, "utf8"));
          const v = j?.mcpServers?.obsidian?.args?.[1];
          if (v && fs.existsSync(v)) {
            const parent = path.dirname(path.resolve(v));
            if (fs.existsSync(path.join(parent, "_private_backup"))) return parent;
          }
        } catch (_) {}
      }
      return "";
    }

    function isValidJson(filePath, reqKeys) {
      if (!fs.existsSync(filePath)) return false;
      try {
        const raw = fs.readFileSync(filePath, "utf8");
        if (!raw.trim()) return false;
        const obj = JSON.parse(raw);
        if (!obj || typeof obj !== "object") return false;
        if (reqKeys.length > 0 && !reqKeys.some((k) => Boolean(obj[k]))) return false;
        return true;
      } catch (_) {
        return false;
      }
    }

    const driveRoot = findDriveRoot();
    if (!driveRoot) process.exit(0);

    const appSupport = path.join(os.homedir(), "Library", "Application Support");
    const pairs = [
      [path.join(appSupport, "gemini-notebook-mcp", "config.json"), path.join(driveRoot, "_private_backup", "gemini-notebook-mcp", "config.json"), []],
      [path.join(appSupport, "gemini-notebook-mcp", "tokens.json"), path.join(driveRoot, "_private_backup", "gemini-notebook-mcp", "tokens.json"), ["refresh_token", "access_token"]],
      [path.join(appSupport, "ga4-mcp", "service-account.json"), path.join(driveRoot, "_private_backup", "ga4-mcp", "service-account.json"), ["private_key", "client_email"]],
      [path.join(appSupport, "ga4-mcp", "config.json"), path.join(driveRoot, "_private_backup", "ga4-mcp", "config.json"), []],
      [path.join(appSupport, "adsense-mcp", "config.json"), path.join(driveRoot, "_private_backup", "adsense-mcp", "config.json"), []],
      [path.join(appSupport, "adsense-mcp", "tokens.json"), path.join(driveRoot, "_private_backup", "adsense-mcp", "tokens.json"), ["refresh_token", "access_token"]],
      [path.join(appSupport, "google-ads-mcp", "config.json"), path.join(driveRoot, "_private_backup", "google-ads-mcp", "config.json"), []],
      [path.join(appSupport, "google-ads-mcp", "tokens.json"), path.join(driveRoot, "_private_backup", "google-ads-mcp", "tokens.json"), ["refresh_token", "access_token"]],
      [path.join(os.homedir(), ".mcp-auth", "mcp-remote-v1", "a5ba835851857da83c08c180d3d5a8ab_client_info.json"), path.join(driveRoot, "_private_backup", "dreamina-mcp", "a5ba835851857da83c08c180d3d5a8ab_client_info.json"), ["client_id"]],
      [path.join(os.homedir(), ".mcp-auth", "mcp-remote-v1", "a5ba835851857da83c08c180d3d5a8ab_tokens.json"), path.join(driveRoot, "_private_backup", "dreamina-mcp", "a5ba835851857da83c08c180d3d5a8ab_tokens.json"), ["refresh_token", "access_token"]]
    ];

    for (const [src, dst, keys] of pairs) {
      if (!isValidJson(src, keys)) continue;
      let need = false;
      if (!isValidJson(dst, keys)) {
        need = true;
      } else {
        const diff = fs.statSync(src).mtimeMs - fs.statSync(dst).mtimeMs;
        if (diff > 2000) need = true;
      }
      if (need) {
        fs.mkdirSync(path.dirname(dst), { recursive: true });
        const tmp = `${dst}.${process.pid}.tmp`;
        fs.copyFileSync(src, tmp);
        const st = fs.statSync(src);
        fs.utimesSync(tmp, st.atime, st.mtime);
        fs.renameSync(tmp, dst);
      }
    }
  ' >/dev/null 2>&1 || true
fi

# Return valid empty hook JSON immediately
echo "{}"

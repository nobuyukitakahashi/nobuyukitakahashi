#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

EXPLICIT_WORKSPACE=""
MCP_PROFILE="core"
PLUGIN_PROFILE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace)
      EXPLICIT_WORKSPACE="${2:-}"
      shift 2
      ;;
    --mcp-profile)
      MCP_PROFILE="${2:-core}"
      shift 2
      ;;
    --plugin-profile)
      PLUGIN_PROFILE="${2:-}"
      shift 2
      ;;
    *)
      shift
      ;;
  esac
done

is_agy_workspace() {
  local dir="$1"
  [[ -n "$dir" && -e "$dir/.git" && -s "$dir/.agents/skills/pc-env-sync/SKILL.md" && -f "$dir/.agents/skills/pc-env-sync/scripts/sync_mac_env.sh" ]]
}

resolve_workspace_root() {
  if [[ -n "$EXPLICIT_WORKSPACE" ]] && is_agy_workspace "$EXPLICIT_WORKSPACE"; then
    (cd "$EXPLICIT_WORKSPACE" && pwd)
    return 0
  fi
  if [[ -n "${AGY_WORKSPACE_ROOT:-}" ]] && is_agy_workspace "$AGY_WORKSPACE_ROOT"; then
    (cd "$AGY_WORKSPACE_ROOT" && pwd)
    return 0
  fi

  local script_dir script_candidate
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  script_candidate="$(cd "$script_dir/../../../.." 2>/dev/null && pwd || true)"
  if is_agy_workspace "$script_candidate" && [[ -d "$script_candidate/.git" ]]; then
    echo "$script_candidate"
    return 0
  fi

  local cur="$PWD"
  while [[ -n "$cur" && "$cur" != "/" ]]; do
    if is_agy_workspace "$cur"; then
      echo "$cur"
      return 0
    fi
    cur="$(dirname "$cur")"
  done

  if command -v node >/dev/null 2>&1; then
    local cfg_extracted
    cfg_extracted="$(node -e '
      const fs = require("fs");
      const path = require("path");
      const os = require("os");
      const files = [
        path.join(os.homedir(), ".gemini/antigravity/mcp_config.json"),
        path.join(os.homedir(), ".gemini/config/mcp_config.json")
      ];
      for (const f of files) {
        if (!fs.existsSync(f)) continue;
        try {
          const j = JSON.parse(fs.readFileSync(f, "utf8"));
          for (const v of Object.values(j.mcpServers || {})) {
            for (const a of (v.args || [])) {
              if (typeof a === "string") {
                const m = a.match(/^(.+?)\/\.agents\/mcp\//);
                if (m && fs.existsSync(path.join(m[1], ".agents/skills/pc-env-sync/SKILL.md"))) {
                  console.log(m[1]);
                  process.exit(0);
                }
              }
            }
          }
        } catch (_) {}
      }
    ' 2>/dev/null || true)"
    if is_agy_workspace "$cfg_extracted"; then
      echo "$cfg_extracted"
      return 0
    fi
  fi

  local patterns=(
    "$HOME/Library/CloudStorage"/GoogleDrive-*/*/git/nobuyukitakahashi
    "$HOME/Library/CloudStorage"/GoogleDrive-*/*/nobuyukitakahashi
    "$HOME/Google Drive"/*/git/nobuyukitakahashi
    "$HOME/git/nobuyukitakahashi"
    "$HOME/nobuyukitakahashi"
    /Volumes/*/git/nobuyukitakahashi
    /Volumes/*/*/git/nobuyukitakahashi
  )
  local cand
  for cand in "${patterns[@]}"; do
    if is_agy_workspace "$cand"; then
      (cd "$cand" && pwd)
      return 0
    fi
  done

  echo "[ERROR] Could not locate 'nobuyukitakahashi' workspace. Pass --workspace <path> or run inside the repository." >&2
  return 1
}

resolve_obsidian_vault() {
  local drive_root="$1"
  local candidates=(
    "$drive_root/obsidian"
    "$drive_root/obsidian/nobuyukitakahashi"
  )
  local c
  for c in "${candidates[@]}"; do
    if [[ -d "$c/.obsidian" ]]; then
      echo "$c"
      return 0
    fi
  done

  if command -v node >/dev/null 2>&1; then
    local existing_vault
    existing_vault="$(node -e '
      const fs = require("fs");
      const path = require("path");
      const os = require("os");
      const files = [
        path.join(os.homedir(), ".gemini/antigravity/mcp_config.json"),
        path.join(os.homedir(), ".gemini/config/mcp_config.json")
      ];
      for (const f of files) {
        if (!fs.existsSync(f)) continue;
        try {
          const j = JSON.parse(fs.readFileSync(f, "utf8"));
          const v = j?.mcpServers?.obsidian?.args?.[1];
          if (v && fs.existsSync(path.join(v, ".obsidian"))) {
            console.log(v);
            process.exit(0);
          }
        } catch (_) {}
      }
    ' 2>/dev/null || true)"
    if [[ -n "$existing_vault" ]]; then
      echo "$existing_vault"
      return 0
    fi
  fi

  for c in "${candidates[@]}"; do
    if [[ -d "$c" ]]; then
      echo "$c"
      return 0
    fi
  done
  echo "${candidates[0]}"
}

echo "=== [1/7] Detecting Workspace, Tools & Google Drive Paths (macOS) ==="
for cmd in git node npm; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "[ERROR] Required command '$cmd' not found in PATH." >&2
    exit 1
  fi
done

WORKSPACE_ROOT="$(resolve_workspace_root)"
DRIVE_ROOT="$(cd "$WORKSPACE_ROOT/../.." && pwd)"
OBSIDIAN_VAULT_PATH="$(resolve_obsidian_vault "$DRIVE_ROOT")"

echo "  Workspace : $WORKSPACE_ROOT"
echo "  DriveRoot : $DRIVE_ROOT"
echo "  VaultPath : $OBSIDIAN_VAULT_PATH"
if [[ ! -d "$OBSIDIAN_VAULT_PATH/.obsidian" ]]; then
  echo "  [WARN] .obsidian directory not found at VaultPath yet (Google Drive sync may still be in progress)"
fi

if [[ -z "$(git config --global user.name 2>/dev/null || true)" ]]; then
  git config --global user.name "nobuyukitakahashi"
fi
if [[ -z "$(git config --global user.email 2>/dev/null || true)" ]]; then
  git config --global user.email "nobuyukitakahashi@outlook.com"
fi
git config --global core.quotepath false
git config --global core.autocrlf false
git config --global core.filemode false
git config --global core.precomposeunicode true
git config --global init.defaultBranch main
git config --global --replace-all safe.directory "*"
if [[ -d "$WORKSPACE_ROOT/.git" ]]; then
  git -C "$WORKSPACE_ROOT" config core.filemode false
  git -C "$WORKSPACE_ROOT" config core.autocrlf false
  git -C "$WORKSPACE_ROOT" config core.precomposeunicode true
  git -C "$WORKSPACE_ROOT" config core.quotepath false
fi

SSH_VAULT_FILE="$DRIVE_ROOT/_private_backup/ssh/ssh_keys_latest.agyvault"
SSH_VAULT_SCRIPT="$WORKSPACE_ROOT/.agents/skills/pc-env-sync/scripts/ssh_vault.js"
if [[ ! -f "$HOME/.ssh/id_ed25519" ]]; then
  if [[ -f "$SSH_VAULT_FILE" && -f "$SSH_VAULT_SCRIPT" ]]; then
    echo "  [INFO] ~/.ssh/id_ed25519 not found, but encrypted SSH backup exists:"
    echo "         $SSH_VAULT_FILE"
    echo "         To restore all SSH keys, run in your terminal:"
    echo "         node \"$SSH_VAULT_SCRIPT\" restore"
  else
    echo "  [INFO] ~/.ssh/id_ed25519 not found on this Mac (copy keys or run ssh_vault.js restore if backed up)"
  fi
fi

echo ""
echo "=== [2/7] Syncing Latest GitHub Repository (git pull) ==="
pushd "$WORKSPACE_ROOT" > /dev/null
if [[ -f "$WORKSPACE_ROOT/.git/index.lock" ]]; then
  echo "  [WARN] Detected .git/index.lock; skipped git pull. Do NOT commit. Run: rm -f .git/index.lock && git reset"
else
  DOCTOR_JS_PRE="$WORKSPACE_ROOT/.agents/skills/pc-env-sync/scripts/env_doctor.js"
  if [[ -f "$DOCTOR_JS_PRE" ]]; then
    node "$DOCTOR_JS_PRE" heal-git --workspace "$WORKSPACE_ROOT" || true
  fi
  if ! git status --porcelain >/dev/null 2>&1; then
    echo "  [WARN] Git index health check failed; skipped git pull. Do NOT commit. Run: node .agents/skills/pc-env-sync/scripts/env_doctor.js heal-git"
  else
    git pull origin main --ff-only || echo "  [WARN] git pull skipped"
  fi
fi
popd > /dev/null

echo ""
echo "=== [3/7] Syncing Global Skills (~/.gemini/config/skills) ==="
GLOBAL_SKILLS_DIR="$HOME/.gemini/config/skills"
mkdir -p "$GLOBAL_SKILLS_DIR"

if [ -d "$WORKSPACE_ROOT/.agents/skills" ]; then
  for existing_dir in "$GLOBAL_SKILLS_DIR"/*; do
    if [ -d "$existing_dir" ]; then
      existing_name="$(basename "$existing_dir")"
      if [ ! -f "$WORKSPACE_ROOT/.agents/skills/$existing_name/SKILL.md" ]; then
        rm -rf "$existing_dir"
        echo "  [CLEAN] Purged stale/conflict skill folder: $existing_name"
      fi
    fi
  done
fi

if [ -d "$WORKSPACE_ROOT/.agents/agents" ]; then
  GLOBAL_AGENTS_DIR="$HOME/.gemini/config/agents"
  mkdir -p "$GLOBAL_AGENTS_DIR"
  for af in "$WORKSPACE_ROOT/.agents/agents"/*.md; do
    if [ -f "$af" ]; then
      cp -f "$af" "$GLOBAL_AGENTS_DIR/"
      echo "  [OK] Synced agent: $(basename "$af" .md)"
    fi
  done
fi

for src in "$WORKSPACE_ROOT/.agents/skills"/*; do
  if [ -d "$src" ] && [ -f "$src/SKILL.md" ]; then
    skill="$(basename "$src")"
    rm -rf "$GLOBAL_SKILLS_DIR/$skill"
    cp -R "$src" "$GLOBAL_SKILLS_DIR/"
    echo "  [OK] Synced skill: $skill"
  fi
done

GLOBAL_PLUGINS_DIR="$HOME/.gemini/config/plugins"
mkdir -p "$GLOBAL_PLUGINS_DIR"
# Remove legacy MCP wrapper plugins and stale schema caches (MCP registration is unified in global mcp_config.json)
rm -rf "$GLOBAL_PLUGINS_DIR/notebooklm-plugin" "$GLOBAL_PLUGINS_DIR/blender-plugin"
rm -rf "$HOME/.gemini/antigravity/mcp/blender-plugin_blender" "$HOME/.gemini/antigravity/mcp/notebooklm-plugin_notebooklm-research"
if [ -d "$WORKSPACE_ROOT/.agents/plugins/global-master-rules" ]; then
  rm -rf "$GLOBAL_PLUGINS_DIR/global-master-rules"
  cp -R "$WORKSPACE_ROOT/.agents/plugins/global-master-rules" "$GLOBAL_PLUGINS_DIR/"
  # Remove legacy duplicate rule copies so global-master-rules is injected only once within the 20k-token rules budget
  rm -f "$HOME/.gemini/config/AGENTS.md" "$HOME/.gemini/config/rules/AGENTS.md"
  echo "  [OK] Synced account-wide master rules (single source: ~/.gemini/config/plugins/global-master-rules/rules/AGENTS.md)"
fi
for opt_plugin in neon-db-plugin blender-live-plugin cascadeur-mcp-plugin suno-mcp-plugin dreamina-plugin adobe-express-plugin; do
  if [ -d "$WORKSPACE_ROOT/.agents/plugins/$opt_plugin" ]; then
    rm -rf "$GLOBAL_PLUGINS_DIR/$opt_plugin"
    cp -R "$WORKSPACE_ROOT/.agents/plugins/$opt_plugin" "$GLOBAL_PLUGINS_DIR/"
    echo "  [OK] Synced on-demand plugin (disabled by default): $opt_plugin"
  fi
done

UV_BIN="$(command -v uv || true)"
UVX_BIN="$(command -v uvx || true)"
if [ -z "$UV_BIN" ]; then
  echo "  [INFO] uv not found; attempting automatic installation..."
  if command -v brew >/dev/null 2>&1; then
    brew install uv || true
  else
    curl -LsSf https://astral.sh/uv/install.sh | sh || true
  fi
  export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
  UV_BIN="$(command -v uv || true)"
  UVX_BIN="$(command -v uvx || true)"
fi

echo ""
echo "=== [4/7] Verifying DaVinci Resolve MCP (davinci-resolve-mcp) & Gemini Video Hybrid Venv ==="
DAVINCI_MCP_DIR="$HOME/.gemini/mcp-servers/davinci-resolve-mcp"
mkdir -p "$HOME/.gemini/mcp-servers"
if [ ! -d "$DAVINCI_MCP_DIR" ]; then
  echo "  Cloning davinci-resolve-mcp..."
  git clone https://github.com/samuelgursky/davinci-resolve-mcp.git "$DAVINCI_MCP_DIR"
fi
if [ ! -f "$DAVINCI_MCP_DIR/venv/bin/python" ]; then
  if [ -n "$UV_BIN" ]; then
    echo "  Setting up Python 3.12 venv for davinci-resolve-mcp..."
    "$UV_BIN" venv "$DAVINCI_MCP_DIR/venv" --python 3.12
    "$UV_BIN" pip install --python "$DAVINCI_MCP_DIR/venv/bin/python" -r "$DAVINCI_MCP_DIR/requirements.txt"
  else
    echo "  [WARN] uv not found; skipping davinci-resolve-mcp venv setup"
  fi
else
  echo "  [OK] davinci-resolve-mcp venv ready: $DAVINCI_MCP_DIR/venv/bin/python"
fi

GEMINI_VIDEO_VENV="$HOME/.gemini/venvs/gemini-video"
if [ -x "$GEMINI_VIDEO_VENV/bin/python" ] && "$GEMINI_VIDEO_VENV/bin/python" -c "import re, sys, google.genai as g, imageio_ffmpeg; v=(tuple(int(x) for x in re.findall(r'\d+', getattr(g,'__version__','0'))[:3])+(0,0,0))[:3]; sys.exit(0 if v >= (3, 10, 0) else 1)" >/dev/null 2>&1; then
  echo "  [OK] gemini-video hybrid venv ready (>=3.10.0): $GEMINI_VIDEO_VENV/bin/python"
elif [ -n "$UV_BIN" ]; then
  echo "  Setting up Python 3.12 venv for gemini-video (google-genai + imageio-ffmpeg)..."
  mkdir -p "$HOME/.gemini/venvs"
  "$UV_BIN" venv "$GEMINI_VIDEO_VENV" --python 3.12 >/dev/null 2>&1 || true
  "$UV_BIN" pip install --python "$GEMINI_VIDEO_VENV/bin/python" -U google-genai imageio-ffmpeg >/dev/null 2>&1 || true
  if [ -x "$GEMINI_VIDEO_VENV/bin/python" ] && "$GEMINI_VIDEO_VENV/bin/python" -c "import re, sys, google.genai as g, imageio_ffmpeg; v=(tuple(int(x) for x in re.findall(r'\d+', getattr(g,'__version__','0'))[:3])+(0,0,0))[:3]; sys.exit(0 if v >= (3, 10, 0) else 1)" >/dev/null 2>&1; then
    FF_STATIC="$("$GEMINI_VIDEO_VENV/bin/python" -c "import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())" 2>/dev/null || true)"
    if [ -n "$FF_STATIC" ] && [ -x "$FF_STATIC" ] && ! command -v ffmpeg >/dev/null 2>&1; then
      mkdir -p "$HOME/.local/bin"
      ln -sf "$FF_STATIC" "$HOME/.local/bin/ffmpeg"
    fi
    echo "  [OK] gemini-video hybrid venv installed: $GEMINI_VIDEO_VENV/bin/python"
  else
    echo "  [WARN] gemini-video hybrid venv setup incomplete (check network/uv and retry)"
  fi
else
  echo "  [WARN] uv not found; skipping gemini-video hybrid venv setup"
fi

echo ""
echo "=== [5/7] Verifying Official Blender Lab MCP (blender-mcp) ==="

BLENDER_MCP_BIN="$HOME/.local/bin/blender-mcp"
IS_OFFICIAL_BLENDER_MCP=0
if [ -x "$BLENDER_MCP_BIN" ]; then
  if "$BLENDER_MCP_BIN" --help 2>&1 | grep -q "MCP server for Blender" && ! "$BLENDER_MCP_BIN" --help 2>&1 | grep -q "mcp-for-blender"; then
    IS_OFFICIAL_BLENDER_MCP=1
  fi
fi

if [ "$IS_OFFICIAL_BLENDER_MCP" -eq 0 ] && [ -n "$UV_BIN" ]; then
  echo "  Installing official Blender Lab blender-mcp via uv tool (--force)..."
  "$UV_BIN" tool install --force --python 3.12 --from "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp" blender-mcp
  if [ -x "$BLENDER_MCP_BIN" ] && "$BLENDER_MCP_BIN" --help 2>&1 | grep -q "MCP server for Blender"; then
    IS_OFFICIAL_BLENDER_MCP=1
  fi
fi

if [ "$IS_OFFICIAL_BLENDER_MCP" -eq 1 ]; then
  echo "  [OK] Official Blender Lab blender-mcp ready: $BLENDER_MCP_BIN"
else
  echo "  [INFO] Will use uvx for official Blender Lab blender-mcp: ${UVX_BIN:-uvx}"
fi

DETECTED_BLENDER_BIN=""
for b_cand in \
  "/Applications/Blender.app/Contents/MacOS/Blender" \
  "$HOME/Applications/Blender.app/Contents/MacOS/Blender" \
  "$(command -v blender 2>/dev/null || true)"; do
  if [ -n "$b_cand" ] && [ -x "$b_cand" ]; then
    DETECTED_BLENDER_BIN="$b_cand"
    break
  fi
done
if [ -z "$DETECTED_BLENDER_BIN" ]; then
  DETECTED_BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
fi

echo ""
echo "=== [6/7] Verifying Obsidian MCP (@bitbonsai/mcpvault) & NotebookLM MCP ==="
NPM_GLOBAL_MODULES="$(npm root -g)"
MCP_VAULT_SCRIPT="$NPM_GLOBAL_MODULES/@bitbonsai/mcpvault/dist/server.js"
NOTEBOOKLM_SCRIPT="$NPM_GLOBAL_MODULES/notebooklm-mcp/dist/index.js"
NODE_BIN="$(command -v node)"

if [ ! -f "$MCP_VAULT_SCRIPT" ]; then
  echo "  Installing @bitbonsai/mcpvault globally..."
  npm install -g "@bitbonsai/mcpvault"
else
  echo "  [OK] @bitbonsai/mcpvault already installed: $MCP_VAULT_SCRIPT"
fi

if [ ! -f "$NOTEBOOKLM_SCRIPT" ]; then
  echo "  Installing notebooklm-mcp globally..."
  npm install -g "notebooklm-mcp"
else
  echo "  [OK] notebooklm-mcp already installed: $NOTEBOOKLM_SCRIPT"
fi

PRE_MCP_CFG="$HOME/.gemini/config/mcp_config.json"
PRE_MCP_HASH=""
if [ -f "$PRE_MCP_CFG" ] && command -v shasum >/dev/null 2>&1; then
  PRE_MCP_HASH="$(shasum -a 256 "$PRE_MCP_CFG" | awk '{print $1}')"
fi

MCP_CONFIG_PATHS=(
  "$HOME/.gemini/config/mcp_config.json"
  "$HOME/.gemini/antigravity/mcp_config.json"
  "$HOME/.gemini/antigravity-obsidian/mcp_config.json"
)

if [ -d "$GLOBAL_PLUGINS_DIR/blender-live-plugin" ]; then
  "$NODE_BIN" -e '
    const fs = require("fs");
    const outPath = process.argv[1];
    const isOfficialBlender = process.argv[2] === "1";
    const blenderMcpBin = process.argv[3];
    const uvxBin = process.argv[4] || "uvx";
    const blenderBin = process.argv[5];
    const blenderEntry = isOfficialBlender
      ? {
          command: blenderMcpBin,
          args: [],
          env: { BLENDER_PATH: blenderBin, BLENDER_MCP_HOST: "localhost", BLENDER_MCP_PORT: "9876" }
        }
      : {
          command: uvxBin,
          args: ["--python", "3.12", "--from", "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp", "blender-mcp"],
          env: { BLENDER_PATH: blenderBin, BLENDER_MCP_HOST: "localhost", BLENDER_MCP_PORT: "9876" }
        };
    fs.writeFileSync(outPath, JSON.stringify({ mcpServers: { blender: blenderEntry } }, null, 2) + "\n", "utf8");
  ' "$GLOBAL_PLUGINS_DIR/blender-live-plugin/mcp_config.json" "$IS_OFFICIAL_BLENDER_MCP" "$BLENDER_MCP_BIN" "${UVX_BIN:-uvx}" "$DETECTED_BLENDER_BIN"
  echo "  [OK] Updated on-demand blender-live-plugin MCP config"
fi

for cfg_path in "${MCP_CONFIG_PATHS[@]}"; do
  mkdir -p "$(dirname "$cfg_path")"
  "$NODE_BIN" -e '
    const fs = require("fs");
    const cfgPath = process.argv[1];
    const nodeBin = process.argv[2];
    const vaultScript = process.argv[3];
    const vaultPath = process.argv[4];
    const nlmScript = process.argv[5];
    const davinciDir = process.argv[6];
    const isOfficialBlender = process.argv[7] === "1";
    const blenderMcpBin = process.argv[8];
    const uvxBin = process.argv[9] || "uvx";
    const blenderBin = process.argv[10];
    const profile = process.argv[22] || "core";
    const nlmDisabled = [
      "add_notebook", "add_source", "cleanup_data", "close_session",
      "download_audio", "get_audio_status", "get_library_stats", "list_sessions",
      "re_auth", "remove_notebook", "reset_session", "search_notebooks",
      "setup_auth", "update_notebook"
    ];

    const json = { mcpServers: {} };
    if (profile === "core") {
      json.mcpServers["notebooklm-research"] = {
        command: nodeBin,
        args: [nlmScript],
        disabledTools: nlmDisabled
      };
    } else {
      json.mcpServers["obsidian"] = { command: nodeBin, args: [vaultScript, vaultPath] };
      json.mcpServers["notebooklm-research"] = { command: nodeBin, args: [nlmScript] };
      json.mcpServers["davinci-resolve"] = {
        command: davinciDir + "/venv/bin/python",
        args: [davinciDir + "/src/server.py"],
        env: {
          RESOLVE_SCRIPT_API: "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting",
          RESOLVE_SCRIPT_LIB: "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so",
          PYTHONPATH: "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules"
        }
      };
      json.mcpServers["blender"] = isOfficialBlender
        ? { command: blenderMcpBin, args: [], env: { BLENDER_PATH: blenderBin, BLENDER_MCP_HOST: "localhost", BLENDER_MCP_PORT: "9876" } }
        : { command: uvxBin, args: ["--python", "3.12", "--from", "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp", "blender-mcp"], env: { BLENDER_PATH: blenderBin, BLENDER_MCP_HOST: "localhost", BLENDER_MCP_PORT: "9876" } };
      json.mcpServers["illustrator"] = { command: nodeBin, args: [process.argv[11]] };
      json.mcpServers["photoshop"] = { command: nodeBin, args: [process.argv[12]] };
      json.mcpServers["premiere"] = { command: nodeBin, args: [process.argv[13]] };
      json.mcpServers["aftereffects"] = { command: nodeBin, args: [process.argv[14]] };
      json.mcpServers["ptgui"] = { command: nodeBin, args: [process.argv[15]] };
      json.mcpServers["gemini-notebook"] = { command: nodeBin, args: [process.argv[16]] };
      json.mcpServers["moho"] = { command: nodeBin, args: [process.argv[17]] };
      json.mcpServers["ga4"] = { command: nodeBin, args: [process.argv[18]] };
      json.mcpServers["adsense"] = { command: nodeBin, args: [process.argv[19]] };
      json.mcpServers["google-ads"] = { command: nodeBin, args: [process.argv[20]] };
      json.mcpServers["adobe-express"] = { command: nodeBin, args: [process.argv[21]] };
      json.mcpServers["elevenlabs"] = { url: "https://api.elevenlabs.io/v1/mcp" };
    }

    fs.writeFileSync(cfgPath, JSON.stringify(json, null, 2) + "\n", "utf8");
  ' "$cfg_path" "$NODE_BIN" "$MCP_VAULT_SCRIPT" "$OBSIDIAN_VAULT_PATH" "$NOTEBOOKLM_SCRIPT" "$DAVINCI_MCP_DIR" "$IS_OFFICIAL_BLENDER_MCP" "$BLENDER_MCP_BIN" "${UVX_BIN:-uvx}" "$DETECTED_BLENDER_BIN" "$WORKSPACE_ROOT/.agents/mcp/illustrator-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/photoshop-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/premiere-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/aftereffects-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/ptgui-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/gemini-notebook-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/moho-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/ga4-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/adsense-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/google-ads-mcp/server.js" "$WORKSPACE_ROOT/.agents/mcp/adobe-express-mcp/server.js" "$MCP_PROFILE"
  echo "  [OK] Updated MCP config ($MCP_PROFILE): $cfg_path"
done

if [ "$MCP_PROFILE" = "core" ] && [ -d "$HOME/.gemini/antigravity/mcp" ]; then
  for stale_mcp in GitKraken mcp-server-neon chrome_devtools cloudflare_cloudflare data-agent-kit-plugin_dak-notebook data-agent-kit-plugin_dak-data-agent-kit obsidian blender davinci-resolve m365-personal gemini-notebook illustrator photoshop premiere aftereffects adobe-express ptgui moho ga4 adsense google-ads elevenlabs kling-ai_kling-ai; do
    rm -rf "$HOME/.gemini/antigravity/mcp/$stale_mcp"
  done
  echo "  [OK] Purged stale/migrated MCP schema cache directories"
fi

MOHO_INSTALL_BRIDGE="$WORKSPACE_ROOT/.agents/mcp/moho-mcp/install-bridge.js"
if [ -f "$MOHO_INSTALL_BRIDGE" ]; then
  MOHO_BRIDGE_OUT="$("$NODE_BIN" "$MOHO_INSTALL_BRIDGE" --no-mcp --if-installed 2>&1 || true)"
  if printf '%s' "$MOHO_BRIDGE_OUT" | grep -q '"skipped": true'; then
    echo "  [INFO] Moho Pro not detected on this Mac; skipped Lua 5.4 Bridge deployment"
  elif printf '%s' "$MOHO_BRIDGE_OUT" | grep -q '"ok": true'; then
    echo "  [OK] Synced Moho Pro Live Lua 5.4 Bridge scripts into EditableFilesDir/Scripts"
  else
    echo "  [WARN] Moho Lua Bridge sync output: $MOHO_BRIDGE_OUT"
  fi
fi

# Ensure antigravity-obsidian profile trustedWorkspaces and migrate desktop obsidian.json if needed
"$NODE_BIN" -e '
  const fs = require("fs");
  const path = require("path");
  const os = require("os");
  const vaultPath = process.argv[1];
  const profDir = path.join(os.homedir(), ".gemini", "antigravity-obsidian");
  fs.mkdirSync(profDir, { recursive: true });
  const settingsPath = path.join(profDir, "settings.json");
  let settings = {};
  if (fs.existsSync(settingsPath)) {
    try { settings = JSON.parse(fs.readFileSync(settingsPath, "utf8")); } catch (_) {}
  }
  const existing = Array.isArray(settings.trustedWorkspaces) ? settings.trustedWorkspaces : [];
  const cleaned = [];
  for (const tw of existing) {
    if (tw && (!/[\/\\]obsidian[\/\\]nobuyukitakahashi([\/\\]|$)/.test(tw) || fs.existsSync(tw))) {
      if (!cleaned.includes(tw)) cleaned.push(tw);
    }
  }
  if (vaultPath && !cleaned.includes(vaultPath)) cleaned.push(vaultPath);
  settings.trustedWorkspaces = cleaned;
  fs.writeFileSync(settingsPath, JSON.stringify(settings, null, 2) + "\n", "utf8");

  const obsJsonPath = path.join(os.homedir(), "Library", "Application Support", "obsidian", "obsidian.json");
  if (fs.existsSync(obsJsonPath) && vaultPath && fs.existsSync(path.join(vaultPath, ".obsidian"))) {
    try {
      const obs = JSON.parse(fs.readFileSync(obsJsonPath, "utf8"));
      let changed = false;
      if (obs && obs.vaults) {
        for (const key of Object.keys(obs.vaults)) {
          const vp = obs.vaults[key]?.path;
          if (vp && /[\/\\]obsidian[\/\\]nobuyukitakahashi([\/\\]|$)/.test(vp) && !fs.existsSync(vp)) {
            obs.vaults[key].path = vaultPath;
            changed = true;
          }
        }
      }
      if (changed) {
        fs.writeFileSync(obsJsonPath, JSON.stringify(obs), "utf8");
        console.log("  [OK] Migrated Obsidian desktop vault path in " + obsJsonPath + " -> " + vaultPath);
      }
    } catch (_) {}
  }

  const pluginDir = vaultPath ? path.join(vaultPath, ".obsidian", "plugins", "antigravity") : "";
  const pluginDataJson = pluginDir ? path.join(pluginDir, "data.json") : "";
  if (pluginDataJson && fs.existsSync(pluginDataJson)) {
    try {
      const dataObj = JSON.parse(fs.readFileSync(pluginDataJson, "utf8"));
      let dataChanged = false;
      if (typeof dataObj.cliPath === "string" && dataObj.cliPath.trim().length > 0) {
        const cp = dataObj.cliPath.trim();
        if (/^[A-Za-z]:[\\/]/.test(cp) || /[\\/]\.gemini[\\/]bin[\\/]agy(\.exe)?$/.test(cp) || !fs.existsSync(cp)) {
          dataObj.cliPath = "";
          dataChanged = true;
        }
      }
      if (typeof dataObj.model === "string" && (!/^gemini-/.test(dataObj.model.trim()) || /^gemini-3\.[0-9]+/.test(dataObj.model.trim()))) {
        dataObj.model = "gemini-helium-high";
        dataChanged = true;
      }
      if (dataChanged) {
        fs.writeFileSync(pluginDataJson, JSON.stringify(dataObj, null, 2) + "\n", "utf8");
        console.log("  [OK] Normalized Obsidian Antigravity plugin data.json (cross-OS cliPath + v1.6 model)");
      }
    } catch (_) {}
  }

  const pluginMainJs = pluginDir ? path.join(pluginDir, "main.js") : "";
  if (pluginMainJs && fs.existsSync(pluginMainJs)) {
    const raw = fs.readFileSync(pluginMainJs, "utf8");
    let patched = raw;
    const pairs = [
      [
        "let k=[\"--hub\",`--hub-port=${x}`,`--app_data_dir=${u}`,`--project=${C}`,`--add-dir=${t}`];o&&k.push(\"--dangerously-skip-permissions\"),d&&k.push(`--agent=${d}`);",
        "let k=[\"--hub\",`--hub-port=${x}`,`--app_data_dir=${u}`,`--add-dir=${t}`];"
      ],
      [
        "resolve(e){if(e&&e.trim().length>0){let o=e.trim();return this.isExecutable(o)?(this.cachedPath=o,this.notFoundUntil=0,o):(this.cachedPath=null,null)}if(this.cachedPath&&this.isExecutable(this.cachedPath))return this.cachedPath;if(Date.now()<this.notFoundUntil)return null;let t=Qt.homedir(),i=process.platform===\"win32\",s=i?\"agy.exe\":\"agy\",r=[U.join(t,\".local\",\"bin\",s),U.join(t,\".local\",\"share\",\"mise\",\"shims\",s),U.join(t,\".local\",\"share\",\"mise\",\"installs\",\"agy\",\"latest\",s),U.join(t,\".asdf\",\"shims\",s),U.join(\"/usr\",\"local\",\"bin\",s),U.join(\"/usr\",\"bin\",s),U.join(\"/opt\",\"homebrew\",\"bin\",s)];if(i){let o=process.env.LOCALAPPDATA;o&&r.push(U.join(o,\"Programs\",\"antigravity\",s))}",
        "resolve(e){if(e&&e.trim().length>0){let o=e.trim();if(this.isExecutable(o))return this.cachedPath=o,this.notFoundUntil=0,o}if(this.cachedPath&&this.isExecutable(this.cachedPath))return this.cachedPath;if(Date.now()<this.notFoundUntil)return null;let t=Qt.homedir(),i=process.platform===\"win32\",s=i?\"agy.exe\":\"agy\",r=[U.join(t,\".gemini\",\"bin\",s),U.join(t,\".local\",\"bin\",s),U.join(t,\".local\",\"share\",\"mise\",\"shims\",s),U.join(t,\".local\",\"share\",\"mise\",\"installs\",\"agy\",\"latest\",s),U.join(t,\".asdf\",\"shims\",s),U.join(\"/usr\",\"local\",\"bin\",s),U.join(\"/usr\",\"bin\",s),U.join(\"/opt\",\"homebrew\",\"bin\",s)];if(i){let o=process.env.LOCALAPPDATA;o&&(r.push(U.join(o,\"agy\",\"bin\",s)),r.push(U.join(o,\"Programs\",\"antigravity\",s)))}"
      ],
      [
        "l=t.model||r.model||\"gemini-3.8-flash-high\",u=M(r.hubProfile||\"antigravity-obsidian\")",
        "l=t.model||r.model||\"gemini-helium-high\",u=M(r.hubProfile||\"antigravity-obsidian\")"
      ],
      [
        "var W={cliPath:\"\",proxyUrl:\"\",model:\"gemini-3.8-flash-high\",hubPort:0,autoStartHub:!1,hubProfile:\"antigravity-obsidian\",defaultAgent:\"\",enableVaultRules:!0,customRulesPath:\"AGENTS.md\",allowUnrestrictedTasks:!1,unrestrictedConfirmed:!1,hubUnrestrictedConfirmed:!1,language:\"auto\"};function Q(a){let e={...W};if(!a||typeof a!=\"object\")return e;let t=a;if(typeof t.cliPath==\"string\"&&(e.cliPath=t.cliPath.trim()),typeof t.proxyUrl==\"string\"&&(e.proxyUrl=t.proxyUrl.trim()),typeof t.model==\"string\"&&t.model.trim().length>0){let i=t.model.trim();/^gemini-(3\\.[167])(-flash|-pro)?(-high|-medium|-low)?$/.test(i)?e.model=W.model:e.model=i}",
        "var W={cliPath:\"\",proxyUrl:\"\",model:\"gemini-helium-high\",hubPort:0,autoStartHub:!1,hubProfile:\"antigravity-obsidian\",defaultAgent:\"\",enableVaultRules:!0,customRulesPath:\"AGENTS.md\",allowUnrestrictedTasks:!1,unrestrictedConfirmed:!1,hubUnrestrictedConfirmed:!1,language:\"auto\"};function Q(a){let e={...W};if(!a||typeof a!=\"object\")return e;let t=a;if(typeof t.cliPath==\"string\"&&(e.cliPath=t.cliPath.trim()),typeof t.proxyUrl==\"string\"&&(e.proxyUrl=t.proxyUrl.trim()),typeof t.model==\"string\"&&t.model.trim().length>0){let i=t.model.trim();(!/^gemini-/.test(i)||/^gemini-3\\.[0-9]+/.test(i))?e.model=W.model:e.model=i}"
      ],
      [
        "/^(gemini-3\\.[0-9]+|claude-(sonnet|opus)-4-6|gpt-oss-120b)/.test(i)?e.model=W.model:e.model=i",
        "(!/^gemini-/.test(i)||/^gemini-3\\.[0-9]+/.test(i))?e.model=W.model:e.model=i"
      ],
      [
        "control:{type:\"dropdown\",key:\"model\",options:{\"gemini-3.8-flash-high\":n(\"settings.modelFlash38High\"),\"gemini-3.8-flash-medium\":n(\"settings.modelFlash38Med\"),\"gemini-3.8-flash-low\":n(\"settings.modelFlash38Low\"),\"claude-sonnet-4-6\":n(\"settings.modelClaudeSonnet\"),\"claude-opus-4-6-thinking\":n(\"settings.modelClaudeOpus\"),\"gpt-oss-120b-medium\":n(\"settings.modelGptOss\")}}}",
        "control:{type:\"dropdown\",key:\"model\",options:{\"gemini-helium-high\":\"Gemini Helium (High)\",\"gemini-helium-medium\":\"Gemini Helium (Medium)\",\"gemini-helium-low\":\"Gemini Helium (Low)\",\"gemini-4-neon-high\":\"Gemini Neon (High)\",\"gemini-4-carbon-high\":\"Gemini Carbon (High)\"}}}"
      ],
      [
        ",\"claude-sonnet-5-5-high\":\"Claude Sonnet 5.5 (High)\",\"claude-opus-5-5-high\":\"Claude Opus 5.5 (High)\"",
        ""
      ]
    ];
    for (const [target, repl] of pairs) {
      if (patched.includes(target)) patched = patched.replace(target, repl);
    }
    if (patched !== raw) {
      try {
        new (require("vm").Script)(patched);
        fs.writeFileSync(pluginMainJs, patched, "utf8");
        console.log("  [OK] Patched Obsidian Antigravity plugin (cross-OS cliPath + agy v1.6 compatibility)");
      } catch (err) {
        console.warn("  [WARN] Skipped Obsidian Antigravity plugin patch due to syntax error: " + err.message);
      }
    } else if (patched.includes("U.join(t,\".gemini\",\"bin\",s)") && patched.includes("\"gemini-helium-high\"")) {
      console.log("  [OK] Obsidian Antigravity plugin already patched (cross-OS cliPath + agy v1.6 compatibility)");
    }
  }
' "$OBSIDIAN_VAULT_PATH"
echo "  [OK] Updated Obsidian plugin trustedWorkspaces: $HOME/.gemini/antigravity-obsidian/settings.json"

if [ -x "$DETECTED_BLENDER_BIN" ]; then
  echo ""
  echo "=== [6.5/7] Verifying Official Blender Lab Add-on (bl_ext.user_default.mcp) ==="
  CHECK_PY="import bpy, addon_utils; d, s = addon_utils.check('bl_ext.user_default.mcp'); ext_dir = bpy.utils.user_resource('EXTENSIONS'); print('BLENDER_MCP_EXT_STATUS:' + str(d) + '|' + str(s) + '|' + str(bpy.context.preferences.system.use_online_access) + '|' + ext_dir)"
  CHECK_OUT="$("$DETECTED_BLENDER_BIN" --background --online-mode --python-expr "$CHECK_PY" 2>&1 || true)"
  STATUS_LINE="$(printf '%s\n' "$CHECK_OUT" | grep 'BLENDER_MCP_EXT_STATUS:' | tail -n 1 || true)"
  EXT_INSTALLED=0
  EXT_ENABLED=0
  ONLINE_ENABLED=0
  if [ -n "$STATUS_LINE" ]; then
    VALS="${STATUS_LINE#BLENDER_MCP_EXT_STATUS:}"
    IFS='|' read -r D_VAL S_VAL O_VAL EXT_BASE <<< "$VALS"
    [ "$D_VAL" = "True" ] && EXT_ENABLED=1
    [ "$O_VAL" = "True" ] && ONLINE_ENABLED=1
    MANIFEST="$EXT_BASE/user_default/mcp/blender_manifest.toml"
    if [ -f "$MANIFEST" ] && grep -q 'maintainer *= *"Blender Lab"' "$MANIFEST"; then
      EXT_INSTALLED=1
    fi
  fi
  if [ "$EXT_INSTALLED" -eq 0 ]; then
    echo "  Installing official Blender Lab MCP add-on into Blender..."
    TMP_DIR="$(mktemp -d)"
    git clone --depth 1 https://projects.blender.org/lab/blender_mcp.git "$TMP_DIR/repo"
    "$DETECTED_BLENDER_BIN" --command extension build --source-dir "$TMP_DIR/repo/addon/blender_mcp_addon" --output-filepath "$TMP_DIR/mcp.zip"
    "$DETECTED_BLENDER_BIN" --command extension install-file -r user_default -e "$TMP_DIR/mcp.zip"
    rm -rf "$TMP_DIR"
    EXT_INSTALLED=1
  fi
  if [ "$EXT_INSTALLED" -eq 1 ] && { [ "$EXT_ENABLED" -eq 0 ] || [ "$ONLINE_ENABLED" -eq 0 ]; }; then
    echo "  Enabling Blender Online Access and bl_ext.user_default.mcp auto-start..."
    "$DETECTED_BLENDER_BIN" --background --online-mode --python-expr "import bpy; bpy.context.preferences.system.use_online_access = True; bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mcp'); p = bpy.context.preferences.addons['bl_ext.user_default.mcp'].preferences; p.host = 'localhost'; p.port = 9876; p.use_autostart = True; bpy.ops.wm.save_userpref()"
  elif [ "$EXT_INSTALLED" -eq 1 ]; then
    echo "  [OK] Official Blender Lab MCP add-on enabled with Online Access ($DETECTED_BLENDER_BIN)"
  fi
fi

echo ""
echo "=== [7/7] Checking NotebookLM & Gemini Notebook Official API Auth Directories ==="
NOTEBOOKLM_STATE_DIR="$HOME/Library/Application Support/notebooklm-mcp/browser_state"
mkdir -p "$NOTEBOOKLM_STATE_DIR"
NOTEBOOKLM_STATE_FILE="$NOTEBOOKLM_STATE_DIR/state.json"
if [ -f "$NOTEBOOKLM_STATE_FILE" ]; then
  echo "  [OK] NotebookLM state.json exists ($NOTEBOOKLM_STATE_FILE)"
else
  echo "  [INFO] NotebookLM state.json not found on this Mac yet (run setup_auth when needed)"
fi

GEMINI_NB_DIR="$HOME/Library/Application Support/gemini-notebook-mcp"
GEMINI_NB_DRIVE_DIR="$DRIVE_ROOT/_private_backup/gemini-notebook-mcp"
mkdir -p "$GEMINI_NB_DIR" "$GEMINI_NB_DRIVE_DIR"
chmod 700 "$GEMINI_NB_DIR" 2>/dev/null || true

for auth_file in config.json tokens.json; do
  local_f="$GEMINI_NB_DIR/$auth_file"
  drive_f="$GEMINI_NB_DRIVE_DIR/$auth_file"
  if [ -f "$local_f" ] && [ ! -f "$drive_f" ]; then
    cp "$local_f" "$drive_f"
    echo "  [OK] Backed up Gemini Notebook $auth_file -> Google Drive (_private_backup)"
  elif [ -f "$drive_f" ] && [ ! -f "$local_f" ]; then
    cp "$drive_f" "$local_f"
    chmod 600 "$local_f" 2>/dev/null || true
    echo "  [OK] Restored Gemini Notebook $auth_file <- Google Drive (_private_backup)"
  elif [ -f "$local_f" ] && [ -f "$drive_f" ]; then
    if [ "$local_f" -nt "$drive_f" ]; then
      cp "$local_f" "$drive_f"
      echo "  [OK] Synced newer local Gemini Notebook $auth_file -> Google Drive"
    elif [ "$drive_f" -nt "$local_f" ]; then
      cp "$drive_f" "$local_f"
      chmod 600 "$local_f" 2>/dev/null || true
      echo "  [OK] Synced newer Drive Gemini Notebook $auth_file -> local Mac"
    else
      echo "  [OK] Gemini Notebook $auth_file in sync ($local_f)"
    fi
  fi
done

if [ ! -f "$GEMINI_NB_DIR/tokens.json" ]; then
  echo "  [INFO] Gemini Notebook Official API not authenticated on this Mac yet (run: node .agents/mcp/gemini-notebook-mcp/cli.js auth-setup ... && login)"
fi

GA4_AUTH_DIR="$HOME/Library/Application Support/ga4-mcp"
GA4_DRIVE_DIR="$DRIVE_ROOT/_private_backup/ga4-mcp"
mkdir -p "$GA4_AUTH_DIR" "$GA4_DRIVE_DIR"
chmod 700 "$GA4_AUTH_DIR" 2>/dev/null || true

for ga4_file in service-account.json config.json; do
  local_f="$GA4_AUTH_DIR/$ga4_file"
  drive_f="$GA4_DRIVE_DIR/$ga4_file"
  if [ -f "$local_f" ] && [ ! -f "$drive_f" ]; then
    cp "$local_f" "$drive_f"
    echo "  [OK] Backed up GA4 $ga4_file -> Google Drive (_private_backup)"
  elif [ -f "$drive_f" ] && [ ! -f "$local_f" ]; then
    cp "$drive_f" "$local_f"
    chmod 600 "$local_f" 2>/dev/null || true
    echo "  [OK] Restored GA4 $ga4_file <- Google Drive (_private_backup)"
  elif [ -f "$local_f" ] && [ -f "$drive_f" ]; then
    if [ "$local_f" -nt "$drive_f" ]; then
      cp "$local_f" "$drive_f"
      echo "  [OK] Synced newer local GA4 $ga4_file -> Google Drive"
    elif [ "$drive_f" -nt "$local_f" ]; then
      cp "$drive_f" "$local_f"
      chmod 600 "$local_f" 2>/dev/null || true
      echo "  [OK] Synced newer Drive GA4 $ga4_file -> local Mac"
    else
      echo "  [OK] GA4 $ga4_file in sync ($local_f)"
    fi
  fi
done

if [ ! -f "$GA4_AUTH_DIR/service-account.json" ]; then
  echo "  [INFO] GA4 service-account.json not configured on this Mac yet (run: node .agents/mcp/ga4-mcp/cli.js auth-setup --key <path>)"
fi

ADSENSE_AUTH_DIR="$HOME/Library/Application Support/adsense-mcp"
ADSENSE_DRIVE_DIR="$DRIVE_ROOT/_private_backup/adsense-mcp"
mkdir -p "$ADSENSE_AUTH_DIR" "$ADSENSE_DRIVE_DIR"
chmod 700 "$ADSENSE_AUTH_DIR" 2>/dev/null || true

for ads_file in config.json tokens.json; do
  local_f="$ADSENSE_AUTH_DIR/$ads_file"
  drive_f="$ADSENSE_DRIVE_DIR/$ads_file"
  if [ -f "$local_f" ] && [ ! -f "$drive_f" ]; then
    cp -p "$local_f" "$drive_f"
    echo "  [OK] Backed up AdSense $ads_file -> Google Drive (_private_backup)"
  elif [ -f "$drive_f" ] && [ ! -f "$local_f" ]; then
    cp -p "$drive_f" "$local_f"
    chmod 600 "$local_f" 2>/dev/null || true
    touch -r "$drive_f" "$local_f" 2>/dev/null || true
    echo "  [OK] Restored AdSense $ads_file <- Google Drive (_private_backup)"
  elif [ -f "$local_f" ] && [ -f "$drive_f" ]; then
    if [ "$local_f" -nt "$drive_f" ]; then
      cp -p "$local_f" "$drive_f"
      echo "  [OK] Synced newer local AdSense $ads_file -> Google Drive"
    elif [ "$drive_f" -nt "$local_f" ]; then
      cp -p "$drive_f" "$local_f"
      chmod 600 "$local_f" 2>/dev/null || true
      touch -r "$drive_f" "$local_f" 2>/dev/null || true
      echo "  [OK] Synced newer Drive AdSense $ads_file -> local Mac"
    else
      echo "  [OK] AdSense $ads_file in sync ($local_f)"
    fi
  fi
done

if [ ! -f "$ADSENSE_AUTH_DIR/tokens.json" ]; then
  echo "  [INFO] AdSense API not authenticated on this Mac yet (run: node .agents/mcp/adsense-mcp/cli.js auth-setup --reuse-gemini-notebook && login)"
fi

GOOGLE_ADS_AUTH_DIR="$HOME/Library/Application Support/google-ads-mcp"
GOOGLE_ADS_DRIVE_DIR="$DRIVE_ROOT/_private_backup/google-ads-mcp"
mkdir -p "$GOOGLE_ADS_AUTH_DIR" "$GOOGLE_ADS_DRIVE_DIR"
chmod 700 "$GOOGLE_ADS_AUTH_DIR" 2>/dev/null || true

for gads_file in config.json tokens.json; do
  local_f="$GOOGLE_ADS_AUTH_DIR/$gads_file"
  drive_f="$GOOGLE_ADS_DRIVE_DIR/$gads_file"
  if [ -f "$local_f" ] && [ ! -f "$drive_f" ]; then
    cp -p "$local_f" "$drive_f"
    echo "  [OK] Backed up Google Ads $gads_file -> Google Drive (_private_backup)"
  elif [ -f "$drive_f" ] && [ ! -f "$local_f" ]; then
    cp -p "$drive_f" "$local_f"
    chmod 600 "$local_f" 2>/dev/null || true
    touch -r "$drive_f" "$local_f" 2>/dev/null || true
    echo "  [OK] Restored Google Ads $gads_file <- Google Drive (_private_backup)"
  elif [ -f "$local_f" ] && [ -f "$drive_f" ]; then
    if [ "$local_f" -nt "$drive_f" ]; then
      cp -p "$local_f" "$drive_f"
      echo "  [OK] Synced newer local Google Ads $gads_file -> Google Drive"
    elif [ "$drive_f" -nt "$local_f" ]; then
      cp -p "$drive_f" "$local_f"
      chmod 600 "$local_f" 2>/dev/null || true
      touch -r "$drive_f" "$local_f" 2>/dev/null || true
      echo "  [OK] Synced newer Drive Google Ads $gads_file -> local Mac"
    else
      echo "  [OK] Google Ads $gads_file in sync ($local_f)"
    fi
  fi
done

if [ ! -f "$GOOGLE_ADS_AUTH_DIR/tokens.json" ]; then
  echo "  [INFO] Google Ads API not authenticated on this Mac yet (run: node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id <ID> && login)"
fi

DREAMINA_MCP_AUTH_DIR="$HOME/.mcp-auth/mcp-remote-v1"
DREAMINA_MCP_DRIVE_DIR="$DRIVE_ROOT/_private_backup/dreamina-mcp"
mkdir -p "$DREAMINA_MCP_AUTH_DIR" "$DREAMINA_MCP_DRIVE_DIR"
chmod 700 "$DREAMINA_MCP_AUTH_DIR" 2>/dev/null || true

for drm_file in a5ba835851857da83c08c180d3d5a8ab_client_info.json a5ba835851857da83c08c180d3d5a8ab_tokens.json; do
  local_f="$DREAMINA_MCP_AUTH_DIR/$drm_file"
  drive_f="$DREAMINA_MCP_DRIVE_DIR/$drm_file"
  if [ -f "$local_f" ] && [ ! -f "$drive_f" ]; then
    cp -p "$local_f" "$drive_f"
    echo "  [OK] Backed up Dreamina MCP $drm_file -> Google Drive (_private_backup)"
  elif [ -f "$drive_f" ] && [ ! -f "$local_f" ]; then
    cp -p "$drive_f" "$local_f"
    chmod 600 "$local_f" 2>/dev/null || true
    touch -r "$drive_f" "$local_f" 2>/dev/null || true
    echo "  [OK] Restored Dreamina MCP $drm_file <- Google Drive (_private_backup)"
  elif [ -f "$local_f" ] && [ -f "$drive_f" ]; then
    if [ "$local_f" -nt "$drive_f" ]; then
      cp -p "$local_f" "$drive_f"
      echo "  [OK] Synced newer local Dreamina MCP $drm_file -> Google Drive"
    elif [ "$drive_f" -nt "$local_f" ]; then
      cp -p "$drive_f" "$local_f"
      chmod 600 "$local_f" 2>/dev/null || true
      touch -r "$drive_f" "$local_f" 2>/dev/null || true
      echo "  [OK] Synced newer Drive Dreamina MCP $drm_file -> local Mac"
    else
      echo "  [OK] Dreamina MCP $drm_file in sync ($local_f)"
    fi
  fi
done

if [ ! -f "$DREAMINA_MCP_AUTH_DIR/a5ba835851857da83c08c180d3d5a8ab_tokens.json" ]; then
  echo "  [INFO] Dreamina Official MCP OAuth not completed on this Mac yet (run: agy plugin enable dreamina-plugin -> approve https://dreamina.capcut.com/ai-tool/mcp-auth)"
fi

echo ""
echo "=== [7.5/7] Configuring SessionStart Hook & Auto-Sync Launchers ==="
GLOBAL_SCRIPTS_DIR="$HOME/.gemini/config/skills/pc-env-sync/scripts"
if [ -d "$GLOBAL_SCRIPTS_DIR" ]; then
  chmod +x "$GLOBAL_SCRIPTS_DIR/"*.sh 2>/dev/null || true
fi

HOOKS_JSON="$HOME/.gemini/config/hooks.json"
SESSION_HOOK_SH="$GLOBAL_SCRIPTS_DIR/session_start_sync.sh"
STOP_HOOK_SH="$GLOBAL_SCRIPTS_DIR/stop_auth_backup.sh"
if command -v node >/dev/null 2>&1; then
  node -e '
    const fs = require("fs");
    const hooksPath = process.argv[1];
    const hookScript = process.argv[2];
    const stopScript = process.argv[3];
    let obj = {};
    if (fs.existsSync(hooksPath)) {
      try { obj = JSON.parse(fs.readFileSync(hooksPath, "utf8")) || {}; } catch (_) { obj = {}; }
    }
    if (Object.prototype.hasOwnProperty.call(obj, "gitkraken")) {
      const bakPath = `${hooksPath}.bak_gitkraken`;
      if (!fs.existsSync(bakPath) && fs.existsSync(hooksPath)) {
        fs.copyFileSync(hooksPath, bakPath);
      }
      delete obj.gitkraken;
      console.log(`  [OK] Disabled high-frequency gitkraken hooks to prevent Google Drive .git/index lock contention (backup: ${bakPath})`);
    }
    obj["pc-env-sync"] = {
      SessionStart: [
        {
          type: "command",
          command: `bash "${hookScript}"`,
          timeout: 15
        }
      ],
      Stop: [
        {
          type: "command",
          command: `bash "${stopScript}"`,
          timeout: 15
        }
      ]
    };
    fs.writeFileSync(hooksPath, JSON.stringify(obj, null, 2) + "\n", "utf8");
  ' "$HOOKS_JSON" "$SESSION_HOOK_SH" "$STOP_HOOK_SH"
  echo "  [OK] Registered SessionStart & Stop hooks in: $HOOKS_JSON"
fi

LAUNCH_SH="$GLOBAL_SCRIPTS_DIR/launch_antigravity.sh"
FINISH_SH="$GLOBAL_SCRIPTS_DIR/finish_sync.sh"
DESKTOP_DIR="$HOME/Desktop"
if [ -d "$DESKTOP_DIR" ]; then
  if [ -d "/Applications/Antigravity IDE.app" ] || [ -d "$HOME/Applications/Antigravity IDE.app" ]; then
    CMD_IDE="$DESKTOP_DIR/Antigravity IDE (Auto Sync).command"
    printf '#!/usr/bin/env bash\nbash "%s" ide\n' "$LAUNCH_SH" > "$CMD_IDE"
    chmod +x "$CMD_IDE"
    echo "  [OK] Created launcher: $CMD_IDE"
  fi
  if [ -d "/Applications/Antigravity.app" ] || [ -d "$HOME/Applications/Antigravity.app" ]; then
    CMD_APP="$DESKTOP_DIR/Antigravity (Auto Sync).command"
    printf '#!/usr/bin/env bash\nbash "%s" app\n' "$LAUNCH_SH" > "$CMD_APP"
    chmod +x "$CMD_APP"
    echo "  [OK] Created launcher: $CMD_APP"
  fi
  if [ -f "$FINISH_SH" ]; then
    CMD_FIN="$DESKTOP_DIR/Antigravity (Finish Sync).command"
    printf '#!/usr/bin/env bash\nbash "%s" --pause\n' "$FINISH_SH" > "$CMD_FIN"
    chmod +x "$CMD_FIN"
    echo "  [OK] Created finish-sync launcher: $CMD_FIN"
  fi
fi

# Write macOS LaunchAgent plist now (loaded at very end AFTER record --event sync to avoid RunAtLoad re-entrancy)
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_PATH="$LAUNCH_AGENTS_DIR/com.antigravity.pc-env-sync.plist"
mkdir -p "$LAUNCH_AGENTS_DIR" "$HOME/Library/Application Support/agy"
cat > "$PLIST_PATH" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.antigravity.pc-env-sync</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>${SESSION_HOOK_SH}</string>
    <string>--logon</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StandardOutPath</key>
  <string>${HOME}/Library/Application Support/agy/logon_sync.log</string>
  <key>StandardErrorPath</key>
  <string>${HOME}/Library/Application Support/agy/logon_sync.log</string>
</dict>
</plist>
EOF
echo "  [OK] Wrote macOS logon LaunchAgent plist: $PLIST_PATH (will activate after sync completes)"

echo ""
echo "=== [7.8/7] Checking agy CLI, settings.json & Remote Agents / Remote Control Status ==="
AGY_CLI_DIR="$HOME/.gemini/antigravity-cli"
mkdir -p "$AGY_CLI_DIR"
AGY_CLI_SETTINGS="$AGY_CLI_DIR/settings.json"
if command -v node >/dev/null 2>&1; then
  "$NODE_BIN" -e '
    const fs = require("fs");
    const p = process.argv[1];
    let obj = {};
    if (fs.existsSync(p)) {
      try {
        const raw = fs.readFileSync(p, "utf8").trim();
        if (raw) obj = JSON.parse(raw);
      } catch (_) {}
    }
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) obj = {};
    if (!obj["$schema"]) {
      const next = { "$schema": "https://antigravity.google/schemas/v1/settings.json", ...obj };
      fs.writeFileSync(p, JSON.stringify(next, null, 2) + "\n", "utf8");
      console.log("  [OK] Added $schema to " + p);
    } else {
      console.log("  [OK] agy CLI settings.json schema configured: " + p);
    }
  ' "$AGY_CLI_SETTINGS"
fi

AGY_BIN=""
for cand in "$HOME/.local/bin/agy" "$HOME/.gemini/bin/agy" "$(command -v agy 2>/dev/null || true)"; do
  if [ -n "$cand" ] && [ -x "$cand" ]; then
    AGY_BIN="$cand"
    break
  fi
done
if [ -n "$AGY_BIN" ]; then
  AGY_VER="$("$AGY_BIN" --version 2>/dev/null | head -n 1 || true)"
  RC_STAT="$("$AGY_BIN" remote-control status 2>/dev/null | tr '\n' '|' | sed 's/|$//' || true)"
  echo "  [OK] agy CLI detected ($AGY_BIN): $AGY_VER"
  if [ -n "$RC_STAT" ]; then
    echo "  [INFO] Remote Control daemon: $RC_STAT"
  fi
else
  echo "  [INFO] agy CLI not installed on this Mac yet (see https://antigravity.google/docs/getting-started)"
fi

echo ""
echo "=== [7.9/7] Syncing Helper Scripts (colab_api.py / nb.py / banana_image.py / memory_ctl.py / web_guidance.py), Auto-Installing clasp/colab/gwscli & Setting Colab Project ==="
mkdir -p "$HOME/.local/bin"
export PATH="$HOME/.local/bin:$PATH"
for helper_name in colab_api.py nb.py banana_image.py memory_ctl.py web_guidance.py ai_capability_radar.py design_radar.py cascadeur_cli.py; do
  if [ -f "$WORKSPACE_ROOT/.agents/scripts/$helper_name" ]; then
    cp "$WORKSPACE_ROOT/.agents/scripts/$helper_name" "$HOME/.local/bin/$helper_name"
    chmod 755 "$HOME/.local/bin/$helper_name"
    echo "  [OK] Synced helper script -> $HOME/.local/bin/$helper_name"
  fi
done
if [ -d "$WORKSPACE_ROOT/.agents/sidecars" ]; then
  GDRIVE_ROOT="$(dirname "$(dirname "$WORKSPACE_ROOT")")"
  for sc_dir in "$WORKSPACE_ROOT/.agents/sidecars"/*; do
    if [ -f "$sc_dir/sidecar.json" ]; then
      sc_name="$(basename "$sc_dir")"
      mkdir -p "$HOME/.gemini/config/sidecars/$sc_name"
      if command -v python3 >/dev/null 2>&1; then
        python3 -c 'import pathlib, re, sys; raw = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"); raw = re.sub(r"file:///G:/[^\"/]+/git/nobuyukitakahashi", "file://" + sys.argv[3], raw); raw = re.sub(r"G:/[^\"/]+/git/nobuyukitakahashi", sys.argv[3], raw); raw = re.sub(r"file:///G:/[^\"/]+/", "file://" + sys.argv[4].rstrip("/") + "/", raw); raw = re.sub(r"G:/[^\"/]+/", sys.argv[4].rstrip("/") + "/", raw); pathlib.Path(sys.argv[2]).write_text(raw, encoding="utf-8")' "$sc_dir/sidecar.json" "$HOME/.gemini/config/sidecars/$sc_name/sidecar.json" "$WORKSPACE_ROOT" "$GDRIVE_ROOT"
      elif [ -n "${NODE_BIN:-}" ]; then
        "$NODE_BIN" -e 'const fs=require("fs"); const gd=process.argv[4].replace(/\/+$/,""); let raw=fs.readFileSync(process.argv[1],"utf8"); raw=raw.replace(/file:\/\/\/G:\/[^"\/]+\/git\/nobuyukitakahashi/g,"file://"+process.argv[3]).replace(/G:\/[^"\/]+\/git\/nobuyukitakahashi/g,process.argv[3]).replace(/file:\/\/\/G:\/[^"\/]+\//g,"file://"+gd+"/").replace(/G:\/[^"\/]+\//g,gd+"/"); fs.writeFileSync(process.argv[2],raw,"utf8");' "$sc_dir/sidecar.json" "$HOME/.gemini/config/sidecars/$sc_name/sidecar.json" "$WORKSPACE_ROOT" "$GDRIVE_ROOT"
      else
        cp "$sc_dir/sidecar.json" "$HOME/.gemini/config/sidecars/$sc_name/sidecar.json"
      fi
      echo "  [OK] Synced scheduled automation template -> $HOME/.gemini/config/sidecars/$sc_name/sidecar.json"
    fi
  done
fi
if ! command -v clasp >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
  echo "  Installing @google/clasp@3..."
  npm install -g @google/clasp@3 >/dev/null 2>&1 || true
fi
if command -v clasp >/dev/null 2>&1; then
  echo "  [OK] clasp CLI ready: $(command -v clasp)"
else
  echo "  [INFO] clasp CLI not installed (run: npm install -g @google/clasp@3)"
fi
if ! command -v colab >/dev/null 2>&1 && command -v uv >/dev/null 2>&1; then
  echo "  Installing google-colab-cli (with keyrings.alt)..."
  uv tool install --with keyrings.alt google-colab-cli >/dev/null 2>&1 || true
fi
if command -v colab >/dev/null 2>&1; then
  echo "  [OK] Google Colab CLI ready: $(command -v colab)"
else
  echo "  [INFO] Google Colab CLI not installed (run: uv tool install --with keyrings.alt google-colab-cli)"
fi
COLAB_CFG_PATH="$HOME/.config/colab-api/config.json"
if [ ! -f "$COLAB_CFG_PATH" ] && [ -f "$HOME/.local/bin/colab_api.py" ] && command -v python3 >/dev/null 2>&1; then
  DEFAULT_COLAB_PROJ="gemini-notebook-mcp-515611"
  NB_CFG_MAC="$HOME/Library/Application Support/gemini-notebook-mcp/config.json"
  if [ -f "$NB_CFG_MAC" ]; then
    DETECTED_PROJ="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); print(d.get("project_id",""))' "$NB_CFG_MAC" 2>/dev/null || true)"
    [ -n "$DETECTED_PROJ" ] && DEFAULT_COLAB_PROJ="$DETECTED_PROJ"
  fi
  python3 "$HOME/.local/bin/colab_api.py" config --project "$DEFAULT_COLAB_PROJ" >/dev/null 2>&1 || true
  [ -f "$COLAB_CFG_PATH" ] && echo "  [OK] Configured Colab quota project ($DEFAULT_COLAB_PROJ) -> $COLAB_CFG_PATH"
elif [ -f "$COLAB_CFG_PATH" ]; then
  echo "  [OK] Colab quota project config exists: $COLAB_CFG_PATH"
fi
GWS_ETAG_FILE="$HOME/.gwscli/upstream_etag.txt"
NEED_GWS_INSTALL=0
if [ ! -x "$HOME/.local/bin/gwscli" ] && ! command -v gwscli >/dev/null 2>&1; then
  NEED_GWS_INSTALL=1
fi
REMOTE_GWS_ETAG=""
if command -v curl >/dev/null 2>&1; then
  MAC_ARCH="$(uname -m)"
  if [ "$(sysctl -n sysctl.proc_translated 2>/dev/null || true)" = "1" ]; then MAC_ARCH="arm64"; fi
  if [ "$MAC_ARCH" = "arm64" ]; then GWS_PLAT="macos_silicon"; else GWS_PLAT="macos_intel"; fi
  REMOTE_GWS_ETAG="$(curl -fsSI --max-time 5 "https://dl.google.com/workspace-cli/$GWS_PLAT/gwscli" 2>/dev/null | grep -i '^etag:' | head -n 1 | sed 's/^[Ee][Tt][Aa][Gg]:[[:space:]]*//; s/\r//g; s/"//g' || true)"
fi
if [ "$NEED_GWS_INSTALL" -eq 0 ] && [ -n "$REMOTE_GWS_ETAG" ]; then
  SAVED_GWS_ETAG=""
  [ -f "$GWS_ETAG_FILE" ] && SAVED_GWS_ETAG="$(tr -d '\r\n' < "$GWS_ETAG_FILE")"
  if [ -n "$SAVED_GWS_ETAG" ] && [ "$SAVED_GWS_ETAG" != "$REMOTE_GWS_ETAG" ]; then
    echo "  New official gwscli release detected upstream (ETag $SAVED_GWS_ETAG -> $REMOTE_GWS_ETAG). Updating..."
    NEED_GWS_INSTALL=1
  elif [ -z "$SAVED_GWS_ETAG" ]; then
    mkdir -p "$HOME/.gwscli"
    printf '%s' "$REMOTE_GWS_ETAG" > "$GWS_ETAG_FILE"
  fi
fi
if [ "$NEED_GWS_INSTALL" -eq 1 ] && command -v curl >/dev/null 2>&1; then
  echo "  Installing/Updating official Google Workspace CLI (gwscli)..."
  curl -fsSL https://dl.google.com/workspace-cli/install.sh | GWSCLI_INSTALL_DIR="$HOME/.local/bin" bash >/dev/null 2>&1 || true
  if [ -n "$REMOTE_GWS_ETAG" ] && command -v gwscli >/dev/null 2>&1; then
    mkdir -p "$HOME/.gwscli"
    printf '%s' "$REMOTE_GWS_ETAG" > "$GWS_ETAG_FILE"
  fi
fi
if command -v gwscli >/dev/null 2>&1; then
  GWS_VER="$(gwscli version 2>/dev/null | head -n 1 || true)"
  GWS_AUTH="$(gwscli auth status 2>/dev/null | head -n 1 || true)"
  echo "  [OK] Google Workspace CLI ready: $(command -v gwscli) ($GWS_VER)"
  case "$GWS_AUTH" in
    *"No logged in user"*)
      echo "  [INFO] gwscli not authenticated on this Mac yet (run: gwscli auth setup --oauth_client_file=<json>; gwscli auth login)"
      ;;
    "")
      ;;
    *)
      echo "  [OK] gwscli auth status: $GWS_AUTH"
      ;;
  esac
else
  echo "  [INFO] gwscli not installed (see .agents/skills/gwscli/SKILL.md)"
fi

echo ""
echo "=== [8/8] Reconciling Official Plugins & Running 4-Machine Env Doctor ==="
DOCTOR_JS_GLOBAL="$HOME/.gemini/config/skills/pc-env-sync/scripts/env_doctor.js"
if [ ! -f "$DOCTOR_JS_GLOBAL" ]; then
  DOCTOR_JS_GLOBAL="$WORKSPACE_ROOT/.agents/skills/pc-env-sync/scripts/env_doctor.js"
fi
if [ -n "$NODE_BIN" ] && [ -f "$DOCTOR_JS_GLOBAL" ]; then
  if [ -n "$PLUGIN_PROFILE" ]; then
    "$NODE_BIN" "$DOCTOR_JS_GLOBAL" plugin-profile "$PLUGIN_PROFILE" || true
  else
    "$NODE_BIN" "$DOCTOR_JS_GLOBAL" reconcile-plugins || true
  fi
  POST_MCP_HASH=""
  if [ -f "$PRE_MCP_CFG" ] && command -v shasum >/dev/null 2>&1; then
    POST_MCP_HASH="$(shasum -a 256 "$PRE_MCP_CFG" | awk '{print $1}')"
  fi
  if [ -n "$PRE_MCP_HASH" ] && [ -n "$POST_MCP_HASH" ] && [ "$PRE_MCP_HASH" != "$POST_MCP_HASH" ]; then
    echo "  [INFO] mcp_config.json changed during sync; reload Antigravity to apply."
    "$NODE_BIN" "$DOCTOR_JS_GLOBAL" record --event sync --mcp-changed --workspace "$WORKSPACE_ROOT" >/dev/null 2>&1 || true
  else
    "$NODE_BIN" "$DOCTOR_JS_GLOBAL" record --event sync --workspace "$WORKSPACE_ROOT" >/dev/null 2>&1 || true
  fi
  "$NODE_BIN" "$DOCTOR_JS_GLOBAL" check --workspace "$WORKSPACE_ROOT" || true
fi

# Activate LaunchAgent ONLY after record --event sync has written localState so RunAtLoad does not re-trigger sync
if [ -f "${PLIST_PATH:-}" ]; then
  UID_NUM="$(id -u)"
  launchctl bootout "gui/$UID_NUM" "$PLIST_PATH" >/dev/null 2>&1 || true
  launchctl bootstrap "gui/$UID_NUM" "$PLIST_PATH" >/dev/null 2>&1 || launchctl load -w "$PLIST_PATH" >/dev/null 2>&1 || true
  echo "  [OK] Activated macOS logon LaunchAgent: $PLIST_PATH"
fi

echo ""
echo "=== Mac Environment Sync Complete (Reload Antigravity if MCP config was updated) ==="

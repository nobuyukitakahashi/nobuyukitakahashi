#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

EXPLICIT_WORKSPACE=""
CUSTOM_MESSAGE=""
PAUSE_ON_EXIT=0
DRY_RUN=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --workspace) EXPLICIT_WORKSPACE="${2:-}"; shift 2 ;;
    --message|-m) CUSTOM_MESSAGE="${2:-}"; shift 2 ;;
    --pause) PAUSE_ON_EXIT=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    *) shift ;;
  esac
done

pause_if_needed() {
  if [[ "$PAUSE_ON_EXIT" -eq 1 ]]; then
    echo ""
    read -r -p "確認後 Enter キーを押してウィンドウを閉じてください..." _
  fi
}

fail_and_exit() {
  echo ""
  echo "============================================================"
  echo "  [同期中断・エラー] 作業終了同期を安全停止しました"
  echo "============================================================"
  echo "  詳細: $1"
  echo "============================================================"
  pause_if_needed
  exit 1
}

is_agy_workspace() {
  local dir="$1"
  [[ -n "$dir" && -f "$dir/.agents/skills/pc-env-sync/SKILL.md" && -d "$dir/.git" ]]
}

resolve_workspace_root() {
  if [[ -n "$EXPLICIT_WORKSPACE" ]] && is_agy_workspace "$EXPLICIT_WORKSPACE"; then
    (cd "$EXPLICIT_WORKSPACE" && pwd); return 0
  fi
  if [[ -n "${AGY_WORKSPACE_ROOT:-}" ]] && is_agy_workspace "$AGY_WORKSPACE_ROOT"; then
    (cd "$AGY_WORKSPACE_ROOT" && pwd); return 0
  fi
  local script_dir script_cand
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  script_cand="$(cd "$script_dir/../../../.." 2>/dev/null && pwd || true)"
  if is_agy_workspace "$script_cand"; then
    echo "$script_cand"; return 0
  fi
  local cur="$PWD"
  while [[ -n "$cur" && "$cur" != "/" ]]; do
    if is_agy_workspace "$cur"; then echo "$cur"; return 0; fi
    cur="$(dirname "$cur")"
  done
  if command -v node >/dev/null 2>&1; then
    local extracted
    extracted="$(node -e '
      const fs = require("fs"), path = require("path"), os = require("os");
      for (const f of [
        path.join(os.homedir(), ".gemini/antigravity/mcp_config.json"),
        path.join(os.homedir(), ".gemini/config/mcp_config.json")
      ]) {
        if (!fs.existsSync(f)) continue;
        try {
          const j = JSON.parse(fs.readFileSync(f, "utf8"));
          for (const v of Object.values(j.mcpServers || {})) {
            for (const a of (v.args || [])) {
              if (typeof a === "string") {
                const m = a.match(/^(.+?)\/\.agents\/mcp\//);
                if (m && fs.existsSync(path.join(m[1], ".agents/skills/pc-env-sync/SKILL.md")) && fs.existsSync(path.join(m[1], ".git"))) {
                  console.log(m[1]); process.exit(0);
                }
              }
            }
          }
        } catch (_) {}
      }
    ' 2>/dev/null || true)"
    if is_agy_workspace "$extracted"; then echo "$extracted"; return 0; fi
  fi
  return 1
}

NODE_BIN="$(command -v node || true)"

is_valid_json_file() {
  local f="$1"
  local req_keys="${2:-}"
  [[ -f "$f" && -n "$NODE_BIN" ]] || return 1
  "$NODE_BIN" -e '
    const fs = require("fs");
    try {
      const raw = fs.readFileSync(process.argv[1], "utf8");
      if (!raw.trim()) process.exit(1);
      const obj = JSON.parse(raw);
      if (!obj || typeof obj !== "object") process.exit(1);
      const req = (process.argv[2] || "").split(",").filter(Boolean);
      if (req.length > 0 && !req.some((k) => Boolean(obj[k]))) process.exit(1);
      process.exit(0);
    } catch (_) { process.exit(1); }
  ' "$f" "$req_keys"
}

is_local_newer() {
  local a="$1" b="$2"
  [[ -n "$NODE_BIN" ]] || return 1
  local res
  res="$("$NODE_BIN" -e '
    const fs = require("fs");
    try {
      const diff = fs.statSync(process.argv[1]).mtimeMs - fs.statSync(process.argv[2]).mtimeMs;
      console.log(diff > 2000 ? "1" : "0");
    } catch (_) { console.log("0"); }
  ' "$a" "$b")"
  [[ "$res" = "1" ]]
}

copy_file_atomic() {
  local src="$1" dst="$2"
  mkdir -p "$(dirname "$dst")"
  local tmp="${dst}.$$.tmp"
  cp -p "$src" "$tmp"
  mv -f "$tmp" "$dst"
}

WORKSPACE_ROOT="$(resolve_workspace_root || true)"
[[ -n "$WORKSPACE_ROOT" ]] || fail_and_exit "nobuyukitakahashi ワークスペースを検出できませんでした。--workspace で明示指定してください。"
DRIVE_ROOT="$(cd "$WORKSPACE_ROOT/../.." && pwd)"

echo "============================================================"
echo "  Antigravity 作業終了同期 (finish_sync / macOS)"
echo "============================================================"
echo "  Workspace : $WORKSPACE_ROOT"
echo "  DriveRoot : $DRIVE_ROOT"
[[ "$DRY_RUN" -eq 1 ]] && echo "  Mode      : DRY-RUN"

echo ""
echo "=== [1/3] Git 健全性チェック ==="
if [[ -f "$WORKSPACE_ROOT/.git/index.lock" ]]; then
  fail_and_exit "異常検知: .git/index.lock が残留しています。絶対にコミットせず復旧してください: rm -f \"$WORKSPACE_ROOT/.git/index.lock\" && git -C \"$WORKSPACE_ROOT\" reset"
fi

SCRIPT_DIR_FIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "$NODE_BIN" && -f "$SCRIPT_DIR_FIN/env_doctor.js" ]]; then
  HEAL_FLAGS=(heal-git --workspace "$WORKSPACE_ROOT")
  [[ "$DRY_RUN" -eq 1 ]] && HEAL_FLAGS+=(--dry-run)
  "$NODE_BIN" "$SCRIPT_DIR_FIN/env_doctor.js" "${HEAL_FLAGS[@]}" || fail_and_exit "Git オブジェクト/HEAD 自動修復に失敗しました。状態を確認してください。"
fi

STATUS_ERR_FILE="$(mktemp)"
set +e
STATUS_OUT="$(git -C "$WORKSPACE_ROOT" status --porcelain -uall 2>"$STATUS_ERR_FILE")"
STATUS_EC=$?
set -e
STATUS_ERR="$(cat "$STATUS_ERR_FILE" 2>/dev/null || true)"
rm -f "$STATUS_ERR_FILE"
if [[ "$STATUS_EC" -ne 0 ]]; then
  fail_and_exit "異常検知: git status が失敗しました (${STATUS_ERR:-$STATUS_OUT})。絶対にコミットせず復旧してください: rm -f \"$WORKSPACE_ROOT/.git/index\" && git -C \"$WORKSPACE_ROOT\" reset"
fi

HEAD_COUNT="$(git -C "$WORKSPACE_ROOT" ls-tree -r --name-only HEAD 2>/dev/null | wc -l | tr -d ' ')"
CHANGED_COUNT=0
STAGED_DELETED_COUNT=0
if [[ -n "$STATUS_OUT" ]]; then
  CHANGED_COUNT="$(printf '%s\n' "$STATUS_OUT" | wc -l | tr -d ' ')"
  STAGED_DELETED_COUNT="$(printf '%s\n' "$STATUS_OUT" | grep -c '^D ' || true)"
fi

if [[ "$HEAD_COUNT" -ge 50 && $(( STAGED_DELETED_COUNT * 100 )) -ge $(( HEAD_COUNT * 80 )) ]]; then
  fail_and_exit "異常検知: 大量ファイル削除扱い (D =$STAGED_DELETED_COUNT / HEAD=$HEAD_COUNT) を検出したため緊急停止しました。rm -f \"$WORKSPACE_ROOT/.git/index\" && git -C \"$WORKSPACE_ROOT\" reset で復旧してください。"
fi
echo "  [OK] Git インデックス正常 (HEAD=$HEAD_COUNT, changed=$CHANGED_COUNT)"

if [[ -n "$STATUS_OUT" && -n "$NODE_BIN" ]]; then
  SECRET_HITS="$("$NODE_BIN" -e '
    const re = /(^|\/)(\.env($|\.(?!example$|sample$|template$))|id_(ed25519|rsa|ecdsa)[^\/]*|tokens?\.json$|service-account\.json$|ga4-service-account\.json$|adsense-config\.json$|adsense-tokens\.json$|google-ads-config\.json$|google-ads-tokens\.json$|gemini-notebook-config\.json$|gemini-notebook-tokens\.json$|client_secret[^\/]*\.json$|\.clasprc\.json$|[^\/]+\.(key|pem|ppk|agyvault|pfx))$/i;
    const hits = new Set();
    for (const line of (process.argv[1] || "").split(/\r?\n/)) {
      if (line.length < 4) continue;
      const body = line.slice(3).trim();
      const m = body.match(/^(.+?)\s+->\s+(.+)$/);
      const paths = m ? [m[1].trim().replace(/^"|"$/g, ""), m[2].trim().replace(/^"|"$/g, "")] : [body.replace(/^"|"$/g, "")];
      for (const p of paths) {
        if (re.test(p)) hits.add(p);
      }
    }
    if (hits.size) console.log([...hits].join(", "));
  ' "$STATUS_OUT")"
  if [[ -n "$SECRET_HITS" ]]; then
    fail_and_exit "安全停止: 秘密ファイル候補が検出されました: $SECRET_HITS。.gitignore へ除外してから再実行してください。"
  fi
  CONFLICT_HITS="$("$NODE_BIN" -e '
    const re = / \([0-9]+\)(\/|$|\.)/;
    const hits = [];
    for (const line of (process.argv[1] || "").split(/\r?\n/)) {
      if (line.length < 4 || line.slice(0, 2).includes("D")) continue;
      const body = line.slice(3).trim().replace(/^"|"$/g, "");
      if (re.test(body) && !hits.includes(body)) hits.push(body);
    }
    if (hits.length) console.log(hits.slice(0, 5).join(", "));
  ' "$STATUS_OUT")"
  if [[ -n "$CONFLICT_HITS" ]]; then
    fail_and_exit "安全停止: Google Drive 競合コピー (' (1)' 等) が未整理です: $CONFLICT_HITS。正本へ統合・削除してから再実行してください。"
  fi
fi

echo ""
echo "=== [2/3] Git コミット ＆ GitHub プッシュ ==="
GIT_SUMMARY="変更なし（最新同期済み）"
if [[ "$CHANGED_COUNT" -gt 0 ]]; then
  HOST_SHORT="$(hostname -s 2>/dev/null || hostname)"
  STAMP="$(date '+%Y-%m-%d %H:%M')"
  COMMIT_MSG="${CUSTOM_MESSAGE:-chore(sync): end-of-session sync ($HOST_SHORT $STAMP)}"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "  [DRY-RUN] Would commit $CHANGED_COUNT change(s): $COMMIT_MSG"
    GIT_SUMMARY="DRY-RUN ($CHANGED_COUNT 件の変更を検出)"
  else
    git -C "$WORKSPACE_ROOT" add -A || fail_and_exit "git add に失敗しました。"
    if ! git -C "$WORKSPACE_ROOT" diff --cached --quiet; then
      git -C "$WORKSPACE_ROOT" commit -m "$COMMIT_MSG" || fail_and_exit "git commit に失敗しました。"
      GIT_SUMMARY="コミット完了 ($CHANGED_COUNT 件)"
    else
      echo "  [OK] ステージ対象の実質的な変更はありませんでした。"
    fi
  fi
else
  echo "  [OK] 未コミットの変更はありません。"
fi

AHEAD_COUNT="$(git -C "$WORKSPACE_ROOT" rev-list --count origin/main..HEAD 2>/dev/null || echo 0)"
if [[ "$AHEAD_COUNT" -gt 0 ]]; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "  [DRY-RUN] Would push $AHEAD_COUNT commit(s) to origin/main"
  else
    git -C "$WORKSPACE_ROOT" push origin main || fail_and_exit "git push origin main に失敗しました（リモート先行更新の可能性があります。強制プッシュはせず git pull --rebase origin main を確認してください）。"
    GIT_SUMMARY="$GIT_SUMMARY / GitHub プッシュ完了 ($AHEAD_COUNT コミット)"
  fi
else
  echo "  [OK] GitHub (origin/main) と完全一致しています。"
fi
HEAD_SHORT="$(git -C "$WORKSPACE_ROOT" rev-parse --short HEAD 2>/dev/null || echo unknown)"

echo ""
echo "=== [3/3] 認証トークンの Google Drive バックアップ ==="
AUTH_BACKED_UP=0
if [[ -d "$DRIVE_ROOT/_private_backup" ]]; then
  sync_auth_out() {
    local src="$1" dst="$2" req="$3" label="$4"
    is_valid_json_file "$src" "$req" || return 0
    local need=0
    if ! is_valid_json_file "$dst" "$req"; then
      need=1
    elif is_local_newer "$src" "$dst"; then
      need=1
    fi
    if [[ "$need" -eq 1 ]]; then
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "  [DRY-RUN] Would backup $label -> _private_backup"
      else
        copy_file_atomic "$src" "$dst"
        echo "  [OK] Backed up $label -> Google Drive (_private_backup)"
      fi
      AUTH_BACKED_UP=$((AUTH_BACKED_UP + 1))
    fi
  }
  sync_auth_out "$HOME/Library/Application Support/gemini-notebook-mcp/config.json" "$DRIVE_ROOT/_private_backup/gemini-notebook-mcp/config.json" "" "Gemini Notebook config.json"
  sync_auth_out "$HOME/Library/Application Support/gemini-notebook-mcp/tokens.json" "$DRIVE_ROOT/_private_backup/gemini-notebook-mcp/tokens.json" "refresh_token,access_token" "Gemini Notebook tokens.json"
  sync_auth_out "$HOME/Library/Application Support/ga4-mcp/service-account.json" "$DRIVE_ROOT/_private_backup/ga4-mcp/service-account.json" "private_key,client_email" "GA4 service-account.json"
  sync_auth_out "$HOME/Library/Application Support/ga4-mcp/config.json" "$DRIVE_ROOT/_private_backup/ga4-mcp/config.json" "" "GA4 config.json"
  sync_auth_out "$HOME/Library/Application Support/adsense-mcp/config.json" "$DRIVE_ROOT/_private_backup/adsense-mcp/config.json" "" "AdSense config.json"
  sync_auth_out "$HOME/Library/Application Support/adsense-mcp/tokens.json" "$DRIVE_ROOT/_private_backup/adsense-mcp/tokens.json" "refresh_token,access_token" "AdSense tokens.json"
  sync_auth_out "$HOME/Library/Application Support/google-ads-mcp/config.json" "$DRIVE_ROOT/_private_backup/google-ads-mcp/config.json" "" "Google Ads config.json"
  sync_auth_out "$HOME/Library/Application Support/google-ads-mcp/tokens.json" "$DRIVE_ROOT/_private_backup/google-ads-mcp/tokens.json" "refresh_token,access_token" "Google Ads tokens.json"
  if [[ "$AUTH_BACKED_UP" -eq 0 ]]; then
    echo "  [OK] 全認証ファイルはすでに最新状態です。"
  fi
else
  echo "  [WARN] Google Drive _private_backup が見つかりません。認証バックアップをスキップしました。"
fi

SCRIPT_DIR_FIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCTOR_JS_FIN="$SCRIPT_DIR_FIN/env_doctor.js"
if [[ "$DRY_RUN" -eq 0 && -n "$NODE_BIN" && -f "$DOCTOR_JS_FIN" ]]; then
  "$NODE_BIN" "$DOCTOR_JS_FIN" record --event finish --workspace "$WORKSPACE_ROOT" >/dev/null 2>&1 || true
fi

echo ""
echo "============================================================"
echo "  [同期完了] 作業終了同期が正常に完了しました"
echo "============================================================"
echo "  HEAD       : $HEAD_SHORT (origin/main 同期済み)"
echo "  Git状態    : $GIT_SUMMARY"
echo "  認証同期   : 更新バックアップ $AUTH_BACKED_UP 件"
echo "  次の手順   : Antigravity を閉じ、Google Drive の同期完了を確認してから他PCへ切り替えてください。"
echo "============================================================"
pause_if_needed

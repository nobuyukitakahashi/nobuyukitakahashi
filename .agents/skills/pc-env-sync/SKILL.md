---
name: pc-env-sync
description: >-
  Windows/macOS複数PC間で Git・SSH・グローバルスキル/ルール・全MCPサーバー（Obsidian/Blender/Adobe/PTGui/Moho/NotebookLM等）と認証情報を一括同期するスキル。
  「環境同期して」「別PC初期設定」や /pc-env-sync 実行時に使用。
---

# マルチPC環境同期スキル (`/pc-env-sync`)

## 概要
PCローカル依存設定（`~/.gitconfig`, `~/.ssh/config`, `~/.gemini/config/` グローバルスキル・単一ソースマスタールール、全MCPサーバー設定、Blender公式アドオン、Moho Lua 5.4 Bridge、Gemini Notebook / GA4 認証のGoogle Drive双方向同期、SessionStart自動同期フック＆起動ショートカット）を一括同期する。
- **ローカル標準配置（`.git/index` 破損防止）**: リポジトリ本体はクラウド同期外のローカル（Windows: `C:\dev\nobuyukitakahashi` / macOS: `~/dev/nobuyukitakahashi`）を最優先で自動検出し、Google Drive ルート（`obsidian/`・`_private_backup/`）とは**独立解決**する。
- **近接稼働安全化**: 排他ロック（`pc_env_sync.lock`）・設定/トークンのJSON検証＆アトミック置換・`git config --global pull.rebase true` / `rebase.autoStash true` / `fetch.prune true` を自動適用する。

## 実行手順
1. **OS別同期スクリプト実行**:
   - **Windows**:
     ```powershell
     $s = @(".agents\skills\pc-env-sync\scripts\sync_pc_env.ps1", "$env:USERPROFILE\.gemini\config\skills\pc-env-sync\scripts\sync_pc_env.ps1") | Where-Object { Test-Path $_ } | Select-Object -First 1
     if (-not $s) { throw "sync_pc_env.ps1 が見つかりません。" }
     powershell -NoProfile -ExecutionPolicy Bypass -File $s
     ```
     （※明示時は `-WorkspaceRoot "<パス>"`）
   - **macOS**:
     ```bash
     for s in ".agents/skills/pc-env-sync/scripts/sync_mac_env.sh" "$HOME/.gemini/config/skills/pc-env-sync/scripts/sync_mac_env.sh"; do
       if [ -f "$s" ]; then bash "$s"; break; fi
     done
     ```
     （※明示時は `--workspace "<パス>"`）
2. **NotebookLM MCP 認証確認**: `notebooklm-research` の `get_health` を確認し、`authenticated: false` の場合のみ `setup_auth` 起動を案内する（リダイレクト待機が残った場合は `chrome_profile` から `AuthManager.saveBrowserState()` で `state.json` 保存）。
3. **完了報告**: 検出パス・Git同期・スキル/ルール同期・Blender/Moho/各MCP状態・SSH鍵有無・NotebookLM認証状態を簡潔に報告し、`mcp_config.json` 更新時は Antigravity リロードを案内。

## SSH秘密鍵の暗号化バックアップ／復元（`ssh_vault.js`）
秘密鍵・パスワードは GitHub・チャット・ワークスペースへ絶対保存せず、ユーザー端末で直接実行してもらう（保存先：`<DriveRoot>/_private_backup/ssh/ssh_keys_latest.agyvault` AES-256-GCM）：
- バックアップ：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" backup`
- 復元（既存退避＋権限自動設定）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" restore`
- 検証（読取専用）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" verify`

## 大容量クリエイティブ資産の自動双方向同期（`sync_media.js`）
`.git` を含まない専用 Google Drive 領域（`<DriveRoot>/_media_sync/nobuyukitakahashi/`）を仲介し、`.gitignore` 対象の大容量バイナリ（`.mp4`, `.blend`, `.psd`, `.aep`, `.prproj`, `.moho`, `.pts` 等）のみを Win ⇄ Mac 間で自動双方向同期する（`/pc-env-sync` 実行時および `SessionStart` バックグラウンド 10分周期で標準稼働。スキップ時は `-SkipMedia` / `--skip-media`）：
- 差分確認：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/sync_media.js" status -v`
- 手動即時同期：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/sync_media.js" sync`
- ※ 排他ロック（`sync_media.lock`）・アトミック置換・競合時保全（`.sync-conflict-<host>-<timestamp>`）対応。

## MacBook Pro ⇄ Windows Notebook PC 近接稼働の自動同期仕様
- **3段階 SessionStart フック**（`session_start_sync.ps1` / `.sh`）：
  1. **毎回即時（クールダウン60秒）**：ローカルリポジトリで `git pull --rebase --autostash origin main` を実行。
  2. **フル環境同期**：`.agents/` に更新を検知した場合は**クールダウンを無視して即座に**スキル・ルール・MCP・認証情報をフル同期（通常時も2時間クールダウンで自動実行）。
  3. **大容量メディア自動同期（クールダウン10分）**：バックグラウンドで `sync_media.js sync` を実行し、Google Drive `_media_sync` 経由で Win ⇄ Mac のクリエイティブバイナリを自動同期。
- **Mac 側ワンコマンド完全移行**：`bash "<DriveRoot>/_private_backup/ssh/mac_setup.sh"` で SSH 確認 → `~/dev/nobuyukitakahashi` クローン → `sync_mac_env.sh`（コード＋メディア＋認証一括同期）まで自動完結。

## Remote Agents（クラウドVM）・Remote Control 連携
- PC非保有・電源OFF状態でのサブ機運用は [remote-agents](../remote-agents/SKILL.md)（`agy --remote-agent` / `antigravity.google`）を使用する。
- クラウドVMへ `gemini-notebook-mcp` 認証（`config.json` / `tokens.json`）を渡す場合は Git へ入れず、Remote Project の **Upload Files**（`/home/antigravity/upload/`）経由で引き渡す（[gemini-notebook](../gemini-notebook/SKILL.md)）。

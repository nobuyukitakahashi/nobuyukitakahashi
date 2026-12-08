---
name: pc-env-sync
description: Win/Mac間のGit・SSH・スキル/ルール・全MCP・プラグイン・認証情報の一括同期（/pc-env-sync）。
---

# マルチPC環境同期スキル (`/pc-env-sync`)

## 概要
PCローカル依存設定（`~/.gitconfig`, `~/.ssh/config`, `~/.gemini/config/` グローバルスキル・単一ソースマスタールール、全MCPサーバー設定、Blender/Moho連携、`gwscli`、API認証のGoogle Drive双方向同期、自動同期フック＆ショートカット）を一括同期する。詳細運用（SSH Vault・Google Drive 4防御・プラグイン統制一覧）は [`references/fleet-and-governance.md`](references/fleet-and-governance.md) を参照。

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

## 4台マルチPC（Win×3＋Mac×1）起動時環境確認 ＆ スマート自動同期
1. **Win/Mac 共通診断エンジン（`env_doctor.js`）**:
   - 単独診断：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/env_doctor.js" check --fetch`
   - プラグイン自動統一：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/env_doctor.js" reconcile-plugins`（`/pc-env-sync` 末尾で自動実行）
2. **3段自動同期アーキテクチャ**:
   - **OSログイン時自動同期**: Windows タスクスケジューラ `Antigravity-Startup-EnvSync`／macOS `LaunchAgents` でログイン直後に差分検知＆同期。
   - **起動前ランチャー（推奨）**: `Antigravity (Auto Sync)`（`launch_antigravity.ps1` / `.sh`）が起動前に `env_doctor.js check --fetch` を実行し、差分がある時だけ同期→AGY起動。
   - **`SessionStart` スマート差分フック**: 他PC更新・ルール/スキル/MCP/認証差分を検知した時のみ裏同期を起動。警告・競合・MCPリロード要時はセッション冒頭へ自動通知。
3. **4台フリート状態＆衝突ガード**: `<DriveRoot>/_private_backup/fleet/active_machine.json` と `fleet_status.json` により他PCの未push/稼働中状態を自動検知し、`finish_sync` 完了時に安全解放する。

## 関連リファレンス
- SSH Vault・Google Drive 4防御・Remote Agents・プラグイン統制：[`references/fleet-and-governance.md`](references/fleet-and-governance.md)
- Windows 非対話ツール導入手順：[`references/windows-noninteractive-install.md`](references/windows-noninteractive-install.md)
- 終了同期・自動Git同期手順：[`auto-git-sync`](../auto-git-sync/SKILL.md)

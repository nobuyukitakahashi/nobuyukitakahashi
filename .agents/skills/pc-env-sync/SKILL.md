---
name: pc-env-sync
description: Win/Mac間のGit・SSH・スキル/ルール・全MCP・プラグイン・認証情報の一括同期（/pc-env-sync）。
---

# マルチPC環境同期スキル (`/pc-env-sync`)

## 概要
PCローカル依存設定（`~/.gitconfig`, `~/.ssh/config`, `~/.gemini/config/` グローバルスキル・単一ソースマスタールール、全MCPサーバー設定、Blender公式アドオン、Moho Lua 5.4 Bridge、公式 Google Workspace CLI `gwscli` 自動導入・認証状態確認、Gemini Notebook / GA4 / AdSense / Google Ads 認証のGoogle Drive双方向同期、SessionStart/Stop自動同期フック＆起動・終了ショートカット）を一括同期する。ワークスペース実パス・Google Drive・Obsidian Vault は自動探索される。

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
   - 単独診断：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/env_doctor.js" check --fetch`（AGY CLI・Git・Node・Python・`gwscli`・`GEMINI_API_KEY`・SSH鍵・マスタールール・全スキル/カスタムエージェント・公式プラグイン統制・MCPパス・認証鮮度・OSログイン自動同期・4台フリート衝突を一括判定）。
   - プラグイン自動統一：`node ... env_doctor.js reconcile-plugins`（`/pc-env-sync` 末尾で自動実行）。
2. **3段自動同期アーキテクチャ**:
   - **OSログイン時自動同期**: Windows タスクスケジューラ `Antigravity-Startup-EnvSync`（非特権時 Startup `.lnk` フォールバック）／macOS `~/Library/LaunchAgents/com.antigravity.pc-env-sync.plist` でログイン直後に差分検知＆同期。
   - **起動前ランチャー（推奨）**: `Antigravity (Auto Sync)`（`launch_antigravity.ps1` / `.sh`）が起動前に `env_doctor.js check --fetch` を実行し、差分がある時だけ同期→AGY起動（MCP設定変更時も再起動不要）。
   - **`SessionStart` スマート差分フック**: 従来の6時間固定クールダウンを廃止し、他PC更新・ルール/スキル/MCP/認証差分を検知した時のみ裏同期を起動。警告・競合・MCPリロード要時はセッション冒頭へ `injectSteps` で自動通知（問題ゼロ時は無音 `{}`）。
3. **4台フリート状態＆衝突ガード**: `<DriveRoot>/_private_backup/fleet/active_machine.json` と `fleet_status.json` により他PCの未push/稼働中状態を自動検知し、`finish_sync` 完了時に安全解放する。

## SSH秘密鍵の暗号化バックアップ／復元（`ssh_vault.js`）
秘密鍵・パスワードは GitHub・チャット・ワークスペースへ絶対保存せず、ユーザー端末で直接実行してもらう（保存先：`<DriveRoot>/_private_backup/ssh/ssh_keys_latest.agyvault` AES-256-GCM）：
- バックアップ：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" backup`
- 復元（既存退避＋権限自動設定）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" restore`
- 検証（読取専用）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" verify`

## Remote Agents（クラウドVM）・Remote Control 連携 ＆ Google Drive 4防御運用
- **1台限定＋4防御ルール（Google Drive 上 Git 運用）**:
  1. Google Drive で `nobuyukitakahashi` を**オフライン利用可（ミラーリング）**に設定。
  2. `hooks.json` の高頻度 GitKraken フックを退避無効化し、単体 PC 内の `.git/index` ロック衝突を抑止（`sync_pc_env.ps1` / `sync_mac_env.sh` で自動適用・`hooks.json.bak_gitkraken` 保全）。
  3. Win ⇄ Mac OS 差異対策（`core.filemode=false`, `core.autocrlf=false`, `core.precomposeunicode=true`）をグローバル＋リポジトリ `.git/config` へ自動適用。
  4. 作業終了時は必ず `git push` → アプリ終了 → Google Drive 同期完了を確認。異常時はコミットせず `.git/index.lock`/`.git/index` 削除 → `git reset` で 5 秒復旧。
- **作業終了同期（Win / Mac 共通）**:
  - チャットで「**作業終了**」または「**業務終了**」と伝えるか、デスクトップの **「Antigravity (Finish Sync)」** ショートカット（`finish_sync.ps1` / `finish_sync.sh`）を実行すると、Git 健全性確認 → コミット → GitHub push → 認証トークン押し上げを行い、同期完了メッセージを表示する（アプリは自動終了しない）。
  - さらに `Stop` フック（`stop_auth_backup.ps1` / `.sh`）により、`.git/` に一切触れず認証トークン更新分のみ自動で Google Drive `_private_backup` へバックアップする。
- **Remote Control 併用**: メイン PC 起動中に別端末から操作する場合は `agy remote-control` を併用し、同期衝突をゼロ化する（詳細：[remote-agents](../remote-agents/SKILL.md)）。
- **Remote Agents**: PC非保有・電源OFF状態でのサブ機運用は `agy --remote-agent` / `antigravity.google` を使用し、クラウドVMへ `gemini-notebook-mcp` 認証を渡す場合は Git へ入れず Remote Project の **Upload Files**（`/home/antigravity/upload/`）経由で引き渡す（[gemini-notebook](../gemini-notebook/SKILL.md)）。
- **Windows 非対話ツール導入定石**: UAC 待ちハング回避手順は [windows-noninteractive-install.md](references/windows-noninteractive-install.md) を参照。

## プラグイン常駐ガバナンス ＆ JIT MCP 統制（`<skills>` / `<mcp_servers>` 予算保護）
- **常時有効コアプラグイン（3種）**: `global-master-rules`, `gdocs`, `gsheets`
- **オンデマンド切替プラグイン（普段 `disabled`・必要時のみUI 1クリックまたは `agy plugin enable` でライブON）**: `canva`（7スキル/31ツール）, `figma`（18スキル/51ツール）, `neon-db-plugin`（143ツール）, `blender-live-plugin`（26ツール）, `meshy`, `chrome-devtools-plugin`, `gemini-api`, `google-developer-knowledge`, `google-antigravity-sdk`
- **常駐MCP Core プロファイル（デフォルト `-McpProfile core`）**: `notebooklm-research` のみ（`disabledTools` で厳選6ツール公開）。自作10種（Adobe/Moho/PTGui/GA4/AdSense/Google Ads/Gemini Notebook）＋`m365-personal` は `cli.js` オンデマンド実行、Obsidian は直接ファイル操作＋`memory_ctl.py` へ統一（全MCP再展開が必要なメンテ時のみ `-McpProfile full` / `--mcp-profile full` を使用）。
- **既定OFF・案件別有効化（7種）**:
  - 重量専門プラグイン3種（`robotics` 26・`cloudflare` 24・`data-agent-kit-plugin` 22）は `<skills>` コンテキスト上限超過を防ぐため既定 `agy plugin disable <name>` とし、該当案件時のみ一時 `enable` する。
  - Google Workspace 個別4種（`gcalendar`, `gdrive`, `gmail`, `gslides`）は 2027-02 REST制限対応の公式 `gwscli`（[`/gwscli`](../gwscli/SKILL.md)）へ一本化して常駐OFFとする（精密A4組版の `gdocs`・表書式の `gsheets` のみ維持）。
- **プラグインMCP二重登録禁止**: `meshy_meshy`（や `cloudflare_cloudflare`）は公式プラグインの `<plugin>_<server>` 標準自動命名であるため、`mcp_config.json` へ手動で同名サーバーを重複定義してはならない。

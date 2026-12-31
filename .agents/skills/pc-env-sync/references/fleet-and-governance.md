# マルチPC環境同期：SSH Vault・Google Drive 4防御・プラグイン統制リファレンス

[`SKILL.md`](../SKILL.md) から分離した詳細運用リファレンスです。

---

## 1. SSH秘密鍵の暗号化バックアップ／復元（`ssh_vault.js`）
秘密鍵・パスワードは GitHub・チャット・ワークスペースへ絶対保存せず、ユーザー端末で直接実行します（保存先：`<DriveRoot>/_private_backup/ssh/ssh_keys_latest.agyvault` AES-256-GCM）：
- バックアップ：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" backup`
- 復元（既存退避＋権限自動設定）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" restore`
- 検証（読取専用）：`node "$HOME/.gemini/config/skills/pc-env-sync/scripts/ssh_vault.js" verify`

---

## 2. 自律 Git 同期（着手前・完了後・終了同期）＆ Google Drive 4防御・Remote 連携
- **1台限定＋4防御ルール（Google Drive 上 Git 運用）**:
  1. Google Drive で `nobuyukitakahashi` を**オフライン利用可（ミラーリング）**に設定。
  2. `hooks.json` の高頻度 GitKraken フックを退避無効化し、単体 PC 内の `.git/index` ロック衝突を抑止（`sync_pc_env.ps1` / `sync_mac_env.sh` で自動適用・`hooks.json.bak_gitkraken` 保全）。
  3. Win ⇄ Mac OS 差異対策（`core.filemode=false`, `core.autocrlf=false`, `core.precomposeunicode=true`）をグローバル＋リポジトリ `.git/config` へ自動適用。
  4. **着手前・完了後同期**: 着手前は `git status -s` ➔ `git pull origin main`（`.git/index.lock` 残留・`.git/objects/?? (1)` 競合・`bad object HEAD`・大量 `D `/`??` 異常時はコミットせず `node .agents/skills/pc-env-sync/scripts/env_doctor.js heal-git` で無破壊修復）。変更完了時は一時ファイル除外を確認後 `git add` ➔ `git commit -m "<feat/fix/chore/docs>: ..."` ➔ `git push origin main`。
- **「作業終了」「業務終了」一言連携（ゼロ探索・1コマンド即実行）**:
  - 「**作業終了**」「**業務終了**」「**終了同期して**」「**今日はいったん終了**」「**終了して**」等の指示時は、事前探索（`read_file` / `git status` / `Test-Path` 等）やモデル切替確認を**一切省略**し、Git健全性確認・自動修復・競合コピー遮断・自動コミット・GitHub push・認証バックアップを内蔵する以下1コマンドを即実行して結果を報告する（アプリは自動終了しない・デスクトップの「Antigravity (Finish Sync)」からも実行可）：
    - **Windows**: `powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\pc-env-sync\scripts\finish_sync.ps1"`
    - **macOS**: `bash "$HOME/.gemini/config/skills/pc-env-sync/scripts/finish_sync.sh"`
  - さらに `Stop` フック（`stop_auth_backup.ps1` / `.sh`）により、`.git/` に一切触れず認証トークン更新分のみ自動で Google Drive `_private_backup` へバックアップする。
- **Remote Control 併用**: メイン PC 起動中に別端末から操作する場合は `agy remote-control` を併用し、同期衝突をゼロ化する（詳細：[remote-agents](../../remote-agents/SKILL.md)）。
- **Remote Agents**: PC非保有・電源OFF状態でのサブ機運用は `agy --remote-agent` / `antigravity.google` を使用し、クラウドVMへ `gemini-notebook-mcp` 認証を渡す場合は Git へ入れず Remote Project の **Upload Files**（`/home/antigravity/upload/`）経由で引き渡す（[gemini-notebook](../../gemini-notebook/SKILL.md)）。
- **Windows 非対話ツール導入定石**: UAC 待ちハング回避手順は [windows-noninteractive-install.md](windows-noninteractive-install.md) を参照。

---

## 3. プラグイン常駐ガバナンス ＆ JIT MCP 統制（`<skills>` / `<mcp_servers>` 予算保護）
- **常時有効コアプラグイン（1種）**: `global-master-rules`
- **デザイン＆音楽/メディアJITプロファイル（`design` / `suno` / `media` ⇄ `core` 12時間TTL自動復帰）**:
  - `design`（`mobbin`・`stitch`・`figma`）、`suno`（`suno-mcp-plugin` 公式SunoリモートMCP 約63ツール）、`media`（`suno-mcp-plugin`・`dreamina-plugin`・`kling-ai`）は `node .agents/skills/pc-env-sync/scripts/env_doctor.js plugin-profile <design|suno|media>`（または `sync_pc_env.ps1 -PluginProfile <name>` / `sync_mac_env.sh --plugin-profile <name>`）で一括有効化＆12時間リース保護し、`SessionStart` 自動同期による意図しない途中OFFを抑止する。作業終了時（`plugin-profile core`）またはTTL期限切れ時は自動的に `disabled` へ復帰する。
- **オンデマンド切替プラグイン（普段 `disabled`・必要時のみUI 1クリックまたは `agy plugin enable` でライブON）**: `gdocs` / `gsheets`（日常操作は `gwscli` で代替・精密 Docs 組版 / Sheets 書式・Remote Agents 時のみ一時 ON）, `canva`（7スキル/31ツール）, `neon-db-plugin`（143ツール）, `blender-live-plugin`（26ツール）, `cascadeur-mcp-plugin`（Cascadeur 2026.3+ 公式ローカルStreamable HTTP MCP 12ツール＋7ドキュメント・普段0トークン隔離・CLI `cascadeur_cli.py` 併用）, `suno-mcp-plugin`（公式SunoリモートMCP）, `dreamina-plugin`（Dreamina 公式 Remote MCP `https://www.dreamina.com/mcp`＋`dreamina-canvas` CLI＋NLE連携・普段0トークン隔離）, `kling-ai`（Kling AI 公式リモートMCP 21ツール＋画像/動画生成3スキル・普段0トークン隔離、案件時のみ `agy plugin enable kling-ai`）, `adobe-express-plugin`（Adobe Express 3層ハイブリッド制御スキル・普段0トークン隔離）, `modern-web-guidance-plugin`（Google公式最新HTML/CSS/JSベストプラクティス・普段0トークン隔離、Web制作/保守時は `~/.local/bin/web_guidance.py` で0トークン動的参照）, `meshy`, `chrome-devtools-plugin`, `gemini-api`, `google-developer-knowledge`, `google-antigravity-sdk`
- **常駐MCP Core プロファイル（デフォルト `-McpProfile core`）**: `notebooklm-research` のみ（`disabledTools` で厳選6ツール公開）。自作11種（Adobe 5種［Illustrator/Photoshop/Premiere/After Effects/Adobe Express］/Moho/PTGui/GA4/AdSense/Google Ads/Gemini Notebook）＋`m365-personal` は `cli.js` オンデマンド実行、ElevenLabs はゼロ依存 `elevenlabs_cli.py` で0トークン実行（リモートOAuth MCP `https://api.elevenlabs.io/v1/mcp` の235ツール展開が必要な対話エージェント編集時のみ `-McpProfile full` / `--mcp-profile full` を使用）、Obsidian は直接ファイル操作＋`memory_ctl.py` へ統一。
- **既定OFF・案件別有効化（5種）＋重複アンインストール統制（2種）**:
  - 重量専門プラグイン3種（`robotics` 26・`cloudflare` 24・`data-agent-kit-plugin` 22）は `<skills>` コンテキスト上限超過を防ぐため既定 `agy plugin disable <name>` とし、該当案件時のみ一時 `enable` する。
  - Google Workspace 個別プラグインのうち完全重複の2種（`gcalendar`, `gmail`）は 2027-02 REST制限対応の公式 `gwscli`（[`/gwscli`](../../gwscli/SKILL.md)）へ一本化してアンインストール済み（`env_doctor.js reconcile-plugins` で全PC自動削除）、残る4種（`gdocs`, `gsheets`, `gdrive`, `gslides`）も常駐OFFとし、精密A4組版・表書式・Remote Agents 時のみ一時 `agy plugin enable` する。
- **プラグインMCP二重登録禁止**: `meshy_meshy`（や `cloudflare_cloudflare`）は公式プラグインの `<plugin>_<server>` 標準自動命名であるため、`mcp_config.json` へ手動で同名サーバーを重複定義してはならない。

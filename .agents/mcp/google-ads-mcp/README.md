# Google Ads API (v26 REST) Local MCP Server & CLI (`google-ads`)

Google 公式 **Google Ads API v26（`https://googleads.googleapis.com/v26`）** へ OAuth 2.0（PKCE S256・`refresh_token` 自動更新）で接続し、YouTube 動画広告（Demand Gen / Video）の分析・作成・配信 ON/OFF・予算制御を課金セーフティ付きで実行する外部依存ゼロのローカル MCP サーバー ＆ CLI ブリッジです。

## 課金事故防止ガード（組み込み済み）
1. **新規キャンペーンは必ず `PAUSED`（一時停止）で作成**：作成直後に意図せず課金開始されることを物理防止。
2. **日予算ハード上限キャップ（デフォルト `¥10,000/日`）**：上限を超える予算作成・変更は API 送信前にブロック（明示変更は `set_safety_limits`）。
3. **全変更系ツールで `validate_only: true` 対応**：本番適用前に Google Ads API 側でドライラン検証可能。

## 認証仕様（2026年9月 Developer Token 廃止対応）
- 旧 `developer-token` は廃止され、Google Cloud プロジェクト（`gemini-notebook-mcp-515611` 等）の Google Ads API アクセス階層（Explorer: 本番 2,880 操作/日〜）と OAuth 2.0（スコープ：`https://www.googleapis.com/auth/adwords`）で認証します。
- 認証ファイル保存先（Git 管理外）：
  - **Windows**: `%LOCALAPPDATA%\google-ads-mcp\`（`config.json` / `tokens.json`）
  - **macOS**: `~/Library/Application Support/google-ads-mcp/`
  - **Linux / Remote Agents VM**: `${XDG_CONFIG_HOME:-~/.config}/google-ads-mcp/`（`/home/antigravity/upload/google-ads-config.json`・`google-ads-tokens.json` 自動シード）
- `/pc-env-sync`・`finish_sync`・`Stop` フックで Google Drive `<DriveRoot>/_private_backup/google-ads-mcp/` と双方向自動同期されます。

## 初回セットアップ
1. Google Cloud Console で対象プロジェクトを開き、**Google Ads API**（`googleads.googleapis.com`）を有効化したうえで、専用概要画面（`https://console.cloud.google.com/google/ads-apis/overview?project=<PROJECT_ID>`）から **Explorer アクセス** 以上を申請する。
2. OAuth 同意画面のスコープへ `https://www.googleapis.com/auth/adwords` を追加する。
3. ターミナルで登録＆ログイン：
```powershell
node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id 6528582480 --max-daily-budget 10000
node .agents/mcp/google-ads-mcp/cli.js login
node .agents/mcp/google-ads-mcp/cli.js status --live
```

## 提供 MCP ツール（全 12 ツール）
- 読み取り・分析：`get_google_ads_status`, `list_google_ads_accounts`, `query_google_ads_gaql`, `list_google_ads_campaigns`, `get_youtube_ads_report`, `list_google_ads_adgroups`, `list_google_ads_ads`
- 配信制御（セーフティ付き）：`set_campaign_status`, `set_adgroup_status`, `update_campaign_budget`, `create_youtube_demand_gen_campaign`, `set_safety_limits`

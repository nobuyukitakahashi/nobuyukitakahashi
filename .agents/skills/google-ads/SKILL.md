---
name: google-ads
description: >-
  Google Ads API v26（ローカルMCP google-ads / CLI .agents/mcp/google-ads-mcp/cli.js）によるYouTube動画広告（Demand Gen/Video）の出稿作成・配信ON/OFF・予算制御・GAQL成果分析スキル。課金セーフティガード付き。YouTube広告出稿・配信管理時に使用。
---

# 📺 Google Ads / YouTube 動画広告 制御スキル (`/google-ads`)

## 1. 課金安全原則（最優先・厳守）
YouTube 広告配信は実費課金が発生するため、以下の 4 原則を必ず守る：
1. **新規キャンペーン作成は常に `PAUSED` 初期状態**（`create_youtube_demand_gen_campaign` は `PAUSED` 固定）。
2. **日予算ハード上限キャップ**（既定 `¥10,000/日`）：上限引き上げや本番配信開始（`ENABLED`）は**必ずユーザーの明示承認後**に実行する。
3. **事前ドライラン必須**：予算変更・配信開始・キャンペーン作成はまず `validate_only: true` で Google API 検証を通してから本番適用する。
4. **GA4 クロス検証**：必要に応じて [ga4](../ga4/SKILL.md) と突合し、動画広告からのランディングページ流入・直帰率・コンバージョン効率を検証する。

## 2. MCP ツール ＆ CLI 早見表（全 12 ツール）
| MCP ツール | CLI（`node .agents/mcp/google-ads-mcp/cli.js ...`） | 用途 |
| :--- | :--- | :--- |
| `get_google_ads_status` | `status [--live]` | OAuth 状態・デフォルト顧客 ID・上限キャップ・実疎通確認 |
| `list_google_ads_accounts` | `accounts` | アクセス可能な Google 広告アカウント一覧 |
| `list_google_ads_campaigns` | `campaigns [--date-range LAST_30_DAYS]` | キャンペーン一覧・ステータス・日予算・直近実績 |
| `get_youtube_ads_report` | `youtube-report --date-range LAST_30_DAYS --breakdown campaign` | YouTube 広告の視聴数・視聴率・CPV・クリック・消化額・CV 集計 |
| `query_google_ads_gaql` | `gaql --query "SELECT ..."` | 任意の GAQL 分析クエリ実行 |
| `list_google_ads_adgroups` | `adgroups [--campaign-id <id>]` | 広告グループ一覧 |
| `list_google_ads_ads` | `ads [--campaign-id <id>]` | 広告・審査ステータス（不承認監視）確認 |
| `set_campaign_status` | `set-campaign-status --campaign-id <id> --status PAUSED\|ENABLED [--validate-only]` | キャンペーン配信 ON/OFF |
| `set_adgroup_status` | `set-adgroup-status --adgroup-id <id> --status PAUSED\|ENABLED [--validate-only]` | 広告グループ配信 ON/OFF |
| `update_campaign_budget` | `update-budget --campaign-id <id> --daily-budget <JPY> [--validate-only]` | 日予算変更（上限キャップ検証付き） |
| `create_youtube_demand_gen_campaign` | `create-youtube-campaign --name "<名>" --daily-budget <JPY> [--adgroup-name "<AG>"] [--validate-only]` | YouTube 限定 Demand Gen キャンペーン＋予算の `PAUSED` 作成 |
| `set_safety_limits` | `set-limits --max-daily-budget <JPY>` | 日予算ハード上限・顧客 ID・API バージョン更新 |

## 3. 認証セットアップ ＆ マルチ PC 同期
- **2026年9月以降の新認証仕様**：旧 Developer Token は廃止済み。既存 GCP プロジェクト（`gemini-notebook-mcp-515611`）で **Google Ads API** を有効化し、専用管理画面（`https://console.cloud.google.com/google/ads-apis/overview?project=gemini-notebook-mcp-515611`）で **Explorer アクセス** 以上を申請＋OAuth スコープに `https://www.googleapis.com/auth/adwords` を追加。
- **v26 API 注意点**：`googleAds:search` は `pageSize` 指定不可（10,000行固定）、YouTube 視聴指標は `metrics.video_trueview_views` / `video_trueview_view_rate` / `trueview_average_cpv` を使用。
- **初回登録**：
  ```powershell
  node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id 6528582480 --max-daily-budget 10000
  node .agents/mcp/google-ads-mcp/cli.js login
  node .agents/mcp/google-ads-mcp/cli.js status --live
  ```
- **自動同期**：`/pc-env-sync`・`finish_sync`・`Stop` フックで Google Drive `_private_backup/google-ads-mcp/` と Win / Mac 双方向同期（Remote Agents VM は Upload Files の `google-ads-config.json` / `google-ads-tokens.json` から自動シード、Git 保存厳禁）。

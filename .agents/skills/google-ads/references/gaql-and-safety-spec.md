# Google Ads API v26 全12ツール早見表・認証セットアップ ＆ GAQL 仕様

## 1. MCP ツール ＆ CLI 早見表（`node .agents/mcp/google-ads-mcp/cli.js <cmd>`）
| MCP ツール | CLI サブコマンド | 用途 |
| :--- | :--- | :--- |
| `get_google_ads_status` | `status [--live]` | OAuth状態・顧客ID・日予算キャップ・実疎通確認 |
| `list_google_ads_accounts` | `accounts` | アクセス可能な Google 広告アカウント一覧 |
| `list_google_ads_campaigns` | `campaigns [--date-range LAST_30_DAYS]` | キャンペーン一覧・ステータス・日予算・実績 |
| `get_youtube_ads_report` | `youtube-report --date-range LAST_30_DAYS --breakdown campaign` | YouTube 広告の視聴数・視聴率・CPV・消化額・CV集計 |
| `query_google_ads_gaql` | `gaql --query "SELECT ..."` | 任意の GAQL 分析クエリ実行 |
| `list_google_ads_adgroups` | `adgroups [--campaign-id <id>]` | 広告グループ一覧 |
| `list_google_ads_ads` | `ads [--campaign-id <id>]` | 広告・審査ステータス（不承認監視）確認 |
| `set_campaign_status` | `set-campaign-status --campaign-id <id> --status PAUSED\|ENABLED [--validate-only]` | キャンペーン配信 ON/OFF |
| `set_adgroup_status` | `set-adgroup-status --adgroup-id <id> --status PAUSED\|ENABLED [--validate-only]` | 広告グループ配信 ON/OFF |
| `update_campaign_budget` | `update-budget --campaign-id <id> --daily-budget <JPY> [--validate-only]` | 日予算変更（上限キャップ検証付き） |
| `create_youtube_demand_gen_campaign` | `create-youtube-campaign --name "<名>" --daily-budget <JPY> [--adgroup-name "<AG>"] [--validate-only]` | YouTube Demand Gen キャンペーンの `PAUSED` 作成 |
| `set_safety_limits` | `set-limits --max-daily-budget <JPY>` | 日予算ハード上限・顧客ID・APIバージョン更新 |

## 2. 2026年9月以降の新認証仕様 ＆ 初回登録
- 旧 Developer Token は廃止済み。GCP プロジェクト（`gemini-notebook-mcp-515611`）で **Google Ads API** を有効化し、管理画面（`https://console.cloud.google.com/google/ads-apis/overview?project=gemini-notebook-mcp-515611`）で **Explorer アクセス** 以上を申請＋OAuth スコープに `https://www.googleapis.com/auth/adwords` を追加。
- **初回セットアップ**:
  ```powershell
  node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id 6528582480 --max-daily-budget 10000
  node .agents/mcp/google-ads-mcp/cli.js login
  node .agents/mcp/google-ads-mcp/cli.js status --live
  ```
- **マルチPC / Remote Agents 同期**: `/pc-env-sync`・`finish_sync` で `_private_backup/google-ads-mcp/` と自動同期（Remote Agents は Upload Files の `google-ads-config.json` / `google-ads-tokens.json` から `0600` 自動シード、Git 保存厳禁）。

## 3. v26 API / GAQL 注意点
- `googleAds:search` は `pageSize` 指定不可（10,000行固定）。
- YouTube 視聴指標は `metrics.video_trueview_views` / `metrics.video_trueview_view_rate` / `metrics.trueview_average_cpv` を使用する。

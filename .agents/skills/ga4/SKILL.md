---
name: ga4
description: >-
  Google Analytics 4 公式 Data/Admin API（ローカルMCP ga4 / CLI .agents/mcp/ga4-mcp/cli.js）でプロパティ一覧・期間レポート・リアルタイム集計を取得するスキル。ローカルPC・Remote Agents VM両対応。
---

# 📊 Google Analytics 4 (GA4) 公式 API 分析スキル (`/ga4`)

## 1. 実行方式（ローカル PC ＆ Remote Agents VM 共通）
- **ローカル PC（Windows / macOS）**: MCP サーバー `ga4`（全5ツール・読み取り専用 `analytics.readonly`）または CLI `node .agents/mcp/ga4-mcp/cli.js` を使用。
- **Remote Agents（クラウド Linux VM）**: ローカル `mcp_config.json` は参照されないため、CLI `node .agents/mcp/ga4-mcp/cli.js <subcmd>` を直接実行する（認証鍵は Project Upload Files `/home/antigravity/upload/ga4-service-account.json` から自動シード、Git 保存厳禁）。

## 2. 提供ツール ＆ CLI 早見表
| MCP ツール | CLI コマンド | 用途 |
| :--- | :--- | :--- |
| `get_ga4_status` | `cli.js status [--live]` | 認証状態・デフォルトプロパティ・実 API 疎通確認 |
| `list_ga4_properties` | `cli.js properties` | アクセス可能な全 GA4 アカウント・プロパティ一覧取得 |
| `run_ga4_report` | `cli.js report --property <ID> --start 28daysAgo --end yesterday --dimensions pagePath --metrics screenPageViews,activeUsers --limit 30` | 期間・ディメンション・メトリクス・フィルタ・ソート指定の標準レポート取得 |
| `run_ga4_realtime_report` | `cli.js realtime --property <ID> --dimensions unifiedScreenName --metrics activeUsers` | 直近30分のリアルタイムアクセス集計 |
| `get_ga4_metadata` | `cli.js metadata --property <ID> --filter <keyword>` | 利用可能ディメンション/メトリクス（カスタム定義含む）検索 |

## 3. 認証鍵の初回登録 ＆ 同期
- **ローカル登録**: `node .agents/mcp/ga4-mcp/cli.js auth-setup --key "<service-account.json>" [--default-property "<ID>"]`
- **端末間同期**: `/pc-env-sync` が `%LOCALAPPDATA%\ga4-mcp\`（Mac: `~/Library/Application Support/ga4-mcp/`）と `<DriveRoot>/_private_backup/ga4-mcp/` を双方向自動同期。
- **Remote Agents VM**: `ga4-service-account.json`（任意で `ga4-config.json`）を Remote Project の **Upload Files** へ配置し、`bash .agents/scripts/bootstrap_remote_3kit.sh` または `cli.js` 実行で `0600` 自動シード。

# Google Analytics 4 (GA4) Official API MCP Server & CLI (`ga4`)

Google 公式 **Analytics Data API v1beta** および **Analytics Admin API v1beta** へサービスアカウント JWT（RS256・読み取り専用 `analytics.readonly`）で直接接続する、外部 npm 依存ゼロのローカル MCP サーバー ＆ CLI ブリッジです。

## ローカル PC / Remote Agents VM 両対応
- **ローカル PC（Windows / macOS）**: MCP サーバー `ga4`（`mcp_config.json` 自動登録）および CLI の両方で稼働。認証鍵は OS 保護領域へ保存され、`/pc-env-sync` で Google Drive `_private_backup/ga4-mcp/` と双方向自動同期（Git 管理外）。
- **Remote Agents（クラウド Linux VM）**: Remote Project の **Upload Files** へ `ga4-service-account.json`（任意で `ga4-config.json`）をアップロードしておくと、`bootstrap_remote_3kit.sh` または `cli.js` 実行時に `~/.config/ga4-mcp/` へ `0600` で自動シードされ、`node .agents/mcp/ga4-mcp/cli.js` で即座に取得可能（**絶対に Git へコミットしないこと**）。

## 認証ファイル保存先（Git 管理外）
- **Windows**: `%LOCALAPPDATA%\ga4-mcp\service-account.json`（設定: `config.json`）
- **macOS**: `~/Library/Application Support/ga4-mcp/service-account.json`
- **Linux / VM**: `${XDG_CONFIG_HOME:-~/.config}/ga4-mcp/service-account.json`

## 初回セットアップ
1. Google Cloud Console で対象プロジェクトを開き、**Google Analytics Data API** と **Google Analytics Admin API** を有効化。
2. 「IAM と管理」→「サービス アカウント」で新規作成し、「鍵」タブから JSON 鍵をダウンロード。
3. GA4 管理画面 → 対象プロパティの「プロパティのアクセス管理」で、サービスアカウントのメールアドレスを **閲覧者** として追加。
4. ターミナルで登録＆疎通確認：

```powershell
# 認証鍵をローカルOS保護領域へ登録（--default-property は任意）
node .agents/mcp/ga4-mcp/cli.js auth-setup --key "C:\path\to\service-account.json"

# 実API疎通＆アクセス可能プロパティ一覧確認
node .agents/mcp/ga4-mcp/cli.js status --live
node .agents/mcp/ga4-mcp/cli.js properties
```

## 提供ツール（全 5 ツール・読み取り専用）
- `get_ga4_status` (`cli.js status [--live]`)
- `list_ga4_properties` (`cli.js properties`)
- `run_ga4_report` (`cli.js report ...`)
- `run_ga4_realtime_report` (`cli.js realtime ...`)
- `get_ga4_metadata` (`cli.js metadata ...`)

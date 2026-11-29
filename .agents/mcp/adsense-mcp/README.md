# Google AdSense Management API v2 Local MCP Server & CLI (`adsense`)

Google 公式 **AdSense Management API v2（`https://adsense.googleapis.com/v2`）** へ OAuth 2.0（PKCE S256・`refresh_token` 自動更新）で接続する、外部 npm 依存ゼロのローカル MCP サーバー ＆ CLI ブリッジです。

## 認証仕様（サービスアカウント非対応のため OAuth 2.0 必須）
- 一般の AdSense パブリッシャーアカウントはサービスアカウント非対応のため、OAuth 2.0 デスクトップクライアント方式を使用します。
- デフォルトスコープは読み取り専用の `https://www.googleapis.com/auth/adsense.readonly` です（カスタムチャネル管理等が必要な場合のみ `--write` で `https://www.googleapis.com/auth/adsense` を選択可）。
- 認証ファイル保存先（Git 管理外）：
  - **Windows**: `%LOCALAPPDATA%\adsense-mcp\`（`config.json` / `tokens.json`）
  - **macOS**: `~/Library/Application Support/adsense-mcp/`
  - **Linux / Remote Agents VM**: `${XDG_CONFIG_HOME:-~/.config}/adsense-mcp/`（`/home/antigravity/upload/adsense-config.json`・`adsense-tokens.json` から自動シード対応）
- `/pc-env-sync`・`finish_sync`・`Stop` フックにより、Google Drive `<DriveRoot>/_private_backup/adsense-mcp/` と双方向自動同期されます。

## 初回セットアップ（既存 GCP プロジェクト再利用で最短 3 ステップ）
1. Google Cloud Console で既存プロジェクト（例：`gemini-notebook-mcp-515611`）を開き、**AdSense Management API**（`adsense.googleapis.com`）を有効化する。
2. 「API とサービス」→「OAuth 同意画面」で、テストユーザーに自分の AdSense アカウントが含まれていることを確認し、スコープに `https://www.googleapis.com/auth/adsense.readonly` を追加する（既存 OAuth デスクトップクライアントをそのまま流用可能）。
3. ターミナルで登録＆初回ログイン：

```powershell
# 既存 gemini-notebook-mcp の OAuth クライアントを流用する場合（最短）
node .agents/mcp/adsense-mcp/cli.js auth-setup --reuse-gemini-notebook

# 別クライアント JSON を使う場合
# node .agents/mcp/adsense-mcp/cli.js auth-setup --client-secret "C:\path\to\client_secret.json"

# ブラウザで初回ログイン（refresh_token をローカル保護領域へ保存）
node .agents/mcp/adsense-mcp/cli.js login

# 実 API 疎通確認
node .agents/mcp/adsense-mcp/cli.js status --live
```

## 提供 MCP ツール（全 11 ツール）
- `get_adsense_status` (`cli.js status [--live]`)
- `list_adsense_accounts` (`cli.js accounts`)
- `list_adsense_sites` (`cli.js sites`)
- `list_adsense_adclients` (`cli.js adclients`)
- `list_adsense_adunits` (`cli.js adunits`)
- `get_adsense_adcode` (`cli.js adcode [--adunit <id>] [--adblocking]`)
- `run_adsense_report` (`cli.js report ...`)
- `list_adsense_alerts` (`cli.js alerts`)
- `list_adsense_policy_issues` (`cli.js policy-issues`)
- `list_adsense_payments` (`cli.js payments`)
- `check_adsense_ads_txt` (`cli.js check-ads-txt --url <https://...>`)

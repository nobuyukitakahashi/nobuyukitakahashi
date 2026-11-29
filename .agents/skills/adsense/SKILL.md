---
name: adsense
description: >-
  Google AdSense Management API v2（ローカルMCP adsense / CLI .agents/mcp/adsense-mcp/cli.js）＋WordPress側広告配置/ads.txt制御＋必要時UI補助による3層ハイブリッド運用スキル。収益・GA4クロス分析、ポリシー違反監視、広告設置・制御時に使用。
---

# 💰 Google AdSense 3層ハイブリッド管理スキル (`/adsense`)

## 1. 3層アーキテクチャ（方式 1：API × WordPress 制御 × UI 補助）
1. **層 1：公式 API MCP（`adsense` / CLI）** — 収益・PV・RPM・CTR レポート、GA4（[ga4](../ga4/SKILL.md)）とのクロス分析、ポリシー違反（`policyIssues`）・アラート・支払い監視、広告ユニットコード（`getAdcode`）取得、公開 `ads.txt` 検証。
2. **層 2：サイト側制御（WordPress / Avada 連携）** — 既存 SSH / WP-CLI（[wordpress-avada-maintenance](../wordpress-avada-maintenance/SKILL.md)）を用い、取得した広告ユニットコードの配置・記事別/カテゴリ別 ON/OFF・子テーマ/Avada レイアウト調整・`/ads.txt` 設置と検証を agy が直接制御。
3. **層 3：管理画面 UI 限定設定の補助** — 自動広告の密度調整・ブロックコントロール・新規サイト審査申請など API 非対応項目のみ、人間承認のもと `browser` サブエージェントで半自動支援（無人自動操作・スクレイピング厳禁）。

## 2. MCP ツール ＆ CLI 早見表
| MCP ツール | CLI コマンド（`node .agents/mcp/adsense-mcp/cli.js ...`） | 用途 |
| :--- | :--- | :--- |
| `get_adsense_status` | `status [--live]` | OAuth 認証状態・デフォルトアカウント・実 API 疎通確認 |
| `list_adsense_accounts` | `accounts` | 対象 AdSense アカウント（`pub-XXXX`）一覧 |
| `list_adsense_sites` | `sites` | 登録サイト・承認状態・自動広告有効状態の確認 |
| `list_adsense_adclients` | `adclients` | AdClient（AFC 等）一覧 |
| `list_adsense_adunits` | `adunits` | 広告ユニット一覧・ID・状態確認 |
| `get_adsense_adcode` | `adcode [--adunit <id>] [--adblocking]` | グローバルタグ／ユニットタグ／アドブロック対策タグ取得 |
| `run_adsense_report` | `report --date-range LAST_30_DAYS --dimensions DOMAIN_NAME --metrics ESTIMATED_EARNINGS,PAGE_VIEWS,PAGE_VIEWS_RPM,PAGE_VIEWS_CTR --currency JPY` | 期間・サイト・ユニット・デバイス別の収益分析 |
| `list_adsense_alerts` | `alerts` | アカウントアラート・重要通知の確認 |
| `list_adsense_policy_issues` | `policy-issues` | ポリシー違反・広告配信制限の監視 |
| `list_adsense_payments` | `payments` | 未払い収益・過去支払い履歴の確認 |
| `check_adsense_ads_txt` | `check-ads-txt --url https://<domain>` | 公開 `ads.txt` の取得と `pub-XXXX` 一致検証 |

## 3. WordPress / Avada サイト側広告制御プロトコル（層 2）
- **`ads.txt` 管理**：`check_adsense_ads_txt` で現状確認 → 欠落時は SSH でドキュメントルート `/ads.txt` へ `google.com, pub-XXXX, DIRECT, f08c47fec0942fa0` を UTF-8（BOMなし）配置し、再度 `check_adsense_ads_txt` で HTTP 200 と一致を検証。
- **広告ユニット配置・ページ別 ON/OFF**：
  - AdSense 管理画面で作成した広告ユニットのコードを `get_adsense_adcode` で取得。
  - WordPress 側は必ず [wordpress-avada-maintenance](../wordpress-avada-maintenance/SKILL.md) の原則に従い、変更前バックアップ取得 → 子テーマ（`functions.php` / 広告ショートコード・除外ポストID管理）または Avada プレビュー検証 → 本番反映 → キャッシュパージの順で実施。
- **ポリシー遵守（厳守）**：検証時に自分の広告をクリックしないこと。医療・公的・YMYL ページやクライアント規約上不適切なページへの誤掲出を防ぐため、必ず除外条件（カスタムフィールドやカテゴリ指定）を併用する。

## 4. 認証セットアップ ＆ 端末間同期
- **初回登録（既存 GCP プロジェクト流用）**：GCP で **AdSense Management API** 有効化 → OAuth 同意画面に `adsense.readonly` 追加 → 以下実行：
  ```powershell
  node .agents/mcp/adsense-mcp/cli.js auth-setup --reuse-gemini-notebook
  node .agents/mcp/adsense-mcp/cli.js login
  node .agents/mcp/adsense-mcp/cli.js status --live
  ```
- **複数 PC 同期**：`/pc-env-sync`・`finish_sync`・`Stop` フックが `%LOCALAPPDATA%\adsense-mcp\`（Mac: `~/Library/Application Support/adsense-mcp/`）と `<DriveRoot>/_private_backup/adsense-mcp/` を自動同期（Git 管理外）。
- **Remote Agents VM**：Upload Files へ `adsense-config.json` / `adsense-tokens.json` を配置すると自動シード（Git コミット厳禁）。
- **7日失効メモ**：GCP OAuth 同意画面が「テスト」モードの間は `refresh_token` が 7 日で失効するため、期限切れ時は `cli.js login` で 10 秒再認証するか、本番公開へ切り替える。

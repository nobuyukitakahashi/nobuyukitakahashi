---
name: adsense
description: Google AdSense API v2（MCP/CLI）とWordPress広告配置・ads.txt・収益分析スキル。
---

# 💰 Google AdSense 3層ハイブリッド管理スキル (`/adsense`)

## 1. 3層アーキテクチャ
1. **層 1：公式 API CLI（`node .agents/mcp/adsense-mcp/cli.js`）** — 収益・PV・RPM・CTR レポート、GA4（[ga4](../ga4/SKILL.md)）とのクロス分析、ポリシー違反・支払い監視、広告コード取得、`ads.txt` 検証。
2. **層 2：サイト側制御（WordPress / Avada 連携）** — SSH / WP-CLI（[wordpress-avada-maintenance](../wordpress-avada-maintenance/SKILL.md)）でバックアップ後に子テーマ・`/ads.txt` を安全配置・キャッシュパージ。
3. **層 3：管理画面 UI 限定設定** — API 非対応項目のみ人間承認のもと `browser` サブエージェントで半自動支援（自己クリック・YMYL誤掲出厳禁）。

## 2. クイックチェック
```powershell
node .agents/mcp/adsense-mcp/cli.js status --live
node .agents/mcp/adsense-mcp/cli.js check-ads-txt --url https://<domain>
```

## 3. 詳細リファレンス
- 全CLIコマンド表・WordPress配置プロトコル・OAuth認証同期手順：[`references/adsense-cli-and-setup.md`](references/adsense-cli-and-setup.md)

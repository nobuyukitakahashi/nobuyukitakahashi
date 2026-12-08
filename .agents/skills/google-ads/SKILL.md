---
name: google-ads
description: Google Ads API v26（MCP/CLI）によるYouTube広告管理・予算キャップ制御・GAQL分析。
---

# 📺 Google Ads / YouTube 動画広告 制御スキル (`/google-ads`)

全12 MCPツール / CLI 早見表（`node .agents/mcp/google-ads-mcp/cli.js ...`）・2026年9月以降の新認証登録手順・v26 GAQL 指標仕様は [`references/gaql-and-safety-spec.md`](references/gaql-and-safety-spec.md) を参照。

## 1. 課金安全4原則（最優先・厳守）
YouTube 広告配信は実費課金が発生するため、以下を例外なく厳守する：
1. **新規作成は常に `PAUSED` 初期状態**（`create_youtube_demand_gen_campaign` は `PAUSED` 固定）。
2. **日予算ハード上限キャップ（既定 `¥10,000/日`）**: 上限引き上げや本番配信開始（`ENABLED`）は**必ずオーナーの明示承認後**にのみ実行する。
3. **事前ドライラン必須**: 予算変更・ステータス変更・新規キャンペーン作成は、まず `validate_only: true`（CLI `--validate-only`）で API 検証を通してから本番適用する。
4. **GA4 クロス検証**: 配信評価時は [`ga4`](../ga4/SKILL.md) と突合し、LP流入・直帰率・CV効率を客観検証する。

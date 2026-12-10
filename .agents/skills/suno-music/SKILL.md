---
name: suno-music
description: Suno Pro（MCP＋browser協調）とFFmpeg 48kHz/24bitマスタリング・QAによる音楽制作。
---

# 🎵 Suno × AGY ハイブリッド音楽制作スイート (`/suno-music`)

**Suno Pro（v5 / v5.5 / Suno Studio）** を、①公式リモート MCP（`suno-mcp-plugin`）、②AGY 内蔵 `browser` サブエージェント協調、③ローカル FFmpeg マスタリング＆視覚QA（`suno_studio.py`）で統合制御するスキル。具体的な CLI コマンド例は [`references/cli-workflows.md`](references/cli-workflows.md) を参照。

## 1. ディレクトリ規約 ＆ CLI 入口
- **CLI本体**: `.agents/skills/suno-music/scripts/suno_studio.py`（`doctor` / `plan` / `validate` / `prep` / `ingest` / `audit` / `export-nle`・ゼロ依存）
- **単一正本パス**: 試作 `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/`（既定 `davinci`、または `premiere` / `aftereffects`）➔ `qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` 納品・[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) 更新。

## 2. エンジン自動ルーティング ＆ 安全ガバナンス（必守）
1. **エンジン優先順位**:
   - **Primary（公式 MCP）**: `suno-mcp-plugin` 有効時は `https://api.suno.com/mcp`（OAuth）で生成・Extend・Stems 分離を実行。
   - **Secondary / Studio 精密制御（内蔵 `browser`）**: MCP無効時や Web UI 固有パラメータ操作時は `suno_studio.py prep` で指示書を生成し、親 `00_COO` から公式内蔵 `browser` サブエージェントへ委譲（`chrome-devtools` 直接呼出は禁止）。
2. **CAPTCHA ＆ 認証 Human-in-the-Loop**: Turnstile / hCaptcha や未ログイン検知時は自動回避せず即停止し、可視ブラウザ上でのユーザー操作を依頼する。
3. **2段階セレクション・ゲート（月間DL枠保護）**:
   - **Stage 1（Draft）**: 2〜4候補を生成しストリーミング試聴リンクを提示（DL枠未消費）。
   - **Stage 2（Export）**: 承認済みテイクのみ WAV（必要時 Stems）を公式DLし、`ingest --master --audit` で規格化・検収する。

## 3. リファレンス ＆ QA 必須手順
- CLI 実行ワークフロー例：[`references/cli-workflows.md`](references/cli-workflows.md)
- プリセット・ラウドネス基準一覧：[`references/presets.json`](references/presets.json)
- v5 / v5.5 メタタグ＆日本語発音ガイド：[`references/suno-v5-metatags-guide.md`](references/suno-v5-metatags-guide.md)
- **QA 必須**: マスタリング後は必ず `audio_audit_board.png`（波形＋スペクトログラム＋LUFS/True Peak）を生成・`read_file` 視覚確認したうえで、読取専用 `qa-verifier` の `PASS` を取得すること。

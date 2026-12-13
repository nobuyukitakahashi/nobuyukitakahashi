---
name: dreamina
description: Dreamina（Seedance/Seedream・browser協調＋ModelArk API）動画生成とNLE連携。
---

# 🎬 Dreamina × AGY ハイブリッド映像・画像制作スイート (`/dreamina`)

ByteDance **Dreamina (`dreamina.capcut.com`)** の動画生成（**Seedance 2.0 / 2.5**）・画像生成（**Seedream**）・リップシンクを、① **AGY `browser` 協調**、② **BytePlus ModelArk 公式 REST API**、③ **FFmpeg NLE規格化（CFR/ProRes/48kHz）・視覚QA・FCPXML/EDL連携**で統合制御するスキル。

## 1. オンデマンド隔離 ＆ 単一正本パス
- **普段 0 トークン隔離**: `dreamina-plugin`（既定 `disabled`）格納。使用時のみ `agy plugin enable dreamina-plugin`、完了後は `disable`（次回 `/pc-env-sync` で自動OFF）。
- **CLI**: `python "$HOME/.gemini/config/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py" <subcmd>`（Win/Mac共通）。コマンド例は [`references/seedance-prompt-and-api-guide.md`](references/seedance-prompt-and-api-guide.md) §4。
- **正本パス**: 作業 `02_Creative_Dept/<genre>/drafts/<案件>/`（既定 `davinci` / `premiere` / `aftereffects`）➔ QA合格後 `04_Delivery_Dept/outputs/<genre>/<案件>/` へ単一納品・[`INDEX.md`](../../../../../04_Delivery_Dept/outputs/INDEX.md) 更新。

## 2. エンジン優先順位 ＆ 安全ゲート（厳守）
1. **Engine A（既定：Dreamina Web × `browser` 協調）**: `doctor` で Chrome `DevToolsActivePort` を確認後、`prep` で指示書を生成して `browser` へ委譲（非公式 Cookie 抜き取りラッパー・サードパーティ MCP は禁止）。
2. **Engine B（公式 REST API：BytePlus ModelArk）**: `ARK_API_KEY` 設定時は `api-run`（事前 `--dry-run` 対応）で公式エンドポイントを直接実行（キー出力厳禁）。
3. **CAPTCHA停止 ＆ 2段階クレジット保護**: ログイン/CAPTCHA検知時は即停止し人間操作を依頼。**Stage 1（Draft）** で候補確認 ➔ **Stage 2（Approve）** のみ HD Upscale / Interpolate・ダウンロードし `ingest --master --audit` で規格化する。

## 3. リファレンス ＆ QA 必須手順
- プリセット定義：[`references/presets.json`](references/presets.json)
- プロンプト6要素構文・ModelArk API・CLI手順：[`references/seedance-prompt-and-api-guide.md`](references/seedance-prompt-and-api-guide.md)
- **QA必須**: マスタリング後は必ず `audit`（または `ingest --audit`）で **`dreamina_audit_board.png`**（`<= 1.5 MiB`）を生成し、`read_file` で破綻・文字崩れ・黒フレーム有無を視覚確認した上で読取専用 `qa-verifier` の `PASS` を取得すること。

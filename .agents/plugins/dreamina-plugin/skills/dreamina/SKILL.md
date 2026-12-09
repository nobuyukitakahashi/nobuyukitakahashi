---
name: dreamina
description: Dreamina（Seedance/Seedream・browser協調＋ModelArk API）動画生成とNLE連携。
---

# 🎬 Dreamina × AGY ハイブリッド映像・画像制作スイート (`/dreamina`)

ByteDance **Dreamina (`dreamina.capcut.com`)** の動画生成（**Seedance 2.0 / 2.5**）・画像生成（**Seedream**）・アバター/リップシンクを、① **AGY 内蔵 `browser` サブエージェント協調制御**、② **BytePlus ModelArk 公式 REST API ブリッジ**、③ **FFmpeg NLE規格化（CFR / ProRes / 48kHz）・視覚QA・DaVinci / Premiere（FCPXML / EDL）連携** で統合制御するスキル。

## 1. ディレクトリ規約 ＆ クロスプラットフォーム実行（オンデマンド・プラグイン隔離）
- **省トークン設計**: 本スキルは普段の `<skills>` コンテキスト消費を **0 B（0 tokens）** に抑えるため、`dreamina-plugin`（既定 `"disabled": true`）に格納されている。使用時のみ `agy plugin enable dreamina-plugin`（または UI `Customizations > Plugins`）で有効化し、完了後は `agy plugin disable dreamina-plugin`（または次回 `/pc-env-sync` で自動OFF）とする。
- **CLI本体**: `.agents/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py`（Python標準ライブラリ＋FFmpegのみ・Win/Mac共通）
  - **Windows**: `$DRM = "$HOME\.gemini\config\plugins\dreamina-plugin\skills\dreamina\scripts\dreamina_studio.py"; python $DRM doctor`
  - **macOS**: `DRM="$HOME/.gemini/config/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py"; python3 "$DRM" doctor`
- **単一正本パス**: 作業 `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/`（既定 `davinci`、または `premiere` / `aftereffects`）➔ `qa-verifier` PASS 後に `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` へ単一納品し [`INDEX.md`](../../../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

## 2. エンジン優先順位 ＆ 安全ガバナンス（厳守）
1. **Engine A（既定：Dreamina Web サブスク枠 × AGY `browser` 協調）**:
   - 着手前に `doctor` で Chrome `DevToolsActivePort` 接続を確認する（未接続時は `chrome://inspect/#remote-debugging` 有効化または `open-browser` を案内し、無駄な `browser` リトライを行わない）。
   - `prep` で `dreamina_agent_brief.md` と Downloads ベースラインを生成し、`browser` サブエージェントへ委譲する（非公式 Cookie 抜き取りラッパーやサードパーティ MCP はアカウント保護のため使用禁止）。
2. **Engine B（正規 API 自動化：BytePlus ModelArk 公式 REST API）**:
   - 環境変数 `ARK_API_KEY` 設定時は `api-run` で公式 `/api/v3/contents/generations/tasks`（Seedance）および `/api/v3/images/generations`（Seedream）を直接実行可能（APIキーはログ・JSONへ絶対出力しない）。
3. **CAPTCHA・認証 ＆ 2段階クレジット保護ゲート**:
   - ログイン画面や CAPTCHA（パズル・Turnstile等）検知時は自動突破を絶対試みず即停止し、ユーザーへ可視ブラウザでの操作を依頼する。
   - **Stage 1（Draft）**: 標準解像度で候補生成・プレビュー確認 ➔ **Stage 2（Approve & Export）**: 採用カットのみ HD Upscale / Interpolate・ダウンロードし、`ingest --master --audit` で規格化する。

## 3. クイックスタート（代表ワークフロー）
```powershell
# 0. Chrome DevToolsActivePort・FFmpeg・Downloads・ModelArk API 診断
python $DRM doctor

# 1. Seedance シネマティックコンテ設計・検証 ➔ browser指示書生成
python $DRM plan --preset cm_16_9_seedance --title "product_reveal" --theme "朝霧を抜ける次世代EVの走行" --scenes 3 --genre davinci
python $DRM validate <dreamina_spec.json>
python $DRM prep <dreamina_spec.json> --project product_reveal --genre davinci

# 2. (任意: ARK_API_KEY 設定時) 公式 ModelArk API 実行（事前 --dry-run 検証対応）
python $DRM api-run <dreamina_spec.json> --dry-run

# 3. Downloads から自動回収・CFR/48kHz(またはProRes)マスタリング・視覚QAボード生成
python $DRM ingest <dreamina_spec.json> --project product_reveal --genre davinci --from-downloads --master --codec h264 --fps 24 --audit

# 4. DaVinci Resolve (FCPXML) / Premiere Pro (EDL) / gemini-video 連携書き出し
python $DRM export-nle <dreamina_spec.json> --project product_reveal --genre davinci --target all
```

## 4. リファレンス ＆ QA 必須手順
- プリセット定義：[`references/presets.json`](references/presets.json)
- Seedance 2.0/2.5 プロンプト構文・First/Last Frame・ModelArk 公式API仕様：[`references/seedance-prompt-and-api-guide.md`](references/seedance-prompt-and-api-guide.md)
- **QA必須**: 取り込み・マスタリング後は必ず `audit`（または `ingest --audit`）で **`dreamina_audit_board.png`**（タイルフレーム＋解像度/fps/尺/音声計測値、1.5MiB以下）を生成し、`read_file` で破綻・文字崩れ・黒フレーム有無を視覚確認した上で読取専用 `qa-verifier` の `PASS` を取得すること。

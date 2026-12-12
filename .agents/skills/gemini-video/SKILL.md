---
name: gemini-video
description: Gemini API＋Google Flow＋FFmpegによるAI動画企画・生成・音声MA・QA。
---

# 🎬 Gemini API × Google Flow 動画制作スイート (`/gemini-video`)

公式 `google-genai` SDK（Interactions API + Files API）、**Google Flow (`flow.google.com`) ブラウザ連携**、および FFmpeg を統合し、**企画 ➔ キーフレーム画像 ➔ 動画生成 ➔ ナレーション/BGM合成 ➔ 品質監査（`audit_board.png` + `verify_media.py`）➔ `04_Delivery_Dept` 単一正本納品** までを完結するスキル。詳細コマンド例は [`references/cli-and-workflows.md`](references/cli-and-workflows.md) を参照。

> **使い方・ヘルプ応答ルール**: ユーザーから「`/gemini-video 使い方`」「`help`」「`guide`」「何ができる？」等と尋ねられた場合は、動画生成を開始せず `gemini_video.py guide` の出力をもとに日本語ガイドを提示する。

## 1. ディレクトリ規約 ＆ クロスプラットフォーム実行
- **CLI本体**: `.agents/skills/gemini-video/scripts/gemini_video.py`（専用 Python 3.12 環境へ自動委譲）
  - **Windows (PowerShell)**: `$GV = "$HOME\.gemini\config\skills\gemini-video\scripts\gemini_video.py"; python $GV doctor`
  - **macOS (zsh/bash)**: `GV="$HOME/.gemini/config/skills/gemini-video/scripts/gemini_video.py"; python3 "$GV" doctor`
- **作業領域 ＆ 納品**: `02_Creative_Dept/<genre>/drafts/<案件名>/` ➔ `qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件名>/` へ単一正本納品し [`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

## 2. 使用モデル ＆ 503フォールバック基準（2026年12月正本）
- **SDK要件**: `google-genai >= 3.8.0`（現行 `3.9.0`、管理venv `~/.gemini/venvs/gemini-video` へ自動委譲・`sync_pc_env.ps1` / `sync_mac_env.sh` で全PC自動更新）。
- **動画生成（APIモード）**: `gemini-omni-1.2-flash`（`3s`–`15s` / `360p`–`4k` / 延長最大30s）
- **動画生成（Flowハイブリッド）**: Google Flow Web Studio（`flow.google.com` / サブスク枠：**Veo 3.1 / Veo 3.1 Fast**・縦型9:16・**Ingredients-to-Video**・開始/終了フレーム遷移・4Kアップスケール・**Nano Banana 3 統合キャンバス**〔投げ縄/ブラシ部分編集・オブジェクト削除〕）
- **絵コンテ企画**: `gemini-4-neon`
- **キーフレーム・静止画生成正本**: **最新 `gemini-nano-banana-*` 動的解決**（現行 `gemini-nano-banana-3`、次点フォールバック：`gemini-nano-banana-2.1` ➔ `gemini-3-pro-image`、廃止 `2.5` 系禁止。GPT-Image 2.6+ 緻密性プロファイル＋`thinking_level: high` 既定適用。最大14枚参照・透過PNG・レイヤーSVG・3〜6枚レイヤー分解・ハードマスク部分編集・`8K`ダイレクトアップスケール対応）
  - **単体画像・透過/レイヤーSVG・深度/法線マップ生成**: 静止画・イラスト単体制作は共通マスターCLI [`banana_image.py`](../../scripts/banana_image.py)（`~/.local/bin/banana_image.py`）を使用する。
- **ナレーションTTS**: `gemini-3.8-flash-tts` ／ **オリジナルBGM**: `lyria-3.5`
- **必須環境変数**: `GEMINI_API_KEY`（コード・ログ・マニフェストへ絶対出力しない）

## 3. クイックスタート（代表コマンド）
```powershell
python $GV doctor
python $GV keyframe "<prompt>" -i ref.png --aspect-ratio 3:4 --image-size 2K -o out.png
python $GV plan "<テーマ>" --preset cm_30s_storyboard --with-narration --with-bgm --project <案件名>
python $GV audit master.mp4
```

## 4. リファレンス ＆ 品質制約
- 全コマンド集・Google Flow 3層連携・Obsidian連携：[`references/cli-and-workflows.md`](references/cli-and-workflows.md)
- Flow 3層アーキテクチャ詳細：[`references/flow-hybrid-architecture.md`](references/flow-hybrid-architecture.md)
- Obsidian コンテ連係詳細：[`references/obsidian-flow-workflow.md`](references/obsidian-flow-workflow.md)
- プリセット一覧：[`references/presets.json`](references/presets.json)
- 生成・合成した動画は必ず `audit`（または `--audit`）で `audit_board.png` を生成し、`read_file` で視覚監査したうえで `qa-verifier` 検収を通すこと。

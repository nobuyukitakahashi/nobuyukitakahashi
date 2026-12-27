---
name: gemini-video
description: Gemini API＋Google Flow＋FFmpegによるAI動画企画・生成・音声MA・QA。
---

# 🎬 Gemini API × Google Flow 動画制作スイート (`/gemini-video`)

公式 `google-genai` SDK、Google Flow (`flow.google.com`)、FFmpeg を統合し、**企画 ➔ キーフレーム ➔ 動画生成 ➔ MA合成 ➔ 品質監査（`audit_board.png` + `verify_media.py`）➔ 単一正本納品** までを完結するスキル。モデル詳細仕様・全コマンドは [`references/cli-and-workflows.md`](references/cli-and-workflows.md) を参照。

> **ヘルプ応答**: 「`/gemini-video 使い方`」「`help`」「`guide`」等の質問時は動画生成を開始せず `gemini_video.py guide` の出力で案内する。

## 1. CLI 実行 ＆ 格納規約
- **CLI本体**: `.agents/skills/gemini-video/scripts/gemini_video.py`（管理venv `~/.gemini/venvs/gemini-video` へ自動委譲）
  - **Windows**: `$GV = "$HOME\.gemini\config\skills\gemini-video\scripts\gemini_video.py"; python $GV doctor`
  - **macOS**: `GV="$HOME/.gemini/config/skills/gemini-video/scripts/gemini_video.py"; python3 "$GV" doctor`
- **納品正本**: `02_Creative_Dept/<genre>/drafts/<案件>/` ➔ `qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件>/` へ格納し [`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

## 2. 現行モデル構成（2026年12月正本・詳細は `references/`）
- **API動画**: `gemini-omni-1.2-flash` ／ **Flowハイブリッド**: Google Flow（Veo 3.1 / Fast・Nano Banana 3 キャンバス）
- **企画**: `gemini-4-neon` ／ **静止画・キーフレーム**: 最新 `gemini-nano-banana-*`（現行 `gemini-nano-banana-3`、`2.5` 系禁止・単体は [`banana_image.py`](../../scripts/banana_image.py)）
- **TTS / BGM**: `gemini-3.8-flash-tts` / `lyria-4` ／ **必須環境変数**: `GEMINI_API_KEY`（出力・ログ厳禁）

## 3. クイックスタート
```powershell
python $GV doctor
python $GV keyframe "<prompt>" -i ref.png --aspect-ratio 3:4 --image-size 2K -o out.png
python $GV plan "<テーマ>" --preset cm_30s_storyboard --with-narration --with-bgm --project <案件名>
python $GV audit master.mp4
```

## 4. リファレンス ＆ QA必須制約
- モデル仕様・全コマンド・Flow/Obsidian連携：[`references/cli-and-workflows.md`](references/cli-and-workflows.md)
- Flow 3層アーキテクチャ：[`references/flow-hybrid-architecture.md`](references/flow-hybrid-architecture.md)
- Obsidian コンテ連携：[`references/obsidian-flow-workflow.md`](references/obsidian-flow-workflow.md) ／ プリセット：[`references/presets.json`](references/presets.json)
- 書き出し動画は必ず `audit` で `audit_board.png` を生成し、`read_file` 目視確認の上で `qa-verifier` 検収を通すこと。
- **カット割り・演出プリフライト（全案件必須）**: `global-master-rules` §9 に従い、生成前に [`QUICKREF_コンテ演出・禁止則カード.md`](file:///G:/マイドライブ/git/antigravity/animation/manual/QUICKREF_コンテ演出・禁止則カード.md)（富野×宮崎）を参照し `verify_storyboard.py <storyboard.json> --strict` を `PASS` させる。

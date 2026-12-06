---
name: gemini-video
description: Gemini API＋Google Flow（browser連携）＋FFmpegによる3層ハイブリッドAI動画企画・生成・音声MA・QAスキル（/gemini-video）。
---

# 🎬 Gemini API × Google Flow 動画制作スイート (`/gemini-video`)

公式 `google-genai` SDK（Interactions API + Files API）、**Google Flow (`flow.google.com`) ブラウザ連携**、および FFmpeg を統合し、Windows / macOS 全環境で **企画（絵コンテ）➔ キーフレーム画像 ➔ 動画生成（API 直結または Google Flow サブスク枠ハイブリッド）➔ ナレーション/BGM合成 ➔ 品質監査（`audit_board.png` + `verify_media.py`）➔ `04_Delivery_Dept` 単一正本納品** までを完結するスキル。

> **使い方・ヘルプ応答ルール**: ユーザーから「`/gemini-video 使い方`」「`help`」「`guide`」「何ができる？」等と尋ねられた場合は、動画生成を開始せず `gemini_video.py guide`（必要に応じ `chat` / `cli` / `storyboard` / `edit` / `audio` / `presets` / `flow` / `obsidian` を指定）の出力をもとに日本語ガイドを提示する。

## 1. ディレクトリ規約 ＆ クロスプラットフォーム実行（Win / Mac 共通）
- **CLI本体**: `.agents/skills/gemini-video/scripts/gemini_video.py`（`pc-env-sync` で全PCの `~/.gemini/config/skills/gemini-video/` へ自動同期）
- **自動ランタイム解決**: Windows（`%USERPROFILE%\.gemini\venvs\gemini-video`）・macOS（`~/.gemini/venvs/gemini-video`）の専用 Python 3.12 環境（`google-genai` + `imageio-ffmpeg` 同梱）へ自動委譲されるため、どの `python` / `python3` から起動しても同一動作する。
  - **Windows (PowerShell)**: `$GV = "$HOME\.gemini\config\skills\gemini-video\scripts\gemini_video.py"; python $GV doctor`
  - **macOS (zsh/bash)**: `GV="$HOME/.gemini/config/skills/gemini-video/scripts/gemini_video.py"; python3 "$GV" doctor`
- **作業領域 ＆ 納品**: `--project <案件名> --genre <davinci|aftereffects|premiere>` 指定時、`02_Creative_Dept/<genre>/drafts/<案件名>/` へ出力し `manifest.json` へ全履歴を記録。`qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件名>/` へ単一正本納品し [`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

## 2. 使用モデル ＆ 認証（2026年12月正本）
- **動画生成（APIモード）**: `gemini-omni-1.2-flash`（`3s`–`15s` / `360p`–`4k` / `16:9`・`9:16` / 延長最大30s）
- **動画生成（Flowハイブリッドモード）**: Google Flow Web Studio（`flow.google.com` / Veo 最新・サブスク枠クレジット利用）
- **絵コンテ企画**: `gemini-4-neon` ／ **キーフレーム画像**: `gemini-nano-banana-2.1`
- **ナレーションTTS**: `gemini-3.8-flash-tts` ／ **オリジナルBGM**: `lyria-3.5`
- **必須環境変数**: `GEMINI_API_KEY`（コード・ログ・マニフェストへ絶対出力しない）

## 3. コマンドリファレンス（API 直結モード）

1. **環境診断（API + FFmpeg + Google Flow CDP 一括確認）**:
   ```bash
   python3 "$GV" doctor
   ```
2. **単発動画生成・遷移・参照画像（`--dry-run` 課金前確認 / `--audit` 自動QA）**:
   ```bash
   python3 "$GV" generate "Cinematic aerial sunrise over South Alps valley" --preset youtube_16_9_hd --project 2026-12-06_iida_pr --audit
   python3 "$GV" generate "Smooth daylight timelapse" --first-frame start.png --last-frame end.png --duration 10 -o transition.mp4
   python3 "$GV" generate "Character walking through sunlit street" -i char.png --duration 10 -o r2v.mp4
   ```
3. **動画延長（3s–10s/回、最大30s）＆ 会話型編集**:
   ```bash
   python3 "$GV" extend "Camera rises above the forest" --previous-interaction-id "v1_..." --duration 10 -o extended.mp4
   python3 "$GV" edit "Transform into warm watercolor animation style" --source input.mp4 --strip-audio -o edited.mp4
   ```
4. **企画（絵コンテJSON）➔ APIフル自動制作**:
   ```bash
   python3 "$GV" plan "飯田市の四季を紹介する30秒PR動画" --preset cm_30s_storyboard --with-narration --with-bgm --project 2026-12-06_seasons
   python3 "$GV" storyboard-run 02_Creative_Dept/aftereffects/drafts/2026-12-06_seasons/storyboard.json --project 2026-12-06_seasons --genre aftereffects --generate-keyframes --with-narration --with-bgm
   ```
5. **単体補助ツール（キーフレーム / TTS / BGM / 前処理 / 結合MA / QA監査 / バッチ）**:
   ```bash
   python3 "$GV" keyframe "Photorealistic studio shot of a green tea cup" --aspect-ratio 16:9 -o start.png
   python3 "$GV" tts "ようこそ、南信州飯田市へ。" --voice Kore --style "warm and clear Japanese announcer" -o narration.wav
   python3 "$GV" bgm "Uplifting acoustic guitar and soft piano corporate BGM, instrumental" -o bgm.mp3
   python3 "$GV" compose scene_01.mp4 scene_02.mp4 --transition fade --narration narration.wav --bgm bgm.mp3 --target-lufs -14 -o master.mp4 --audit
   python3 "$GV" audit master.mp4
   ```

## 4. Google Flow × Gemini API × Python「3層ハイブリッド」モード

詳細設計・シーン別エンジン混在スキーマ・OS別トラブルシューティングは [`references/flow-hybrid-architecture.md`](references/flow-hybrid-architecture.md) を参照。

1. **ブラウザ CDP ＆ Downloads 診断**:
   ```bash
   python3 "$GV" flow-doctor --strict
   ```
2. **Layer 1（企画・参照画像・TTS・BGM・API補助カット生成 ＋ Flow指示書出力）**:
   ```bash
   python3 "$GV" plan "地域ブランド30秒ムービー" --preset flow_hybrid_30s --with-narration --with-bgm --project 2026-12-06_hybrid
   python3 "$GV" flow-prep 02_Creative_Dept/davinci/drafts/2026-12-06_hybrid/storyboard.json \
     --project 2026-12-06_hybrid --genre davinci --engine hybrid \
     --generate-keyframes --run-api-scenes --with-narration --with-bgm
   ```
3. **Layer 2（AGY `browser` サブエージェントによる Google Flow 生成・保存）**:
   - 出力された `drafts/<案件>/flow_agent_brief.md` を `browser` サブエージェントへ渡し、`flow.google.com` で対象カットの MP4 を生成・ダウンロードさせる。
4. **Layer 3（新規ダウンロード自動回収・FFmpeg規格化・MA合成・QA監査ボード一発出力）**:
   ```bash
   python3 "$GV" flow-ingest 02_Creative_Dept/davinci/drafts/2026-12-06_hybrid/storyboard.json \
     --project 2026-12-06_hybrid --genre davinci --from-downloads --compose --audit
   python3 "$GV" flow-status 02_Creative_Dept/davinci/drafts/2026-12-06_hybrid/storyboard.json --project 2026-12-06_hybrid
   ```

## 5. Obsidian × Google Flow 完全連携（壁打ち正本 ➔ 自動コンパイル ➔ 進捗還流）

詳細仕様・Markdown コンテ記述規約・SSOT 境界は [`references/obsidian-flow-workflow.md`](references/obsidian-flow-workflow.md) を参照。

1. **案件立ち上げ（Obsidian `Video_Studio/Projects/<案件>/` にハブ・企画書・シナリオ・コンテ原案・Canvas を一括生成）**:
   ```bash
   python3 "$GV" obsidian-init 2026-12-06_brand_pr --title "ブランドPR動画" --client "自社" --genre davinci --engine hybrid
   # 既存の storyboard.json（plan出力等）を Obsidian に逆流して壁打ちする場合:
   python3 "$GV" obsidian-export 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json
   ```
2. **AGY と壁打ち（`obsidian` MCP で `01_企画書.md` ➔ `02_シナリオ案.md` ➔ `03_コンテ原案.md` を編集）**。
3. **コンテ確定 ➔ `storyboard.json` コンパイル ＆ Google Flow 実行（自動還流）**:
   ```bash
   python3 "$GV" obsidian-compile 2026-12-06_brand_pr
   # 以後の flow-prep / flow-ingest / storyboard-run が進捗表・audit_board.png を Obsidian ハブへ自動書き戻し
   python3 "$GV" obsidian-sync 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json --status delivered --delivery-path 04_Delivery_Dept/outputs/davinci/2026-12-06_brand_pr/
   ```

## 6. プリセット（[`references/presets.json`](references/presets.json)）＆ QA制約
- `youtube_16_9_hd` / `shorts_9_16_hd` / `cm_15s_hd` / `cm_30s_storyboard` / `draft_fast_720p` / `cinema_4k` / `flow_hybrid_30s`
- 生成・合成した動画は必ず `audit`（または `--audit`）で `audit_board.png` を生成し、`read_file` で視覚監査したうえで `qa-verifier` 検収を通すこと。

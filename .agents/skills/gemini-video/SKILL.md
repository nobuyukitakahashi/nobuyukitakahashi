---
name: gemini-video
description: >-
  Gemini API（gemini-omni-1.2-flash / Nano Banana 2.1 / 3.8 TTS / Lyria 3.5 / Gemini 4）とFFmpegによるAI動画企画・生成・編集・延長・音声MA合成・QA監査ボード出力の一気通貫スキル。
  /gemini-video 指定時、またはGemini APIでの動画生成・編集依頼時に使用。
---

# 🎬 Gemini API 動画制作スイート (`/gemini-video`)

公式 `google-genai` SDK（Interactions API + Files API）と FFmpeg を連携させ、企画（絵コンテ）➔ キーフレーム画像 ➔ 動画生成/延長/編集 ➔ ナレーション/BGM合成 ➔ 品質監査（`audit_board.png` + `07_QA_Dept/scripts/verify_media.py`）➔ `04_Delivery_Dept` 単一正本納品までを完結するスキル。

> **使い方・ヘルプ応答ルール**: ユーザーから「`/gemini-video 使い方`」「`help`」「`guide`」「何ができる？」等と尋ねられた場合は、動画生成を開始せず `python .agents/skills/gemini-video/scripts/gemini_video.py guide`（必要に応じ `chat` / `cli` / `storyboard` / `edit` / `audio` / `presets` を指定）の出力をもとに、わかりやすい日本語ガイドを提示する。

## 1. ディレクトリ規約 ＆ 組織連携
- **CLI本体**: `.agents/skills/gemini-video/scripts/gemini_video.py`（`pc-env-sync` で全PCの `~/.gemini/config/skills/gemini-video/` へ自動同期）
- **作業領域**: `--project <案件サブフォルダ> --genre <davinci|aftereffects|premiere>` 指定時、自動で `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/` へ出力し `manifest.json` へ全 `interaction_id`・プロンプト・成果物を記録。
- **最終納品**: `07_QA_Dept`（`qa-verifier`）合格後、`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` へ単一正本移動し [`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

## 2. 使用モデル（2026年12月公式正本）
- **動画生成・編集・延長**: `gemini-omni-1.2-flash`（`3s`–`15s` / `360p`・`720p`・`1080p`・`4k` / `16:9`・`9:16` / 延長最大30s）
- **絵コンテ企画**: `gemini-4-neon`（JSON Schema構造化出力）
- **キーフレーム・キャラ参照画像**: `gemini-nano-banana-2.1`（または `gemini-3-pro-image`）
- **ナレーションTTS**: `gemini-3.8-flash-tts`（`v1beta`・`speech_metadata` style対応）
- **オリジナルBGM**: `lyria-3.5`
- **必須環境変数**: `GEMINI_API_KEY`（コード・ログ・マニフェストへ絶対出力しない）

## 3. コマンドリファレンス

スクリプトパスを `$GV = ".agents/skills/gemini-video/scripts/gemini_video.py"`（別ワークスペース時は `$env:USERPROFILE\.gemini\config\skills\gemini-video\scripts\gemini_video.py`）として実行する。

1. **環境診断**:
   ```powershell
   python $GV doctor
   ```
2. **Text-to-Video / First-Frame / First+Last-Frame / R2V 生成**（`--dry-run` で課金前確認可、`--audit` で監査ボード＆数値検証を自動実行）:
   ```powershell
   # プリセット利用 + 案件フォルダ連携 + 自動QA監査
   python $GV generate "Cinematic aerial sunrise over South Alps valley in Iida Nagano, warm golden mist" --preset youtube_16_9_hd --project 2026-12-02_iida_pr --audit

   # 開始・終了フレーム遷移（3s〜10s）
   python $GV generate "Smooth daylight timelapse" --first-frame start.png --last-frame end.png --duration 10 --resolution 1080p -o transition.mp4

   # 参照画像（最大6枚）/ 参照動画（3-10s最大3本, 11-15s最大1本）
   python $GV generate "Character walking through sunlit street" -i char.png --duration 10 -o r2v.mp4
   ```
3. **動画延長（3s–10s/回、最大30s）＆ 会話型編集**:
   ```powershell
   # Interaction ID またはローカル動画から延長
   python $GV extend "Camera rises above the forest revealing snow-capped peaks" --previous-interaction-id "v1_..." --duration 10 -o extended.mp4

   # 既存動画の編集（音声をゼロから再生成する場合は --strip-audio）
   python $GV edit "Transform into warm watercolor animation style. Keep motion identical." --source input.mp4 --strip-audio -o edited.mp4
   ```
4. **企画（絵コンテJSON）➔ 一気通貫フル制作（キーフレーム＋複数シーン動画＋TTS＋BGM＋結合MA＋監査）**:
   ```powershell
   python $GV plan "飯田市の四季と自然を紹介する30秒PR動画" --preset cm_30s_storyboard --with-narration --with-bgm --project 2026-12-02_iida_seasons
   python $GV storyboard-run 02_Creative_Dept/aftereffects/drafts/2026-12-02_iida_seasons/storyboard.json --project 2026-12-02_iida_seasons --genre aftereffects --generate-keyframes --with-narration --with-bgm
   ```
5. **単体補助ツール（キーフレーム / TTS / BGM / 前処理 / 結合MA / QA監査 / 並列バッチ）**:
   ```powershell
   python $GV keyframe "Photorealistic studio shot of a green tea cup" --aspect-ratio 16:9 -o start.png
   python $GV tts "ようこそ、南信州飯田市へ。" --voice Kore --style "warm and clear Japanese announcer" -o narration.wav
   python $GV bgm "Uplifting acoustic guitar and soft piano corporate background music, instrumental" -o bgm.mp3
   python $GV prep raw_4k.mp4 --start 00:05 --duration 10 --resolution 1280x720 --fps 24 -o prepped.mp4
   python $GV compose scene_01.mp4 scene_02.mp4 --transition fade --narration narration.wav --bgm bgm.mp3 --target-lufs -14 -o master.mp4 --audit
   python $GV audit master.mp4
   python $GV batch jobs.json --concurrency 3
   ```

## 4. プリセット一覧（[`references/presets.json`](references/presets.json)）
- `youtube_16_9_hd`（16:9 / 1080p / 10s / -14 LUFS）
- `shorts_9_16_hd`（9:16 / 1080p / 10s / -14 LUFS）
- `cm_15s_hd`（16:9 / 1080p / 15s / -18 LUFS）
- `cm_30s_storyboard`（16:9 / 1080p / 10s×3 / -18 LUFS）
- `draft_fast_720p`（16:9 / 720p / 5s / -14 LUFS）
- `cinema_4k`（16:9 / 4k / 10s / timeout 900s / -14 LUFS）

## 5. QA ＆ 安全制約（必読）
- 生成動画は必ず `audit`（または `--audit`）で `audit_board.png` を作成し、`read_file` で目視監査したうえで `qa-verifier` 検収を通すこと。
- DaVinci Resolve / After Effects での仕上げ（日本語テロップ・ロゴ合成・詳細カラグレ）が必要な案件は、生成クリップをそのまま `02_Creative_Dept/<genre>/drafts/<案件>/` から読み込んで完パケ化する。
- 25MB 超の入力動画を編集/延長へ渡す場合は `prep` で 720p/24fps へ前処理するか `--auto-prep` を指定する。

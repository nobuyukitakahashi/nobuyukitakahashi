# Gemini Video CLI リファレンス：モデル仕様・API直結コマンド ＆ Google Flow / Obsidian連携

[`SKILL.md`](../SKILL.md) から分離したモデル正本仕様と詳細コマンド集です。

---

## 0. モデル正本スペック ＆ フォールバック基準（2026年12月）
- **SDK要件**: `google-genai >= 3.10.0`（現行 `3.10.0`、管理venv `~/.gemini/venvs/gemini-video` へ自動委譲・`sync_pc_env.ps1` / `sync_mac_env.sh` で全PC自動更新）。
- **動画生成（APIモード）**: `gemini-omni-1.2-flash`（`3s`–`15s` / `360p`–`4k` / 延長最大30s）。
- **動画生成（Flowハイブリッド）**: Google Flow Web Studio（`flow.google.com` / サブスク枠：**Veo 3.1 / Veo 3.1 Fast**・縦型9:16・**Ingredients-to-Video**・開始/終了フレーム遷移・4Kアップスケール・**Nano Banana 3 統合キャンバス**〔投げ縄/ブラシ部分編集・オブジェクト削除〕）。
- **絵コンテ企画**: `gemini-4-neon`
- **キーフレーム・静止画生成正本**: 最新 `gemini-nano-banana-*` 動的解決（現行 `gemini-nano-banana-3`、次点フォールバック：`gemini-nano-banana-2.1` ➔ `gemini-3-pro-image`、廃止 `2.5` 系禁止。GPT-Image 2.6+ 緻密性プロファイル＋`thinking_level: high` 既定適用。最大14枚参照・透過PNG・レイヤーSVG・3〜6枚レイヤー分解・ハードマスク部分編集・`8K`ダイレクトアップスケール対応）。
- **単体画像・SVG・深度/法線マップ**: 静止画単体制作は共通マスターCLI [`banana_image.py`](../../../scripts/banana_image.py)（`~/.local/bin/banana_image.py`）を使用。
- **ナレーションTTS**: `gemini-3.8-flash-tts` ／ **オリジナルBGM**: `lyria-4`（48kHzステレオ・45秒〜5分・`v1beta` Interactions API・音声参照 `-a` ＆ マルチターン曲/ステム編集 `--previous-interaction-id` 対応・Paid tier専用 `$0.10/req`）
- **必須環境変数**: `GEMINI_API_KEY`（コード・ログ・マニフェストへ絶対出力禁止）。

---

## 1. API 直結モード コマンド例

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
5. **単体補助ツール（Nano Banana 3 キーフレーム / 透過 / レイヤーSVG / ハードマスク / 8Kアップスケール / TTS / BGM / 結合MA / QA監査）**:
   ```bash
   python3 "$GV" keyframe "Photorealistic studio shot of a green tea cup" --aspect-ratio 16:9 --image-size 2K -o start.png
   python3 "$GV" keyframe "Editable broadcast title card" --svg-layers --aspect-ratio 16:9 -o title.svg
   python3 "$GV" keyframe "Replace mug with brass compass" --base-image start.png --mask mask.png -o edited.png
   python3 "$GV" keyframe -i start.png --upscale --image-size 4K -o start_4k.png
   python3 "$GV" tts "ようこそ、南信州飯田市へ。" --voice Kore --style "warm and clear Japanese announcer" -o narration.wav
   python3 "$GV" bgm "Uplifting acoustic guitar and soft piano corporate BGM, instrumental" -o bgm.mp3
   python3 "$GV" bgm "Add a gentle synth pad bridge before the chorus" --previous-interaction-id "v1_..." -o bgm_v2.mp3
   python3 "$GV" bgm "Build an energetic rock arrangement around this riff" -a riff.wav -o rock_bgm.mp3
   python3 "$GV" compose scene_01.mp4 scene_02.mp4 --transition fade --narration narration.wav --bgm bgm.mp3 --target-lufs -14 -o master.mp4 --audit
   python3 "$GV" audit master.mp4
   ```

---

## 2. Google Flow × Gemini API × Python「3層ハイブリッド」モード

詳細設計・シーン別エンジン混在スキーマ・OS別トラブルシューティングは [`flow-hybrid-architecture.md`](flow-hybrid-architecture.md) を参照。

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

---

## 3. Obsidian × Google Flow 完全連携

詳細仕様・Markdown コンテ記述規約・SSOT 境界は [`obsidian-flow-workflow.md`](obsidian-flow-workflow.md) を参照。

1. **案件立ち上げ（Obsidian `Video_Studio/Projects/<案件>/` にハブ・企画書・シナリオ・コンテ原案・Canvas を一括生成）**:
   ```bash
   python3 "$GV" obsidian-init 2026-12-06_brand_pr --title "ブランドPR動画" --client "自社" --genre davinci --engine hybrid
   python3 "$GV" obsidian-export 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json
   ```
2. **AGY と壁打ち（`obsidian` MCP / 直接編集で `01_企画書.md` ➔ `02_シナリオ案.md` ➔ `03_コンテ原案.md` を編集）**。
3. **コンテ確定 ➔ `storyboard.json` コンパイル ＆ Google Flow 実行（自動還流）**:
   ```bash
   python3 "$GV" obsidian-compile 2026-12-06_brand_pr
   python3 "$GV" obsidian-sync 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json --status delivered --delivery-path 04_Delivery_Dept/outputs/davinci/2026-12-06_brand_pr/
   ```

---

## 4. 大容量絵コンテ PDF（100MB超）参照・分割規約
`read_file` は 100MB 超のPDFを読めないため、高解像度ストーリーボード確認帳や参照絵コンテPDF（100MB超）を確認する際は直接 `read_file` せず、① `pdftoppm -png -r 120 -f <start> -l <end> input.pdf out_page` または `pypdf`/`pymupdf` で必要ページのみPNG/テキスト抽出し、②生成済み確認シートPNGを `read_file` で目視確認する。

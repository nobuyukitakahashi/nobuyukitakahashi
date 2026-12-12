# Gemini Video CLI リファレンス：API直結コマンド ＆ Google Flow / Obsidian連携

[`SKILL.md`](../SKILL.md) から分離した詳細コマンド集です。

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

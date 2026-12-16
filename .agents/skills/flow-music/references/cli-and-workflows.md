# Flow Music × Lyria 4 CLI ワークフロー ＆ 実UI操作リファレンス

[`SKILL.md`](../SKILL.md) から分離した詳細コマンド集、Google Flow Music（`www.flowmusic.app`）の実測UI操作手順、Gemini API（`v1beta` / `lyria-4`）仕様、および公式プラグイン併用手順です。

---

## 1. クロスプラットフォーム変数設定
- **Windows (PowerShell)**:
  ```powershell
  $FM = "$HOME\.gemini\config\skills\flow-music\scripts\flow_music.py"
  python $FM doctor --strict
  ```
- **macOS (zsh/bash)**:
  ```bash
  FM="$HOME/.gemini/config/skills/flow-music/scripts/flow_music.py"
  python3 "$FM" doctor --strict
  ```
> `flow_music.py` は `google-genai >= 3.10.0` または `ffmpeg` が素の Python に無い場合、自動的に管理 venv（`~/.gemini/venvs/gemini-video`）へ透過委譲する。

---

## 2. Engine A：Google Flow Music（`www.flowmusic.app`）ブラウザ協調ワークフロー（既定・追加課金ゼロ）

### 実アカウント・UI正本仕様（2026-12-16 実測確認済み）
- **対象アカウントプラン**: **Member**（Google AI Ultra 付帯・月30,000クレジット＋日次無料クレジット・最大16同時生成・`Lyria 4` / `Lyria 3.5` 切替対応）
- **主要URL**:
  - メインチャット: `https://www.flowmusic.app/`（セッション `/session/<uuid>` へ自動遷移）
  - ライブラリ: `/library/my-songs`（曲）、`/library/ingredients`（素材）、`/library/videos`（MV）、`/library/spaces`（Spaces）
  - アカウント/クレジット確認: `/settings`
- **主要DOM要素**:
  - 左ナビ: `新しいサイドチャット`（案件分離に必須）、`チャット`、`ライブラリ`、`探索`、`検索`、`Settings menu`
  - セッションヘッダー: `Producer settings` ➔ `Music model` が **`Lyria 4`** であることを確認
  - 入力バー: `textbox "Chat message"`、`button "Add audio or image"`（メニュー: `Record` / `Lyrics` / `Style` / `Remix` / `Audio` / `Image`）、`button "Send message"`
  - 書き出し形式: **WAV / MP3 / M4A** ＋ **Stem downloads**（ボーカル・楽器別）

### 標準コマンド手順（Engine A）
```powershell
# 1. 設計図（song_spec.json）作成 ＆ 検証
python $FM plan --preset cm_30s_cinematic --title "brand_cm_30s" --theme "朝の光と未来への希望" --genre davinci
python $FM validate <song_spec.json>

# 2. Downloadsベースライン固定 ＆ browserサブエージェント用指示書（flow_music_agent_brief.md）出力
python $FM prep <song_spec.json> --project brand_cm_30s --genre davinci

# 3. 親 00_COO が flow_music_agent_brief.md を内蔵 browser サブエージェントへ委譲
#    - Stage 1: 新しいサイドチャット作成 -> Lyria 4 確認 -> 生成・対話リテイク・試聴URL提示
#    - Stage 2: ユーザー承認テイクのみ WAV（必要時 Stems）ダウンロード

# 4. Downloads自動回収 ➔ 48kHz/24bit LUFSマスタリング ➔ audio_audit_board.png 視覚QA
python $FM ingest <song_spec.json> --project brand_cm_30s --genre davinci --from-downloads --master --audit

# 5. DaVinci / Premiere / gemini-video 向け NLE マニフェスト書き出し
python $FM export-nle <song_spec.json> --project brand_cm_30s --genre davinci --target davinci
```

---

## 3. Engine B：Gemini API（`v1beta` / `lyria-4`）直結ワークフロー（自動生成・量産・バッチ）

### API 正本スペック（`google-genai >= 3.10.0` 実測確認済み）
- **モデルID**: `lyria-4`（`models/lyria-4`）
- **APIバージョン**: **`v1beta` 固定**（`genai.Client(http_options={"api_version": "v1beta"})`。`v1` では 404）
- **出力フォーマット**:
  - 既定: `audio/mp3`（48 kHz ステレオ 192 kbps）
  - 無圧縮 WAV: `response_format={"type": "audio", "mime_type": "audio/wav"}`（48 kHz ステレオ 16-bit PCM WAV）
  - レスポンス配送: `inline`（base64）または `uri`（Files API URI）の双方を `flow_music.py` が自動処理
- **マルチターン編集**: `previous_interaction_id` を渡すことで、同一楽曲のステム差し替え・部分リテイク・歌詞修正・ジャンルカバー・延長を対話連鎖可能（`interactions_history.json` へ自動記録）
- **音声参照入力**: `--reference-audio`（インスト音源のみ、WAV/MP3、3秒〜5分。ボーカル入り音声は非対応）
- **課金**: Paid tier 専用（`$0.10` / 生成・編集ターン）。必ず `--dry-run` でペイロード事前検証可。

### 標準コマンド手順（Engine B）
```powershell
# 1. 課金前ドライラン確認（WAV出力指定）
python $FM generate --spec <song_spec.json> --format wav --dry-run

# 2. Lyria 4 API で無圧縮 48kHz WAV 生成 ➔ 24bit LUFSマスタリング ➔ 視覚QAボード一括実行
python $FM generate --spec <song_spec.json> --format wav --master --audit

# 3. インスト参照音源（リフ・デモ）を使ったアレンジ生成
python $FM generate "Build a warm cinematic acoustic arrangement around this guitar motif, strictly instrumental" `
  -a riff.wav --format wav --project brand_cm_30s --genre davinci --master --audit

# 4. 前の生成結果を部分編集・ステム差し替え（interactions_history.json から最新ID自動継承も可）
python $FM edit "Keep the piano and strings intact, replace the percussion with subtle brushed snare and add a warmer cello swell in the climax" `
  --project brand_cm_30s --genre davinci --format wav --master --audit

# 5. 明示的な interaction_id 指定で別分岐（フォーク）編集
python $FM edit "Transform the arrangement into sleek Tokyo city pop at 112 BPM" `
  --previous-interaction-id "v1_..." --project brand_cm_30s --format wav --master --audit
```

---

## 4. 公式 `gemini-api` プラグイン併用ガイド（コンテキスト予算保護）
- 公式プラグイン `antigravity-plugins-official/plugin/gemini-api` は、[`pc-env-sync/references/fleet-and-governance.md`](../../pc-env-sync/references/fleet-and-governance.md) の規定により普段は `disabled`（常時コンテキスト0トークン維持）。
- 通常の楽曲生成・編集は `flow_music.py`（および `/gemini-video` の `gemini_video.py bgm`）でプラグイン無効のまま全機能が動作する。
- 公式 `gemini-api` CLI スキルやドキュメント検索を直接使いたい案件のみ、一時的に以下で有効化し、案件完了後に戻す：
  ```bash
  agy plugin enable gemini-api
  # 作業完了後
  agy plugin disable gemini-api
  ```

---

## 5. `/gemini-video`・DaVinci・Premiere 連携
- `flow_music.py export-nle <song_spec.json> --target all --update-storyboard <storyboard.json>` により、マスタリング済み 48kHz/24bit WAV と分離ステム・歌詞テキストを `audio/` に集約し、`nle_audio_manifest.json` を出力（`storyboard.json` の `external_bgm_wav` にも自動反映可能）。
- 動画案件の軽量BGM生成を `/gemini-video` 側から単発実行する場合は `gemini_video.py bgm "<prompt>" --format wav -o bgm.wav` でも同じ `lyria-4` `v1beta` API を呼び出せる。

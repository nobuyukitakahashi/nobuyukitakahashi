# Dreamina（Seedance 2.0/2.5 ＆ Seedream）プロンプト設計 ＆ ModelArk 公式APIガイド

## 1. Seedance 黄金プロンプト構造（6要素分離）
Seedance 系動画モデルは単語羅列ではなく、**被写体の動きとカメラの動きを明確に分離した時系列シネマティック記述**で最高品質を発揮する：

```text
[Shot / Timeline] + [Subject + @Image N Binding] + [Subject Action] + [Environment] + [Camera Movement] + [Aesthetics / Lighting]
```

- **記入例**:
  `[0-5s] Shot 1: A silver electric SUV (@Image 1) glides smoothly along a wet mountain coastal road at dawn. Morning mist parts around the headlights. Parallel tracking shot at wheel-arch height keeping constant distance over 5 seconds. Soft golden-blue dawn rim lighting, crisp reflections, commercial 4K film grain.`

### カメラワークと参照バインディングの鉄則
1. **計測可能な映画動詞を使う**: `"dynamic camera"` のような曖昧語を避け、`Slow push-in over 5 seconds`、`Parallel tracking shot at eye level`、`Locked-off static tripod shot`、`Gentle orbit under 120 degrees`（側面参照なしでの 180°超オービットは破綻しやすいため避ける）を指定する。
2. **開始・終了フレーム（First & Last Frame）**:
   - プロンプト内で `<Image 1> is the first frame, and <Image 2> is the last frame. Smoothly transition between these two states over 5 seconds.` と明示する。
   - **重要制約**: First Frame / First-and-Last Frame 指定時は出力アスペクト比が入力画像寸法に自動ロック（APIでは `"ratio": "adaptive"` 必須）されるため、キーフレーム画像（`banana_image.py` または Seedream で事前生成）を目的の縦横比（例: `1920x1080`）に揃えておくこと。
3. **日本語テロップ後乗せ原則**: 動画内への直接日本語文字焼き込みは文字崩れの原因となるため、映像生成時は文字なし（`no embedded text, no watermark, clean frame`）で生成し、テロップは DaVinci Resolve / Premiere Pro / After Effects 側で合成する。

---

## 2. AGY `browser` サブエージェント協調運用（Dreamina Web UI）
1. **Chrome リモートデバッグ事前準備**:
   - AGY の `browser` サブエージェントが接続できるよう、Chrome で `chrome://inspect/#remote-debugging` を有効化（`DevToolsActivePort` 生成）し、`https://dreamina.capcut.com/ai-tool/home` にログインしておく。
   - `python dreamina_studio.py doctor` で `devtools_ready: true` を確認してから `browser` サブエージェントを起動する。
2. **Web UI 主要機能マッピング**:
   - **Video Generator**: モデル選択（Seedance 2.5 / Video 3.0 Pro 等）、`First frame` / `Last frame` 画像アップロード、`Subject / Multi-image Reference`、`Camera movement`、尺（`5s` / `10s`〜最大 `30s`）、比率（`16:9` / `9:16` / `1:1` / `21:9`）。
   - **Post-Enhance（Stage 2 承認カットのみ）**: `HD Upscale`（高解像度化）、`Interpolate`（フレーム補間で滑らか化）。
   - **AI Avatar / Lip Sync**: キャラクター静止画＋`gemini-video tts` 等で生成した日本語ナレーション WAV を渡して口パク動画を生成。
   - **Canvas**: 複数レイヤー・ノードでのコンポジット編集。

---

## 3. BytePlus ModelArk 公式 REST API 連携（正規エンタープライズ自動化）
Dreamina 本体には個人向けパブリック API がないため、コードから完全自動生成する場合は ByteDance 公式クラウド **BytePlus ModelArk** の API キーを使用する（サードパーティ非公式 Cookie ラッパーは禁止）。

- **環境変数**:
  - `ARK_API_KEY`（必須：ModelArk API Key。コードやファイルへ絶対ハードコードしない）
  - `ARK_BASE_URL`（任意：既定 `https://ark.ap-southeast.bytepluses.com/api/v3`）
- **動画生成エンドポイント（非同期タスク）**:
  - 作成：`POST {ARK_BASE_URL}/contents/generations/tasks`
  - 状態取得：`GET {ARK_BASE_URL}/contents/generations/tasks/{task_id}`（`status == "succeeded"` で `content.video_url` を取得）
  - ペイロード構造：`content` 配列に `{"type": "text", "text": "..."}` と、`first_frame` / `last_frame` / `reference_image` の `role` を持つ `image_url` オブジェクト（HTTPS URL または `data:image/png;base64,...`）を格納し、`ratio`（フレーム拘束時は `"adaptive"`）、`resolution`、`duration`、`return_last_frame` を指定する。
- **画像生成エンドポイント（Seedream）**:
  - `POST {ARK_BASE_URL}/images/generations`

---

## 4. `dreamina_studio.py` CLI クイックスタート（Win/Mac共通）
```powershell
$DRM = "$HOME/.gemini/config/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py"
# 0. Chrome DevToolsActivePort・FFmpeg・Downloads・ModelArk API 診断
python $DRM doctor
# 1. シネマティックコンテ設計・検証 ➔ browser指示書生成
python $DRM plan --preset cm_16_9_seedance --title "product_reveal" --theme "朝霧を抜ける次世代EVの走行" --scenes 3 --genre davinci
python $DRM validate <dreamina_spec.json>
python $DRM prep <dreamina_spec.json> --project product_reveal --genre davinci
# 2. (任意: ARK_API_KEY 設定時) 公式 ModelArk API 実行
python $DRM api-run <dreamina_spec.json> --dry-run
# 3. Downloads 回収・CFR/48kHzマスタリング・視覚QAボード生成
python $DRM ingest <dreamina_spec.json> --project product_reveal --genre davinci --from-downloads --master --codec h264 --fps 24 --audit
# 4. DaVinci Resolve (FCPXML) / Premiere Pro (EDL) 連携書き出し
python $DRM export-nle <dreamina_spec.json> --project product_reveal --genre davinci --target all
```

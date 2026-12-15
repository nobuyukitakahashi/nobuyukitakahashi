# Google Flow × Gemini API × Python「3層ハイブリッド」アーキテクチャ仕様書（Windows / macOS 完全共通）

本仕様書は、Google AI サブスクリプション枠の **Google Flow (`flow.google.com`)**、従量 API 枠の **Gemini API (`google-genai` SDK)**、および **ローカル Python / FFmpeg 自動編集工場** を単一の設計図（`storyboard.json`）で統合制御する 3層ハイブリッド基盤の正本リファレンスである。

---

## 1. 3層ハイブリッド全体構成

```mermaid
flowchart TD
    U["ユーザー依頼（テーマ / 尺 / 用途）"] --> L1
    subgraph L1["Layer 1: 司令塔 ＆ Gemini API 素材生成（gemini_video.py plan / flow-prep）"]
        P1["絵コンテ設計 JSON（gemini-4-neon）"]
        P2["参照キーフレーム生成（最新 gemini-nano-banana-* 動的解決）"]
        P3["ナレーション TTS（gemini-3.8-flash-tts）＆ BGM（lyria-3.5）"]
        P4["補助カット API 動画生成（engine='api': gemini-omni-1.2-flash）"]
        P5["flow_session.json（Downloads ベースライン記録）＋ flow_agent_brief.md 出力"]
        P1 --> P2 --> P3 --> P4 --> P5
    end
    L1 --> L2
    subgraph L2["Layer 2: Google Flow Web Studio 操作（AGY browser サブエージェント）"]
        B1["Chrome Remote Debugging 接続（Mac / Win 自動診断）"]
        B2["flow.google.com へプロンプト ＆ キーフレーム画像を投入"]
        B3["サブスク枠で Veo 高品位クリップを生成 ➔ Downloads へ MP4 保存"]
        B1 --> B2 --> B3
    end
    L2 --> L3
    subgraph L3["Layer 3: Python 自動回収・規格化・MA・QA 工場（flow-ingest --compose --audit）"]
        F1["新規 MP4 の安全特定（既存ファイル・.crdownload 除外・SHA256 重複防止）"]
        F2["FFmpeg 自動規格化（解像度・24fps・尺トリム ➔ scene_XX.mp4）"]
        F3["全カット xfade 結合 ＋ ナレーション自動ダッキング ＋ EBU R128 ラウドネス正規化"]
        F4["audit_board.png（6分割コンタクトシート）＋ verify_media.py 機械監査"]
        F1 --> F2 --> F3 --> F4
    end
    L3 --> QA["07_QA_Dept（qa-verifier 独立検収）➔ 04_Delivery_Dept 納品"]
```

---

## 2. Windows / macOS クロスプラットフォーム自動解決マトリクス

OS ごとのパス・権限・インストーラー差異を Python 側で吸収し、**全4台フリート（Win×3＋Mac×1）で同一コマンド実行**を保証する。

| 要素 | Windows 10/11 | macOS (Apple Silicon / Intel) | 自動フォールバック機構 |
| :--- | :--- | :--- | :--- |
| **専用 Python 環境** | `%USERPROFILE%\.gemini\venvs\gemini-video\Scripts\python.exe` | `~/.gemini/venvs/gemini-video/bin/python` | 素の `python` / `/usr/bin/python3` で起動しても `google-genai` 未導入時は自動で専用 venv へ透過委譲（`sync_pc_env.ps1` / `sync_mac_env.sh` で自動構築） |
| **FFmpeg / FFprobe** | PATH ➔ WinGet / Scoop / Chocolatey / `C:\ffmpeg\bin` ➔ `imageio-ffmpeg` | PATH ➔ `/opt/homebrew/bin` / `~/.local/bin` ➔ `imageio-ffmpeg` | 単体 `ffprobe` 不在環境でも `ffmpeg -hide_banner -i` 解析へ自動フォールバック |
| **Chrome CDP ポート** | `%LOCALAPPDATA%\Google\Chrome\User Data\DevToolsActivePort` | `~/Library/Application Support/Google/Chrome/DevToolsActivePort` | `flow-doctor` が `NOT_ENABLED` / `PERMISSION_BLOCKED`（macOS フルディスクアクセス未許可） / `STALE_PORT_FILE`（死活ソケット検査） / `READY` を即時判定 |
| **Downloads フォルダ** | レジストリ Known Folder GUID（Dドライブ移動等も追従）➔ `~\Downloads` | `~/Downloads`（または `FLOW_DOWNLOADS_DIR`） | `flow-prep` 時点の既存 MP4 スナップショットを記録し、以後の新規ダウンロードのみを時系列順・番号ヒント順で安全回収 |

---

## 3. `storyboard.json` シーン別ハイブリッド指定スキーマ

`scenes[]` の各要素に `"engine": "flow"` または `"engine": "api"` を指定することで、**「重要なヒーローカットはサブスク枠の Google Flow（Veo 3.1 / Ingredients-to-Video / Nano Banana 3 統合キャンバス）」「素早いトランジションやインサートは Gemini Omni API」** のような混在制作ができる（省略時は `--engine` 引数に従う）。

- **`flow_settings.model_family`**: `Veo 3.1`（既定） / `Veo 3.1 Fast` / `Veo 3.1 Lite` / `Nano Banana 3`
- **`flow_settings.flow_mode`**: `text_to_video` / `frames_to_video`（`first_frame`＋`last_frame`） / `ingredients_to_video`（`ingredients` 複数素材統合・最大14枚参照整合） / `nano_banana_3_canvas`（Web限定 Interactive Image Editor［精密オブジェクト選択・色/文字ネイティブ制御・Style Packs・最大5枚バッチ編集］＋8種の専用 Flow Tools［レイヤー分解・クリーンベクターSVG抽出・高度テキスト操作］➔ Veo 3.1 動画化）
- **`flow_settings.upscale_4k`**: `true` で 4K（静止画は最大8K・透過PNG対応）アップスケーリング指示を `flow_agent_brief.md` へ出力

```json
{
  "title": "kiribayashi_nature_pr",
  "concept_ja": "朝霧の南アルプスと清流を描くブランドムービー",
  "aspect_ratio": "16:9",
  "resolution": "1080p",
  "transition": "fade",
  "transition_duration": 0.4,
  "narration_script_ja": "光が差し込む朝、新しい物語が始まります。",
  "bgm_prompt": "Warm cinematic acoustic guitar and soft strings, instrumental",
  "scenes": [
    {
      "scene_id": 1,
      "title_ja": "朝霧の稜線（ヒーローカット / Ingredients-to-Video）",
      "engine": "flow",
      "duration": 8,
      "prompt": "Sweeping aerial drone shot over misty mountain ridges at golden sunrise, 35mm cinema lens",
      "keyframe_prompt": "Photorealistic golden sunrise over misty Japanese Alps",
      "ingredients": ["hero_char.png", "alps_bg.png"],
      "flow_settings": {
        "model_family": "Veo 3.1",
        "flow_mode": "ingredients_to_video",
        "thinking": "高",
        "count": 1,
        "upscale_4k": false
      }
    },
    {
      "scene_id": 2,
      "title_ja": "清流のきらめき（API高速カット）",
      "engine": "api",
      "duration": 6,
      "prompt": "Macro slow-motion shot of crystal-clear mountain stream sparkling in morning sunlight",
      "keyframe_prompt": "Crystal-clear mountain stream macro sunlight"
    }
  ]
}
```

---

## 4. AGY 標準オーケストレーション手順（一気通貫プロトコル）

AGY メインエージェントがハイブリッド制作依頼を受けた際は、以下の 5 ステップで進行する：

1. **環境ヘルスチェック（初回のみ）**:
   - `gemini_video.py doctor`（および `flow-doctor --strict`）を実行し、`flow_hybrid_ready: true` を確認する。
   - `NOT_ENABLED` の場合は Chrome で `chrome://inspect/#remote-debugging` の有効化を案内。
   - macOS で `PERMISSION_BLOCKED` の場合は「システム設定 > プライバシーとセキュリティ > フルディスクアクセス」で Antigravity の許可を案内。
2. **Layer 1 実行（企画 ＆ API 素材一括準備）**:
   - `gemini_video.py plan ...` で `storyboard.json` を設計。
   - `gemini_video.py flow-prep <storyboard.json> --project <案件名> --genre <davinci|aftereffects|premiere> --generate-keyframes --run-api-scenes --with-narration --with-bgm` を実行。
   - これにより `drafts/<案件名>/` にキーフレーム画像・TTS・BGM・API担当クリップと **`flow_agent_brief.md`** が生成され、`Downloads` フォルダのベースライン時刻がロックされる。
3. **Layer 2 実行（`browser` サブエージェント委譲）**:
   - 生成された `flow_agent_brief.md` の内容（対象シーンのプロンプト・添付キーフレーム絶対パス・アスペクト比・完了条件）をそのまま `invoke_subagent(TypeName="browser", Role="Google Flow Producer", Prompt=...)` に渡して実行し、完了通知を待つ。
4. **Layer 3 実行（自動回収・FFmpeg 規格化・MA 合成・監査ボード出力）**:
   - `gemini_video.py flow-ingest <storyboard.json> --project <案件名> --genre <genre> --from-downloads --compose --audit` を実行。
   - 生成された `audit_board.png` を `read_file` で視覚確認する。
5. **独立 QA 検収 ＆ 納品**:
   - `qa-verifier` サブエージェントへ要件・対象パス・合格基準を渡して `PASS` を取得し、`04_Delivery_Dept`（または指定出力先）へ納品する。

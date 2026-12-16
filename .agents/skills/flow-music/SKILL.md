---
name: flow-music
description: Google Flow Music（www.flowmusic.app＋browser協調）とGemini API（v1beta/lyria-4）＋FFmpeg 48kHz/24bitマスタリングによるハイブリッド音楽制作スキル（/flow-music）。
---

# 🎼 Google Flow Music × Lyria 4 ハイブリッド音楽制作スイート (`/flow-music`)

**Google Flow Music（`www.flowmusic.app` / Member 特典枠）**、**Gemini API（`v1beta` / `lyria-4`）**、および **ローカル FFmpeg 48kHz/24bit マスタリング＆視覚QA（`flow_music.py`）** を単一設計図（`song_spec.json`）で統合運用するハイブリッド音楽制作スキル。詳細コマンド・UI操作・API仕様は [`references/cli-and-workflows.md`](references/cli-and-workflows.md) を参照。

## 1. ディレクトリ規約 ＆ CLI 入口
- **CLI本体**: `.agents/skills/flow-music/scripts/flow_music.py`（管理 venv `~/.gemini/venvs/gemini-video` へ自動委譲・Win/Mac 共通）
  - サブコマンド: `doctor` / `plan` / `validate` / `prep` / `generate` / `edit` / `ingest` / `audit` / `export-nle`
- **単一正本パス**: 試作 `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/`（既定 `davinci`、または `premiere` / `aftereffects` / `blender` / `moho` / `web`）➔ `qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` 納品・[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) 更新。

## 2. ハイブリッド 2エンジン自動ルーティング ＆ 安全ガバナンス（必守）
1. **Engine A（既定・追加課金ゼロ／対話追い込み）: Google Flow Music (`www.flowmusic.app`)**
   - Google AI Ultra 付帯 **Member プラン特典枠**（月30,000クレジット・最大16同時生成・WAV/MP3/M4A・Stem downloads 対応）を優先活用。
   - `flow_music.py prep` で **`flow_music_agent_brief.md`** を生成し、親 `00_COO` から公式内蔵 `browser` サブエージェントへ委譲する（`chrome-devtools` 直接呼出は禁止）。
   - **2段階セレクション・ゲート**: Stage 1（新しいサイドチャット＋`Lyria 4` 確認＋対話生成・部分リテイク）➔ Stage 2（承認テイクのみ WAV / Stems ダウンロード ➔ `ingest --from-downloads --master --audit`）。
2. **Engine B（自動生成・バッチ・CI/パイプライン）: Gemini API (`v1beta` / `lyria-4`)**
   - `flow_music.py generate` / `edit` で `v1beta` Interactions API を直結実行（`--format wav|mp3`、インスト音声参照 `-a`、マルチターン部分/ステム編集 `--previous-interaction-id`、`--dry-run` 課金前確認）。Paid tier `$0.10/req`・環境変数 `GEMINI_API_KEY` 必須（出力・ログ厳禁）。
   - 公式プラグイン `gemini-api` はコンテキスト予算保護のため既定 OFF。シェル対話 CLI が必要な案件のみ `agy plugin enable gemini-api` で一時有効化する。
3. **CAPTCHA・認証 ＆ 著作権安全**:
   - ログイン画面・CAPTCHA 検知時は自動回避せず即停止し、可視ブラウザ上でのユーザー操作を依頼する。既存アーティスト名義の模倣指示は禁止（SynthID / C2PA 自動付与）。

## 3. リファレンス ＆ QA 必須手順
- CLI実行・Flow Music DOM操作・API/プラグイン併用手順：[`references/cli-and-workflows.md`](references/cli-and-workflows.md)
- プリセット・ラウドネス基準一覧：[`references/presets.json`](references/presets.json)
- Lyria 4 ソングプラン・日本語歌詞・ステム編集・Suno使い分けガイド：[`references/lyria4-prompt-guide.md`](references/lyria4-prompt-guide.md)
- **QA 必須**: マスタリング後は必ず `audio_audit_board.png`（波形＋スペクトログラム＋LUFS/True Peak）を生成・`read_file` 目視確認したうえで、読取専用 `qa-verifier` の `PASS` を取得すること。

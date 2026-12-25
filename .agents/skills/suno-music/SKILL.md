---
name: suno-music
description: Suno Premier/Studio（MCP＋browser）と48kHz/24bit整音・QAスキル。
---

# 🎵 Suno Premier × Suno Studio ハイブリッド音楽制作スイート (`/suno-music`)

**Suno Premier（v5.5 / Suno Studio 2.1）** を、**①公式リモート MCP（`suno-mcp-plugin` / `https://api.suno.com/mcp` 約63ツール）**、**②AGY内蔵 `browser` による Suno Studio（`https://suno.com/studio`）DAW精密制御**、**③ローカル `suno_studio.py`（48kHz/24bit EBU R128整音・12パートStemユニティ変換・MIDI回収・視覚QA）** の3層ハイブリッドで制御するスキル。

## 1. 単一正本パス ＆ CLI 入口
- **CLI本体**: `.agents/skills/suno-music/scripts/suno_studio.py`（`doctor` / `mcp-lease` / `plan` / `validate` / `prep` / `ingest` / `audit` / `export-nle`・ゼロ依存）
- **単一正本パス**: 作業 `02_Creative_Dept/<genre>/drafts/<案件>/`（既定 `davinci` / `premiere` / `aftereffects`）➔ `qa-verifier` 合格後 `04_Delivery_Dept/outputs/<genre>/<案件>/` 納品・[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) 更新。

## 2. 3層ハイブリッド制御の責務分界（必守）
詳細な機能対照表と既存曲最大活用手順は [`references/premier-studio-hybrid-guide.md`](references/premier-studio-hybrid-guide.md) を参照。

1. **Layer 1：公式リモート MCP（API直結・普段0トークン隔離）**:
   - 有効化：`python suno_studio.py mcp-lease hold`（12h自動同期保護）➔ UI `[suno-mcp-plugin](customization://suno-mcp-plugin)` をライブON（終了時は `mcp-lease release`）。
   - 担当：ライブラリ検索（`library-search`/`library-list`）、残高確認（`account-usage`）、新規/派生生成（`audio-create`/`audio-covers-create`/`audio-extensions-create`）、**12パートStem分離（`audio-stems-create`）**、**MIDI抽出（`audio-midi`）**、Persona管理（`voices-*`）。
2. **Layer 2：内蔵 `browser` 制御（Suno Studio 2.1 DAW / Web固有UI）**:
   - `suno_studio.py prep --mode studio|create|stems-midi|cover-remake` で指示書を生成し、親 `00_COO` から内蔵 `browser` サブエージェントへ委譲（`chrome-devtools` 直接呼出禁止）。
   - 担当：**`https://suno.com/studio`（`Open in Studio`）** 上でのマルチトラック編集、**Studio 2.1 Video Track 映像同期当て（CMカット尺合わせ）**、ナレーション帯域（1–4kHz）の特定メロディStemミュート/オートメーション、**Vocal Tune** 日本語ピッチ微調整、**MIDI-as-Prompt**、小節単位の再生成、および **DL枠消費なしの Studio 無制限エクスポート**。
3. **Layer 3：ローカル規格化・商用権利監査・視覚QA（`suno_studio.py`）**:
   - **商用権利ゲート（`06_Legal_Dept`）**: Free期間生成曲は Premier 契約後も遡及商用権が自動付与されないため、`source_tier=free_unknown` の場合は必ず現役 Premier セッション内で `audio-covers-create` / Remake を通してから商用CMへ投入する（Pro/Premier 期間生成曲はそのまま商用・Studio利用可）。
   - **クレジット/DL枠保護**: 通常ライブラリDL（Premier月60枠）は試聴承認後に実行し、マルチトラック書き出しは枠消費なしの **Suno Studio Export** を優先する。ログイン/CAPTCHA検知時は即停止し人間操作を依頼する。

## 3. リファレンス ＆ QA 必須手順
- Premier × Suno Studio 2.1 × MCP ハイブリッド制御ガイド：[`references/premier-studio-hybrid-guide.md`](references/premier-studio-hybrid-guide.md)
- CLI 実行ワークフロー例：[`references/cli-workflows.md`](references/cli-workflows.md)
- プリセット・ラウドネス基準一覧（`-16.5 LUFS` `cm_online_mix` 含む）：[`references/presets.json`](references/presets.json)
- v5.5 メタタグ＆日本語発音ガイド：[`references/suno-v5-metatags-guide.md`](references/suno-v5-metatags-guide.md)
- **QA必須**: `ingest --master [--master-stems] --audit` で `audio_audit_board.png` を生成・`read_file` 目視確認の上、読取専用 `qa-verifier` の `PASS` を取得すること。

# 組織自律進化・基盤構築ログ（2026-12-09 v56：Dreamina × AGY ハイブリッド映像・画像制作スイート `/dreamina` 新設）

- **対象フェーズ**: Lane C（基盤・組織進化・ハイブリッド動画制作スキル新設）
- **判定ステータス**: `[UPDATED: 新規スキル /dreamina 実装完了]`

## 1. 背景 ＆ 実証調査結果
- ByteDance **Dreamina (`https://dreamina.capcut.com/ai-tool/home`)** との Antigravity 連携可能性を実測調査した結果、① Antigravity Marketplace に公式プラグインは未提供、② Dreamina 個人サブスク版には公式パブリック REST API / 公式 MCP サーバーは未提供、③ エンタープライズ正規 API は **BytePlus ModelArk**（`/api/v3/contents/generations/tasks`［Seedance 2.0/2.5］および `/api/v3/images/generations`［Seedream］）で提供されていることを確認。
- また実機 `browser` サブエージェント接続テストにより、Chrome `DevToolsActivePort` 未有効化時の接続失敗（`chrome://inspect/#remote-debugging` 未設定）が主要ボトルネックであることを実証確認した。
- 非公式 Cookie 抜き取りラッパーやサードパーティ製 MCP を排除し、**① AGY 内蔵 `browser` サブエージェント協調＋Chrome CDP 事前診断**、**② BytePlus ModelArk 公式 REST API ブリッジ**、**③ FFmpeg CFR/ProRes/48kHz マスタリング・視覚QA・DaVinci Resolve (FCPXML v1.10) / Premiere Pro (CMX3600 EDL) / `/gemini-video` 連携**を統合したゼロ依存ハイブリッドスキル `/dreamina` を構築した。

## 2. 新設ファイル ＆ Zero-Net-Bloat 実測収支
- **新規スキル**: `.agents/skills/dreamina/`
  - `SKILL.md`（Frontmatter `+117 B` のみ）
  - `scripts/dreamina_studio.py`（Win/Mac 共通・標準ライブラリ＋FFmpegのみ、全9サブコマンド：`doctor`, `open-browser`, `plan`, `validate`, `prep`, `api-run`, `ingest`, `audit`, `export-nle`）
  - `scripts/test_dreamina_studio.py`（Zip Slip 防御・ModelArk ドライラン・実 FFmpeg CFR/48kHz 無音補完・視覚監査ボード生成・FCPXML v1.10 / EDL 検証を含む E2E 自動テスト 4件）
  - `references/presets.json`（Seedance CM 16:9 / SNS 9:16 / First-Last Morph / Multi-Ref / Avatar Lip-Sync / Seedream 2K の6プリセット）
  - `references/seedance-prompt-and-api-guide.md`（Seedance 6要素プロンプト構文・First/Last Frame `adaptive` ロック規約・ModelArk 公式 API 仕様）
- **コンテキスト予算（`verify_org.py --json` 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`19,050 B`（`5,142 tokens`）［増減 `±0 B`］**
  - **組織スキル数 / Frontmatter**: `30` ➔ **`31` スキル**（`4,284 B` ➔ **`4,401 B`［`+117 B`］**、有効33スキル合計 `5,455 B`）
  - **常駐 MCP サーバー**: **`1` サーバー維持**（アイドル MCP 増加ゼロ）

## 3. 検証結果
- `test_dreamina_studio.py`: **4/4 PASS**
- `eval_harness.py`: **97/97 PASS**
- `verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`）**
- 視覚監査ボード実描画確認：`dreamina_audit_board.png`（3×2 タイルコンタクトシート・`177,955 B` ≦ 1.5 MiB ガード内）を `read_file` で目視確認済み。

# 組織自律進化・基盤刷新ログ（2026-12-25 v60.1：Suno Premier × Suno Studio 2.1 × 公式MCP 3層ハイブリッド制御刷新 ＆ 飯田まちづくり電力 Studio パッケージ構築）

- **対象フェーズ**: Lane C（基盤・スキル・MCP/JIT統制刷新）＋ Lane A（飯田まちづくり電力 Suno Studio 展開準備）
- **判定ステータス**: `[UPDATED: 改善実施]`

### 1. 背景 ＆ 実証調査結果
- オーナーの Suno 契約が **Suno Premier**（10,000 credits/月・通常ライブラリ 60 DL/月・**Suno Studio 2.1 [`https://suno.com/studio`] フル開放＆Studio書き出し無制限**・12パート Multi-Stem 分離・Audio-to-MIDI 抽出・Video Track 映像同期）へアップグレードされたことに伴い、旧 Pro 前提（Early Access 待ち表記・2ステム限定・`suno.com/create` のみ・SessionStart 同期による `suno-mcp-plugin` 強制無効化競合）の `/suno-music` および `suno-mcp-plugin` を全面刷新。
- **5項目 Pre-Mortem ＆ 法務（`06_Legal_Dept`）検知**:
  1. `env_doctor.js` の `plugins_gov` が `design` プロファイルしか持たなかったため、`suno-mcp-plugin` を有効化すると2分後の次回 `SessionStart` 自動同期で強制 `disable` される潜在不具合を特定 ➔ 12時間TTL付き `suno` / `media` JIT プロファイルを追加し完全解消。
  2. 12パート Stem に個別に `loudnorm` を適用すると NLE 上での合算ミックスバランスが崩壊する音響事故を防止するため、Stem 専用の**ユニティゲイン（`0 dB`）`48kHz / 24bit PCM` 変換（`--master-stems`）**を新設。
  3. Suno 規約上、Free プラン期間生成曲には Premier 契約後も遡及商用権が自動付与されないため、`validate_song_spec` に `commercial_provenance.source_tier` 監査（`free_unknown` 時の現役 Premier セッション Cover/Remake 必須ゲート）を実装。

### 2. 変更ファイル ＆ Zero-Net-Bloat 監査結果
- **スキル・スクリプト刷新**:
  - `.agents/skills/suno-music/SKILL.md`（Frontmatter `-8 B` 減算・3層ハイブリッド責務分界へ刷新）
  - `.agents/skills/suno-music/scripts/suno_studio.py`（`mcp-lease`・4ワークフローモード `create|studio|stems-midi|cover-remake`・12パートStem分類＆ユニティ48k/24b変換・`.mid`/`.midi` 回収・商用プロビナンス検証・`agy plugin list` 準拠の状態検知）
  - `.agents/skills/suno-music/scripts/test_suno_studio.py`（6テストスイート：12パートStem・Zip Slip遮断・MIDI回収・ユニティ48k/24b変換・商用権利ガード・JITリース往復）
  - `.agents/skills/suno-music/references/premier-studio-hybrid-guide.md`（新設：3層制御マトリクス＆既存曲5大レシピ）
  - `.agents/skills/suno-music/references/presets.json`（`cm_online_mix` `-16.5 LUFS`・`brand_jingle_cm_vocal` 追加）
  - `.agents/skills/suno-music/references/cli-workflows.md`, `suno-v5-metatags-guide.md`
- **プラグイン ＆ 4台マルチPC JIT 統制**:
  - `.agents/plugins/suno-mcp-plugin/plugin.json`（v2.0.0 Premier / OAuth 2.1 ~63ツール対応）
  - `.agents/skills/pc-env-sync/scripts/env_doctor.js`, `sync_pc_env.ps1`（純ASCII維持）, `references/fleet-and-governance.md`, `07_QA_Dept/scripts/verify_org.py`
- **飯田まちづくり電力 Studio 実行パッケージ（既存 `04_Delivery_Dept` 正本無改変）**:
  - `02_Creative_Dept/davinci/drafts/20261225_iiden_suno_premier_studio/`（`song_spec.json`, `suno_agent_brief.md`, `lyrics_display.txt`, `suno_session.json`, `README_iiden_premier_playbook.md`）
- **コンテキスト予算**: 常時注入ルール変更 `±0 B`、スキル Frontmatter 純減（`4,438 ➔ 4,269 B`、`-169 B`：`suno-music`/`flow-music`/`pc-env-sync` 圧縮により OMEN 上の公式 `blender`+`github` プラグイン有効時でも `5,048 <= 5,074 B` ラチェット天井内を達成）、常駐 MCP 増加 `0`（12h TTL JIT隔離維持）。

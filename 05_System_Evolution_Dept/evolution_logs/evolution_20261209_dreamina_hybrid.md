# 組織自律進化・基盤構築ログ（2026-12-09 v56：Dreamina × AGY ハイブリッド制作スイート `dreamina-plugin` 新設 ＆ 普段0トークン隔離）

- **対象フェーズ**: Lane C（基盤・組織進化・オンデマンドプラグイン隔離スキル新設）
- **判定ステータス**: `[UPDATED: オンデマンドプラグイン dreamina-plugin 実装・普段 0 B 隔離完了]`

## 1. 背景 ＆ 実証調査結果
- ByteDance **Dreamina (`https://dreamina.capcut.com/ai-tool/home`)** は公式 Marketplace プラグインや個人向けパブリック REST API が未提供であり、エンタープライズ正規 API は **BytePlus ModelArk**（`/api/v3/contents/generations/tasks`［Seedance 2.0/2.5］および `/api/v3/images/generations`［Seedream］）で提供されていることを確認。
- またオーナー運用方針（「普段は使用しないため、スキルの無駄を省いてトークンの無駄な消費を避ける」）に基づき、通常の `.agents/skills/`（毎ターン `<skills>` に Frontmatter 117 B が常時注入される）ではなく、**既定 OFF（`"disabled": true`）のオンデマンド・プラグイン `.agents/plugins/dreamina-plugin/`** にパッケージ化し、`env_doctor.js` の自動 OFF 復帰ガバナンス（`reconcile-plugins`）へ組み込むことで、**非使用時の常時トークン消費を完全ゼロ（ルール `±0 B`・Frontmatter `±0 B`・MCP `±0`）** に設計した。

## 2. 新設・更新ファイル ＆ Zero-Net-Bloat 実測収支
- **新規オンデマンドプラグイン**: `.agents/plugins/dreamina-plugin/`
  - `plugin.json`（`"disabled": true`、`agy plugin validate` 準拠）＆ `README.md`
  - `skills/dreamina/SKILL.md`
  - `skills/dreamina/scripts/dreamina_studio.py`（Win/Mac 共通・標準ライブラリ＋FFmpegのみ、全9サブコマンド：`doctor`, `open-browser`, `plan`, `validate`, `prep`, `api-run`, `ingest`, `audit`, `export-nle`）
  - `skills/dreamina/scripts/test_dreamina_studio.py`（E2E 自動テスト 4/4 PASS）
  - `skills/dreamina/references/presets.json` ＆ `seedance-prompt-and-api-guide.md`
- **4台マルチPC自動OFF統制（切り忘れ防止仕掛け）**:
  - `sync_pc_env.ps1`（純粋ASCII）・`sync_mac_env.sh`（純粋LF）：旧 `~/.gemini/config/skills/dreamina` の自動パージ＋`~/.gemini/config/plugins/dreamina-plugin` 同期を追加。
  - `env_doctor.js`・`fleet-and-governance.md`：`recommendedOffPlugins` / `disableList` に `dreamina-plugin` を登録し、起動ランチャーや `/pc-env-sync` 実行時に自動で `disabled` へ戻す省トークン機構を統合。
- **コンテキスト予算（`verify_org.py --json` 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`19,050 B`（`5,142 tokens`）［増減 `±0 B`］**
  - **常時ロード組織スキル / Frontmatter（30スキル）**: **`4,284 B`［増減 `±0 B`・普段の追加トークン完全ゼロ］**（有効32スキル合計 `5,338 B`）
  - **検証済みリポジトリプラグイン**: `4` ➔ **`5` 件**（`agy_plugin_valid: true`）
  - **常駐 MCP サーバー**: **`1` サーバー維持**

## 3. 検証結果
- `test_dreamina_studio.py`: **4/4 PASS**
- `eval_harness.py`: **97/97 PASS**
- `verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`, `agy_plugin_valid: true`, `repo_plugins_validated: 5`）**

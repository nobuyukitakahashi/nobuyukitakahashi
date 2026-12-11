# 組織自律進化・基盤改修ログ（2026-12-11 v58.2：`modern-web-guidance` 普段0トークン隔離 ＆ Web更新・保守・制作時の動的参照ブリッジ `web_guidance.py` 統合）

- **対象フェーズ**: Lane C（基盤・組織進化 / Tier 1: オンデマンドプラグイン隔離・ローカルSSD動的参照CLI新設・Web系3スキル統合）
- **実行モデル**: `Gemini 4 Carbon (High)`
- **判定ステータス**: `[UPDATED: 普段0トークン隔離・ローカルSSDオンデマンド参照CLI・test_web_guidance 5/5 PASS・verify_org PASS]`

## 1. 背景 ＆ 実機実証調査結果
1. **常駐時のコンテキスト消費課題**: Agent Marketplace 公式 `modern-web-guidance-plugin`（v1.0.4）は `modern-web-guidance` と `chrome-extensions` の2つの大型 Frontmatter を含むため、常時 `enabled: true` のままでは非 Web 作業（映像・3D・DTP・リサーチ・事務等）を含む全会話・全ターンで `<skills>` カタログ予算を消費する。
2. **パッケージ実構造の実証**: バンドル本体（`skills/modern-web-guidance/modern-web.mjs`）は外部 npm 依存ゼロの単一 ESM CLI であり、全17カテゴリ（214ガイド）のハイブリッド検索（`search`）・全文取得（`retrieve`）・既存コードの旧記法監査（`legacy-scan`）を内蔵していることを実測確認した。また毎回 `npx -y modern-web-guidance@latest` を呼ぶとネットワーク照会で数秒〜十数秒を要しオフライン時に停止するが、ローカルSSD（`~/.gemini/runtime/modern-web-guidance/`）へオンデマンド展開して `node` 直実行することで Google Drive 同期負荷ゼロのまま高速・オフライン耐性付きで呼び出せることを確認した。

## 2. 改修内容 ＆ Zero-Net-Bloat 実測収支
- **オンデマンド Web ガイダンス CLI ＆ 自動テスト新設**:
  - [`web_guidance.py`](../../.agents/scripts/web_guidance.py)（Win/Mac 共通・外部 Python 依存ゼロ）: ローカルSSD `~/.gemini/runtime/modern-web-guidance/` への初回自動ステージング（14日キャッシュ・オフライン自動フォールバック）、複数英語UIクエリの一括検索＋ガイド取得（`brief`）、個別 `search` / `retrieve` / `list`、既存サイトの旧パターン検出（`scan` ＝ `legacy-scan --json`）、および必要時のプラグイン一時切替（`plugin-on` / `plugin-off` / `status`）を実装。
  - [`test_web_guidance.py`](../../.agents/scripts/test_web_guidance.py): `modern-web-guidance-plugin` が `enabled: false`（普段0トークン待機モード）の状態での `setup` / `status` / 重複排除 `search` / UTF-8 BOMなし大容量 `retrieve --out` / 1ターン `brief --out` / 既存HTML `scan` の **5/5 自動回帰テスト**を実装。
- **普段 OFF 隔離 ＆ 全4台マルチPC配布**:
  - [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js) の `reconcilePlugins` 自動 `disable` 統制に加え、[`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md) §3 へ運用仕様を明記し、[`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)（純粋ASCII）・[`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)（純粋LF）で `~/.local/bin/web_guidance.py` を全ワークスペース横断利用可能に配布。
- **Web 更新・保守・新規制作 3スキルへの動的参照組み込み（全スキル `< 4,000 B` ＆ Frontmatter `±0 B` 厳守）**:
  - [`wordpress-avada-maintenance/SKILL.md`](../../.agents/skills/wordpress-avada-maintenance/SKILL.md)（`3,940 B < 4,000 B`）＆ [`references/avada-snippets-and-wpcli.md`](../../.agents/skills/wordpress-avada-maintenance/references/avada-snippets-and-wpcli.md) §5
  - [`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)（`2,739 B < 4,000 B`）＆ [`references/genre-web.md`](../../.agents/skills/design-system/references/genre-web.md) §4
  - [`writing/SKILL.md`](../../.agents/skills/writing/SKILL.md)（`3,132 B < 4,000 B`）
- **コンテキスト予算（[`verify_org.py --json`](../../07_QA_Dept/scripts/verify_org.py) 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`18,691 B`（`5,042 tokens`）［増減 `±0 B`］**
  - **常時ロード組織スキル Frontmatter（30スキル）**: **`4,284 B`［増減 `±0 B`］**
  - **有効プラグイン合算 Frontmatter（3コア維持・13既定OFF）**: **`1,054 B`（総有効 Frontmatter `5,338 B`）［増減 `±0 B`］**
  - **常駐 MCP サーバー**: **`1` サーバー維持［増減 `±0`］**

## 3. 検証結果
- `python .agents/scripts/web_guidance.py plugin-off` ➔ `status`: `enabled: false`, `idleZeroTokenMode: true` 確認
- `python .agents/scripts/test_web_guidance.py`: **`5/5 PASS`**
- `python 07_QA_Dept/scripts/verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`, `eval_harness_passed: true`［113/113 PASS］）**

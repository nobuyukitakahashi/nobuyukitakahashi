# AI変更履歴 (AICHANGELOG)

## 2026-12-04 (v45): `/system-evolution` Deep監査（App v2.38.0 / CLI v1.5.24 追随・Tier 0 月次アーカイブ分離・P1〜P4 提案策定）

### 変更理由
1. Antigravity App `v2.38.0`・IDE Extensions `v1.14.0`・ローカル `agy` CLI `1.5.24` への更新差分、全20モデル動的照会、および直近14日（73会話/6,952ステップ）の内部軌跡を4軸センサー＋並列ワークフローで監査するため。
2. 肥大化した `AICHANGELOG.md`（274行）から 2026年11月分（v32〜v41）をアーカイブ分離し、参照時のコンテキスト消費を削減するため（Tier 0 即時整備）。

### Before / After
- **Tier 0 実施**:
  - [`05_System_Evolution_Dept/state/upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json): App `v2.38.0` / IDE Ext `v1.14.0` / CLI `1.5.24` / `llms.txt` 149 URL / 20モデルのベースラインを確定。
  - [`05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md`](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md): 2026-11（v32〜v41）を無欠損移管し、本ファイルを当月（2026-12）エントリのみへ軽量化（`274行` ➔ `73行`）。
- **監査ログ ＆ Tier 1/2 改善提案（P1〜P4 承認待ち）**: [`05_System_Evolution_Dept/evolution_logs/evolution_20261204_v45.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261204_v45.md)（`verify_org.py`: PASS［33,256 B / 9,050 tokens］、`verify_all_projects.py`: PASS［43対象］）。

---

## 2026-12-04 (v44): 木下建設（`kinoshitakensetsu.jp`）業務一式の独立プロジェクト分離・GitHub非公開リポジトリ化

### 変更理由
1. `nobuyukitakahashi` 内の各部門フォルダに分散していた木下建設株式会社のサイト・採用広報業務資産全101件（ユニーク90件＋重複残置JPG 11件）を、他クライアント21サイトと同一階層の独立プロジェクト `G:\マイドライブ\git\antigravity\kinoshitakensetsu.jp` へ完全分離し、リポジトリの責務分離と軽量化を図るため。

### Before / After
- **新設独立プロジェクト（`antigravity/kinoshitakensetsu.jp`）**: `AGENTS.md`・`.gitignore`・`AICHANGELOG.md`・`for_agent/`（`PROJECT_MASTER.md`・調査/法務/広報/ログ）・`sources/`（原典PDF・録音・本番スクショ・抽出写真37枚）・`aimeikai_2027/`（汎用相対パス化した生成スクリプト3点・HTML 7点・プレビュー13点・本番PDF 3点・JPG 11点）・`site/` へ単一正本集約し、Google Drive 4防御適用ローカル Git 初期化 ＆ GitHub 非公開リポジトリ（`nobuyukitakahashi/kinoshitakensetsu.jp`）へ Push。
- **`nobuyukitakahashi` 軽量化**: SHA-256 ハッシュ一致検証後に移管対象90ファイル＋重複残置 JPG 11枚（計101ファイル）を撤去し、[`04_Delivery_Dept/outputs/INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) を整合更新。

---

## 2026-12-03 (v43): `/system-evolution` Deep監査・全5提案適用 — Zero-Net-Bloat超過解消（-5,860 B）・`org_guard.js` PS5.1事前遮断・宣言的 `.agents/agents/` 移行・休眠スキル統合

### 変更理由
1. 常時ルール合計が `39,116 B`（目標 `38,500 B` 超過）に達し、かつ `.agents/rules/global-policy.md` が `trigger:` 欠落でサイレント破棄されていたため、Map-Not-Manual 原則で抜本軽量化・修復するため。
2. 内部軌跡マイニング（14日・127会話）で顕在化した PowerShell 5.1 構文エラー（51件）・サブエージェント重複定義エラー・QA FAIL 根拠の180文字切り詰め盲点・休眠12スキルによる常時 Frontmatter 圧迫を決定論的に解消するため。

### Before / After
- **P1（コアルール軽量化・修復）**:
  - [`.agents/plugins/global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) の詳細モデル表・4択定型文・`swarm` 昇格手順を [`.agents/skills/coo-orchestrator/references/model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md) へ分離し廃止 `Argon` 注記を削除。
  - [`.agents/rules/global-policy.md`](.agents/rules/global-policy.md) へ `trigger: always_on` を付与し重複を削除。[`07_QA_Dept/scripts/verify_org.py`](07_QA_Dept/scripts/verify_org.py) へ `trigger:` および `.agents/agents/*.md` 検証を追加（ルール合算 `39,116 B` → `33,256 B`、`-5,860 B` 純減・警告0）。
- **P2（PS5.1 `PreToolUse` 事前遮断 ＆ 回帰テスト）**:
  - [`.agents/plugins/global-master-rules/hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) へ `run_command` 監視（裸 `&&`/`||`・コード/文書リダイレクト遮断）を追加し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を18テスト全 PASS へ拡充。
- **P3（宣言的サブエージェント移行）**:
  - `.agents/agents/` に `qa-verifier.md`（書込ツール除外・静的読取専用）・`research-dept.md`・`creative-dept.md`・`delivery-dept.md` を新設し、[`.agents/skills/coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) の動的定義表を削除。
- **P4（軌跡マイナー高度化 ＆ 画像プリフライト）**:
  - [`05_System_Evolution_Dept/scripts/mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py) へ `NG指摘` 優先本文抽出（400文字）と5細分類バケットを追加。`photoshop` / `blender` スキルへ高解像度画像読込前リサイズ確認を追記。
- **P5（休眠スキル整理・`06_Legal_Dept` 分離・全PC同期対応）**:
  - Obsidian/ノート系5スキルを単一 [`.agents/skills/obsidian/SKILL.md`](.agents/skills/obsidian/SKILL.md)＋`references/` へ統合、休眠6スキル Frontmatter 1行圧縮（Frontmatter `9,409 B` → `7,121 B`、`-2,288 B`）、[`06_Legal_Dept/AGENTS.md`](06_Legal_Dept/AGENTS.md) テンプレートを `legal-dept/references/review-template.md` へ分離。
  - [`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) へ旧5スキル自動削除＋`.agents/agents/*.md` 同期を追加。
- **T0（状態更新・監査ログ）**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)（`v2.37.0` / CLI `1.5.22` / 20モデル）、[`evolution_20261203_v43.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261203_v43.md)。

---

## 2026-12-01 (v42): JIN 自己改善システム v2.0（Meta-Harness）構築 — 4軸センサー・軌跡マイニング・Zero-Net-Bloat監査・並列調査ワークフロー・定期Automation統合

### 変更理由
1. AGY公式最新仕様（`llms.txt`・`changelog.md`・内蔵スキル）の取り込みと、競合エージェント（Claude Code / Cursor / OpenAI Codex）の優良ハーネス設計のAGYネイティブ翻訳、および自身の実行ログ（`transcript.jsonl`）からの失敗パターン抽出を人手頼みでなく決定論的に継続実行するため。
2. 常時有効ルールの合算トークン予算（`defaultRulesBudget = 20,000 tokens`）超過によるサイレント降格を防ぐ **Zero-Net-Bloat（純増ゼロ・減算優先）ガバナンス** と、無人定期実行（読取・提案専用）／有人承認適用の安全分離を確立するため。

### Before / After
- **4軸センサー ＆ 状態管理新設**:
  - [`05_System_Evolution_Dept/scripts/check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) ＋ [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json): 公式 `llms.txt`（145 URL）・5製品 Changelog・内蔵16スキル・27モデルの差分および自前コード代替候補を自動検出。
  - [`05_System_Evolution_Dept/scripts/mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py): 直近 `transcript.jsonl`（95会話/10,544ステップ）から失敗ホットスポット（PS1非ASCII 40件等）・`qa-verifier` 実績・死蔵スキル・モデル別キャッシュ率を定量集計（秘密情報マスク付き）。
  - [`05_System_Evolution_Dept/state/rejected_proposals.json`](05_System_Evolution_Dept/state/rejected_proposals.json): 不採用案の再提案ループ防止ストア。
- **ガードレール事前遮断 ＆ 回帰テスト自動化**:
  - [`.agents/plugins/global-master-rules/scripts/org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js): `.agents/` 配下 `.ps1` への非ASCII書き込みを `PreToolUse` で事前 `deny` し、`edit_file` 時の 24KB 超過検知も追加。
  - [`05_System_Evolution_Dept/scripts/eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)（9ケース単体テスト PASS）を [`07_QA_Dept/scripts/verify_org.py`](07_QA_Dept/scripts/verify_org.py) v2（合算トークン・Frontmatter容量監視追加）へ統合。
  - [`.agents/skills/pc-env-sync/references/windows-noninteractive-install.md`](.agents/skills/pc-env-sync/references/windows-noninteractive-install.md): Windows UAC ハング回避定石をオンデマンド参照化。
- **並列調査ワークフロー ＆ 定期 Automation**:
  - [`05_System_Evolution_Dept/workflows/deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)、[`.agents/skills/system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)、[`05_System_Evolution_Dept/AGENTS.md`](05_System_Evolution_Dept/AGENTS.md) を v2 へ刷新（常時ルール合算 `38,364 B` → `38,310 B`、`-54 B` 純減達成）。
  - 定期バックグラウンド Automation **`JIN Self-Evolution Radar`**（毎月1日・15日 09:00 `Asia/Tokyo`、読取・レポート生成専用）を構成。
- **監査ログ**: [`05_System_Evolution_Dept/evolution_logs/evolution_20261201_v42.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261201_v42.md)

---

> 過去の変更履歴アーカイブ:
> - 2026年11月後半（v32〜v41）: [05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md)
> - 2026年11月前半（v01〜v31）: [05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v01-v31.md](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v01-v31.md)

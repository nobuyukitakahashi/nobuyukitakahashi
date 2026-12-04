# AI変更履歴 (AICHANGELOG)

## 2026-12-04 (v46): 公式 Google Workspace CLI（`gwscli`）導入・`pc-env-sync` 自動同期化・議事録後段（Calendar＋Google ToDo）一気通貫連携

### 変更理由
1. 2027年2月施行の *Google Workspace AI Tools Addendum* へ先行準拠し、Antigravity 上で HITL 承認が正常機能する公式 `gwscli`（Google カレンダー・Google ToDo［Tasks］・Drive 等9サービス対応）を Windows/macOS 全端末で標準利用可能にするため。
2. 議事録（`audio-meeting-minutes`）出力直後に、抽出された「次回会議日程」の Google カレンダー登録と「決定アクションアイテム」の Google ToDo 一括追加（Google Docs 議事録URLリンク付）をワンストップで実行できるようにするため。

### Before / After
- **公式 `gwscli` 実機導入・ETag 自動更新・全PC同期化**: `$HOME\.local\bin\gwscli.exe`（`v1.0.6`）を導入し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)（純ASCII）・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)（LF改行）・[`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md) へ自動導入・上流 `ETag` 比較による自動アップデート・User PATH 登録・認証状態チェックを組み込み。`.gwscli/` 等を [`.gitignore`](.gitignore) へ追加。
- **`gwscli` スキル・一括登録補助CLI新設 ＆ 議事録後段連携**: [`.agents/skills/gwscli/SKILL.md`](.agents/skills/gwscli/SKILL.md) および [`sync_workspace_items.py`](.agents/skills/gwscli/scripts/sync_workspace_items.py)（`.gdoc.json` Google Docs URL 自動付与・既存 ToDo 二重登録スキップ・カレンダー時間帯ダブルブッキング事前検知・ToDo 一括追加）を新設し、[`audio-meeting-minutes/SKILL.md`](.agents/skills/audio-meeting-minutes/SKILL.md) §5 へ統合。
- **Google Workspace 公式エコシステム常時レーダー化**: [`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md) を拡張し、`gwscli` 新バージョン/新サービス・公式 `*mcp.googleapis.com` エンドポイント追加・Antigravity 公式 Workspace プラグイン群の差分を常時監視・積極提案する体制へ強化。

---

## 2026-12-04 (v45): `/system-evolution` Deep監査・全5提案適用 — `org_guard.js` 頻発エラー事前遮断・AGY `v2.38.0`/`1.5.24` 追随・`verify_deliverables.py` 新設・常駐 `-3,893 B` 純減

### 変更理由
1. Antigravity App `v2.38.0`・IDE Extensions `v1.14.0`・ローカル `agy` CLI `1.5.24` への更新差分追随、および直近14日（73会話/6,952ステップ）の失敗上位（`.gdoc` 直読・Windows裸 `rg`・無制限再帰走査・QA差し戻し）を自然言語ルール純増ゼロで決定論的に防止するため。
2. 部門 `AGENTS.md` 定型書式の `references/` 分離・13スキル Frontmatter 圧縮・`AICHANGELOG.md` 月次アーカイブにより常時コンテキストを一段と軽量化するため。

### Before / After
- **P1（`PreToolUse` ガード拡張 ＆ 監査 `--out` 標準化）**: [`.agents/plugins/global-master-rules/hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) へ `.gdoc`/`.gsheet`/`.gslides` 直読 `deny`・Windows裸 `rg` `deny`・ルート直下 `-Depth` なし `Get-ChildItem -Recurse` `deny` を追加。[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) へ `--out <path>` を追加し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **30ケース全 PASS** へ拡充。
- **P2（AGY 公式仕様追随 ＆ `agy plugin validate` 統合）**: [`plugin.json`](.agents/plugins/global-master-rules/plugin.json) へ `"version": "1.1.0"` を追加し [`verify_org.py`](07_QA_Dept/scripts/verify_org.py) §5.5 へ公式 `agy plugin validate` を統合（警告0 PASS）。[`remote-agents/SKILL.md`](.agents/skills/remote-agents/SKILL.md) §4 の解消済み旧制限を撤去し、[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md) へ `Same conversation each run` を反映。
- **P3（QA 事前検証スクリプト新設）**: 読取専用 [`07_QA_Dept/scripts/verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)（実ファイル数/容量/SHA256・`#anchor`/相対リンク実在・表記ゆれ検査）を新設し、[`qa-verifier.md`](.agents/agents/qa-verifier.md)・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) へ統合。
- **P4（部門ルール分離 ＆ スキル Frontmatter 圧縮）**: `01_Research` / `03_Marketing` / `04_Delivery` の `AGENTS.md` 定型書式を [`department-templates.md`](.agents/skills/coo-orchestrator/references/department-templates.md) へ分離し、13スキルの Frontmatter を1行圧縮（常時ルール `33,256 B` ➔ **`31,436 B`［`-1,820 B` / `8,549 tokens`］**、Frontmatter `7,194 B` ➔ **`5,121 B`［`-2,073 B`］**、計 **`-3,893 B` 純減**、単体閾値 `400 B` 引き締め済）。
- **P5（Tier 0 状態更新 ＆ 月次アーカイブ）**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新、2026-11（v32〜v41）を [`AICHANGELOG_2026-11_v32-v41.md`](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md) へ移管、監査ログ [`evolution_20261204_v45.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261204_v45.md) 記録。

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

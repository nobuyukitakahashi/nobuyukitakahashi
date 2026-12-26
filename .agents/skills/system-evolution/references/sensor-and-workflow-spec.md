# 4軸決定論的センサー ＆ Deep 監査ワークフロー仕様

## 1. Step 1 センサーコマンド一覧（PSリダイレクト禁止・`--out` 使用）
```powershell
python 05_System_Evolution_Dept/scripts/check_upstream_radar.py --strict --compact [--models-json <file_or_json>] [--update-state] [--out <path>]
python .agents/scripts/ai_capability_radar.py scan [--save-snapshot] [--out <path>]
python .agents/scripts/design_radar.py crawl-jp --limit-per-source 3 --strict [--out <path>]
python 05_System_Evolution_Dept/scripts/mine_trajectories.py --days 14 --dormant-days 30 [--emit-eval-candidates <path>] [--out <path>]
python 07_QA_Dept/scripts/verify_org.py --json [--out <path>]
python 07_QA_Dept/scripts/verify_all_projects.py --json
```
- **監視対象（Upstream Radar & 5領域32外部フィード決定論監視・省トークン ETag/304 キャッシュ対応）**:
  - `https://antigravity.google/llms.txt` ＆ `https://antigravity.google/docs/changelog.md`
  - **`https://blog.google/` 厳選6特化RSS ＋ `https://deepmind.google/blog/rss.xml` 公式RSS（計7フィード）**（二重ノイズフィルタ × `matched_skills` 直結マッピング）
  - `https://developers.googleblog.com/rss/`・`gwscli` ETag/`*mcp.googleapis.com`・Gemini API `v1beta/models`・PyPI `google-genai`・ローカル `agy` / 内蔵スキル / `swarm` モデル差分
  - **外部5大ピラー（計32 RSS/Atom/Changelog・REST API レート制限消費ゼロ・`--compact` で差分 `<2KB` 圧縮）**:
    1. **`harness`（競合ハーネス・プロトコル・制御理論）**: xAI `grok-build`・OpenAI `codex`・Anthropic `claude-code` CHANGELOG・`agentclientprotocol`（ACP）・`OpenHands`・HumanLayer `12-factor-agents`・LangChain `deepagents`・Martin Fowler・Simon Willison・Addy Osmani
    2. **`accuracy_eval`（正確さ・検証・Eval工学）**: `terminal-bench`（`tbench.ai`）・`tau-bench`・UK AISI `inspect_ai`・`promptfoo`・Hamel Husain（`hamel.dev`）・Eugene Yan（`eugeneyan.com`）
    3. **`design_craft`（Design Engineering・モーション・Anti-Slop）**: `vercel-labs/agent-skills`（Web Interface Guidelines）・`emilkowalski/skills`（※外部 `skills.sh` 等の `npx` 直導入はサプライチェーン攻撃防止のため厳禁。監査済ルールのみ `design_radar.py audit-craft` へ決定論コード化する）
    4. **`blender_nodes`（Blender 5.x・ノード手続き開発）**: `code.blender.org`・`blender.org`・Brady Johnston `nodebpy` / `MolecularNodes`・`NodeToPython`（学んだパターンは `inspect_node_trees.py` と `procedural-nodes-5x.md` へ還流）
    5. **`creative_craft`（デザイン/WebGL・アニメ・ゲームVFX/シェーダー・3DCG表現力）**: Codrops・Maxime Heckel・Sakugablog・Stash Media・Simon Schreibt（Game Art Tricks）・RealTimeVFX・CG Channel・BlenderNation（`CREATIVE_CRAFT_SIGNAL_RE`＋`CREATIVE_CRAFT_NOISE_RE` で雑談/求人/販促を自動除外し、制作転用可能な表現テクのみ抽出）
- **却下台帳照会**: `05_System_Evolution_Dept/state/rejected_proposals.json` を確認し、`revisit_when` 未達の却下案は再提案しない。

## 2. Step 2 Deep 監査ワークフロー（`deep_evolution_audit.py` v2.1・省トークン差分ゲート付き）
`run_workflow(ScriptPath=".../05_System_Evolution_Dept/workflows/deep_evolution_audit.py", Args={"sensor_summary": <compact_delta>, "rejected_proposals": [...], "skip_if_no_delta": True})` で以下を実行する（外部・内部とも新規差分ゼロかつ `skip_if_no_delta=True` 時は4並列Web検索を自動スキップしトークン消費ゼロで終了）：
1. **Axis 1**: AGY公式・`deepmind.google` / `blog.google` / Developers Blog / Workspace公式エコシステムの新機能採用と Native Supersession。
2. **Axis 2**: 競合ハーネス実装＆プロトコル比較（Claude Code・**xAI Grok Build ＆ ACP**・OpenAI Codex・Cursor・**Devin / Factory.ai / Amp / OpenHands**・**Martin Fowler Guides & Sensors / 12-Factor Agents**）。
3. **Axis 3**: 専門4領域の決定論ハーネス＆表現知見化（①**正確性Eval**：Hamel / Eugene / Terminal-Bench / Inspect AI / Promptfoo、②**Design Engineering ＆ 0トークン Anti-Slop 監査**：Vercel / Rauno / Emil Kowalski / Impeccable → `design_radar.py audit-craft`、③**Blender 5.x プロシージャルノード開発**：`code.blender.org` / `nodebpy` / `NodeToPython` → `inspect_node_trees.py`、④**表現力4領域（`creative_craft`）**：デザイン/WebGL・アニメ作画/モーション・ゲームVFX/シェーダー・3DCGルックデブの制作転用テク抽出）。
4. **Axis 4**: JIN 内部軌跡マイニング・トークン浪費パターン根絶・休眠/肥大資産の減算分析。
- **Synthesizer**: 常時有効ルール合算 `<= 38,500 B`（`12,000 tokens` 目安）の **Zero-Net-Bloat 原則** で最大5件に厳選する。

## 3. Unattended Radar モード仕様
`/automation` 定期バックグラウンド起動時（App `v2.38.0+` は `Same conversation each run` 推奨）は完全読み取り専用とし、コード・ルール編集や `git push` を一切行わず `05_System_Evolution_Dept/evolution_logs/radar_[YYYYMMDD].md` のみ出力して終了する。

## 4. 進化ログ標準フォーマット（`05_System_Evolution_Dept/evolution_logs/`）
```markdown
# 組織自律進化・監査レポート（[YYYYMMDD]）
- **監査対象**: 4軸センサー（AGY公式・競合・内部軌跡・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: 改善実施]` / `[PROPOSED: 承認待ち]` / `[OPTIMAL: 変更なし]`
### 1. 外部差分 ＆ 内部軌跡マイニング結果
### 2. 機械監査（`verify_org.py` / `eval_harness.py`）・コンテキスト予算結果
### 3. 改善アクション / 減算候補（Tier分類・変更ファイル・トークン増減）
```

## 5. WikiSkill 不変失敗記憶 ＆ Revertible 昇格ゲート（Optimization Amnesia 防止）
1. **失敗根拠・却下理由の不変追記**: オーナー却下案または実測で効果が出ずロールバックした施策は、記憶喪失による再提案ループ（Optimization Amnesia）を防ぐため、必ず `05_System_Evolution_Dept/state/rejected_proposals.json` へ `id`・`rejected_at`・具体的な失敗/却下根拠（`reason`）・定量的な再検討解禁条件（`revisit_when`）を不変追記する。
2. **Gated / Revertible 昇格条件**: すべてのハーネス・スクリプト・スキル改訂は `eval_harness.py`・`test_verifiers.py`・`verify_org.py --strict-ratchet`（`active_total_skills_frontmatter_bytes` 単調減少ラチェット含む）の完全グリーン通過を昇格の絶対条件とし、1項目でも回帰した場合は即座に Revert または修正再検証を行う。
3. **ワーカー省クォータ基準**: `deep_evolution_audit.py` の4並列リサーチワーカーは軽量・高速Tier（`model="flash"` / AGY `Gemini Helium` 系）を第一選択とし、最終メタ評価（`Meta-Harness Synthesizer`）のみ上位統合モデル（`model="inherit"`）を使用する。

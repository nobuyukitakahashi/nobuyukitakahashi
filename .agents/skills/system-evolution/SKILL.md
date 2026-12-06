---
name: system-evolution
description: 05_System_Evolution_Dept（Meta-Harness）による4軸監査・ベンチマーク・Zero-Net-Bloat自己進化（/system-evolution）。
---

# 基盤・組織進化部門 v2（Meta-Harness）スキル (`/system-evolution`)

[`05_System_Evolution_Dept/AGENTS.md`](../../../05_System_Evolution_Dept/AGENTS.md) と [`.agents/rules/global-policy.md`](../../rules/global-policy.md) に準拠し、**外部知能（AGY公式＋競合LLM）× 内部実績（`transcript.jsonl` マイニング）× 減算ガバナンス（Zero-Net-Bloat）** で JIN を自己改善する。

## 1. 実行モード判定
- **Quick モード**（単発の健全性確認・軽微同期時）：Step 1 の機械センサー＋`swarm(action="models", all=true)` のみ実行。
- **Deep モード**（既定の `/system-evolution` 定期監査・自己改善相談時）：Step 1 ➔ Step 2（`run_workflow` 4並列ベンチマーク）➔ Step 3（3段階リスク別提案・承認適用）を実行。
- **Unattended Radar モード**（`/automation` 定期バックグラウンド起動時・App `v2.38.0+` は `Same conversation each run` 推奨）：**完全読み取り＋レポート出力専用**。コード・ルール変更や `git push` は一切行わず、`05_System_Evolution_Dept/evolution_logs/radar_[YYYYMMDD].md` のみ生成して終了する。

## 2. 標準実行手順

### Step 1: 4軸決定論的センサーの一括実行
1. 以下の3スクリプトと全プロジェクト監査を実行し、実測 JSON を取得する（ファイル保存時はPSリダイレクト `>` ではなく `--out <path>` を使用）：
   ```powershell
   python 05_System_Evolution_Dept/scripts/check_upstream_radar.py
   python 05_System_Evolution_Dept/scripts/mine_trajectories.py --days 14 --dormant-days 30 [--emit-eval-candidates <path>]
   python 07_QA_Dept/scripts/verify_org.py --json
   python 07_QA_Dept/scripts/verify_all_projects.py
   ```
2. 手動セッション時は `swarm(action="models", all=true)` を照会し、モデル差分があれば `check_upstream_radar.py --models-json "<json>"` で確認する。
3. [`05_System_Evolution_Dept/state/rejected_proposals.json`](../../../05_System_Evolution_Dept/state/rejected_proposals.json) を読み込み、却下済みテーマを確認する。

### Step 2: 並列ベンチマーク ＆ メタ評価（Deep モード）
1. 内蔵 `run-workflow` スキルの仕様に従い、ワークフロー [`05_System_Evolution_Dept/workflows/deep_evolution_audit.py`](../../../05_System_Evolution_Dept/workflows/deep_evolution_audit.py) を `run_workflow` ツールで実行する（`Args` に `sensor_summary` と `rejected_proposals` を渡す）。
2. 4並列リサーチャー（`model="flash"`）が **①AGY公式＆Google Workspace公式エコシステム（`gwscli`・`*mcp.googleapis.com`・公式プラグイン群）の新機能＆自前代替機会、②Claude Code 最新ハーネス手法、③Cursor / Codex CLI 最新手法、④内部エラー・死蔵スキル分析** を同時調査し、統合評価器が **Zero-Net-Bloat 原則**（常時有効ルール合算 `<= 38,500 B` / `12,000 tokens` 目安）に基づき最大5件の高実用性改善案へ絞り込む。

### Step 3: 3段階リスクゲート ＆ 検証・同期
| Tier | 対象範囲 | 適用ルール |
| :--- | :--- | :--- |
| **Tier 0** | `upstream_state.json` 更新（`--update-state`）、リンク切れ修正、`AICHANGELOG.md` 月次アーカイブ | 有人セッション時は即時適用可 |
| **Tier 1** | 個別 `SKILL.md` / `references/` 改善、監査・回帰テスト追加、非破壊 Hook 改善 | 変更案を提示し承認後に適用（明示指示済みなら適用） |
| **Tier 2** | `global-master-rules`・ルート `AGENTS.md`・`07_QA_Dept`・課金上限・スキル統廃合 | **必ず Before/After とトークン増減を提示し、オーナー明示承認後にのみ適用**（却下時は `rejected_proposals.json` へ記録） |

- 複数ファイル改修時は必ず独立 `qa-verifier`（`EnableWriteTools: false`）と `verify_org.py`（内部で `eval_harness.py` 自動実行）を通過させ、`global-master-rules` §4 に従い `sync_pc_env` ➔ `finish_sync`（Git Push）➔ `evolution_logs/`・`AICHANGELOG.md` 記録まで完結させる（古い会話整理は `agy conversations` を活用）。

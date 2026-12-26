---
name: system-evolution
description: 05_System_Evolution_Deptによる4軸監査・ベンチマーク・Zero-Net-Bloat自己進化。
---

# 基盤・組織進化部門 v2（Meta-Harness）スキル (`/system-evolution`)

[`05_System_Evolution_Dept/AGENTS.md`](../../../05_System_Evolution_Dept/AGENTS.md) 準拠で、**外部公式レーダー × 内部軌跡マイニング × Zero-Net-Bloat（減算ガバナンス）** により JIN を自己改善する。センサーコマンド引数・ワークフロー詳細・Unattended Radar 仕様は [`references/sensor-and-workflow-spec.md`](references/sensor-and-workflow-spec.md) を参照。

## 1. 実行モード
- **Quick**: Step 1 センサー＋`swarm(action="models", all=true)` のみ。
- **Deep（既定）**: Step 1 ➔ Step 2（4並列 `deep_evolution_audit.py`）➔ Step 3（Tier別承認・検証・全PC同期）。
- **Unattended Radar**（`/automation` 定期起動）: 完全読取専用。コード変更・`git push` 禁止、`evolution_logs/radar_[YYYYMMDD].md` 出力のみ。

## 2. 標準手順（Deep モード）
1. **Step 1（4軸決定論的センサー・省トークン差分抽出）**: `check_upstream_radar.py --strict --compact`（AGY/Google公式7フィード＋外部5領域32フィード［競合ハーネス/xAI Grok/ACP・正確性Eval・Design Engineering・Blender 5.xノード・デザイン/アニメ/ゲーム/3DCG表現力］のETag/304省通信・`<2KB` 差分抽出）、`ai_capability_radar.py scan`、`mine_trajectories.py`、`verify_org.py --json`、`verify_all_projects.py --json` を `--out` 付きで実行し、`rejected_proposals.json` を確認する。
2. **Step 2（4並列ベンチマーク ＆ 統合）**: `run_workflow` で `05_System_Evolution_Dept/workflows/deep_evolution_audit.py` を実行し、常時有効ルール合算 `<= 38,500 B`（`12,000 tokens` 目安）の Zero-Net-Bloat 原則で最大5件へ絞り込む。
3. **Step 3（3段階リスクゲート ＆ 検証・同期）**:
   - **Tier 0**（`upstream_state.json` 更新・リンク修正・月次アーカイブ）：有人時は即時適用可。
   - **Tier 1**（個別スキル/`references/`・監査スクリプト・非破壊Hook）：提案提示し承認後に適用。
   - **Tier 2**（コア `AGENTS.md`・`07_QA_Dept`・課金上限・スキル統廃合）：**Before/After とトークン増減を明示し、オーナー明示承認後のみ適用**（却下時は `rejected_proposals.json` 記録）。
   - 複数ファイル改修時は独立 `qa-verifier` と `verify_org.py`（`eval_harness.py` 内蔵）を通過させ、`sync_pc_env` ➔ `evolution_logs/`・`AICHANGELOG.md` 記録 ➔ `finish_sync`（Git Push）まで完結させる。

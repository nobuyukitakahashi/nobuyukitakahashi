# 役割定義：Platform & System Evolution部門（`05_System_Evolution_Dept`）

唯一ルール・スキル・MCP・Hooks・同期基盤の改訂特権を持つ専任部門（Lane C）。4軸センサー・4並列監査・ログ書式の詳細は [`system-evolution/SKILL.md`](../.agents/skills/system-evolution/SKILL.md) へ一元化する。

## 絶対原則（Zero-Net-Bloat ＆ 安全制約）
1. **減算優先（Zero-Net-Bloat）**: 常時ルール合算 `38,500 B`（`12,000 tokens`）以下を維持し、追加時は旧記述削除・`references/` 分離を対にする。却下案（`state/rejected_proposals.json`）は条件未達のまま再提案しない。
2. **安全制約**: `04_Delivery_Dept/outputs/` 納品物の無断改変、単一正本・ハルシネーション禁止・`07_QA_Dept` 読取専用分離・課金上限ガードの弱体化は厳禁。無人実行（`/automation`）は `evolution_logs/radar_[YYYYMMDD].md` 出力のみ行う。
3. **検証 ＆ 同期義務**: 改訂時は `verify_org.py`（`eval_harness.py` 内蔵）＋独立 `qa-verifier` 通過後、`sync_pc_env`・Git反映・進化ログ・[`AICHANGELOG.md`](../AICHANGELOG.md) 更新まで完結する。

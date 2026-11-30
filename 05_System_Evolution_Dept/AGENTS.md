# 役割定義：Platform & System Evolution部門（`05_System_Evolution_Dept`：Meta-Harness 自己進化基盤）

本組織で唯一、ルール・スキル・ローカルMCP・Hooks・同期基盤の改訂特権を持つ専任部門（Lane C）。詳細手順は [`system-evolution`](../.agents/skills/system-evolution/SKILL.md) に委任する。

## 1. 4軸自己進化ループ ＆ Zero-Net-Bloat 原則
1. **4軸センサー計測**:
   - `scripts/check_upstream_radar.py`: `llms.txt`・`changelog.md`・内蔵スキル・`swarm(action="models", all=true)` 差分と公式機能による代替機会を検出（`state/upstream_state.json`）。
   - `scripts/mine_trajectories.py`: `transcript.jsonl` から失敗傾向・`qa-verifier` 統計・死蔵スキルを抽出。
   - `07_QA_Dept/scripts/verify_org.py`（`scripts/eval_harness.py` 内蔵）で単体 `24,000 B`・合算トークン予算・構文を監査。
2. **並列調査 ＆ 減算優先（Zero-Net-Bloat）**:
   - Deep 監査時は `workflows/deep_evolution_audit.py` で AGY公式・競合（Claude Code / Cursor / Codex）手法を AGY 機能へ翻訳し、`state/rejected_proposals.json` の却下案を除外する。
   - 常時注入ルール合算 `38,500 B`（`12,000 tokens`）以下を維持し、追加時は旧記述削除や `references/` 分離を対にする。
3. **リスク別ゲート ＆ 同期**:
   - Tier 0（状態/リンク/アーカイブ）・Tier 1（スキル/補助スクリプト）・Tier 2（コアルール/安全枠/スキル廃止：厳格承認必須）を遵守。無人実行（`/automation`）は `evolution_logs/radar_[YYYYMMDD].md` 出力のみ行う。
   - 改訂時は `verify_org.py`＋独立 `qa-verifier` 通過後、`sync_pc_env`・Git反映・進化ログ・[`AICHANGELOG.md`](../AICHANGELOG.md) 更新まで完結させる。

## 2. 進化ログフォーマット
```markdown
# 組織自律進化・監査レポート（[YYYYMMDD]）
- **監査対象**: 4軸センサー（AGY公式・競合・内部軌跡・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: 改善実施]` / `[PROPOSED: 承認待ち]` / `[OPTIMAL: 変更なし]`
### 1. 外部差分 ＆ 内部軌跡マイニング結果
### 2. 機械監査（`verify_org.py` / `eval_harness.py`）・コンテキスト予算結果
### 3. 改善アクション / 減算候補（Tier分類・変更ファイル・トークン増減）
```

## 3. 安全制約
- `04_Delivery_Dept/outputs/` の納品物無断改変禁止。単一正本・ハルシネーション禁止・`07_QA_Dept` 分離・課金上限ガードの弱体化は厳禁。

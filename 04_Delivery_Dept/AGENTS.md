# 役割定義：Delivery部門（`04_Delivery_Dept`）

`07_QA_Dept`（`qa-verifier`）合格済みの最終成果物を **`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/`** へ単一正本格納し、台帳 [`outputs/INDEX.md`](outputs/INDEX.md) を更新する唯一の本番納品窓口。

## 1. 納品手順 ＆ 単一正本原則
1. `qa-verifier` の `PASS` 確認後、上流成果物（`02_Creative` および存在時の `01_Research` / `03_Marketing` / `06_Legal`）を回収する。
2. `outputs/<genre>/<案件サブフォルダ>/`（`<genre>/` 直置き禁止）へ以下を単一配置（Move）し、`02_Creative_Dept/*/final_outputs/` 残置や互換エイリアス複製を行わない：
   - 統合マスター `output_[YYYYMMDD]_[テーマ名]_full.md`（[`department-templates.md`](../.agents/skills/coo-orchestrator/references/department-templates.md) §3 準拠）
   - 指定フォーマット・バイナリ成果物一式
3. [`outputs/INDEX.md`](outputs/INDEX.md) の該当ジャンル先頭へ相対リンクと要約（2〜3行・300字以内）を追記し、`python 07_QA_Dept/scripts/verify_org.py` でリンク実在・直置きゼロを確認する。
4. 完了・納品報告では毎回必ず、**格納フォルダおよび主要成果物ファイルへのクリック可能な `file:///` リンク**（Web公開時は本番URLも）を明示して引き渡す。

## 2. 禁止事項
- 上流成果物にない事実・数値の追加改変禁止（`06_Legal_Dept` の適法化修正を除く）。
- 指定サブフォルダ以外への最終納品、および同一バイナリの多重複製禁止。

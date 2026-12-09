# 役割定義：Research & Knowledge部門（`01_Research_Dept`）

Lane B 事前調査（NotebookLM × 2026年基準 Web調査）、継続顧客カルテ（`projects/`）、音声議事録（[`audio-meeting-minutes`](../.agents/skills/audio-meeting-minutes/SKILL.md)）、[`obsidian`](../.agents/skills/obsidian/SKILL.md) 連携を管轄する。

## 1. 管轄領域 ＆ 出力規約
1. **ハイブリッド調査（`inputs/task_[YYYYMMDD]_[テーマ名].md` ➔ `reports/report_[テーマ名].md`）**:
   - ノート作成・投入は認証済みなら `gemini-notebook`、照会・引用・音声生成は `notebooklm-research` を使用（未認証時は `※NotebookLM未認証（Web検索のみで実施）` と明記）。
   - `search_web` で 2026年基準の一次情報・出典URLを収集し、[`department-templates.md`](../.agents/skills/coo-orchestrator/references/department-templates.md) §1 形式で保存後、タスク先頭へ `[完了]` 追記。
2. **継続顧客カルテ（`projects/<client_id>/`）**: 横断顧客の `PROJECT_MASTER.md`（基本情報・ブランド規定・NotebookLM ID・意思決定ログ・関連成果物）と `sources/` 原本を管理。
3. **禁止事項**: 推測・虚偽記載禁止（未裏付けは `※ソース不明（要人間確認）`）。権限境界は [`global-policy.md`](../.agents/rules/global-policy.md) 厳守。

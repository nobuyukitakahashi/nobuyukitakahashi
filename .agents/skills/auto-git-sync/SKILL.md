---
name: auto-git-sync
description: 着手前git pull・完了後commit/push・作業終了時のfinish_sync自動同期ワークフロー。
---

# Auto Git Sync Workflow

複数端末で並行・交代運用する際の自律 Git/GitHub 同期プロトコル。Google Drive 4防御運用・OS差異対策・`Stop` 自動認証バックアップの詳細は [`fleet-and-governance.md`](../pc-env-sync/references/fleet-and-governance.md) §2 を参照。

## 1. 着手前チェック（Pre-Execution）
1. **Google Drive 健全性確認**: 同時間帯は1台のみ稼働（別端末起動時は `agy remote-control` 併用）。`.git/index.lock` 残留・`.git/objects/?? (1)` 競合・`bad object HEAD`・`index file corrupt`・全ファイル `D `/`??` 異常時は**コミットせず** `node .agents/skills/pc-env-sync/scripts/env_doctor.js heal-git` で修復する（ワークツリー実ファイル無影響）。
2. **状態確認 ＆ 最新取り込み**:
   ```bash
   git status -s
   git pull origin main
   ```
   - Google Drive 仮想FSの一時遅延時は1〜2秒待って再試行。コンフリクト時は差分分析後にユーザー確認の上で解決。

## 2. 作業完了時同期（Post-Execution）
コード・スクリプト・文書変更完了時は回答前に以下を実行し、コミット内容を報告する：
1. `git status -s` で未追跡・一時ファイル（`temp_*`, `test.*` 等）を削除または `.gitignore` 除外。
2. `git add <対象>` ➔ `git commit -m "<feat/fix/chore/docs>: 変更内容"` ➔ `git push origin main`。

## 3. 「作業終了」「業務終了」一言連携（ゼロ探索・1コマンド即実行）
「**作業終了**」「**業務終了**」「**終了同期して**」「**今日はいったん終了**」「**終了して**」等の指示時は、事前探索（`read_file` / `git status` / `Test-Path` / サイズ確認等）やモデル切替確認を**一切省略**し、Git健全性確認・自動修復・自動コミット・GitHub push・認証バックアップを内蔵する以下1コマンドを即実行して結果を報告する（アプリは自動終了しない・デスクトップの「Antigravity (Finish Sync)」からも手動実行可）：
- **Windows**: `powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\pc-env-sync\scripts\finish_sync.ps1"`
- **macOS**: `bash "$HOME/.gemini/config/skills/pc-env-sync/scripts/finish_sync.sh"`

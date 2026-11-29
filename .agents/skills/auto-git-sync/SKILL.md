---
name: auto-git-sync
description: >-
  作業前の git pull origin main と完了後の自動 commit / git push origin main によるマルチデバイスGit同期ワークフロー。
---

# Auto Git Sync Workflow

複数端末でプロジェクトを並行・交代で開発・運用する際の、完全自動Git/GitHub同期プロトコルです。

---

## ワークフロー規則（自律実行原則）

ユーザーから「git pushして」「git pullして」と言われなくても、**自律的に常時実行**します。

### フェーズ 1: 着手前チェック（Pre-Execution Check & Pull）
1. **配置・ロック確認**:
   - リポジトリはクラウド同期外のローカル（Win: `C:\dev\nobuyukitakahashi` / Mac: `~/dev/nobuyukitakahashi`）で操作する。
   - `.git/index.lock` が残留していないか確認し、異常があれば絶対にコミットせず原因確認する。
2. **ステータス確認**:
   ```bash
   git status -sb
   ```
3. **最新変更の安全取り込み（複数PC近接稼働対応）**:
   ```bash
   git pull --rebase --autostash origin main
   ```
   - 他の端末での更新がある場合は未コミット作業を自動退避しつつ最新へリベースされる。
   - コンフリクトが発生した場合は `git rebase --abort` で安全に中断し、差分を分析してユーザーに報告した上で解決する。

### フェーズ 2: 作業完了時自動コミット＆プッシュ（Post-Execution Commit & Push）
タスクのコード変更、スクリプト作成、ドキュメント更新が完了したら、回答を出力する前に以下を必ず実行します：

1. **未コミット・未追跡ファイルの確認**:
   ```bash
   git status -s
   ```
2. **一時ファイルの整理**:
   作業用の一時ファイル（`temp_*`, `test.*` 等）が残っている場合は削除、または `.gitignore` で除外。
3. **ステージング＆コミット**:
   ```bash
   git add <対象ファイル>
   git commit -m "<タスク内容に応じたプレフィックス付きメッセージ (feat/fix/chore/docs): 変更内容>"
   ```
4. **プッシュ直前の再同期＆GitHubプッシュ（＋大容量メディア自動同期）**:
   ```bash
   git pull --rebase --autostash origin main && git push origin main
   ```
   - 複数端末が同時並行で `main` に書き込んで競合した場合は、強制上書き（`--force`）を絶対にせず、退避ブランチ `wip/<hostname>-<YYYYMMDD-HHMM>` へ push して安全に保全・報告する。
   - 今回 `.gitignore` 対象の大容量バイナリ（`.mp4`, `.blend`, `.psd`, `.aep`, `.prproj`, `.moho`, `.pts` 等）を新規作成・更新した場合は、あわせて以下を実行して Google Drive `_media_sync` へ即時反映する：
     ```bash
     node .agents/skills/pc-env-sync/scripts/sync_media.js sync
     ```
5. **完了報告**:
   最終応答にてコミットメッセージとGitHub同期が完了したことをユーザーに明記する。

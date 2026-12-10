---
name: auto-git-sync
description: 着手前git pull・完了後commit/push・作業終了時のfinish_sync自動同期ワークフロー。
---

# Auto Git Sync Workflow

複数端末でプロジェクトを並行・交代で開発・運用する際の、完全自動Git/GitHub同期プロトコルです。

---

## ワークフロー規則（自律実行原則）

ユーザーから「git pushして」「git pullして」と言われなくても、**自律的に常時実行**します。

### フェーズ 1: 着手前チェック（Pre-Execution Check & Pull）
1. **Google Drive 上リポジトリの安全確認（1台限定・4防御ルール）**:
   - **同時間帯は 1 台のみ稼働**とし、開始前に Google Drive の同期完了を確認する（別端末起動中は `agy remote-control` を優先併用）。
   - `.git/index.lock` 残留、`.git/objects/?? (1)` 競合、`bad object HEAD`、`index file corrupt`、または全ファイル `D `/`??` 異常を検知した場合は**絶対にコミットせず**、Win/Mac共通の自動修復を実行する（ワークツリー実ファイル無影響）：
     - `node .agents/skills/pc-env-sync/scripts/env_doctor.js heal-git`（`index.lock` 残留時はプロセス終了後に削除してから実行）
2. **軽量ステータス確認（Google Drive 同期遅延時は短時間再試行）**:
   ```bash
   git status -s
   ```
   - Google Drive 仮想FSの一時タイムアウト時は即異常扱いせず、1〜2秒待って再実行して判別する。
3. **最新変更の自動取り込み**:
   ```bash
   git pull origin main
   ```
   - 他の端末での更新がある場合は自動マージされ、常に最新のコードベース上で作業を開始します。
   - コンフリクトが発生した場合は即座に差分を分析し、ユーザーに状況を報告した上で安全に解決します。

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
4. **GitHubへのプッシュ**:
   ```bash
   git push origin main
   ```
5. **完了報告**:
   最終応答にてコミットメッセージとGitHub同期が完了したことをユーザーに明記する。

### フェーズ 3: 「作業終了」「業務終了」一言連携（終了同期スクリプト実行）
ユーザーから「**作業終了**」「**業務終了**」「**終了同期して**」「**今日はいったん終了**」「**終了して**」等と指示された場合、以下を実行して Git 健全性確認 → 未コミット自動コミット → GitHub push → 認証トークン押し上げを一括実行し、同期完了メッセージをそのまま報告する：
- **ゼロ探索・1コマンド即実行（トークン節約徹底）**：`finish_sync.ps1` / `finish_sync.sh` 自体に `index.lock` 検知・`env_doctor.js heal-git`・Index異常検知・シークレット検査がすべて内蔵されているため、実行前のスクリプト `read_file`、`git status`、`Test-Path`、ファイルサイズ確認等の事前調査は**一切省略**し、以下の1コマンドを**即実行**する（終了同期のみの単発指示時はモデル切替確認も挟まない）。
- Windows：`powershell -NoProfile -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\pc-env-sync\scripts\finish_sync.ps1"`
- macOS：`bash "$HOME/.gemini/config/skills/pc-env-sync/scripts/finish_sync.sh"`
- デスクトップの **「Antigravity (Finish Sync)」** ショートカットからも同一処理を手動実行可能（同期完了バナーを表示し、アプリは自動終了しない）。

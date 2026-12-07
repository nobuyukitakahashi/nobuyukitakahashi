---
name: gwscli
description: 公式Google Workspace CLI（gwscli）によるCalendar予定登録・Tasks（ToDo）一括管理・Workspace横断操作スキル（/gwscli）。
---

# 公式 Google Workspace CLI スキル (`/gwscli`)

2027年2月施行の *Google Workspace AI Tools Addendum*（従来 REST API 直接アクセス制限・`*mcp.googleapis.com` 移行、派生データの30日超保持禁止・モデル学習利用禁止）に完全準拠した Google 公式 CLI（`$HOME/.local/bin/gwscli` / Windows: `gwscli.exe`）により、Calendar・Tasks（ToDo）・Drive・Gmail・Slides 等を統一操作する。主要コマンド例と初回 OAuth 手順は [`references/gwscli-commands-and-setup.md`](references/gwscli-commands-and-setup.md) を参照。

---

## 1. 公式プラグインとの棲み分け原則（常駐スリム化対応）

| 用途 | 標準ツール | 運用理由 |
| :--- | :--- | :--- |
| **Calendar 予定・Tasks（ToDo）・Drive・Gmail・Slides** | **`gwscli`**（一本化） | 1回のサインインで9サービスを横断利用でき、`<skills>` 予算圧迫と2027-02 REST制限を同時解消 |
| **Google Docs 精密組版（議事録 A4 出力等）** | **`gdocs` 公式プラグイン** | `export_gdoc.py`（`gdocs mutate batch`）の和文タイポグラフィ・表制御で稼働中 |
| **Google Sheets 構造化読み書き・書式設定** | **`gsheets` 公式プラグイン** | 書式・セル操作で稼働中（横断自動化時は `gwscli sheets` も利用可） |

---

## 2. 事前ヘルスチェック ＆ Headless / HITL 安全規約（厳守）

1. **認証・アカウントの事前確認（エラー未然防止）**：
   - `gwscli` 実行前に必ず `gwscli auth status`（または `sync_workspace_items.py --preflight-only`）を確認する。
   - `gdocs` / `gsheets` 等のプラグイン CLI を呼ぶ前は `list_plugin_accounts` ツールでサインイン状態を確認する。
2. **`auth setup` / `auth login` の自動実行禁止（デッドロック防止）**：
   対話・ブラウザ同意が必須のためスクリプトやバックグラウンドで絶対実行しない。未認証時は即中断し [`references/gwscli-commands-and-setup.md`](references/gwscli-commands-and-setup.md) §3 の人間用手順を案内する。
3. **動的スキーマ事前確認 ＆ 必須フラグ制約（フラグ推測禁止）**：
   - 未確認アクション実行時はフラグ名（存在しない `--taskListId` 等）を推測せず、必ず `gwscli <service> <action> --schema` または `--help` で実機フラグ定義を確認してから呼び出す。
   - `calendar create_event` の `--startTime` / `--endTime` は **オフセット・末尾 `Z` なしのローカル ISO 8601（`YYYY-MM-DDTHH:MM:SS`）**。
   - `tasks create_task` の `--deadlineDate`（締切日） / `--scheduledDate`（実施予定日）には必ず **`--timeZone="Asia/Tokyo"`** を併記する。
4. **HITL 標準入力応答 ＆ インジェクション防御**：
   - 登録・変更前に必ずチャット上で一覧プレビューを提示してユーザー合意を得る。
   - `gwscli` が `STDERR` で確認待機に入った場合は、ユーザー許可後に `manage_task(Action="send_input", TaskId="<id>", Input="ALLOW_ONCE\n")`（中止は `"DENY_ONCE\n"`）を送信する。

---

## 3. 議事録・タスク一気通貫連携（`scripts/sync_workspace_items.py`）

1. **事前検証（認証・ファイル実在・ToDo重複・予定重複チェック）**：
   ```powershell
   python ".agents/skills/gwscli/scripts/sync_workspace_items.py" --plan "<scratch>/ws_plan.json" --minutes-md "outputs/YYYY-MM-DD_<会議名>.md"
   ```
2. **プレビュー合意 ➔ ToDo 一括登録**：`--apply-tasks` を付与して非重複タスクを一括作成。
3. **カレンダー予定登録**：出力された `powershell_command`（`gwscli calendar create_event ...`）を実行し、HITL 待機時に `ALLOW_ONCE\n` で確定する。

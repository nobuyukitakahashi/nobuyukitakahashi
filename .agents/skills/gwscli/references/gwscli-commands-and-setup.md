# 公式 Google Workspace CLI (`gwscli`): コマンド実機リファレンス ＆ 初回OAuth手順

[`SKILL.md`](../SKILL.md) から分離した主要コマンド例（`gwscli` v1.0.6+）および人間ユーザー用 Personal Mode 初回セットアップ手順。未知のフラグは推測せず **`gwscli <service> <action> --schema`**（対応9サービス: `calendar`, `chat`, `docs`, `drive`, `gmail`, `people`, `sheets`, `slides`, `tasks`）で必ず実機確認すること。

---

## 1. Google カレンダー（`gwscli calendar`）

```powershell
# カレンダー一覧取得
gwscli calendar list_calendars

# キーワード検索・期間指定一覧
gwscli calendar search_events --query="定例会議"
gwscli calendar list_events --startTime="2026-12-01T00:00:00" --endTime="2026-12-31T23:59:59"

# 予定の新規作成（HITL 対象：オフセット・末尾Zなしのローカル ISO 8601 形式）
# ※終日予定は --allDay を付与し startTime=開始日T00:00:00、endTime=最終日の翌日T00:00:00
gwscli calendar create_event `
  --summary="次回定例会議（○○プロジェクト）" `
  --startTime="2026-12-18T14:00:00" `
  --endTime="2026-12-18T15:00:00" `
  --location="オンライン（Google Meet）" `
  --description="議事録決定事項に基づく次回定例"
```

---

## 2. Google ToDo / Tasks（`gwscli tasks`）

- **日付フラグの厳密区分**（指定時は必ず `--timeZone="Asia/Tokyo"` を併記、省略時は UTC 解釈）：
  - 「○月○日**までに**（期限・締切）」➔ `--deadlineDate="YYYY-MM-DD"` ＋ `--timeZone="Asia/Tokyo"`
  - 「○月○日**に実施**（着手予定日）」➔ `--scheduledDate="YYYY-MM-DD"`（時刻ありは `--scheduledTime="HH:MM:00"` 併用）＋ `--timeZone="Asia/Tokyo"`

```powershell
# タスクリスト一覧・未完了タスク一覧
gwscli tasks list_task_lists
gwscli tasks list_tasks

# 期限付きアクションアイテム追加（--taskListId 省略時はデフォルト ~default）
gwscli tasks create_task `
  --title="見積書改訂版を先方へ送付（担当：高橋）" `
  --deadlineDate="2026-12-11" `
  --timeZone="Asia/Tokyo" `
  --description="2026-12-04 定例会議アクションアイテム"

# 完了マーク
gwscli tasks complete_task --taskId="<TASK_ID>"
```

---

## 3. 初回セットアップ手順（人間ユーザーが自身のターミナルで1回実行）

Google のセキュリティ要件（`isAgent=true` Personal Mode）により、OAuth クライアント作成とブラウザ同意は必ず人間本人がローカル PowerShell / ターミナルで行う（**秘密 JSON は Git 管理ディレクトリへ置かないこと**）：

1. **AIエージェント専用 Personal Mode OAuth クライアント JSON の取得**：
   ブラウザで下記 URL を開き、プロジェクト選択（または自動作成）➔ **Desktop app** ＋ **Use this client for an AI-powered agent** が選択された状態で `client_secret_....json` をダウンロードする：
   `https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=desktop&isAgent=true`
2. **ローカル PowerShell / ターミナルでクライアント登録 ＆ ログイン**：
   ```powershell
   # 1) ダウンロードした JSON パスを登録（確認プロンプトで Y を入力）
   gwscli auth setup --oauth_client_file="$HOME\Downloads\client_secret_XXXX.json"

   # 2) カレンダー・ToDo・Drive・Gmail（または引数なしで全9サービス一括）の権限を認可
   #    表示されたURLを同一PCのブラウザで5分以内に開き「すべて選択」で許可
   gwscli auth login calendar tasks drive gmail

   # 3) 認証完了確認
   gwscli auth status
   ```

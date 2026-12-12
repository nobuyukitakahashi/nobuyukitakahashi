---
name: gwscli
description: 公式gwscliによるCalendar・Tasks・Workspace横断操作と公式プラグイン棲み分け。
---

# 公式 Google Workspace CLI スキル (`/gwscli`)

2027年2月施行の *Google Workspace AI Tools Addendum*（従来 REST API 直接アクセス制限・`*mcp.googleapis.com` 移行、**派生データの30日超保持禁止・モデル学習利用禁止**）に完全準拠した公式 CLI（`~/.local/bin/gwscli` / `gwscli.exe`）運用規約。コマンド例と初回 OAuth 手順は [`references/gwscli-commands-and-setup.md`](references/gwscli-commands-and-setup.md) を参照。

## 1. AGY `v2.39.0` 公式プラグインとの役割分担
| 用途 | 標準ツール | 運用理由 |
| :--- | :--- | :--- |
| **ローカル横断操作（Calendar・Tasks・Chat・People・Gmail・Drive）** | **`gwscli`** | 1認証で9サービスを横断し `<skills>` 予算を節約 |
| **精密 Docs 組版 / Sheets 書式・複数アカウント・Remote Agents** | **`gdocs` / `gsheets` 公式プラグイン**（普段 OFF・必要時 `agy plugin enable`） | `v2.39.0` 粒度別権限（`readonly` 無承認 / `write` / `delete`）と `AGY_ACCOUNT` 切替に対応 |

## 2. Headless / HITL 安全規約（厳守）
1. **事前認証確認**: `gwscli` は `gwscli auth status`、公式プラグイン CLI は `list_plugin_accounts` で事前確認する。
2. **`auth setup` / `auth login` 自動実行禁止**: ブラウザ同意待ちデッドロックを防ぐためエージェントからは絶対実行せず、[`references/gwscli-commands-and-setup.md`](references/gwscli-commands-and-setup.md) §3 の人間用手順を案内する。
3. **スキーマ確認（フラグ推測禁止）**: 未確認アクションは `gwscli <service> <action> --schema` で実機フラグを確認。`calendar create_event` 時刻は末尾 `Z` なしローカル ISO（`YYYY-MM-DDTHH:MM:SS`）、`tasks create_task` 日付には `--timeZone="Asia/Tokyo"` 必須。
4. **HITL 合意**: 登録前にチャットで一覧プレビュー合意を得て、`STDERR` 確認待機時は `manage_task(Action="send_input", Input="ALLOW_ONCE\n")`（中止は `"DENY_ONCE\n"`）で応答する。

## 3. 議事録・タスク一気通貫連携
1. **事前重複・認証検証**: `python ".agents/skills/gwscli/scripts/sync_workspace_items.py" --plan "<scratch>/ws_plan.json" --minutes-md "outputs/YYYY-MM-DD_<会議名>.md"`
2. **確定登録**: 合意後に `--apply-tasks` で ToDo 登録、出力された `gwscli calendar create_event` コマンド＋`ALLOW_ONCE\n` で予定確定。

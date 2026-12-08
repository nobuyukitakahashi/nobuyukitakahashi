---
name: remote-agents
description: Remote Agents（クラウドVM）・Remote Control・SSH・pc-env-syncの使い分け運用。
---

# Remote Agents ＆ サブ機運用ガイド (`/remote-agents`)

CLI 早見表・`bootstrap_remote_3kit.sh` シード認証ファイル一覧・利用不可機能詳細は [`references/remote-cli-and-3kit.md`](references/remote-cli-and-3kit.md) を参照。

## 1. 4モード使い分けマトリクス
| 方式 | 実行場所 | 電源要件 | 適用業務 | 起動例 |
| :--- | :--- | :--- | :--- | :--- |
| **Remote Agents** | クラウド Linux VM | ローカルOFF可 | GitHub 開発、調査・執筆、`gdocs`/`gsheets`・クラウドAPI連携 | `agy --remote-agent` / App / Web |
| **Remote Control** | メイン PC | メイン機 ON | Blender / Adobe / Moho / DaVinci / PTGui / ローカルドライブ資産 | App 設定 ON / `agy --remote-control` |
| **Connect over SSH** | 自社 Linux 鯖 | SSH 先 ON | Linux サーバー開発・コンテナ保守 | App サイドバー `+` > `SSH Host…` |
| **別 PC ネイティブ同期** | 別 Win / Mac | 利用機 ON | サブ機をフル環境（全 MCP・スキル・ルール）として同期運用 | [`/pc-env-sync`](../pc-env-sync/SKILL.md) |

## 2. Remote Agents 必須構成ルール
1. **アカウント前提**: 個人 Google アカウントの **Google AI Pro / Ultra**（CLI `v1.4.12+`）。
2. **`nobuyukitakahashi` リポ併設**: Remote VM はローカル `~/.gemini/config/` を参照しないため、対象プロジェクトの **GitHub Resources** へ `nobuyukitakahashi` を併設して `AGENTS.md`・全スキル・`global-master-rules` を自動有効化する。
3. **クラウド連携（3kit ＆ 公式プラグイン）**:
   - Cloud Plugins は `/plugin` から OAuth 接続。
   - `clasp` / `Gemini Notebook` / `Colab GPU` / `GA4` / `AdSense` / `Google Ads` は Upload Files へ認証 JSON を配置し `bash .agents/scripts/bootstrap_remote_3kit.sh` で `0600` 自動シードする（**秘密情報の Git 保存厳禁**）。
   - ローカル専用アプリ（Blender / Adobe / DaVinci / Moho / PTGui / ローカル Vault）が必要な案件は **Remote Control** を選択する。

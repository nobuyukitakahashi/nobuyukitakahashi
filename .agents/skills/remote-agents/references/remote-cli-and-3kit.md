# Remote Agents CLI 早見表 ＆ クラウド連携キット（3kit）仕様

## 1. クラウド連携キット（`bootstrap_remote_3kit.sh`）自動シード仕様
Remote Agents（クラウド Linux VM）上で `bash .agents/scripts/bootstrap_remote_3kit.sh`（確認のみは `--check`）を実行すると以下が自動構成される：
- **自動導入ツール**: `@google/clasp@3`、`uv`、`google-colab-cli`、`~/.local/bin/colab_api.py`、`~/.local/bin/nb.py`
- **Upload Files（`/home/antigravity/upload/`）からの `0600` 自動シード対象（Git コミット厳禁）**:
  - Gemini Notebook: `gemini-notebook-config.json`, `gemini-notebook-tokens.json`
  - GA4: `ga4-service-account.json`, `ga4-config.json`
  - AdSense: `adsense-config.json`, `adsense-tokens.json`
  - Google Ads: `google-ads-config.json`, `google-ads-tokens.json`
  - GAS / clasp: `clasprc.json`
  - Google Colab: `colab-keyring.cfg`, `colab-config.json`

## 2. `agy` CLI コマンド早見表
```bash
# Remote Agents 起動・プロジェクト作成・再開
agy --remote-agent                          # デフォルトリモートプロジェクト (CLI Project (<host>))
agy --remote-agent --project "<名前またはID>"
agy --remote-agent --new-project            # カレントフォルダ名で新規リモートプロジェクト作成
agy --remote-agent -c                       # 直近のリモート会話を再開
agy --remote-agent -r <conversation_id>     # 指定IDのリモート会話を再開

# Remote Control（メイン機遠隔操作） ＆ Web UI (--hub: CLI v1.6.4+)
agy --remote-control                        # セッション限定トンネル（終了で自動切断）
agy remote-control start --name "<名>-cli"  # 常駐デーモン登録（起動時自動接続は管理者権限で実行）
agy remote-control status                   # デーモン状態・インスタンス名確認
agy remote-control stop                     # デーモン停止・登録解除
agy --hub                                   # ローカルブラウザ Web UI 起動（既定 localhost:4400 / WSL2・SSH -L 転送対応）
agy --hub --hub-port 4410                   # ポート明示指定で Web UI（複数会話・差分ビュー・権限承認）を起動
```

## 3. Remote Agents セッション固有の制約
- **利用不可機能**: `--print`（非対話）、`/codesearch`、`/diff`、`/fork`、`/rewind`、`/btw`、`@` サブエージェント送信、ローカルPC専用 MCP（Blender / Adobe / Moho / DaVinci / PTGui / ローカル Vault）。
- **対応済み機能（CLI `v1.5.23+`）**: `!` bash直打ち、`/voice`、`/record`、併設 `nobuyukitakahashi/.agents/skills/` の全スキル自動認識。
- **モード切替**: 既定権限は `always-proceed (turbo)`。`/config` の Remote Agent タブまたは `Shift+Tab` で `default` / `accept-edits` / `plan` を切替可能。

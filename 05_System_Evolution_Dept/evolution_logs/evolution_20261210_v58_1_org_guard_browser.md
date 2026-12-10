# 組織自律進化・基盤改修ログ（2026-12-10 v58.1：`org_guard.js` 公式内蔵 `browser` サブエージェント実行コンテキスト識別 ＆ 残留 `DevToolsActivePort` 疎通検証ガード）

- **対象フェーズ**: Lane C（基盤・組織進化 / Tier 1: 非破壊 Hook ガバナンス改修 ＆ 回帰テスト拡充）
- **実行モデル**: `Gemini 4 Carbon (High)`
- **判定ステータス**: `[UPDATED: PreToolUse 実構造実証・残留 DevToolsActivePort TCP 疎通検査・eval_harness 113/113 PASS]`

## 1. 背景 ＆ 実機実証調査結果
1. **遮断課題の真因**: [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) の `checkMcpTool` が、`payload.lastUserInput` に `chrome-devtools` の明示指定がない限り `/^mcp_chrome_devtools_/i` を一律 `deny` していた。一方、Antigravity 2.0 の公式内蔵 `browser` サブエージェントは内部で `mcp_chrome_devtools_*` ツール群を呼び出して Chrome を制御する仕様であり、かつサブエージェント実行時の `lastUserInput` は空（`step_index: 0` が親からの `SYSTEM_MESSAGE`）となるため、親 `00_COO` から正規委譲した `browser` サブエージェント（実ログ `f4b5998a-7240-4830-a4aa-91dcc015f1f8`）まで自己遮断されていた。
2. **サブエージェント実行コンテキストの実構造**: 実機 `brain/<conversationId>/.system_generated/messages/` 配下のシステム配信メッセージ JSON を調査した結果、全サブエージェント起動時に `sourceMetadata.tool.toolCall.name === "invoke_subagent"` かつ `recipient === conversationId` の起点メッセージが初回ツール実行前に必ず生成され、`JSON.parse(argumentsJson).TypeName` に `"browser"`（または `"delivery-dept"` 等の部門名）が厳密に記録されていることを確認した（`send_message` 再開ターンや親 `00_COO` への返信メッセージとも完全に区別可能）。
3. **残留 `DevToolsActivePort` の実機検知**: Windows 実機上で Chrome 終了後も `%LOCALAPPDATA%\Google\Chrome\User Data\DevToolsActivePort`（`9222`）がディスクに残存する事象を実測確認した。従来の `fs.existsSync()` のみでは残留ポートファイルを誤許可してしまうため、記載ポート（`1..65535`）に対するループバック（`127.0.0.1` / `::1` 並列・タイムアウト `250ms`、実測 `0〜2ms`）TCP 疎通検査が不可欠であることを確認した。

## 2. 改修内容 ＆ Zero-Net-Bloat 実測収支
- **[`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js)**:
  - `detectSubagentType(payload)` / `isBuiltinBrowserSubagent(payload)` を新設：`artifactDirectoryPath`・`transcriptPath`・`conversationId`（および将来のトップレベル `subagentType` フィールド）から `.system_generated/messages/` の `invoke_subagent` 起点 JSON を厳密パース（`JSON.parse` による `Prompt` / `Role` 文字列偽装防止・`recipient` 一致検証付き）してサブエージェント種別を特定。
  - `inspectDevToolsPort()` を新設：`DevToolsActivePort` のポート番号解析＋ループバック TCP 疎通確認（`127.0.0.1` / `::1`）により、未設定および Chrome 終了後の残留ポートファイルを `0〜2ms` で正確に検知（テスト分離用 `ORG_GUARD_DEVTOOLS_PORT_FILE` 対応）。
  - `checkMcpTool` 権限分離：①公式内蔵 `browser` サブエージェント実行コンテキストかつ `DevToolsActivePort` 疎通確認 OK の場合は `allow`（未起動・残留時はリトライ抑止と親 `00_COO` への `send_message` 報告を案内して `deny`）、②他部門サブエージェント（`creative-dept` / `delivery-dept` 等）からの直接呼び出しは常時 `deny`、③親 `00_COO` からの直接呼び出しは従来どおり既定 `deny`（ユーザー発話での `chrome-devtools` 明示指定かつポート疎通 OK 時のみ `allow`）。
  - `handlePostToolUse` 強化：`server "chrome_devtools" timed out`（リモートデバッグ承認ダイアログ60秒タイムアウト）も検知対象に追加し、`browser` サブエージェント実行時はダイアログ重複を防ぐ即時停止・親報告ガイドを返すよう分岐。
- **[`eval_harness.py`](../scripts/eval_harness.py)**:
  - 実エフェメラル TCP ソケット（疎通ポート／閉鎖残留ポート／ファイル不在）と模擬 `.system_generated/messages/`（`browser` 初回＋`send_message` 再開、`Role`/`Prompt` 偽装入り `creative-dept`、`browser` 返信受信後の親 `00_COO`）を用いた回帰テスト 8 ケースを追加（**`105` ➔ `113/113 PASS`**）。
- **コンテキスト予算（[`verify_org.py --json`](../../07_QA_Dept/scripts/verify_org.py) 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`18,691 B`（`5,042 tokens`）［増減 `±0 B`］**
  - **常時ロード組織スキル Frontmatter（30スキル）**: **`4,284 B`［増減 `±0 B`］**
  - **常駐 MCP サーバー**: **`1` サーバー維持［増減 `±0`］**

## 3. 検証結果
- `node --check .agents/plugins/global-master-rules/scripts/org_guard.js`: **構文エラーゼロ**
- 実機トランスクリプト再現検証（`f4b5998a` `browser` / `d89a9f1c` 再開 `browser` / `f687e3f5` `delivery-dept` / `5c5facff` 親 `00_COO`）: 全5シナリオ期待どおり判定確認
- `python 05_System_Evolution_Dept/scripts/eval_harness.py`: **`113/113 PASS`**
- `python 07_QA_Dept/scripts/verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`, `eval_harness_passed: true`）**

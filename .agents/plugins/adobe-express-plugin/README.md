# Adobe Express 3-Layer Hybrid Bridge (`adobe-express-plugin`)

普段の会話での `<skills>` トークン消費を **完全ゼロ（0 B / 0 tokens）** に保つため、既定で **OFF (`"disabled": true`)** に設定されたオンデマンド・プラグインです（CLI `.agents/mcp/adobe-express-mcp/cli.js` はプラグイン状態に関わらず常時直接実行可能です）。

## 使い方（使う時だけ ON ➔ 終わったら自動/手動 OFF）
1. **有効化**: Antigravity の `Customizations > Plugins` で `Adobe Express 3-Layer Hybrid Bridge` を ON にするか、ターミナルで以下を実行します：
   ```powershell
   agy plugin enable adobe-express-plugin
   ```
2. **初回SSL信頼登録（各PCで初回1回のみ）**:
   ```powershell
   node .agents/mcp/adobe-express-mcp/cli.js ssl-setup --trust
   node .agents/mcp/adobe-express-mcp/cli.js setup
   ```
3. **終了後の自動省エネ復帰**: 手動で `agy plugin disable adobe-express-plugin` するか、次回の起動ランチャー／`/pc-env-sync`（`env_doctor.js reconcile-plugins`）実行時に**自動で OFF に戻り**、普段のトークン消費ゼロを維持します。

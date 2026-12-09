# Dreamina Hybrid Video & NLE Suite (`dreamina-plugin`)

普段の会話での `<skills>` トークン消費を **完全ゼロ（0 B / 0 tokens）** に保つため、既定で **OFF (`"disabled": true`)** に設定されたオンデマンド・プラグインです。

## 使い方（使う時だけ ON ➔ 終わったら自動/手動 OFF）
1. **有効化**: Antigravity の `Customizations > Plugins` で `Dreamina Hybrid Video & NLE Suite` を ON にするか、ターミナルで以下を実行します（再起動不要・次ターンから `/dreamina` が利用可能）：
   ```powershell
   agy plugin enable dreamina-plugin
   ```
2. **制作実行**: チャットで `/dreamina <テーマ>` と指示します（Chrome で `chrome://inspect/#remote-debugging` 有効化＋Dreamina ログイン、または `ARK_API_KEY` 設定）。
3. **終了後の自動省エネ復帰**: 手動で `agy plugin disable dreamina-plugin` するか、そのままでも次回の起動ランチャー／`/pc-env-sync`（`env_doctor.js reconcile-plugins`）実行時に**自動で OFF に戻り**、普段のトークン消費ゼロを維持します。

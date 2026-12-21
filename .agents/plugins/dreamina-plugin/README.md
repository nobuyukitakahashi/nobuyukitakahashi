# Dreamina Official MCP, Canvas CLI & NLE Suite (`dreamina-plugin`)

普段の会話での `<skills>` / `<mcp_servers>` トークン消費を **完全ゼロ（0 B / 0 tokens）** に保つため、既定で **OFF (`"disabled": true`)** に設定されたオンデマンド・プラグインです。

## 提供する制御チャネル（4層ハイブリッド）
1. **公式 Remote MCP Server（最優先）**: `https://www.dreamina.com/mcp`（OAuth 2.1 + PKCE + Dynamic Client Registration、`mcp-remote` 経由、スコープ `canvas:mcp:read` / `write` / `team`）
2. **公式ネイティブ CLI (`dreamina-canvas`)**: プラグイン OFF の通常セッションでも `~/.local/bin/dreamina-canvas` 経由で画像・動画・音声/TTS・3Dモデル・Director Stage・Canvas グラフ・リソース Up/Down を `--format json` で直接制御可能
3. **AGY `browser` 協調**: MCP/CLI 未提供の最新 Web 専用 UI 操作向けフォールバック
4. **BytePlus ModelArk 公式 REST API** + **FFmpeg マスタリング / 視覚 QA / FCPXML・EDL 書き出し**

## 使い方（使う時だけ ON ➔ 終わったら自動/手動 OFF）
1. **MCP 有効化**: Antigravity の `Customizations > Plugins` で `Dreamina Official MCP, Canvas CLI & NLE Suite` を ON にするか、以下を実行します（再起動不要・次ターンから公式 `dreamina` MCP ツールと `/dreamina` スキルが利用可能）：
   ```powershell
   agy plugin enable dreamina-plugin
   ```
2. **初回 OAuth 認証**:
   - **MCP 認証**: 有効化後の初回接続時にブラウザで `https://dreamina.capcut.com/ai-tool/mcp-auth` が開くため、契約アカウントで承認します（トークンは `~/.mcp-auth/mcp-remote-v1/` に保存され、`/pc-env-sync` で 4 台の PC 間へ安全同期されます）。
   - **CLI 認証（任意・推奨）**: `dreamina-canvas auth login` を実行してブラウザ承認します（`dreamina_studio.py cli-install` で Win/Mac 共通の隔離導入が可能）。
3. **終了後の自動省エネ復帰**: 手動で `agy plugin disable dreamina-plugin` するか、そのままでも次回の起動ランチャー／`/pc-env-sync`（`env_doctor.js reconcile-plugins`）実行時に**自動で OFF に戻り**、普段のトークン消費ゼロを維持します。

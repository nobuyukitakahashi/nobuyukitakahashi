# Adobe Express Hybrid Local MCP & CLI Bridge (`adobe-express-mcp`)

有料契約の **Adobe Express (`https://new.express.adobe.com`)** を Antigravity (AGY) から3層ハイブリッドで精密制御するためのローカルブリッジ基盤です（外部 npm 依存ゼロ・Google Drive 内に `node_modules` を一切作成せず `~/.gemini/runtime/adobe-express-addon/` でステージング実行）。

## 3層アーキテクチャ
1. **Layer 1 (`browser` サブエージェント)**: 公式テンプレート検索・リサイズ・Express 内蔵 Firefly AI（生成塗りつぶし / 背景削除 / テキスト効果）・初回 `https://localhost:5241` アドオン接続
2. **Layer 2 (`adobe-express-mcp` ローカルブリッジ)**:
   - `:5241` (`https`): 公式 `@adobe/ccweb-add-on-scripts` Add-on 配信（UI iframe + Document Sandbox `express-document-sdk`）
   - `:5242` (`wss` + `https` long-poll fallback): OS 信頼済み TLS + COEP/LNA ヘッダー対応ワーカーチャネル（`X-AGY-Bridge-Token` 認証）
   - `:5243` (`http://127.0.0.1`): AGY CLI/MCP 専用コントロールプレーン（ブラウザ `Origin` 遮断・CSRF 防御）
3. **Layer 3 (AGY ローカル制作 & QA)**: `banana_image.py` 事前画像生成 ➔ `place-media` 精密座標配置 ➔ `export` (`createRenditions` PNG/JPG/PDF/MP4 直接書き出し) ➔ `07_QA_Dept` 検収

## 主要 CLI コマンド
```powershell
node .agents/mcp/adobe-express-mcp/cli.js doctor
node .agents/mcp/adobe-express-mcp/cli.js ssl-setup --trust
node .agents/mcp/adobe-express-mcp/cli.js setup
node .agents/mcp/adobe-express-mcp/cli.js start
node .agents/mcp/adobe-express-mcp/cli.js inspect
node .agents/mcp/adobe-express-mcp/cli.js set-text --index 0 --text "2026春の新作キャンペーン" --color "#111827"
node .agents/mcp/adobe-express-mcp/cli.js place-media --file draft_hero.png --x 80 --y 140 --width 920
node .agents/mcp/adobe-express-mcp/cli.js export --out preview.png --format png
node .agents/mcp/adobe-express-mcp/cli.js stop
```

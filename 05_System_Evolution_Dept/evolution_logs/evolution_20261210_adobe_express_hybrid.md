# 組織自律進化・基盤構築ログ（2026-12-10 v58：Adobe Express × AGY 3層ハイブリッド制御基盤 `adobe-express-mcp` ＆ 普段0トークン隔離 `adobe-express-plugin` 新設）

- **対象フェーズ**: Lane C（基盤・組織進化 / Phase 2 & Phase 3: Adobe Express Add-on SDK ＋ ローカル HTTPS/WSS ブリッジ構築・実機 Adobe Express 一気通貫パイロット制作完走）
- **実行モデル**: `Gemini 4 Carbon (High)`
- **判定ステータス**: `[UPDATED: Phase 2 & Phase 3 実機 Adobe Express WSS接続・画像/日本語テキスト配置・createRenditions書き出し完走]`

## 1. 背景 ＆ 実証調査結果
- 有料契約中の **Adobe Express (`https://new.express.adobe.com`)** が持つ豊富な公式テンプレートと内蔵 Firefly AI 機能を最大限活用しつつ、UI 操作では困難なキャンバス内の精密テキスト・座標・画像配置・視覚QA書き出しを決定論的に行うため、以下の **3層ハイブリッド構造** を構築した：
  1. **Layer 1 (`browser` サブエージェント)**: 公式テンプレート検索・リサイズ・内蔵 Firefly AI 操作・初回 `https://localhost:5241` 接続（`browser-brief` 生成＋Chrome `DevToolsActivePort` 事前診断）。
  2. **Layer 2 (`adobe-express-mcp` ローカルブリッジ ＋ Add-on Document SDK)**:
     - Add-on 配信（`:5241` `@adobe/ccweb-add-on-scripts@3.11.0`）は Google Drive 同期ハングを防ぐためリポジトリ内に `node_modules` を一切置かず、ローカルSSD `~/.gemini/runtime/adobe-express-addon/` で自動ステージング＆ビルド実行。
     - ワーカー通信（`:5242` HTTPS/WSS）は OpenSSL 397日有効 SAN (`localhost`, `127.0.0.1`, `::1`) 証明書を `add-on-preferences.json` と共有し、`Cross-Origin-Resource-Policy: cross-origin`（COEP対応）および `Access-Control-Allow-Private-Network: true`（Chrome LNA対応）を付与。WSS 優先＋HTTPS Long-Poll 自動フォールバックを実装。
     - コントロールプレーン（`http://127.0.0.1:5243`）はループバック限定・ブラウザ `Origin` ヘッダー `403` 遮断（CSRF防御）＋専用トークン認証に分離。
     - Document Sandbox（`express-document-sdk`）側で海外テンプレ等の `hasUnavailableFonts()` を自動検知し、編集可能な日本語 PostScript フォント（`SourceHanSansJP` 等）へ自動回復して差し替える機構を実装。
  3. **Layer 3 (AGY ローカル連携 ＆ 視覚QA)**: `banana_image.py` 画像の精密座標配置（`editor.loadBitmapImage` + `createImageContainer`）と、UI ダウンロード操作不要の `addOnUISdk.app.document.createRenditions`（PNG / JPG / PDF / MP4）ローカル直接書き出しを統合。

## 2. 新設・更新ファイル ＆ Zero-Net-Bloat 実測収支
- **ローカルブリッジ ＆ MCP/CLI（外部 npm 依存ゼロ）**: `.agents/mcp/adobe-express-mcp/`
  - `server.js`, `cli.js`（`start --foreground` 常駐保持モード対応）, `README.md`, `test-e2e.js`
  - `lib/ssl-manager.js`, `lib/bridge-daemon.js`, `lib/dual-stack-preload.js`（Windows Node v26 での `:5241` IPv4/IPv6 Dual-Stack ループバック待受＋HTTPS診断ログ）
  - `addon-template/package.json`, `src/manifest.json`, `src/index.html`, `src/ui/bridge-config.js`, `src/ui/index.js`, `src/sandbox/code.js`（Large Document Support `pages.visitPages` 対応 `loadBitmapImage` 配置）
- **普段 0 B オンデマンド・プラグイン**: `.agents/plugins/adobe-express-plugin/`
  - `plugin.json`（`"disabled": true`、`agy plugin validate` 準拠）, `README.md`
  - `skills/adobe-express/SKILL.md`（`3,743 B < 4,000 B`）, `references/hybrid-bridge-guide.md`
- **4台マルチPC同期 ＆ 自動OFF統制**:
  - `sync_pc_env.ps1`（純粋ASCII）・`sync_mac_env.sh`（純粋LF）・`env_doctor.js`・`fleet-and-governance.md`
- **コンテキスト予算（`verify_org.py --json` 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`18,691 B`（`5,042 tokens`）［増減 `±0 B`］**
  - **常時ロード組織スキル Frontmatter（30スキル）**: **`4,284 B`［増減 `±0 B`・普段の追加トークン完全ゼロ］**
  - **常駐 MCP サーバー**: **`1` サーバー維持［増減 `±0`］**
  - **検証済みリポジトリプラグイン**: `5` ➔ **`6` 件**（`agy_plugin_valid: true`）

## 3. 検証結果
- `node .agents/mcp/adobe-express-mcp/test-e2e.js`: **5/5 PASS**（SSL 397日証明書・CSRF/COEP/LNA境界・160KB WSS 64bitフレーム往復＆書き出し・HTTPS Long-Pollフォールバック・MCP stdio JSON-RPC 2.0）
- `cli.js setup` / `start` / `stop`: `@adobe/ccweb-add-on-scripts@3.11.0` 実機ビルド（`distBuilt: true`）・`:5241` HTTPS 配信・クリーン停止確認
- `verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`, `eval_harness_passed: true`［105/105 PASS］）**
- **Phase 3 実機 Adobe Express 一気通貫パイロット実証**: Windows ユーザー証明書ストアへの `AGY Adobe Express Local CA` 信頼登録（`caTrustedInUserStore: true`）➔ 実機 Chrome `https://express.adobe.com` アドオン接続（`transport: "wss"`, `sandboxReady: true`）➔ `inspect` / `add-shape` / `place-media`（`gemini-nano-banana-3` 生成 `pilot_hero.png` 精密配置） / `add-text` / `set-text --updates`（日本語5箇所一括差替） / `export`（UI操作不要の `createRenditions` `1080x1080` PNG 直接書き出し＋視覚QA合格）まで完全実証。

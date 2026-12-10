---
name: adobe-express
description: Adobe Express 3層ハイブリッド制御（browserテンプレ/AI＋Add-on Document SDKブリッジ＋QA書き出し）。
---

# Adobe Express × AGY 3層ハイブリッド制作スキル (`/adobe-express`)

有料契約 **Adobe Express (`https://new.express.adobe.com`)** の公式テンプレート・内蔵 Firefly AI を、① **AGY `browser` サブエージェント**、② **ローカル HTTPS/WSS Add-on ブリッジ（Document SDK）**、③ **ローカル素材生成（`banana_image.py`）＆ `createRenditions` 視覚QA** で統合制御する（詳細：[`references/hybrid-bridge-guide.md`](references/hybrid-bridge-guide.md)）。

## 1. ディレクトリ規約 ＆ 省トークン単一正本運用
- **省トークン隔離**: 普段の `<skills>` 消費を **0 B** に保つため `adobe-express-plugin`（既定 `"disabled": true`）に格納。使用時のみ `agy plugin enable adobe-express-plugin`、終了後は `disable`（次回 `/pc-env-sync` で自動OFF）。
- **単一正本パス（既存12ジャンル用途別格納）**:
  - **静止画 / SNSバナー**: `02_Creative_Dept/photoshop/drafts/<案件>/` ➔ `04_Delivery_Dept/outputs/photoshop/<案件>/`
  - **印刷 / PDF**: `02_Creative_Dept/illustrator/drafts/<案件>/` ➔ `04_Delivery_Dept/outputs/illustrator/<案件>/`
  - **動画（MP4）**: `02_Creative_Dept/davinci/drafts/<案件>/` ➔ `04_Delivery_Dept/outputs/davinci/<案件>/`
- **Google Drive 保護**: `node_modules` はリポジトリ内に置かず、ローカルSSD `~/.gemini/runtime/adobe-express-addon/` で自動ステージング実行する。

## 2. 3層ハイブリッド標準手順
```powershell
$EX = "node .agents/mcp/adobe-express-mcp/cli.js"

# Step 0: 環境・SSL・Chrome DevToolsActivePort 診断（初回のみ ssl-setup --trust / AGY run_command は IsDaemon=true で start --foreground）
Invoke-Expression "$EX doctor"
Invoke-Expression "$EX start --foreground"

# Step 1 [Layer 1: Browser]: テンプレ選択・リサイズ・Firefly AI実行・localhost:5241 接続
Invoke-Expression "$EX browser-brief --template '春の新作セール' --resize '1080x1080' --out 02_Creative_Dept/photoshop/drafts/<案件>/express_brief.md"
# ➔ 親 00_COO から内蔵 `browser` サブエージェントへ委譲（ログイン/CAPTCHA即停止、Chrome LNAは Allow）

# Step 2 [Layer 2 & 3: Add-on Document SDK]: 要素取得・日本語文字差替・Nano Banana画像配置
Invoke-Expression "$EX inspect"
Invoke-Expression "$EX set-text --index 0 --text '2026 SPRING FAIR' --color '#111827'"
Invoke-Expression "$EX place-media --file 02_Creative_Dept/photoshop/drafts/<案件>/hero.png --x 80 --y 160 --width 920"

# Step 3 [視覚QA ➔ 検収 ➔ 停止]: UIダウンロード不要の createRenditions 直接書き出し
Invoke-Expression "$EX export --out 02_Creative_Dept/photoshop/drafts/<案件>/final_banner.png --format png"
# ➔ read_file 視覚監査後、`qa-verifier` PASS を経て outputs/<genre>/<案件>/ へ単一納品＆ INDEX.md 更新
Invoke-Expression "$EX stop"
```

## 3. 安全・品質ガード（厳守）
1. **認証・CAPTCHA 絶対停止**: ログイン・2FA・CAPTCHA 出現時は自動突破を試みず即停止しユーザー操作を依頼する。
2. **未対応フォント自動回復**: `hasUnavailableFonts: true` 検知時は自動で日本語対応 PostScript フォント（`SourceHanSansJP` 等）へ切替後に更新する（明示は `--font`）。
3. **文字崩れゼロ ＆ 視覚QA**: 画像内に直接日本語を生成せず、`banana_image.py` の文字なし素材上に編集可能な `TextNode` を重ね、`export` PNG を `read_file` で必ず目視監査する。

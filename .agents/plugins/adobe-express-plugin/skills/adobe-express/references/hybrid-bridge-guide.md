# Adobe Express 3-Layer Hybrid Bridge 詳細ガイド

## 1. ポート構成 ＆ セキュリティ境界
| ポート | プロトコル | 役割 | セキュリティ制御 |
| :---: | :---: | :--- | :--- |
| `5241` | `https` | 公式 `@adobe/ccweb-add-on-scripts` Add-on パネル配信 | OS 信頼済み SAN (`localhost`, `127.0.0.1`) 証明書（`add-on-preferences.json` 連携） |
| `5242` | `wss` / `https` | Add-on UI iframe ⇔ AGY ブリッジ通信（WSS優先＋HTTPS Long-Poll自動フォールバック） | TCP ループバック制限（`127.0.0.1`/`::1`）＋ `X-AGY-Bridge-Token` 認証 ＋ `Cross-Origin-Resource-Policy: cross-origin` & `Access-Control-Allow-Private-Network: true` |
| `5243` | `http` | AGY `cli.js` / `server.js` 専用コントロールプレーン | `127.0.0.1` 限定・CORS 無効・ブラウザ `Origin` ヘッダー `403` 遮断（CSRF 防止）＋ `X-AGY-Control-Token` |

## 2. 初回セットアップ（各PCで1回のみ）
1. ローカル CA ＆ 397日有効 `localhost` 証明書生成＋OS ユーザー証明書ストア登録：
   ```powershell
   node .agents/mcp/adobe-express-mcp/cli.js ssl-setup --trust
   node .agents/mcp/adobe-express-mcp/cli.js setup
   ```
2. Adobe Express（`https://new.express.adobe.com`）右上のアカウント設定で **アドオン開発（Add-on Development）** を ON にする。
3. エディタ左メニュー **アドオン（Add-ons） > 自分のアドオン > アドオンのテスト** に `https://localhost:5241` を入力し、Chrome のローカルネットワーク接続確認（`Look for and connect to any device on your local network`）で **許可（Allow）** を押す。

## 3. 一括 JSON テキスト更新例（`set-text --updates`）
`inspect` で取得した `textIndex`（上から下・左から右の読み順）または `id`・`matchText` を使って複数箇所を1コマンドで更新できます。

```json
[
  {
    "textIndex": 0,
    "text": "2026年 春の特別キャンペーン",
    "fontPostscriptName": "SourceHanSansJP-Bold",
    "fontSize": 64,
    "colorHex": "#0F172A"
  },
  {
    "matchText": "50% OFF",
    "text": "期間限定 最大30%OFF",
    "colorHex": "#DC2626"
  }
]
```

```powershell
node .agents/mcp/adobe-express-mcp/cli.js set-text --updates 02_Creative_Dept/photoshop/drafts/<案件>/text_updates.json
```

## 4. トラブルシューティング
- **Add-on パネルが `Waiting for AGY Bridge...` になる**:
  1. `node .agents/mcp/adobe-express-mcp/cli.js status` で `daemonRunning: true` を確認（停止時は `start`）。
  2. Chrome で過去にローカルネットワークアクセスをブロックした場合は `chrome://settings/content/all` から `new.express.adobe.com` の「ローカルネットワークアクセス」を許可へ変更し、パネルの **Reconnect** を押す。
  3. 証明書期限切れや未信頼時は `node .agents/mcp/adobe-express-mcp/cli.js ssl-setup --trust --force` 実行後にブラウザタブを再読み込みする。

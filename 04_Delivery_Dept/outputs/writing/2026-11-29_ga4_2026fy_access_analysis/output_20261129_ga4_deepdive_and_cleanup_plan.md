# GA4 深掘り改善案・タグ消失真因調査・管理整理実行ガイド（2026年11月29日）

- **作成日**: 2026年11月29日
- **関連親レポート**: [`output_20261129_ga4_2026fy_access_analysis_full.md`](output_20261129_ga4_2026fy_access_analysis_full.md)
- **対象範囲**:
  1. `www.kumashiro.co.jp` / `recruit.kumashiro.co.jp` タグ消失のサーバー実機調査（読み取り専用 SSH）
  2. 主要 3 サイト（`iidajob.com` / `fit-movingeye.co.jp` / `丸三建設`）日本国内限定（`country == Japan`）深掘り改善案
  3. GA4 スパム除外（`trafficheap.cc`）・名称修正・0 PV 7 プロパティ整理の実行チェックリスト

---

## 1. `www.kumashiro.co.jp` タグ消失調査（真因確定 ＆ 復旧案）

### 実機検証で確定した事実（`xserver-kumashiro` SSH ＋ ライブ HTML ＋ GA4 Admin API）
1. **期待される測定 ID**:
   - 本番プロパティ `320753842`（`www.kumashiro.co.jp`）：**`G-H99PL7YM73`**
   - 採用プロパティ `324673137`（`recruit.kumashiro.co.jp - GA4`）：**`G-06DSV64RFJ`**
   - 重複 0 PV プロパティ `324678379`（`https://www.kumashiro.co.jp - GA4`）：`G-F01BXB21EN`（削除候補）
2. **本番 HTML の実態**:
   - `https://www.kumashiro.co.jp/`（HTTP 200・WordPress 7.1.5・Avada + `Avada-Child-Theme`）：`G-` / `GTM-` / `gtag` すべて **0 件（完全未出力）**。
   - `https://recruit.kumashiro.co.jp/`（HTTP 200・All in One SEO 5.0.5.1）：同じく **0 件（完全未出力）**。
3. **10月11日に途絶した直接原因（サーバー証拠）**:
   - `~/kumashiro.co.jp/public_html/.htaccess.avada-bak`（`10月11日 10:47`）および `.htaccess.bak_20261011`（`10月11日 11:22`）のタイミングで、旧 WordPress（テーマ `kumashiro_honsya`：`header.php` に旧 `UA-207281701-1` が直書きされ Google 側で `G-H99PL7YM73` へ接続されていた）から新 Avada サイト（`~/kumashiro.co.jp/public_html/kensetsu.kumashiro.co.jp`）へ切り替えを実施。
   - 新 Avada 側では、**`fusion_options[google_analytics]` が空（`len=0`）・`space_head` も空（`len=0`）・`google-site-kit`（v1.192.0・DB設定 `googlesitekit_analytics-4_settings` 残存）が `inactive`（停止中）** の状態となっており、GA4 タグが一切出力されていなかった。

### 推奨復旧手順（ご承認いただければこちらで安全実施可能）
- **案 A（推奨・最軽量＆確実）**: Avada 管理画面（または WP-CLI）で `fusion_options[google_analytics]`（あるいは子テーマ `Avada-Child-Theme/functions.php` の `wp_head`）へ **`G-H99PL7YM73`** の公式 `gtag.js` スニペットを出力し、`wp cache flush` ＋ WP-Optimize / Avada キャッシュクリア後に実 HTML ＆ GA4 リアルタイム API で 1 分以内に計測復帰を確認。
- **案 B（Site Kit 利用）**: `google-site-kit` プラグインを再有効化して `G-H99PL7YM73` 接続を確認（※プラグイン停止や管理画面負荷を避けるなら案 A を推奨）。
- **あわせて対応**: `recruit.kumashiro.co.jp` へも **`G-06DSV64RFJ`** のタグを設置すれば採用サイトのアクセス計測も同時に開始可能。

---

## 2. 主要 3 サイト（日本国内限定 `country == Japan`）深掘り分析 ＆ 改善案

海外ボット・リファラースパムを完全に除外した **日本国内実測データ（2026-04-01〜2026-11-29）** に基づく改善策です。

### 2-1. `https://iidajob.com`（イイダカイシャナビ・`302043640` / `G-CPM4KVNNQD`）
- **日本国内実測**: `29,670 PV` / `8,892 Users` / `11,052 Sess` / **Eng `71.1%`** / 平均滞在 `135s`
- **流入構造（国内）**:
  - 自然検索：`google` `5,218`（Eng `77%`）、`yahoo` `1,320`（Eng `78%`）、`bing` `974`（Eng `68%`）
  - SNS・地域メディア：**`ig / social` `289`（Eng `73%`）**、`iida.keizai.biz` `101`（Eng `77%`）、**`iida-uiturn.jp` `54`（Eng `83%`）**
- **行動ハイライト**:
  - 動画視聴が極めて活発：`/web2027/`（`video_start 252` / `56 Users`＝平均 `4.5` 回/人）、`/web2026_archive/`（`video_start 247` / `52 Users`＝平均 `4.8` 回/人・平均滞在 `264s`）、トップ `/`（`video_start 327`, `video_complete 159`, `file_download 194`）。
  - 人気企業ページ：`/c0175/`（ニデックモビリティ：`1,163 PV`, `click 502`）、`/c0146/`（TDK：`535 PV`, `click 178`）、`/c0217/`（三菱電機：`371 PV`, `click 145`）。
- **検出された課題**:
  1. ランディングページ **`/c0031/`（株式会社飯田ボイラー：`234` Sess・Eng `10%`・滞在 `6s`）** および **`/c0080/`（小池建設株式会社：`233` Sess・Eng `18%`・滞在 `10s`）** のみ突出して直帰率が高い（他企業は Eng `75〜84%`）。ページ表示速度・掲載情報量・異常直アクセス有無の点検が必要。
  2. モバイル（`4,665` Sess・Eng `66.0%`・滞在 `98s`）は Desktop（Eng `72.9%`・滞在 `161s`）より滞在が短く、検索〜動画視聴の導線改善余地あり。
- **具体的改善アクション**:
  1. **12/27「ふるさと合同企業説明会2026」連動**: CM・YouTube・Instagram（実績 Eng `73%`）からのリンクに必ず UTM パラメータを付与し、出展 103 社の業種別フィルタ・事前視聴動画プレイリストへ直結させる。
  2. **`iida-uiturn.jp`・`iida.keizai.biz` との相互送客拡大**: 地域移住/経済メディア経由は Eng `77〜83%` と極めて濃いため、UIターン特集記事や説明会告知での送客を強化。
  3. `/c0031/`・`/c0080/` の掲載内容・直帰要因を点検し、動画・募集要項・先輩ボイス等の標準構成を揃える。

### 2-2. `fit-movingeye.co.jp`（有限会社フィット・`459659248` / `G-L5HFG2K82D`）
- **日本国内実測**: `8,600 PV` / `3,687 Users` / `5,117 Sess` / Eng `58.4%` / **平均滞在 `157s`**（後半堅調成長）
- **流入構造（国内）**:
  - BtoB デスクトップ比率 **`82.6%`**（`4,226` Sess・滞在 `165s`）
  - 検索＆専門媒体：`google` `1,760`（Eng `61%`）、`bing` `764`（Eng `68%`）、`yahoo` `275`（Eng `73%`）、**`metoree.com` `159`（Eng `64%`）**、**`chatgpt.com / ai-assistant` `52`（Eng `56%`）**
  - ※旧ドメイン `fit-movingeye.jp / referral` が `423` Sess（Eng `45%`）あり、リダイレクト時の参照元引き継ぎが発生。
- **最重要ボトルネック（データで確定）**:
  - **`/contact/` のフォーム完了率がわずか `9.5%`（ユーザー比 `6.8%`）**：`form_start = 242`（`221 Users`）に対し **`form_submit = 23`（`15 Users`）** と、問い合わせを始めた見込み客の **約 90% が入力途中で離脱** している！
  - **`/Products/fi-series/`（魚眼レンズ FI シリーズ）**: `400 PV`（LP `378` Sess・滞在 `208s`）・**`file_download = 81`（全サイト最大の資料 DL ページ！）** にもかかわらず、Eng `47%` に留まっている（1ページで PDF を見て離脱する構造）。
- **具体的改善アクション**:
  1. **`/contact/` フォームの徹底簡素化（最優先・即効 ROI）**: 必須項目を「会社名・氏名・メール・相談内容」の最小限へ絞り込み、製品名自動引き継ぎ（例：`/contact/?product=fi-series`）・入力補助・エラー表示の即時化を実施。完了率を `9.5% ➔ 25%` へ改善するだけで国内問い合わせが **2.5倍以上** に増加。
  2. **資料 DL（`file_download`）からのリード化導線**: `/Products/fi-series/` の PDF ダウンロード直下に「カスタム仕様・サンプル貸出・見積り相談」の 1 クリック問い合わせ導線を配置。
  3. **GEO（AI 検索最適化）＆ メトリー強化**: すでに `chatgpt.com` から `52` Sess 流入しているため、主要製品（魚眼レンズ FI・マックロン・テレセントリック講座・点滴クリップ）へ `Product` / `FAQPage` 構造化データ（JSON-LD）と明確な仕様比較表を実装。

### 2-3. `丸三建設株式会社`（`368453230` / `G-CLJ4R838D4`）
- **日本国内実測**: `11,460 PV` / `4,765 Users` / `5,322 Sess` / Eng `39.4%` / 平均滞在 `82s`
- **流入構造（国内）**:
  - **自然検索・ブランド参照は極めて健全**：`google` `1,408`（Eng `60%`）、`bing` `347`（Eng `69%`）、`yahoo` `317`（Eng `73%`）、**`cleverlyhome.com / referral` `53`（Eng `74%`）**、`ig / social` `60`（Eng `57%`）。
  - 一方、国内でも `(direct) / (none)` が `3,162` Sess（**Eng `20%`**）と低く、特に `/inquiry/` への直接ランディングが `298` Sess（**Eng `29%`・滞在 `16s`**）あることから、自動営業フォーム巡回・国内データセンター経由ボットも一部混入している。
- **人気ページ（国内）**: `/`（`2,595 PV`）、`/companyprofile/`（`1,614 PV`）、`/inquiry/`（`788 PV`）、`/cleverlyhome_iida/`（`540 PV`, Eng `69%`）、`/cleverlyhome_iida/case/`（`269 PV`, **Eng `74%`・滞在 `90s`**）、`/reform/`（`260 PV`, Eng `74%`）、`/blog/`（`198 PV`, Eng `73%`）。
- **具体的改善アクション**:
  1. **海外ボット遮断（最優先）**: 11月に `3,483 PV`（全体の 78.9%）を占めた中国・香港ボットをサーバー WAF / `.htaccess` / Cloudflare 等で遮断し、サーバー負荷軽減とデータ正常化を実施。
  2. **国内自然検索の底上げ（施工事例 ＆ リフォーム強化）**: 国内 PV は 4月 `2,638` ➔ 11月 `933` へ減少傾向だが、閲覧者の質（自然検索 Eng `60〜73%`・施工事例 `74%`）は非常に高い。`/cleverlyhome_iida/case/`・`/reform/case/`・`/blog/` の月 2〜4 本の定期更新と Instagram（Eng `57%`）からの事例記事リンクを増やす。
  3. **イベント計測（拡張計測＋CV）の有効化**: 現在デフォルトイベントのみのため、GA4 拡張計測（`scroll`, `click`, `form_submit`）を ON にし、問い合わせ完了＆電話タップをキーイベント登録。

---

## 3. GA4 管理画面 整理・スパム除外 実行チェックリスト

現在の `ga4-mcp` は安全のため読み取り専用（`analytics.readonly`）で稼働しているため、以下の整理は [Google Analytics 管理画面](https://analytics.google.com/) で実施してください（所要時間：約 10 分）。

### 3-1. リファラースパム除外（`trafficheap.cc` 他）
手順：**管理 ➔ データ ストリーム ➔ 対象ストリームを選択 ➔ タグ設定を行う ➔ もっと見る ➔ 除外する参照のリスト** へ以下を追加：

| 対象プロパティ | Property ID | 測定 ID | 除外リストへ追加するドメイン |
| :--- | :--- | :--- | :--- |
| `https://iidajob.com - GA4` | `302043640` | `G-CPM4KVNNQD` | `trafficheap.cc` |
| `ILC Supporters - GA4` | `366683665` | `G-T8FVPVPKKP` | `trafficheap.cc` |
| `fit-movingeye.co.jp` | `459659248` | `G-L5HFG2K82D` | `fit-movingeye.jp`（※旧ドメイン転送の自己参照解消） |
| `www.kumashiro.co.jp` | `320753842` | `G-H99PL7YM73` | `garoon.kumashiro.site`（※社内グループウェア経由を外部流入と分けたい場合） |

### 3-2. 0 PV 7 プロパティの実態仕分け ＆ 推奨処置

| Property ID | プロパティ名 | 登録 URL / 期待 ID | 本番実態（2026-11-29 検証済） | 推奨アクション |
| :--- | :--- | :--- | :--- | :--- |
| `324678379` | `https://www.kumashiro.co.jp - GA4` | `http://kumashiro.co.jp` / `G-F01BXB21EN` | 稼働中 `320753842`（`G-H99PL7YM73`）との**完全重複** | **ゴミ箱へ移動（削除安全）** |
| `364394351` | `www.shinshu-cyclocross.com - GA4` | `https://www.shinshu-cyclocross.com` / `G-6FCZV6LWMY` | 本番は稼働中 `294170432`（`G-J21XKJ0DCY`）使用中の**完全重複** | **ゴミ箱へ移動（削除安全）** |
| `386651252` | `椎名レディースクリニック - GA4` | `http://shiina-lc.com` / `G-RWN52SNCQH` | **ドメイン失効・第三者取得済**（中国語カジノサイト化） | **ゴミ箱へ移動（削除安全）** |
| `390604678` | `http://wadasc.ed.iidanet.jp - GA4` | `http://wadasc.ed.iidanet.jp` / `G-7724E89CZH` | 旧学校ドメイン接続不可（閉鎖・統合済） | **ゴミ箱へ移動（削除安全）** |
| `390671464` | `http://marusc.ed.iidanet.jp - GA4` | `http://marusc.ed.iidanet.jp` / `G-4W8W2LQ7GQ` | 旧学校ドメイン接続不可（閉鎖・統合済） | **ゴミ箱へ移動（削除安全）** |
| `324673137` | `recruit.kumashiro.co.jp - GA4` | `https://recruit.kumashiro.co.jp` / `G-06DSV64RFJ` | **本番採用サイト稼働中**（AIOSEO 5.0.5.1・GA4タグ未出力） | **残す ➔ 本番へ `G-06DSV64RFJ` 設置** |
| `391803103` | `http://inadani-kenkyo.com - GA4` | `http://inadani-kenkyo.com` / `G-PTG44YJEQJ` | **本番サイト稼働中**だが廃止済の旧 **`UA-483845-50`** のまま | **残す ➔ 本番タグを `G-PTG44YJEQJ` へ更新** |

### 3-3. プロパティ名称ズレ修正
- **Property ID `375428168`**（現在名：`http://nisijh.ed.iidanet.jp - GA4` / 測定 ID `G-FPJY1QSR23`）：
  - 実態は **`高陵学園 飯田市立上郷小学校`** を計測しているため、**管理 ➔ プロパティの詳細 ➔ プロパティ名** を `飯田市立上郷小学校 - GA4` 等へ改名すると誤認を防げます。

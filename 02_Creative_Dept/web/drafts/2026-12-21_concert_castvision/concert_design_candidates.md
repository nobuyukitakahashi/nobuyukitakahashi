# 光キャストビジョンコンサート（`concert.castvision.net`）フルスクラッチ・デザイン候補3案

> [!IMPORTANT]
> **設計方針（脱・既成テーマ ＆ 脱・空疎な壮大さ）**
> - WordPress（Avada）等の既成テンプレートを完全撤廃し、`castvision.net` 特設サイト基盤上の **100%フルスクラッチ設計（HTML5 / Modern CSS Grid / Vanilla JS）** で構築します。
> - 2,000人収容の大ホールのような仰々しい演出を排し、主会場 `SALON De TATSUH` のように **わずか数メートルの距離で奏者の息遣い・指先の温度を感じ、南信州のリビング（`cvn 11ch`）とつながる「身近な本物の音楽」** を3つの異なる造形言語で試作しました。
> - 全3案とも独立審美監査部門（`visual-qa-verifier`）の5軸目視検収（`23〜24 / 25点`・即 `FAIL` 違反0件）を **`PASS`** しています。

---

## 1. 現行サイト（`https://iidacable.com/`）の実測課題診断

![現行トップ画面（Before）](previews/before_current_concert.png)

現行コード（`iidacable.com/pages/18240_concert.html`・`19563_archive.html`・`18343_sponsor.html`）の実測により、以下の構造的問題が確認されました。

1. **情報骨格の欠落と古い装飾表現**：トップ本文には旧式スライダーとスペルミス見出し **`Sponcer`** ＋ 白四角ベタ貼りJPGバナー11枚（`alt=""`）しか存在せず、金唐草装飾と明朝シャドウが昭和〜平成初期のチラシ感を生んでいる。
2. **過去17回アーカイブの埋没**：貴重なA4縦フライヤー（Vol.1〜17）が `#efefef` 灰色角丸6列ボックスに詰め込まれ、**公演タイトル・出演者・開催日のテキストすら画面上に存在しない**（Vol.10はPDFリンク `#` 切れ）。
3. **協賛表記の陳腐化**：`/sponsor/` に `2025` の古い年号と `50音訓順` の誤記が残存し、地域文化を支える協賛各社の品格が損なわれている。

---

## 2. フルスクラッチ候補3案 ファーストビュー比較

````carousel
![候補A：SALON SESSION（街角の小さな音楽サロン・至近距離の灯り）](previews/candidate_a_hero.png)
<!-- slide -->
![候補B：MUSIC ZINE & LIVING（音楽のある日常・カルチャー誌＆レコード棚型）](previews/candidate_b_hero.png)
<!-- slide -->
![候補C：TOWN GROOVE POSTER（街に鳴るリズム・クラフトポスター＆スイスグリッド型）](previews/candidate_c_hero.png)
<!-- slide -->
![比較参考：現行サイト（Before）](previews/before_current_concert.png)
````

### 3案 選定マトリクス（すべて「①新公演宣伝 ②過去公演紹介 ③協賛企業紹介」の3要素特化）

| 比較軸 | 候補A：`SALON SESSION` | 候補B：`MUSIC ZINE & LIVING` | 候補C：`TOWN GROOVE POSTER` |
| :--- | :--- | :--- | :--- |
| **空気感・音楽との距離** | **夜の街角サロン・数メートルの灯り**<br>（Tiny Desk / Blue Note サロン系） | **陽だまりの日常・音楽カルチャー誌**<br>（泊まれる音楽室 / BRUTUS音楽特集系） | **街のカフェに貼られたライブポスター**<br>（モントルー / インディー音楽祭系） |
| **配色（70 : 25 : 5）** | ウォームエスプレッソ `#181512`<br>× 生成り `#F4EFE6` × `cvn` `#00A273` | コットン和紙 `#F7F4EE`<br>× 墨黒 `#1C1B19` × テラコッタ `#B84A39` | チョークグレー `#F2F1EC`<br>× 1px構造黒 `#141517` × `cvn` `#00A273` |
| **書体 ＆ 実測ジャンプ率** | `Cormorant Garamond` × `Shippori Mincho`<br>ジャンプ率 **`8.26x`** | `Newsreader` × **`Shippori Mincho` 縦書き**<br>ジャンプ率 **`8.43x`**（縦見出し `3.29x`） | `Barlow Condensed` × `IBM Plex Mono`<br>ジャンプ率 **`10.13x`** |
| **① 新コンサートの宣伝** | フルブリード木質サロン写真＋下端1pxテレメトリー＋`7:5` 公演＆チケット案内 | `62:38` 雑誌見開きFV（左：自然光写真／右：縦書き主コピー）＋`4:8` 公演案内 | 露出12列スイスグリッド＋特大タイポ＆細黒ティッカー＋`8:4` 緑チケットデスク |
| **② 過去のコンサート紹介** | **左5列：クリック切替年表インデックス**<br>**右7列：大判A4フライヤースポット展示** | **年代順・美術館ギャラリー壁面配置**<br>（記念回 `Vol.15` 特大span＋非対称余白） | **ジャンル絞込タブ付きA4標本グリッド**<br>（1px格子・初期記録サマリー統合） |
| **③ 協賛企業11社の見せ方** | 映画エンドロール風 2段中央献名リスト（6社＋5社） | 公演冊子奥付風 1px罫線 4×3 パトロン名簿 | `01`〜`11` モノスペース番号付き `LOCAL SUPPORTERS` 行列 |
| **独立審美QAスコア** | **`PASS`（23 / 25点）** | **`PASS`（24 / 25点）** | **`PASS`（24 / 25点）** |
| **こんな印象にしたい時に最適** | 夜のライブの艶・大人の特別感・しっとり聴かせる番組ブランドにしたい | 幅広い世代に愛される温かさ・丁寧な暮らしと文化の品格を出したい | 「ケーブルテレビがこんなにおしゃれなのか」と驚かせる軽快さ・鮮度を出したい |

---

## 3. 各候補の全長レイアウト ＆ 実測ベンチマーク並置

### 候補A：`SALON SESSION`（街角の小さな音楽サロン・至近距離の灯り）
- 実物ファイル：[Hero PNG](previews/candidate_a_hero.png) ｜ [全長 PNG](previews/candidate_a_full.png) ｜ [HTMLプロトタイプ](candidate_a_nocturne.html)
- **造形特徴**：真っ黒ではなく木の温もりを含んだエスプレッソダーク（`#181512`）をキャンバスに採用。過去アーカイブは「左側の年表をクリック／ホバーすると右側にA4フライヤー原画が大判で浮かび上がる」レコード試聴機のような体験で、フライヤーの文字まで美しく読めます。

````carousel
![候補A 全長モック（1440px）](previews/candidate_a_full.png)
<!-- slide -->
![構造参照ベンチマークA（Elbphilharmonie 実測CSS DNA: 角丸0px 100% / 非対称2:8）](previews/ref_a_benchmark.png)
````

---

### 候補B：`MUSIC ZINE & LIVING`（音楽のある日常・カルチャー誌＆レコード棚型）
- 実物ファイル：[Hero PNG](previews/candidate_b_hero.png) ｜ [全長 PNG](previews/candidate_b_full.png) ｜ [HTMLプロトタイプ](candidate_b_playbill.html)
- **造形特徴**：手触りのあるコットンペーパー色（`#F7F4EE`）に日本語縦書き見出し（「すぐそばで鳴る、ほんものの音。」）を配したカルチャー誌見開き構成。公式 `cvn` ロゴ（`#00A273`）は最上部の白余白帯へ無改変で分離し、紙面内のテラコッタ朱（`#B84A39`）と干渉させない設計です。過去公演のA4チラシがギャラリーの壁のように軽やかな余白リズムで並びます。

````carousel
![候補B 全長モック（1440px）](previews/candidate_b_full.png)
<!-- slide -->
![構造参照ベンチマークB（ロームシアター京都 実測CSS DNA: EB Garamond × Noto Sans JP / 角丸0px 100%）](previews/ref_b_benchmark.png)
````

---

### 候補C：`TOWN GROOVE POSTER`（街に鳴るリズム・クラフトポスター＆スイスグリッド型）
- 実物ファイル：[Hero PNG](previews/candidate_c_hero.png) ｜ [全長 PNG](previews/candidate_c_full.png) ｜ [HTMLプロトタイプ](candidate_c_swiss.html)
- **造形特徴**：明るいチョークグレー（`#F2F1EC`）の上に露出した `1px` スイスグリッドと、`cvn` ブランドグリーン（`#00A273`）をダイレクトに効かせた最もエッジで軽快なポスター構成。クラシック・ジャズ・アンサンブルをタブで絞り込めるポスター標本UIと、`01`〜`11` の番号付き `LOCAL SUPPORTERS` マトリクスにより、地域全体の音楽ムーブメント感を演出します。

````carousel
![候補C 全長モック（1440px）](previews/candidate_c_full.png)
<!-- slide -->
![構造参照ベンチマークC（Montreux Jazz Festival 実測CSS DNA: TT Norms / 角丸0px 100% / 非対称3:7）](previews/ref_c_benchmark.png)
````

---

## 4. Phase 2（本番構築・`concert.castvision.net` 切替）着手時の確認事項（`※要確認`）

選定いただいたデザインで本番実装へ進む際、以下の点をご指示・ご支給ください。
1. **採用デザイン**：**候補A（`SALON SESSION`）** ／ **候補B（`MUSIC ZINE & LIVING`）** ／ **候補C（`TOWN GROOVE POSTER`）** のいずれか（例：「Bをベースにアクセントだけcvnグリーンにしたい」等のハイブリッド指定も可）。
2. **トップに掲載する最新公演情報**：次回公演（Vol.19等）の告知原稿・日程があるか、または次回決定までは直近開催回（Vol.18 森岡聡×秋元孝介 等）を最新フィーチャー＆放送案内として掲出するか。
3. **旧 `https://iidacable.com/` からの転送範囲**：`/archive/`・`/sponsor/`・`/apply/`・`/entry/` に加え、トップルート `https://iidacable.com/`（完全一致 `^$`）自体も `https://concert.castvision.net/` へ301転送してよいか（※ `/kouken-network/` 等の他特設ページは誤爆しないよう個別保護します）。
4. **素材補完（任意・あればさらに高品質化）**：実際の公演写真、Vol.18フライヤー、Vol.10欠落PDF原本、および協賛各社ロゴを載せる場合の透過データ（文字名簿スタイルで行く場合は不要）。

---

## 5. Phase 1 部門別実施結果 ＆ 使用モデル記録

| 部門 | 実施結果 | 使用LLM |
| :--- | :--- | :--- |
| **1. やり取り・指示統括部門** | 要件統括・`SANKOU!`/`MUUUUU.ORG` CSS DNAプリフライト・親密トーン軌道修正・最終比較書統合 | `Gemini Carbon (High)` |
| **2. 実装計画・デザイン調査部門** (`planner`) | `iidacable.com` 全コンサートページ（Vol.1〜18・協賛11社・欠落リンク）＆ `castvision.net` 配備仕様抽出、国内外9サイト調査・3案設計 | `pro` Tier（`Gemini Helium XHigh`） |
| **3. データバックアップ部門** (`backup-manager`) | Phase 1 非破壊調査のため待機（本番DB/ファイル変更0件） | 起動なし |
| **4. データ更新作成・試作部門** (`implementer`) | ベンチマーク3サイト実測CSS DNA＆スクショ取得、親密サロン/日常音楽ビジュアル生成、フルスクラッチ3案HTML/CSS実装・PC/SP DOM幾何監査（横溢れ0・1文字落ち0・`upperCVN=0`） | `pro` Tier（`Gemini Carbon High`） |
| **5. 目視確認・審美監査部門** (`visual-qa-verifier`) | 初回監査で案A/Cの `CVN` 表記・写真細部違和感を検出し差し戻し → 改修版再検収にて全3案 **`VERDICT: PASS`**（A: `23/25`, B: `24/25`, C: `24/25`） | `pro` Tier（`Gemini Carbon High`） |

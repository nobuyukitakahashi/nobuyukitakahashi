# 最終納品パッケージ：株式会社cvn 公式サイト（`castvision.net`）トップページ刷新・別骨格プロトタイプ3案

- **納品日**: 2026年12月22日
- **ジャンル**: `web`
- **格納場所**: `04_Delivery_Dept/outputs/web/2026-12-22_castvision_corporate/`
- **QA検証**: `PASS`（独立 `qa-verifier` 5軸審美ルーブリック：候補A `23/25`・候補B `23/25`・候補C `23/25`、`verify_layout_geometry.py` `web`／`editorial` 両モード `0 errors, 0 warnings`、6幅条件 `1440/1425/768/753/390/375px` 全行1文字落ち・横スクロール・WCAG AA違反 `0件`）
- **法務審査**: `SKIPPED（自社グループ公式サイトデザインプロトタイプ試作・実在公式料金＆表記整合確認済）`
- **同梱ファイル**:
  - `output_20261222_castvision_corporate_full.md`（本統合納品ドキュメント）
  - `index.html`（3案ワンクリック切替・PC/Tablet/Mobileビューポート比較ビューア）
  - `candidate_a_clean_bento.html`（候補A：Clean Bento Mosaic & Live 3s Bundle Simulator）
  - `candidate_b_showcase_stage.html`（候補B：`100svh` 4-Layer Z-Parallax Showcase Stage & Overlay Drawer）
  - `candidate_c_swiss_concierge.html`（候補C：Swiss `1px` Hairline `0px` Sharp Grid & Left `34%` Sticky Concierge 2-Pane）
  - `DESIGN_SPEC.md` / `design_spec.json`（デザイントークン・設計仕様書）
  - `assets/`（公式ベクターロゴ3種 ＋ Nano Banana 3 `gpt26-dense` 高精細ビジュアル＆RGBA完全透過前景アセット6点）
  - `previews/`（現行サイト Before vs 別骨格3案 After 並置比較ボード3点：PC FV・PC主要セクション・Mobile `390×844`）

---

## Part 1. 完成コンテンツ本編・制作仕様

### 1. 共通デザインシステム（`70 : 25 : 5` ＆ WCAG 2.1 AA 完全適合）
2026年5月のCI刷新で導入された公式プライマリーカラー `#00A273`（CMYK `C90 M0 Y70 K0`）と極太ラウンドジオメトリックロゴ `cvn` の造形言語をサイト全体の単一トークンへ昇華し、旧サイトに残存していた10色乱立・ベビーピンク背景（`#FCE9EB`）・袋文字チラシバナー・外部 `<iframe>` 空白（約 `600px`）・固定ヘッダー `153px` 圧迫・モバイル `width=1240` 右見切れを一掃しました。

- **Base (`70%`)**: ピュアホワイト `#FFFFFF` ＆ ミストオフホワイト `#F5F8F7`
- **Main / Ink (`25%`)**: ディープフォレスト `#10241F`（対白 `16.23:1`）＆ ミュートスレート `#4F635D`（対白 `6.41:1`）
- **Accent (`5%`)**: 公式エメラルド `#00A273`（ダーク背景・象徴アクセント）＆ 白抜き文字CTA専用ディープエメラルド `#006B4B`（対白 `6.54:1` AA/AAA適合）
- **タイポグラフィ**: 欧文・金額数値 `Plus Jakarta Sans`（`600/700/800`, `tabular-nums`）× 和文 `Noto Sans JP`（`400/500/700`）

### 2. 別骨格プロトタイプ3案のアーキテクチャ比較

| 候補 | ファイル名 | 参考系譜・画面骨格 | 主な獲得・UIメカニクス | QAスコア |
| :--- | :--- | :--- | :--- | :---: |
| **候補A** | `candidate_a_clean_bento.html` | Webflow `Nashville` / `Axiom` 系譜<br>`76px` 1段ヘッダー ＋ `58:42` 非対称Hero ＋ 12col シームレスBento | FV右カラムで即座に光10G/1G×プラスモバイル（3GB/10GB/30GB×1〜2台）を試算できるライブシミュレーター、ダーク反転モバイルセル、11chネイティブシアター帯。 | **23 / 25**<br>(`PASS`) |
| **候補B** | `candidate_b_showcase_stage.html` | Slider Revolution / `fullscreen-showcase` 系譜<br>`100svh` 1画面完結・Z軸4層パララックスステージ | ①背景空間＋②背面特大タイポ（`10G FIBER` / `+MOBILE` / `11ch LIVE`）＋③RGBA透過前景カットアウト＋④四隅HUD＆右64px反対極予告スリット。斜めマスク遷移＋右スライドイン統合ドロワー。 | **23 / 25**<br>(`PASS`) |
| **候補C** | `candidate_c_swiss_concierge.html` | `Obys` Swiss Grid / `Studio.Drop` 系譜<br>角丸 `0px` 完全統一 × `34% Sticky : 66% Stream` 2ペイン | 左34%に顧客3ステータス切替・クイックセット割試算・フリーコール＆申込CTAが常時固定伴走。右66%にジャンプ率 `5.0x` 超のナンバリングストリームを展開。 | **23 / 25**<br>(`PASS`) |

---

## Part 3. 調査ファクト＆出典サマリー

事前実測監査レポート（[`01_Research_Dept/reports/report_20261222_castvision_design_refinement_proposal.md`](../../../../01_Research_Dept/reports/report_20261222_castvision_design_refinement_proposal.md)）および現行公式サイト（`https://castvision.net/`・`https://program.castvision.net/`）から裏付け確認した以下の公式ファクトのみを使用しています。

- **企業・拠点情報**:
  - 社名：株式会社cvn（株式会社シーブイエヌ / `cast vision network`）
  - 本社所在地：`〒395-0823 長野県飯田市松尾明7590番地1`
  - キャストビジョンセンター：`〒395-0041 長野県飯田市中央通り2-6 NTT飯田ビル1F`
  - 安心スマートセンター（対面スマホ相談窓口）：`長野県飯田市本町 トップヒルズ本町1F`（営業時間 `9:30〜18:00` / 定休日：毎週火曜・祝日・年末年始 / 市営駐車場2時間無料）
  - フリーコール：`0800-800-2794`（受付時間 `9:00〜17:00`）
- **公式料金・セット割データ（税込）**:
  - **いい-NET光 10G（最大概ね10Gbps・プロバイダ込）**: ご利用開始1年間 月額 `5,940円〜`（2年目以降 通常月額 `7,150円〜`）
  - **いい-NET光 Gファミリー（1Gbps）**: 月額 `4,730円` ＋ プロバイダ `660円〜`
  - **光キャストTV**: シンプル 月額 `2,090円` ／ サテライト 月額 `3,300円`
  - **cvnプラスモバイル（音声付きSIM・ドコモ回線・ギガ繰越対応・最大2台適用）**: 3サービス（光キャストTV＋いい-NET光＋プロバイダ）セット時 **3GB `550円/月`**・**10GB `1,650円/月`**・**30GB `2,750円/月`**
- **公式キャンペーン特典**:
  - CV割（他社乗換＋光＋TV同時加入）：月額 `1,595円（税込）× 24ヶ月間減額`（高森町用CV割・天龍村/高森町限定取次手数料減額あり）
  - 光回線基本工事費：最大 `22,000円（税込）減額`
  - テレビ宅内基本工事費：最大 `24,200円（税込）減額`
  - 他社契約解除料相当額：最大 `10,000円還元`

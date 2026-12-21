# 光キャストビジョンコンサート（`concert.castvision.net`）新デザイン候補3案 ＆ 案1×案3合体版（`AC-v2`）

> [!TIP]
> **【最新】案1（A-v2）× 案3（C-v2）合体プロトタイプ（`AC-v2：CHAMBER STAGE × LIVE POSTER REEL`）完成**
> - **実動HTMLプロトタイプ**：[v2_ac_hybrid.html](v2_ac_hybrid.html)（独立審美QA Round 3 **`VERDICT: PASS`（23 / 25点・全軸4〜5点・違反0件）**）
> - **明暗交互スイッチ（Dark ⇄ Light）**：案1のエスプレッソ暗室サロン（`#14100D` / `#111214`）と案3の明色ギャラリー紙面（`#EAEAE4`）がスライドごとに斜めポリゴンシャッターで切り替わり、上部1pxグリッドトップバー・中央Z軸X-Ray 3層舞台・下端A4フライヤー9枚リールが完全同期。右端 `64px` 予告縦スリットには常に**次スライドの反対極空間**が覗きます。
> - **スライドショー操作ボタン完全0個**：`<` `>` `▶` `❚❚` `→` ドット等のコントロールボタンを100%排除し、下端A4フライヤーリール・右端反対極スリット・ドラッグ／スワイプ・自動進行（1pxシーム進行線）のみで操作できます。
> - **プレビュー画像**：[Slide 01 Dark](previews/v2/v2_ac_s01_hero.png) ｜ [Slide 02 Light](previews/v2/v2_ac_s02_switched.png) ｜ [Slide 03 Dark Jazz](previews/v2/v2_ac_s03_switched.png) ｜ [Slide 04 Light](previews/v2/v2_ac_s04_switched.png) ｜ [斜めシャッター遷移途中](previews/v2/v2_ac_shutter_mid.png) ｜ [A4拡大Dialog](previews/v2/v2_ac_dialog.png) ｜ [Mobile Dark](previews/v2/v2_ac_mobile_dark.png) ｜ [Mobile Light](previews/v2/v2_ac_mobile_light.png) ｜ [全長](previews/v2/v2_ac_full.png)

![合体版 AC-v2 Slide 01（暗室サロン × 右端明室予告スリット × 下端A4リール）](previews/v2/v2_ac_s01_hero.png)
![合体版 AC-v2 Slide 02（明色ギャラリー反転 × 右端暗室予告スリット × X-Rayチェロ交差）](previews/v2/v2_ac_s02_switched.png)

> [!IMPORTANT]
> **設計方針（v2：Slider Revolution ハイエンドショーケース級 `100svh` 多層スライドショーUI）**
> - **WordPress 不使用の100%フルスクラッチ独立特設サイト**（HTML5 / Modern CSS Grid Stack / Vanilla JS）。
> - 前回の平面的な縦スクロールLP 3案を廃し、**トップページ上部を `100svh`（1ページ完全占有）の Z軸4層パララックス・スライドショー**（`①空間背景 ➔ ②背面超巨大タイポグラフィ ➔ ③有機シルエット透過切り抜き奏者 ➔ ④四隅固定ミニマルHUD`）へ全面刷新しました。
> - スライドショーの下へスクロール（またはHUDボタンをクリック）すると、同一の世界観のまま **①次回/注目公演詳細＆予約導線、②過去18回フライヤーアーカイブ（実在A4チラシ8枚無トリミング＋`<dialog>` 拡大ライトボックス）、③地域協賛11社クレジット** へシームレスにアクセスできます。
> - 全3案とも独立審美監査部門（`visual-qa-verifier`）による全19画面の厳格検収（**`22〜24 / 25点`・即 `FAIL` 違反0件**）を **`PASS`** しています。

---

## 1. 新3案（v2）ファーストビュー＆スライド遷移比較

| 比較軸 | 候補A-v2：`CHAMBER STAGE 3D` | 候補B-v2：`DUAL BEAT SPLIT` | 候補C-v2：`POSTER REEL & ARCHIVE` |
| :--- | :--- | :--- | :--- |
| **画面骨格・UI型** | **暗室サロン・3Dシャッター舞台型**<br>（フルブリード多層 × 右端 `68px` 次スライドチラ見せスライバー） | **非対称 `58:42` 逆方向スプリット＆境界越境型**<br>（左暗室ステージ × 右和紙エディトリアル × 右下ミニ次プレビュー） | **特大2行ポスター × 下端常設A4フライヤーリール連動型**<br>（露出1pxスイスグリッド × Slide 03 ジャズ黒白反転） |
| **Z軸レイヤー交差** | 背面斜体アウトライン英字（`276px`）の手前に透過奏者が90svhスケールで立体突出 | 背面巨大数字（`330px`）の手前に奏者が立ち、**楽器・弓先が `58:42` 境界線を和紙側へ物理越境** | **Duotone X-Ray 3層交差**（背面塗り特大文字 `236px` ➔ 透過奏者 ➔ 前面1.5px極細輪郭ゴースト） |
| **切替トランジション** | 斜めポリゴン `clip-path` シャッターワイプ ＋ 3層時間差Z奥行き移動 | **左58%ビジュアル（下→上↑）× 右42%和紙タイポ（上→下↓）の逆方向カウンタースライド** | 背景水平ワイプ ＋ **上下2行タイポの左右逆方向スクラブ** ＋ リールからの奏者ライズ＆黒白反転 |
| **配色（70 : 25 : 5）** | エスプレッソ暗室 `#14100D`<br>× 生成り `#F3ECE0` × `cvn` `#00A273` | 和紙 `#F4F0E8` ＆ 深炭 `#18191C`<br>× 墨 `#18191C` × 朱漆 `#B83B28` | ポスター白灰 `#EAEAE4`（S03 `#111214` 反転）<br>× 印刷黒 `#111214` × `cvn` `#00A273` |
| **独立審美QAスコア** | **`PASS`（24 / 25点）** | **`PASS`（23 / 25点）** | **`PASS`（22 / 25点）** |
| **HTMLプロトタイプ** | [v2_a_chamber_stage.html](v2_a_chamber_stage.html) | [v2_b_dual_split.html](v2_b_dual_split.html) | [v2_c_poster_reel.html](v2_c_poster_reel.html) |

---

## 2. 候補A-v2：`CHAMBER STAGE 3D`（暗室サロン3Dステージ × 右端スライバー予告）
- **実物ファイル**：[HTMLプロトタイプ](v2_a_chamber_stage.html) ｜ [Slide 01](previews/v2/v2_a_s01_hero.png) ｜ [Slide 02](previews/v2/v2_a_s02_switched.png) ｜ [Slide 03](previews/v2/v2_a_s03_switched.png) ｜ [Slide 04](previews/v2/v2_a_s04_switched.png) ｜ [Mobile](previews/v2/v2_a_mobile.png) ｜ [全長](previews/v2/v2_a_full.png)
- **特徴**：木の温もりを含んだ暗室サロン空間に `Salon 18` / `11ch Live` / `Soul Jazz` の巨大斜体ストロークが浮かび、その手前に透過切り抜きの奏者（ヴァイオリン・チェロ・サックス・フルート）がスポットライトを浴びて立ち上がります。右端68pxのスリットから常に次のスライドが覗き、クリックやドラッグで斜めシャッター遷移が走ります。

![候補A-v2 Slide 01](previews/v2/v2_a_s01_hero.png)
![候補A-v2 Slide 02](previews/v2/v2_a_s02_switched.png)

---

## 3. 候補B-v2：`DUAL BEAT SPLIT`（58:42 逆方向スプリット × 境界線越境シルエット）
- **実物ファイル**：[HTMLプロトタイプ](v2_b_dual_split.html) ｜ [Slide 01](previews/v2/v2_b_s01_hero.png) ｜ [Slide 02](previews/v2/v2_b_s02_switched.png) ｜ [Slide 03](previews/v2/v2_b_s03_switched.png) ｜ [Slide 04](previews/v2/v2_b_s04_switched.png) ｜ [Mobile](previews/v2/v2_b_mobile.png) ｜ [全長](previews/v2/v2_b_full.png)
- **特徴**：Slider Revolution の人気ショーケース構造である「左右非対称・上下逆方向カウンタースライド（左が下→上、右が上→下へ動いて噛み合う）」を採用。さらに透過切り抜き奏者の楽器先端・弓が `58:42` の分割境界を物理的にまたいで右側の和紙紙面へ飛び出し、背後の特大数字（`18` / `11` / `17` / `16`）と立体交差します。

![候補B-v2 Slide 01](previews/v2/v2_b_s01_hero.png)
![候補B-v2 Slide 02](previews/v2/v2_b_s02_switched.png)

---

## 4. 候補C-v2：`POSTER REEL & ARCHIVE`（特大2行タイポ × 下端常設A4フライヤーリール連動）
- **実物ファイル**：[HTMLプロトタイプ](v2_c_poster_reel.html) ｜ [Slide 01](previews/v2/v2_c_s01_hero.png) ｜ [Slide 02](previews/v2/v2_c_s02_switched.png) ｜ [Slide 03 ダーク反転](previews/v2/v2_c_s03_switched.png) ｜ [Slide 04](previews/v2/v2_c_s04_switched.png) ｜ [Mobile](previews/v2/v2_c_mobile.png) ｜ [全長](previews/v2/v2_c_full.png)
- **特徴**：全幅を貫く2行の超特大コンデンスドタイポ（上下行が左右逆方向からスクラブ進入）と中央奏者の **Duotone X-Ray レイヤー交差**、そして画面下端に常設された **実在A4フライヤー9枚（Vol.18〜10）のライブ・フィルムストリップ** が連動する最もエッジの効いたショーケース。Slide 03（`SOUL / JAZZ 17`）ではステージ全体が白から漆黒へダイナミックに反転します。

![候補C-v2 Slide 01](previews/v2/v2_c_s01_hero.png)
![候補C-v2 Slide 03 反転](previews/v2/v2_c_s03_switched.png)

---

## 5. Phase 2（本番構築・`concert.castvision.net` 公開）着手時の確認事項（`※要確認`）
1. **採用案の選定**：**候補A-v2（`CHAMBER STAGE 3D`）** ／ **候補B-v2（`DUAL BEAT SPLIT`）** ／ **候補C-v2（`POSTER REEL & ARCHIVE`）** のいずれか（ハイブリッド調整も可）。
2. **最新公演（Vol.18 / Vol.19）の掲載内容**：次回公演の確定原稿があるか、または直近実績・放送案内をベースに掲載するか。
3. **旧 `https://iidacable.com/` からの301転送範囲**：コンサート関連ページおよびトップルート（他特設ページ除外）の `https://concert.castvision.net/` への転送可否。
4. **未収録フライヤー原本（任意）**：`Vol.01〜09`・`Vol.18` のチラシ画像またはPDF原本があれば追加収録可能（未支給でもタイポグラフィ・カタログ行として破綻なく稼働します）。

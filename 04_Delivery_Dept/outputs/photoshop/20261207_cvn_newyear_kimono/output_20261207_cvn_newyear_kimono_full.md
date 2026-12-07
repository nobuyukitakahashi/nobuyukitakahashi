# 最終納品パッケージ：株式会社CVN 年末年始宣伝広告用 お正月着物＆門松CGイラスト PSD（あいりん・熊谷愛理）

- **納品日**: 2026年12月07日
- **ジャンル**: `photoshop`
- **格納場所**: `04_Delivery_Dept/outputs/photoshop/20261207_cvn_newyear_kimono/`
- **QA検証**: `PASS`（`6000 × 3000 px`・`72 dpi`・CMYK 8bit `Japan Color 2001 Coated`・紙白 `C:0 M:0 Y:0 K:0`・5ch透過3要素分離レイヤー・和装「右前」着付け・透過マスク境界すべて合格）
- **法務審査**: `SKIPPED（通常案件）`
- **同梱ファイル**:
  - 統合マスター納品書：[`output_20261207_cvn_newyear_kimono_full.md`](output_20261207_cvn_newyear_kimono_full.md)
  - Adobe Photoshop 印刷入稿用 CMYK マスター PSD（通常版・単一正本）：[`airin_kumagai_newyear_cmyk.psd`](airin_kumagai_newyear_cmyk.psd)
  - Adobe Photoshop 印刷入稿用 CMYK マスター PSD（高彩度バランス版・単一正本）：[`airin_kumagai_newyear_cmyk_vivid.psd`](airin_kumagai_newyear_cmyk_vivid.psd)
  - 確認用プレビュー画像（通常版 JPG）：[`airin_kumagai_newyear_preview.jpg`](airin_kumagai_newyear_preview.jpg)
  - 確認用プレビュー画像（高彩度バランス版 JPG）：[`airin_kumagai_newyear_vivid_preview.jpg`](airin_kumagai_newyear_vivid_preview.jpg)
- **クライアント実務用フォルダ同時出力先**:
  - 通常版：`C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm\airin_kumagai_newyear_cmyk.psd`
  - 高彩度バランス版：`C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm\airin_kumagai_newyear_cmyk_vivid.psd`

---

## Part 1. 完成コンテンツ本編・制作仕様

### 1. 案件概要
- **クライアント / 用途**: 株式会社CVN（飯田ケーブルテレビ / ICTV）ヨシザワ印刷 年末折込広告（W123×H87mm枠）
- **番組・対象キャラクター**: 「あいりんの教えてあげる」バーチャルキャラクター「あいりん」・番組アシスタント「熊谷愛理」＋中央「門松」3DCG

### 2. 出力PSDファイル技術仕様
| 項目 | 仕様・実測値 |
| :--- | :--- |
| ファイル名 | `airin_kumagai_newyear_cmyk.psd` |
| ピクセル寸法 / 解像度 | `6000 × 3000 px` / `72 dpi`（元ファイル `airin_kumagai.psd` と完全同一ピクセル寸法・解像度） |
| カラーモード / ビット深度 | `CMYK カラー` / `8 bit`（5ch透過対応） |
| カラープロファイル | `Japan Color 2001 Coated` |
| 背景紙白 | `べた塗り 1`（CMYK `C:0 M:0 Y:0 K:0` 純白背景レイヤー：非表示化で完全背景透過に対応） |

### 3. レイヤー階層（非破壊・個別編集対応）
#### 通常版（`airin_kumagai_newyear_cmyk.psd`）
1. `キャラクター_正月着物_CG`（LayerSet / 通常モード）
   - `CMYK発色補正`（色相・彩度 調整レイヤー：CMYK変換時の彩度沈みを非破壊補正）
   - `あいりん_着物`（透過切り抜き済み：`bounds [943, 237, 2586, 2858]`）
   - `熊谷愛理_着物`（透過切り抜き済み：`bounds [3773, 327, 5056, 2858]`）
   - `門松_CG`（透過切り抜き済み：`bounds [2593, 1336, 3635, 2858]`）
2. `べた塗り 1`（CMYK `C:0 M:0 Y:0 K:0` 純白背景レイヤー）

#### 高彩度バランス版（`airin_kumagai_newyear_cmyk_vivid.psd`）
- 各要素ごとに非破壊クリッピング調整レイヤー（明るさ・コントラスト＋色相・彩度）を分離適用し、肌色の透明感と背景紙白（`C:0 M:0 Y:0 K:0`）を維持したまま全体の華やかさと左右の色彩密度を均衡化：
  - **あいりん**: `あいりん_彩度アップ`（彩度 `+42` / 明度 `-2`）＋ `あいりん_発色コントラスト`（明るさ `-11` / コントラスト `+18`）※有彩色平均彩度 相対 `+45.1%` 向上
  - **熊谷愛理**: `熊谷愛理_彩度アップ`（彩度 `+26`）＋ `熊谷愛理_発色コントラスト`（明るさ `-5` / コントラスト `+12`）※有彩色平均彩度 相対 `+25.7%` 向上
  - **門松**: `門松_彩度バランス`（彩度 `+20`）＋ `門松_発色コントラスト`（明るさ `-3` / コントラスト `+8`）※有彩色平均彩度 相対 `+8.6%` 向上

### 4. デザイン・和装仕様
- **あいりん（左）**: 3DCGデフォルメフィギュア質感・顔立ち（左頬ピンクハート、`ω`口、白い羽耳飾り）を維持し、ピンク×白×金の振袖（正しい「右前」着付け）、和風ツインお団子＋つまみ細工・水引髪飾り、飾り羽子板へ変更。
- **門松（中央）**: 2体の3DCGフィギュアと同一のマットクレイ／レジン質感・ハイキー照明による青竹・松・紅白梅・金扇・水引・菰巻きの門松CGを配置。
- **熊谷愛理（右）**: 3DCGデフォルメフィギュア質感・顔立ち・右手の案内ポーズを維持し、水色×紺×紅白椿・金模様の振袖（正しい「右前」着付け）、茶髪ロングを活かした和装ハーフアップ＋つまみ細工髪飾りへ変更。

### 5. 再現・監査アセット保全（`02_Creative_Dept/photoshop/drafts/20261207_cvn_newyear_kimono/`）
- 大容量中間バイナリ（`work_rgb_layered.psd`, `gen_*.png`, `ref_*.png`）および `final_outputs/20261207_cvn_newyear_kimono/` 内の重複ファイルは単一正本原則に基づき整理済み。
- 生成マニフェスト（`generation_manifest.json`：`gemini-nano-banana-2.1` 3:4 2K生成ID記録）、構築スクリプト（`*.py`, `*.jsx`）、軽量監査シート（`audit_cmyk_final_white.jpg`, `audit_cmyk_final_darkmask.jpg`）のみを保全。

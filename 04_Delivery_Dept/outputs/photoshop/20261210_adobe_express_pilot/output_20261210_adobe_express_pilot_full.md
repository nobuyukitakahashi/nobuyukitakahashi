# 最終納品パッケージ：Adobe Express × AGY 3層ハイブリッドブリッジ 実機パイロットバナー制作（空間と幾何学の設計美学）

- **納品日**: 2026年12月10日
- **ジャンル**: `photoshop`
- **格納場所**: `04_Delivery_Dept/outputs/photoshop/20261210_adobe_express_pilot/`
- **QA検証**: `PASS`（独立 `qa-verifier` 検収合格：`pilot_banner.png` `1080×1080` RGBA PNG、外枠左右余白 `76px/76px`・下部フッター左右余白 `80px/80px` 完全対称、`pilot_hero.png` `1344×756` `gemini-nano-banana-3` 生成・GPT-Image 2.6+ 緻密性基準適合、`text_updates.json` 定義の全5テキスト要素［`SourceHanSansJP-Bold` / `Regular`］の文字崩れ・見切れゼロ、`createRenditions` 直接書き出し）
- **法務審査**: `SKIPPED（社内基盤パイロット実証案件）`
- **同梱ファイル**:
  - 統合マスター納品書：[`output_20261210_adobe_express_pilot_full.md`](output_20261210_adobe_express_pilot_full.md)
  - 最終書き出しバナー画像（`1080×1080` RGBA PNG）：[`pilot_banner.png`](pilot_banner.png)
  - AI生成ヒーロー原画（`1344×756`）：[`pilot_hero.png`](pilot_hero.png)
  - テキストスロット更新定義マニフェスト：[`text_updates.json`](text_updates.json)

---

## Part 1. 完成コンテンツ本編・制作仕様

### 1. 画像・レイアウト技術仕様（独立QA実測値）
| 項目 | 仕様・実測値 |
| :--- | :--- |
| 完成バナー（`pilot_banner.png`） | `1080 × 1080 px` / RGBA PNG（Adobe Express `createRenditions` 直接書き出し） |
| 対称余白計測 | 外枠左右余白 `76px / 76px`（完全対称）・下部フッター左右余白 `80px / 80px`（完全対称） |
| ヒーロー原画（`pilot_hero.png`） | `1344 × 756 px` / `gemini-nano-banana-3` 生成（GPT-Image 2.6+ 緻密性基準適合） |
| 文字品質検収 | 全5テキスト要素（`SourceHanSansJP-Bold` / `SourceHanSansJP-Regular`）の文字崩れ・見切れゼロ |

### 2. テキスト要素定義（`text_updates.json` 準拠）
| スロット | 表示テキスト | フォント（PostScript名） | サイズ | カラー | 座標 `(x, y)` |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `SLOT_0` | `ARCHITECTURAL & EDITORIAL DESIGN 2026` | `SourceHanSansJP-Bold` | `22` | `#8C6D3F` | `(80, 64)` |
| `SLOT_1` | `空間と幾何学の設計美学` | `SourceHanSansJP-Bold` | `56` | `#0F172A` | `(80, 108)` |
| `SLOT_2` | `四季の庭園と木造モダニズムを紐解く特別企画展` | `SourceHanSansJP-Bold` | `30` | `#1E293B` | `(80, 782)` |
| `SLOT_3` | `2026 SPRING EXHIBITION  |  TOKYO DESIGN GALLERY` | `SourceHanSansJP-Bold` | `25` | `#F8FAFC` | `(116, 892)` |
| `SLOT_4` | `Adobe Express × AGY 3-Layer Hybrid Bridge 実機パイロット制作` | `SourceHanSansJP-Regular` | `21` | `#CBD5E1` | `(116, 942)` |

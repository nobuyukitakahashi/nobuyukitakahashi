---
name: design-system
description: 印刷(A4 PDF)・Web・SVG図版分離トークン基盤と幾何計測組版パイプライン。
---

# ジャンル別デザインシステム ＆ Gemini 3段制作パイプライン (`/design-system`)

Gemini 3段構成（`Carbon` / `Neon` / `Hydrogen`）でプロ品質の組版・Web・図版を決定論的に制作する **Just-In-Time（1ジャンル限定ロード）** スキル。詳細CLI引数・5軸採点基準は [`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md) を参照。

## 1. ジャンル判定（該当する1リファレンスのみロード・異ジャンル混入禁止）
| 制作対象 | ロードするリファレンス（1つのみ） | 初期プリセット |
| :--- | :--- | :--- |
| **A4/B5 印刷物・公式報告書・説明会配布資料・PDFスライド（Utility）** | [`references/genre-print.md`](references/genre-print.md) | `public-forensic-print`（A4縦）／`briefing-landscape`（A4横） |
| **Web業務UI・WordPress/Avada保守・ダッシュボード（Utility）** | [`references/genre-web.md`](references/genre-web.md) | `web-dashboard` |
| **LP・ブランドサイト・ポスター・冊子・サムネ・高表現クリエイティブ（Editorial）** | [`references/genre-editorial.md`](references/genre-editorial.md) | `editorial-bold` / `jp-magazine` / `swiss-poster` |
| **独立SVG図解・比較表・時系列・土木断面図・3D図版** | [`references/genre-diagram.md`](references/genre-diagram.md) | `diagram-cud` |

## 2. デザイン自己改善8原則（Anti-Slop ＆ 脱・凡庸デザイン強制規約・詳細：[`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md) §0）
1. **視覚先決2段階**: コード前に **余白率 `35〜50%`**・視線導線の低要素ラフを1枚視覚確認してから本実装。
2. **強制減算パス＆装飾上限**: 初稿から不要要素を削除。**装飾レイヤー最大2個/画面**（透かし英字・上下飾り帯・多重境界線は原則禁止、残す際は理由を1行明記）。
3. **素材アスペクト保護**: 写真・ロゴは **元比率で全幅または `60%` 以上** を既定とし、**`<40%` 端スリット押し込み・縦長強制トリミング禁止**（例外は事前確認）。
4. **タイポ階層固定**: 全極太・斜体・帯乗せ画一化を禁止し、`Hero(Black大) / Sub(Med-Bold小・広字間) / Caption(Reg非斜体)`＋**帯乗せ文字1カット最大1行** を固定。
5. **DNA抽出＆美的即FAIL**: 参考作例から **余白率・色面積比（`70:25:5`）・装飾数** を数値抽出し、`qa-verifier` の美的減点ゲート（過剰装飾・`<40%` 端押し込み・色数超過・余白不足・タイポ画一化・下記6〜8違反）で即 `FAIL`。
6. **手計算インラインSVGイラスト全面禁止**: LLMによる `<svg>` 座標手書きの人物・建物・風景・パステル挿絵は厳禁。挿絵・キービジュアルは必ず [`banana_image.py`](../../scripts/banana_image.py)（`--style-profile gpt26-dense --thinking-level high --transparent --no-embedded-text`）または支給実写写真で統一タッチ制作し、SVG手書きは公式ロゴ原本無改変・極小UIアイコン `<=24px`・単純幾何線/矢印のみに限定。
7. **参考サイト実画面スクショ＆DOM実測並置義務**: 参考サイト／コピー元がある場合、言語要約だけで実装せず、着手前に本家の実画面スクショと実DOM数値（ロゴ幅・見出し幅・`fontSize`/`letterSpacing`/`lineHeight`・余白率・色数・イラスト画風）を取得して `read_file` 目視比較し、QAでも本家と並置検収する。
8. **和文タイポ＆ロックアップ精密ロック ＆ 目視前完了禁止**: ロゴと直下メインコピーの基準幅・左軸を全ブレークポイントで同期（誤差 `<= 2px`）、極太和文（`weight >= 800`）への `palt` × 負の `letter-spacing` 重複詰め・ネガティブ `margin-left` 左端突き出し・和文1文字落ちを禁止し、独立目視検収 `PASS` 前に本番配備を完了扱いしない。

## 3. Gemini 3段制作パイプライン（詳細：[`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md)）
1. **Phase 1（`Carbon High`）**: 1リファレンスのみ読込。**Web構築・修正は必ず `design_radar.py study-sankou "<種別/要素>" --ingest` で SANKOU!（`https://sankoudesign.com/`）実サイト CSS DNA を研究**し、Editorial は `design_radar.py brief`＋Visual Anchor First、Web は `web_guidance.py brief` 併用後、DNA（`70:25:5` 等）・`design_spec.json`・代表1頁を Edge Headless PNG 目視で確定。
2. **Phase 2（`Neon High`）**: 確定トークン量産 ➔ 減算パス ➔ `verify_layout_geometry.py --input <target> --mode print|web|editorial|diagram` で **`errors: 0`**（表 `rowspan` 列整合・罫線貫通・Editorial ジャンプ率 `>=2.5x`・写真比率保護）。
3. **Phase 3（`qa-verifier` / `Carbon High`）**: 代表画像を 5軸ルーブリック（全4点以上・合計21/25点以上）＋美的減点即 `FAIL` ゲートで検収。
4. **Phase 4（`Hydrogen Med`）**: `04_Delivery_Dept` 格納・`INDEX.md` 更新・`memory_ctl.py writeback --qa-status PASS` ＆ `design_radar.py feedback`。

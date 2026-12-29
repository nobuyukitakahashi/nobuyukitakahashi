---
name: design-system
description: 印刷(A4 PDF)・Web・SVG図版分離トークン基盤と幾何計測組版パイプライン。
---

# ジャンル別デザインシステム ＆ Gemini 3段制作パイプライン (`/design-system`)

Gemini 3段構成（`Carbon` / `Neon` / `Hydrogen`）でプロ品質の組版・Web・図版を決定論的に制作する **Just-In-Time（1ジャンル限定ロード）** スキル。詳細CLI引数・5軸採点基準は [`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md) を参照。

## 1. ジャンル判定（該当する1リファレンスのみ読込・異ジャンル混入禁止）
| 制作対象 | 読込リファレンス（1つのみ） | 初期プリセット |
| :--- | :--- | :--- |
| **A4/B5 印刷物・公式報告書・説明資料・PDFスライド（Utility）** | [`references/genre-print.md`](references/genre-print.md) | `public-forensic-print`／`briefing-landscape` |
| **Web業務UI・WordPress/Avada保守・ダッシュボード（Utility）** | [`references/genre-web.md`](references/genre-web.md) | `web-dashboard` |
| **LP・ブランド・特設ショーケース・ポスター・冊子（Editorial）** | [`references/genre-editorial.md`](references/genre-editorial.md) | `fullscreen-showcase` / `editorial-bold` / `jp-magazine` / `swiss-poster` |
| **独立SVG図解・比較表・時系列・断面図・3D図版** | [`references/genre-diagram.md`](references/genre-diagram.md) | `diagram-cud` |

## 2. デザイン自己改善8原則（詳細正本：[`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md) §0 / `global-master-rules` §8）
1. **視覚先決**: 実装前に余白率 `35〜50%`・視線導線の低要素ラフを1枚視覚確認。
2. **減算パス**: 初稿から不要要素を削減。装飾上限 `<= 2個/画面`（透かし・飾り帯・多重枠禁止）。
3. **比率保護**: 写真・ロゴは元比率で全幅/`60%` 以上（`<40%` 端押し込み・縦長強制トリミング禁止）。
4. **タイポ階層**: `Hero(Black大) / Sub(Med-Bold小・広字間) / Caption(Reg非斜体)`＋帯乗せ1行上限。
5. **DNA＆美的QA**: 余白率・色面積比（`70:25:5`）・装飾数を抽出し、5軸＋美的減点ゲートで検収。
6. **SVG挿絵禁止**: 人物・建物・挿絵は [`banana_image.py`](../../scripts/banana_image.py)（`banana-dense`）か支給実写のみ（SVGはロゴ・`<=24px`アイコン・幾何線のみ）。
7. **実測並置**: 参考サイトは実画面スクショ＋実DOM数値を取得し `read_file` 目視比較・並置検収。
8. **和文精密ロック**: ロゴとコピー基準幅・左軸同期（`<=2px`）、極太 `palt`×負字間潰れ・1文字落ち禁止、QA `PASS` 前完了禁止。
9. **1画面多層ショーケース標準**: ブランド・特設サイトの複数案提案時は縦スクロールLPの色/書体着せ替えを禁止し、`100svh` フルスクリーン・スライドショーUI（背景＋背面特大タイポ＋透過前景＋四隅HUDの4層視差＋時間差マスク遷移＋オーバーレイ情報統合）を標準骨格とする。

## 3. Gemini 3段制作パイプライン（詳細：[`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md)）
1. **Phase 1（`Carbon High`）**: 1リファレンスのみ読込。Webは `design_radar.py study-sankou "<種別>" --ingest`＋`web_guidance.py brief`、Editorialは `design_radar.py brief`（必要時 `export-design-md`）で `design_spec.json`・代表1頁をPNG目視確定。
2. **Phase 2（`Neon High`）**: 量産 ➔ 減算パス ➔ `verify_layout_geometry.py --input <target> --mode print|web|editorial|diagram`（Web和文1文字落ち・手書きSVG遮断・極太`palt`×負字間・WCAG AA）＋参考URLあり時は `design_radar.py compare` で `errors: 0` 達成。
3. **Phase 3（`qa-verifier` / `Carbon High`）**: 代表画像（および `compare` 並置画像）を5軸（各4点以上・計21/25点以上）＋美的減点即 `FAIL` で検収。
4. **Phase 4（`Helium` / `Hydrogen`）**: `04_Delivery_Dept` 格納・`INDEX.md` 更新・`memory_ctl.py writeback --qa-status PASS`・`design_radar.py feedback`。
5. **外部3プラグイン連携（JIT）**: Mobbin・Stitch・Figma は `env_doctor.js plugin-profile design|core`（12h TTL）で切替運用（詳細：[`references/pipeline-and-rubric.md`](references/pipeline-and-rubric.md) §5）。

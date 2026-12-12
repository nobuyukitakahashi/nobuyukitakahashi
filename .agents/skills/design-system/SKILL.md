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

## 2. Gemini 3段制作パイプライン（詳細コマンドは `references/pipeline-and-rubric.md`）
1. **Phase 1：Art Direction ＆ 1号機構築（`Gemini 4 Carbon (High)`）**: 該当ジャンル1ファイルのみ読込。Editorial は `design_radar.py brief`＋Visual Anchor First、Web は `web_guidance.py brief` を実行し、`design_spec.json` と表紙＋代表1頁（1号機）を Edge Headless PNG 目視確認で確定。
2. **Phase 2：高速量産 ＆ 機械幾何ゲート（`Gemini 4 Neon (High)`）**: 確定トークンで全頁量産後、`python 07_QA_Dept/scripts/verify_layout_geometry.py --input <target> --mode print` で **`errors: 0`** まで自律修正。
3. **Phase 3：独立マルチモーダル審美批評（`qa-verifier` on `Gemini 4 Carbon (High)`）**: 代表画像のみを 5軸ルーブリック（Hierarchy / Whitespace / Precision / Fitness / Tension & Anti-Template、各5点・全4点以上＆合計21/25点以上で `PASS`、Editorial の均等カード枠羅列・ジャンプ率 `2.5x` 未満は即 `FAIL`）で検収。
4. **Phase 4：正本納品 ＆ Taste Ledger 還流（`Gemini 4 Hydrogen (Medium)`）**: `04_Delivery_Dept` 格納・`INDEX.md` 更新・`memory_ctl.py writeback --qa-status PASS` ＆ `design_radar.py feedback` を記録。

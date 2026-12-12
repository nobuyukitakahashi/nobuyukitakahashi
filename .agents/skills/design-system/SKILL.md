---
name: design-system
description: 印刷(A4 PDF)・Web・SVG図版分離トークン基盤と幾何計測組版パイプライン。
---

# ジャンル別デザインシステム ＆ Gemini 3段制作パイプライン (`/design-system`)

脱Claude・Gemini 3段構成（`Carbon` / `Neon` / `Hydrogen`）でプロ品質の組版・Web・図版を決定論的に制作するための **Just-In-Time（1ジャンル限定ロード）** スキル。

## 1. ジャンル判定（該当する1リファレンスのみロード・異ジャンル混入禁止）
| 制作対象 | ロードするリファレンス（1つのみ） | 初期プリセット |
| :--- | :--- | :--- |
| **A4/B5 印刷物・公式報告書・説明会配布資料・PDFスライド（Utility）** | [`references/genre-print.md`](references/genre-print.md) | `public-forensic-print`（A4縦）／`briefing-landscape`（A4横） |
| **Web業務UI・WordPress/Avada保守・ダッシュボード（Utility）** | [`references/genre-web.md`](references/genre-web.md) | `web-dashboard` |
| **LP・ブランドサイト・ポスター・冊子・サムネ・高表現クリエイティブ（Editorial）** | [`references/genre-editorial.md`](references/genre-editorial.md) | `editorial-bold` / `jp-magazine` / `swiss-poster` |
| **独立SVG図解・比較表・時系列・土木断面図・3D図版** | [`references/genre-diagram.md`](references/genre-diagram.md) | `diagram-cud` |

## 2. Gemini 3段制作パイプライン（Claude 不要プロトコル）
1. **Phase 1：Art Direction ＆ 1号機構築（`Gemini 4 Carbon (High)`）**
   - 該当ジャンル1ファイルのみを読み、**着手時に動的プリフライトを実行**する：
     - **Editorial / LP / ポスター / ブランド制作時**: `python "$HOME/.local/bin/design_radar.py" brief "<案件ジャンル・狙う質感>" --lane editorial` で最新の洗練構造パターンと過去の高評価重み・禁止Anti-Patternを動的取得し、**Visual Anchor First**（参考画像または Nano Banana 3 `--svg-layers` / `--decompose-layers` 先行）で1号機を設計する。
     - **Web 制作・更新時**: あわせて `python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語UI要件>"` で Google 公式最新 HTML/CSS/JS ベストプラクティスを動的取得する。
   - `design_spec.json`（配色・タイポ・余白・構成表）と **表紙＋代表1頁（1号機）** を作成し、Edge Headless PNG を目視確認して1号機を確定する。
2. **Phase 2：高速量産 ＆ 機械幾何ゲート（`Gemini 4 Neon (High)`）**
   - 確定した1号機トークンで全頁・全図版を高速生成し、提出前に必ず機械監査を実行して **`errors: 0`** まで自律修正する：
     ```powershell
     python 07_QA_Dept/scripts/verify_layout_geometry.py --input <target.html_or_svg> --mode print
     ```
3. **Phase 3：独立マルチモーダル審美批評（`qa-verifier` on `Gemini 4 Carbon (High)`）**
   - 機械計測 `0 errors` 通過後の代表レンダリング画像のみを `qa-verifier` へ渡し、**5軸ルーブリック**（各5点・25点満点：全項目4点以上かつ合計21点以上で `PASS`）で検収する：
     1. **Hierarchy**（視線誘導・情報優先度）
     2. **Whitespace**（余白設計・呼吸感）
     3. **Precision**（文字詰め・整列・ノイズゼロ）
     4. **Fitness**（媒体・目的に対する適合性）
     5. **Tension ＆ Anti-Template**（脱・無難な枠収まり／ジャンプ率・非対称・切れ味。※Editorial レーンで均等カード枠羅列またはジャンプ率 `2.5x` 未満は即 `FAIL`）
4. **Phase 4：正本納品・記憶還流・審美進化フィードバック（`Gemini 4 Hydrogen (Medium)`）**
   - `04_Delivery_Dept` 格納・`INDEX.md` 更新・`memory_ctl.py writeback --qa-status PASS` で確定知見を還流。
   - 審美評価とユーザーフィードバックを `python "$HOME/.local/bin/design_radar.py" feedback --project <slug> --preset <preset> --tension <1-5> --overall <1-25>` で Taste Ledger へ記録し、次回以降のプリセット重みと Anti-Pattern を自動進化させる。

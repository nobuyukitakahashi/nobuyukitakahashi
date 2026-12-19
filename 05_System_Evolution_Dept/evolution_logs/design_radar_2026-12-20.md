# Weekly Design Sense Radar 進化レポート（2026-12-20）

- **実行日時**: 2026-12-20T00:58:42+09:00（`crawl-jp` 完了: `00:58:37`）
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`（更新後 `49 / 60` 件）
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 `1` 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-20T00:58:42` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 動的コーパス件数 | `49` 件 | 上限 `60` 件に対し残枠 `11` 件（`pruned: 0`） |
| Taste Ledger フィードバック数 | `1` 件 | `2026-12-13` 記録（`2026-12-19_minamishinshu_hanazono_ad`）から追加なし |
| 動的プリセット重み (`preset_weights`) | `swiss-poster: 1.387` | `tension_score: 5` / `overall_score: 24` の高評価により優遇倍率 `1.387x` が継続 |
| 昇格済みユーザー好評価パターン | `0` 件 | `liked` 配列未登録のため自動昇格なし |
| アクティブ Anti-Patterns | `4` 件 | デフォルト 4 件が継続有効 |

### 蓄積レコード詳細（`design_taste_ledger.jsonl`）
- `2026-12-13T10:00:53` | 案件: `2026-12-19_minamishinshu_hanazono_ad` | プリセット: `swiss-poster` | Tension: `5/5` | Overall: `24/25` | `liked: []`, `avoid: []`

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）

---

## 2. 日本語デザインギャラリー巡回 ＆ Headless CSS DNA 実測結果

`design_radar.py crawl-jp --limit-per-source 4 --strict` を実行（所要時間 `51s`、エラー・警告 `0` 件）：

- **巡回ソース**: `sankou`（SANKOU!）、`io3000`（I/O 3000）、`muuuuu`（MUUUUU.ORG）
- **抽出候補数**: `12` 件（各ギャラリー 4 件）
- **Headless CSS DNA 抽出成功**: `11 / 12` 件（`MAMORU` のみ `css_dna: null`）
- **取り込み結果**: `added: 0`, `updated: 12`, `pruned: 0`, `total_entries: 49`（直前同日巡回で新規追加済みだった 12 件を厳格モードで再計測・全件更新）

### 実サイト計測一覧（全 12 件）

| ソース | サイト名 | プリセット | Display / Body 書体 | 見出し / 本文 (px) | ジャンプ率 | 角丸0px率 | 非対称比 | 縦書き | 主要 HEX パレット |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| SANKOU! | [FAIRY TAIL 20周年特設サイト](https://sp.shonenmagazine.com/fairytail20th/) | `jp-magazine` | `Girassol, serif` / `Zen Kaku Gothic Antique, sans-serif` | `127` / `16` | `7.94x` | `100%` | `2:8` | ○ | `#000000`, `#FFFFFF`, `#6C5640`, `#F6E5CB` |
| SANKOU! | [THE FIRST MOVE PROJECT](https://thefirstmove.heralbony.jp/) | `editorial-bold` | `franklin-gothic-atf, Franklin Gothic Medium` / `dnp-shuei-gothic-gin-std, Hiragino Kaku Gothic ProN` | `62` / `16` | `3.88x` | `100%` | `4:6` | × | `#000000`, `#FFFFFF`, `#163AA7`, `#D9D9D9` |
| SANKOU! | [養生茶 茶仁颯燕ブランドサイト](https://brand.saninsaen.com/) | `jp-magazine` | `Ryumin Regular KL, serif` / `Ryumin Regular KL, serif` | `0*` / `15` | `未検証*` | `100%` | `2:8` | ○ | `#000000`, `#FAFAFA`, `#FFFFFF` |
| SANKOU! | [きびだんごの山方永寿堂](https://www.eijudo.co.jp/lp/standard/) | `jp-magazine` | `YakuHanJP, Zen Maru Gothic` / `同左` | `0*` / `16` | `未検証*` | `55%` | `—` | ○ | `#242424`, `#000000`, `#FFFFFF`, `#F4F0EA` |
| I/O 3000 | [mei-sis](https://mei-sis.com/) | `jp-magazine` | `Zen Maru Gothic, sans-serif` / `Zen Maru Gothic, sans-serif` | `56` / `17` | `3.29x` | `100%` | `7:3` | ○ | `#111111`, `#F7E9DB`, `#FFFFFF`, `#FFF9F3` |
| I/O 3000 | [若鮎こども園](https://wakaayukodomoen.ed.jp/) | `jp-magazine` | `YuMincho +36p Kana, 游明朝体` / `游ゴシック体, 游ゴシック` | `0*` / `16` | `未検証*` | `100%` | `7:3` | ○ | `#424242`, `#0C5900`, `#FFFFFF`, `#D9D9D9` |
| I/O 3000 | [Browserbase](https://www.browserbase.com/) | `editorial-bold` | `—` / `Noto Sans JP` | `0*` / `16` | `未検証*` | `100%` | `—` | × | `#000000` |
| I/O 3000 | [MAMORU](https://www.mamoru-kun.com/) | `editorial-bold` | `null`（DOM未抽出） | `—` | `—` | `—` | `—` | × | `#0D0E11`, `#F5F3EE`, `#FF4D2D`（規定値） |
| MUUUUU.ORG | [Zap Energy](https://zapenergy.com/) | `jp-magazine` | `Eliza, serif` / `FT System Blank, sans-serif` | `96` / `16` | `6.0x` | `100%` | `2:8` | × | `#000000`, `#FFFFFF`, `#F1F1F1`, `#F2FF92` |
| MUUUUU.ORG | [Studio.Drop](https://drop.studio.design/ja/) | `editorial-bold` | `Plus Jakarta Sans, Gen Interface JP` / `Gen Interface JP, sans-serif` | `144` / `15` | `9.6x` | `11%` | `6:4` | × | `#090909`, `#FFFFFF`, `#48C3D6`, `#FAFAFA` |
| MUUUUU.ORG | [NTT西日本 新卒採用WEBサイト](https://www.ntt-west.co.jp/newgrad/) | `editorial-bold` | `Termina-Regular, Noto Sans JP` / `Noto Sans JP, Hiragino Kaku Gothic ProN` | `67` / `14` | `4.79x` | `59%` | `8:2` | × | `#333333`, `#FFFFFF`, `#010101`, `#EEF3F7` |
| MUUUUU.ORG | [障がいのある方へ \| NTT 西日本 採用WEBサイト](https://www.ntt-west.co.jp/challenged/) | `editorial-bold` | `A+mfCv-AXIS Font コンデンス UL ProN, sans-serif` / `mfw-gothicmb101pro-light, sans-serif` | `55` / `14` | `3.93x` | `33%` | `6:4` | × | `#17344D`, `#FFFFFF`, `#D7EDFC`, `#0178C2` |

> `*` 見出しが画像・SVG・Canvas 構成または `2.5x / 36px` 未満のため `pxScaleVerified: false` として `headingPx: 0` にサニタイズされたサイト（スクリプト側で `>= 4.5x` 目標値を付与）。

---

## 3. 実測 CSS DNA トレンド分析

1. **高ジャンプ率とタイトなディスプレイ行間（欧文ディスプレイ × 和文本文のハイブリッド）**:
   - `pxScaleVerified: true` の 7 サイトにおける実測ジャンプ率は **`3.29x` 〜 `9.6x`**（中央値 `4.79x`）。
   - `FAIRY TAIL 20周年特設サイト`（`127px / 16px = 7.94x`, `line-height: 0.8`, Display: `Girassol` × Body: `Zen Kaku Gothic Antique`）や `Zap Energy`（`96px / 16px = 6.0x`, `letter-spacing: -0.04em`, `line-height: 1.0`, Display: `Eliza` × Body: `FT System Blank`）、`Studio.Drop`（`144px / 15px = 9.6x`, `letter-spacing: -0.03em`, `line-height: 0.9`）は、高倍率ディスプレイとタイトな行間・字間で強い視覚的緊張感を作っている。
   - 和文ゴシック系見出しの `障がいのある方へ | NTT 西日本 採用WEBサイト` でも `A+mfCv-AXIS Font コンデンス UL ProN`（`55px / 14px = 3.93x`, `letter-spacing: 0.04em`, `line-height: 1.2`）のようなコンデンス書体で密度差を演出している。
2. **角丸 0px（Anti-Box）構造の優位性**:
   - CSS DNA 取得済み 11 サイトのうち **7 サイト（63.6%）が `sharpCornerRatio: 1.0`（角丸 0〜2px 率 100%）** を維持。
   - 角丸を意図的に使う案件（`Studio.Drop` `11%`、`NTT西日本 障がいのある方へ` `33%`）でも、非対称カラム分割（`6:4`）と高ジャンプ率（`9.6x` / `3.93x`）でテンプレート的な均等カード化を回避している。
3. **非対称カラム比率と和文縦書きハイブリッドの拡がり**:
   - DNA 抽出済み 11 サイト中 **9 サイト（81.8%）で非対称分割**（`2:8` が 3 件、`6:4`・`7:3` が各 2 件、`4:6`・`8:2` が各 1 件）を実測。
   - `writing-mode: vertical-rl` は **5 サイト（45.5%）**（`FAIRY TAIL`, `茶仁颯燕`, `きびだんごの山方永寿堂`, `mei-sis`, `若鮎こども園`）で検出され、`2:8` や `7:3` の非対称余白と組み合わせた日本独自のエディトリアル構造が顕著。
4. **モノクローム基調 ＋ 1〜2色の明快なスポットカラー**:
   - `#000000` / `#090909` / `#111111` と `#FFFFFF` / `#FAFAFA` / `#F4F0EA` の高コントラスト基盤に、`#F2FF92`（ネオンライム：`Zap Energy`）、`#163AA7`（群青：`THE FIRST MOVE PROJECT`）、`#0C5900`（深緑：`若鮎こども園`）、`#48C3D6`（シアン：`Studio.Drop`）、`#6C5640`＋`#F6E5CB`（セピア・和紙調：`FAIRY TAIL`）といった単一〜2色アクセントの抑制的配色が定着している。

---

## 4. 検索動作確認 ＆ 次週への運用アクション

- **検索動作確認**（`design_radar.py brief "japanese editorial typography" --lane all --top 5 --json`）：
  1. `Grids by Obys Agency — Interactive Van De Graaf & Swiss Grid Masterclass`（`swiss-poster` / `match_score: 11.041` — Taste Ledger の `1.387x` 重みが反映）
  2. `International Typographic Style: Diagonal Tension & Layered Cutout`（`swiss-poster` / `match_score: 10.819`）
  3. `NEWTOWN — Syne Expressive Display x 6:4 Split & Warm Ivory`（`editorial-bold` / `match_score: 9.25`）
  4. `若鮎こども園`（`jp-magazine` / `match_score: 9.15` — 本回巡回で更新）
  5. `KYOTOPHONIE`（`editorial-bold` / `match_score: 9.15`）

### 次週アクション
1. **Taste Ledger の継続拡充（`liked` / `avoid` 登録）**: 現在 `feedback_count: 1` のみで `liked`・`avoid` が空配列のままのため、次回 `/design-system` 案件検収時に `design_radar.py feedback --liked ... --avoid ...` を実行し、勝率パターンの自動昇格と独自 Anti-Pattern 蓄積を進める。
2. **コーパス上限 `60` 件到達時の自動剪定検証**: 現在 `49 / 60` 件。次回巡回で `60` 件上限に到達した場合に、`score` および `updated_at` による Zero-Net-Bloat 剪定（`pruned > 0`）が正常動作するか確認する。
3. **`MAMORU` の DOM 未抽出対策確認**: `I/O 3000` 掲載の `MAMORU`（`https://www.mamoru-kun.com/`）が `css_dna: null` のため、JS描画遅延またはブロック要因の有無を必要に応じて `inspect-url` で確認する。

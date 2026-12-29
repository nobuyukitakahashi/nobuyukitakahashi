# Weekly Design Sense Radar 進化レポート（2026-12-29）

- **実行日時**: 2026-12-29T08:51〜08:55+09:00（`crawl-jp` 所要時間: `3m18s`）
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`（更新後 `20 / 60` 件、`updated_at: 2026-12-29T08:54:35`）
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 `5` 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-29T08:54:59` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 動的コーパス件数 | `20` 件 | 本実行環境ローカルコーパス（既存 `14` 件：seed `5` 件＋`2026-12-25` 更新 `3` 件＋既登録 `6` 件）に対し、今回 `added: 6, updated: 6, pruned: 0` で合計 `20` 件へ拡充（上限 `60` 件枠内） |
| Taste Ledger フィードバック数 | `5` 件 | 前日（`2026-12-28`）から増減なし（`2026-12-13`〜`2026-12-23` 記録分） |
| 動的プリセット重み (`preset_weights`) | `swiss-poster: 1.387`<br>`fullscreen-showcase: 1.374`<br>`public-forensic-print: 1.283` | 3 プリセット体制を維持（`1.28x〜1.39x` ブースト） |
| 昇格済みユーザー好評価パターン | `1` 件 | `castvision-corporate-redesign-2026` の `liked` を継続保持 |
| アクティブ Anti-Patterns | `5` 件 | デフォルト 4 件 ＋ `castvision-corporate-redesign-2026` 由来の回避パターン 1 件 |

### 蓄積レコード一覧（`design_taste_ledger.jsonl`）
1. `2026-12-13T10:00:53` | 案件: `2026-12-19_minamishinshu_hanazono_ad` | プリセット: `swiss-poster` | Tension: `5/5` | Overall: `24/25` | `liked: []`, `avoid: []`
2. `2026-12-22T23:37:55` | 案件: `castvision-corporate-redesign-2026` | プリセット: `fullscreen-showcase` | Tension: `5/5` | Overall: `23/25`
   - **Liked（自動昇格）**: `70:25:5 #00A273/#006B4B x #10241F tokens, 3 distinct skeletons (Bento+Simulator / 100svh 4-layer Z-parallax / Swiss 0px 2-pane sticky), .nw trailing clause lock across 6 viewport widths`
   - **Avoid（Anti-Pattern 昇格）**: `unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos`
3. `2026-12-23T16:51:13` | 案件: `20261223_iiden_home_cm_storyboard_a4` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `23/25` | `liked: []`, `avoid: []`
4. `2026-12-23T19:34:35` | 案件: `20261223_iiden_home_cm36_v2_storyboard` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `23/25` | `liked: []`, `avoid: []`
5. `2026-12-23T20:52:19` | 案件: `20261223_iiden_home_wc_2d_v4_storyboard_a4` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `24/25` | `liked: []`, `avoid: []`

> **評価傾向の所見**: 全 5 件が Overall `23〜24/25`・Tension `4〜5/5` の高水準で安定している。一方、`2026-12-23` 以降の 3 件はいずれも `liked` / `avoid` が空配列であり、新規案件の Phase 4 完了時に具体的トークンや回避要因を `--liked` / `--avoid` で追記する運用が引き続き課題となる。

### 有効な Anti-Patterns（禁止事項 5 件）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）
5. 375px 幅（iframe スクロールバー含む）における無防備な日本語末尾文節折り返し、およびモバイル HUD ロゴの `flex-shrink` による縮み込みを禁止する（*unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos*）

---

## 2. Design Engineering UI クラフト基準（`audit-craft` 連携）確認

[`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md) Phase 2 に統合された `design_radar.py audit-craft <target.html_or_css> --strict` は、LLM トークン消費ゼロで **13 項目**（`100 - 25*errors - 8*warnings` 点、`errors == 0` で `PASS`）を機械検証する。

| 系統（出典） | ルール ID | 区分 | 検証内容 |
| :--- | :--- | :---: | :--- |
| **Emil Kowalski / Vercel** | `no_transition_all` | Error | `transition: all` の全面禁止（アニメ対象プロパティ明示必須） |
| **Emil Kowalski** | `ui_motion_duration_budget` | Warn / Error (`>=800ms`) | 通常 UI 操作遷移の `350ms` 予算超過検知（showcase セレクタ / `craft-allow-slow` 除外） |
| **Emil Kowalski** | `custom_easing_curves` | Warn | `ease-in-out` 3回以上かつ `cubic-bezier()` / `linear()` 未使用を警告 |
| **Emil Kowalski / Rauno** | `avoid_entry_ease_in` | Warn | `animation` における遅鈍な `ease-in` 進入モーションを警告 |
| **Vercel / Rauno Freiberg** | `prefers_reduced_motion` | Warn | 4箇所以上の `@keyframes` / `transition:` 定義時の `@media (prefers-reduced-motion: reduce)` 欠落を検知 |
| **Vercel / Rauno / Linear** | `focus_visible_accessibility` | Error | `:focus-visible` 置換なしの `outline: none / 0` をブロック |
| **Rauno / Vercel** | `mobile_svh_viewport` | Warn | `100svh` / `100dvh` / `100lvh` 併記なしの `100vh` 使用を警告 |
| **Linear / Vercel** | `tabular_numerals` | Warn | `<table>` や数値・KPI UI での `font-variant-numeric: tabular-nums` 欠落を検知 |
| **Vercel Web Guidelines** | `image_cls_dimensions` | Warn | `<img>` の `width`/`height` または CSS `aspect-ratio` 未指定（CLS 要因）を警告 |
| **Impeccable / Anti-Slop** | `anti_slop_palette`<br>`anti_slop_glassmorphism` | Error / Warn | 紫/バイオレット〜シアン/ピンク系汎用グラデ遮断、`backdrop-filter: blur()` 4回以上を警告 |
| **Impeccable / Anti-Slop** | `anti_slop_copy` | Warn / Error (`>=2件`) | 汎用 LLM フィラー文言の検知 |
| **Impeccable** | `anti_slop_gradient_text` | Warn / Error (`>=2件`) | 和文可読性を損なう `background-clip: text` グラデ見出しを検知 |
| **Impeccable** | `anti_slop_left_accent_stripe` | Warn | 3箇所超の機械的な `border-left: 3px+ solid` アクセント帯を警告 |

---

## 3. 日本語デザインギャラリー巡回 ＆ Headless CSS DNA 実測結果

`design_radar.py crawl-jp --limit-per-source 4 --strict` を実行（終了コード `0`、`status: "OK"`、`3m18s`）：

- **巡回ソース**: `sankou`（SANKOU!）、`io3000`（I/O 3000）、`muuuuu`（MUUUUU.ORG）
- **抽出候補数**: `12` 件（各ギャラリー 4 件）
- **Headless CSS DNA 抽出成功**: `9 / 12` 件（未抽出 3 件：`nu-chayamachi.com/christmasbook2026/` が `HTTP Error 503: Service Unavailable` 警告、`FAIRY TAIL 20周年特設サイト` および `Nadnova Studio` が `css_dna: null`）
- **取り込み結果**: `added: 6`, `updated: 6`, `pruned: 0`, `total_entries: 20`

### 本日（`2026-12-29`）巡回 12 サイト実測一覧

| ソース | サイト名 | プリセット | Display / Body 書体 | 見出し / 本文 (px) | ジャンプ率 | 角丸0px率 | 非対称比 | 縦書き | 主要 HEX パレット |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| I/O 3000 | [Heaven](https://heaven.dev/) | `editorial-bold` | `Fig, sans-serif` / `Fig, Arial` | `78` / `17` | `4.59x` | `100%` | `7:3` | × | `#090B0A`, `#FFFFFF`, `#454945`, `#525852` |
| MUUUUU.ORG | [株式会社SANU 採用サイト](https://recruit.sa-nu.com/) | `jp-magazine` | `StahlKl12 OT, Stahl Fallback` / `dnp-shuei-gothic-gin-std, A-OTF Shuei KakuGo Gin Std` | `93` / `16` | `5.81x` | `100%` | `4:6` | × | `#EC572E`, `#F2EEE4`, `#322E21`, `#E9E3D1` |
| I/O 3000 | [Developments](https://developments.media/) | `editorial-bold` | `FolioBT-Light, sans-serif` / `FolioBT-Light, sans-serif` | `209` / `12` | `17.42x` | `100%` | `—` | × | `#000000`, `#FFFFFF` |
| I/O 3000 | [明星大学](https://www.meisei-u.ac.jp/) | `jp-magazine` | `avenir-lt-pro, noto-sans-cjk-jp` / `Inter, noto-sans-cjk-jp` | `137` / `16` | `8.56x` | `80%` | `2:8` | ○ | `#000000`, `#FFFFFF`, `#F2F2F2`, `#666666` |
| MUUUUU.ORG | [Osborne Systems](https://www.osborne-systems.com/) | `editorial-bold` | `Overusedgrotesk, Arial` / `Overusedgrotesk, Arial` | `215` / `16` | `13.44x` | `67%` | `3:7` | × | `#000000`, `#FFFFFF`, `#F0F0F0`, `#57FECC` |
| I/O 3000 | [集英社 2028年度定期採用情報](https://www.shueisha.co.jp/saiyo/) | `jp-magazine` | `Google Sans Flex, sans-serif` / `Noto Sans JP, sans-serif` | `60` / `16` | `3.75x` | `38%` | `8:2` | ○ | `#1A1818`, `#FFFFFF`, `#F8F9FA`, `#003DA6` |
| SANKOU! | [整え時間のための養生茶 茶仁颯燕](https://brand.saninsaen.com/) | `jp-magazine` | `Ryumin Regular KL, serif` / `Ryumin Regular KL, serif` | `0*` / `15` | `未検証*` | `100%` | `2:8` | ○ | `#000000`, `#FAFAFA`, `#FFFFFF` |
| MUUUUU.ORG | [エッセンシャルウェディング \| pensée de gorille](https://pdgorille.com/) | `jp-magazine` | `—` / `ryo-text-plusn, Noto Serif JP` | `0*` / `13` | `未検証*` | `100%` | `7:3` | ○ | `#000000`, `#FFFFFF`, `#9D0000`, `#B47261` |
| SANKOU! | [Kicets](https://kicets.com/) | `editorial-bold` | `Noto Sans JP Variable, Hiragino Sans` / `Noto Sans JP Variable, Hiragino Sans` | `0*` / `12` | `未検証*` | `56%` | `6:4` | × | `#111315`, `#FFFFFF`, `#868A8E`, `#F4F5F6` |
| SANKOU! | [FAIRY TAIL 20周年特設サイト](https://sp.shonenmagazine.com/fairytail20th/) | `editorial-bold` | `—` | `—` | `未抽出` | `—` | `—` | — | 既定フォールバック（`css_dna: null`） |
| SANKOU! | [梅田で楽しむクリスマス \| NU茶屋町](https://nu-chayamachi.com/christmasbook2026/) | `editorial-bold` | `—` | `—` | `未抽出 (503)` | `—` | `—` | — | 既定フォールバック（`css_dna: null`） |
| MUUUUU.ORG | [Nadnova Studio](https://nadnova.com/) | `editorial-bold` | `—` | `—` | `未抽出` | `—` | `—` | — | 既定フォールバック（`css_dna: null`） |

> `*` 見出しが画像・SVG・Canvas 構成または `2.5x / 36px` 未満のため `pxScaleVerified: false` として `headingPx: 0` にサニタイズされたサイト（コーパス側で `>= 4.5x` 目標値を付与）。

---

## 4. 実測 CSS DNA トレンド分析（`2026-12-29` 抽出分）

1. **極大タイポ・ジャンプ率の定着（`3.75x` 〜 `17.42x`、中央値 `7.19x`）**:
   - `pxScaleVerified: true` の 6 サイトにおける実測ジャンプ率は **`3.75x` 〜 `17.42x`**（中央値 **`7.185x`**）となり、新規投入された `明星大学`（`137px / 16px = 8.56x`）・`株式会社SANU 採用サイト`（`93px / 16px = 5.81x`）が中〜高レンジを押し上げた。
   - `Developments`（`17.42x`, `letter-spacing: -0.06em`, `line-height: 0.8`）や `Heaven`（`4.59x`, `letter-spacing: -0.048em`, `line-height: 1.05`）など、欧文/ディスプレイ書体での負トラッキング＋タイト行間が継続して強い。
2. **角丸 0px（Anti-Box）構造の圧倒的優勢（`7 / 9` サイトが `>= 67%`）**:
   - DNA 抽出成功 9 サイトのうち **5 サイト（`55.6%`）が `sharpCornerRatio: 1.0`（100%）**、`明星大学`（`80%`）・`Osborne Systems`（`67%`）を含め **7 サイト（`77.8%`）が鋭角優勢**。
   - 角丸率の低い `集英社 2028年度定期採用情報`（`38%`）や `Kicets`（`56%`）も、それぞれ `8:2`・`6:4` の非対称分割で均等カード列を回避している。
3. **非対称カラム分割（`8 / 9` サイト = `88.9%`）と縦書きハイブリッド（`4 / 9` サイト = `44.4%`）**:
   - DNA 抽出 9 サイト中 **8 サイト（`88.9%`）で非対称分割** を実測（`2:8` が 2 件、`7:3` が 2 件、`8:2`・`6:4`・`4:6`・`3:7` が各 1 件）。
   - `writing-mode: vertical-rl` は **4 サイト（`44.4%`）**（`明星大学`, `集英社 2028年度定期採用情報`, `茶仁颯燕`, `pensée de gorille`）で検出され、教育・出版・ブランド系和文サイトの定番手法となっている。
4. **大胆なブランド色面構成と単一スポットカラー**:
   - `株式会社SANU 採用サイト` は領土的テラコッタ `#EC572E`（占有率 `70.4%`）× 生成り `#F2EEE4`（`17.3%`）× 濃茶墨 `#322E21`（`7.1%`）という有彩色主導の 70:25:5 構成を示した。
   - 一方で無彩色基盤＋単一スポット色では `Osborne Systems`（`#57FECC`: `5.1%`）、`集英社`（`#003DA6`: `3.8%`）、`pensée de gorille`（`#9D0000`: `6.2%`）など **3.8〜6.2%** の極小アクセント配分が主流。

---

## 5. 検索動作確認 ＆ 次週への運用アクション

- **検索動作確認**（`design_radar.py brief "japanese editorial typography" --lane all --top 5 --json`）：
  1. `International Typographic Style: Diagonal Tension & Layered Cutout`（`swiss-poster` / `match_score: 10.819` — Taste Ledger `1.387x` 重み反映）
  2. `Heaven`（`editorial-bold` / `match_score: 9.45` — `I/O 3000`）
  3. `Developments`（`editorial-bold` / `match_score: 9.35` — `I/O 3000`）
  4. `明星大学`（`jp-magazine` / `match_score: 9.35` — **今回新規上位定着**・`I/O 3000`・縦書き＋`8.56x`）
  5. `株式会社SANU 採用サイト`（`jp-magazine` / `match_score: 7.95` — **今回新規定着**・`MUUUUU.ORG`・`5.81x`）

### 次週アクション
1. **Taste Ledger への定性フィードバック蓄積（`--liked` / `--avoid`）**: `feedback_count: 5` のうち直近 3 件は定量スコアのみで `liked` / `avoid` が未記録。次回の制作・検収（Phase 4）時に成功・回避トークンを明示記録する。
2. **ローカルコーパス `20 -> 60` 件への段階的拡充 ＆ `css_dna: null` 3件の再計測監視**: 本環境コーパスは `20` 件まで拡張済み。次回巡回時も `crawl-jp --limit-per-source 4 --strict`（必要に応じて `study-sankou` 併用）で良質リファレンスを増強し、季節終了サイトの `503`/`404` 自然淘汰を確認する。
3. **`audit-craft --strict` の実案件適用徹底**: Web / Editorial 案件の Phase 2 で 13 項目の決定論チェック（`errors == 0`）を漏れなく通過させる。

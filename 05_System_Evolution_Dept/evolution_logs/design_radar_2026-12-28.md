# Weekly Design Sense Radar 進化レポート（2026-12-28）

- **実行日時**: 2026-12-28T08:31:30+09:00（`crawl-jp` 所要時間: `46s`）
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`（更新後 `60 / 60` 件、下限カットオフスコア `4.65`）
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 `5` 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-28T08:31:37` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 動的コーパス件数 | `60` 件 | 上限 `60` 件維持（本回 `added: 9`, `updated: 3`, `pruned: 9` で Zero-Net-Bloat 維持） |
| Taste Ledger フィードバック数 | `5` 件 | 前回（`2` 件）から `2026-12-23` の `public-forensic-print` 案件 3 件が追加（`+3` 件） |
| 動的プリセット重み (`preset_weights`) | `swiss-poster: 1.387`<br>`fullscreen-showcase: 1.374`<br>`public-forensic-print: 1.283` | `public-forensic-print` が新たに重み付け対象へ加わり、3 プリセット体制へ拡大 |
| 昇格済みユーザー好評価パターン | `1` 件 | `castvision-corporate-redesign-2026` の `liked` を継続保持 |
| アクティブ Anti-Patterns | `5` 件 | デフォルト 4 件 ＋ `castvision-corporate-redesign-2026` 由来の回避パターン 1 件 |

### 蓄積レコード詳細（`design_taste_ledger.jsonl`）
1. `2026-12-13T10:00:53` | 案件: `2026-12-19_minamishinshu_hanazono_ad` | プリセット: `swiss-poster` | Tension: `5/5` | Overall: `24/25` | `liked: []`, `avoid: []`
2. `2026-12-22T23:37:55` | 案件: `castvision-corporate-redesign-2026` | プリセット: `fullscreen-showcase` | Tension: `5/5` | Overall: `23/25`
   - **Liked（自動昇格）**: `70:25:5 #00A273/#006B4B x #10241F tokens, 3 distinct skeletons (Bento+Simulator / 100svh 4-layer Z-parallax / Swiss 0px 2-pane sticky), .nw trailing clause lock across 6 viewport widths`
   - **Avoid（Anti-Pattern 昇格）**: `unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos`
3. `2026-12-23T16:51:13` | 案件: `20261223_iiden_home_cm_storyboard_a4` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `23/25` | `liked: []`, `avoid: []`
4. `2026-12-23T19:34:35` | 案件: `20261223_iiden_home_cm36_v2_storyboard` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `23/25` | `liked: []`, `avoid: []`
5. `2026-12-23T20:52:19` | 案件: `20261223_iiden_home_wc_2d_v4_storyboard_a4` | プリセット: `public-forensic-print` | Tension: `4/5` | Overall: `24/25` | `liked: []`, `avoid: []`

> **評価傾向の所見**: 直近 3 件はすべて A4 印刷・コンテ案件（`public-forensic-print`）であり、Overall `23〜24/25`・Tension `4/5` と安定した高品質を維持している。一方で `liked` / `avoid` が空配列のため、今後の実制作・検収（Phase 4）では具体的なトークン・組版成功要因や回避要因を `--liked` / `--avoid` で明示記録すると重み以外のパターン学習も強化できる。

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）
5. 375px 幅（iframe スクロールバー含む）における無防備な日本語末尾文節折り返し、およびモバイル HUD ロゴの `flex-shrink` による縮み込みを禁止する（*unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos*）

---

## 2. Design Engineering UI クラフト基準（`audit-craft` 連携）確認

[`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md) の Phase 2 機械幾何ゲートに統合されている `design_radar.py audit-craft <target.html_or_css> --strict` は、LLM トークンを消費せず決定論的に **13 項目**（`100 - 25*errors - 8*warnings` 点、`errors == 0` で `PASS`）を検査する。

| 系統（出典） | ルール ID | 区分 | 検証内容 |
| :--- | :--- | :---: | :--- |
| **Emil Kowalski / Vercel** | `no_transition_all` | Error | `transition: all` の全面禁止（対象プロパティ明示必須） |
| **Emil Kowalski** | `ui_motion_duration_budget` | Warn / Error (`>=800ms`) | 通常 UI 遷移の `350ms` 予算超過検知（showcase セレクタ / `craft-allow-slow` 除外） |
| **Emil Kowalski** | `custom_easing_curves` | Warn | `ease-in-out` 3回以上かつ `cubic-bezier()` / `linear()` 未使用を警告 |
| **Emil Kowalski / Rauno** | `avoid_entry_ease_in` | Warn | `animation` における遅鈍な `ease-in` 進入モーションを警告 |
| **Vercel / Rauno Freiberg** | `prefers_reduced_motion` | Warn | 4箇所以上のアニメ/遷移定義時の `@media (prefers-reduced-motion: reduce)` 欠落を検知 |
| **Vercel / Rauno / Linear** | `focus_visible_accessibility` | Error | `:focus-visible` 置換なしの `outline: none / 0` をブロック |
| **Rauno / Vercel** | `mobile_svh_viewport` | Warn | `100svh` / `100dvh` 併記なしの `100vh` 使用を警告 |
| **Linear Method / Vercel** | `tabular_numerals` | Warn | 表・KPI・数値 UI での `font-variant-numeric: tabular-nums` 欠落を検知 |
| **Vercel Web Guidelines** | `image_cls_dimensions` | Warn | `<img>` の `width`/`height` または CSS `aspect-ratio` 未指定（CLS 要因）を警告 |
| **Impeccable / Anti-Slop** | `anti_slop_palette`<br>`anti_slop_glassmorphism` | Error / Warn | 紫/バイオレット〜シアン/ピンク系汎用グラデの遮断、`backdrop-filter: blur()` 4回以上を警告 |
| **Impeccable / Anti-Slop** | `anti_slop_copy` | Warn / Error (`>=2件`) | 汎用 LLM フィラー文言の検知 |
| **Impeccable** | `anti_slop_gradient_text` | Warn / Error (`>=2件`) | 和文可読性を損なう `background-clip: text` グラデ見出しを検知 |
| **Impeccable** | `anti_slop_left_accent_stripe` | Warn | 3箇所超の機械的な太い `border-left` アクセント帯を警告 |

---

## 3. 日本語デザインギャラリー巡回 ＆ Headless CSS DNA 実測結果

`design_radar.py crawl-jp --limit-per-source 4 --strict` を実行（所要時間 `46s`、終了コード `0`）：

- **巡回ソース**: `sankou`（SANKOU!）、`io3000`（I/O 3000）、`muuuuu`（MUUUUU.ORG）
- **抽出候補数**: `12` 件（各ギャラリー 4 件）
- **Headless CSS DNA 抽出成功**: `11 / 12` 件（警告 1 件：`https://nu-chayamachi.com/christmasbook2026/` が `HTTP Error 404: Not found` のため DNA 未抽出）
- **取り込み結果**: `added: 9`, `updated: 3`, `pruned: 9`, `total_entries: 60`
  - 今回候補 12 件のうち `Kicets` および `梅田で楽しむクリスマス | クリスマスギフト&スイーツはNU茶屋町`（404警告）の 2 件は、スコア・更新日順による上位 60 件自動剪定（`pruned: 9`、最低保持スコア `4.65`）により保持対象外となり、本日付（`2026-12-28`）で `corpus.json` に新規登録・更新定着したのは以下 **10 件**（継続更新 3 件＋新規定着 7 件）。

### 定着サイト実測一覧（10 件）

| ソース | サイト名 | プリセット | Display / Body 書体 | 見出し / 本文 (px) | ジャンプ率 | 角丸0px率 | 非対称比 | 縦書き | 主要 HEX パレット |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| SANKOU! | [FAIRY TAIL 20周年特設サイト](https://sp.shonenmagazine.com/fairytail20th/) | `jp-magazine` | `Girassol, serif` / `Zen Kaku Gothic Antique, sans-serif` | `127` / `16` | `7.94x` | `100%` | `2:8` | ○ | `#000000`, `#FFFFFF`, `#6C5640`, `#F6E5CB` |
| SANKOU! | [整え時間のための養生茶 茶仁颯燕](https://brand.saninsaen.com/) | `jp-magazine` | `Ryumin Regular KL, serif` / `Ryumin Regular KL, serif` | `0*` / `15` | `未検証*` | `100%` | `2:8` | ○ | `#000000`, `#FAFAFA`, `#FFFFFF` |
| I/O 3000 | [Heaven](https://heaven.dev/) | `editorial-bold` | `Fig, sans-serif` / `Fig, Arial` | `78` / `17` | `4.59x` | `100%` | `7:3` | × | `#090B0A`, `#FFFFFF`, `#454945`, `#525852` |
| I/O 3000 | [GO運転管理](https://go-drive-management.com/) | `editorial-bold` | `TsukuARdGothicStd-B, sans-serif` / `TazuganeInfoStdN-Regular, sans-serif` | `64` / `16` | `4.0x` | `17%` | `4:6` | × | `#000000`, `#FFFFFF`, `#F0F5FB`, `#222222` |
| I/O 3000 | [Developments](https://developments.media/) | `editorial-bold` | `FolioBT-Light, sans-serif` / `FolioBT-Light, sans-serif` | `209` / `12` | `17.42x` | `100%` | `—` | × | `#000000`, `#FFFFFF` |
| I/O 3000 | [集英社 2028年度定期採用情報](https://www.shueisha.co.jp/saiyo/) | `jp-magazine` | `Google Sans Flex, sans-serif` / `Noto Sans JP, sans-serif` | `60` / `16` | `3.75x` | `38%` | `8:2` | ○ | `#1A1818`, `#FFFFFF`, `#F8F9FA`, `#003DA6` |
| MUUUUU.ORG | [Fitlab](https://www.fitlab.nl/) | `editorial-bold` | `Mdthermo, Arial` / `ReplicaLL, Arial` | `76` / `15` | `5.07x` | `90%` | `7:3` | × | `#000000`, `#DBDBDB`, `#ECECEC`, `#CFCFCF` |
| MUUUUU.ORG | [Osborne Systems](https://www.osborne-systems.com/) | `editorial-bold` | `Overusedgrotesk, Arial` / `Overusedgrotesk, Arial` | `215` / `16` | `13.44x` | `67%` | `3:7` | × | `#000000`, `#FFFFFF`, `#F0F0F0`, `#57FECC` |
| MUUUUU.ORG | [Nadnova Studio](https://nadnova.com/) | `editorial-bold` | `Inter, Inter F` / `Inter, Inter F` | `58` / `15` | `3.87x` | `71%` | `6:4` | × | `#000000`, `#111111`, `#FFFFFF`, `#ECECEC` |
| MUUUUU.ORG | [エッセンシャルウェディング \| pensée de gorille](https://pdgorille.com/) | `jp-magazine` | `—` / `ryo-text-plusn, Noto Serif JP` | `0*` / `13` | `未検証*` | `100%` | `7:3` | ○ | `#000000`, `#FFFFFF`, `#9D0000`, `#B47261` |

> `*` 見出しが画像・SVG・Canvas 構成または `2.5x / 36px` 未満のため `pxScaleVerified: false` として `headingPx: 0` にサニタイズされたサイト（コーパス側で `>= 4.5x` 目標値を付与）。

---

## 4. 実測 CSS DNA トレンド分析

1. **極端なタイポ・ジャンプ率とタイトな行間・字間（`3.75x` 〜 `17.42x`）**:
   - `pxScaleVerified: true` の 8 サイトにおける実測ジャンプ率は **`3.75x` 〜 `17.42x`**（中央値 **`4.83x`**）。
   - 今週の新規上位では `Developments`（`209px / 12px = 17.42x`, `letter-spacing: -0.06em`, `line-height: 0.8`, `FolioBT-Light`）および `Osborne Systems`（`215px / 16px = 13.44x`, `letter-spacing: -0.03em`, `line-height: 1.1`）など、超大型ディスプレイ見出しを負のトラッキング・タイト行間で圧縮する造形が顕著。
   - 一方で `集英社 2028年度定期採用情報`（`60px / 16px = 3.75x`, `line-height: 1.32`）や `GO運転管理`（`4.0x`, `line-height: 1.2`）のように、読み物・採用サイトでも `3.75x` 以上の明確な階層差を確保している。
2. **角丸 0px（Anti-Box）構造の優位性**:
   - 定着 10 サイト中 **5 サイト（`50.0%`）が `sharpCornerRatio: 1.0`（角丸 0〜2px 率 100%）** を維持し、`Fitlab`（`90%`）・`Nadnova Studio`（`71%`）・`Osborne Systems`（`67%`）を加えた **8 サイト（`80.0%`）が鋭角優勢（`>= 67%`）**。
   - 角丸比率が高い `GO運転管理`（`17%`）や `集英社 2028年度定期採用情報`（`38%`）も、それぞれ `4:6`・`8:2` の非対称分割で均等カード羅列を回避している。
3. **非対称カラム分割（`90.0%`）と和文縦書きハイブリッド（`40.0%`）**:
   - 定着 10 サイト中 **9 サイト（`90.0%`）で非対称分割** を実測（`7:3` が 3 件、`2:8` が 2 件、`3:7`・`4:6`・`6:4`・`8:2` が各 1 件）。
   - `writing-mode: vertical-rl` は **4 サイト（`40.0%`）**（`FAIRY TAIL 20周年特設サイト`, `茶仁颯燕`, `集英社 2028年度定期採用情報`, `pensée de gorille`）で検出され、縦書き見出し＋横書き本文のハイブリッドが和文エディトリアルの定番表現として定着している。
4. **無彩色ベース ＋ 単一スポットカラー（`70:25:5` 準拠）**:
   - `#000000` / `#090B0A` / `#1A1818` と `#FFFFFF` / `#FAFAFA` / `#ECECEC` を基盤に、`Osborne Systems` の `#57FECC`（占有率 `5.1%`）、`集英社` の `#003DA6`（占有率 `3.8%`）、`pensée de gorille` の `#9D0000`（占有率 `6.2%`）など、アクセント色を **4〜6% 前後**に抑えた高コントラスト設計が支配的。

---

## 5. 検索動作確認 ＆ 次週への運用アクション

- **検索動作確認**（`design_radar.py brief "japanese editorial typography" --lane all --top 5 --json`）：
  1. `International Typographic Style: Diagonal Tension & Layered Cutout`（`swiss-poster` / `match_score: 10.819` — Taste Ledger `1.387x` 重み反映）
  2. `Heaven`（`editorial-bold` / `match_score: 9.45` — **今回新規登録**・`I/O 3000`）
  3. `SANKOU! 2026 Japanese Vertical-Horizontal Hybrid & Broken Ma Layout`（`jp-magazine` / `match_score: 9.4`）
  4. `Developments`（`editorial-bold` / `match_score: 9.35` — **今回新規登録**・`I/O 3000`）
  5. `mount inc. Studio Craft — Japanese Graphic Grid Sensibility x Fluid Web Interaction`（`jp-magazine` / `match_score: 9.3`）

### 次週アクション
1. **Taste Ledger の定性フィードバック（`--liked` / `--avoid`）入力徹底**: `feedback_count: 5` へ増加した一方、直近 3 件の `public-forensic-print` 案件は `liked` / `avoid` が空だった。Phase 4 完了時は成功要因（配色・余白・文字ロック等）と回避事項を必ず 1 行ずつ記録し、`liked_patterns` / `anti_patterns` 昇格ループを回す。
2. **`audit-craft --strict` の実案件適用率確認**: `audit-craft` の 13 ルールが Web / Editorial 制作案件の Phase 2 で確実に実行されているか、次回進化監査時に軌跡マイニングと合わせて確認する。
3. **リンク切れ候補の自然淘汰確認**: SANKOU! 側で検出された `nu-chayamachi.com/christmasbook2026/`（404）のように季節限定イベント終了で非公開化したサイトが自動剪定される動作を確認できたため、次回も `--strict` でのエラー/警告監視を継続する。

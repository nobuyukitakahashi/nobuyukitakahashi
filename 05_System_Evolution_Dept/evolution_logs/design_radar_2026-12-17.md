# Weekly Design Sense Radar 進化レポート（2026-12-17）

- **実行日時**: 2026-12-17T18:57:30+09:00
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`（更新後 `49 / 60` 件）
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 `1` 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-17T18:57:30` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 動的コーパス件数 | `49` 件 | 上限 `60` 件に対し残枠 `11` 件（`pruned: 0`） |
| Taste Ledger フィードバック数 | `1` 件 | 初回実案件フィードバック反映済み（`2026-12-13_minamishinshu_hanazono_ad`） |
| 動的プリセット重み (`preset_weights`) | `swiss-poster: 1.387` | `tension_score: 5` / `overall_score: 24` の高評価により優遇倍率 `1.387x` |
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

`design_radar.py crawl-jp --limit-per-source 4 --strict` を実行（所要時間 `1m12s`、エラー・警告 `0` 件）：

- **巡回ソース**: `sankou`（SANKOU!）、`io3000`（I/O 3000）、`muuuuu`（MUUUUU.ORG）
- **抽出候補数**: `12` 件（各ギャラリー 4 件）
- **Headless CSS DNA 抽出成功**: `11 / 12` 件（`MAMORU` のみ `css_dna: null`）
- **取り込み結果**: `added: 12`, `updated: 0`, `pruned: 0`, `total_entries: 49`

### 実サイト計測一覧（全 12 件）

| ソース | サイト名 | プリセット | Display / Body 書体 | 見出し / 本文 (px) | ジャンプ率 | 角丸0px率 | 非対称比 | 縦書き | 主要 HEX パレット |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| SANKOU! | [たい焼きみたいな、古代焼きナウマン](https://kodaiyaki-nauman.com/) | `jp-magazine` | `gyst-variable` / `yu-gothic-pr6n` | `103` / `15` | `6.87x` | `100%` | `7:3` | ○ | `#001F28`, `#FFFFFF`, `#C6B488` |
| SANKOU! | [THE FIRST MOVE PROJECT](https://thefirstmove.heralbony.jp/) | `editorial-bold` | `franklin-gothic-atf` / `dnp-shuei-gothic-gin-std` | `62` / `16` | `3.88x` | `100%` | `4:6` | × | `#000000`, `#FFFFFF`, `#163AA7`, `#D9D9D9` |
| SANKOU! | [養生茶 茶仁颯燕ブランドサイト](https://brand.saninsaen.com/) | `jp-magazine` | `Ryumin Regular KL` / `Ryumin Regular KL` | `0*` / `15` | `未検証*` | `100%` | `2:8` | ○ | `#000000`, `#FAFAFA`, `#FFFFFF` |
| SANKOU! | [ALLERU ツラいのはひとりじゃない](https://alleru.com/) | `editorial-bold` | `Zen Maru Gothic` / `Zen Maru Gothic` | `0*` / `17` | `未検証*` | `50%` | `—` | × | `#555555`, `#FFFFFF`, `#874FB2`, `#CFA51C` |
| I/O 3000 | [mei-sis](https://mei-sis.com/) | `jp-magazine` | `Zen Maru Gothic` / `Zen Maru Gothic` | `56` / `17` | `3.29x` | `100%` | `7:3` | ○ | `#111111`, `#F7E9DB`, `#FFFFFF`, `#FFF9F3` |
| I/O 3000 | [KYOTOPHONIE](https://kyotophonie.jp/) | `editorial-bold` | `ShoraiSansStdN-Demi` / `ShoraiSansStdN-Medium` | `0*` / `16` | `未検証*` | `100%` | `8:2` | × | `#FFFFFF`, `#0000FF`, `#001CFF`, `#FF6400` |
| I/O 3000 | [Browserbase](https://www.browserbase.com/) | `editorial-bold` | `—` / `Noto Sans JP` | `0*` / `16` | `未検証*` | `100%` | `—` | × | `#000000` |
| I/O 3000 | [MAMORU](https://www.mamoru-kun.com/) | `editorial-bold` | `null`（DOM未抽出） | `—` | `—` | `—` | `—` | × | `#0D0E11`, `#F5F3EE`, `#FF4D2D`（規定値） |
| MUUUUU.ORG | [ファンテック サービスサイト](https://www.funtech.inc/ja/service) | `editorial-bold` | `degular-display` / `svc-Noto Sans JP` | `160` / `16` | `10.0x` | `100%` | `6:4` | × | `#15151A`, `#EDEDED`, `#FFFFFF`, `#DEDEDE` |
| MUUUUU.ORG | [Studio.Drop](https://drop.studio.design/ja/) | `editorial-bold` | `Plus Jakarta Sans` / `Gen Interface JP` | `144` / `15` | `9.6x` | `11%` | `6:4` | × | `#090909`, `#FFFFFF`, `#48C3D6`, `#FAFAFA` |
| MUUUUU.ORG | [NTT西日本 新卒採用WEBサイト](https://www.ntt-west.co.jp/newgrad/) | `editorial-bold` | `Termina-Regular` / `Noto Sans JP` | `67` / `14` | `4.79x` | `59%` | `8:2` | × | `#333333`, `#FFFFFF`, `#010101`, `#EEF3F7` |
| MUUUUU.ORG | [Suetsugu](https://suetsugu.ch/) | `jp-magazine` | `—` / `Junicode RegularCondensed` | `0*` / `16` | `未検証*` | `100%` | `—` | × | `#FEFBF8`, `#000000` |

> `*` 見出しが画像・SVG・Canvas 構成または `2.5x / 36px` 未満のため `pxScaleVerified: false` として `headingPx: 0` にサニタイズされたサイト（スクリプト側で `>= 4.5x` 目標値を付与）。

---

## 3. 実測 CSS DNA トレンド分析

1. **極端なジャンプ率 × タイトな欧文ディスプレイ組版**:
   - `pxScaleVerified: true` の 6 サイトにおける実測ジャンプ率は **`3.29x` 〜 `10.0x`**（中央値 `5.83x`）。特に `ファンテック`（`160px / 16px = 10.0x`, `line-height: 0.9`, `letter-spacing: -0.02em`）や `Studio.Drop`（`144px / 15px = 9.6x`, `line-height: 0.9`, `letter-spacing: -0.03em`）では、欧文ディスプレイ書体（`degular-display`, `Plus Jakarta Sans`）を極端な高倍率・負トラッキングで主役に据え、本文は和文ゴシック `15〜16px` で引き締める設計が顕著。
2. **角丸 0px（Anti-Box）構造の圧倒的優位**:
   - CSS DNA 取得済み 11 サイトのうち **8 サイト（72.7%）が `sharpCornerRatio: 1.0`（角丸 0〜2px 率 100%）** を記録。丸角カード中心の SaaS テンプレートとは明確に一線を画す（意図的に角丸を主表現とする `Studio.Drop` のみ `11%`）。
3. **非対称カラム比率（Asymmetric Split）と縦書きハイブリッド**:
   - 11 サイト中 8 サイトで非対称分割（`7:3`, `6:4`, `8:2`, `4:6`, `2:8`）を実測。
   - `writing-mode: vertical-rl` は 3 サイト（`古代焼きナウマン`, `茶仁颯燕`, `mei-sis`）で検出され、`7:3` または `2:8` の非対称余白と組み合わせて和風・情緒的リズムを構築している。
4. **抑制された無彩色基調 ＋ 高純度ワンポイント配色**:
   - ベースは `#000000` / `#111111` / `#15151A` / `#FFFFFF` / `#FAFAFA` / `#FEFBF8` の無彩色・オフホワイトが中心で、アクセントに `#001F28`＋`#C6B488`（金茶）、`#163AA7`（群青）、`#0000FF`×`#FF6400`（KYOTOPHONIE）、`#48C3D6`（シアン）等、1〜2 色に絞った高コントラスト設計が主流。

---

## 4. 検索動作確認 ＆ 次週への運用アクション

- **検索動作確認**（`design_radar.py brief "japanese editorial typography" --lane all --top 5 --json`）：
  1. `International Typographic Style: Diagonal Tension & Layered Cutout`（`swiss-poster` / `match_score: 10.819` — Taste Ledger の `1.387x` 重みが反映）
  2. `SANKOU! 2026 Japanese Vertical-Horizontal Hybrid & Broken Ma Layout`（`jp-magazine` / `match_score: 9.4`）
  3. `mount inc. Studio Craft — Japanese Graphic Grid Sensibility x Fluid Web Interaction`（`jp-magazine` / `match_score: 9.3`）
  4. `KYOTOPHONIE`（`editorial-bold` / `match_score: 9.15` — 本回巡回で新規追加）
  5. `Office Ben Ganz — Swiss Book-Spread Archive & Sculptural Whitespace`（`swiss-poster` / `match_score: 8.738`）

### 次週アクション
1. **Taste Ledger への `liked` / `avoid` テキスト蓄積**: 現在 `feedback_count: 1` だが `liked`・`avoid` が空配列のため、次回 `/design-system` 案件検収時に具体的ムーブを `--liked` / `--avoid` で記録し、勝率パターンの自動昇格ループを稼働させる。
2. **`60` 件上限到達に向けたスコア淘汰準備**: 現在 `49 / 60` 件。次回以降の巡回で `60` 件を超える見込みのため、`score` と `updated_at` による Zero-Net-Bloat 自動剪定が意図通り機能するか確認する。
3. **環境注意（要復旧）**: 起動時フックにて `G:\マイドライブ\git\nobuyukitakahashi\.git\index.lock`（`2026/12/17 14:20:27` 生成・`417,163` bytes、稼働中 `git` プロセスなし）の残留を確認済み。本レポート作成はコミットを行わず完了しているため、ユーザー側でロック解除・状態確認後に Git 同期を実施する。

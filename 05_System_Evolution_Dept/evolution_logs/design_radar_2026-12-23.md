# Weekly Design Sense Radar 進化レポート（2026-12-23）

- **実行日時**: 2026-12-23T00:22:52+09:00（`crawl-jp` 所要時間: `1m4s`）
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`（更新後 `60 / 60` 件）
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 `2` 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-23T00:22:52` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 動的コーパス件数 | `60` 件 | 上限 `60` 件到達（本回 `added: 9`, `updated: 3`, `pruned: 9` で Zero-Net-Bloat 維持） |
| Taste Ledger フィードバック数 | `2` 件 | `2026-12-22` に `castvision-corporate-redesign-2026` が新規記録（+1件） |
| 動的プリセット重み (`preset_weights`) | `swiss-poster: 1.387` / `fullscreen-showcase: 1.374` | 高評価案件 2 件により 2 プリセットが優先重み付け対象へ拡大 |
| 昇格済みユーザー好評価パターン | `1` 件 | `castvision-corporate-redesign-2026` の `liked` が自動昇格 |
| アクティブ Anti-Patterns | `5` 件 | デフォルト 4 件 ＋ `castvision-corporate-redesign-2026` 由来の回避パターン 1 件 |

### 蓄積レコード詳細（`design_taste_ledger.jsonl`）
1. `2026-12-13T10:00:53` | 案件: `2026-12-19_minamishinshu_hanazono_ad` | プリセット: `swiss-poster` | Tension: `5/5` | Overall: `24/25` | `liked: []`, `avoid: []`
2. `2026-12-22T23:37:55` | 案件: `castvision-corporate-redesign-2026` | プリセット: `fullscreen-showcase` | Tension: `5/5` | Overall: `23/25`
   - **Liked（自動昇格）**: `70:25:5 #00A273/#006B4B x #10241F tokens, 3 distinct skeletons (Bento+Simulator / 100svh 4-layer Z-parallax / Swiss 0px 2-pane sticky), .nw trailing clause lock across 6 viewport widths`
   - **Avoid（Anti-Pattern 昇格）**: `unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos`

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）
5. 375px 幅（iframe スクロールバー含む）における無防備な日本語末尾文節折り返し、およびモバイル HUD ロゴの `flex-shrink` による縮み込みを禁止する（*unprotected Japanese trailing clauses on 375px iframe scrollbars and flex-shrinkable mobile HUD logos*）

---

## 2. 日本語デザインギャラリー巡回 ＆ Headless CSS DNA 実測結果

`design_radar.py crawl-jp --limit-per-source 4 --strict` を実行（所要時間 `1m4s`、エラー・警告 `0` 件）：

- **巡回ソース**: `sankou`（SANKOU!）、`io3000`（I/O 3000）、`muuuuu`（MUUUUU.ORG）
- **抽出候補数**: `12` 件（各ギャラリー 4 件）
- **Headless CSS DNA 抽出成功**: `11 / 12` 件（`MAMORU` のみ `css_dna: null`）
- **取り込み結果**: `added: 9`, `updated: 3`, `pruned: 9`, `total_entries: 60`（上限 60 件到達に伴い低スコア/旧エントリ 9 件を自動剪定）

### 実サイト計測一覧（全 12 件）

| ソース | サイト名 | プリセット | Display / Body 書体 | 見出し / 本文 (px) | ジャンプ率 | 角丸0px率 | 非対称比 | 縦書き | 主要 HEX パレット |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| SANKOU! | [FAIRY TAIL 20周年特設サイト](https://sp.shonenmagazine.com/fairytail20th/) | `jp-magazine` | `Girassol, serif` / `Zen Kaku Gothic Antique, sans-serif` | `127` / `16` | `7.94x` | `100%` | `2:8` | ○ | `#000000`, `#FFFFFF`, `#6C5640`, `#F6E5CB` |
| SANKOU! | [THE FIRST MOVE PROJECT](https://thefirstmove.heralbony.jp/) | `editorial-bold` | `franklin-gothic-atf, Franklin Gothic Medium` / `dnp-shuei-gothic-gin-std, Hiragino Kaku Gothic ProN` | `62` / `16` | `3.88x` | `100%` | `4:6` | × | `#000000`, `#FFFFFF`, `#163AA7`, `#D9D9D9` |
| SANKOU! | [養生茶 茶仁颯燕ブランドサイト](https://brand.saninsaen.com/) | `jp-magazine` | `Ryumin Regular KL, serif` / `Ryumin Regular KL, serif` | `0*` / `15` | `未検証*` | `100%` | `2:8` | ○ | `#000000`, `#FAFAFA`, `#FFFFFF` |
| SANKOU! | [きびだんごの山方永寿堂](https://www.eijudo.co.jp/lp/standard/) | `jp-magazine` | `YakuHanJP, Zen Maru Gothic` / `YakuHanJP, Zen Maru Gothic` | `0*` / `16` | `未検証*` | `55%` | `—` | ○ | `#242424`, `#000000`, `#FFFFFF`, `#F4F0EA` |
| I/O 3000 | [GO運転管理](https://go-drive-management.com/) | `editorial-bold` | `TsukuARdGothicStd-B, sans-serif` / `TazuganeInfoStdN-Regular, sans-serif` | `64` / `16` | `4.0x` | `17%` | `4:6` | × | `#000000`, `#FFFFFF`, `#F0F5FB`, `#222222` |
| I/O 3000 | [若鮎こども園](https://wakaayukodomoen.ed.jp/) | `jp-magazine` | `YuMincho +36p Kana, 游明朝体` / `游ゴシック体, 游ゴシック` | `0*` / `16` | `未検証*` | `100%` | `7:3` | ○ | `#424242`, `#0C5900`, `#FFFFFF`, `#D9D9D9` |
| I/O 3000 | [MAMORU](https://www.mamoru-kun.com/) | `editorial-bold` | `null`（DOM未抽出） | `—` | `—` | `—` | `—` | × | `#0D0E11`, `#F5F3EE`, `#FF4D2D`（規定値） |
| I/O 3000 | [明治大学](https://www.meiji.ac.jp/) | `editorial-bold` | `—` / `Outfit, Zen Kaku Gothic New` | `0*` / `16` | `未検証*` | `17%` | `3:7` | × | `#201F25`, `#453288`, `#FFFFFF`, `#F2F0EE` |
| MUUUUU.ORG | [Zap Energy](https://zapenergy.com/) | `jp-magazine` | `Eliza, serif` / `FT System Blank, sans-serif` | `96` / `16` | `6.0x` | `100%` | `2:8` | × | `#000000`, `#FFFFFF`, `#F1F1F1`, `#F2FF92` |
| MUUUUU.ORG | [Ethnocare](https://ethnocare.ca/) | `editorial-bold` | `PPMonumentExtended, -apple-system` / `HelveticaNowDisplay, -apple-system` | `202` / `16` | `12.63x` | `81%` | `9:1` | × | `#FFFFFF`, `#000000`, `#E7E7E7`, `#666666` |
| MUUUUU.ORG | [喫茶くらや](https://kurayasoba.com/) | `jp-magazine` | `Noto Sans JP` / `Noto Sans JP` | `0*` / `16` | `未検証*` | `100%` | `—` | × | `#000000`, `#0000EE`, `#F0F0F0` |
| MUUUUU.ORG | [SUKI](https://suki-project.com/) | `jp-magazine` | `Noto Sans JP` / `Noto Sans JP` | `0*` / `16` | `未検証*` | `100%` | `—` | × | `#000000`, `#0000EE` |

> `*` 見出しが画像・SVG・Canvas 構成または `2.5x / 36px` 未満のため `pxScaleVerified: false` として `headingPx: 0` にサニタイズされたサイト（スクリプト側で `>= 4.5x` 目標値を付与）。

---

## 3. 実測 CSS DNA トレンド分析

1. **極端なジャンプ率とタイトな字間・行間（`3.88x` 〜 `12.63x`）**:
   - `pxScaleVerified: true` の 5 サイトにおける実測ジャンプ率は **`3.88x` 〜 `12.63x`**（中央値 `6.0x`）。
   - 今週新規取得の `Ethnocare`（`202px / 16px = 12.63x`, `letter-spacing: -0.06em`, `line-height: 1.0`, Display: `PPMonumentExtended`）や `Zap Energy`（`96px / 16px = 6.0x`, `letter-spacing: -0.04em`, `line-height: 1.0`, Display: `Eliza, serif`）、`FAIRY TAIL 20周年特設サイト`（`127px / 16px = 7.94x`, `line-height: 0.8`）など、ディスプレイ書体を極限まで拡大し、行間 `0.8`〜`1.0`・負トラッキングで凝縮させる設計が強い。
   - 和文丸ゴシック系見出しの `GO運転管理`（`TsukuARdGothicStd-B`, `64px / 16px = 4.0x`, `line-height: 1.2`）のように、親しみのある書体でもジャンプ率 4 倍以上で明確な階層差を作っている。
2. **角丸 0px（Anti-Box）構造の優位性と用途別の意図的角丸**:
   - CSS DNA 取得済み 11 サイト中 **7 サイト（63.6%）が `sharpCornerRatio: 1.0`（角丸 0〜2px 率 100%）** を維持。
   - 一方で、`GO運転管理`（`17%`）や `明治大学`（`17%`）のように角丸を多用するサイトでも、非対称分割（`4:6` / `3:7`）により均等ボックスの羅列を回避している。
3. **非対称カラム分割（`72.7%`）と和文縦書きハイブリッド（`36.4%`）**:
   - CSS DNA 取得済み 11 サイト中 **8 サイト（72.7%）で非対称分割**（`2:8` が 3 件、`4:6` が 2 件、`7:3`・`3:7`・`9:1` が各 1 件）を実測。特に `Ethnocare` の `9:1` や `明治大学` の `3:7` など大胆な左右偏重が見られる。
   - `writing-mode: vertical-rl` は **4 サイト（36.4%）**（`FAIRY TAIL`, `茶仁颯燕`, `きびだんごの山方永寿堂`, `若鮎こども園`）で計算済みスタイルから検出された。
4. **モノトーン高コントラスト基盤 ＋ 単一スポットカラー**:
   - `#000000` / `#201F25` / `#242424` / `#424242` と `#FFFFFF` / `#FAFAFA` / `#F4F0EA` を基調に、`#F2FF92`（ネオンライム：`Zap Energy`）、`#163AA7`（群青：`THE FIRST MOVE PROJECT`）、`#0C5900`（深緑：`若鮎こども園`）、`#453288`（紫紺：`明治大学`）といった単一アクセントを 3%〜16% 程度に抑えて配置する構成が主流。

---

## 4. 検索動作確認 ＆ 次週への運用アクション

- **検索動作確認**（`design_radar.py brief "japanese editorial typography" --lane all --top 5 --json`）：
  1. `International Typographic Style: Diagonal Tension & Layered Cutout`（`swiss-poster` / `match_score: 10.819` — Taste Ledger の `1.387x` 重みが反映）
  2. `SANKOU! 2026 Japanese Vertical-Horizontal Hybrid & Broken Ma Layout`（`jp-magazine` / `match_score: 9.4`）
  3. `mount inc. Studio Craft — Japanese Graphic Grid Sensibility x Fluid Web Interaction`（`jp-magazine` / `match_score: 9.3`）
  4. `若鮎こども園`（`jp-magazine` / `match_score: 9.15` — 本回巡回で更新）
  5. `KYOTOPHONIE`（`editorial-bold` / `match_score: 9.15`）

### 次週アクション
1. **上限 60 件到達後の Zero-Net-Bloat 監視**: 本回で `60 / 60` 件上限に到達し `pruned: 9` が正常作動した。来週も高スコアの最新サイトのみが残り、陳腐化した旧エントリが適切に入れ替わっているかを確認する。
2. **Taste Ledger の継続蓄積**: `castvision-corporate-redesign-2026` の登録により、`liked_patterns` と `anti_patterns` の自動昇格パイプラインが実稼働した。今後の `/design-system` 案件でも `design_radar.py feedback` を継続し、日本語文節折り返しやモバイル HUD 崩れ防止の知見を強化する。
3. **`MAMORU` の DOM 未抽出確認（必要時）**: `I/O 3000` 掲載の `MAMORU`（`https://www.mamoru-kun.com/`）は引き続き `css_dna: null` のため、JS描画遅延やアクセス制限の有無を必要に応じて `inspect-url` で確認する。

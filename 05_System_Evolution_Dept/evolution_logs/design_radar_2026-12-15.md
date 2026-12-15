# Weekly Design Sense Radar 進化レポート（2026-12-15）

- **実行日**: 2026-12-15
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-15T21:27:02` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 更新前コーパス件数 | `11` 件 | 初期シード＋JPギャラリー実測データ（MUUUUU.ORG / I/O 3000） |
| Taste Ledger フィードバック数 | `1` 件 | `2026-12-19_minamishinshu_hanazono_ad`（`2026-12-13` 記録） |
| プリセット別重み（`preset_weights`） | `swiss-poster: 1.387` | `tension_score: 5/5`, `overall_score: 24/25` により高張力ポスター系が最優先重み付け |
| 昇格済みユーザー好評価パターン | `0` 件 | `liked` 配列は未入力のため次回フィードバック時に言語化を推奨 |
| アクティブ Anti-Patterns | `4` 件 | デフォルト 4 件が継続有効 |

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）

---

## 2. 7大ギャラリー最新注目事例 ＆ CSS DNA 実測・手法抽出

Siteinspire / Godly（`recent.design`） / Awwwards / SANKOU! / I/O 3000 / Fonts In Use / Codrops の調査およびライブ URL の実測（`design_radar.py inspect-url`）から抽出した注目事例：

### A. Awwwards（2026年12月 SOTD 受賞作）
- **The Content Architecture** by Edoardo Lunardi（2026-12-15 SOTD / Developer Award）
  - **手法**: コードエディタ / IDE 風の構造ペインと ASCII タイポグラフィを組み合わせた技術系エディトリアルUI。角丸カードを排し、`1px` ヘアラインと等幅メタデータ指標で高い緊張感を維持。
- **Yehor Herasymenko '26**（2026-12-11 SOTD / `https://herasymenkox.com/`）
  - **実測 CSS DNA**: 背景 `#0B0B0B` × ライムグリーン `#CEE49F`・`sharpCornerRatio: 1.0`（100%シャープエッジ）・本文 `14px`（`Noto Sans JP` フォールバック検知）。「Moved 3%」思想によるオフアクシスなモジュラー配置。
- **Monument** by SERIOUS.BUSINESS（2026-12-10 SOTD）
  - **手法**: 画面幅いっぱいまで張った超コンデンスト見出し（約 `6.8x` ジャンプ率）と、矩形カードの単調さを断ち切る斜め多角形カット「Valley Facets」非対称分割。
- **Fine Acts** by Holographik（2026-12-13 SOTD）
  - **手法**: `7:5` の非対称展示型レイアウトと、境界線ではなくネガティブスペースと書体スケール差のみで章立てを行うエディトリアル・ストーリーテリング。

### B. SANKOU! ＆ I/O 3000（2026年11〜12月掲載・ライブ実測）
- **VUILD – Architecture, Democratized**（SANKOU! 2026-11-23 掲載 / `https://vuild.co.jp/`）
  - **実測 CSS DNA**: **ジャンプ率 `7.85x`（見出し `102px` / 本文 `13px`）**、フォント `soehne-kraftig, TsukuGoPro-B`、トラッキング `-0.03em`・行高 `0.94`、**`7:3` 非対称分割**、**シャープコーナー率 `100%`**、パレット `#3F3F3D` / `#EAE8E3` / `#5B5A58` / `#FFFFFF`。理想的な高張力エディトリアル基準値として新規取り込み。
- **SANKOU! 2026年12月掲載群（Studio.Drop / MIO DAIKANYAMA / URBAN RESEARCH 2026 Winter 等）**
  - **手法**: `writing-mode: vertical-rl` による縦組み明朝（`+0.3em` 以上の広め字間）とクリーンな横組みゴシックのハイブリッド、およびゲシュタルト近接性に基づく小・中・大の段階的余白（「間」）設計。
- **WORKSTYLE RESEARCH LAB.**（I/O 3000 / `https://workstyle-research.com/`）
  - **手法**: セミトランスペアレント・デザイン × YOHAK DESIGN STUDIO による、画面全体を斜めに横切る大胆な日本語タイポグラフィとビビッドなアクセント色（実測 `#0000EE` / `#000000`・`sharpCornerRatio: 1.0`）。
- **一般社団法人 プレシジョンヘルスケア研究機構（PHRO）**（I/O 3000 2026-12-11 掲載 / `https://www.j-phr.org/`）
  - **手法**: 温かみのある紙面系オフホワイトと余裕あるセクション余白により、画一的な医療・研究機関テンプレートを脱却した信頼感あるエディトリアル構成。

### C. Siteinspire / Godly（`recent.design`）
- **Siteinspire 2026 European Type-Forward Archive**
  - **手法**: 過度な WebGL や装飾モーションを排し、厳格な 12 カラムの欧州エディトリアル・グリッド、イタリック体セリフ × タイトなジオメトリックサンセリフ、40% 以上のネガティブスペースで画面を支配。
- **Godly / recent.design（Studio Size / Le:mma Studio 系譜）**
  - **手法**: `Monument Grotesk` / `Mono` 系に代表される極端なスケール差（約 `6.4x`）と、セルごとに比重を変えた非対称 Bento / 62:38 分割、スクロール連動のバリアブルフォント・ウェイト変化。

### D. Fonts In Use（2026年ポスター・エディトリアル）
- **Stummfilmfestival Näfels 2026 Poster** by Dafi Kühne
  - **手法**: `Recta` × `Anzeigen-Grotesk` / `Neue Aurora IX` を用いた `8.0x+` の極限ジャンプ率と、紙面エッジへ張り付くような緊張感あるスイス・タイポグラフィ。
- **SOFT RETURN – Archive of Quiet Transformations**（Johanna Schütze, 2026）
  - **手法**: `Alte Haas Grotesk` × `Geist Mono` × `Adobe Ming` の 3 書体・多言語ハイブリッド組版と、広い外側余白（欄外注記トラック）を活かした静謐なアーカイブ設計。
- **Typoposterized Exhibition Poster（Berlin 2026）**
  - **手法**: `Onlysans` × `FL Art Grotesk` の対比と外周 1px ルール線による展示ポスター構造。

### E. Codrops（2026年後半 Spotlight / インタラクション）
- **mount inc. Spotlight & GSAP Flip / ScrollTrigger レイアウト変容**（`https://tympanus.net/codrops/2026/10/14/mount-inc/`）
  - **手法**: 日本のグラフィックデザインに根差した厳格なグリッド・余白論理を土台に、スクロール連動の `GSAP Flip` レイアウト再編と `SplitText` による文字単位の動的展開を 60fps で統合。

---

## 3. 動的コーパス取り込み結果 ＆ 検索検証

構造化 JSON（14 件）を `design_radar.py ingest` で動的コーパスへ取り込み完了（Scratch JSON: `design_radar_ingest_2026-12-15.json`）。

```json
{
  "status": "INGESTED",
  "added": 14,
  "updated": 0,
  "pruned": 0,
  "total_entries": 25,
  "corpus_path": "C:\\Users\\nobuy\\.gemini\\runtime\\design-radar\\corpus.json"
}
```

- **上限管理（Zero-Net-Bloat）**: 上限 `60` 件に対し現在 `25` 件（`pruned: 0`）。
- **検索動作確認（`design_radar.py brief "asymmetric grid typography editorial 2026" --lane all --top 5 --json`）**:
  1. `Codrops 2026 — mount inc. Japanese Grid Rigor x GSAP Flip Scroll-Driven Layout Morphing`（`match_score: 12.38`）
  2. `Stummfilmfestival Näfels 2026 Poster by Dafi Kühne — Swiss Condensed Tension`（`match_score: 10.971` / `swiss-poster` 重み `1.387` 反映）
  3. `VUILD – Architecture, Democratized — Verified 7.85x Jump Ratio & 7:3 Asymmetric Grid`（`match_score: 10.96`）
  4. `The Content Architecture by Edoardo Lunardi — IDE Structural Grid & ASCII Typography`（`match_score: 10.92`）
  5. `Yehor Herasymenko '26 — Moved 3% Modular Grid & High-Contrast Lime Accent`（`match_score: 10.9`）

---

## 4. 次週への運用アクション

1. **Taste Ledger の `liked` / `avoid` 言語化強化**: 現在 `swiss-poster` に 1 件の高評価（`tension_score: 5`）が記録されているが、`liked` / `avoid` 項目が未記載のため、今後の `/design-system` 検収時には具体的な勝利パターン（例: `7:3 asymmetric split`, `7.8x+ display jump`）を明記して自己進化ループの解像度を高める。
2. **`inspect-url` による定量 CSS DNA 拡充**: 今回 `VUILD` で確認された `jumpRatio: 7.85` / `asymSplitRatio: "7:3"` のような実測値の収集を、Siteinspire・Awwwards の新規受賞作に対しても継続適用する。

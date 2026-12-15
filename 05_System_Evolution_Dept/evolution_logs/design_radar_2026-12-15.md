# Weekly Design Sense Radar 進化レポート（2026-12-15）

- **実行日**: 2026-12-15
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（更新前 `2026-12-15T21:27:04` → 取り込み後 `2026-12-15T21:32:08`）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 実行前コーパス件数 | `11` 件 | 初期シード 5 件＋既存収集 6 件（取り込み処理後は全 `24` 件） |
| Taste Ledger フィードバック数 | `1` 件 | `2026-12-19_minamishinshu_hanazono_ad`（`2026-12-13` 記録、`tension: 5/5`, `overall: 24/25`） |
| 動的プリセット重み（`preset_weights`） | `{"swiss-poster": 1.387}` | 初回実案件での高評価を受け、`swiss-poster` 系が `1.387x` に自動ブースト |
| 昇格済みユーザー好評価パターン | `0` 件 | 初回登録時に `--liked` / `--avoid` 未指定のため未昇格 |
| アクティブ Anti-Patterns | `4` 件 | デフォルト 4 件が継続有効 |

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）

---

## 2. 7大ギャラリー最新注目事例 ＆ 実測 CSS DNA（2026年11〜12月）

Siteinspire / Godly / Awwwards / SANKOU! / I/O 3000 / Fonts In Use / Codrops の調査、および主要実サイトに対する `design_radar.py inspect-url` 実測プローブ結果：

### A. Awwwards（2026年11〜12月 SOTD / SOTM）
- **The Content Architecture** by Edoardo Lunardi（2026-12-15 SOTD / Developer Award）
  - **手法**: 明暗シャープ分割（`#0B0C0E` × `#F4F4F0`）とドットマトリクスによる IDE／コードエディタ的構造。モノスペース書体主体で ASCII コンポーネントやテキストスパイラルを統合。
- **Yogi Suria — One Thread** by void-over-sentry（2026-12-14 SOTD / Developer Award）
  - **手法**: 1本の赤い線（`#E11D48`）を構造軸として複数章を繋ぐスクロール連動 3D ナラティブ。均等カードを排し、章ごとの非対称ステージングで視線を牽引。
- **Fine Acts** by HOLOGRAPHIK（2026-12-13 SOTD）
  - **手法**: 力強い `GT Walsheim` 見出しと大文字モノスペースメタラベルを、厳格な 12 カラム露出グリッド上へ配置。セクションごとに黒・イエロー・ピンク・ペールブルーへ劇的に地色を切り替える多色構成。
- **Monet 100** by übernatural & Egor Galiy（2026-12-06 SOTD）
  - **手法**: オールドレース `#FBF4E6` × ノーティカルネイビー `#1C2440` の厳格 2 色パレット。視覚変容のテーマに呼応し、スクロールで輪郭が揺らぐ動的タイポグラフィと美術館タイムライン UI を融合。
- **Grids** by Obys Agency（2026-11 SOTM / 11-02 SOTD）
  - **手法**: Columns／Van De Graaf（古典書籍比率）／Rectangular の各グリッドをインタラクティブに可視化。ラインハイト基準の整列線と、対称性を意図的に崩す「Crazy Mode」を搭載。

### B. Codrops（2026年12月 Spotlight / Case Study）
- **Daiki Fujita Portfolio 2026**（`daikifujita.com` / 2026-12-09 掲載）
  - **実測 CSS DNA**: **`jumpRatio: 18.83x`**（`226px` / `12px`）、`Inter Tight, Helvetica Neue`（`letter-spacing: -0.065em`, `line-height: 0.8`）、`sharpCornerRatio: 1.0`（100%）、パレット `#121212` / `#ECEAE4` / `#ECEBE6` / `#000000`。線形スキャン用の「Awake」モードと WebGL 浮遊探索の「3D Dream」モードを分離。
- **6G Studio Portfolio**（2026-12-04 掲載）
  - **手法**: サムネイルカードを平坦な 3 列に並べず、3D 螺旋（Helix）軌道へ空間配置し、「Zero Gravity」切替で散布させる WebGL/WebGPU 表現。
- **Grafik by Nick de Jardine**（2026-12-05 掲載）
  - **手法**: 10 種のカスタム描画ツールで訪問者が画面へ直接ドローイングできる参加型余白キャンバスと、AI エージェント向け構造化レイヤーの両立。

### C. Siteinspire（Minimal / Typographic Studio）
- **The Studio of Sergey Lisovskiy**（`lisovskiy.work`）
  - **実測 CSS DNA**: `jumpRatio: 2.63x`（`42px` / `16px`）、単一書体 `Apfel Grotezk`（`-0.04em`, `line-height: 1.0`）、**`3:7` 非対称分割**、`sharpCornerRatio: 1.0`（100%）、純黒白 `#000000` × `#FFFFFF`。
- **morefont / hello & goodbye / Studio Size 系譜**
  - **手法**: 画像依存を避け、1px 罫線で区切られた垂直タイポグラフィ・インデックスと、単一グロテスク書体のウェイト／サイズ対比のみでブランド格を構築。

### D. Godly（Tactile Editorial Brutalism）
- **Photo-Woven Headlines ＆ 0px Exposed Grid**（`offporter.com` / `mariavasilyeva.com` 等に見られる潮流）
  - **手法**: 画面幅大のヘッドライン文字の「間」へ高コントラスト写真を直接織り込む構成、水平フィルムストリップ＋垂直マージン文字、`0px` 角丸・`1px` 露出境界線・アーカイブ風メタ情報（号数・座標）による構造的緊張感の維持。

### E. SANKOU!（日本語エディトリアル・縦書き・ジャンプ率）
- **敷島住宅 65周年記念サイト**（`shikishima-j.co.jp/65th-anniversary/`）
  - **実測 CSS DNA**: **`jumpRatio: 5.13x`**（`77px` / `15px`）、`Dela Gothic One`（`+0.5em` 字間）× `Noto Sans JP`、**`writing-mode: vertical-rl`**、**`7:3` 非対称分割**、パレット `#000000` / `#FFFFFF` / `#00A0CA` / `#1B1C1C`。
- **月岡温泉 いま井**（`imai-tsukioka.com/`）
  - **実測 CSS DNA**: `Shippori Mincho B1` 単一書体（`+0.12em` 字間）、**`writing-mode: vertical-rl`**、`sharpCornerRatio: 1.0`（100%）、淡い青磁グレー `#DAE0DD` × 墨 `#232323` の静謐な「間」。
- **スタンスラジオ（stans Inc.）**（`radio.stans.jp/`）
  - **実測 CSS DNA**: `roc-grotesk` × `Gen Interface JP`、`sharpCornerRatio: 1.0`（100%）、ウォームグレー `#EAEAEA` × 焦茶 `#231815` × コバルトブルー `#0143D8` の一点差し。

### F. I/O 3000（2026年12月収録）
- **BRULO**（`brulo.jp/` / 2026-12-07 収録）
  - **実測 CSS DNA**: **`jumpRatio: 5.14x`**（`72px` / `14px`）、縦長コンデンスト `Bebas Neue`、**`6:4` 非対称分割**、`sharpCornerRatio: 0.86`、パレット `#000000` / `#0000EE` / `#FFFFFF` / `#F7F2E7`。
- **NEWTOWN**（`newtown.tokyo/` / 2026-12-04 収録）
  - **実測 CSS DNA**: 幅広ジオメトリック `Syne`、**`6:4` 非対称分割**、`sharpCornerRatio: 1.0`（100%）、パレット `#FFFFFF` / `#000000` / `#333333` / `#F8EEE3`。

### G. Fonts In Use（2026年アーカイブ実例）
- **The New Republic Website (2026)** by Pentagram（Eddie Opara, Jack Collins / Staff Pick）
  - **使用書体**: `Cosi Azure` × `Ikanseeyouall` × `Fakt` × `Tiempos`。ニュースメディア内の各連載枠に独立したマストヘッド書体と固有配色を与え、雑誌的ペーシングを Web へ移植。
- **Yearbook of Type #8, “History” (2026)** by Slanted Publishers
  - **使用書体**: `CoFo Raffiné`, `Suisse Int’l`, `Horizontype Mono`, `Candy Display` 等。多彩なディスプレイ書体標本を、ニュートラルな `Suisse Int’l`＋等幅索引と精密な出版グリッドで統御。
- **Seichō Matsumoto Novel Series (c. 2026)** by Kamil Rekosz, Rachel Ake
  - **使用書体**: `RL Aqva` × `Mabry`。彫刻的で異彩を放つディスプレイ書体と端正なサンセリフの対比、オフセンター配置の緊張感で日本推理小説シリーズの装丁を構成。

---

## 3. 動的コーパス取り込み結果 ＆ 検証

7大ギャラリー由来の 19 エントリ（うち 6 件は `inspect-url` による実測 `css_dna` 付与）を構造化 JSON にまとめ、`design_radar.py ingest` により動的コーパスへ取り込み完了。

```json
{
  "status": "INGESTED",
  "added": 19,
  "updated": 0,
  "pruned": 0,
  "total_entries": 24,
  "corpus_path": "C:\\Users\\nobuy\\.gemini\\runtime\\design-radar\\corpus.json"
}
```

- **上限管理（Zero-Net-Bloat）**: 上限 `60` 件に対し現在 `24` 件（`pruned: 0`）。
- **検索動作確認（`design_radar.py brief "asymmetric grid vertical-rl typography editorial 2026" --lane all --top 5 --json`）**:
  1. `Grids by Obys Agency — Interactive Van De Graaf & Swiss Grid Masterclass`（`swiss-poster` / `match_score: 15.202` — Taste Ledger の `1.387x` 重み適用）
  2. `Yearbook of Type #8, 'History' (2026) — Suisse Int'l x CoFo Raffine & Mono Grid`（`swiss-poster` / `match_score: 13.01`）
  3. `敷島住宅 65周年記念サイト — Vertical-rl Display x 7:3 Asymmetric & Dela Gothic One`（`jp-magazine` / `match_score: 10.93`）
  4. `The Content Architecture by Edoardo Lunardi — Split Light/Dark IDE Editorial & Monospace Architecture`（`editorial-bold` / `match_score: 10.92`）
  5. `Seicho Matsumoto Novel Series (2026) — RL Aqva x Mabry Book & Poster Tension`（`swiss-poster` / `match_score: 10.86`）

---

## 4. 次週への運用アクション

1. **Taste Ledger への `--liked` / `--avoid` 文字列昇格の徹底**: `feedback_count: 1` となり `swiss-poster` の重み学習は稼働したが、`liked_patterns` が空のままになっている。次回の実案件検収時は `design_radar.py feedback` 実行時に必ず `--liked "..."` と `--avoid "..."` を併記し、具体的な成功手法と禁止事項の自動昇格を発火させる。
2. **極端ジャンプ率＆非対称パターンの積極適用**: 今回実測した *Daiki Fujita*（`18.83x`, `-0.065em`, `lh 0.8`）、*BRULO*（`5.14x`, `6:4`）、*敷島住宅 65周年*（`5.13x`, `vertical-rl`, `7:3`）の CSS 数値を次回 `/design-system` 案件のトークン初期値として活用する。

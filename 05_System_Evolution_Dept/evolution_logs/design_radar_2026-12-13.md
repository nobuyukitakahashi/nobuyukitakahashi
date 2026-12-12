# Weekly Design Sense Radar 進化レポート（2026-12-13）

- **実行日**: 2026-12-13
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`
- **対象台帳（Taste Ledger）**: [`05_System_Evolution_Dept/state/design_taste_ledger.jsonl`](../state/design_taste_ledger.jsonl)（現在 0 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-13T00:01:40` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 更新前コーパス件数 | `18` 件 | 前回（2026-12-12）時点で初期シード5件＋13件 |
| Taste Ledger フィードバック数 | `0` 件 | 実案件 QA 5軸スコアの蓄積前（`preset_weights: {}`） |
| 昇格済みユーザー好評価パターン | `0` 件 | 案件完了時の `design_radar.py feedback` 蓄積待ち |
| アクティブ Anti-Patterns | `4` 件 | デフォルト 4 件が継続有効 |

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）

---

## 2. 7大ギャラリー最新注目事例 ＆ デザイン手法調査（2026年10〜12月中心）

Siteinspire / Godly / Awwwards / SANKOU! / I/O 3000 / Fonts In Use / Codrops の調査から抽出した個別作品・最新手法：

### A. Awwwards（2026年11〜12月 SOTD 受賞作）
- **Yehor Herasymenko '26**（2026-12-11 SOTD / Developer Award）
  - **手法**: `PP Neue Montreal`（タイトカーニング・オールキャップス見出し）× `Pangram Sans Mono`（微細仕様・リアルタイム時刻表示）。「Moved 3%」思想に基づき、計算されたモジュラーグリッドへ微細な構造オフセットと GSAP/WebGL モーションを注入。`#0B0B0B` ベースにライムグリーン `#CEE49F` の一点突破コントラスト。
- **Monument** by SERIOUS.BUSINESS（2026-12-10 SOTD）
  - **手法**: 画面幅を支配する超大型コンデンストキャピタル見出し（6.0x+ ジャンプ率）。砂漠の地層に着想を得た斜めカット・非対称「Valley Facets」パネルがテキスト領域を斜めに横断し、矩形カードの単調さを完全排除。
- **Ethiack** by Bürocratik（2026-12-12 SOTD）
  - **手法**: サイバーセキュリティ定番の「黒×ネオングリーン」を回避し、計算機的精密さと重厚なエディトリアル見出しを両立。ヒーロー見出し領域へのライブコード反応要素と高コントラストなモジュラー構成。
- **PDA Architecture** by StudioPaack & Thomas Monavon（2026-12-05 SOTD）
  - **手法**: 建築事務所向けの精密な空間エディトリアル・タイポグラフィ、モーダルモーフ遷移、動的ビフォー／アフタースライダー、縦横ハイブリッドスクロール。
- **Kiss Branding** by Beaucoup（2026-12-03 SOTD）
  - **手法**: 黒・白・鮮烈な赤（`#D30000`）の高緊張パレットと、横スクロール型ケーススタディ×スクロールテリングによる大胆なブランド階層。
- **Casa Momo** by Lucas Roßmann（2026-12-02 SOTD）＆ **Huxley Saga** by Studio Freight（2026-11-27 SOTD）
  - **手法**: 前者は温かみのあるニュートラル余白と静謐な空間グリッド、後者は画面外周にアンカーされたテレメトリUIグリッドとシネマティック表示の対比。

### B. I/O 3000 / Siteinspire / Godly 系（2026年11〜12月収録）
- **Office Ben Ganz**（I/O 3000 2026-11-16 収録 / スイス・モダニズム系）
  - **手法**: PIN–UP誌の文脈も踏まえた印刷書物の見開き（Book-Spread）ロジックをWebへ移植。精密ネオグロテスク書体による美術館アーカイブ風のメタデータ整列と、オブジェクトを際立たせる「彫刻的余白（能動的ネガティブスペース）」。
- **Hall Haus**（I/O 3000 2026-11-27 収録 / 空間デザイン・コレクティブ）
  - **手法**: 厳格な 12 カラム構造グリッドをベースに、建築・ストリートカルチャーの熱量、現代的グロテスク書体、GSAP スナップ／スライド遷移を統合。
- **株式会社コンセント（2026年11月リニューアル）**（I/O 3000 2026-11-30 収録）
  - **手法**: AI時代における均質・無機質なデザインへのカウンターとして「真っ新な紙に一本の線を引く」手描きの揺らぎと基本幾何学図形（丸・三角・四角）を、余白豊かなミニマルグリッドへ融合。
- **Set.Studio**（I/O 3000 2026-11-03 収録 / SANKOU!）
  - **手法**: グリッチ・SF的UIテクスチャと洗練されたタイポグラフィを、WCAG 2.2 AA 準拠の軽量・高速レスポンシブCSS設計で両立。

### C. Codrops（2026年後半 Spotlight / 実装トレンド）
- **mount inc. Studio Spotlight**（2026-10-14 掲載）
  - **手法**: 日本のグラフィックデザイン特有の厳格なグリッド・余白感覚と、コンセプト主導の流麗な Web インタラクションの高次元融合。表層的な流行エフェクトではなく論理的構造からタイポグラフィを組み立てる設計思想。

### D. Fonts In Use（2026年 ポスター・雑誌組版実例）
- **Bordello A Parigi ADE 2026 Poster** by Parade Studio
  - **手法**: カリグラフィカルな曲線書体 `Volpe` と鋭利でシャープな `Nosferatu`（Blaze Type）の異系統ディスプレイ対比をポスター主役に据えた緊張設計。
- **Revue des Livres et des Idées #1**（Paul Gacon）
  - **手法**: 個性的な `Malamocco` と学術的精密書体 `STIX Two` の組み合わせによる独立系思想誌の端正な誌面階層。
- **REVOLUTION 9（Noize Magazine Vol. 3 / 2026-09）**
  - **手法**: `Clarendon`・`Daft Font`・`Exposure` などセリフ×サンセリフ×手描きグランジ書体を構造グリッド上で意図的に衝突させる音楽誌的エディトリアル組版。

### E. SANKOU! 横断トレンド（日本語エディトリアル）
- **`writing-mode: vertical-rl` × 明朝体 × たっぷりの「間（ま）」**: 見出し・キャッチコピーのみ縦書き明朝（文字間 `+0.3em` 以上の広め設定で紙媒体のような抜け感を確保）とし、本文はクリーンな横書きゴシックでコントラスト（高ジャンプ率）を作るハイブリッド構成が引き続き主流。

---

## 3. 動的コーパス取り込み結果 ＆ 検証

新規調査した 15 エントリを構造化 JSON にまとめ、`design_radar.py ingest` により動的コーパスへ取り込み完了。

```json
{
  "status": "INGESTED",
  "added": 15,
  "updated": 0,
  "pruned": 0,
  "total_entries": 33,
  "corpus_path": "C:\\Users\\nobuy\\.gemini\\runtime\\design-radar\\corpus.json"
}
```

- **上限管理（Zero-Net-Bloat）**: 上限 `60` 件に対し現在 `33` 件（`pruned: 0`）。
- **検索動作確認（`design_radar.py brief "asymmetric grid typography editorial 2026" --lane all --top 5 --json`）**:
  1. `Yehor Herasymenko '26 — Moved 3% Swiss Grid & PP Neue Montreal x Mono`（`match_score: 10.9`）
  2. `Monument by SERIOUS.BUSINESS — Valley Facets Angular Grid & Frame-Filling Type`（`match_score: 10.9`）
  3. `SANKOU! 2026 Japanese Vertical-Horizontal Hybrid & Broken Ma Layout`（`match_score: 10.9`）
  4. `mount inc. Studio Craft — Japanese Graphic Grid Sensibility x Fluid Web Interaction`（`match_score: 10.8`）
  5. `Words of Type | Encyclopedia — Multilingual Illustrated Typographic Grid`（`match_score: 10.8`）

---

## 4. 次週への運用アクション

1. **実案件フィードバックによる Taste Ledger 育成**: 現在 `feedback_count: 0` のため、`/design-system` 案件の検収完了ごとに `design_radar.py feedback` を記録し、`preset_weights` およびプロジェクト固有 Anti-Pattern を動的学習させる。
2. **来週の重点観測ポイント**: Awwwards 12月下旬 SOTD および I/O 3000 年末アーカイブから、具体的な CSS Grid / `clamp()` ジャンプ率実測値・HEX パレットを追加抽出し、60件上限に向けたスコア淘汰サイクルを稼働させる。

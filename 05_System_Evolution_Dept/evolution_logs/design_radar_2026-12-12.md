# Weekly Design Sense Radar 進化レポート（2026-12-12）

- **実行日**: 2026-12-12
- **実行スクリプト**: [`.agents/scripts/design_radar.py`](../../.agents/scripts/design_radar.py)
- **対象コーパス**: `C:\Users\nobuy\.gemini\runtime\design-radar\corpus.json`
- **対象台帳（Taste Ledger）**: `05_System_Evolution_Dept/state/design_taste_ledger.jsonl`（現在 0 件）

---

## 1. Taste Ledger 直近評価傾向 ＆ Anti-Pattern 確認

`design_radar.py evolve-summary` 実行結果（`2026-12-12T18:58:56` 時点）：

| 項目 | 実測値 | 状態・所見 |
| :--- | :---: | :--- |
| 更新前コーパス件数 | `5` 件 | 初期シード 5 パターンのみ |
| Taste Ledger フィードバック数 | `0` 件 | 実案件 QA 5軸スコアの蓄積前（`preset_weights: {}`） |
| 昇格済みユーザー好評価パターン | `0` 件 | 今後の案件完了時 `design_radar.py feedback` 登録が課題 |
| アクティブ Anti-Patterns | `4` 件 | デフォルト 4 件が有効 |

### 有効な Anti-Patterns（禁止事項）
1. 均等な 3〜4 列の枠線付き角丸カードを連続配置しない（*Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.*）
2. Editorial / LP / Poster 案件で 2.5x 未満の弱気な見出し・本文ジャンプ率にしない（*Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.*）
3. エッジの緊張感やブリード（裁ち落とし）なしに、すべてのビジュアルをパディング付き安全箱へ閉じ込めない（*Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.*）
4. 汎用的な紫〜シアンの AI ネオングラデーションや過度なグラスモーフィズムぼかしを使わない（*Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.*）

---

## 2. 7大ギャラリー最新注目事例 ＆ デザイン手法調査（2025–2026）

Siteinspire / Godly / Awwwards / SANKOU! / I/O 3000 / Fonts In Use / Codrops の調査から抽出した注目事例および横断トレンド：

### A. Awwwards（SOTD / Typography Honors）
- **MONOLOG**（by Huy Nguyen）
  - **手法**: `Editorial New`（高コントラスト・ディスプレイセリフ）× `Fragment Mono`（技術メタデータ用等幅）の組み合わせ。GSAP によるシネマティックな章立てスクロール展開と抑制されたミニマルパレットで、カード枠に頼らないエディトリアル階層を構築。
- **Mosby's Files**（by Tubik）
  - **手法**: 初期アメリカ近代建築家のデジタルアーカイブ。CSS のみで実装したスキューモーフィックなフォルダタブ構造を採用し、重厚な調査資料を刊行物（Publication）のような明快な見出し・索引階層で整理。
- **project://cult**（by Based）
  - **手法**: CGI スタジオの実験的ポートフォリオ。ブルータリスト系の露出構造グリッドとカスタム 3D WebGL 表現・強烈なタイポグラフィ階層を統合。
- **a-lign studio**
  - **手法**: ミニマルながら高インパクトな書体ペアリングによるスタジオ・アイデンティティ設計。

### B. Codrops（Tympanus）
- **The Exat Microsite**（Studio Size for Hot Type）
  - **手法**: クロアチア・モダニズム（EXAT 51）着想のバリアブルフォント事例。ユークリッド距離計算によりカーソル近接度に応じてグリフグリッドのウェイト・色が動的変化し、`position: sticky` / GSAP `ScrollTrigger`＋`SplitText`＋Lenis でスクロール速度とフォント軸（weight / width 等）を連動。オフスクリーン停止・タッチ端末簡略化で描画負荷を制御。
- **Scroll-Based Layout Switch Animations**
  - **手法**: GSAP `ScrollTrigger` と `Flip` を組み合わせ、スクロール位置に応じて行・列リストからグリッドビューへとレイアウト構造自体を滑らかにモーフィングさせる動的構成転換。

### C. I/O 3000（日本・海外セレクト事例）
- **Husham Sam**（2026年8月収録）
  - **手法**: ミニマルなグリッド構成とトランジション、タイポグラフィ自体を建築骨格としたフルスクリーン・ナビゲーション設計。
- **Words of Type | Encyclopedia**（2026年6月収録 / Lisa Huang ら）
  - **手法**: 100 以上のタイポグラフィ用語を多言語スクリプト実例とカスタム図解イラストで解説する展覧会型モジュラーグリッド設計。
- **DELFONICS**（2026年9月収録）
  - **手法**: 文化発信型ブランドサイト。明快なグリッドと余白リズム、商品写真と抑制されたポップカラーの調和。
- **Favourite**（2026年4月収録）
  - **手法**: フラットかつシンプルなグリッドと緻密なタイポグラフィによる高い可読性設計。

### D. Fonts In Use（2026年ポスター・雑誌・Web組版実例）
- **Stummfilmfestival Näfels 2026 Poster**（Dafi Kühne）
  - **手法**: `Anzeigen-Grotesk / Neue Aurora IX` の極限コンデンス書体をポスター境界へロックし、幾何学サンセリフ `Recta` の副次情報と対比させるスイス・ポスター流テンション設計。
- **Vogue Japan（2026 Issues）**
  - **手法**: 個性的なディスプレイ書体 `Rauschen Max` を主軸に、ニュートラルな `Plain` を組み合わせたハイファッション誌の非対称見開き・余白設計。
- **US Open 2026 Poster**（Eugenia Mello）＆ **SAIBAI Website**（Studio RAN）
  - **手法**: Faire Type の `Print` / `Luma Sans` などインディーズ系書体を用いたポスター・Web 横断展開。
- **Adobe InDesign 2026（Flex Layout Graphic）**
  - **手法**: `Burghi`、`CoFo Kabeltouw`、`Adobe Clean` の異系統書体コーディネーション。

### E. SANKOU! / Siteinspire / Godly 横断トレンド
- **SANKOU!（日本語エディトリアル・和モダンWeb）**:
  - `writing-mode: vertical-rl` による**縦書き・縦組み**見出しと横書き本文のハイブリッド構成。
  - 見出し文字自体をメインビジュアル化する**高い文字ジャンプ率**。
  - **余白多め・抜け感**（日本的な「間」）と、均等3列を避けた**崩し・変則レイアウト**（写真・テキストのオフセット配置）。
- **Siteinspire / Godly（海外エディトリアル・ミニマル）**:
  - 単一ネオグロテスクファミリー内のウェイト・サイズ極端対比、または `Instrument Serif` / `Editorial New` × `PP Neue Montreal` / `Geist` × 等幅フォントの階層設計。
  - **露出グリッド線（1px〜2px ヘアライン）・クロスマーク（見当標）・刊行物メタデータ**（号数・仕様・タイムスタンプ）を構造装飾として活用し、ドロップシャドウや角丸カード枠を排除。

---

## 3. 動的コーパス取り込み結果 ＆ 検証

構造化 JSON（13 エントリ）を `design_radar.py ingest` により動的コーパスへ取り込み完了。

```json
{
  "status": "INGESTED",
  "added": 13,
  "updated": 0,
  "pruned": 0,
  "total_entries": 18,
  "corpus_path": "C:\\Users\\nobuy\\.gemini\\runtime\\design-radar\\corpus.json"
}
```

- **上限管理（Zero-Net-Bloat）**: 上限 `60` 件に対し現在 `18` 件（`pruned: 0`）。今後 `60` 件を超過した際は `score` および `updated_at` 降順ソートにより古い低スコア事例が自動淘汰される。
- **検索動作確認（`design_radar.py brief "editorial typography grid 縦書き" --lane editorial --top 3`）**:
  1. `SANKOU! 2026 Japanese Vertical-Horizontal Hybrid & Broken Ma Layout`（`jp-magazine`）
  2. `MONOLOG by Huy Nguyen — Editorial Serif x Monospace Storytelling`（`editorial-bold`）
  3. `Words of Type | Encyclopedia — Multilingual Illustrated Typographic Grid`（`editorial-bold`）

---

## 4. 次週への運用アクション（デザイン進化ループ接続）

1. **`/design-system` 案件終了時の Taste Ledger 還元**: 現在 `feedback_count: 0` のため、`02_Creative_Dept`・`07_QA_Dept` による制作検収後に `design_radar.py feedback --project <名> --preset <種別> --tension <1-5> --overall <1-25>` を実行し、実案件の嗜好重み付け（`preset_weights`）を育成する。
2. **来週巡回ターゲット**: 今回抽出された個別作品（MONOLOG、Mosby's Files、DELFONICS 等）の実レンダリング計測値が案件調査で得られた場合、具体的な `jump_ratio` 実測倍率や HEX パレットを `ingest` 上書きで高精度化する。

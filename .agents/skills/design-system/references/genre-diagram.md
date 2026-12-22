# Genre D：独立SVG図解・比較表・時系列・土木断面図・3D図版規約

## 1. 独立アセット分離の鉄則（インライン手書きSVG禁止）
- 図版を本文HTML内へ雑に手書き混入してはならない。必ず **単体 `.svg`（Python 座標計算スクリプト `build_diagram_*.py`、または概念イラスト・アイソメ図版における `banana_image.py generate --svg-layers` / Google Flow Image Editor ベクターSVG抽出）** として独立生成し、`verify_layout_geometry.py --mode diagram`（BBox 衝突・viewBox はみ出し 0件）および画像書き出し時の `verify_deliverables.py <対象> --decision-preflight`（手書きSVG風チープ感のゼロ出力トークン事前検査）を通過してから本文へ `<img src="...">` で配置する。

## 2. 座標・タイポ・視認性ルール
- **安全余白**: `viewBox="0 0 W H"` の外周最低 `24px` は描画禁止領域（`padding >= 24`）。
- **最小文字サイズ**: A4/Web 配置後の実寸で `8.5pt`（幅 `960px` のSVGなら `font-size >= 13px`）以上を厳守。
- **重なり防止**: テキスト同士の Bounding Box 交差 **0件**。線上のラベルには必ず白座布団（`paint-order: stroke; stroke: #FFFFFF; stroke-width: 4px;`）を敷く。
- **矢印・配線**: 直交ルーティング（水平・垂直折れ線）を基本とし、ラベル領域を貫通させない。
- **必須メタ要素**: 図タイトル・単位（m / m3 / 千円）・縮尺または模式図注記・凡例・一次出典を必ず図内に明記する。

## 3. CUD（カラーユニバーサルデザイン）標準パレット（`diagram-cud`）
白黒印刷・色覚多様性の両方で識別可能な6色＋線種/ハッチング併用を標準とする：
- 主体・構造物（濃紺）: `#005AFF` / `#1B365D`（実線）
- 警告・残置・乖離（朱赤）: `#FF4B00` / `#C2410C`（太実線＋斜線ハッチ）
- 比較・基準（青緑）: `#03AF7A`（破線 `stroke-dasharray="6,3"`）
- 補助・注記（黄土/琥珀）: `#D97706`（点線）
- 地盤・背景（薄灰）: `#E5E7EB` / 枠線 `#4B5563`
- テキスト（墨）: `#111827`

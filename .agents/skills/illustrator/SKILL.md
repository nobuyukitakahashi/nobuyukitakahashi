---
name: illustrator
description: Adobe Illustrator 2027（MCP/CLI）によるベクターロゴ・CMYK印刷入稿・DTP制作スキル（/illustrator）。
---

# ✒️ Adobe Illustrator ベクター・DTP・CMYK印刷データ専任スキル (`/illustrator`)

## 1. ディレクトリ規約
- 試作・JSX：`02_Creative_Dept/illustrator/drafts/<案件サブフォルダ>/`
- 中間成果物：`02_Creative_Dept/illustrator/final_outputs/<案件サブフォルダ>/`
- 最終納品先：`04_Delivery_Dept/outputs/illustrator/<案件サブフォルダ>/`（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `2. Adobe Illustrator` を更新）

## 2. デザイン品質ゲート（`design-system` 連動・脱テンプレ強制）
印刷技術合格のみの素人レイアウト（情報箇条書きパネル化・フリー書体単一ベタ打ち）を防ぐため、JSX実装前に [`design-system`](../design-system/SKILL.md) の自己改善5原則を強制適用する：
1. **参考DNA実測 ＆ 動的ブリーフ**: 支給見本・前年版がある場合は**面構成比率・余白率・色面積比（`70:25:5`）・ジャンプ率・書体ウェイト対比**をmm/px実測して踏襲する。新規クリエイティブ時は `python "$HOME/.local/bin/design_radar.py" brief "<案件>" --lane editorial` で構造パターンを取得する。
2. **商用DTPプロ書体プローブ強制（`M PLUS` / `Noto Sans` / `Arial` 思考停止ハードコード禁止）**: 実装前に必ず `app.textFonts` を実測照会し、Illustrator搭載の商用OpenType書体（`KozGoPr6N`・`KozMinPr6N` 小塚Pr6N / `DNPShuei*` 秀英体 / `RodinProN`・`Tsuku*` フォントワークス / `A-OTF*` モリサワ / 欧文 `DIN2014`・`FuturaBT`・`FranklinGothic` 等）を用途・階層別に選定する。無料Web/OS標準フォント1種での全要素ベタ打ちを禁止する。
3. **主従ジャンプ率（`2.5x〜6x`）＆ 強制減算パス**: 主役（対戦カード・メイン見出し・日時等）と補足注記のサイズ・ウェイト差を極大化し、同格サイズの縦並び箇条書きや不要な色付きバッジ乱発（装飾上限2個まで）を排除して白場の抜け感を確保する。

## 3. 実行手順（MCP `illustrator` ＆ CLI ハイブリッド）
詳細JSXパターンは [`references/extendscript-guide.md`](references/extendscript-guide.md) を参照。

1. **稼働・書体確認**: MCP `get_illustrator_status` または `node .agents/mcp/illustrator-mcp/cli.js status` 後、`app.textFonts` から利用可能な商用DTPプロ書体を特定（必要に応じ書体見本PNGを出力し実画像選定）。
2. **JSX ベクター構築**: `drafts/<案件サブフォルダ>/build_[テーマ名].jsx` を作成し、`execute_illustrator_jsx` または `cli.js exec --file <jsx>` で実行。
   - **CMYK厳守**: `DocumentColorSpace.CMYK`・`new CMYKColor()`・名前付きスウォッチ（`doc.swatches`）を使用。
   - **座標系・光学センタリング**: `artboardRect = [left, top, right, bottom]` は Y上向き正、`rectangle(top, left, width, height)` の引数順に注意。バッジ・枠内文字は仮アウトライン `createOutline().geometricBounds` 実測で光学中央に配置する。
3. **機械プリフライト ＆ 美的視覚監査ループ**:
   - **印刷・ベクター機械検査（必須）**: `cli.js preflight`（MCP `preflight_illustrator_document`）を実行し、**CMYK カラースペース・総インキ量 `TAC <= 300%`（ドロップシャドウ `K100` 厳守）・RGB残存ゼロ・Pathfinder 針状鋭角スパイク（`< 6°`）ゼロ** を `passed: true` で確認する。
   - **視覚・審美・原本忠実性監査**: `export_artboard_png`（`cli.js export-png --out <png> --scale 200`）で200% PNGを出力し、`read_file` で参考見本との並び比較・ジャンプ率・白場の抜け感・文字詰め・無断追記ゼロを監査する。
4. **独立QA検収・保存・納品**: `save_illustrator_document`（入稿版は `--outline-text true --preflight true`）で `.ai`/`.pdf`/`.svg`/`.eps` と `content_[テーマ名].md` を保存。**`qa-verifier` には機能要件だけでなく「参考見本画像（ある場合）との美的比較」および「`design-system` 5軸審美ルーブリック＋美的減点即 `FAIL` ゲート（タイポ画一化・余白不足・過剰装飾の棄却）」を合格基準として必ず渡し**、合格後に `04_Delivery_Dept/outputs/illustrator/<案件サブフォルダ>/` へ納品・`INDEX.md` 更新。

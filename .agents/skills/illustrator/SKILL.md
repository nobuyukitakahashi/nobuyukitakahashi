---
name: illustrator
description: Adobe Illustrator 2027（MCP/CLI）によるベクターロゴ・CMYK印刷入稿・DTP制作スキル（/illustrator）。
---

# ✒️ Adobe Illustrator ベクター・DTP・CMYK印刷データ専任スキル (`/illustrator`)

## 1. ディレクトリ規約
- 試作・JSX：`02_Creative_Dept/illustrator/drafts/<案件>/` ／ 中間成果物：`02_Creative_Dept/illustrator/final_outputs/<案件>/`
- 最終納品先：`04_Delivery_Dept/outputs/illustrator/<案件>/`（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `2. Adobe Illustrator` を更新）

## 2. デザイン品質ゲート（`design-system` 連動・脱テンプレ強制）
JSX実装前に [`design-system`](../design-system/SKILL.md) の自己改善5原則を強制適用する：
1. **参考DNA実測 ＆ 動的ブリーフ**: 支給見本・前年版は**面構成比・余白率・色面積比（`70:25:5`）・ジャンプ率・ウェイト対比**をmm/px実測して踏襲。新規は `python "$HOME/.local/bin/design_radar.py" brief "<案件>" --lane editorial` を参照。
2. **商用DTPプロ書体プローブ強制**: 無料/OS標準書体（`M PLUS` / `Noto Sans` / `Arial` 等）の単一ベタ打ちを禁止し、必ず `app.textFonts` から商用OpenType書体（小塚Pr6N・秀英体・ロダン/筑紫・モリサワ・欧文DIN/Futura等；詳細は [`references/extendscript-guide.md`](references/extendscript-guide.md) §4）を階層別に選定する。
3. **主従ジャンプ率（`2.5x〜6x`）＆ 減算パス**: 同格縦並び箇条書きやバッジ乱発（装飾上限2個）を排し、白場の抜け感を確保する。

## 3. 実行手順（MCP `illustrator` ＆ CLI ハイブリッド）
詳細JSX構文・座標系・ラスタTAC補正は [`references/extendscript-guide.md`](references/extendscript-guide.md) を参照。

1. **稼働・書体確認**: `get_illustrator_status`（`node .agents/mcp/illustrator-mcp/cli.js status`）後、`app.textFonts` で商用書体を特定。
2. **JSX ベクター・配置画像構築**: `drafts/<案件>/build_[テーマ名].jsx` を作成・実行。
   - **CMYK ＆ ラスタTAC管理**: `DocumentColorSpace.CMYK`・`new CMYKColor()` を使用。配置・埋め込み写真（TIFF/PSD等）も暗部シャドウの総インキ量が **`TAC <= 300%`（新聞紙等は指定上限）** に収まるよう事前UCR/GCR補正する。
   - **座標系・光学中央**: Y上向き正、`rectangle(top, left, w, h)` 引数順に注意し、枠内文字は仮 `createOutline().geometricBounds` 実測で光学センタリング（リメイク時はパーツ個別の原本バウンディング座標と照合）。
3. **機械プリフライト ＆ 視覚監査**:
   - **機械検査（必須）**: `cli.js preflight`（`preflight_illustrator_document`）で **ベクター・テキスト・配置/埋め込みラスタ画像の全要素が CMYK・`TAC <= 300%`・RGB残存ゼロ・鋭角スパイク（`< 6°`）ゼロ**（`passed: true`）であることを確認。
   - **視覚監査**: `cli.js export-png --out <png> --scale 200` を `read_file` で目視し、参考見本との整合・ジャンプ率・無断追記ゼロを確認。
4. **独立QA・納品**: `save_illustrator_document`（入稿版は `--outline-text true --preflight true`）で `.ai`/`.pdf`/`.svg` と `content_[テーマ名].md` を保存。`qa-verifier` に機能要件＋参考見本比較＋`design-system` 5軸審美ルーブリック（美的減点即 `FAIL` ゲート）を渡して `PASS` 取得後、`outputs/illustrator/<案件>/` へ納品。

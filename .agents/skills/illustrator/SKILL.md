---
name: illustrator
description: Adobe Illustrator 2027（MCP/CLI）によるベクターロゴ・CMYK印刷入稿・DTP制作スキル（/illustrator）。
---

# ✒️ Adobe Illustrator ベクター・DTP・CMYK印刷データ専任スキル (`/illustrator`)

## 1. ディレクトリ規約
- 試作・JSX：`02_Creative_Dept/illustrator/drafts/<案件サブフォルダ>/`
- 中間成果物：`02_Creative_Dept/illustrator/final_outputs/<案件サブフォルダ>/`
- 最終納品先：`04_Delivery_Dept/outputs/illustrator/<案件サブフォルダ>/`（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `2. Adobe Illustrator` を更新）

## 2. 実行手順（MCP `illustrator` ＆ CLI ハイブリッド）
詳細JSXパターンは [`references/extendscript-guide.md`](references/extendscript-guide.md) を参照。

1. **稼働確認**: MCP `get_illustrator_status` または `node .agents/mcp/illustrator-mcp/cli.js status`。
2. **JSX ベクター構築**: `drafts/<案件サブフォルダ>/build_[テーマ名].jsx` を作成し、`execute_illustrator_jsx` または `cli.js exec --file <jsx>` で実行。
   - **CMYK厳守**: `DocumentColorSpace.CMYK`・`new CMYKColor()`・名前付きスウォッチ（`doc.swatches`）を使用。
   - **座標系注意**: `artboardRect = [left, top, right, bottom]` は Y上向き正、`rectangle(top, left, width, height)` の引数順に注意。
3. **機械プリフライト ＆ 視覚監査ループ**:
   - **印刷・ベクター機械検査（必須）**: `cli.js preflight`（MCP `preflight_illustrator_document`）を実行し、**CMYK カラースペース・総インキ量 `TAC <= 300%`（ドロップシャドウ `K100` 厳守）・RGB残存ゼロ・Pathfinder 針状鋭角スパイク（`< 6°`）ゼロ** を `passed: true` で確認する。
   - **視覚・原本忠実性監査**: `export_artboard_png`（`cli.js export-png --out <png> --scale 200`）で200% PNGを出力し、`read_file` で余白・クリアランス・原本にない文言の無断追記ゼロを監査する。
4. **保存・納品**: `save_illustrator_document`（入稿版は `--outline-text true --preflight true`）で `.ai`/`.pdf`/`.svg`/`.eps` と `content_[テーマ名].md` を保存し、`qa-verifier` 合格後に `04_Delivery_Dept/outputs/illustrator/<案件サブフォルダ>/` へ納品・`INDEX.md` 更新。

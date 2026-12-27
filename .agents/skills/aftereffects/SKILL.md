---
name: aftereffects
description: Adobe After Effects 2027（MCP/CLI）によるモーショングラフィックス・TVCM・.aep制作スキル（/aftereffects）。
---

# ✨ Adobe After Effects モーション・VFX制作専任スキル (`/aftereffects`)

## 1. ディレクトリ規約
- 試作・JSX・監査PNG：`02_Creative_Dept/aftereffects/drafts/<案件サブフォルダ>/`
- 中間成果物：`02_Creative_Dept/aftereffects/final_outputs/<案件サブフォルダ>/`
- 最終納品先：`04_Delivery_Dept/outputs/aftereffects/<案件サブフォルダ>/`（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `Adobe After Effects 2027` を更新）

## 2. デザイン自己改善5原則（TVCM・モーション必須／詳細：[`pipeline-and-rubric.md`](../design-system/references/pipeline-and-rubric.md) §0）
1. **視覚先決2段階**: 本JSX前に **余白率 `35〜50%`**・視線導線の低要素ラフを視覚確認してから実装。
2. **強制減算＆装飾上限**: 初稿から不要装飾を削除。**装飾レイヤー最大2個/カット**（透かし英字・上下飾り帯・多重境界線は原則禁止、残す際は理由を1行明記）。
3. **素材アスペクト保護**: 支給写真・ロゴは **元比率で全幅（`1920×1080` 等）または `60%` 以上** を既定とし、**`<40%` 端スリット押し込み・縦長強制トリミング禁止**（例外は事前確認）。
4. **タイポ階層固定**: 全極太・斜体・帯乗せ画一化を禁止し、`Hero(Black大) / Sub(Med-Bold小・広字間) / Caption(Reg非斜体)`＋**帯乗せ文字1カット最大1行** を固定。
5. **DNA抽出＆美的QA**: 参考CMから **余白率・色面積比（`70:25:5`）・装飾数** を数値抽出し、美的減点ゲート（過剰装飾・`<40%` 端押し込み・色数超過・余白不足・タイポ画一化で即 `FAIL`）を通過。

## 3. 実行手順（MCP `aftereffects` ＆ CLI／詳細：[`references/extendscript-guide.md`](references/extendscript-guide.md)）
1. **稼働確認**: MCP `get_aftereffects_status`（`node .agents/mcp/aftereffects-mcp/cli.js status`）。既存 `.aep` は `get_project_summary`（`cli.js summary --file <.aep>`）。
2. **ラフ確認 ➔ JSX 構築**: §2 とDNAを反映し、`drafts/<案件>/build_[テーマ].jsx` を `execute_aftereffects_jsx`（`cli.js exec --file <jsx>`）で実行（同期 `renderQueue.render()` 禁止・`proj.save()` まで／1始まりインデックス＆`beginUndoGroup` 厳守）。
3. **視覚監査 ＆ 減算ループ**: `export_comp_frame_png`（`cli.js export-png --out <png> --comp <Comp> --time <秒>`）出力フレームを `read_file` し、レイアウトと §2（減算/装飾上限2/素材保護/タイポ階層）を監査・修正。
4. **正常終了・書き出し・納品**: `cli.js save --out <.aep>` 後、**必ず `quit_aftereffects`（`cli.js quit`：`app.quit()`）でクリーン終了**（クラッシュ修復・セーフモード防止）。`cli.js render --project <.aep> --comp <Comp> --out <.mp4> [--om-template <名>]`（`aerender`・孤立 `.m4v`/`.aac` 自動清掃）後、`qa-verifier`（技術＋美的即FAILゲート）合格で `04_Delivery_Dept/outputs/aftereffects/<案件>/` へ納品・`INDEX.md` 更新。
- **撮影・画面処理・カット割り基準**: `global-master-rules` §9（富野×宮崎 [`QUICKREF`](file:///G:/マイドライブ/git/antigravity/animation/manual/QUICKREF_コンテ演出・禁止則カード.md)／ダブラシ・半露出[乗算]・スーパー[加算]・透過光・`Fix-PAN-Fix`・O.L.最小8f・背景1コマ移動）を準用。

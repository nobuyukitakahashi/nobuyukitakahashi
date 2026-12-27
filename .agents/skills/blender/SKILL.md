---
name: blender
description: Blender 5.3/5.2（MCP・Headless CLI）による3Dモデリング・CG・アニメーション制作（/blender）。
---

# 🎨 Blender 3Dモデリング・CG・アニメーション専任スキル (`/blender`)

## 1. ディレクトリ規約
- 試作・スクリプト：`02_Creative_Dept/blender/drafts/<案件サブフォルダ>/`
- 中間成果物：`02_Creative_Dept/blender/final_outputs/<案件サブフォルダ>/`
- 最終納品先：`04_Delivery_Dept/outputs/blender/<案件サブフォルダ>/`（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `1. Blender` を更新）

## 2. 最適モデル Tier ＆ 接続規約
- **モデル基準**（`global-master-rules` §1〜2 準拠）：
  - **Tier 1**（一覧確認・単体配置・単純移動/リネーム/単色変更）：`Gemini 4 Hydrogen (Low/Medium)`（`gemini-4-hydrogen-low`）
  - **Tier 2**（`bpy`/`bmesh` 造形・ノード・リギング・アニメ・空間計算・デバッグ）：**`Gemini 4 Neon (High)`**（`gemini-4-neon-high`）
  - **Tier 3**（極限幾何・連続エラー再試行時）：**`Gemini 4 Neon (XHigh)`**（`gemini-4-neon-xhigh`）
  - **Tier 4**（長尺映像参照・GUI視覚照合中心）：`Gemini 4 Carbon (Medium/High)`
- **接続チェック（Blender 5.3 優先・5.2 互換 / Headless CLI 標準）**:
  - 通常制作・レンダリングは **Headless CLI**（`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe --background --python <script.py>`、未導入時は `5.2` へフォールバック）を第一選択とする（常時MCPトークン消費ゼロ）。
  - Blender GUI とのリアルタイム同期が必要な場合のみ、オンデマンドプラグイン `[blender-live-plugin](customization://blender-live-plugin)` をライブONにして `get_objects_summary` / `execute_blender_code`（戻り値は必ず `result = {...}` の dict）を使用する。

## 3. `bpy` / `bmesh` 制作鉄則
- シェーダーノードは名前ではなく `type`（`"BSDF_PRINCIPLED"` 等）で検索する。
- 原画色彩忠実再現時は `scene.view_settings.view_transform = 'Standard'`。
- **Blender 5.2/5.3 MP4出力順序**: 必ず先に `scene.render.image_settings.media_type = 'VIDEO'` ➔ 次に `file_format = 'FFMPEG'`（逆順は `Enum 'FFMPEG' not found` エラー）。
- **4:3 → 16:9 縦切れ防止**: 焦点距離を `lens_16_9 = lens_4_3 * 0.75`（または `sensor_fit = 'VERTICAL'`）へ補正し、背景横幅も拡張。
- 複数面図からの造形は正面・側面輪郭LUT＋コンフォーマル曲面投影、空間曲線パーツ（アンテナ・尻尾等）と球体は3D球心へ貫入接続。
- **マスコット造形・3Dアニメ（v7/v8しわゼロ変形）・同期SE生成**: 着手前に [`references/mascot-animation-v8.md`](references/mascot-animation-v8.md) を参照。
- **プロシージャル・ノード開発（Geometry / Shader / Compositor・5.x SDF/Grid/XPBD）**: [`references/procedural-nodes-5x.md`](references/procedural-nodes-5x.md) を参照し、`inspect_node_trees.py catalog` で実機ソケット確認 ➔ 描画前に `inspect_node_trees.py verify <target> --strict` を通過させる。
- **質感数値レシピ・Line Art・5.x ViewLayerマルチパス・照明基準**: [`references/material-and-scene-recipes-5x.md`](references/material-and-scene-recipes-5x.md) を参照（仕様真実源は常に①実機 `inspect_node_trees.py` ➔ ②公式API MCP/上流レーダーを優先）。

## 4. 機械プリフライト ＆ 視覚監査・納品
1. 書き出した `.png` / 透過 `.mov` / `.mp4` に `python .agents/skills/blender/scripts/verify_render_frame.py <path>`（Solidify輪郭案件は `--check-outline` 併用）を実行し、4辺見切れ（特に `y=0` 上端切断）・白飛び・底辺輪郭埋没が `PASS` であることを確認後、`read_file` で正面・側面・斜め3/4・背面まで目視監査する。
2. `qa-verifier`（`global-master-rules` §5）で検収後、`.blend` / `.glb` / `.png` / `.mp4` / `content_[テーマ名].md` を `final_outputs/` ➔ `04_Delivery_Dept/outputs/blender/<案件サブフォルダ>/` へ納品し `INDEX.md` を更新。
- **カメラ・演出・カット割り基準**: `global-master-rules` §9（富野×宮崎 [`QUICKREF`](file:///G:/マイドライブ/git/antigravity/animation/manual/QUICKREF_コンテ演出・禁止則カード.md)／目線やや下・「真」4アングル禁止・T.U./Dolly vs ズーム区別・`verify_storyboard.py --strict`）を準用。

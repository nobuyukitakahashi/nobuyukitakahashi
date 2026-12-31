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
- **接続（Blender 5.3優先・5.2互換 / Headless CLI標準）**: 通常制作は `blender.exe --background --python <script.py>` を第一選択とし、GUI同期時のみオンデマンド `[blender-live-plugin](customization://blender-live-plugin)` の `get_objects_summary` / `execute_blender_code`（戻り値 `result = {...}` dict）を使用。

## 3. `bpy` / `bmesh` 制作鉄則
- シェーダーノードは `type`（`"BSDF_PRINCIPLED"` 等）で検索。原画色彩忠実再現は `view_transform = 'Standard'`。
- **MP4出力順序**: 先に `media_type = 'VIDEO'` ➔ 次に `file_format = 'FFMPEG'`（逆順エラー）。
- **4:3→16:9 縦切れ防止**: `lens_16_9 = lens_4_3 * 0.75`（または `sensor_fit = 'VERTICAL'`）。
- 複数面図は輪郭LUT＋コンフォーマル投影、曲線パーツは球心へ貫入接続。
- **リファレンス**: マスコット/3Dアニメは [`mascot-animation-v8.md`](references/mascot-animation-v8.md)、全身物理モーション＆Cascadeur連携（GNM V4 / マスコットv8 2系統ブリッジ）は [`cascadeur-bridge.md`](references/cascadeur-bridge.md)、5.xノード開発は [`procedural-nodes-5x.md`](references/procedural-nodes-5x.md)（`inspect_node_trees.py catalog` / `verify --strict`）、質感・Line Art・マルチパス・照明・Cycles OptiX高速化は [`material-and-scene-recipes-5x.md`](references/material-and-scene-recipes-5x.md)、人体・88関節リグ・写真/動画3D顔復元＆全身合体・OpenXR表情制御は [`gnm-human-model.md`](references/gnm-human-model.md)（`gnm_blender_bridge.py` / `gnm_prediction_bridge.py`）。

## 4. プリフライト・Gate-1 3DCG先行警告・自動矛盾検収・納品
1. **Gate-1（3DCG＋マネキン段階）先行確認警告**：3DCGを下敷きにAI水彩・イラスト・動画へ変換する案件では、いきなりAI描画へ進まず **「Blender 3DCG段階で空間・小道具・立ち位置・視線を指示・確認する方が圧倒的に高効率で手戻りが発生しない」旨を必ず警告・提示** し、3D＋マネキン一覧での合意（または3D自動検査 `PASS`）後にAI変換を実行する。
2. **3D物理・生活常識＆3D↔AI矛盾の自動検査**：出力 `.png`/`.mov`/`.mp4` に `python .agents/skills/blender/scripts/verify_render_frame.py <path>`（`--check-outline` / `--check-halo`）を実行し、さらに①小物の天板めり込み（`Z < tabletop_z`）・AABB干渉・レンズ近接遮蔽ゼロ、②人物のカメラ光線死角重なり・実寸身長比・視線方向・玄関土間（靴）/室内床（靴下）境界、③窓・二重カーテン層数・道路貫通/周辺街並み連続性、④3D原画vsAI画の偽窓捏造ゼロ・上流間取り/小道具設定資料との単一正本一致を機械検査＋`read_file` 原寸並置目視で確認する。
3. `qa-verifier`（3Dカメラ原画と最終画の1対1照合必須）検収後、`final_outputs/` ➔ `04_Delivery_Dept/outputs/blender/<案件>/` へ納品し `INDEX.md` 更新。演出・カット割りは `global-master-rules` §9 準拠。

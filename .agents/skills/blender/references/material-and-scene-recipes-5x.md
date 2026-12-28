# Blender 5.x 質感数値レシピ・マルチパス背景・照明カメラ設計リファレンス

市販実践書（質感・背景・5.x入門）から人間のGUIマウス操作手順と旧版4.x廃止UIをすべて削ぎ落とし、**公式APIドキュメントには載っていない「現実材質の審美パラメータ辞書」「2D/イラスト連携マルチパス設計」「照明・カメラ数値基準」** のみを **Blender 5.3 実機API（`bpy`）** に変換・結線実証したリファレンスです。

> **最優先原則（推測禁止）**: ノードの `bl_idname` や有効ソケット名は記憶に頼らず必ず `inspect_node_trees.py catalog` で実機確認し、レンダリング前に `inspect_node_trees.py verify <target> --strict` を通過させること（詳細：[`procedural-nodes-5x.md`](procedural-nodes-5x.md)）。

---

## 1. Principled BSDF 物理アルベド・金属・屈折（IOR）実測基準表

### 1.1 非金属アルベド（Base Color 明度クランプ）＆ プラスチック粗さ
- **物理明度レンジ（厳守）**: 非金属の `Base Color` 明度（HSVの `V`）は **`0.009 〜 0.875`** に収める（`0.000` 完全黒や `1.000` 完全白はGI反射・陰影階調が破綻しCG臭くなる）。
- **プラスチック (`Metallic = 0.0`)**:
  - 新品・光沢成形品: `Roughness = 0.20 〜 0.30`
  - 日常使用プラスチック: `Roughness = 0.40 〜 0.50`

### 1.2 純金属10種の測定ベースカラー辞書（`Metallic = 1.0`）
金属は周囲の映り込みで質感が決まるため、**単色ワールド背景を禁止し必ずHDRI環境テクスチャまたは周囲オブジェクトを配置**する。

| 金属名 | Linear RGB `(R, G, B)` | sRGB HEX目安 | Roughness 状態別目安 |
| :--- | :--- | :---: | :--- |
| **鉄 (Iron)** | `(0.560, 0.570, 0.580)` | `#C5C7C8` | 鋳鉄・塗装下地 `0.40〜0.65` |
| **銀 (Silver)** | `(0.972, 0.960, 0.915)` | `#FCFAF5` | 鏡面宝飾 `0.02〜0.10` / くすみ `0.25` |
| **アルミニウム** | `(0.913, 0.921, 0.925)` | `#F5F6F6` | 新アルミサッシ `0.40〜0.50` / 古アルミ `0.60〜0.70` |
| **金 (Gold)** | `(1.000, 0.766, 0.336)` | `#FFE39D` | 鏡面 `0.05〜0.15` / ヘアライン `0.25〜0.35` |
| **銅 (Copper)** | `(0.955, 0.637, 0.538)` | `#FAD1C2` | 新品銅 `0.10〜0.25` / 酸化前くすみ `0.35〜0.50` |
| **クロム (Chrome)** | `(0.550, 0.556, 0.554)` | `#C4C5C4` | 新品クロムめっき・鏡面ステン `0.00〜0.10` |
| **ニッケル (Nickel)** | `(0.660, 0.609, 0.526)` | `#D4CDC0` | 工業めっき・硬貨 `0.15〜0.35` |
| **チタン (Titanium)** | `(0.542, 0.497, 0.449)` | `#C2BBB3` | マット筐体・時計 `0.25〜0.45` |
| **コバルト (Cobalt)** | `(0.662, 0.655, 0.634)` | `#D5D4D0` | 合金工具 `0.20〜0.40` |
| **プラチナ (Platinum)** | `(0.672, 0.637, 0.585)` | `#D6D1C9` | 宝飾鏡面 `0.02〜0.12` |

- **金属 Roughness 劣化スケール共通基準**: `0.0〜0.1` 新品ステンレス/クロムめっき ➔ `0.2〜0.4` 使い込んだステンレス/新しめブリキ ➔ `0.4〜0.5` 新しめアルミサッシ ➔ `0.6〜0.7` 古びたアルミサッシ/ブリキ。

### 1.3 透過・ガラス・液体（`Transmission Weight = 1.0`, `Metallic = 0.0` 厳守）
- **`Transmission Weight` と `Metallic` の同時1.0禁止**（Metallicが優先され不透明金属になる）。
- **透過材 Roughness 目安**: `0.0` 液体(水)・クリスタル・宝石 ／ `0.0〜0.05` 普通ガラス ／ `0.1〜0.2` 使い込んでくすんだガラス ／ `0.3〜0.4` すりガラス・結露/汚れガラス。
- **物理 IOR 基準値**:
  - 氷 `1.31` ／ 水・アルコール `1.33` ／ **ガラス・食用油・アクリル・PP `1.45`**（迷ったら `1.45`〜`1.50`） ／ 水晶・琥珀 `1.54` ／ **PETボトル・ポリカーボネート・塩ビ `1.57`** ／ トパーズ `1.63` ／ サファイア・ルビー `1.76` ／ ジルコン `1.98` ／ ダイヤモンド `2.41`。
- **リアリティ補強と板ガラス表現（Blender 5.3 対応）**:
  - ペットボトル・ガラス瓶は完全平滑にせず、大スケールの緩やかな `ShaderNodeTexNoise` ➔ 極弱 `ShaderNodeBump` (`Strength = 0.01〜0.03`) を `Normal` に入れて屈折ゆらぎを作る。
  - **窓ガラス等の薄板（球レンズ化防止）**: Blender 5.3 では `Principled BSDF` の **`inputs["Thin Wall"].default_value = True`** を有効化するか、EEVEE レイトレース屈折時（`scene.eevee.use_raytracing = True`, `mat.use_raytrace_refraction = True`）に `mat.thickness_mode = 'SLAB'` ＋ `Material Output` の **`inputs["Thickness"].default_value = 0.005`**（板厚 5mm 例）を設定する（`inputs[name] = val` の直接代入は `TypeError` となるため必ず `.default_value` を使う）。

---

## 2. プロシージャル質感・風化・建築素材ノードレシピ辞書（5.x準拠）

> **旧版4.x書籍からの必須読み替え**: 旧 `Musgrave Texture（マスグレイブ）` は廃止済。必ず `ShaderNodeTexNoise` の **`normalize = False`**（非正規化フラクタル）を使用する。また `ShaderNodeMix` は **必ず先に `node.data_type = 'RGBA'` と `node.blend_type` を設定してから `enabled == True` のソケットを取得して結線**する。

### 2.1 万能「色ムラ（Color Variance）」基底サブグラフ（全自然物の土台）
コンクリ・アスファルト・塗装・木・布すべてに共通する脱CG化の核：
1. `ShaderNodeTexCoord` (`Object`) ➔ `ShaderNodeMapping` ➔ `ShaderNodeTexNoise`（**`normalize = False`**, `Scale = 2.0`, `Detail = 15.0`, `Roughness = 1.0`, `Lacunarity = 1.4`）。
2. `ShaderNodeMix` (`data_type = 'RGBA'`, `blend_type = 'MIX'`) でベース2色 `A` / `B` をブレンド、または単色ベースに対して `blend_type = 'BURN'`（覆い焼きカラー）の `B` に上記ノイズを繋ぎ、`Factor`（`0.05〜0.20`）で色ムラ強度を制御する。

### 2.2 風化・劣化4大レイヤーレシピ
| 表現 | ノード構成の要点（Blender 5.3 `bl_idname`） | 制御パラメータ目安 |
| :--- | :--- | :--- |
| **① AO重量感＋鋳物肌** | `ShaderNodeAmbientOcclusion` の `AO` 出力を `ShaderNodeValToRGB`（黒ストップを詰め陰影強調）経由でベース色に `MULTIPLY`。塗装鋳鉄は `Noise (Scale=15〜25)` ➔ `ShaderNodeBump (Strength=0.05〜0.15)` を併用。 | `AO Distance = 0.2〜1.0m` |
| **② くすみ・表面劣化** | `Noise (normalize=False)` マスクを `ShaderNodeMapRange` で変換し `Roughness` へ入力。金属の劣化部は `Roughness` を `0.15 ➔ 0.55` へ引き上げ、ガラスの汚れ部は `Roughness` を `0.0 ➔ 0.35` へ遷移させる。 | マスク閾値は `Math (ADD)` でオフセット |
| **③ ドロドロ汚れ** | 歪ませた `Noise (Scale=20前後)` マスク ➔ `Math (ADD)`（範囲：`-1.0` 極少 〜 `+2.0` 全面）➔ `Map Range` で汚れ部の `Roughness` を乾き具合に応じて切替＋`Bump` で厚み付与。 | **汚れRoughness**: 未乾燥泥/廃油/生ペンキ `0.0〜0.2` ／ 乾いたペンキ `0.3〜0.4` ／ 湿り泥 `0.5〜0.6` ／ 乾いた泥 `0.7〜1.0` |
| **④ 錆び（凹部優先）** | ベース金属（`Metallic=1.0`）と錆色（`#6B3018`〜`#3E1B0E`, **`Metallic=0.0`**, `Roughness=0.75〜0.95`, 強 `Bump`）をマスク合成。`AO` 出力に `Math (POWER)`（ガンマ `2.0〜8.0`）を掛けノイズと `SCREEN` / `ADD` 合成すると凹みから優先発錆する。 | 全体範囲 `Math(ADD): -1.0〜+2.0`、凹み集中度 `Gamma: 2〜10` |
| **⑤ ひび割れ（Cracks）** | `Texture Coordinate (Object)` に小ノイズ歪みを加え `ShaderNodeTexVoronoi`（`feature = 'DISTANCE_TO_EDGE'`）へ入力 ➔ `ColorRamp` で白黒反転・黒ストップ位置で幅制御 ➔ `Bump (Invert=True)` ＆凹内暗色化。スケールは単一 `ShaderNodeValue`（`5.0〜10.0`）で一括管理。 | **黒ストップ位置（幅）**: `0.80` 太亀裂 ／ `0.90` 標準ひび ／ `0.95〜0.98` 極細ヘアライン |

### 2.3 都市・建築・内装サーフェス数値プリセット

#### A. アスファルト 3段階プリセット
- 共通構成：細粒 `Voronoi / Noise` 砂利バンプ ＋ 色ムラ `Mix (RGBA, MIX)` 2色ブレンド。
  - **新しいアスファルト**: Color A `#0A0B0E` × Color B `#575759` ／ `Roughness = 0.80`
  - **標準的なアスファルト**: Color A `#202427` × Color B `#636366` ／ `Roughness = 0.80 〜 0.90`
  - **古い白化アスファルト**: Color A `#353C41` × Color B `#6F6F73` ／ `Roughness = 0.90`

#### B. コンクリート 3段階プリセット ＆ コンクリートブロック
- 共通構成：色ムラ `Mix (MIX)` ➔ `Mix (BURN)` ＋ 高周波 `Noise` ➔ `ColorRamp`（黒ストップ `0.75`）で型枠気泡ピンホールを作り `Bump` 凹み＆気泡内の光沢消去（`Map Range` 最大 `1.0` または気泡マスクで `Specular IOR Level` を低減）。
  - **新しいコンクリート**: Mix A `#A1AAB9` × B `#99A0B1` ／ `BURN Factor = 0.10` ／ `Roughness MapRange Min = 0.40`（`0.40〜1.0`）
  - **標準的なコンクリート**: Mix A `#8B93A0` × B `#838997` ／ `BURN Factor = 0.15` ／ `Roughness MapRange Min = 0.60`（`0.60〜1.0`）
  - **劣化・変色コンクリート**: Mix A `#7C7870`（微茶・緑味可）× B `#67696F` ／ `BURN Factor = 0.20` ／ `Roughness MapRange Min = 0.80`（`0.80〜1.0`）
- **コンクリートブロックの砂粒モルタル表現**:
  - `ShaderNodeTexVoronoi` の `feature` を **`'SMOOTH_F1'`**（`F1` だと鋭利すぎるためセメント融合感が出ない）に設定し、`ColorRamp` の白ストップ位置を **`0.50`** に詰めて砂粒の頭を平らに削る（型枠充填面の再現）。

#### C. レンガ・タイル・木目・布地プリセット
- **レンガ・タイル (`ShaderNodeTexBrick`)**:
  - `Color` 出力（`Color1` と `Color2` のランダム配色、`Bias`: `-1.0`=Color1のみ / `0.0`=均等 / `+1.0`=Color2のみ）をベース色へ使い、**必ず `Fac` 出力（白=タイル面、黒=モルタル目地）を分岐して目地側を高 `Roughness` ＋ `Bump` 凹みに分離**する。
- **木目 (`ShaderNodeTexWave` / 異方性引き伸ばし `Noise`)**:
  - `ColorRamp` 3点ストップ基準値：
    - **白木（ナチュラル）**: Stop0 `#D1A46D` ／ Stop1 `#C0A484` ／ Stop2 `#7F5E40`
    - **濃色木（ウォールナット系）**: Stop0 `#85522B` ／ Stop1 `#734537` ／ Stop2 `#59422D`
  - これに色ムラ `BURN (0.10〜0.15)` と導管方向の微細 `Bump` を重ねる。
- **布地・紙の光沢マトリクス（`Roughness` × `Sheen Weight` × 色ムラ `BURN`）**:
  - 色ムラ `BURN Factor`: 新品・化繊 `0.00〜0.05` ／ 綿・麻 `0.10` ／ 古布・汚れ布 `0.20`
  - **ウインドブレーカー（滑面ナイロン）**: `Roughness = 0.50`, `Sheen Weight = 0.00`
  - **化学繊維の布**: `Roughness = 0.70 〜 0.80`, `Sheen Weight = 0.10`
  - **標準的な綿・麻布**: `Roughness = 0.90 〜 1.00`, `Sheen Weight = 0.20`
  - **起毛・ケバ立った綿布**: `Roughness = 1.00`, `Sheen Weight = 0.30`
  - **クラフト紙・厚紙（応用）**: `Roughness = 0.90 〜 1.00`, `Sheen Weight = 0.05`

---

## 3. 背景構築・ジオメトリ配置・Line Art・ViewLayerマルチパス出力（5.3対応）

### 3.1 室内・建築背景カメラとビル街プロシージャル配置
- **室内パース焦点距離**: 広角 `30mm`（パース強・狭い部屋を広く見せる）／ **マンガ・イラスト室内背景の実用基準 `38mm`** ／ 標準 `50mm` ／ 望遠圧縮 `85mm`。
- **ビル街等の重なりゼロ散布（Geometry Nodes）**:
  1. **ビル資産の原点は必ず「底面中央 (`min_z = 0`)」に設定**する（重心のままだと地面に半分埋没する）。
  2. `GeometryNodeDistributePointsOnFaces` の `distribute_method = 'POISSON'` を選択し、`Distance Min` にビル最大幅以上の間隔を指定して建物同士の貫通を防ぐ。
  3. `GeometryNodeCollectionInfo` は **`Separate Children = True` かつ `Reset Children = True`**（コレクション内ビルのワールド座標オフセットによる配置ズレを防止）とし、`GeometryNodeInstanceOnPoints` の `Pick Instance = True` でランダム配置する。
- **辺ループ窓割りベベル注意（書籍P246正誤反映）**: ビル壁面の辺ループを均等分割して窓枠を作る際は、面選択ではなく**辺ループに対して直接 `bmesh.ops.bevel`（または辺ベベル）**を適用する。

### 3.2 Line Art 線画生成の必須制約
- Grease Pencil v3 オブジェクトに `LINEART`（または用途により `GREASE_PENCIL_OUTLINE`）モディファイアを追加し、`source_type = 'SCENE'`・対象レイヤー＆黒マテリアル・線幅（半径目安 `0.02` 前後）を指定する。
- **鉄則**: Line Art は**アクティブカメラの視錐台（画角内・可視面）から計算される**。カメラ未設置またはカメラ移動後に別アングルから見る場合は必ず `scene.camera` を確定してからレンダリング評価する。

### 3.3 複数 ViewLayer × Blender 5.3 新 Compositor 一括パーツ分け出力
2D仕上げ・AEコンポジット連携時は、1シーン内のコレクション（壁・床・家具・前景小物等）を複数 `ViewLayer` で出し分け、**Blender 5.3 の `scene.compositing_node_group`** で1回のレンダリングから全レイヤー透過PNGを一括出力する。

> **Blender 5.3 破壊的変更ガード**: 旧 `scene.node_tree`、`file_out.base_path`、`file_out.file_slots` は **5.3 で廃止**。必ず以下の `scene.compositing_node_group` ＋ `file_out.directory` ＋ `file_out.file_output_items.new('RGBA', name)` パターンを使用する。

```python
import bpy

def setup_multipass_viewlayer_compositor_5x(scene: bpy.types.Scene, out_dir: str, layer_names: list[str]) -> bpy.types.NodeTree:
    scene.render.film_transparent = True
    scene.use_nodes = True

    tree = bpy.data.node_groups.new("MultiLayerExportComp", "CompositorNodeTree")
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = tree

    group_out = tree.nodes.new("NodeGroupOutput")
    group_out.location = (520, 0)

    file_out = tree.nodes.new("CompositorNodeOutputFile")
    file_out.location = (520, -220)
    file_out.directory = out_dir
    file_out.format.media_type = "IMAGE"
    file_out.format.file_format = "PNG"
    file_out.format.color_mode = "RGBA"
    file_out.file_output_items.clear()

    for idx, vl_name in enumerate(layer_names):
        rl = tree.nodes.new("CompositorNodeRLayers")
        rl.location = (0, -idx * 260)
        if vl_name in scene.view_layers:
            rl.layer = vl_name
        file_out.file_output_items.new("RGBA", vl_name)
        tree.links.new(rl.outputs["Image"], file_out.inputs[vl_name])
        if idx == 0:
            tree.links.new(rl.outputs["Image"], group_out.inputs["Image"])

    return tree
```

---

## 4. 照明設計・ライトリンキング・撮影コンポジット基準（5.x対応）

1. **構築順序の鉄則**: **①カメラ画角・構図固定 ➔ ②カメラ越しにオブジェクト配置 ➔ ③レンダープレビューで1灯ずつ光源追加**（カメラ確定前のライト調整は禁止）。
2. **5大ライティング手法の使い分け**:
   - **三点照明**: `Key`（主光源：斜め前上）＋ `Fill`（補助大面積 `AREA` ライト：影の黒潰れ緩和、Keyの `0.2〜0.5` 倍）＋ `Back/Rim`（逆光輪郭分離で背景から被写体を浮き上がらせる）。
   - **二点照明**: 大面積 `AREA` 2灯で自然な商品・室内陰影を作る。
   - **一点照明**: 単一強光源でドラマチックな明暗対比を作る。
   - **Goboライティング**: 光源手前にスリット/葉形状の遮蔽メッシュを置き、窓枠影や木漏れ日を落とす。
   - **ボリューメトリック（空気遠近・ゴッドレイ）**: シーン全体を包む Cube に低密度 `ShaderNodeVolumePrincipled`（`Density = 0.002 〜 0.02`）を割り当て、`SPOT` / `SUN` 光線を可視化する。
3. **ライトリンキングによる不要反射の外科的除去（5.3 API）**:
   - ガラス蓋・金属パーツへの不要なライト白飛びや、主役専用リムライトの背景漏れは、ライト強度を下げて全体を暗くするのではなく **Light Linking** で対象コレクションを制御する：
     ```python
     recv_col = bpy.data.collections.new("KeyLight_Receivers")
     recv_col.objects.link(hero_obj)
     light_obj.light_linking.receiver_collection = recv_col
     ```
4. **最終撮影リッチ化3点セット**:
   - **① EEVEE レイトレーシング**: `scene.eevee.use_raytracing = True`（透過・金属反射があるシーンでは必須）。
   - **② カメラ被写界深度 (DoF)**: `cam_data.dof.use_dof = True`、`focus_object`（または `focus_distance`）と `aperture_fstop`（ミニチュア/強ボケ `1.4〜2.8`、標準立体感 `4.0〜8.0`）を設定。
   - **③ Compositor 光学仕上げ**: 旧EEVEEのブルーム設定は廃止済のため、5.x `CompositorNodeTree` 内の `CompositorNodeGlare`（発光・ハイライト滲み）および極微小な `CompositorNodeLensdist`（色収差 `Dispersion <= 0.01`）で光学的空気感を加える。

### 4.5 Cycles 大規模フライスルー OptiX 高速化 ＆ ノイズ抑制 3点セット（実測準拠）
19,000+オブジェクト規模の240fアニメーションで **`35.8s/f (720p) → 12.9s/f (1080p)`**（*Library of Alexandria* 実測事例・Blender 5.2+）を達成する3原則：
1. **OptiX BVH メモリ常駐 (`Persistent Data`)**: `scene.render.use_persistent_data = True` を有効化し、フレームごとのBVH再構築オーバーヘッドを排除する（静的ジオメトリ中心のカメラ移動に絶大）。
2. **遠景霞（Mist Pass）と室内ボリュメトリックの分離**: 広い屋外・遠景は `view_layer.use_pass_mist = True` で後処理合成し、室内 `Volume Scatter` ドメインは室内空間だけに限定する（シャドウの斑点ノイズ speckles と計算爆発を防止）。
3. **Direct Sample Clamping のみでファイアフライ抑制**: `scene.cycles.sample_clamp_direct = 10.0`（目安 `5〜15`）のみを設定して遠景スペキュラ・ファイアフライを抑え、間接光（`sample_clamp_indirect` の過剰な低値）やオイルランプ等の主光源ハイライト階調を潰さない。

### 4.6 Headless CLI 実行パス ＆ 演出基準補足
- **Windows Headless CLI 標準パス**: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe --background --python <script.py>`（未導入時は `5.2` へフォールバック）。
- **カメラ演出基準**: 目線やや下を基本とし、「真」4アングル（真上/真横/真正面/真裏）連用禁止・T.U./Dolly とズームの明確区別（`global-master-rules` §9 参照）。

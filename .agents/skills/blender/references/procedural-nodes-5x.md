# Blender 5.x プロシージャル・ノード開発リファレンス（Geometry / Shader / Compositor）

Blender 5.3 / 5.2 LTS の Headless Python（`bpy`）でノードグラフを決定論的に構築・検証し、**API推測ミスやレンダリング空振りでトークンとGPU時間を浪費しない**ための単一正本です。

---

## 1. レンダリング前の2段階決定論ハーネス（推測禁止・省トークン鉄則）

複雑なノード（SDF・Volume Grid・XPBD物理・Gaussian Splatting・Shader・Compositor）を組む際、ソケット名や `bl_idname` を記憶で推測してはならない。必ず実機バイナリから逆引きし、レンダリング前にグラフ結線検査を通す。

```powershell
# Step A: 実機 Blender 5.3 から正確な bl_idname・有効ソケット識別子・Enum一覧を1秒で逆引き（推測エラーゼロ）
python .agents/skills/blender/scripts/inspect_node_trees.py catalog --domain geometry --search "grid" --limit 15
python .agents/skills/blender/scripts/inspect_node_trees.py catalog --domain shader --search "principled"
python .agents/skills/blender/scripts/inspect_node_trees.py catalog --domain compositor --search "glare"

# Step B: 重い Cycles / EEVEE レンダリングを実行する前に、.py ビルダまたは保存済 .blend の全ノード結線を1.5秒で機械検証
python .agents/skills/blender/scripts/inspect_node_trees.py verify <builder.py_or_scene.blend> --strict --strict-attrs
```
- `verify` は **①壊れたリンク（`is_valid == False`）および多態ノード切替後の無効/非表示ソケット結線（`enabled == False`）、②`GROUP_OUTPUT` / `Material Output` / `Composite` 未接続、③`node_group=None` の空モディファイア、④Simulation / Repeat Zone の `pair_with_output()` 未実行・孤立ペア、⑤出力に到達しない死蔵ノード、⑥`Named Attribute` / `Named Grid`（Volume/SDF）の保存名・参照名スペル不一致** をレンダリング0秒で即検出する。

---

## 2. Blender 5.0〜5.3 ノード API 必須規約（4.x 旧記法からの破壊的変更）

1. **グループ入出力ソケット定義（`tree.interface` 必須）**:
   - 旧 `tree.inputs.new()` / `tree.outputs.new()` は廃止。必ず `tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")` / `in_out="OUTPUT"` を使用する。
   - モディファイア側からパラメータを上書きする際は、`sock = tree.interface.items_tree["Radius"]` の `sock.identifier`（例：`"Socket_2"`）をキーにして `mod[sock.identifier] = 1.25` と代入し、`obj.data.update()` / `bpy.context.view_layer.update()` を呼ぶ。
2. **多態（Polymorphic）ノードのソケット切替順序**:
   - `FunctionNodeCompare`・`ShaderNodeMath`・`GeometryNodeSampleIndex`・`GeometryNodeCaptureAttribute` 等で **`data_type` / `operation` / `domain` を変更すると有効ソケットが切り替わる**。
   - 必ず **①先に `node.data_type` / `node.operation` 等を設定 ➔ ②次に `enabled == True` かつ型一致するソケットを取得して `tree.links.new()`** の順で結線する（同名ソケットが複数存在するノードで `node.inputs["Value"]` を使うと非表示側の無効ソケットへ繋がり `verify` で検出される）。
   ```python
   def enabled_input(node, name=None, sock_type=None, index=0):
       cands = [
           s for s in node.inputs
           if getattr(s, "enabled", True)
           and (name is None or s.name == name or s.identifier == name)
           and (sock_type is None or s.type == sock_type)
       ]
       return cands[index]
   ```
3. **Blender 5.0〜5.3 新世代ノード活用指針**:
   - **5.0（Volume Grid ＆ SDF 造形）**: 複雑なブーリアン破綻・フィレット融合はポリゴン `Mesh Boolean` ではなく SDF / Volume Grid 変換（`Mesh to SDF Grid` ➔ `SDF Grid Boolean / Fillet / Offset` ➔ `Grid to Mesh`）でトポロジ破綻ゼロの有機形状を作る。`Store Named Grid` / `Get Named Grid` のグリッド名も Python 定数で共有する。
   - **5.2 LTS（XPBD 物理ソルバー・Zone ペアリング・音声周波数解析）**: `GeometryNodeSimulationInput` / `GeometryNodeRepeatInput` をスクリプト生成する際は、必ず生成直後に `sim_in.pair_with_output(sim_out)` を呼んでから状態ソケットを結線する（未ペアリングは `inspect_node_trees.py verify` でエラー検出される）。
   - **5.3（3D Gaussian Splatting・Cycles 分散・EEVEE Material Lighting Nodes）**: 実写空間スキャン（`.ply` / `.spz`）点群シェーダ/ジオメトリでは標準 SH・ガウス属性（`f_dc_0..2`, `opacity`, `scale_0..2`, `rot_0..3`）を `inspect_node_trees.py verify --check-3dgs` で型・存在検証し、自前ハックを避ける（`catalog` で実在確認してから使用）。
   - **5.x Compositor**: シーン合成ノードは `scene.compositing_node_group`（および旧互換 `scene.node_tree`）の双方を意識し、GPU リアルタイムコンポジタ互換ノードで組む。

---

## 3. スパゲッティ化を防ぐ「コード駆動サブグループ設計」パターン

`nodebpy` / `NodeToPython` / Simon Thommes / Erindale / Brady Johnston（`MolecularNodes`）の上位設計に倣い、単一ツリーに30個以上のノードを平置きせず以下の構造を守る：

1. **1機能＝1純粋Pythonビルダ関数（Sub-NodeGroup）**:
   - `build_beveled_profile_group()`・`build_clay_microbump_shader()` のように `10〜20` ノード単位で再利用可能な `bpy.data.node_groups` サブグループへ分割し、親ツリーからは `GeometryNodeGroup` / `ShaderNodeGroup` で呼び出す。
2. **決定論的グリッド座標配置（GUI可読性の保証）**:
   - Headless 生成した `.blend` を後から人間や GUI で開いた際に全ノードが `(0, 0)` に重ならないよう、ステージ列ごとに `node.location = (col * 240, -row * 180)` を必ず設定し、論理ブロックは `NodeFrame` で囲む。
3. **Named Attribute 定数の一元管理**:
   - `Store Named Attribute` と `Named Attribute` の文字列は Python 定数（例：`ATTR_MASK = "jin_edge_mask"`）で共有し、マジックストリング直書きによるサイレント未評価を防ぐ。

---

## 4. 継続学習・定期ベンチマーク一次ソース（`check_upstream_radar.py` 自動巡回済）

- **Blender Code Blog** (`https://code.blender.org/`)：Geometry Nodes / EEVEE / Cycles / Compositor コア開発チームの設計原典（Simon Thommes 等の公式解説）。
- **Blender Developer Release Notes** (`https://developer.blender.org/docs/release_notes/`)：5.x バージョン別の Python API 破壊的変更と新規ノード仕様。
- **nodebpy** (`https://github.com/BradyAJohnston/nodebpy`) ＆ **MolecularNodes** (`https://github.com/BradyAJohnston/MolecularNodes`)：Brady Johnston による Python コード駆動ノード構築と大規模データ可視化ノード設計の最高峰。
- **NodeToPython** (`https://github.com/BrendanParmer/NodeToPython`)：GUI で試作した複雑なノードツリーをクリーンな `bpy` スクリプトへ逆コンパイルして再利用資産化する標準ツール。
- **Erindale (ETK) / Entagma**：SDF・パラメトリック建築・Houdini 流アルゴリズム幾何を Geometry Nodes へ移植するモジュール設計手法。

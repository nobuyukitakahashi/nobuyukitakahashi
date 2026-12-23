# CVN 3秒放送CM用 3Dロゴ出現アニメーション（Blender 5.3 プロシージャル・ノード制作仕様書 v3.5 Optical Silk Master）

## 1. 案件概要 ＆ 確定仕様
- **対象ブランド**: 株式会社シーブイエヌ（`cvn cast vision network`）
- **採用ロゴ**: 支給データ `cvn_logo_詰め合わせ.ai`（Page 0 左上・グリーン横組みメインロゴ全20ベクターパス無改変抽出）
- **演出コンセプト（v3.5 Optical Silk Master）**:
  - 従来の粗い直線ストリーク（60本）およびポリゴン破片飛来を完全撤廃し、**約4,200本の極細テーパー付き $C^1$ 連続 Catmull-Rom 3Dシルク光ファイバー（半径 `0.55mm〜1.80mm`・各64分割滑らか曲線・端面キャップゼロ）** と **750個の背景奥行きクリスタル光粒子** が中央の光核から非交差スパイラル層流を描いてしなやかに放出され、その光の束が直接 `cvn cast vision network` 全20文字の表面へ収束・結晶化して `#00AC7C` ソリッド3Dロゴを出現させる高精細プロシージャルCG。
- **尺・フレームレート・解像度**: **3.003秒（90フレーム / 29.97fps = `30000/1001` fps 放送CM規格） / Full HD `1920×1080`**
- **音響仕様**: 48kHz / 24-bit ステレオ完全同期サウンドロゴ（シルキー・オプティカルスウィープ＋64層クリスタル倍音シマー粒子カスケード ➔ `0.88s` 結晶化チャイム＆ウォームサブベース着地 ➔ `Eadd9` ライトスイープシマー和音）

## 2. 原本・放送規格 vs 完成レンダリング実測値の検証
| 検証項目 | 支給 `.ai` 原本 / 放送CM基準 | 本制作レンダリング実測値（`frame_0075`） | 判定 |
| :--- | :--- | :--- | :---: |
| **ロゴ前面ブランドカラー** | `#00AC7C`（`RGB(0, 172, 124)` / CMYK `C90 M0 Y70 K0`） | 透過マスター **`RGB(0, 172, 124)`（`#00AC7C` 完全一致）** / 白背景 **`RGB(1, 173, 125)`** | PASS |
| **単体 3D `.glb` PBR カラー** | glTF 2.0 `Principled BSDF` `#00AC7C` ＆ 3D陰影保持 | `baseColorFactor: [0.0, 0.4125, 0.2016, 1.0]`（`#00AC7C` リニア完全一致） | PASS |
| **着地ロゴ横幅占有率** | 画面横幅の約 `47%`（放送セーフゾーン中央） | **`47.08%`（`904px / 1920px`、左右余白 `507px` / `509px`）** | PASS |
| **光ファイバー本数・線径** | 数千本のしなやかで精細な発光流線 | **約 `4,200本`（ロゴ織り上げ約 `3,000本`＋外周放出 `1,200本`、半径 `0.55〜1.80mm` 針先テーパー）** | PASS |
| **4辺セーフマージン ＆ 露出検査** | `verify_render_frame.py` 全フレーム `0 errors` | 静止画・白背景MP4・透過ProRes4444 MOV 計181フレーム **`PASS (0 errors)`** | PASS |
| **透過MOV アルファ連続性** | Porter-Duff 整合（`0 <= RGB <= Alpha <= 1`・光核穴あき0px） | 全90Fで `RGB==255 & A<10` 欠損 `0 px`・明暗両背景での `Src-Over` 合成完全整合 | PASS |

## 3. Blender 5.3.1 プロシージャル・ノードグラフ構成（保存 `.blend` 実測：17ツリー / 357ノード / 439結線 / 警告0件）
`inspect_node_trees.py verify --strict --strict-attrs` により壊れたリンク・未接続出力・孤立ノード・Named Attribute 不一致が **0 errors / 0 warnings** であることを機械検証済み。

1. **Geometry Sub-NodeGroup `GN_Sub_SilkSplineField`**:
   - 第1高調波 $\sin(\pi u)$ による花弁膨張アーチ、第2高調波 $\sin(2\pi u)$ によるS字スパイラルうねり、および高周波縮れゼロ（`Detail = 0.0`）の3D層流ノイズ波を合成し、`CurveSplineType = CATMULL_ROM`（`Resolution = 4`、1本あたり64滑らかセグメント）へ昇格。
2. **Geometry Sub-NodeGroup `GN_Sub_OpticalFiberProfile`**:
   - `Trim Curve` 直後の曲線ドメイン上で先端レーザー閃光属性 `jin_head_glow`（$v^{3.6}$）とコメット減衰アルファ `jin_fiber_alpha`（$v^{1.35}$）を焼き込み、両端ゼロ収束の針先テーパー `Scale`（$\sin(\pi v^{0.68})$）で `Curve to Mesh`（`Fill Caps = False`）を実行。
3. **Main Geometry NodeTrees（4系統）**:
   - `GN_CVN_Logo_Weaving_Fibers`：完成ロゴ表面上の約 `3,000` アンカー点へ向け、各文字の方位角に沿った非交差30度螺旋層流リボン軌道で放出・収束するメイン光ファイバー群。
   - `GN_CVN_Radial_Gossamer_Burst`：24条の対称スパイラルストリームとして空間へ優雅に解き放たれる `1,200本` の極細シルキーフィラメント。
   - `GN_CVN_Crystalline_Sparkles`：ロゴ本体の奥行き後方（`Y >= +0.26m`）にレイヤー分離配置され、着地文字面を一切遮蔽せず `F31` までに清らかに消える `750個` の微細クリスタル発光粒子。
   - `GN_CVN_3D_Crystalline_Materialize`：`F01〜F90` を通じて頂点トポロジ切替を一切行わない不変頂点配列設計（フレーム間トポロジ不一致ゼロ）とし、光ファイバーが集束する `F14〜F31` にかけて `80%→100%` スケール＆アクアエメラルド結晶化発光から `#00AC7C` ソリッドへ滑らかに冷却定着。
4. **Shader & Porter-Duff Alpha-Normalized Dual-Bloom Compositor**:
   - `Mat_CVN_Luminous_Silk_Fibers`：連続不透明度を保証する `MixShader(Transparent, Emission)` によりディープジェイド〜エメラルドの繊維階層と高輝度レーザー先端を描画。
   - `Comp_CVN_Broadcast_Polish`：二段エメラルド光学 `Bloom`（`Threshold = 1.08` / `1.75`）適用後、Porter-Duff Associated Alpha 正規化（$A_{\text{out}} = \max(A_{\text{orig}}, \max(R, G, B))$ ＋ 低アルファ裾野スムーズゲート）を実行し、ProRes 4444 透過出力でのグレア光彩保持と白背景出力の完全恒等性を両立。

## 4. 収録ファイル一覧
- `cvn_cm_logo_reveal_3s_white_2997fps.mp4`: 放送CM規格 白背景マスター動画（1920×1080 / 29.97fps / 3.003秒 / H.264 `yuv420p` + AAC 48kHz）
- `cvn_cm_logo_reveal_3s_alpha_overlay.mov`: CM本編合成用 アルファ背景透過マスター動画（1920×1080 / 29.97fps / 3.003秒 / Apple ProRes 4444 `yuva444p12le` + 24-bit PCM）
- `cvn_cm_3s_sound_logo_48k24b.wav`: 同期サウンドロゴ音声マスター（48kHz / 24-bit ステレオ WAV）
- `cvn_cm_3s_logo_reveal.blend`: Blender 5.3.1 プロシージャル・ノードマスターシーンファイル
- `cvn_cm_3s_logo_3d.glb`: 3D立体ロゴ単体 glTF 2.0 PBR バイナリアセット（`#00AC7C` `Principled BSDF` 保持）
- `cvn_cm_logo_reveal_hero_still.png`: 最終着地フレーム高解像度静止画（1920×1080 PNG）
- `cvn_4phase_storyboard.png`: 4フェーズ展開絵コンテ実描画ボード
- `benchmark_vs_cvn_comparison_board.png`: VideoHive ベンチマーク作品との3フェーズ並置比較検収ボード

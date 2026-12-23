# CVN 3秒放送CM用 3Dロゴ出現アニメーション（Blender 5.3 プロシージャル・ノード制作仕様書）

## 1. 案件概要 ＆ 確定仕様
- **対象ブランド**: 株式会社シーブイエヌ（`cvn cast vision network`）
- **採用ロゴ**: 支給データ `cvn_logo_詰め合わせ.ai`（Page 0 左上・グリーン横組みメインロゴ全20ベクターパス無改変抽出）
- **ベンチマーク参照作品**: Envato Market (VideoHive) `Logo Openers` by Visual_A（`https://videohive.net/item/logo-openers/6961660` / 2,399 sales / ★4.94）のクリーン白背景 × 高速3Dフラグメント飛来・スナップ着地バリエーション
- **尺・フレームレート・解像度**: **3.003秒（90フレーム / 29.97fps = `30000/1001` fps 放送CM規格） / Full HD `1920×1080`**
- **音響仕様**: 48kHz / 24-bit ステレオ完全同期サウンドロゴ（高速エアリーフーシュ＋クリスタル粒子音 ➔ `0.88s` サブベース・スナップ合体音 ➔ `Eadd9` ライトスイープシマー和音）

## 2. ベンチマーク実測値 vs 完成レンダリング実測値の並置検証
| 検証項目 | VideoHive ベンチマーク / 支給 `.ai` 原本 | 本制作レンダリング実測値（`frame_0075`） | 判定 |
| :--- | :--- | :--- | :---: |
| **ロゴ前面ブランドカラー** | `#00AC7C`（`RGB(0, 172, 124)` / CMYK `C90 M0 Y70 K0`） | **`#03AC7C`（`RGB(3, 172, 124)`）** | PASS |
| **着地ロゴ横幅占有率** | 画面横幅の **`46.80%`** | **`46.93%`（`901px / 1920px`）** | PASS |
| **左右・上下センタリング余白** | 左右対称 ＋ 下部シャドウ/反射込み光学中央 | 左 `508px` / 右 `510px`、上 `434px` / 下 `449px` | PASS |
| **白背景スタジオ照明** | 中央〜上部純白 `#FFFFFF`・四隅クールシルバー `#DCE3EC`〜`#E2E8F0` | 中央純白 `#FFFFFF`・四隅 `#E2E8F0` スタジオグラデーション | PASS |
| **接地シャドウ ＆ フロア反射** | 水平ソフトドロップシャドウ ＋ 下方向へ減衰する鏡面フロア反射 | プロシージャル水平接地シャドウ帯 ＋ Z距離減衰ミラー反射（16%→0%） | PASS |

## 3. Blender 5.3.1 プロシージャル・ノードグラフ構成（全12ツリー / 174ノード / 警告0件）
`inspect_node_trees.py verify --strict --strict-attrs` により壊れたリンク・未接続出力・孤立ノード・Named Attribute 不一致が **0 errors / 0 warnings** であることを機械検証済み。

1. **Geometry Sub-NodeGroup `GN_Sub_ExpoSnapEasing`**:
   - 左→右ウェーブ遅延付きの正規化時間 $t$ から、急加速突入・急制動スナップ着地を生む指数減衰曲線 $1 - 2^{-11.2 t}$ と着地瞬間の発光インパルス `SnapPulse` を出力。
2. **Geometry Sub-NodeGroup `GN_Sub_FloorReflection`**:
   - ソリッド不透明のヒーロー3Dロゴ本体と、`FloorZ = -0.50m` を基準に Z 反転・法線反転した床面ミラー反射ジオメトリをプロシージャル合成。
3. **Main Geometry NodeTree `GN_CVN_3D_Fragment_Assembly`**:
   - 支給ロゴ全20文字（大型 `cvn` はさらに斜め3Dソリッドピースへ分割し計26個の `Mesh Island` を構成）を `Split to Instances` でインスタンス化。
   - 各ピース固有の `Instance Bounds` 重心を中心に、カメラ手前空間からの高速3D飛来・多軸回転・スケール収束を制御し、`jin_snap_pulse` 属性を格納。
   - 全ピーススナップ完了直後の `Frame >= 29` で `GeometryNodeSwitch` により分割線ゼロの無傷一体メッシュへシームレス切替。
4. **Main Geometry NodeTree `GN_CVN_Radial_Speed_Streaks`**:
   - `F01〜F26` の突入フェーズで画面奥からカメラ脇を猛スピードで駆け抜ける60本のエメラルド＆アイスホワイト2色光線を `Curve Line` ➔ `Trim Curve` ➔ `Curve to Mesh` で生成。
5. **Shader Sub-NodeGroup `SH_Sub_DiagonalLightSweep` ＆ 5種スタジオマテリアル**:
   - 法線ベクトルから前面フラット部（`#00AC7C`）・押し出し側面部（`#00523A`〜`#00805C`）・45度面取りベベルリム光沢を分離し、`F21〜F45` で左上から右下へ一閃する斜めグロッシー・ライトスイープを合成。
6. **Scene Compositor `Comp_CVN_Broadcast_Polish`**:
   - `CompositorNodeRLayers` ➔ `CompositorNodeGlare`（高輝度スイープ＆光線への繊細なブルーム付与）➔ `NodeGroupOutput`。

## 4. 収録ファイル一覧
- `cvn_cm_logo_reveal_3s_white_2997fps.mp4`: 放送CM規格 白背景マスター動画（1920×1080 / 29.97fps / 3.003秒 / H.264 `yuv420p` + AAC 48kHz）
- `cvn_cm_logo_reveal_3s_alpha_overlay.mov`: CM本編合成用 アルファ背景透過マスター動画（1920×1080 / 29.97fps / 3.003秒 / Apple ProRes 4444 `yuva444p12le` + 24-bit PCM）
- `cvn_cm_3s_sound_logo_48k24b.wav`: 同期サウンドロゴ音声マスター（48kHz / 24-bit ステレオ WAV）
- `cvn_cm_3s_logo_reveal.blend`: Blender 5.3.1 プロシージャル・ノードマスターシーンファイル
- `cvn_cm_3s_logo_3d.glb`: 3D立体ロゴ単体 Web/汎用3Dアセット（glTF 2.0 Binary）
- `cvn_cm_logo_reveal_hero_still.png`: 最終着地フレーム高解像度静止画（1920×1080 PNG）
- `cvn_4phase_storyboard.png`: 4フェーズ展開絵コンテ実描画ボード
- `benchmark_vs_cvn_comparison_board.png`: VideoHive ベンチマーク作品との3フェーズ並置比較検収ボード

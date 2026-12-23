# 最終納品パッケージ：株式会社cvn 3秒放送CM用 3Dロゴ出現CGアニメーション
- **納品日**: 2026年12月23日
- **ジャンル**: `blender`
- **格納場所**: `04_Delivery_Dept/outputs/blender/20261223_cvn_cm_3s_logo_reveal/`
- **QA検証**: `PASS`（`verify_deliverables.py` 0 errors / 0 warnings、`inspect_node_trees.py --strict --strict-attrs` 12 trees / 174 nodes / 193 links 0 errors / 0 warnings、全20文字ピクセル芯部欠損 `0 px`、29.97fps 90 frames `-14.7 LUFS`）
- **法務審査**: `SKIPPED（自社・クライアント支給公式ロゴの通常3DCGアイキャッチ制作案件）`
- **同梱ファイル**:
  - `output_20261223_cvn_cm_3s_logo_reveal_full.md`（本統合納品仕様書）
  - `content_cvn_cm_3s_logo_reveal.md`（ノード設計・ベンチマーク比較技術仕様書）
  - `cvn_cm_logo_reveal_3s_white_2997fps.mp4`（放送CM規格 白背景マスター動画：1920×1080 / 29.97fps / 3.003秒 / H.264 + AAC 48kHz 同期SE付）
  - `cvn_cm_logo_reveal_3s_alpha_overlay.mov`（CM本編合成用 アルファ透過マスター動画：1920×1080 / 29.97fps / 3.003秒 / Apple ProRes 4444 `yuva444p12le` + 24-bit PCM）
  - `cvn_cm_3s_sound_logo_48k24b.wav`（同期サウンドロゴ非圧縮マスター音源：48kHz / 24-bit ステレオ WAV）
  - `cvn_cm_3s_logo_reveal.blend`（Blender 5.3.1 プロシージャル・ノードマスターシーン）
  - `cvn_cm_3s_logo_3d.glb`（3D立体ロゴ単体 glTF 2.0 バイナリアセット）
  - `cvn_cm_logo_reveal_hero_still.png`（最終着地高解像度静止画 1920×1080 PNG）
  - `cvn_4phase_storyboard.png`（4フェーズ展開ボード PNG）
  - `benchmark_vs_cvn_comparison_board.png`（VideoHive ベンチマーク実測並置比較ボード PNG）

## Part 1. 完成コンテンツ本編・制作仕様
- **ベンチマーク参照**: Envato Market (VideoHive) `Logo Openers` by Visual_A（`https://videohive.net/item/logo-openers/6961660` / 2,399 sales / ★4.94）のクリーン白背景 × 高速3Dフラグメント飛来・スナップ着地演出を実測再現。
- **色彩・構図実測値**:
  - ロゴ前面カラー：支給 `cvn_logo_詰め合わせ.ai` 原本 `#00AC7C`（`RGB(0, 172, 124)`）に対し、透過マスター `RGB(0, 172, 124)`（`#00AC7C` 完全一致）・白背景マスター `RGB(3, 172, 124)`（`#03AC7C`）。
  - 着地ロゴ横幅占有率：画面横幅の **`47.08%`（`904px / 1920px`）**（ベンチマーク実測 `46.80%` と整合）、左右余白 `507px` / `509px` の光学センタリング配置。
  - 白背景スタジオ照明：中央純白 `#FFFFFF` 〜 四隅 `#E2E8F0` のスタジオグラデーション＋ソフト水平接地シャドウ＋Z距離減衰ミラー反射。
- **Blender 5.3 プロシージャル・ノードアーキテクチャ**:
  - Geometry Nodes：`GN_Sub_ExpoSnapEasing`（指数減衰 $1 - 2^{-11.2 t}$ スナップ曲線＋着地インパルス）、`GN_Sub_FloorReflection`（Z反転床面反射合成）、`GN_CVN_3D_Fragment_Assembly`（26ピース `Mesh Island` インスタンス高速飛来・回転・`Frame >= 29` シームレス一体メッシュ切替）、`GN_CVN_Radial_Speed_Streaks`（60本2色高速光線 `Trim Curve` 突入）。
  - Shader & Compositor Nodes：`SH_Sub_DiagonalLightSweep`（斜めグロッシー・ライトスイープ）＋5種スタジオマテリアル＋`Comp_CVN_Broadcast_Polish`（`CompositorNodeGlare` ブルーム仕上げ）。
  - 再現ビルダースクリプト：`02_Creative_Dept/blender/drafts/20261223_cvn_cm_3s_logo_reveal/build_cvn_cm_3s_logo_reveal.py` および `generate_cvn_3s_sound_logo.py`。

# 最終納品パッケージ：株式会社cvn 3秒放送CM用 3Dロゴ出現CGアニメーション（v3.5 Optical Silk Master）
- **納品日**: 2026年12月24日（改修更新）
- **ジャンル**: `blender`
- **格納場所**: `04_Delivery_Dept/outputs/blender/20261223_cvn_cm_3s_logo_reveal/`
- **QA検証**: `PASS`（`verify_deliverables.py` `PASS`、`inspect_node_trees.py --strict` `.blend` 実測 17 trees / 357 nodes / 439 valid links `0 errors / 0 warnings`、`verify_render_frame.py --max-frames 0` 静止画・MP4・透過MOV 計181フレーム `0 errors`、透過全90F 高輝度アルファ欠損 `0 px`、全20文字/22アイランド/4抜き穴完全一致、単体 `.glb` PBR `#00AC7C` リニア値完全一致）
- **法務審査**: `SKIPPED（自社・クライアント支給公式ロゴの通常3DCGアイキャッチ制作案件）`
- **同梱ファイル**:
  - `output_20261223_cvn_cm_3s_logo_reveal_full.md`（本統合納品仕様書）
  - `content_cvn_cm_3s_logo_reveal.md`（ノード設計・光学アルファ正規化・実測検証技術仕様書）
  - `cvn_cm_logo_reveal_3s_white_2997fps.mp4`（放送CM規格 白背景マスター動画：1920×1080 / 29.97fps / 3.003秒 / H.264 `yuv420p` + AAC 48kHz 同期SE付）
  - `cvn_cm_logo_reveal_3s_alpha_overlay.mov`（CM本編合成用 アルファ透過マスター動画：1920×1080 / 29.97fps / 3.003秒 / Apple ProRes 4444 `yuva444p12le` + 24-bit PCM）
  - `cvn_cm_3s_sound_logo_48k24b.wav`（同期サウンドロゴ非圧縮マスター音源：48kHz / 24-bit ステレオ WAV・64層クリスタルシマー粒子＋`Eadd9` 和音）
  - `cvn_cm_3s_logo_reveal.blend`（Blender 5.3.1 プロシージャル・ノードマスターシーン）
  - `cvn_cm_3s_logo_3d.glb`（3D立体ロゴ単体 glTF 2.0 PBR バイナリアセット：`#00AC7C` `Principled BSDF` 保持）
  - `cvn_cm_logo_reveal_hero_still.png`（最終着地高解像度静止画 1920×1080 PNG）
  - `cvn_4phase_storyboard.png`（4フェーズ展開絵コンテ実描画ボード PNG）
  - `benchmark_vs_cvn_comparison_board.png`（3フェーズ並置比較ボード PNG）

## Part 1. 完成コンテンツ本編・制作仕様
- **数千本の光輝く流線 ➔ 3Dロゴ結晶化リビール演出**:
  - 従来の直線ストリーク（60本）および粗い破片飛来を全廃し、**約4,200本の極細テーパー付き $C^1$ 連続 Catmull-Rom 3Dシルク光ファイバー（半径 `0.55mm〜1.80mm`、1本あたり64滑らかセグメント、端面キャップゼロ）** と **750個の背景奥行きクリスタル発光粒子** が中央の光核から非交差30度スパイラル層流を描いてしなやかに放出され、そのまま `cvn cast vision network` 全20文字の表面へ収束・結晶化して3Dロゴを出現させる。
- **色彩・構図・透過合成実測値**:
  - ロゴ前面カラー：支給 `cvn_logo_詰め合わせ.ai` 原本 `#00AC7C`（`RGB(0, 172, 124)`）に対し、透過マスター `RGB(0, 172, 124)`（`#00AC7C` 完全一致）・白背景マスター `RGB(1, 173, 124)`。
  - 着地ロゴ横幅占有率：画面横幅の **`47.08%`（`904px / 1920px`）**、左右余白 `507px` / `509px` の光学センタリング配置。
  - 白背景スタジオ照明：放出期のシルバーホワイトから着地時に純白 `#FFFFFF`（四隅 `#E2E8F0`）へ滑らかに開放＋ソフト水平接地シャドウ＋Z距離減衰ミラー反射。
  - 透過合成品質：Porter-Duff Associated Alpha 正規化コンポジターにより、二段エメラルド光学 `Bloom` 光彩を含め全90フレームで `0 <= RGB <= Alpha <= 1` を満たし、明暗任意の実写背景への標準 `Src-Over` 合成で穴あき・黒フリンジ・光彩消失ゼロを達成。
- **再現ビルダースクリプト**:
  - `02_Creative_Dept/blender/drafts/20261223_cvn_cm_3s_logo_reveal/build_cvn_cm_3s_logo_reveal.py` および `generate_cvn_3s_sound_logo.py`。

# 最終納品パッケージ：株式会社cvn 4秒放送CM用 3Dロゴ出現CGアニメーション（v4.1 Wide-Frame Overshoot & Crisp Snap Master）
- **納品日**: 2026年12月24日（4秒延長・全画角突破収束・高トランジェントSE改修更新）
- **ジャンル**: `blender`
- **格納場所**: `04_Delivery_Dept/outputs/blender/20261223_cvn_cm_3s_logo_reveal/`
- **QA検証**: `PASS`（`verify_deliverables.py` `PASS`、`inspect_node_trees.py --strict --strict-attrs` `.blend` 実測 17 trees / 385 nodes / 476 valid links `0 errors / 0 warnings`、`verify_render_frame.py` 着地・監査静止画5枚および全240動画フレーム `0 errors`、拡散期 `F01..F30` 4辺画角突破実測 `top=23,616px / bottom=27,593px / left=15,730px / right=15,235px`、収束後 `F36..F120` 4辺見切れ `0 px`、透過全120F 高輝度アルファ欠損 `0 px`、単体 `.glb` PBR `#00AC7C` リニア値完全一致）
- **法務審査**: `SKIPPED（自社・クライアント支給公式ロゴの通常3DCGアイキャッチ制作案件）`
- **同梱ファイル（全10ファイル）**:
  - `output_20261223_cvn_cm_3s_logo_reveal_full.md`（本統合納品仕様書）
  - `content_cvn_cm_3s_logo_reveal.md`（ノード運動学・画角突破軌道・高トランジェント音響・実測検証技術仕様書）
  - `cvn_cm_logo_reveal_4s_white_2997fps.mp4`（放送CM規格 4秒白背景マスター動画：1920×1080 / 29.97fps / 120F = 4.004秒 / H.264 `yuv420p` + AAC 48kHz 高トランジェントSE付）
  - `cvn_cm_logo_reveal_4s_alpha_overlay.mov`（CM本編合成用 4秒アルファ透過マスター動画：1920×1080 / 29.97fps / 120F = 4.004秒 / Apple ProRes 4444 `yuva444p12le` + 24-bit PCM）
  - `cvn_cm_4s_sound_logo_48k24b.wav`（高トランジェント同期サウンドロゴ非圧縮マスター音源：48kHz / 24-bit ステレオ WAV / 4.004秒）
  - `cvn_cm_4s_logo_reveal.blend`（Blender 5.3.1 プロシージャル・ノードマスターシーン）
  - `cvn_cm_4s_logo_3d.glb`（3D立体ロゴ単体 glTF 2.0 PBR バイナリアセット：`#00AC7C` `Principled BSDF` 保持）
  - `cvn_cm_logo_reveal_hero_still.png`（最終着地高解像度静止画 1920×1080 PNG）
  - `cvn_4phase_storyboard.png`（4フェーズ展開絵コンテ実描画ボード PNG）
  - `benchmark_vs_cvn_comparison_board.png`（3フェーズ並置比較ボード PNG）

## Part 1. 完成コンテンツ本編・改修ハイライト（v4.1）
- **1. カメラ画角4辺を大きく超えて広がり高速収束する4,800本シルク光線軌道**:
  - 約3,200本の多層48度螺旋リボン群（`GN_CVN_Logo_Weaving_Fibers`）と約1,600本の超広角58度オーバーシュートフィラメント群（`GN_CVN_Radial_Gossamer_Burst`、最大振幅 $X \approx \pm 7.8\text{ m}, Z \approx \pm 5.2\text{ m}, Y \in [-4.40, -1.65]\text{ m}$）の計約4,800本すべてが、中央奥の光核から一度**カメラの16:9画角上下左右4辺を大きく突き抜けて画面外までダイナミックに広がり**、各文字の方位角に沿った交差ゼロの層流大螺旋を描いて画角外から中央の `cvn cast vision network` 全20文字表面へ**二段ホイップ加速（終端減速ゼロ）**で一斉に急収束・結晶化する。
- **2. 4.004秒（120フレーム @ 29.97fps）放送フォーマットへの全体延長**:
  - `F01..F16`（全画角突破バースト）➔ `F15..F29`（画角外大螺旋旋回＆高速ホイップ収束・結晶化ロック）➔ `F29..F62`（斜めベベル光沢スイープ）➔ `F63..F120`（約1.9秒の余裕ある純白スタジオ `#00AC7C` ブランドロゴ静止ホールド）の黄金4秒構成。
- **3. キレ味鋭い高トランジェント放送サウンドロゴ（`+24.23dB` スナップジャンプ）**:
  - 発射瞬間のFMプリズム点火チャープ（`0.012s`）、中央から極限L/Rワイドへ広がり中央へ吸い込まれる120粒子クリスタルグレイン＆指数加速バキュームホイップライザー、収束直前18msの真空プリスナップピンチ（`-36.53dB RMS`）から `0.851s`（`F25.5`）に一気に弾ける `0.5ms` 高速プリズムスナップ＋タイトサブドロップ（`155Hz→41.2Hz`）＋同時アタック `Eadd9` FMベルコード（`-12.30dB RMS` / Peak `-1.80dBFS`）により、映像の高速ホイップ収束とミリ秒単位で噛み合う鮮烈なキレを実現。
- **4. 色彩・構図・透過合成実測値**:
  - ロゴ前面カラー：支給原本 `#00AC7C`（`RGB(0, 172, 124)`）に対し、透過マスター **`RGB(0, 172, 124)`（完全一致）**・白背景マスター `RGB(1, 173, 124)`。
  - 着地ロゴ横幅占有率：**`47.14%`（`905px / 1920px`、左右余白 `506px` / `509px`）**。
  - 再現ビルダースクリプト：`02_Creative_Dept/blender/drafts/20261223_cvn_cm_3s_logo_reveal/build_cvn_cm_3s_logo_reveal.py` および `generate_cvn_3s_sound_logo.py`。

# 飯田ケーブルテレビ『あいりん』3Dモデル＆ダンス（横16:9・背景透過動画）納品サマリー

- **最終更新日（v4）**: 2027-01-01（v3保全: 2027-01-01 / v2: 2027-01-01 / 初版: 2026-12-31）
- **案件**: 飯田ケーブルテレビ（ICTV / cvn）『あいりん』3Dモデル **v4 完成版**（v2忠実・完全左右対称の頭部［顔・髪・ティアラ・耳羽］＋女の子らしいピンクのかわいいレースフリル付きスパッツ＋独立3Dメリージェーン靴＆翼付きハートバックル＋v3衣装・金属ジュエリー8パーツ・ダンス全464f＆10表情完全互換・ダンスムービー全種再出力・独立QA PASS）
- **参考ダンス**: 『ぶんぶんぶん！／Wakeys』（BPM 124.14・8小節32拍・15.47秒・シームレスループ対応）
- **単一正本格納先（クライアントフォルダ）**:
  - リグ正本：`C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig`
  - アニメーション＆確認シート・動画マスター：`C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation`

---

## v4 主要成果物一覧（最新・独立QA PASS）
1. **Blender 5.3 リグ正本（v4）**: `../03_rig/airin_rig_v4.blend`（全テクスチャ完全パック済・5コレクション整理済・v3正本 `airin_rig_v3.blend` は別名保全済）
2. **Blender 5.3 ダンスアニメーション正本（v4・464f）**: `airin_dance_bunbunbun_v4.blend`（全49ボーン＋12シェイプキー＋10表情ドライバー＋ステッキアクション完全継承・v3正本 `airin_dance_bunbunbun_v3.blend` は別名保全済）
3. **放送・映像編集用マスター（ProRes 4444・背景透過）**: `Airin_Dance_BunBunBun_16x9_Alpha_ProRes4444_v4.mov`（1920×1080 / 30fps / 464f / 15.47s / `yuva444p12le` / 426.06 MB）
4. **Web・OBS・HTML5用マスター（VP9・背景透過）**: `Airin_Dance_BunBunBun_16x9_Alpha_VP9_v4.webm`（1920×1080 / 30fps / `ALPHA_MODE=1` / 13.04 MB）
5. **再生確認用プレビューMP4**: `Airin_Dance_BunBunBun_16x9_Preview_v4.mp4`（1920×1080 / 30fps / 464f / H.264 High / 6.32 MB）
6. **ロスレス透過連番PNG（464枚）**: `frames_rgba_v4/airin_dance_0001.png` 〜 `0464.png`（全464枚 1920×1080 RGBA・外周アルファ `0`・見切れゼロ）
7. **v4 正投影3面図PNG一式（5ファイル・3面間誤差 0px）**: `../03_rig/three_view_v4/`
   - **4K 3面図シートPNG**: `Airin_v4_3View_Sheet.png`（3840×2160 / 正投影ガイドライン・ラベル付）
   - **背景透過3面図シートPNG**: `Airin_v4_3View_Sheet_Transparent.png`（3960×1720 RGBA / 外周アルファ `0`）
   - **単体透過PNG（正面・側面［左］・背面）**: `Airin_v4_3View_01_Front.png`, `Airin_v4_3View_02_Side.png`, `Airin_v4_3View_03_Back.png`（各 1600×2000 RGBA / 外周アルファ `0`）
8. **v2 BEFORE vs v4 AFTER 並置比較シート**: `Airin_v2_vs_v4_Comparison_Sheet.jpg`
9. **v4 ショーケース確認シート（正面・ピンクスパッツ・メリージェーン靴3/4＆背面・実ダンス4カット）**: `Airin_v4_Showcase_Sheet.jpg`
10. **v4 12キーフレーム透過確認シート**: `Gate3_Airin_Dance_12Keyframes_Sheet_v4.jpg`

---

## v4 主な改修・造形ハイライト
- **頭部（顔・髪・ティアラ・耳羽）の v2 忠実モデリング＆完全左右対称化**:
  - v2の原画忠実な顔バランス・前髪・S字うねりツインテール・チェリーピンクの髪色・ぷっくり丸み王冠ティアラ・耳羽を100%忠実に継承しつつ、全身まるごと X=0 厳密ミラー対称化（`sym_max_err = 0.000000m`・完全水密 `open_edges = 0`・単一連結 `islands = 1`）。
  - 左頬ピンクハートおよび全12シェイプキー・10表情ドライバーを100%無傷保持し、ツインテール（`Hair_Twin_1..4.L/R`）・耳羽（`Wing_Ear.L/R`）・腕/脚（トポロジーBFS純化）のウェイト汚染 `0` を達成。
- **女の子らしいピンクのかわいいスパッツ新設（`Airin_Part_Spats`）**:
  - 正面ミニスカート裾（`z=0.324m`）の下から可愛く覗くパステルローズピンクの一分〜二分丈スパッツ（`z=0.278m〜0.364m`）を独立3Dパーツとして造形。
  - 太もも両裾に14山スカラップの白レースフリル・細ピンク縁取り・正面外側の小さなピンクミニリボン＆ゴールド粒を添え、通常立ち姿から大ジャンプ（`f187`）・フィナーレ（`f427`）まで股間を健康的に可愛くカバー。素体全ボーン（92グループ）完全同期ウェイトにより `out_of_range_refs = 0`・肌突き破りゼロを実現。
- **独立3Dメリージェーン・ロリータ靴新設（`Airin_Part_Shoes` ＋ `Airin_Part_ShoeBuckles`）**:
  - 素体足先を白い靴下を履いたスリムな足型へ整え、靴本体を完全別体3Dパーツ化。
  - 艶やかキャンディローズピンクエナメルのおでこ靴アッパー（Catmull-Clark Subsurf 鏡面仕上げ）・深いU字履き口とパールホワイトのスカラップ縁取り・クリーム厚底プラットフォーム＆アーチくびれ＆低めチャンキーヒール（接地 `Z=0.000m`）・全周シャンパンゴールド金属ウェルト縁・甲メリージェーンベルト＋翼付きゴールドハートバックル＆ピンク宝石・かかと背面の可愛いミニリボンを造形。
- **衣装・金属ジュエリー8独立3Dパーツ（v3最上位品質を完全継承）**:
  - `Airin_Part_ChestRibbon` / `Airin_Part_SleeveAcc` / `Airin_Part_Bracelets` / `Airin_Part_WaistHeartBuckle` / `Airin_Part_WaistSideRibbons` / `Airin_Part_BackRibbon` / `Airin_Part_SockBands` / `Airin_Part_AnkleStraps`（全パーツ `sym_max_err <= 0.000006m`・金属PBR統一）。

---

## v4 独立QA検収結果（07_QA_Dept / VERDICT: PASS）
- ベース素体 `sym_max_err = 0.000000m`, `open_edges = 0`, `islands = 1`, `unweighted_verts = 0`, `out_of_range_refs = 0`
- 全独立パーツ `sym_max_err <= 6.18e-06m`（`Airin_Part_Spats`・`Airin_Part_Shoes`・`Airin_Part_ShoeBuckles` すべて `0.000000m`）, `unweighted_verts = 0`, `out_of_range_refs = 0`
- リグ版・ダンス版両 `.blend` とも 12シェイプキー・10表情ドライバー全10件 `is_valid=true`・未パック画像 `0`
- 動画全3種（`ffprobe` 実測 1920×1080 / 30fps / 464f / ProRes 4444 `yuva444p12le` / WebM VP9 `ALPHA_MODE=1` / H.264 MP4）および連番PNG 464枚（`max_border_alpha = 0`・最小マージン `top=149, bottom=72, left=564, right=566` px・`verify_render_frame.py` 12/12 PASS）すべて合格
- v3正本（`airin_rig_v3.blend` / `airin_dance_bunbunbun_v3.blend`）は無改変保全を確認

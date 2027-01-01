# 飯田ケーブルテレビ『あいりん』3Dダンス（横16:9・背景透過動画）納品サマリー

- **納品日**: 2026-12-31
- **案件**: 飯田ケーブルテレビ（ICTV / cvn）『あいりん』ダンス3D化（Step 1〜4 全工程完了・独立QA PASS）
- **参考ダンス**: 『ぶんぶんぶん！／Wakeys』（BPM 124.14・8小節32拍・15.47秒・シームレスループ対応）
- **単一正本格納先（クライアントフォルダ）**:
  `C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation`

## 主要成果物一覧
1. **放送・映像編集用マスター（ProRes 4444・背景透過）**: `Airin_Dance_BunBunBun_16x9_Alpha_ProRes4444.mov`（1920×1080 / 30fps / 464f / 15.47s / `yuva444p12le` / 413.9MB）
2. **Web・OBS・HTML5用マスター（VP9・背景透過）**: `Airin_Dance_BunBunBun_16x9_Alpha_VP9.webm`（1920×1080 / 30fps / 464f / `alpha_mode=1` / 11.6MB）
3. **再生確認用プレビューMP4**: `Airin_Dance_BunBunBun_16x9_Preview.mp4`（1920×1080 / 30fps / H.264 / 6.4MB）
4. **ロスレス透過連番PNG**: `frames_rgba/airin_dance_0001.png` 〜 `0464.png`（全464枚・1920×1080 RGBA）
5. **Blender 5.3 アニメーション正本**: `airin_dance_bunbunbun_v1.blend`（全13テクスチャパック済・49ボーン＆12表情キーフレームベイク済）
6. **12カット確認シート**: `Gate3_Airin_Dance_12Keyframes_Sheet.jpg`

## 独立QA検収結果（07_QA_Dept / VERDICT: PASS）
- 全464枚RGBA四隅・外周1px完全透過（見切れゼロ・最小余白 上119px/下73px/左565px/右566px）
- ProRes 4444 / WebM VP9 実デコード透過検証合格（フリンジ・透過漏れゼロ）
- 魔法ステッキBVH3D貫通0件（監査131f＋独立Red-Team追加183f＝計314f全件0件）、全464f床めり込み最大0.44mm、シームレスループ確認済

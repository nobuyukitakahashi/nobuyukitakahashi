# Google GNM V4 Ecosystem × Blender 5.3 完全制御リファレンス（Shape・Head Prediction・動画キャプチャ・全身合体）

Google 公式パラメトリック人体モデル **GNM V4**（`body` / `head` / `openxr_head`）と **GNM Head Prediction**（729点ランドマーク `GLR`・3D回帰 `GMR`・JAX精密最適化 `FirstOrderFitter`・`OpenXR ExpressionMapper`・`Semantic CVAE Sampler`）をすべて統合し、Blender 5.3 ネイティブ資産（`.blend` / `.glb` / `.obj` / `.mp4` / 4方向プレビュー）としてワンストップ制御する実践リファレンスです。

- **Shape / Blender 5.3 構築 CLI**: [`.agents/skills/blender/scripts/gnm_blender_bridge.py`](../scripts/gnm_blender_bridge.py)（外部 `pip` 依存ゼロ：`numpy`＋標準ライブラリ＋`bpy` のみ）
- **Prediction / 写真・動画3D復元＆全身合体 CLI**: [`.agents/skills/blender/scripts/gnm_prediction_bridge.py`](../scripts/gnm_prediction_bridge.py)（ホスト `python` から自動ディスパッチ：隔離 Python 3.12 `~/.cache/gnm/prediction_venv` で推論し Blender 5.3 へ直結）
- **キャッシュ階層**: `~/.cache/gnm/{models/v4_0, prediction/v4_0, repo, prediction_venv}`（`GNM_CACHE_DIR` 上書き対応）

---

## 1. ワンストップ CLI クイックスタート

### A. パラメトリック人体・表情・ポーズ生成（`gnm_blender_bridge.py`）
```powershell
# 1) 公式CDNからV4モデル3種＋OpenXR->PCA変換行列をキャッシュ
python .agents/skills/blender/scripts/gnm_blender_bridge.py fetch --variant all

# 2) 自己記述カタログ照会（summary / joints / deformation_rig / skeleton_scales / identity / expressions / openxr / vertex_groups / udim）
python .agents/skills/blender/scripts/gnm_blender_bridge.py catalog --variant body --section summary --json

# 3) JSON spec から Blender 5.3 シーン（.blend / .glb / 4方向PNG / MP4）を構築＆LBS誤差 <1e-4m 厳格検証
python .agents/skills/blender/scripts/gnm_blender_bridge.py build --spec path/to/spec.json --strict
python .agents/skills/blender/scripts/gnm_blender_bridge.py selftest --strict
```

### B. 写真・複数アングル写真・単眼動画からの3D復元 ➔ 全身 `GNM Body` 合体（`gnm_prediction_bridge.py`）
```powershell
# 1) 隔離 Python 3.12 推論環境＋重み自動セットアップ（--preset fast [edge_xxs+GMR] / high [vit_large+GMR] / all）
python .agents/skills/blender/scripts/gnm_prediction_bridge.py setup-prediction --preset all

# 2) 単一写真／同一人物複数枚写真から3D顔復元（fit/gmr）➔ 身長・ポーズ付き全身 GNM Body へ段差ゼロ合体！
python .agents/skills/blender/scripts/gnm_prediction_bridge.py predict-image `
  --input single_image/image_01.jpg --mode fit --fit-steps 300 --target body `
  --target-height-m 1.75 --pose-preset greeting `
  --out-audit-png out/landmarks_729_audit.png --out-blend out/person_body.blend `
  --out-glb out/person_body.glb --render-preview out/renders --strict

# 同一人物の複数枚写真から共通 Identity 統合復元（same_person_preset）＋実写整合 Blender Camera 生成
python .agents/skills/blender/scripts/gnm_prediction_bridge.py predict-image `
  --input same_person_images/set_01 --scenario same_person --mode fit --fit-steps 300 `
  --target body --match-camera --out-audit-png out/multiview_audit.png --out-blend out/multiview_body.blend --strict

# 3) 単眼動画から 3D フェイシャルキャプチャ（383D PCA＋68種OpenXR＋頭/目回転）➔ 全身アニメーション＆MP4生成！
python .agents/skills/blender/scripts/gnm_prediction_bridge.py predict-video `
  --input video/set_01/clip_01.mp4 --max-frames 45 --mode gmr --target body `
  --target-height-m 1.75 --pose-preset contrapposto --anim-driver openxr `
  --out-capture-npz out/capture.npz --out-audit-png out/video_audit.png `
  --out-blend out/anim_body.blend --render-mp4 out/anim_body.mp4 --strict

# 4) 保存済みの capture.npz を推論やり直しゼロ（数秒）で別の身長・体型・ポーズへリターゲット適用！
python .agents/skills/blender/scripts/gnm_prediction_bridge.py apply-capture `
  --capture out/capture.npz --target body --body-spec other_character_spec.json `
  --anim-driver pca_exact --out-blend out/retargeted.blend --render-mp4 out/retargeted.mp4 --strict

# 5) 公式 Semantic CVAE Sampler（20種の感情クラスブレンド × 性別・ルーツ Identity 生成）
python .agents/skills/blender/scripts/gnm_prediction_bridge.py sample-semantic `
  --expressions "happy=0.7,surprise=0.3" --gender female --ethnicity asian `
  --target body --target-height-m 1.66 --pose-preset greeting --out-blend out/semantic_char.blend --strict
```

---

## 2. モデル3種スペック ＆ Blender 5.3 ネイティブ不変条件

| Variant | 頂点数 / 四角面数 | 制御関節 / 変形ボーン | Identity 次元 | Expression 次元 | 用途 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`body`** | `37,105` / `37,000` quads | `64` 制御 / **`88` 変形**（Swing-Twist 28本） | `352`（骨格長 `61`＋残差 `291`） | `383` PCA（＋OpenXR `68` 双方向変換） | 全身素体・写真/動画からの全身アバター・アニメーション |
| **`head`** | `17,821` / `17,662` quads | `4`（`neck`, `head`, `left_eye`, `right_eye`） | `253`（`head` `170`＋`eyes` `3`＋`teeth` `80`） | `383` PCA（＋OpenXR `68` 双方向変換） | 写真/動画3D顔復元・カメラマッチVFX（Pose Correctives内蔵） |
| **`openxr_head`** | `17,821` / `17,662` quads | `4` | `126` | `68` OpenXR ネイティブ | OpenXR フェイストラッキング直結ヘッド |

1. **右手系純粋回転 $C \in SO(3)$（法線反転ゼロ）**: GNM 原生 `(Left=+X, Up=+Y, Fwd=+Z)` ➔ Blender 標準 **Z-up (`+Z`=頭頂、`Z=0`=接地、`+X`=左手、`-Y`=正面)**。
2. **オールクアッド ＋ 7 UDIM タイル (`UVMap_UDIM`) ＋ 光学クリア角膜**: `1001` Skin (`studio_skin`/`clay`), `1002/1004` EyeInterior, `1003/1005` EyeCornea (`BLENDED`, `Alpha=0.045`, `Roughness=0.022`, 拡散白濁ゼロ), `1006` TeethGums, `1007` Tongue（`clay` 時は舌・歯茎も無彩色モノクロ統一）。`GNM_Albedo` 頂点カラー属性に虹彩・瞳孔・強膜・歯・歯茎・唇を自動焼込。
3. **頂点グループ衝突ゼロ分離**: スキニング用グループ（88または64個）と分離し、53個の解剖学マスクは **`mask_<name>`** として登録。
4. **C++ ネイティブ Swing-Twist リグ**: Python Auto-Run 不要の Blender 標準 C++ `SWING_TWIST_Y` ドライバ（`SUM`＋1次多項式 `GENERATOR`）＋`COPY_ROTATION` により公式 GNM と最大誤差 `~1e-5 m` で一致。

---

## 3. キラー連携の内部数理仕様

1. **`GNM Head`（17,821頂点）➔ 全身 `GNM Body`（37,105頂点）完全合体（`project_head_identity_to_body`）**:
   - Quad-BFS グラフ同型探索により `GNM Head` 全17,821頂点と `GNM Body['head']` 17,821頂点の **厳密1対1全単射 `h_to_b`**（383次元表情基底の最大差 `0.0`）を確立。
   - 未観測の鎖骨・胸元ビブ（rings `0..10`）を `0.0`、`hockey_mask`（ring `>=29`）・耳・頭蓋・眼球・歯列を `1.0` に固定した20リング離散調和関数（$Lw=0$）× $C^2$ `smootherstep` 広帯域フェードと GMR Tikhonov 事前正則化（`teeth` 100倍減衰）を適用し、`GNM Body` の `face_000..099`＋`teeth_000..079`＋`eyes_000..002`（183次元、眼球領域 `15x` 重み）へ正則化最小二乗射影したうえで、残差を **`fit_head_residual` Shape Key (`value=1.0`)** に焼込むことで、**顔領域の形状誤差 `0.000 mm`・首境界段差 `0.000 mm`・鎖骨ドーナツ膨張ゼロ** を同時保証。
2. **OpenCV カメラ空間からの直立首回転抽出 ＆ 正立 `--match-camera`（誤差 `< 0.01 px`）**:
   - GMR / Fitter のカメラ空間首回転に含まれる OpenCV 座標反転 $R_X(\pi) = \text{diag}(1, -1, -1) \in SO(3)$ を $R_{\text{neck}}^{\text{upright}} = R_X(\pi) R_{\text{w2c}} R(\mathbf{r}_{\text{neck}})$ で厳密に除去し、直立した全身 `GNM Body` へ変換。
   - `--match-camera` 時も頭部姿勢・並進とカメラ外部行列 $R'_{\text{w2c}} = R_{\text{w2c}} R_X(\pi)$ に $R_X(\pi)$ を同時適用し、OpenCV 再投影一致（`~4e-5 px`）を保ったまま Blender 空間で頭部を **完全正立（`+Z` 上・`-Y` 正面）** に配置して `GNM_MatchedCamera`（`lens = 36 * fx / W`, `shift_x`, `shift_y`）を構築。
3. **双方向アニメーションドライバ（`--anim-driver openxr | pca_exact`）**:
   - `openxr`: LiteRT `ExpressionMapper` ＋ `EyeLookConverter` ＋ `SelectiveSmoothing / EyeWink / TonguePostprocessor` を通した68種 `oxr_*` Shape Key キーフレーム（軽量・`.glb`/ゲームエンジン互換）。
   - `pca_exact`: 動画シーケンスの383次元PCA軌道を平均＋`[-1, +1]` 正規化済み上位直交SVDモード（`pca_seq_00..`）へ無損失分解してキーフレーム打刻（サブミリ完全再現）。

---

## 4. JSON Spec 主要項目（`gnm_blender_bridge.py build --spec`）

- **骨格・身長**: `skeletal_pca_seed`, `skeletal_pca_sigma`, `skeletal_pca_z`, `limb_scales`（`legs`[大腿+下腿], `thighs`, `shins`, `hips_width`, `feet`, `shoulders`, `arms`, `upper_arms`, `forearms`, `hands`, `fingers`, `spine`, `neck`）, `bone_scales`（`skel_* > -0.95`）, `target_height_m`。
- **体型・顔・残差**: `identity`（辞書/配列）, `identity_seed`, `identity_sigma`, `body_pca`, `face_pca`, `teeth_pca`, `hand_pca`, `eyes_pca`, `head_residual_npz`（`fit_head_residual` 焼込）。
- **表情**: `expression`（383D PCA）, `openxr_expressions`（68種 OpenXR）, `semantic_expression`（20種感情クラス辞書：`happy`, `surprise`, `smile_wide`, `wink_left`, `wink_right`, `disgust`, `suck`, `compress_face`, `stretch_face`, `squint`, `platysma`, `blow`, `funneler`, `corners_down`, `pucker`, `mouth_left`, `mouth_right`, `lips_roll_in`, `snarl`, `tongue_center`）, `bake_openxr_shapekeys`, `bake_identity_shapekeys`。
- **ポーズ・モーション・出力**: `pose_preset`（`bind`, `a_pose`, `t_pose`, `contrapposto`, `greeting`, `walk_stride`）, `pose_euler_deg`（左右対称符号：挙手 `-rx`、肘/膝/指屈曲 `+ry`）, `pose_axis_angle_rad`, `finger_curl_deg`, `ground_plant`, `keyframes`, `capture_npz`, `anim_driver`（`openxr`/`pca_exact`）, `matched_camera`, `out_blend`, `out_glb`, `out_obj`, `render_preview`, `render_mp4`, `render_view`。

---

## 5. 制限事項と使い分け基準
- **裸素体のみ（衣服・頭髪・靴・皮膚テクスチャ画像は非同梱）**: 写真・動画から本人そっくりの3D頭部＆全身素体・フェイシャルアニメーションを生成する基盤として最適。衣装・髪が必要な場合は Blender 側でクロス/Hairノードを重ねるか MPFB2 等と併用する。
- **`body` は線形 Pose Correctives 非搭載**（`head` / `openxr_head` のみ内蔵）：130°超の極端な深屈曲クローズアップ時は Corrective Smooth / Sculpt で補完する。

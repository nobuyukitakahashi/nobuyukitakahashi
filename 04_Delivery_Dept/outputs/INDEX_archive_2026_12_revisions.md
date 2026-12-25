# 最終成果物（Output）納品アーカイブ（2026年12月 中間世代・比較検証パッケージ）

本ファイルは [`INDEX.md`](INDEX.md) の20KB以下維持（Zero-Net-Bloat）のため退避した **2026年12月の旧世代・中間比較パッケージおよび上旬完了案件** の単一正本アーカイブ台帳です（実ファイル格納先はすべて `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` のまま変更していません）。

---

## ✒️ 2. Adobe Illustrator — `outputs/illustrator/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-06 | `2026-12-06_oshiete_linear_no_real_logo/`<br>番組ロゴ「教えて！リニアのリアル」CMYK化 | [`full.md`](illustrator/2026-12-06_oshiete_linear_no_real_logo/output_20261206_oshiete_linear_no_real_logo_full.md) / [`_cmyk.ai`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.ai) / [`.pdf`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.pdf) | `.ai` / `.svg` / `.pdf` / MD | CMYKベクターv2（IoU 97.17%・QA PASS）。 |

---

## 🖼️ 3. Adobe Photoshop — `outputs/photoshop/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-10 | `20261210_adobe_express_pilot/`<br>Adobe Express × AGY パイロット | [`full.md`](photoshop/20261210_adobe_express_pilot/output_20261210_adobe_express_pilot_full.md) / [`banner.png`](photoshop/20261210_adobe_express_pilot/pilot_banner.png) | PNG / `.md` | 3層ハイブリッド実機検証（QA PASS）。 |
| 2026-12-07 | `20261207_cvn_newyear_kimono/`<br>株式会社CVN お正月着物＆門松PSD | [`full.md`](photoshop/20261207_cvn_newyear_kimono/output_20261207_cvn_newyear_kimono_full.md) / [`_cmyk.psd`](photoshop/20261207_cvn_newyear_kimono/airin_kumagai_newyear_cmyk.psd) | `.psd`×2 / `.md` | 3要素透過分離CMYK PSD（QA PASS）。 |

---

## 🎬 4. DaVinci Resolve — `outputs/davinci/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-25 | `20261225_iiden_home_cm30_elevenlabs_cmp/`<br>飯田まちづくり電力 30sCM 音声比較（ElevenLabs v4 vs Gemini） | [`full.md`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/output_20261225_iiden_home_cm30_elevenlabs_cmp_full.md) / [`AB聴き比べ30s`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/AB聴き比べ_Gemini版_vs_ElevenLabs版_CM30秒完パケ.mp3) / [`ElevenLabs30s`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/飯田まちづくり電力_CM30秒_ElevenLabs版_完パケ音源_NA音楽入り_試聴用.mp3) | `.wav`×3 / `.mp3`×5 / PNG / JSON / MD | 同一尺・同一BGM・`-16.5 LUFS`完全一致のA/B比較パッケージ（後続Mio版に統合・QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v2/`<br>飯田まちづくり電力 30sCM（v4水彩＋紙粘土・絵コンテ） | [`水彩v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_36s_v4_master.mp4) / [`紙粘土v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_36s_v4_master.mp4) / [`水彩絵コンテ.pdf`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_30s_v4_storyboard_a4.pdf) | `.mp4`×11 / `.pdf`×3 / `.blend`×19 | 水彩2D・紙粘土3DCG v4（`-16.6 LUFS`）＋A4絵コンテ×2（提供パッケージへ統合・QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v1/`<br>飯田まちづくり電力 30sCM（v1 36s完パケ） | [`紙粘土36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_clay_3dcg_36s_master.mp4) / [`水彩36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_wc_2d_36s_master.mp4) | `.mp4`×4 / `.wav`×4 / `.blend`×6 | 紙粘土3DCG＆水彩2D初版（30s/36s・`-16.5 LUFS`・QA PASS）。 |
| 2026-12-23 | `20261223_iiden_cm_36s_masters/`<br>飯田まちづくり電力 30sCM（Dreamina版36s） | [`水彩_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_wc30_dreamina_v2_master_36s.mp4) / [`紙粘土_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_clay30_dreamina_master_36s.mp4) | `.mp4`×2 / `.png`×2 / `.json`×2 | 前後3sカラーバー付36s・`-17.8 LUFS`（QA PASS）。 |

---

## 📝 5. Writing & Documents — `outputs/writing/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-07 | `2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/`<br>飯田商工会議所 NASログイン情報 | [`NAS情報_A4縦.pdf`](writing/2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/飯田商工会議所_ファイルサーバーログイン情報_A4縦.pdf) | `.pdf` (A4縦) | NAS・UNC・UPS情報1頁集約（Obsidian同期）。 |

---

## ✨ 7. Adobe After Effects — `outputs/aftereffects/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-11 | `20261210_cvn_iida_rugby_cm/`<br>高校ラグビー飯田高校応援 30sCM（旧v6） | [`full.md`](aftereffects/20261210_cvn_iida_rugby_cm/output_20261210_cvn_iida_rugby_cm_full.md) / [`CM_30s.mp4`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.mp4) / [`.aep`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.aep) | `.mp4` / `.aep` / MD | カラーバー付旧v6（後続 `20261212` v2.3へ更新・QA PASS）。 |

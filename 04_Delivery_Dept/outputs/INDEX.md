# 最終成果物（Output）納品インデックス（12大ジャンル別台帳）

全最終成果物の単一正本フォルダ（`<genre>/<案件>/` 配下に格納し、技術詳細は各 `output_*_full.md` に記録）。

- **月次アーカイブ台帳**: [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md)（2026年11月完了案件 16件）

| # | ジャンル | 格納フォルダ | スキル | 主な用途・形式 |
| :---: | :--- | :--- | :---: | :--- |
| 1 | **Blender** | [`blender/`](blender/) | `/blender` | 3Dモデリング・CG・3Dアニメ（`.blend`, `.glb`, `.png`, `.mp4`） |
| 2 | **Adobe Illustrator** | [`illustrator/`](illustrator/) | `/illustrator` | ベクターロゴ・CMYK印刷入稿・DTP（`.ai`, `.pdf`, `.svg`, `.png`） |
| 3 | **Adobe Photoshop** | [`photoshop/`](photoshop/) | `/photoshop` | 画像編集・PSD合成・バナー/サムネイル（`.psd`, `.png`, `.jpg`） |
| 4 | **DaVinci Resolve** | [`davinci/`](davinci/) | `/davinci` | 映像編集・カラグレ・テロップ・整音（`.mp4`, `.mov`, `.drp`） |
| 5 | **Writing & Documents** | [`writing/`](writing/) | `/writing` | 記事・調査レポート・会議資料・仕様書（`.md`, `.pdf`, `.html`） |
| 6 | **Adobe Premiere Pro** | [`premiere/`](premiere/) | `/premiere` | シーケンス編集・メディア書き出し（`.prproj`, `.mp4`, `.mov`） |
| 7 | **Adobe After Effects** | [`aftereffects/`](aftereffects/) | `/aftereffects` | モーショングラフィックス・TVCM・VFX（`.aep`, `.mp4`, `.wav`） |
| 8 | **Moho Pro 14** | [`moho/`](moho/) | `/moho` | 2Dベクターキャラアニメ・透過動画（`.moho`, `.mov`, `.webm`, `.mp4`） |
| 9 | **Pano2VR 8** | [`pano2vr/`](pano2vr/) | `/vr-tour` | 360°バーチャルツアー・スキン制作（`.ggsk`, HTML5, `.ggpkg`） |
| 10 | **krpano 1.24** | [`krpano/`](krpano/) | `/vr-tour` | 360°VRツアー・WebXR・ThreeJS・3DGS（`tour.xml`, HTML5タイル） |
| 11 | **PTGui Pro 13** | [`ptgui/`](ptgui/) | `/ptgui` | 360°パノラマスティッチ・HDR合成（`.pts`, `.jpg`, `.tif`, `.exr`） |
| 12 | **Web / WordPress・Avada** | [`web/`](web/) | `/wordpress-avada-maintenance` | WordPress/Avada保守・スタンドアロンWebアプリ（`.html`, `.php`, `.css`） |

---

## 🎨 1. Blender — `outputs/blender/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-24 | `20261223_cvn_cm_3s_logo_reveal/`<br>cvn 4秒CM用 3Dロゴ出現CG (v4.1) | [`full.md`](blender/20261223_cvn_cm_3s_logo_reveal/output_20261223_cvn_cm_3s_logo_reveal_full.md) / [`白背景4sMP4`](blender/20261223_cvn_cm_3s_logo_reveal/cvn_cm_logo_reveal_4s_white_2997fps.mp4) / [`透過4sMOV`](blender/20261223_cvn_cm_3s_logo_reveal/cvn_cm_logo_reveal_4s_alpha_overlay.mov) | `.mp4` / `.mov` / `.blend` / `.glb` / MD | Blender 5.3（385ノード）・約4,800本拡散収束4s（120F）＋SE（QA PASS）。 |
| 2026-11 | 2026年11月完了案件（4件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | ケーブル兄弟3Dアニメ・24Kロゴ・単体/ペア3Dモデル・いい-Net光3Dロゴ。 |

---

## ✒️ 2. Adobe Illustrator — `outputs/illustrator/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-23 | `20261223_iiden_home_cm36_v2/`<br>飯田まちづくり電力 CMシーン5「検針票」ロゴ | [`.svg`](illustrator/20261223_iiden_home_cm36_v2/s05_kenshinhyo_logo.svg) / [`_outlined.ai`](illustrator/20261223_iiden_home_cm36_v2/s05_kenshinhyo_logo_outlined.ai) | `.ai` / `.svg` / `.png` | 版画クラフト調アウトラインロゴ（`#37b0b0`・CMYK 0エラー・QA PASS 98/100）。 |
| 2026-12-22 | `2026-12-22_iida_machi_power_flyer/`<br>飯田まちづくり電力チラシ 入稿用（表・裏） | [`content`](illustrator/2026-12-22_iida_machi_power_flyer/content_iida_machi_power_flyer.md) / [`表面.ai`](illustrator/2026-12-22_iida_machi_power_flyer/A4たて_表面.ai) / [`裏面.ai`](illustrator/2026-12-22_iida_machi_power_flyer/A4たて_裏面.ai) | `.ai`×2 / `.png`×2 / MD | PAC A4縦・アウトライン・K100%化済（QA PASS）。 |
| 2026-12-16 | `2026-12-17_cvn_furusato_ad/`<br>南信州新聞 cvn企業広告（99×122.5mm） | [`構成案`](illustrator/2026-12-17_cvn_furusato_ad/構成案_南信州新聞_企業広告.md) / [`入稿.pdf`](illustrator/2026-12-17_cvn_furusato_ad/cvn_furusato_ad_99x122.5mm_outlined.pdf) | `.ai`×2 / `.pdf` / `.png` / MD | CMYK入稿＋編集AI（QA PASS 23/25）。 |
| 2026-12-14 | `2026-12-14_iiden_simpleplan_printpack/`<br>飯田まちづくり電力 シンプルプランチラシ | [`content`](illustrator/2026-12-14_iiden_simpleplan_printpack/content_iiden_simpleplan_printpack.md) / [`表面.pdf`](illustrator/2026-12-14_iiden_simpleplan_printpack/シンプルプラン_表面_プリントパック入稿用_アウトライン済.pdf) / [`裏面.pdf`](illustrator/2026-12-14_iiden_simpleplan_printpack/シンプルプラン_裏面_プリントパック入稿用_アウトライン済.pdf) | `.pdf`×2 / MD | PDF/X-1a・アウトライン・K100%済（QA PASS）。 |
| 2026-12-13 | `2026-12-19_minamishinshu_hanazono_ad/`<br>南信州新聞 高校ラグビー飯田高校応援広告 | [`content`](illustrator/2026-12-19_minamishinshu_hanazono_ad/content_hanazono_ad.md) / [`_cmyk.ai`](illustrator/2026-12-19_minamishinshu_hanazono_ad/入稿用データセット/2026-12-19_南信州新聞_花園広告_cmyk_outline.ai) / [`.pdf`](illustrator/2026-12-19_minamishinshu_hanazono_ad/入稿用データセット/2026-12-19_南信州新聞_花園広告_cmyk_outline.pdf) | `.ai` / `.pdf` / `.tif` / MD | A4横トンボ・UCR補正済CMYK入稿（QA PASS）。 |
| 2026-12-06 | `2026-12-06_oshiete_linear_no_real_logo/`<br>番組ロゴ「教えて！リニアのリアル」CMYK化 | [`full.md`](illustrator/2026-12-06_oshiete_linear_no_real_logo/output_20261206_oshiete_linear_no_real_logo_full.md) / [`_cmyk.ai`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.ai) / [`.pdf`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.pdf) | `.ai` / `.svg` / `.pdf` / MD | CMYKベクターv2（IoU 97.17%・QA PASS）。 |
| 2026-11 | 2026年11月完了案件（3件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | cvnプラスモバイルハガキ・Illustrator MCP検証・ロゴ6案提案書。 |

---

## 🖼️ 3. Adobe Photoshop — `outputs/photoshop/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-10 | `20261210_adobe_express_pilot/`<br>Adobe Express × AGY パイロット | [`full.md`](photoshop/20261210_adobe_express_pilot/output_20261210_adobe_express_pilot_full.md) / [`banner.png`](photoshop/20261210_adobe_express_pilot/pilot_banner.png) | PNG / `.md` | 3層ハイブリッド実機検証（QA PASS）。 |
| 2026-12-07 | `20261207_cvn_newyear_kimono/`<br>株式会社CVN お正月着物＆門松PSD | [`full.md`](photoshop/20261207_cvn_newyear_kimono/output_20261207_cvn_newyear_kimono_full.md) / [`_cmyk.psd`](photoshop/20261207_cvn_newyear_kimono/airin_kumagai_newyear_cmyk.psd) | `.psd`×2 / `.md` | 3要素透過分離CMYK PSD（QA PASS）。 |
| 2026-12-09 | `2026-12-27_furusato_cm_thumbnail/`<br>ふるさと合説2026 YouTubeサムネ | [`_1280x720.png`](photoshop/2026-12-27_furusato_cm_thumbnail/2026-12-27_ふるさと合同企業説明会2026_YouTubeサムネイル_1280x720.png) / [`_master.psd`](photoshop/2026-12-27_furusato_cm_thumbnail/2026-12-27_ふるさと合同企業説明会2026_YouTubeサムネイル_master.psd) | PNG / JPG / `.psd` | 104社対応・2MB未満（QA PASS）。 |
| 2026-11 | 2026年11月完了案件（1件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | Photoshop 2027 ローカルMCP構築＆実機検証。 |

---

## 🎬 4. DaVinci Resolve — `outputs/davinci/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-25 | `20261225_iiden_home_cm30_elevenlabs_mio/`<br>飯田まちづくり電力 30sCM 音声（ElevenLabs v4 / Mio版・3種聴き比べ） | [`full.md`](davinci/20261225_iiden_home_cm30_elevenlabs_mio/output_20261225_iiden_home_cm30_elevenlabs_mio_full.md) / [`3種聴き比べ`](davinci/20261225_iiden_home_cm30_elevenlabs_mio/3種聴き比べ_Gemini版_vs_MIKI版_vs_Mio版_CM30秒完パケ.mp3) / [`Mio版30s`](davinci/20261225_iiden_home_cm30_elevenlabs_mio/飯田まちづくり電力_CM30秒_ElevenLabs_Mio版_完パケ音源_NA音楽入り_試聴用.mp3) | `.wav`×3 / `.mp3`×4 / JSON / MD | 可愛く柔らかな `Mio` ボイス版＋Gemini/MIKI/Mio 3種比較（`-16.5 LUFS`・QA PASS）。 |
| 2026-12-25 | `20261225_iiden_home_cm30_elevenlabs_cmp/`<br>飯田まちづくり電力 30sCM 音声比較（ElevenLabs v4 vs Gemini） | [`full.md`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/output_20261225_iiden_home_cm30_elevenlabs_cmp_full.md) / [`AB聴き比べ30s`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/AB聴き比べ_Gemini版_vs_ElevenLabs版_CM30秒完パケ.mp3) / [`ElevenLabs30s`](davinci/20261225_iiden_home_cm30_elevenlabs_cmp/飯田まちづくり電力_CM30秒_ElevenLabs版_完パケ音源_NA音楽入り_試聴用.mp3) | `.wav`×3 / `.mp3`×5 / PNG / JSON / MD | 同一尺・同一BGM・`-16.5 LUFS`完全一致のA/B比較パッケージ（QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm_client_package/`<br>飯田まちづくり電力 30sCM 提供パッケージ | [`README`](davinci/20261223_iiden_home_cm_client_package/00_ご提供データ一覧_README.txt) / [`案A紙粘土30s`](davinci/20261223_iiden_home_cm_client_package/01_CM映像_最終版/飯田まちづくり電力_CM案A_紙粘土3DCG版_30秒_Web確認用.mp4) / [`案B水彩30s`](davinci/20261223_iiden_home_cm_client_package/01_CM映像_最終版/飯田まちづくり電力_CM案B_水彩2D版_30秒_Web確認用.mp4) | `.mp4`×4 / `.pdf`×2 / `.wav`×6 | 最終CM2案・絵コンテ・音源一式（QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v2/`<br>飯田まちづくり電力 30sCM（v4水彩＋紙粘土・絵コンテ） | [`水彩v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_36s_v4_master.mp4) / [`紙粘土v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_36s_v4_master.mp4) / [`水彩絵コンテ.pdf`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_30s_v4_storyboard_a4.pdf) | `.mp4`×11 / `.pdf`×3 / `.blend`×19 | 水彩2D・紙粘土3DCG v4（`-16.6 LUFS`）＋A4絵コンテ×2（QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v1/`<br>飯田まちづくり電力 30sCM（v1 36s完パケ） | [`紙粘土36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_clay_3dcg_36s_master.mp4) / [`水彩36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_wc_2d_36s_master.mp4) | `.mp4`×4 / `.wav`×4 / `.blend`×6 | 紙粘土3DCG＆水彩2D版（30s/36s・`-16.5 LUFS`・QA PASS）。 |
| 2026-12-23 | `20261223_iiden_cm_36s_masters/`<br>飯田まちづくり電力 30sCM（Dreamina版36s） | [`水彩_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_wc30_dreamina_v2_master_36s.mp4) / [`紙粘土_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_clay30_dreamina_master_36s.mp4) | `.mp4`×2 / `.png`×2 / `.json`×2 | 前後3sカラーバー付36s・`-17.8 LUFS`（QA PASS）。 |
| 2026-12-21 | `20261221_iiden_simpleplan_cm_15s/`<br>飯田まちづくり電力 シンプルプラン 15sCM | [`full.md`](davinci/20261221_iiden_simpleplan_cm_15s/output_20261221_iiden_simpleplan_cm_15s_full.md) / [`_master.mp4`](davinci/20261221_iiden_simpleplan_cm_15s/20261221_iiden_simpleplan_cm_15s_master.mp4) | `.mp4`×2 / `.wav` / `.png` / JSON | Seedance 2.6 Flash 1080p×3カット＋Lyria 4 BGM（`-15.8 LUFS`・QA PASS）。 |
| 2026-12-11 | `20261115_nagano_ekiden_iida_op/`<br>第75回長野県縦断駅伝 優勝祝賀ムービー（v9） | [`full.md`](davinci/20261115_nagano_ekiden_iida_op/output_20261208_nagano_ekiden_iida_op_full.md) / [`_FHD.mp4`](davinci/20261115_nagano_ekiden_iida_op/20261115_NaganoEkiden75_IidaShimoina_OP_7min_FHD.mp4) / [`.drp`](davinci/20261115_nagano_ekiden_iida_op/20261115_NaganoEkiden75_IidaShimoina_OP.drp) | `.mp4`×2 / `.drp` / MD | 通常版＋Suno版 `08:44.8`（QA PASS・詳細 `full.md`）。 |
| 2026-11 | 2026年11月完了案件（4件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | ワインとジャズのコンサート4K・DaVinci全15案件バックアップ・議会映像2件。 |

---

## 📝 5. Writing & Documents — `outputs/writing/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-25 | `2026-12-08_hikari_castvision_concert_2027/`<br>光キャストビジョンコンサート 2027年内容打ち合わせ 議事録 | [`full.md`](writing/2026-12-08_hikari_castvision_concert_2027/output_20261208_hikari_castvision_concert_2027_full.md) / [`議事録.md`](writing/2026-12-08_hikari_castvision_concert_2027/2026-12-08_光キャストビジョンコンサート2027年内容打ち合わせ_議事録.md) | Docs / `.md` / `.json` | 44分43.5秒・3名Lv.1・333ターン逐語＋要約・A4 Docs 39頁（QA PASS）。 |
| 2026-12-16 | `2026-12-16_kiribayashi_zaisanku_3rd/`<br>令和8年 第3回 桐林財産区管理会 議事録 | [`full.md`](writing/2026-12-16_kiribayashi_zaisanku_3rd/output_20261216_kiribayashi_zaisanku_3rd_full.md) / [`議事録.md`](writing/2026-12-16_kiribayashi_zaisanku_3rd/2026-12-16_第3回桐林財産区管理会_議事録.md) | Docs / `.md` / `.json` | 77分・話者13名逐語＋要約（QA PASS）。 |
| 2026-12-11 | `2026-12-11_cvn_kinoshita_delivery_note/`<br>納品書（cvn → 木下建設・A4縦） | [`納品書.pdf`](writing/2026-12-11_cvn_kinoshita_delivery_note/納品書_株式会社cvn_木下建設株式会社.pdf) / [`html`](writing/2026-12-11_cvn_kinoshita_delivery_note/delivery_note.html) | `.pdf` / `.html` / `.png` | A4縦1頁納品書（幾何0 errors・QA 19/20 PASS）。 |
| 2026-12-07 | `2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/`<br>飯田商工会議所 NASログイン情報 | [`NAS情報_A4縦.pdf`](writing/2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/飯田商工会議所_ファイルサーバーログイン情報_A4縦.pdf) | `.pdf` (A4縦) | NAS・UNC・UPS情報1頁集約（Obsidian同期）。 |
| 2026-11 | 2026年11月完了案件（3件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | イイダカイシャナビGA4分析・法務部門マニュアル・桐林CC検証会議資料。 |

---

## 🎞️ 6. Adobe Premiere Pro — `outputs/premiere/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.prproj` / `.mp4` / `.mov` | `/premiere` 管理。 |

---

## ✨ 7. Adobe After Effects — `outputs/aftereffects/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-24 | `20261224_cvn_jsports_present_cm_15s/`<br>J-SPORTS × cvn プレゼント告知 15sCM（v3.3） | [`full.md`](aftereffects/20261224_cvn_jsports_present_cm_15s/output_20261224_cvn_jsports_present_cm_15s_full.md) / [`完パケ21s.mp4`](aftereffects/20261224_cvn_jsports_present_cm_15s/CVN_JSports_Present_CM_15s_Master21s.mp4) / [`本編15s.mp4`](aftereffects/20261224_cvn_jsports_present_cm_15s/CVN_JSports_Present_CM_15s.mp4) / [`.aep`](aftereffects/20261224_cvn_jsports_present_cm_15s/CVN_JSports_Present_CM_15s.aep) | `.mp4`×2 / `.aep` / `.wav` / MD | 1080p/30fps・J-SPORTS表記統一・3Dスラム・前後3sバー（QA PASS）。 |
| 2026-12-12 | `20261212_cvn_iida_rugby_cm_30s/`<br>高校ラグビー飯田高校応援 30sCM（v2.3） | [`full.md`](aftereffects/20261212_cvn_iida_rugby_cm_30s/output_20261212_cvn_iida_rugby_cm_30s_full.md) / [`CM_30s.mp4`](aftereffects/20261212_cvn_iida_rugby_cm_30s/CVN_Iida_Rugby_CM_30s.mp4) / [`.aep`](aftereffects/20261212_cvn_iida_rugby_cm_30s/CVN_Iida_Rugby_CM_30s.aep) | `.mp4` / `.aep` / MD | 減算放送v2.3・`-16.1 LUFS`（QA PASS）。 |
| 2026-12-12 | `20261212_cvn_iida_rugby_cm_15s/`<br>高校ラグビー飯田高校応援 15sCM（v3.2） | [`full.md`](aftereffects/20261212_cvn_iida_rugby_cm_15s/output_20261212_cvn_iida_rugby_cm_15s_full.md) / [`CM_15s.mp4`](aftereffects/20261212_cvn_iida_rugby_cm_15s/CVN_Iida_Rugby_CM_15s.mp4) / [`.aep`](aftereffects/20261212_cvn_iida_rugby_cm_15s/CVN_Iida_Rugby_CM_15s.aep) | `.mp4` / `.aep` / MD | 減算放送v3.2・`-15.9 LUFS`（QA PASS）。 |
| 2026-12-11 | `20261210_cvn_iida_rugby_cm/`<br>高校ラグビー飯田高校応援 30sCM（旧v6） | [`full.md`](aftereffects/20261210_cvn_iida_rugby_cm/output_20261210_cvn_iida_rugby_cm_full.md) / [`CM_30s.mp4`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.mp4) / [`.aep`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.aep) | `.mp4` / `.aep` / MD | カラーバー付v6・`-16.0 LUFS`（QA PASS）。 |
| 2026-12-14 | `2026-12-27_furusato_cm/`<br>ふるさと合同企業説明会2026 TVCM（36s・3種） | [`_CM_36sec.mp4`](aftereffects/2026-12-27_furusato_cm/2026-12-27_ふるさと合同企業説明会2026_CM_36sec.mp4) / [`_MC版.mp4`](aftereffects/2026-12-27_furusato_cm/2026-12-27_ふるさと合同企業説明会2026_CM_36sec_ハイテンションMC版.mp4) / [`master.aep`](aftereffects/2026-12-27_furusato_cm/furusato2026_cm_master.aep) | MP4×3 / `.aep` | 前後3sカラーバー・11F開始・末尾1s静止（QA PASS）。 |

---

## 🎞️ 8. Moho Pro 14 — `outputs/moho/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.moho` / `.mov` / `.webm` / `.mp4` | `/moho` 管理。 |

---

## 🌐 9. Pano2VR 8 — `outputs/pano2vr/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.ggsk` / HTML5 / `.ggpkg` | `/vr-tour` 管理。 |

---

## 🥽 10. krpano 1.24 — `outputs/krpano/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11 | 2026年11月完了案件（1件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | 桐林クリーンセンター跡地 解体後360°VRツアー（空間解析ハイスペック版）。 |

---

## 📸 11. PTGui Pro 13 — `outputs/ptgui/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.pts` / `.jpg` / `.tif` / `.psd` / `.exr` | `/ptgui` 管理。 |

---

## 🌐 12. Web / WordPress・Avada — `outputs/web/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-22 | `2026-12-22_castvision_corporate/`<br>株式会社cvn 公式サイト刷新・別骨格3案 | [`full.md`](web/2026-12-22_castvision_corporate/output_20261222_castvision_corporate_full.md) / [`比較index.html`](web/2026-12-22_castvision_corporate/index.html) / [`候補A`](web/2026-12-22_castvision_corporate/candidate_a_clean_bento.html) / [`候補B`](web/2026-12-22_castvision_corporate/candidate_b_showcase_stage.html) / [`候補C`](web/2026-12-22_castvision_corporate/candidate_c_swiss_concierge.html) | HTML5×4 / PNG×6 / MD | 別骨格3案（Bento/Showcase/Swiss）・幾何0エラー（QA PASS）。 |
| 2026-12-15 | `20261215_iidajob_c0400_myhousesya/`<br>イイダカイシャナビ マイハウス社（`c0400`）追加 | [`README.md`](web/20261215_iidajob_c0400_myhousesya/README.md) / [`c0400.jpg`](web/20261215_iidajob_c0400_myhousesya/c0400.jpg) | `.jpg` (`480×480`) / `.md` | 2施設統合ロゴ・WP会員＆正式原稿反映・全300社AIチャット再同期（QA PASS）。 |

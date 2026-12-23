# 最終成果物（Output）納品インデックス（12大ジャンル別台帳）

本フォルダ（`04_Delivery_Dept/outputs/`）は、AIバーチャル組織のすべての最終成果物を単一正本として格納する**唯一の固定出力フォルダ**です。各案件は必ず `<genre>/<案件サブフォルダ>/` 配下に格納し、技術詳細は各案件の `output_*_full.md` に記録します。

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

## 🎨 1. Blender（3Dモデリング・CG・3Dアニメーション） — `outputs/blender/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11 | 2026年11月完了案件（4件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | ケーブル兄弟3Dアニメ・24Kロゴ・単体/ペア3Dモデル・いい-Net光3Dロゴ。 |

---

## ✒️ 2. Adobe Illustrator（ベクターロゴ・CMYK印刷・DTP） — `outputs/illustrator/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-23 | `20261223_iiden_home_cm36_v2/`<br>飯田まちづくり電力 CMシーン5「検針票をおてもとにご相談下さい」ロゴ（SVG/AI） | [`.svg`](illustrator/20261223_iiden_home_cm36_v2/s05_kenshinhyo_logo.svg) / [`_outlined.ai`](illustrator/20261223_iiden_home_cm36_v2/s05_kenshinhyo_logo_outlined.ai) / [`preview.png`](illustrator/20261223_iiden_home_cm36_v2/s05_kenshinhyo_logo_preview_200.png) | `.ai` / `.svg` / `.png` | 既存公式テキストロゴとテイスト統一した版画クラフト調アウトラインロゴ（AR P版画POP体ベース・`#37b0b0`・全15パス塗り専用・CMYKプリフライト0エラー・独立QA PASS 98/100）。 |
| 2026-12-22 | `2026-12-22_iida_machi_power_flyer/`<br>飯田まちづくり電力チラシ 入稿用（表・裏 `.ai`×2） | [`content`](illustrator/2026-12-22_iida_machi_power_flyer/content_iida_machi_power_flyer.md) / [`表面.ai`](illustrator/2026-12-22_iida_machi_power_flyer/A4たて_表面.ai) / [`裏面.ai`](illustrator/2026-12-22_iida_machi_power_flyer/A4たて_裏面.ai) | `.ai`×2 / `.png`×2 / MD | PAC A4縦・アウトライン化・K100%化済（QA PASS）。 |
| 2026-12-16 | `2026-12-17_cvn_furusato_ad/`<br>南信州新聞 cvn企業広告（99×122.5mm） | [`構成案`](illustrator/2026-12-17_cvn_furusato_ad/構成案_南信州新聞_企業広告.md) / [`入稿.pdf`](illustrator/2026-12-17_cvn_furusato_ad/cvn_furusato_ad_99x122.5mm_outlined.pdf) | `.ai`×2 / `.pdf` / `.png` / MD | CMYK入稿＋編集AI（QA PASS 23/25）。 |
| 2026-12-14 | `2026-12-14_iiden_simpleplan_printpack/`<br>飯田まちづくり電力 シンプルプランチラシ 入稿用 | [`content`](illustrator/2026-12-14_iiden_simpleplan_printpack/content_iiden_simpleplan_printpack.md) / [`表面.pdf`](illustrator/2026-12-14_iiden_simpleplan_printpack/シンプルプラン_表面_プリントパック入稿用_アウトライン済.pdf) / [`裏面.pdf`](illustrator/2026-12-14_iiden_simpleplan_printpack/シンプルプラン_裏面_プリントパック入稿用_アウトライン済.pdf) | `.pdf`×2 / MD | PDF/X-1a・アウトライン済・K100%補正済（QA PASS）。 |
| 2026-12-13 | `2026-12-19_minamishinshu_hanazono_ad/`<br>南信州新聞 第106回全国高校ラグビー 飯田高校応援広告（v4.0入稿セット） | [`content_hanazono_ad.md`](illustrator/2026-12-19_minamishinshu_hanazono_ad/content_hanazono_ad.md) / [`_cmyk_outline.ai`](illustrator/2026-12-19_minamishinshu_hanazono_ad/入稿用データセット/2026-12-19_南信州新聞_花園広告_cmyk_outline.ai) / [`.pdf`](illustrator/2026-12-19_minamishinshu_hanazono_ad/入稿用データセット/2026-12-19_南信州新聞_花園広告_cmyk_outline.pdf) / [`_editable.ai`](illustrator/2026-12-19_minamishinshu_hanazono_ad/minamishinshu_hanazono_ad_editable.ai) | `.ai` / `.pdf` / `.tif` / MD | A4横日本式トンボ・UCR補正済CMYK入稿セット（QA PASS）。 |
| 2026-12-06 | `2026-12-06_oshiete_linear_no_real_logo/`<br>番組ロゴ「教えて！リニアのリアル」CMYKベクター化（v2） | [`full.md`](illustrator/2026-12-06_oshiete_linear_no_real_logo/output_20261206_oshiete_linear_no_real_logo_full.md) / [`_cmyk.ai`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.ai) / [`.svg`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo.svg) / [`.pdf`](illustrator/2026-12-06_oshiete_linear_no_real_logo/oshiete_linear_no_real_logo_cmyk.pdf) | `.ai` / `.svg` / `.pdf` / MD | CMYKベクターv2（IoU 97.17%・QA PASS・詳細 `full.md`）。 |
| 2026-11 | 2026年11月完了案件（3件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | cvnプラスモバイルハガキ・Illustrator MCP検証・ロゴ6案提案書。 |

---

## 🖼️ 3. Adobe Photoshop（画像編集・PSD合成・バナー） — `outputs/photoshop/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-10 | `20261210_adobe_express_pilot/`<br>Adobe Express × AGY パイロットバナー | [`full.md`](photoshop/20261210_adobe_express_pilot/output_20261210_adobe_express_pilot_full.md) / [`pilot_banner.png`](photoshop/20261210_adobe_express_pilot/pilot_banner.png) / [`pilot_hero.png`](photoshop/20261210_adobe_express_pilot/pilot_hero.png) | PNG (`1080×1080`) / `.md` | 3層ハイブリッド実機パイロット（QA PASS・詳細 `full.md`）。 |
| 2026-12-07 | `20261207_cvn_newyear_kimono/`<br>株式会社CVN お正月着物＆門松CMYK PSD（通常＋高彩度） | [`full.md`](photoshop/20261207_cvn_newyear_kimono/output_20261207_cvn_newyear_kimono_full.md) / [`_cmyk.psd`](photoshop/20261207_cvn_newyear_kimono/airin_kumagai_newyear_cmyk.psd) / [`_vivid.psd`](photoshop/20261207_cvn_newyear_kimono/airin_kumagai_newyear_cmyk_vivid.psd) | `.psd`×2 (CMYK) / `.md` | 3要素透過分離CMYK PSD（QA PASS・詳細 `full.md`）。 |
| 2026-12-09 | `2026-12-27_furusato_cm_thumbnail/`<br>ふるさと合同企業説明会2026 YouTubeサムネイル（104社） | [`_1280x720.png`](photoshop/2026-12-27_furusato_cm_thumbnail/2026-12-27_ふるさと合同企業説明会2026_YouTubeサムネイル_1280x720.png) / [`.jpg`](photoshop/2026-12-27_furusato_cm_thumbnail/2026-12-27_ふるさと合同企業説明会2026_YouTubeサムネイル_1280x720.jpg) / [`_master.psd`](photoshop/2026-12-27_furusato_cm_thumbnail/2026-12-27_ふるさと合同企業説明会2026_YouTubeサムネイル_master.psd) | PNG / JPG / `.psd` | 104社対応・2MB未満サムネイル（QA PASS）。 |
| 2026-11 | 2026年11月完了案件（1件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | Photoshop 2027 ローカルMCP構築＆実機検証。 |

---

## 🎬 4. DaVinci Resolve（映像編集・カラーグレーディング・VFX） — `outputs/davinci/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-23 | `20261223_iiden_home_cm_client_package/`<br>飯田まちづくり電力 戸建て30秒CM クライアント提供用統合パッケージ（最終版2案・A4絵コンテ・CM30s音源・音楽原本） | [`README`](davinci/20261223_iiden_home_cm_client_package/00_ご提供データ一覧_README.txt) / [`案A紙粘土30s`](davinci/20261223_iiden_home_cm_client_package/01_CM映像_最終版/飯田まちづくり電力_CM案A_紙粘土3DCG版_30秒_Web確認用.mp4) / [`案B水彩30s`](davinci/20261223_iiden_home_cm_client_package/01_CM映像_最終版/飯田まちづくり電力_CM案B_水彩2D版_30秒_Web確認用.mp4) / [`案A絵コンテ`](davinci/20261223_iiden_home_cm_client_package/02_絵コンテ/飯田まちづくり電力_CM案A_紙粘土3DCG版_30秒_A4絵コンテ.pdf) / [`案B絵コンテ`](davinci/20261223_iiden_home_cm_client_package/02_絵コンテ/飯田まちづくり電力_CM案B_水彩2D版_30秒_A4絵コンテ.pdf) / [`CM30s完パケWAV`](davinci/20261223_iiden_home_cm_client_package/03_CM30秒音源/飯田まちづくり電力_CM30秒_完パケ音源_NA音楽入り_48k24b.wav) / [`音楽原本フルWAV`](davinci/20261223_iiden_home_cm_client_package/04_CM用まちでん音楽原本/飯田まちづくり電力のうた_フル完パケ_1m56s_48k24b.wav) | `.mp4`×4 / `.pdf`×2 / `.wav`×6 / `.mp3`×4 / `.txt`×2（計18ファイル） | **【クライアント提出用ワンパッケージ】** 最終版CM2案（30s Web確認用＋36s 放送用カラーバー付）・A4縦2頁絵コンテ2案・CM30s完パケ/音楽のみ音源（48k24b WAV＋320k MP3＋36s放送用）・『飯田まちづくり電力のうた』フル完パケ/カラオケ/歌詞を4サブフォルダ＋READMEへ統合（原本14本SHA-256一致・独立QA PASS）。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v2/`<br>飯田まちづくり電力 戸建て住宅向け30秒CM（v4水彩2D版＋v4水彩2D A4縦絵コンテ＋v4紙粘土新NA版＋v4紙粘土A4縦絵コンテ＋v3紙粘土指示書反映版＋v2水彩2D版・単独2sロゴ・旧CG指示書） | [`水彩v4絵コンテA4縦.pdf`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_30s_v4_storyboard_a4.pdf) / [`水彩v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_36s_v4_master.mp4) / [`水彩v4_30s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_30s_v4_master.mp4) / [`水彩v4監査ボード`](davinci/20261223_iiden_home_cm36_v2/audit/audit_board_wc_v4_36s_8frames.png) / [`紙粘土v4_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_36s_v4_master.mp4) / [`紙粘土v4_30s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_30s_v4_master.mp4) / [`紙粘土v4絵コンテA4縦.pdf`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_30s_v4_storyboard_a4.pdf) / [`紙粘土v3_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_36s_v3_master.mp4) / [`紙粘土v3_30s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_30s_v3_master.mp4) / [`v3監査ボード`](davinci/20261223_iiden_home_cm36_v2/audit/audit_board_clay_v3_36s_8frames.png) / [`紙粘土v2_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_clay_3dcg_36s_master.mp4) / [`水彩2D_36s`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_36s_master.mp4) / [`単独2s透過ロゴ`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_wire_logo_3dcg_2s_transparent.mov) / [`旧A4縦CG指示書.pdf`](davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_cm_storyboard_a4.pdf) | `.mp4`×11 / ProRes4444 `.mov` / `.pdf`×3 (水彩v4・紙粘土v4絵コンテA4縦各2頁・旧指示書5頁) / `.html`×3 / `.wav`×8 / `.blend`×19 / `.svg`×19 / `.png`×8 | **【v4水彩2D版 A4縦絵コンテPDF追加】** 水彩2D版v4マスター動画全6カット（5+6+5+5+4+5=30秒）の実フレーム・演出・表示CG・女性NA・完パケ仕様（36s `-16.6 LUFS / TP -2.3 dBFS`・30s `TP -2.5 dBFS`）を紙粘土v4と統一フォーマットのA4縦2頁完結PDFへ組版（幾何検証0 errors・独立QA PASS 24/25点）。既存**【v4水彩画3DCG版】【v4紙粘土・新NA版＋A4縦絵コンテPDF】**および旧版もすべて保全。 |
| 2026-12-23 | `20261223_iiden_home_cm36_v1/`<br>飯田まちづくり電力 戸建て住宅向け30秒CM（紙粘土Blender 3DCG版・水彩画2D版 36s完パケ） | [`紙粘土3DCG_36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_clay_3dcg_36s_master.mp4) / [`水彩2D_36s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_wc_2d_36s_master.mp4) / [`紙粘土3DCG_30s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_clay_3dcg_30s_master.mp4) / [`水彩2D_30s`](davinci/20261223_iiden_home_cm36_v1/20261223_iiden_home_wc_2d_30s_master.mp4) / [`監査ボード`](davinci/20261223_iiden_home_cm36_v1/audit/audit_board_clay_3dcg_36s_8frames.png) | `.mp4`×4 / `.wav`×4 / `.blend`×6 / `.png`×5 | 支給横組み公式SVGロゴ・メリット・シンプルプラン・全テキストをBlender 5.3 3DCG化（紙粘土版）／水彩画版2D維持＋親子掛け合い仮NA（Cut01–05）＋元36sCMマスター音源無改変＆Cut06公式サウンドロゴ歌唱（案A・`-16.5 LUFS`・QA PASS）。 |
| 2026-12-23 | `20261223_iiden_cm_36s_masters/`<br>飯田まちづくり電力 30秒CM（水彩・紙粘土 36s完パケ） | [`水彩_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_wc30_dreamina_v2_master_36s.mp4) / [`紙粘土_36s`](davinci/20261223_iiden_cm_36s_masters/20261223_iiden_clay30_dreamina_master_36s.mp4) / [`ボード水彩`](davinci/20261223_iiden_cm_36s_masters/audit_board_wc30_36s.png) / [`ボード紙粘土`](davinci/20261223_iiden_cm_36s_masters/audit_board_clay30_36s.png) | `.mp4`×2 / `.png`×2 / `.json`×2 | 前後3sカラーバー付36s・FHD30p・`-17.8 LUFS`（QA PASS）。 |
| 2026-12-21 | `20261221_iiden_simpleplan_cm_15s/`<br>飯田まちづくり電力 シンプルプラン 15秒CM（Dreamina Seedance 2.6 Flash 完パケ） | [`full.md`](davinci/20261221_iiden_simpleplan_cm_15s/output_20261221_iiden_simpleplan_cm_15s_full.md) / [`_master.mp4`](davinci/20261221_iiden_simpleplan_cm_15s/20261221_iiden_simpleplan_cm_15s_master.mp4) / [`_bgm_only.mp4`](davinci/20261221_iiden_simpleplan_cm_15s/20261221_iiden_simpleplan_cm_15s_bgm_only.mp4) / [`_48k24b.wav`](davinci/20261221_iiden_simpleplan_cm_15s/iiden_cm_15s_master_audio_48k24b.wav) | `.mp4`×2 / `.wav` / `.png` / JSON | Seedance 2.6 Flash 1080p×3カット＋公式ロゴ無改変抽出＋Lyria 4 BGM＋日本語NA（`-15.8 LUFS`・QA PASS）。 |
| 2026-12-11 | `20261115_nagano_ekiden_iida_op/`<br>第75回長野県縦断駅伝 飯田下伊那優勝祝賀ムービー（v9） | [`full.md`](davinci/20261115_nagano_ekiden_iida_op/output_20261208_nagano_ekiden_iida_op_full.md) / [`_FHD.mp4`](davinci/20261115_nagano_ekiden_iida_op/20261115_NaganoEkiden75_IidaShimoina_OP_7min_FHD.mp4) / [`_Suno_FHD.mp4`](davinci/20261115_nagano_ekiden_iida_op/20261115_NaganoEkiden75_IidaShimoina_OP_v6_SunoEpicRemix_FHD.mp4) / [`.drp`](davinci/20261115_nagano_ekiden_iida_op/20261115_NaganoEkiden75_IidaShimoina_OP.drp) | `.mp4`×2 / `.drp` / MD | 通常版＋Suno版 `08:44.8`（QA PASS・詳細 `full.md`）。 |
| 2026-11 | 2026年11月完了案件（4件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | ワインとジャズのコンサート4K・DaVinci全15案件バックアップ・議会映像2件。 |

---

## 📝 5. Writing & Documents（記事・調査レポート・会議資料・システム文書） — `outputs/writing/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-16 | `2026-12-16_kiribayashi_zaisanku_3rd/`<br>令和8年 第3回 桐林財産区管理会 議事録（A4 Google Docs同期） | [`full.md`](writing/2026-12-16_kiribayashi_zaisanku_3rd/output_20261216_kiribayashi_zaisanku_3rd_full.md) / [`議事録.md`](writing/2026-12-16_kiribayashi_zaisanku_3rd/2026-12-16_第3回桐林財産区管理会_議事録.md) / [`transcript.md`](writing/2026-12-16_kiribayashi_zaisanku_3rd/transcripts/2026-12-16_第3回桐林財産区管理会_transcript.md) | Docs / `.md` / `.json` | 77分10チャンク・話者13名逐語＋要約2部構成（QA PASS）。 |
| 2026-12-11 | `2026-12-11_cvn_kinoshita_delivery_note/`<br>納品書（株式会社cvn → 木下建設株式会社・A4縦） | [`納品書_株式会社cvn_木下建設株式会社.pdf`](writing/2026-12-11_cvn_kinoshita_delivery_note/納品書_株式会社cvn_木下建設株式会社.pdf) / [`delivery_note.html`](writing/2026-12-11_cvn_kinoshita_delivery_note/delivery_note.html) | `.pdf` (A4縦) / `.html` / `.png` | 発行元cvn・宛先木下建設のA4縦1頁納品書（4品目・幾何検証0 errors・独立QA PASS 19/20点）。 |
| 2026-12-07 | `2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/`<br>飯田商工会議所 NASログイン情報（A4縦） | [`飯田商工会議所_ファイルサーバーログイン情報_A4縦.pdf`](writing/2026-12-07_飯田商工会議所_ファイルサーバーログイン情報/飯田商工会議所_ファイルサーバーログイン情報_A4縦.pdf) | `.pdf` (A4縦・1頁) | NAS基本情報・アカウント・UNC・UPS情報をA4縦1頁に集約（Obsidian Vault同時格納）。 |
| 2026-11 | 2026年11月完了案件（3件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | イイダカイシャナビGA4分析・法務部門マニュアル・桐林CC検証会議資料。 |

---

## 🎞️ 6. Adobe Premiere Pro（シーケンス編集・書き出し） — `outputs/premiere/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.prproj` / `.mp4` / `.mov` | 専任スキル [`.agents/skills/premiere/SKILL.md`](../../.agents/skills/premiere/SKILL.md) により管理。 |

---

## ✨ 7. Adobe After Effects（モーショングラフィックス・TVCM・VFX） — `outputs/aftereffects/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-12 | `20261212_cvn_iida_rugby_cm_30s/`<br>高校ラグビー飯田高校応援 J SPORTS 4告知 30秒CM（v2.3・36s完パケ） | [`full.md`](aftereffects/20261212_cvn_iida_rugby_cm_30s/output_20261212_cvn_iida_rugby_cm_30s_full.md) / [`CM_30s.mp4`](aftereffects/20261212_cvn_iida_rugby_cm_30s/CVN_Iida_Rugby_CM_30s.mp4) / [`.aep`](aftereffects/20261212_cvn_iida_rugby_cm_30s/CVN_Iida_Rugby_CM_30s.aep) | `.mp4` (36s) / `.aep` / MD | 減算放送デザインv2.3・`-16.1 LUFS`（QA PASS・詳細 `full.md`）。 |
| 2026-12-12 | `20261212_cvn_iida_rugby_cm_15s/`<br>高校ラグビー飯田高校応援 J SPORTS 4告知 15秒CM（v3.2・21s完パケ） | [`full.md`](aftereffects/20261212_cvn_iida_rugby_cm_15s/output_20261212_cvn_iida_rugby_cm_15s_full.md) / [`CM_15s.mp4`](aftereffects/20261212_cvn_iida_rugby_cm_15s/CVN_Iida_Rugby_CM_15s.mp4) / [`.aep`](aftereffects/20261212_cvn_iida_rugby_cm_15s/CVN_Iida_Rugby_CM_15s.aep) | `.mp4` (21s) / `.aep` / MD | 減算放送デザインv3.2・`-15.9 LUFS`（QA PASS・詳細 `full.md`）。 |
| 2026-12-11 | `20261210_cvn_iida_rugby_cm/`<br>高校ラグビー飯田高校応援 30秒CM（旧v6・36s完パケ） | [`full.md`](aftereffects/20261210_cvn_iida_rugby_cm/output_20261210_cvn_iida_rugby_cm_full.md) / [`CM_30s.mp4`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.mp4) / [`.aep`](aftereffects/20261210_cvn_iida_rugby_cm/CVN_Iida_Rugby_CM_30s.aep) | `.mp4` (36s) / `.aep` / MD | 前後3秒カラーバー付v6・`-16.0 LUFS`（QA PASS・詳細 `full.md`）。 |
| 2026-12-14 | `2026-12-27_furusato_cm/`<br>ふるさと合同企業説明会2026 TVCM（36s・前後余白改訂・3種） | [`_CM_36sec.mp4`](aftereffects/2026-12-27_furusato_cm/2026-12-27_ふるさと合同企業説明会2026_CM_36sec.mp4) / [`_MC版.mp4`](aftereffects/2026-12-27_furusato_cm/2026-12-27_ふるさと合同企業説明会2026_CM_36sec_ハイテンションMC版.mp4) / [`_BGMのみ.mp4`](aftereffects/2026-12-27_furusato_cm/2026-12-27_ふるさと合同企業説明会2026_CM_36sec_BGMのみ.mp4) / [`master.aep`](aftereffects/2026-12-27_furusato_cm/furusato2026_cm_master.aep) | MP4×3 / `.aep` | 前後3s完全カラーバー・冒頭10F白余白/11F開始・29s音終了/末尾1s静止（QA PASS）。 |

---

## 🎞️ 8. Moho Pro 14（2Dベクターアニメーション・ボーンリグ・透過動画） — `outputs/moho/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.moho` / ProRes 4444 `.mov` / VP9 `.webm` / `.mp4` | 専任スキル [`.agents/skills/moho/SKILL.md`](../../.agents/skills/moho/SKILL.md) により管理。 |

---

## 🌐 9. Pano2VR 8（360°パノラマ・バーチャルツアー・スキン制作） — `outputs/pano2vr/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.ggsk` / HTML5出力 / `.ggpkg` | 専任スキル [`.agents/skills/vr-tour/SKILL.md`](../../.agents/skills/vr-tour/SKILL.md)（[`pano2vr-8.md`](../../.agents/skills/vr-tour/references/pano2vr-8.md)）により管理。 |

---

## 🥽 10. krpano 1.24（360°VRツアー・WebXR・ThreeJS・3DGS） — `outputs/krpano/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11 | 2026年11月完了案件（1件） | [`INDEX_archive_2026_11.md`](INDEX_archive_2026_11.md) | — | 桐林クリーンセンター跡地 解体後360°VRツアー（空間解析ハイスペック版）。 |

---

## 📸 11. PTGui Pro 13（360°パノラマスティッチ・HDR合成） — `outputs/ptgui/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| （随時追記） | — | — | `.pts` / `.jpg` / `.tif` / `.psd` / `.exr` | 専任スキル [`.agents/skills/ptgui/SKILL.md`](../../.agents/skills/ptgui/SKILL.md) により管理。 |

---

## 🌐 12. Web / WordPress・Avada（Web保守・スタンドアロンHTML） — `outputs/web/`

| 納品日 | 案件サブフォルダ / テーマ | メイン出力ファイル | フォーマット | 要約 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-22 | `2026-12-22_castvision_corporate/`<br>株式会社cvn 公式サイト（`castvision.net`）トップページ刷新・別骨格プロトタイプ3案 | [`full.md`](web/2026-12-22_castvision_corporate/output_20261222_castvision_corporate_full.md) / [`比較index.html`](web/2026-12-22_castvision_corporate/index.html) / [`候補A`](web/2026-12-22_castvision_corporate/candidate_a_clean_bento.html) / [`候補B`](web/2026-12-22_castvision_corporate/candidate_b_showcase_stage.html) / [`候補C`](web/2026-12-22_castvision_corporate/candidate_c_swiss_concierge.html) | HTML5×4 / PNG×6 / SVG×3 / JPG×3 / MD | 「いい-NET光10G×cvnプラスモバイル」獲得主役の別骨格3案（A: Bento＋3秒試算、B: 100svh 4層Showcase、C: Swiss 1px×0px 2ペイン伴走）。幾何検証0 errors・独立QA全案23/25点 PASS。 |
| 2026-12-15 | `20261215_iidajob_c0400_myhousesya/`<br>イイダカイシャナビ 株式会社マイハウス社（`c0400`）新規追加・正式原稿反映・全300社同期 | [`README.md`](web/20261215_iidajob_c0400_myhousesya/README.md) / [`c0400.jpg`](web/20261215_iidajob_c0400_myhousesya/c0400.jpg) | `.jpg` (`480×480`) / `.md` | 2施設統合ベクターロゴ・WP新規会員＆正式原稿4項目反映・301追加・企業検索＆AIチャットボット全300社再同期（07_QA PASS）。 |

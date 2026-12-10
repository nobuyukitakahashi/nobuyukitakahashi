# 最終納品パッケージ：全国高校ラグビー長野県代表・飯田高校応援「サテライトコース切替訴求」30秒CM

- **納品日**: 2026年12月10日
- **ジャンル**: `aftereffects`
- **格納場所**: `04_Delivery_Dept/outputs/aftereffects/20261210_cvn_iida_rugby_cm/`
- **QA検証**: `PASS`（独立読取専用 `qa-verifier` 検証済・v4改修版：1920×1080 / 29.97fps / 29.997s / H.264 12.93 Mbps / AAC 48kHz Stereo / 統合ラウドネス -16.08 LUFS（ebur128: -16.0 LUFS）/ True Peak -4.91 dBTP / 音声相互相関 0.9987 / 監査9フレーム MAE=0.0000 / 黒フレーム 0件 / CUT5純白 `#FFFFFF` 両ロゴ幅1060px・1058px（差2px）完全ホールド75/75フレーム / CUT5効果音SE5完全削除）
- **法務審査**: `SKIPPED（通常案件・J SPORTS公式ロゴ不使用／支給ロゴ規定準拠／QRコードなし確認済）`
- **同梱ファイル**:
  - `output_20261210_cvn_iida_rugby_cm_full.md`（本納品仕様書）
  - `CVN_Iida_Rugby_CM_30s.mp4`（完パケ本編 30秒・49,221,835 bytes）
  - `CVN_Iida_Rugby_CM_30s.aep`（Adobe After Effects 2027 編集可能マスター・7,960,273 bytes）
  - `audit_board_v4.png`（全5カット 9ショット視覚監査ボード・90%タイトルセーフガイド付）

## Part 1. 完成コンテンツ本編・制作仕様

### 1. 映像・音声技術実測値
| 項目 | 実測値 |
| :--- | :--- |
| 映像コーデック / 解像度 | H.264 (`avc1`, Main@L4.1, `yuv420p`) / 1920×1080 Full HD (16:9) |
| フレームレート / 尺 | 29.97fps (`30000/1001`) / 29.996633s（899フレーム） |
| 映像ビットレート | 12.93 Mbps（`aerender` テンプレート: `最良設定` / `H.264 - レンダリング設定を一致 - 15 Mbps`） |
| 音声コーデック / 規格 | AAC-LC (`mp4a`) / 48,000 Hz / 2ch Stereo / 189.1 kbps |
| ラウドネス実測（MP4） | Integrated `-16.08 LUFS` / True Peak `-4.91 dBTP` / LRA `2.20 LU` |
| マスター音声正本（参照元） | `02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm/masters/cm_master_audio_30s_48k24b.wav`（48kHz / 24bit PCM / 30.000s / -16.00 LUFS / TP -5.24 dBTP） |
| BGM / MCナレーション / SE | Suno v6 Pro WAV原盤（`take02`）＋ Google TTS（`gemini-3.8-flash-tts` 男性MC `Fenrir`）＋ カスタムSE 4点同期MA（CUT5ジングルSE5削除済） |

### 2. 全5カット構成（実写なし・J SPORTS風 3Dモーショングラフィックス）
| カット | 時間 | 構成・表示テロップ |
| :--- | :--- | :--- |
| **CUT 1** | 0:00〜0:06 (6s) | 「祝！全国高校ラグビー出場」「長野県代表」「飯田高校」「ALL JAPAN HIGH SCHOOL RUGBY CHAMPIONSHIP」（3D押し出し＆カメラワーク） |
| **CUT 2** | 0:06〜0:12 (6s) | 「1回戦」「飯田高校（長野県代表） VS 松山聖陵（愛媛県代表）」「KICK OFF 12月28日(月) 午前10:55 キックオフ」「J SPORTS 4 で生中継！」（※J SPORTS公式ロゴ不使用・極太斜体赤黒オマージュタイポ代用） |
| **CUT 3** | 0:12〜0:20 (8s) | 白背景反転・3D立体インフォグラフィック「cvn『シンプルコース』ご契約中の方へ」（`cvn`と他文字の高さを揃えて拡大表示）「現在のコース シンプルコース」`>>>`「J SPORTS 4 視聴OK! サテライトコース への変更で視聴OK!」「POINT フリーアクセスへお電話ください」 |
| **CUT 4** | 0:20〜0:27 (7s) | 暗背景＋3D立体ホワイトプレート＆赤帯パルス発光「コース変更のお申し込みは今すぐ！」＋支給フリーアクセス番号ロゴ（`[FREE] フリーアクセス 0800-800-2794`）大きく中央配置＋「お早めに！ ※試合直前は混雑します。お早めに！」（**QRコードなし・Web/ONLINE表記なし**） |
| **CUT 5** | 0:27〜0:30 (3s) | 純白背景（`#FFFFFF`）センター配置：`cvn` メインカラーロゴ（`cvn_logo_ver8.ai` 最上段1種のみ抽出・幅1060px）＋フリーアクセスロゴ（`freeAccess_logo.ai` `0800-800-2794`・幅1058px）を同幅揃えで完全ホールド固定表示（75/75フレーム静止・Closing Jingle効果音削除済） |

### 3. 再編集用リソース参照先（作業正本）
`.aep` プロジェクトから参照する元アセット・スクリプト類は以下に保持しています。
- 作業ディレクトリ: `02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm/`
  - AE構築スクリプト: `build_cvn_rugby_cm.jsx`（v4、`effectWarnings: []`）
  - 確定仕様書: `CM_SPEC_CONFIRMED.md`
  - 支給ロゴ: `assets/cvn_logo_ver8.ai`, `assets/freeAccess_logo.ai`
  - 音声マスター: `masters/cm_master_audio_30s_48k24b.wav`

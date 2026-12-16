# 最終納品パッケージ：令和8年 第3回 桐林財産区管理会 議事録（2026年12月16日開催）

- **納品日**: 2026年12月16日
- **ジャンル**: `writing`（`/audio-meeting-minutes`）
- **格納場所**:
  - **AI組織単一正本**: `04_Delivery_Dept/outputs/writing/2026-12-16_kiribayashi_zaisanku_3rd/`
  - **指定Google共有ドライブ（Googleドキュメント出力先）**: `G:\共有ドライブ\桐林区会\桐林区_財産区\2026-12-26_第3回_桐林財産区管理会\令和8年 第3回 桐林財産区管理会 議事録.gdoc`（Folder ID: `1ne03MFDLUozcedRTVMncehl-U3hEo6ki`）
  - **GoogleドキュメントURL**: https://docs.google.com/document/d/152MahzGcczaLrZ13RbvHZK6VFjh87BDrDd7GNxwQ_EE/edit
- **QA検証**: `PASS`（`07_QA_Dept` / `qa-verifier` 独立検収合格：UTF-8 BOMなし、全10チャンク `01:17:11` 完全聴取・全147ターン逐語一致・時刻逆転0件・Lv.2〜3無断実名化0件・A4ページ組版全37頁実描画監査合格）
- **法務審査**: `SKIPPED（内部・共有ドライブ議事録案件）`
- **同梱ファイル**:
  - `output_20261216_kiribayashi_zaisanku_3rd_full.md`（本統合仕様・検収記録）
  - `2026-12-16_第3回桐林財産区管理会_議事録.md`（完全版2部構成議事録 Markdown原本）
  - `2026-12-16_第3回桐林財産区管理会_議事録.gdoc.json`（Googleドキュメント同期メタデータ：`doc_id` / `url` / `463 ops`）
  - `transcripts/2026-12-16_第3回桐林財産区管理会_transcript.md`（Phase 1 ケバ取り逐語記録正本）

## Part 1. 完成コンテンツ本編・制作仕様

- **元音声**: `G:\共有ドライブ\桐林区会\桐林区_財産区\2026-12-26_第3回_桐林財産区管理会\12月16日（18-54）第3回桐林財産区管理会.m4a`（48kHz ステレオ AAC、`4631.35秒`＝`01:17:11`）
- **音響前処理（Phase 0）**: `prepare_audio.py` により `large_room` プロファイル適用（平均音量 `-33.9 dB` → `-15.8 dB`、無音境界ベース480秒×10チャンク分割、先頭15秒オーバーラップ）。
- **話者識別（Phase 1）**: 会議情報（出席16名・欠席1名）および正本辞書（`dictionary.md`）を参照しつつ実音声のみで聴取。本人名乗り・明確呼称のある5名を `Lv.1`、役職確定または近距離特徴のある3名を `Lv.2`（うち `話者B`＝桐林区会計、`話者G`＝桐林区副区長）、声質追跡可能な5名を `Lv.3` の計13名として話者台帳を確定し、未発言3名・欠席1名を分離記載。
- **A4 Googleドキュメント組版（Phase 2）**: `export_gdoc.py` により `--pageless=false`（A4ページ設定・全37ページ・463バッチ操作）、`Noto Sans JP`（タイトル14pt / H2 11.5pt / 本文9.5pt / 表8.5pt）、日本語表示幅ベースの7列表列幅保護、第1部と第2部の自動改ページ、話者ヘッダー帯＋12ptインデント装飾を適用。
- **話者実名確定時の更新コマンド**:
  `話者A`〜`話者H` の個人名が確定した際は、`replace_speaker.py` で `_transcript.md` と `_議事録.md` を一括置換し、話者表・未発言欄・要確認欄を整えたうえで `export_gdoc.py --update 152MahzGcczaLrZ13RbvHZK6VFjh87BDrDd7GNxwQ_EE` を実行することで4点同期更新が可能。

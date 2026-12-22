# Audio Meeting Minutes: 音響プロファイル・話者ラベリング・組版仕様リファレンス

[`SKILL.md`](../SKILL.md) から分離した詳細仕様書（4段階話者ラベリング規約、Phase 0 音響プロファイル、Phase 1/2 レイアウト・Google Docs A4 組版パラメータ、話者一括更新4点チェック・`gwscli` 個別コマンド例）。

---

## 0. 4段階話者ラベリング規約（無理な断定の禁止）
- **Lv.1 確定実名**（例：`山田課長`）：音声内で名乗り／明確な呼称＋声質一貫で確信度「高」の場合のみ。
- **Lv.2 推定候補付き仮ID**（例：`話者A（男性・進行役／山田課長？）`）：有力候補はあるが決定的根拠なし（断定禁止）。
- **Lv.3 匿名一貫ID**（例：`話者B（女性・声高め）`）：実名不明だが声質・音質から同一人物として追跡可能。
- **Lv.4 特定不能**（例：`話者不明（遠距離／重複）`）：騒音・距離・重複等で紐づけ不能（既存話者へ無理に吸収しない）。
- **相槌・聴取不能処理**：短い相槌で話者を切り替えない。聴取不能箇所は創作せず `[聴取不能: MM:SS付近（騒音/距離）]` / `[要確認: ○○？]` と明記し、第1部要約でも未確定話者を実名化しない。

---

## 1. `prepare_audio.py` 音響プロファイル ＆ チャンク分割仕様

```bash
python "<skill_dir>/scripts/prepare_audio.py" "<audio_path>" --out-dir "work/<meeting_slug>"
```

- **音響プロファイル自動判定**（デフォルト `--profile auto`）：
  - `standard`：通常会議室向け（空調等の低周波除去＋動的音量正規化）。
  - `large_room`：**大会議室・ホール・強い残響・遠距離席混在向け**（低中域の残響こもり軽減 `280Hz` ＋日本語子音明瞭度強調 `2.8kHz` ＋近距離コンプレッサー＋遠距離最大18倍 `dynaudnorm`）。平均音量 `-32dB` 未満または音量差 `26dB` 超で自動選択（8名以上・残響強環境では `--profile large_room --chunk-seconds 480` 明示指定も可）。
  - `light`：オンライン会議等のクリア録音向け。
  - `raw`：無加工分割のみ（ノイズ除去で不自然になる場合の原音併用用）。
- **無音境界チャンク分割**：
  - `large_room` 時は話者ドリフト防止のため **8分単位（480秒）**、通常は **10分単位（600秒）** ＋ **先頭15秒オーバーラップ**。
  - 各チャンクの絶対開始時刻を記録した `manifest.json` を出力する。チャンク境界のオーバーラップ区間（15秒）は重複を除去し、話者IDの一貫性を検証して接続する。
- **Gemini Transcribe 1 高精度API補助（2026-12 実測・`prepare_audio.py --transcribe` 任意併用）**：
  - `python "<skill_dir>/scripts/prepare_audio.py" "<audio_path>" --out-dir "work/<meeting_slug>" --transcribe [--glossary "<terms.txt|json>"]` で、分割済み各チャンク（8分/10分＝15分未満の最大8話者分離制約に適合）に対し `gemini-transcribe-1`（`mode: "VERBATIM"`, `wordTimestamp: true`, `diarization: true`, 最大 **1,000語** `customVocabulary` バイアシング・空応答指数バックオフリトライ内蔵）を実行し、`chunks/chunk_XXX_anchor.json` を出力して `manifest.json` へ紐づける。
  - **実音声正本原則（厳守）**：`chunk_XXX_anchor.json` は Phase 1 でのタイムスタンプ位置決めおよび難読固有名詞・専門用語の綴り確認用の**補助アンカー専用**とする。**話者プロファイル表の確定と Lv.1〜4 ラベリングは必ず `Gemini 4 Carbon / Neon` の実音声聴取を正本**とし、API仮話者ラベルのみで未確認話者を実名断定してはならない。
  - **`Gemini 4 Live Translate` 併用会議での原音正本規約**：Google Meet や通訳ストリーム等で `Gemini 4 Live Translate`（またはリアルタイム翻訳合成音声）が使用されている会議では、翻訳合成後の音声トラックを議事録の正本入力にしてはならない。必ず**発言者の原音トラック（Original Raw Audio）**を保存・入力し、翻訳音声しか存在しない場合は基本情報欄に `[注意: 翻訳合成音声トラックからの記録（原音未取得）]` と明記して原文ニュアンス断定を避ける。

---

## 2. 逐語記録レイアウト規約 ＆ `export_gdoc.py` A4組版仕様

### 2.1 第2部（逐語議事記録）の可読性レイアウト規約
- 1発言を箇条書き1行の「文字の壁」に詰め込まず、**トピック見出し（`### 3-1. 開会・挨拶（00:00〜03:06）` 等）** で議論の区切りを設ける。
- 各発言は **話者ヘッダー行（`**【MM:SS】話者名**`、1時間超は `【HH:MM:SS】`）** と **発言本文** を空行で分離する（見出し `####` は使わず太字独立行とし目次を簡潔に保つ）。
- 長い発言は**言葉そのものを1文字も削らず・変えずに**、意味の区切り・話題転換・項目読み上げの切れ目（目安150〜250字ごと）で空行を入れて段落分けする。

### 2.2 完全版 Markdown 原本（`outputs/YYYY-MM-DD_<会議名>.md`）の必須構成
1. **■ 1. 基本情報 ＆ 話者プロファイル表**
   - 会議名・日時・音声ファイル・録音環境所見（騒音・距離等）
   - 話者プロファイル表（`話者ID / 表示名 / レベル(Lv.1〜4) / 声質・距離・役割の特徴 / 推定根拠（初出時刻＋代表発言要約） / 確信度 / 初出時刻`）
   - 出席者リストのうち未発言または音声未特定の参加者（リスト提供時のみ）
2. **■ 2. 第1部：詳細構造化要約**
   - エグゼクティブサマリー（3〜5行）
   - 確認された事実関係リスト（客観事実のみ）
   - 議題別の詳細議論 ＆ 賛否・意見の相違点まとめ（未確定話者は Lv.2〜4 表記のまま記載）
   - 決定事項（Decisions）
   - アクションアイテム（ToDo：担当者・内容・期限 ※未定は `※要確認`）
   - 保留事項・リスク・要確認事項一覧
3. **■ 3. 第2部：発言者別 逐語議事記録**
   - Phase 1 のケバ取り逐語記録を完全収録（省略・要約禁止）。

### 2.3 `export_gdoc.py` 日本語A4印刷最適化仕様
```bash
# 新規作成
python "<skill_dir>/scripts/export_gdoc.py" "outputs/YYYY-MM-DD_<会議名>.md"
# 既存更新
python "<skill_dir>/scripts/export_gdoc.py" "outputs/YYYY-MM-DD_<会議名>.md" --update <DOC_ID>
```
- `gdocs mutate create --pageless=false` ＋ `mutate batch` ＋ 日本語表示幅ベース最適列幅配分（`table_col_widths`・最小幅保護）を使用（※従来の `gdocs mutate import-md` はタイトル過大・書式劣化のため不使用）。
- **文字サイズ（`Noto Sans JP`）**：カテゴリラベル `8pt` ／ 文書タイトル **`14pt`** ／ H2 `11.5pt`（淡青帯） ／ H3 `10.5pt` ／ H4 `9.5pt` ／ 本文・逐語 **`9.5pt`** ／ 表 `8.5pt` ／ フッター `8pt`。
- **第1部と第2部の間の自動改ページ**（A4印刷時に逐語記録が新ページ先頭から開始）。
- **第2部装飾**：話者ヘッダー帯（淡グレー `#F1F3F4`＋濃紺太字話者名＋時刻バッジ）＋発言本文左インデント `12pt` ＋行間 `120%` ＋場内応答 `（〇〇：〜）` グレー色分け＋`[聴取不能]`/`[要確認]` 薄赤ハイライト。
- **同期メタデータ**：`outputs/YYYY-MM-DD_<会議名>.gdoc.json` に `doc_id` と `url` を自動保存。

---

## 3. 話者確定時の4点セット点検（`replace_speaker.py` 実行後に必須）

```bash
python "<skill_dir>/scripts/replace_speaker.py" \
  "transcripts/YYYY-MM-DD_<会議名>_transcript.md" \
  "outputs/YYYY-MM-DD_<会議名>.md" \
  --map "話者A（男性・進行役／山田課長？）=山田課長" \
  --map "話者B（女性・声高め）=佐藤係長"
```

文字列置換後に以下4箇所を必ずセットで整合更新する：
1. **話者プロファイル表**：対象話者のレベルを `Lv.1`、確信度を `高（ユーザー確定）` へ更新。
2. **「出席者リスト上の未発言の参加者」欄**：未確定候補表記を確定した未発言者名へ更新。
3. **第1部「要確認箇所」欄**：確定済み話者の未確定注記を削除（聴取不能箇所のみ残す）。
4. **Google ドキュメント同期更新**：`.gdoc.json` の `doc_id` に対し `export_gdoc.py --update <DOC_ID>` を実行。

---

## 4. `gwscli` 個別コマンド例（単発登録時）

一括登録時は [`sync_workspace_items.py`](../../gwscli/scripts/sync_workspace_items.py) を優先する。単発実行時の構文は以下の通り（詳細：[gwscli](../../gwscli/SKILL.md)）：

```powershell
# Google ToDo 追加（締切日は --deadlineDate、実施日は --scheduledDate ＋ --timeZone="Asia/Tokyo" 必須）
gwscli tasks create_task `
  --title="<アクション内容>（担当：<氏名>）" `
  --deadlineDate="YYYY-MM-DD" `
  --timeZone="Asia/Tokyo" `
  --description="会議：YYYY-MM-DD <会議名>`n議事録：https://docs.google.com/document/d/<DOC_ID>/edit"

# 次回会議の Google カレンダー登録（オフセット・Zなしのローカル ISO 8601、HITL待機時は ALLOW_ONCE\n 送信）
gwscli calendar create_event `
  --summary="<次回会議名>" `
  --startTime="YYYY-MM-DDTHH:MM:00" `
  --endTime="YYYY-MM-DDTHH:MM:00" `
  --location="<場所またはオンライン>" `
  --description="前回議事録：https://docs.google.com/document/d/<DOC_ID>/edit"
```

# Gemini Transcribe 1 スキル適合ベンチマーク評価レポート（2026-12-17）

- **実施日時**: 2026-12-17 19:20–19:33 JST
- **評価対象**: `models/gemini-transcribe-1`（`google-genai==3.11.1`, `v1beta`）vs 現行 [`audio-meeting-minutes`](../../.agents/skills/audio-meeting-minutes/SKILL.md) フロー（`prepare_audio.py`＋`models/gemini-4-neon` / `models/gemini-4-hydrogen` 直接聴取）
- **対象スキル**: [`.agents/skills/audio-meeting-minutes/SKILL.md`](../../.agents/skills/audio-meeting-minutes/SKILL.md) / [`references/pipeline-and-gdoc-spec.md`](../../.agents/skills/audio-meeting-minutes/references/pipeline-and-gdoc-spec.md)（※本評価完了時点で既存スキル無改変）
- **総合判定**:
  - **単体置換（Phase 1 正本エンジン化）**: **`REJECT`（不採用）** — 日本語の類音・固有名詞・役職誤変換が議事録実務の許容水準を大きく下回る。
  - **ハイブリッド補助（超高速・10ms単語タイムスタンプ＋話者境界アンカー）**: **`CONDITIONAL ADOPT`（長尺会議30分超向けの任意補助として現行リファレンス方針を実測裏付け）**。
  - **`gemini-live-1` / `gemini-live-duplex-1`**: リアルタイム対話用途（`bidiGenerateContent`）であり、事前録音議事録パイプライン要件と非合致のため**観測維持**。

---

## 1. 実測データセット ＆ 前処理条件

`prepare_audio.py --profile auto` を通した実務会議音声2件（計 10分31秒）を使用（元音声不変）。

| サンプルID | 音源（実務録音） | 長さ | `prepare_audio.py` 診断結果 | 特徴 |
| :--- | :--- | :---: | :--- | :--- |
| `short_petition` | `2026-11-13_南信州広域連合へ要望書提出/edited_audio_16k.wav` | 02:42 (`162.35s`) | `standard`（平均 `-21.3 -> -16.7 dB`） | 3名以上の対面要望書手交・役職語彙あり |
| `council_zenkyo` | `2026-11-13_南信州広域連合議会_全員協議会/mp3_1328_first450s.mp3` | 07:49 (`468.75s`) | `standard`（平均 `-21.6 -> -18.2 dB`、ピーク飽和 `-0.0 dB` 警告） | 冒頭91秒準備雑音＋司会/議長/連合長/参事の複数話者＋地域固有名詞多数 |

- **共通固有名詞辞書（25語）**: 南信州広域連合, 南信州広域連合議会, 全員協議会, 広域連合長, 飯田市, 構成13町村名, 要望書, リニア中央新幹線, 三遠南信自動車道, ごみ処理施設, 桐林, 稲葉, 佐藤健。

---

## 2. 定量ベンチマーク結果（速度・トークン・コスト・安定性）

### 2-1. `short_petition`（02:42 / 162.35秒）

| 構成 | 結果 | 所要時間 | 速度比 (`xRT`) | 出力文字数 | 話者 / 単語TS | Input / Output / Thought Tokens | 辞書語Hit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gemini-transcribe-1` (`VERBATIM`+diar+wordTS, 辞書なし) | PASS | `4.36s` | `37.2x` | `798` | 3名 / `744`語 | `4,060 / 359 / 0` | `0 / 0` |
| `gemini-transcribe-1` (`VERBATIM`+diar+wordTS+`custom_vocabulary`) | PASS | **`3.35s`** | **`48.5x`** | `825` | 3名 / `772`語 | `4,060 / 368 / 0` | `1 / 1` |
| `gemini-transcribe-1` (`VERBATIM`+diar+wordTS+`adaptation_phrases`) | PASS | `3.76s` | `43.2x` | `825` | 3名 / `772`語 | `4,060 / 368 / 0` | `1 / 1` |
| `gemini-transcribe-1` (`SMART`+`custom_vocabulary`, diarなし) | PASS | `1.59s` | `102.1x` | `677` (要約縮退) | なし / `0`語 | `4,060 / 304 / 0` | `0 / 0` |
| `gemini-transcribe-1` (`SMART`+`diarization=True`) | **FAIL** | `0.09s` | — | — | — | `400 INVALID_ARGUMENT` | — |
| `gemini-4-neon` (現行標準・辞書プロンプト) | PASS | `30.02s` | `5.4x` | **`1,086`** | 3名 / 発言TS | `5,411 / 561 / 3,640` | `1 / 1` |
| `gemini-4-hydrogen` (高速汎用・辞書プロンプト) | PASS | `48.76s` | `3.3x` | **`1,084`** | 4名 / 発言TS | `5,411 / 565 / 8,544` | `1 / 1` |

### 2-2. `council_zenkyo`（07:49 / 468.75秒 ＆ 150秒分割スポット検証）

| 構成 | 対象長 | 結果 | 所要時間 | 速度比 (`xRT`) | 出力文字数 | 話者 / 単語TS | Input / Output / Thought Tokens | 辞書語Hit |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gemini-transcribe-1` (`VERBATIM`+diar+wordTS, 辞書なし) | 07:49 | PASS | `7.76s` | `60.4x` | `2,354` | 5名 / `2,100`語 | `11,721 / 1,290 / 0` | `2 / 7` |
| `gemini-transcribe-1` (`VERBATIM`+diar+wordTS+`custom_vocabulary`) | 07:49 | PASS | **`6.96s`** | **`67.4x`** | `2,355` | 5名 / `2,098`語 | `11,721 / 1,293 / 0` | `3 / 9` |
| `gemini-transcribe-1` (`SMART`+`custom_vocabulary`) | 07:49 | PASS | `3.19s` | `146.9x` | `1,258` (**-47%省略**) | なし / `0`語 | `11,721 / 648 / 0` | `2 / 5` |
| `gemini-4-neon` (単発全長) | 07:49 | **FAIL** | `119.16s` | — | — | — | `504 DEADLINE_EXCEEDED` | — |
| `gemini-4-hydrogen` (単発全長) | 07:49 | PASS | `82.16s` | `5.7x` | **`2,637`** | 4名+一同 / 発言TS | `15,213 / 1,463 / 13,755` | **`4 / 12`** |
| `gemini-4-neon` (先頭150s分割) | 02:30 | PASS | `25.94s` | `5.8x` | `562` | 司会/議長/複数 | `4,920 / 352 / 2,866` | — |
| `gemini-4-neon` (中盤150s分割) | 02:30 | PASS | `30.29s` | `5.0x` | `1,214` | 司会/佐藤連合長/複数 | `4,911 / 719 / 3,091` | — |

- **コスト試算（`gemini-transcribe-1` Paid Tier: 入力 \$1.25/1M・出力 \$7.50/1M、実測 25.0 audio tokens/sec）**:
  - `council_zenkyo`（7.81分）: 入力 `11,721`（\$0.0147）＋出力 `1,293`（\$0.0097）＝ **\$0.0244（約 \$0.19 / 音声1時間）**。思考トークンゼロのためコスト・レイテンシともに極めて予測可能。

---

## 3. 定性精度比較（一次実測ログからの決定的な差異）

| 対象箇所（一次正本・実音声） | `gemini-transcribe-1` (`VERBATIM`+辞書) | `gemini-4-neon` / `gemini-4-hydrogen` | 実務影響 |
| :--- | :--- | :--- | :--- |
| 「**広域連合議会**の前の大事な時間」 | 「**公立連合議会**」(`SMART`:「教育連合議会」) | 「**広域連合議会**」 | 組織名誤変換 |
| 「先日、**連合長さん**には…**職員の処分**」 | 「先ほど**弁護士さん**には…また**処分の等々**」 | 「先日、**連合長さん**には…**職員の処分**等々」 | **重大（役職・主体誤認）** |
| 「なんか**補足すること**ありませんか」 | 「何か**ぶつぶつ言うこと**ありませんか?」 | 「なんか**補足すること**ありませんか」 | **重大（意味破綻）** |
| 「**コシヒカリ**」「**郡市民**」「**口にする機会**」 | 「**星川**」「**分水嶺**」「**不審な機会**」 | 「**コシヒカリ**」「**郡市民**」「**口にする機会**」 | 地域語・一般語誤認 |
| 「**桐林クリーンセンター**の解体工事」「**11月2日**」 | 「**桐原市児童センター**の解体工事」「**10月2日**」 | 「**桐林クリーンセンター**の解体工事」「**11月2日**」 | **重大（施設名・日付誤認）** |
| 司会による「佐藤広域連合長」呼称と発言 | `SMART` では該当発言ブロック自体が大幅省略 | `話者2（佐藤広域連合長）` として Lv.1 確定＋逐語保持 | 逐語欠落・話者帰属 |

---

## 4. API実装上の実測発見事項（Pre-Mortem知見）

1. **セグメント時刻の取得先**: `part.audio_transcription.start_offset` / `end_offset` は実測で `null` となる。時刻アンカーを取るには必ず `word_timestamp=True` を指定し、各セグメントの `words[0].start_offset` / `words[-1].end_offset`（10ms粒度）を参照する必要がある。
2. **`resp.text` 非推奨**: レスポンスは非テキスト `audio_transcription` パート群として返るため、`candidates[0].content.parts[].audio_transcription` を直接走査する必要がある。
3. **モード非互換・省略リスク**: `mode=SMART` と `diarization=True` の併用は `400 INVALID_ARGUMENT` で拒否される。また `SMART` は最大47%の文字省略を行うため、逐語議事録では `mode=VERBATIM` 固定が必須。
4. **`custom_vocabulary` vs `adaptation_phrases`**: 同一25語に対し出力文字数・単語数・トークン数が完全一致（`825 chars / 772 words / 368 out tokens`）。単語単体（`要望書`, `松茸`）の出現救済には効果があるが、複合固有名詞や音響曖昧語（`桐林クリーンセンター`）の文脈補完力は `Gemini 4` に及ばない。
5. **Developer API 制約 ＆ チャンク長知見**:
   - `GenerateContentConfig(audio_timestamp=True)` は Gemini Enterprise Agent Platform 専用であり Developer API ではエラーになる。
   - `gemini-4-neon` への API 直接送信は 7分49秒（468s）単発で `119.16s -> 504 DEADLINE_EXCEEDED` を実測。一方 150秒（2.5分）分割では `25.9〜30.3s` で高精度安定動作した。

---

## 5. `audio-meeting-minutes` への適用結論

1. **既存スキル（`SKILL.md` / `pipeline-and-gdoc-spec.md`）の変更は不要**: 既に `pipeline-and-gdoc-spec.md` §1 に記載されている「`Gemini 4 Carbon / Neon` の実音声聴取を正本とし、`gemini-transcribe-1` は任意併用」という現行設計が、今回の実測データと完全に一致した。
2. **将来の長尺案件（30分超〜数時間）向け推奨ハイブリッド構成**:
   - **Phase 0.5（任意・高速アンカー）**: `prepare_audio.py` の 10分チャンク（`gemini-transcribe-1` の diarization 15分上限以内）に対し `gemini-transcribe-1`（`VERBATIM + diarization + word_timestamp + custom_vocabulary`）を約60倍速・\$0.19/h で実行し、**10ms精度タイムスタンプ・発話区間マップ・粗話者境界**を抽出する。
   - **Phase 1（正本逐語）**: `Gemini 4 Carbon / Neon` が実音声を直接聴取し（API自動化時は 3〜5分チャンク分割推奨）、Phase 0.5 の時刻アンカーを参照して高精度逐語＋Lv.1〜4 話者プロファイルを構築する。

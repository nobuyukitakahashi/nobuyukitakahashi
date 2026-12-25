# Suno Premier (v5 / v5.5 / Studio) 高品質音楽生成・メタタグ ＆ 日本語発音制御リファレンス

本ガイドは、Suno Premier（v5 / v5.5 / Suno Studio 2.1）で **①CM/映像用インストBGM** および **②日本語ボーカル曲（企業テーマソング・MV・サウンドロゴ）** の品質を商用放送レベルへ引き上げるための設計定石をまとめたものです。

---

## 1. 【最優先】CM・映像用インストBGM の高品質設計定石

### 1.1 ナレーション帯域（1kHz–4kHz）を空ける Style 設計
映像・CMのナレーションと喧嘩しないBGMを作るには、楽器編成と空間密度を明示します。
- **有効キーワード**: `open midrange for voiceover`, `clean midrange for narration`, `uncluttered midrange`, `polished studio mix`, `wide stereo space`
- **避けるべき密度過多**: リードギター・ブラス・高音シンセを同時多投すると人間の声帯域と衝突するため、主役楽器は 1〜2 種に絞る。

### 1.2 ボーカル混入の徹底ブロック
Custom Mode で **Instrumental トグル ON** に加え、`Exclude Styles` に以下を必ず指定します（Suno が「ハミング」や「コーラス声」を勝手に混ぜる事故を防ぎます）。
```text
vocals, singing, spoken word, choir, humming, voice, chants
```

### 1.3 15秒 / 30秒 / 60秒 の尺と終止制御
- Suno の標準生成は 2〜4 分になる傾向があるため、**①セクション構造で明確な山場（クライマックス）とクリーンな終止を設計**しつつ、**②`suno_studio.py ingest --master --target-duration 30.0 --fade-out 1.8`** で映像尺ジャストへ音楽的整形（または Suno Studio の Crop / Extend）を行います。
- インスト曲でも Custom Mode の Lyrics 欄に構造メタタグだけを入れる（`Instrumental` OFF にせず、または必要に応じ構造タグ＋`[Instrumental]` 指示）ことで展開を制御できます。

---

## 2. 【第2優先】日本語ボーカル曲（MV・主題歌）の品質最適化

### 2.1 二重歌詞管理（表示用正式歌詞 vs Suno投入用発音歌詞）
Suno v5 / v5.5 は日本語発音が劇的に向上したものの、**同音異義語・難読漢字・当て字・助詞「は/へ」** の誤読が依然として発生します。そのため `song_spec.json` では必ず2系統を保持します。
- `lyrics_display`: MVテロップ・歌詞カード・字幕（`.srt` / `.txt`）用の正式な漢字表記
- `lyrics_phonetic_suno`: Suno 投入専用の発音最適化テキスト

#### 誤読回避ルール（チェックリスト）
| よくある誤読パターン | 対策（`lyrics_phonetic_suno` の書き方） |
| :--- | :--- |
| 難読漢字・二通り読める漢字（例：`明日` あす/あした、`空` そら/から、`風` かぜ/ふう、`今日` きょう） | **ひらがなで開く**（例：`あした`、`そら`、`かぜ`、`きょう`） |
| 固有名詞・造語・当て字（例：`未来（あした）`、`星屑`） | そのまま読ませたい**ひらがな**にする（例：`ほしくず`） |
| 助詞の「は（wa）」「へ（e）」が不自然に ha / he と読まれる場合 | 前後に半角スペースまたは読点を入れるか、必要に応じて `わ` / `え` へ微調整 |
| 英語フレーズが日本語訛りまたはリズム崩壊する | 自然に歌わせたい英語は簡潔な英単語のまま、J-POPリズムに溶け込ませる語はカタカナ表記も検討 |

### 2.2 モーラ（音節）バランス ＆ 息継ぎ（ブレス）制御
- **1行の目安**:
  - テンポ 100–130 BPM の標準J-POP：**1行 8〜18 モーラ**（最大でも 22 モーラ以内）
  - 1行が長すぎると Suno が早口で詰め込み、歌唱の情感と発音明瞭度が急落します。
  - フレーズの切れ目で改行し、セクション間には必ず空行を1行挟みます。

### 2.3 Suno v5 / v5.5 で効きが良いセクション＆演出メタタグ
```text
[Intro - Crystalline Piano & Strings, 4 bars]
[Verse 1 - Intimate Clear Female Vocal, Soft Piano]
[Pre-Chorus - Rising Drums & Emotional Strings Build]
[Chorus - Anthemic Soaring Vocal, Full Band]
[Instrumental Interlude - Melodic Guitar Solo]
[Bridge - Quiet Piano Breakdown, Whispered Vocal]
[Final Chorus - Explosive Climax, Layered Harmonies]
[Outro - Piano Motif Echo, Clean Natural End]
```
- **カッコ内の補助表現**: `(ah...)` や `(yeah)` などの丸括弧はバッキングボーカル／ハモリとして歌われやすくなります。
- **曲末のブツ切れ防止**: 末尾に `[Outro - Clean Natural End]` または `[Fade Out]` と `[End]` を明示します。

---

## 3. Personas（Voices）・Suno Studio 12-Stems・MIDI の運用定石
- **声質・音楽DNAの固定**: シリーズ案件・ブランドCM制作では、初回に採用したボーカル曲から **Persona / Voice**（MCP `voices-start` または Web UI）を保存し、`song_spec.json` の `persona_name` に記録して全バリエーションで再利用します。
- **Premier プランの2系統エクスポート使い分け**:
  1. **通常ライブラリ生成（月60DL枠）**: まず 2〜4 パターン生成し、Suno Web ライブラリ上でストリーミング試聴して比較（DL枠消費ゼロ）。承認テイクのみ WAV DL、またはそのまま **`Open in Studio`** へ送ります。
  2. **Suno Studio エクスポート（標準月間DLキャップ対象外）**: Studio 内で **12パート Stem 分離**・**MIDI 変換**・**Video Track 尺合わせ**・**Vocal Tune** を行い、Full Mix WAV + 12 Stems ZIP + `.mid` を書き出して `suno_studio.py ingest --master --master-stems --audit` へ投入します。

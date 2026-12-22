# Lyria 4 ソングプランニング・日本語歌詞・ステム編集 ＆ Suno 使い分けガイド

## 1. Lyria 4 の設計思想（一発ガチャから「構造ベースの共同制作」へ）
Lyria 4 は音声レンダリング前に **ソングプラン（BPM・キー・楽器編成・タイムスタンプ付きセクション構成・歌詞）** を構築する。この特性を活かすため、プロンプトには以下を明示する。

1. **尺の設計（45秒〜5分制約への対応）**:
   - Lyria 4 の生成尺は **45秒〜300秒（5分）** が基準。
   - **15秒 / 30秒 CM 向け**: 45秒で生成しつつ、ソングプラン上で「`0:00-0:15`（または `0:00-0:30`）で明確な着地コード（Resolution）を入れ、残りは穏やかな余韻パッドにする」よう指定し、`flow_music.py ingest --master --target-duration 30` で精密トリム＋フェードアウトする。
2. **インスト BGM のボーカル混入防止**:
   - `strictly instrumental, no vocals, no singing, no humming, no choir` をスタイルと制約の双方に明記する。
   - ナレーション併用時は `open midrange for voiceover, uncluttered 1kHz-4kHz range` を添える。
3. **日本語ボーカルの精度向上 ＆ 2026-12 実聴実証に基づく制限**:
   - 全ひらがな単語分かち書きはピッチ平坦化・機械的発音を招くため、自然な漢字かな交じり（難読固有名詞のみかな併記）で 1行 **12〜20モーラ** 以内のフレーズ単位に区切る。
   - **【重要実証（2026-12-16 オーナー実聴確定）】**: 現時点の `lyria-4`（Flow Music Web / Gemini API 双方、プロンプト最適化・Sunoインスト参照併用時を含む）は、**楽曲の音楽的完成度および日本語歌詞の正確性（誤読・発音崩れ）のいずれにおいても Suno Pro に遠く及ばない**。日本語歌詞付きボーカル曲の本番制作は **`/suno-music` を第一選択** とし、今後の Lyria 新モデル／日本語歌唱改善アップデート時に再評価する。

## 2. マルチターン部分編集・ステム操作の指示テンプレート
- **単一ステム差し替え**:
  - `"Keep the vocals, melody, tempo, and chord progression completely unchanged. Replace only the drums with a tighter, punchier live studio kit."`
- **セクション別アレンジ変更**:
  - `"Keep 0:00-0:50 identical. In the Chorus (0:50-1:20), lift the energy with soaring orchestral strings and warm electric guitar chords."`
- **ジャンルカバー（メロディ・声質維持）**:
  - `"Preserve the vocal performance and main melody, but re-arrange the backing instruments into nocturnal 1980s Tokyo city pop with Rhodes electric piano and slap bass."`
- **日本語歌詞のピンポイント書き換え**:
  - `"Keep the exact melody, vocal timbre, and instrumental arrangement. Replace only the second line of Chorus 1 with: 「ひかりの なかへ いま かけだそう」."`
- **長尺（最大5分）の事前セクション・アウトライン明示**:
  - `"Duration: 4:30. Song Outline: [0:00-0:35 Intro: sparse felt piano & vinyl texture, 92 BPM, D minor] -> [0:35-1:30 Section A: warm upright bass & brushed snare enter] -> [1:30-2:45 Section B: subtle strings swell, keep 1kHz-4kHz open] -> [2:45-3:50 Climax: full chamber ensemble] -> [3:50-4:30 Outro: clean harmonic resolution & tail]."`
- **メロディ・アレンジ維持の多言語歌詞翻訳（英語・多言語ローカライズ試作用）**:
  - `"Keep the exact vocal melody, phrasing, tempo, and full instrumental arrangement unchanged. Translate and sing the lyrics naturally in English matching the original syllable rhythm."`（※日本語本番ボーカル曲は引き続き **`/suno-music` 最優先** を厳守）
- **インスト参照音源からの編曲（API / Flow Music `Audio`）**:
  - 必ず **インストのみの WAV/MP3（3秒〜5分）** を渡す（ボーカル入り参照は API 非対応）。

## 3. `/flow-music`（Lyria 4）と `/suno-music`（Suno）の使い分け基準

| 案件タイプ | 推奨スキル | 理由 |
| :--- | :--- | :--- |
| **日本語歌詞付きボーカル曲全般（CMソング・主題歌・J-POP・アニソン）** | **`/suno-music`（最優先）** | 2026-12実聴比較で楽曲完成度・日本語歌詞の正確性ともに `lyria-4` を圧倒 |
| **複数曲で同一歌手ボイスを継続固定したいシリーズ案件** | **`/suno-music`** | Persona 機能による曲横断のボイス固定が容易 |
| **CM・企業VPの純インストBGM / ナレーション帯域制御素材** | **`/flow-music`** | 48kHz無圧縮WAV、ナレーション帯域制御、Member特典枠（追加課金ゼロ）＋ステム部分編集 |
| **AGY からのインストBGM自動生成・バッチ・新Lyria世代の技術検証** | **`/flow-music` (Engine B API)** | `google-genai` 公式 `v1beta/lyria-*` API 直結（`$0.10/req`・新世代更新時の比較検証用） |

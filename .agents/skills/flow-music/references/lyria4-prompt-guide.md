# Lyria 4 ソングプランニング・日本語歌詞・ステム編集 ＆ Suno 使い分けガイド

## 1. Lyria 4 の設計思想（一発ガチャから「構造ベースの共同制作」へ）
Lyria 4 は音声レンダリング前に **ソングプラン（BPM・キー・楽器編成・タイムスタンプ付きセクション構成・歌詞）** を構築する。この特性を活かすため、プロンプトには以下を明示する。

1. **尺の設計（45秒〜5分制約への対応）**:
   - Lyria 4 の生成尺は **45秒〜300秒（5分）** が基準。
   - **15秒 / 30秒 CM 向け**: 45秒で生成しつつ、ソングプラン上で「`0:00-0:15`（または `0:00-0:30`）で明確な着地コード（Resolution）を入れ、残りは穏やかな余韻パッドにする」よう指定し、`flow_music.py ingest --master --target-duration 30` で精密トリム＋フェードアウトする。
2. **インスト BGM のボーカル混入防止**:
   - `strictly instrumental, no vocals, no singing, no humming, no choir` をスタイルと制約の双方に明記する。
   - ナレーション併用時は `open midrange for voiceover, uncluttered 1kHz-4kHz range` を添える。
3. **日本語ボーカルの精度向上**:
   - 漢字の誤読や譜割り崩れを防ぐため、表示用歌詞（`lyrics_display`）とは別に、必要箇所をひらがな・スペース区切りにした歌唱ガイド（`lyrics_vocal_guide`）を `song_spec.json` に保持する。
   - 1行あたり目安 **12〜20モーラ** 以内に収めるとリズムと子音発音が安定する。
   - 発音や抑揚が気になるフレーズだけが出た場合、曲全体を作り直さず **部分リテイク（Flow Music チャット指示 / API `edit --previous-interaction-id`）** で該当セクションのみ修正する。

## 2. マルチターン部分編集・ステム操作の指示テンプレート
- **単一ステム差し替え**:
  - `"Keep the vocals, melody, tempo, and chord progression completely unchanged. Replace only the drums with a tighter, punchier live studio kit."`
- **セクション別アレンジ変更**:
  - `"Keep 0:00-0:50 identical. In the Chorus (0:50-1:20), lift the energy with soaring orchestral strings and warm electric guitar chords."`
- **ジャンルカバー（メロディ・声質維持）**:
  - `"Preserve the vocal performance and main melody, but re-arrange the backing instruments into nocturnal 1980s Tokyo city pop with Rhodes electric piano and slap bass."`
- **日本語歌詞のピンポイント書き換え**:
  - `"Keep the exact melody, vocal timbre, and instrumental arrangement. Replace only the second line of Chorus 1 with: 「ひかりの なかへ いま かけだそう」."`
- **インスト参照音源からの編曲（API / Flow Music `Audio`）**:
  - 必ず **インストのみの WAV/MP3（3秒〜5分）** を渡す（ボーカル入り参照は API 非対応）。

## 3. `/flow-music`（Lyria 4）と `/suno-music`（Suno）の使い分け基準

| 案件タイプ | 推奨スキル | 理由 |
| :--- | :--- | :--- |
| **CM・企業VPのインストBGM / 48kHz高品質素材** | **`/flow-music`** | 48kHz無圧縮WAV、ナレーション帯域制御、Member特典枠（追加課金ゼロ）＋部分修正が強力 |
| **クライアント修正が多い案件（「ドラムだけ変えて」「サビの歌詞だけ直して」）** | **`/flow-music`** | ソングプラン＋ステム/セクション単位の部分編集で曲全体を壊さず修正可能 |
| **AGY からの完全自動生成・バッチ量産・CI連携** | **`/flow-music` (Engine B API)** | `google-genai` 公式 `v1beta/lyria-4` API 直結（`$0.10/req`） |
| **MV / リップシンク動画まで一体試作** | **`/flow-music` (Engine A Flow Music)** | Flow Music 内の MV 生成・Google Flow（Veo）連携と親和性が高い |
| **J-POP / アニソン等のメロディ出し・強烈な日本語歌唱フック** | **`/suno-music`**（併用可） | 一発生成のキャッチーさ・日本語歌唱のこなれ感に強み |
| **複数曲で同一歌手ボイスを継続固定したいシリーズ案件** | **`/suno-music`** | Persona 機能による曲横断のボイス固定が容易 |

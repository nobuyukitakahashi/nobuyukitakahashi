# 飯田まちづくり電力『飯田まちづくり電力のうた』× Suno Premier / Suno Studio 最大活用プレイブック

本フォルダは、Suno ライブラリ上の既存楽曲 **『飯田まちづくり電力のうた』** を **Suno Premier（月10,000クレジット・Suno Studio 2.1 フル開放）** の3層ハイブリッド制御（公式MCP ＋ ブラウザ Studio DAW ＋ ローカルFFmpeg/DaVinci連携）で最大限に活用するための実行パッケージです。

> **正本保護**: 納品済みの `04_Delivery_Dept/outputs/davinci/` 配下の完パケ映像・音楽原本（フル尺1分56秒歌入り／カラオケ・Mio版30秒CM）は一切変更せず、本ドラフト領域で12パートStem・MIDI・新アレンジを展開します。

---

## 1. Suno Premier で解放された『飯田まちづくり電力のうた』5大活用メニュー

| # | 活用メニュー | 使う制御層 | 具体的な効果（従来2トラック版との違い） |
| :---: | :--- | :---: | :--- |
| **1** | **12パート Multi-Stem 分離による「中域抜きCMミックス」** | **MCP** (`audio-stems-create`) または **Studio** (`Extract All Stems`) ➔ **Local** (`--master-stems`) | 従来はカラオケ全体を一律ダッキングしていたのに対し、ナレーション区間（`0.35〜24.0s`）だけ **1–4kHz 主旋律パート（高域Piano/Guitarリード・Vocal）のみを下げ、Bass・軽快なPercussion・Stringsの温かみをリッチに残し**、`24.7s` の `♪飯田まちづくり電力` でフル編成＋歌声を自然復帰できる。 |
| **2** | **Audio-to-MIDI 抽出 × サウンドロゴ変奏（MIDI-as-Prompt）** | **MCP** (`audio-midi`) ＋ **Studio** (`MIDI-as-Prompt`) | `♪飯田まちづくり電力` の正確な音階とコード進行を `.mid` として資産化。**メロディ音階を1音も変えずに**「オルゴール版（電話保留音・Web背景）」「吹奏楽応援版（地域スポーツ協賛CM）」「ピアノ弦楽版（会社案内VP）」を量産可能。 |
| **3** | **Studio 2.1 Video Track での 30秒 / 15秒 映像同期スコア** | **Browser** (`suno.com/studio` Video Track) | 水彩画版 / 紙粘土版 30秒CM（6カット：`0 / 5 / 11 / 16 / 21 / 24.7 / 30s`）や 15秒シンプルプランCMを Studio の **Video Track** に載せ、カット切替と音楽の展開・終止コードをフレーム単位で同期し、**DL枠消費なしで Studio から無制限WAV書き出し**できる。 |
| **4** | **公式ボーカル Persona 固定 ＆ Vocal Tune 微調整** | **MCP** (`voices-start`) ＋ **Studio** (`Vocal Tune`) | 原曲の女性ボーカルを `iiden_official_vocal` Persona として登録。今後の「卒FIT買取」「法人向けプラン」「季節キャンペーン」でも**全く同じ歌声**で新歌詞を歌唱でき、固有名詞の日本語アクセントも Studio の Vocal Tune で自然補正できる。 |
| **5** | **商用権利プロビナンス確認（`06_Legal_Dept` 安全確認）** | **MCP** (`library-search`) / **Browser** (`suno.com/me`) | 2026-12-09 時点（Pro契約中）に生成されたクリップであれば商用権クリア。万一 Suno 上で選んだ別テイクが Free 期間中の試作曲だった場合は、現役 Premier セッション内で `audio-covers-create` / Reuse Style & Lyrics を1回通すだけで100%クリーンな Premier 商用権利マスターへ昇格できる。 |

---

## 2. 実行手順（ハイブリッド制御コマンド）

### Step A：Suno MCP を有効化してライブラリ検索・12パートStem・MIDI を一発抽出する場合
1. 12時間自動OFF抑止リースを有効化：
   ```powershell
   python "G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\suno-music\scripts\suno_studio.py" mcp-lease hold --hours 12
   ```
2. Antigravity UI で `[suno-mcp-plugin](customization://suno-mcp-plugin)` を ON に切替（初回のみブラウザで Suno OAuth 承認）。
3. チャットで以下のように指示するだけで MCP ツールが直結実行します：
   - 「Suno MCP で『飯田まちづくり電力』を検索してクリップIDと残りクレジットを確認し、12パートStem分離とMIDI抽出を実行して」

### Step B：Suno Studio (`https://suno.com/studio`) をブラウザ協調で開いて映像同期・マルチトラック書き出しする場合
1. 本フォルダに生成済みの [`suno_agent_brief.md`](suno_agent_brief.md) を使い、親 `00_COO` から内蔵 `browser` サブエージェントへ Studio 展開を指示（未ログインや CAPTCHA が出た場合は可視ブラウザ上で手動ログイン後に続行）。
2. Studio から書き出した Full Mix WAV ＋ 12-Stems ZIP ＋ MIDI を以下の1コマンドで回収・48kHz/24bit（`-16.5 LUFS` ＆ ユニティゲインStem）規格化・視覚QA・DaVinciマニフェスト化：
   ```powershell
   $SUNO = "G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\suno-music\scripts\suno_studio.py"
   $SPEC = "G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_suno_premier_studio\song_spec.json"
   python $SUNO ingest $SPEC --project 20261225_iiden_suno_premier_studio --genre davinci --from-downloads --master --master-stems --audit
   python $SUNO export-nle $SPEC --project 20261225_iiden_suno_premier_studio --genre davinci --target davinci
   ```

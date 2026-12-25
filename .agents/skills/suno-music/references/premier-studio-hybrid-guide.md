# Suno Premier × Suno Studio 2.1 × 公式MCP ハイブリッド制御マスターガイド

本ガイドは、**Suno Premier 契約**（10,000 credits/月・Suno Studio フル開放・12パートStem・MIDI抽出）における機能・コントロールの全体像と、**①MCP制御・②ブラウザ制御（Suno Studio）・③ローカルFFmpeg/NLE制御**のハイブリッド運用設計を定義します。

---

## 1. Suno Premier 契約で解放された主要機能とクォータ構造

| 項目 | Suno Pro（旧前提） | **Suno Premier（現行契約）** | 運用上の重要ポイント |
| :--- | :--- | :--- | :--- |
| **月間クレジット** | 2,500 credits / 月 | **10,000 credits / 月** | 複数アレンジ比較・12パートStem分離・Studio部分再生成を余裕を持って実行可能 |
| **通常ライブラリDL枠** | 20曲 / 月 | **60曲 / 月**（翌月繰越なし） | `suno.com/me` からの単曲DLは2段階セレクション（試聴承認後DL）を維持 |
| **Suno Studio (`suno.com/studio`)** | 利用不可 | **フル機能開放（Studio 2.1）** | Webブラウザ上の生成AI統合マルチトラックDAW（Chrome推奨） |
| **Studio エクスポート枠** | — | **標準月間DLキャップ対象外（無制限）** | Studio内からの Full Mix WAV / 各Stem / MIDI 書き出しは月60枠を消費しない |
| **Stem 分離精度** | 2パート（Vocal / Inst）中心 | **最大12パート Multi-Stem 分離** | Lead Vocal, Backing Vocal, Drums, Percussion, Bass, Guitar, Keys, Strings, Brass, Synth, FX, Other |
| **MIDI 連携** | 限定的 | **Audio-to-MIDI 変換 ＆ MIDI-as-Prompt** | 既存曲のメロディ・コードを `.mid` 化し、同一モチーフのまま別楽器アレンジを生成可能 |
| **映像同期（Studio 2.1）** | なし | **Video Track 搭載** | CMラフ映像（MP4）を Studio タイムラインに載せ、カット割りに音楽の展開・ジングルを同期可能 |

---

## 2. 3層ハイブリッド制御マトリクス（何をどこで制御するか）

Suno 公式 MCP（`https://api.suno.com/mcp`）は約63ツールを備える強力なAPI層ですが、**Suno Studio のマルチトラックDAWタイムライン操作はブラウザUI専用**です。逆に Suno の書き出し音源は `44.1kHz` や未校正LUFSであることが多いため、放送・CM納品規格化はローカル `suno_studio.py` が担います。

| 制御レイヤー | 制御対象・得意領域 | 主要ツール / コマンド | 使わない場面（境界） |
| :--- | :--- | :--- | :--- |
| **Layer 1: 公式 MCP 制御**<br>(`suno-mcp-plugin`<br>`https://api.suno.com/mcp` OAuth 2.1) | • Suno上の既存楽曲の高速検索・ID特定<br>• 残りクレジット・利用状況照会<br>• 新規生成（Simple / Custom）<br>• 既存曲の別ジャンル Cover / Extend / Mashup<br>• **12パート Stem 分離ジョブ実行**<br>• **Audio-to-MIDI 変換ジョブ実行**<br>• Vocal Persona 一覧・保存・適用<br>• プレイリスト整理 | • `library-search`, `library-list`, `library-liked`<br>• `account-usage`<br>• `audio-create`<br>• `audio-covers-create`, `audio-extensions-create`, `audio-mashups-create`, `audio-full-song`<br>• `audio-stems-create` (2 / 12 stems)<br>• `audio-midi`<br>• `voices-list`, `voices-start`<br>• `sounds-create`, `speech-create` | Studioタイムライン上の小節カット、オートメーション描画、Video Track映像当て、Vocal Tune微調整（これらは Layer 2 へ） |
| **Layer 2: ブラウザ制御**<br>(AGY内蔵 `browser` × `https://suno.com/studio`) | • 既存曲の **`Open in Studio`** 展開 / ローカルWAV取込<br>• **Studio 2.1 Video Track** へのCM映像配置とカット同期<br>• 12トラック個別ミュート・音量/パン包絡線（ナレーション帯域 1–4kHz 整理）<br>• 小節範囲指定の部分再生成（Inpaint / Replace Section）<br>• **Vocal Tune**（日本語イントネーション・ピッチ補正）<br>• **MIDI-as-Prompt** ＆ AI Chat Collaborator / カスタムエフェクト<br>• **枠消費なしの Studio Mix / Stems / MIDI 一括書き出し** | • `suno_studio.py prep --mode studio`<br>• 親 `00_COO` から `invoke_subagent(TypeName="browser")` で `suno_agent_brief.md` を実行 | ログイン・Cloudflare Turnstile / CAPTCHA 突破（検知時は即停止しユーザーの可視ブラウザ操作へ引き継ぐ） |
| **Layer 3: ローカル整音＆QA**<br>(`suno_studio.py` + FFmpeg + NLE Bridge) | • 日本語二重歌詞・モーラ数・商用権利プロビナンス事前検証<br>• Downloads 差分からの WAV / 12-Stems ZIP / `.mid` 安全回収<br>• **2パス線形 EBU R128 マスタリング（`48kHz / 24bit PCM`）**<br>• **12パート Stem のユニティゲイン（0dB）`48kHz / 24bit` 変換**<br>• 波形＋スペクトログラム＋LUFS 視覚QAボード生成<br>• DaVinci / Premiere / AE / `/gemini-video` マニフェスト出力 | • `suno_studio.py validate`<br>• `suno_studio.py ingest --from-downloads --master --master-stems --audit`<br>• `suno_studio.py export-nle --target davinci` | ※Stem 個別には `loudnorm` を掛けない（合算時のミックスバランス崩壊を防ぐため、`--master-stems` はユニティゲインのまま 48kHz/24bit 化する設計） |

---

## 3. MCP オンデマンド有効化と 12時間自動同期保護（`mcp-lease`）

`suno-mcp-plugin` は約63ツールを持つため、非音楽案件でのトークン浪費（Zero-Net-Bloat）を防ぐ目的で既定 `disabled` に設定されています。音楽制作セッション開始時は以下の2ステップで有効化します：

1. **12時間 JIT リース保持**（`SessionStart` 自動同期による途中OFFを防止）：
   ```powershell
   python .agents/skills/suno-music/scripts/suno_studio.py mcp-lease hold --hours 12
   ```
2. **UI ライブ切替（再起動不要）**：
   - Antigravity のプラグイン画面 `[suno-mcp-plugin](customization://suno-mcp-plugin)` を開いて ON に切り替え、初回のみブラウザで Suno OAuth サインインを完了します。
3. **セッション終了時**：
   ```powershell
   python .agents/skills/suno-music/scripts/suno_studio.py mcp-lease release
   ```
   （12時間経過後も Fail-Closed で自動的に `core` プロファイルへ復帰します。）

---

## 4. 既存ブランド楽曲（例：『飯田まちづくり電力のうた』）を Studio で最大活用する5大レシピ

1. **ナレーション邪魔ゼロの「中域抜きCMミックス」（12パートStem活用）**:
   - 従来の2ステム（カラオケ一括ダッキング `-10dB`）では低域の温かみやリズムまで痩せてしまいます。
   - MCP `audio-stems-create` または Studio `Extract All Stems` で12パートに分離し、ナレーション区間（例：`0.0〜24.0s`）では **主旋律（Lead Vocal / 高域Piano・Guitarリード）のみをミュートまたは `-12dB`** にし、**Bass・ソフトPercussion・Stringsパッドは豊かな音量で残す** ことで、プロ放送局品質のCMミックスになります。
2. **サウンドロゴの完璧な引き継ぎ（`24.7s〜` 歌入りジングル接続）**:
   - `Lead Vocals` トラックを `24.7s`（`♪飯田まちづくり電力`）からフェードインさせ、同時に全楽器トラックを復帰させることで、ナレーション終わりと社名サウンドロゴがミリ秒単位で噛み合います。
3. **MIDI抽出 × MIDI-as-Prompt による季節・用途別アレンジ量産**:
   - MCP `audio-midi` または Studio `Convert to MIDI` で社名ジングルの正確な音階（`.mid`）を抽出。
   - その MIDI を Studio のプロンプトにして「オルゴール版（Web/保留音）」「ブラス応援版（スポーツ協賛CM）」「ピアノ弦楽版（企業VP）」を**メロディ音階100%同一**のまま生成できます。
4. **Studio 2.1 Video Track での 15秒 / 30秒 映像尺ジャスト作曲**:
   - 完パケ前の映像MP4を Studio の Video Track にドロップし、カット切替点（`5s / 11s / 16s / 21s / 24.7s`）に展開を合わせ、30.0秒ジャストで音楽的に終止するエンディングを Studio 内で生成・書き出しします。
5. **公式ボーカル Persona 固定 ＆ 商用権利プロビナンス確認**:
   - 原曲のボーカルを Persona 保存（`voices-start`）し、今後の新プランCMでも同一歌声を維持。
   - **法務チェック**: Suno 上の原曲が Pro/Premier 契約中に生成されたものであればそのまま商用利用可能。万一 Free プラン時代に試作したトラックだった場合は、現役 Premier セッション内で `audio-covers-create` / Remake を1回通して新規クリップIDを発行することで、クリーンな商用利用権を確定させます。

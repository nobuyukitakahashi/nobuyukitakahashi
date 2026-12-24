---
name: elevenlabs
description: ElevenLabs公式リモートMCP（OAuth）およびゼロ依存REST API v1 Python CLI（TTS/STT/SFX/SRT字幕生成）による音声合成・文字起こしスキル（/elevenlabs）。
---

# 🎙️ ElevenLabs 音声合成・文字起こしスキル (`/elevenlabs`)

**ElevenLabs 公式ホスティング型リモート MCP（`https://api.elevenlabs.io/v1/mcp` / OAuth認証）** と、**ゼロ依存 Python CLI（`elevenlabs_cli.py` / REST API v1）** を併用する音声制作・文字起こしスキル。

## 1. 2系統の使い分け
| 系統 | 用途 | 認証方式 | 入口 |
| :--- | :--- | :--- | :--- |
| **リモート MCP** | 対話的なボイス確認・試作・Conversational AI 操作 | OAuth（Antigravity UI / `/mcp`） | `mcp_config.json`（`elevenlabs`） |
| **Python CLI** | ナレーション一括生成・SRT字幕付きSTT・効果音生成・パイプライン自動組込 | `ELEVENLABS_API_KEY` | `.agents/skills/elevenlabs/scripts/elevenlabs_cli.py` |

※ 旧ローカル `uvx elevenlabs-mcp` は公式非推奨・アーカイブ済みのため使用しない。

## 2. リモート MCP 初回認証手順
`sync_pc_env.ps1` / `sync_mac_env.sh` により `mcp_config.json` へ自動登録済み：
```json
"elevenlabs": {
  "url": "https://api.elevenlabs.io/v1/mcp"
}
```
1. Antigravity をリロードする。
2. **Antigravity App**: 左サイドバー **Plugins > Installed > MCP Servers**（Software Engineering レイアウト）から `elevenlabs` 横の **Authenticate** をクリックし、ブラウザで OAuth 承認する。
3. **Antigravity CLI**: `/mcp` から `elevenlabs` を選択して OAuth 認証する。

## 3. Python CLI セットアップ（APIキー設定）
CLI は以下の優先順位で API キーを自動解決する（Git管理下へ直書き禁止）：
1. 環境変数 `ELEVENLABS_API_KEY`
2. プロジェクト `.env` 内の `ELEVENLABS_API_KEY=...`
3. `~/.gemini/secrets/elevenlabs.key`（キー文字列を1行記載）

## 4. 主要コマンド例
CLI パス: `python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py`

### 環境・MCP疎通・API診断
```bash
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py doctor
```

### ボイス・モデル一覧
```bash
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py voices --search japanese
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py models
```

### Text-to-Speech（TTS / ナレーション生成）
```bash
# 課金前の事前確認（--dry-run）
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py tts --voice "Rachel" --text "こんにちは。テスト音声です。" --out out.mp3 --dry-run

# 本番生成（既定モデル: eleven_multilingual_v2 / 感情表現は --model eleven_v3）
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py tts --voice "Rachel" --text-file script.txt --model eleven_multilingual_v2 --language-code ja --out 02_Creative_Dept/davinci/drafts/sample/narration.mp3
```

### Speech-to-Text（STT / 文字起こし・話者分離・SRT字幕自動生成）
```bash
# 話者分離付きで SRT 字幕を直接書き出し（既定モデル: scribe_v2）
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py stt --file recording.mp4 --language-code ja --diarize --out transcript.srt

# 拡張子に応じて .json / .txt / .srt を自動切替
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py stt --file recording.wav --diarize --out transcript.txt
```

### Sound Effects（効果音生成）
```bash
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py sfx --prompt "Crisp wooden door chime in a quiet cafe" --duration 3.0 --out chime.mp3
```

## 5. ガバナンス ＆ 安全ルール
- **課金前確認**: 長文 TTS やバッチ処理前には必ず `--dry-run` で文字数と送信先を確認する。
- **秘密情報保護**: API キーはコマンド引数やチャット出力・Gitコミットに含めない（エラー出力時は CLI が自動 `[REDACTED]` マスク）。
- **単一正本納品**: 制作成果物は `02_Creative_Dept/<genre>/drafts/<案件>/` で生成・検証し、`qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件>/` へ格納する。

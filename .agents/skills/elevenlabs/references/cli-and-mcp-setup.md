# ElevenLabs Python CLI ＆ オンデマンド Remote MCP セットアップ・コマンド集

[`elevenlabs/SKILL.md`](../SKILL.md) から分離した詳細コマンドおよびリモート OAuth MCP 展開手順です。

## 1. Python CLI セットアップ（APIキー解決優先順）
CLI（`.agents/skills/elevenlabs/scripts/elevenlabs_cli.py`）は以下の優先順位で API キーを自動解決します（Git管理下への直書き禁止）：
1. 環境変数 `ELEVENLABS_API_KEY`
2. プロジェクト `.env` 内の `ELEVENLABS_API_KEY=...`
3. `~/.gemini/secrets/elevenlabs.key`（キー文字列を1行記載）

## 2. Python CLI 主要コマンド例

```bash
# 1. 環境・API診断 ＆ ボイス・モデル検索
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py doctor
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py voices --search japanese
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py models

# 2. Text-to-Speech（TTS / ナレーション生成）— 課金前確認は --dry-run
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py tts --voice "Mio" --text "こんにちは。テスト音声です。" --out out.mp3 --dry-run
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py tts --voice "Mio" --text-file script.txt --model eleven_multilingual_v2 --language-code ja --out 02_Creative_Dept/davinci/drafts/sample/narration.mp3

# 3. Speech-to-Text（STT / 話者分離・SRT字幕自動生成、既定 scribe_v2）
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py stt --file recording.mp4 --language-code ja --diarize --out transcript.srt
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py stt --file recording.wav --diarize --out transcript.txt

# 4. Sound Effects（効果音生成）
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py sfx --prompt "Crisp wooden door chime in a quiet cafe" --duration 3.0 --out chime.mp3
```

## 3. リモート OAuth MCP のオンデマンド展開手順（Conversational AI / Flows 操作時）
公式リモート MCP（`https://api.elevenlabs.io/v1/mcp`）は約235個の Lazy ツール定義を `<mcp_servers>` に露出するため、通常時の `-McpProfile core` では非展開（0 idle tokens）としています。対話型エージェントや Flows 編集が必要な案件のみ以下で展開します：
1. **展開**: `powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/pc-env-sync/scripts/sync_pc_env.ps1 -McpProfile full`（Mac: `bash .agents/skills/pc-env-sync/scripts/sync_mac_env.sh --mcp-profile full`）を実行して Antigravity をリロード。
2. **初回 OAuth 認証**: **Plugins > Installed > MCP Servers**（または CLI `/mcp`）から `elevenlabs` を選択し **Authenticate** でブラウザ承認。
3. **通常復帰**: 作業完了後は引数なしの `sync_pc_env.ps1` / `sync_mac_env.sh`（既定 `core`）を実行してコンテキスト予算を回収する。

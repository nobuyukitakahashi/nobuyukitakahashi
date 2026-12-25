---
name: elevenlabs
description: ElevenLabs REST API v1 Python CLI（TTS/STT/SFX/SRT字幕）とオンデマンドMCPによる音声合成スキル（/elevenlabs）。
---

# ElevenLabs 音声合成・文字起こしスキル (`/elevenlabs`)

日常のナレーション生成（TTS）・文字起こし/SRT字幕（STT）・効果音（SFX）は **ゼロ依存・0待機トークンの Python CLI（`elevenlabs_cli.py`）** を標準使用し、Conversational AI / Creative Flows 操作時のみ公式リモート MCP（OAuth）をオンデマンド展開する。詳細コマンドと認証手順は [`references/cli-and-mcp-setup.md`](references/cli-and-mcp-setup.md) を参照。

## 1. 2系統の使い分け
| 系統 | 用途 | 常駐コスト | 入口 |
| :--- | :--- | :---: | :--- |
| **Python CLI（標準）** | ナレーションTTS・話者分離STT/SRT字幕・SFX生成・自動化パイプライン | **0 tokens** | `python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py` |
| **リモート MCP（JIT）** | Conversational AI エージェント管理・Creative Flows 対話操作 | 案件時のみ | `sync_pc_env -McpProfile full` ➔ `elevenlabs` OAuth |

※ 旧ローカル `uvx elevenlabs-mcp` は公式アーカイブ済みのため使用しない。

## 2. クイック実行（Python CLI）
```bash
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py doctor
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py tts --voice "Mio" --text "..." --out draft.mp3 --dry-run
python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py stt --file input.mp4 --language-code ja --diarize --out sub.srt
```

## 3. ガバナンス ＆ 安全ルール
- **課金前確認**: 長文 TTS やバッチ処理前には必ず `--dry-run` で文字数と出力先を確認する。
- **秘密情報保護**: `ELEVENLABS_API_KEY`（環境変数 / `.env` / `~/.gemini/secrets/elevenlabs.key`）はコマンド引数・チャット出力・Gitコミットに含めない（エラー時は CLI が自動 `[REDACTED]` マスク）。
- **単一正本納品**: `02_Creative_Dept/<genre>/drafts/<案件>/` で生成・検証し、`qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件>/` へ格納する。

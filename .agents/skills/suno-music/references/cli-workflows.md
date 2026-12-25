# Suno Premier / Studio CLI ワークフロー例 ＆ クロスプラットフォーム実行コマンド集

[`SKILL.md`](../SKILL.md) および [`premier-studio-hybrid-guide.md`](premier-studio-hybrid-guide.md) 対応の CLI コマンド集。

## 1. 環境診断 ＆ Suno MCP 12時間JITリース制御
- **Windows (PowerShell)**:
  ```powershell
  $SUNO = "G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\suno-music\scripts\suno_studio.py"
  python $SUNO doctor
  # Suno MCP セッション開始時（12時間 SessionStart 自動OFF抑止 ＋ UI customization://suno-mcp-plugin をON）
  python $SUNO mcp-lease hold --hours 12
  # セッション終了時（core 0トークンプロファイルへ復帰）
  python $SUNO mcp-lease release
  ```
- **macOS (zsh/bash)**:
  ```bash
  SUNO="$HOME/.gemini/config/skills/suno-music/scripts/suno_studio.py"
  python3 "$SUNO" doctor
  python3 "$SUNO" mcp-lease hold --hours 12
  ```

## 2. 代表4ワークフロー実行例
```powershell
# 1. 【既存楽曲 × Suno Studio 最大活用】12パートStem分離・MIDI抽出・映像同期CMリミックス設計
python $SUNO plan --preset brand_jingle_cm_vocal --mode studio --title "iiden_cm_30s_studio" `
  --source-query "飯田まちづくり電力のうた" --source-tier pro --duration 30 --genre davinci
python $SUNO prep <song_spec.json> --mode studio --project iiden_cm_30s_studio --genre davinci

# 2. 【Studio / MCP 書き出し回収】Full Mix WAV(-16.5 LUFS整音) ＋ 12-Stems(ユニティ48kHz/24bit変換) ＋ MIDI回収 ＋ 視覚QA
python $SUNO ingest <song_spec.json> --project iiden_cm_30s_studio --genre davinci `
  --from-downloads --master --master-stems --audit

# 3. 【新規CMインストBGM】ナレーション帯域(1-4kHz)を空けた30秒BGM設計 ➔ 整音(-22 LUFS)
python $SUNO plan --preset cm_30s_cinematic --mode create --title "brand_cm_30s" --theme "朝の光と地域の未来" --duration 30 --genre davinci
python $SUNO prep <song_spec.json> --mode create --project brand_cm_30s --genre davinci
python $SUNO ingest <song_spec.json> --project brand_cm_30s --genre davinci --from-downloads --master --audit

# 4. 【DaVinci / Premiere / AE / gemini-video 連携】マスターWAV＋12パートStems＋MIDI＋歌詞マニフェスト書き出し
python $SUNO export-nle <song_spec.json> --project iiden_cm_30s_studio --genre davinci --target davinci
```

# Suno CLI ワークフロー例 ＆ クロスプラットフォーム実行コマンド集

[`SKILL.md`](../SKILL.md) から分離した CLI 実行例リファレンス。

## 1. クロスプラットフォーム変数設定
- **Windows (PowerShell)**:
  ```powershell
  $SUNO = "$HOME\.gemini\config\skills\suno-music\scripts\suno_studio.py"
  python $SUNO doctor
  ```
- **macOS (zsh/bash)**:
  ```bash
  SUNO="$HOME/.gemini/config/skills/suno-music/scripts/suno_studio.py"
  python3 "$SUNO" doctor
  ```

## 2. 優先3ワークフロー実行例
```powershell
# 1. 【最優先】CM/映像用インストBGM 設計 ➔ browser指示書生成
python $SUNO plan --preset cm_30s_cinematic --title "brand_cm_30s" --theme "朝の光と未来への希望" --duration 30 --genre davinci
python $SUNO prep <song_spec.json> --project brand_cm_30s --genre davinci

# 2. 【第2優先】日本語ボーカル曲（MV・主題歌）設計 ➔ 発音・モーラ検証
python $SUNO plan --preset jpop_mv_anthemic --title "mirai_theme" --theme "夜明けの挑戦" --vocal --genre davinci
python $SUNO validate <song_spec.json>

# 3. 採用WAVの自動回収・48kHz/24bit＆LUFSマスタリング・視覚QAボード生成
python $SUNO ingest <song_spec.json> --project brand_cm_30s --genre davinci --from-downloads --master --audit

# 4. 【第3優先】DaVinci / Premiere / gemini-video 向け NLE マニフェスト書き出し
python $SUNO export-nle <song_spec.json> --project brand_cm_30s --genre davinci --target davinci
```

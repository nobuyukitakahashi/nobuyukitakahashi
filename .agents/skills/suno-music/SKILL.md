---
name: suno-music
description: Suno Pro（公式MCP＋AGY browser協調UI）＋FFmpeg 48kHz/24bitマスタリング・視覚QA・DaVinci/Premiere連携を行うハイブリッド音楽制作スキル（/suno-music）。
---

# 🎵 Suno × AGY ハイブリッド音楽制作スイート (`/suno-music`)

**Suno Pro（v5 / v5.5 / Suno Studio）** の高品質音楽生成を、① **公式リモート MCP（`suno-mcp-plugin`）**、② **AGY 内蔵 `browser` サブエージェント協調制御**、③ **ローカル設計・FFmpeg マスタリング＆視覚QA工場（`suno_studio.py`）** のハイブリッド構成で統合制御するスキル。

---

## 1. ディレクトリ規約 ＆ クロスプラットフォーム実行
- **CLI本体**: `.agents/skills/suno-music/scripts/suno_studio.py`（標準ライブラリ＋FFmpeg のみ・Win/Mac 共通ゼロ依存）
  - **Windows (PowerShell)**: `$SUNO = "$HOME\.gemini\config\skills\suno-music\scripts\suno_studio.py"; python $SUNO doctor`
  - **macOS (zsh/bash)**: `SUNO="$HOME/.gemini/config/skills/suno-music/scripts/suno_studio.py"; python3 "$SUNO" doctor`
- **作業領域 ＆ 単一正本納品**:
  - 試作・設計図・マスタリング中間物：`02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/`（`<genre>` は既定 `davinci`、または `premiere` / `aftereffects`）
  - 最終納品：`qa-verifier` 合格後に `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` へ単一正本納品し [`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) を更新。

---

## 2. エンジン自動ルーティング ＆ 安全ガバナンス（必守）
1. **エンジン優先順位**:
   - **Primary（公式 MCP）**: `suno.com/mcp` の Early Access 承認済み かつ `suno-mcp-plugin` 有効時は、公式 OAuth リモート MCP（`https://api.suno.com/mcp`）で生成・Extend・Stems 分離を実行。
   - **Secondary / Studio 精密制御（AGY `browser` サブエージェント）**: 公式 MCP 未申請・無効時、または Web UI 先行の最新 v5.5 / Suno Studio 微細パラメータ操作時は、`suno_studio.py prep` で `suno_agent_brief.md` を生成し、AGY 公式内蔵 `browser` サブエージェントへ委譲する（`chrome-devtools-plugin` 直接呼出は避ける）。
2. **CAPTCHA ＆ 認証 Human-in-the-Loop 原則**:
   - Cloudflare Turnstile / hCaptcha や未ログイン画面を検知した場合、自動突破・回避は絶対に行わず即停止し、ユーザーへ可視ブラウザ上での操作を依頼する。
3. **2段階セレクション・ゲート（Pro 月間DL枠・商用権保護）**:
   - **Stage 1（Draft & Preview）**: 2〜4候補を生成し、Web ライブラリ上でストリーミング試聴リンクを提示（この段階では公式ダウンロード枠を消費しない）。
   - **Stage 2（Approve & Master Export）**: オーナー承認済み OK テイクのみ **WAV**（必要時 Vocal / Instrumental **Stems**）を公式ダウンロードし、`ingest --master --audit` で規格化・検収する。

---

## 3. クイックスタート（優先3ワークフロー）

```powershell
# 0. 環境・FFmpeg・Downloads・公式MCP状態チェック
python $SUNO doctor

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

---

## 4. リファレンス ＆ QA 必須手順
- プリセット・ラウドネス基準一覧：[`references/presets.json`](references/presets.json)
- Suno v5 / v5.5 高品質メタタグ＆日本語発音制御ガイド：[`references/suno-v5-metatags-guide.md`](references/suno-v5-metatags-guide.md)
- 公式 MCP オンデマンドプラグイン：`.agents/plugins/suno-mcp-plugin/`（承認後は `agy plugin enable suno-mcp-plugin` または UI で有効化）
- **QA 必須**: マスタリング後の音源は必ず `audit`（または `ingest --audit`）で **`audio_audit_board.png`**（波形＋スペクトログラム＋LUFS/True Peak 実測値）を生成し、`read_file` で視覚確認したうえで読取専用 `qa-verifier` の検収 `PASS` を取得すること。

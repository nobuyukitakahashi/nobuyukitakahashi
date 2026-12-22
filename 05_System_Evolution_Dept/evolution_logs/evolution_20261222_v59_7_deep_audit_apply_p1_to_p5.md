# 組織自律進化・改善実施ログ（20261222 / v59.7: `/system-evolution` Deep 4軸監査 P1〜P5 全件適用）

- **実施日時**: 2026-12-22 21:03 JST
- **監査対象**: 4軸センサー（AGY公式 `v1.6.2`/App `v2.42.0`・Claude Code/Cursor/Codex・JIN内部軌跡68会話/6,045 steps・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: Tier 0 ＋ 承認提案 P1〜P5 全件実施・毎ターン -1,995 B 純減・2サイクル連続実測 PASS]`

---

### 1. 外部差分 ＆ 内部軌跡マイニング結果

1. **外部公式差分（Axis 1）**:
   - ローカル `agy` CLI が `1.6.1 ➔ 1.6.2` へ更新され、内蔵スキル `memory`（`/memory`・`disable-model-invocation: true`・個人対話プリファレンス用）が追加（`18 ➔ 19種`）。案件記憶・QA PASS 知見還流・Drive `handoff` を担う [`memory_ctl.py`](../../.agents/scripts/memory_ctl.py) とは役割分離（Native Supersession により重複ラッパー非作成）。
   - ライブモデルカタログ全23種（差分 `0`）、PyPI `google-genai==3.12.0`、`Gemini Transcribe 1`（`AudioTranscriptionConfig`：1,000語 `customVocabulary`・`VERBATIM` 単語タイムスタンプ・15分未満話者分離）、`Gemini 4 Live Translate`、`Gemini Decision 2`（`v1beta/decisions` 出力トークン `0` 評価）、`Nano Banana 3` Flow Image Editor、`Lyria 4`、SANKOU!/I/O 3000/MUUUUU.ORG CSS DNA 計54件を確認。
2. **内部軌跡 ＆ 機械監査（Axis 2〜4）**:
   - 直近14日間（68会話・6,045 steps）：真のツールエラー `108件`、Hook遮断 `50件`、独立 `qa-verifier` 初回通過率 `75.0%`（18 PASS / 6 FAIL）。
   - 顕在化していた3課題：①外部 `obsidian` プラグイン常駐による重複7スキル（毎ターン `+1,995 B`）注入、②Google Drive リネームによる作業ツリー `D <orig>` ＋ `?? <orig (1)>` 競合（`.agents/scripts/` 3件＋`__pycache__` 1件）、③クロスPCコミット後の `antigravity/castvision.net` 未水和136ファイルによる `verify_all_projects.py` の `git status` 15秒タイムアウト。
   - 却下台帳（[`rejected_proposals.json`](../state/rejected_proposals.json)）既登録3案はいずれも `revisit_when` 未達のため再提案から除外。

---

### 2. 改善アクション実施詳細（Tier 0 ＋ P1〜P5）

1. **[Tier 0] 監視ベースライン最新化 ＆ 作業ツリー競合の無損失復旧**:
   - `.agents/scripts/` の `HEAD` 同一 ` (1)` 競合3件＋`__pycache__` 1件をハッシュ照合のうえ無損失復旧し、[`upstream_state.json`](../state/upstream_state.json) と [`ai_capability_snapshot.json`](../state/ai_capability_snapshot.json) を最新化。
2. **[P1 / Tier 1・2] 重複 `obsidian` プラグイン自動無効化 ＆ 有効スキル Frontmatter 単調減少ラチェット（毎ターン `-1,995 B` 純減）**:
   - [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js) の `runDoctor()` / `reconcilePlugins()` 内 `disableList` に `"obsidian"` を追加し、`sync_pc_env.ps1` で自動 `disable`（有効プラグイン `2 ➔ 1`、有効スキル `36 ➔ 29`、有効Frontmatter **`6,269 B ➔ 4,274 B`**）。
   - [`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py) の `RATCHET_SPECS` と [`org_quality_ratchet.json`](../state/org_quality_ratchet.json) に `active_total_skills_frontmatter_bytes`（天井 `5,074 B`）を追加し、外部プラグイン常駐による再膨張を機械遮断。
3. **[P2 / Tier 1・2] Google Drive 作業ツリー ` (1)` 競合の自動無損失修復 ＆ クロスPC `git status` 未水和タイムアウト根治**:
   - [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js) `healGitRepo()` に作業ツリー競合修復（`D <orig>` と `<stem> (<n>)<ext>` の Git blob ハッシュが `HEAD:<orig>` と100%一致時は `git checkout -- <orig>` 復元＋競合削除、不一致時は削除せず警告保全、`__pycache__/* (<n>)*.pyc` 自動除去）を追加し、[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py) の FIX 案内を `env_doctor.js heal-git` 優先へ是正。
   - [`verify_all_projects.py`](../../07_QA_Dept/scripts/verify_all_projects.py) に初回タイムアウト時のロック安全確認付き `refresh_git_index_on_hydration_timeout()`（`git -c core.fsmonitor=false update-index -q --refresh` 60秒水和パス）を実装し、全38案件監査 `PASS`（`critical=0, warnings=0`）を回復。
4. **[P3 / Tier 1] 旧会話 Artifact 誤書込の事前遮断 ＆ 連続失敗 LoopDetection フック＋回帰 Eval**:
   - [`fs_io.js`](../../.agents/plugins/global-master-rules/scripts/guards/fs_io.js) で `~/.gemini/antigravity*/brain/<uuid>/` 書込時に現行セッション `conversationId` と異なる旧会話UUIDへの誤書込を `PreToolUse` で遮断。
   - [`subagent_mcp.js`](../../.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js) のエラー時 `PostToolUse` にブラウザ DOM テキスト一致待機タイムアウト回復ガイドおよび同一エラー2連続時の LoopDetection ガード（正常時リセット）を追加し、[`06_verifier_failclosed_and_boundaries.json`](../state/eval_cases/06_verifier_failclosed_and_boundaries.json) に7件追加（`eval_harness` `170 ➔ 177/177 PASS`）。
5. **[P4 / Tier 1] `prepare_audio.py` への `Gemini Transcribe 1`（1,000語辞書バイアシング）アンカー実装 ＆ `Live Translate` 原音正本規約**:
   - [`prepare_audio.py`](../../.agents/skills/audio-meeting-minutes/scripts/prepare_audio.py) に `--transcribe` / `--glossary`（最大1,000語重複排除クランプ・空応答指数バックオフリトライ・`chunks/chunk_XXX_anchor.json` 出力）を追加し、ライブ API で日本語固有名詞（「飯田市」「南信州」）のミリ秒単位単語タイムスタンプ抽出を実証。
   - [`pipeline-and-gdoc-spec.md`](../../.agents/skills/audio-meeting-minutes/references/pipeline-and-gdoc-spec.md) に実音声聴取正本原則と `Gemini 4 Live Translate` 併用会議の原音トラック正本規約を追記。[`gemini_video.py`](../../.agents/skills/gemini-video/scripts/gemini_video.py) の最小 SDK 要件を `3.12.0` へ引き上げ、[`ai_capability_radar.py`](../../.agents/scripts/ai_capability_radar.py) に `transcribe_default_model` 監査を追加。
6. **[P5 / Tier 1・2] `Gemini Decision 2` 出力0トークン QA 事前スクリーナー接続 ＆ `Nano Banana 3` / `Lyria 4` / `WikiSkill` リファレンス統合**:
   - [`verify_deliverables.py`](../../07_QA_Dept/scripts/verify_deliverables.py) に `--decision-preflight` / `--decision-strict` を追加し、[`gemini_decision.py`](../../.agents/scripts/gemini_decision.py)（`gemini-decision-2`：出力トークン `0`）による3大視覚FAIL元凶の事前スクリーニングをライブ実証。
   - [`genre-editorial.md`](../../.agents/skills/design-system/references/genre-editorial.md)・[`genre-diagram.md`](../../.agents/skills/design-system/references/genre-diagram.md)・[`lyria4-prompt-guide.md`](../../.agents/skills/flow-music/references/lyria4-prompt-guide.md)・[`sensor-and-workflow-spec.md`](../../.agents/skills/system-evolution/references/sensor-and-workflow-spec.md) に `Nano Banana 3` 多層分解、`Lyria 4` 5分構成アウトライン＆多言語翻訳（日本語歌唱は `/suno-music` 最優先維持）、および DeepMind `WikiSkill` 失敗記憶・昇格ゲートを無膨張で追記。

---

### 3. 機械監査・コンテキスト予算・2サイクル実測結果

| 指標 | 改修前 | 改修後 | 増減 / 判定 |
| :--- | :---: | :---: | :---: |
| 常時有効ルール合算（11ファイル） | `20,665 B`（`5,592 tokens`） | **`20,665 B`（`5,592 tokens`）** | **`±0 B`（完全 Zero-Net-Bloat）** |
| 全有効スキル数 / 総 Frontmatter（毎ターン注入） | `36` 件 / `6,269 B` | **`29` 件 / `4,274 B`** | **`-7` 重複スキル / 毎ターン `-1,995 B`（`-31.8%` 純減）** |
| ラチェット上限（[`org_quality_ratchet.json`](../state/org_quality_ratchet.json)） | 外部プラグインFM未監視 | **`active_total_skills_frontmatter_bytes <= 5,074 B`** | **プラグイン再膨張を恒久遮断** |
| `verify_all_projects.py`（全38案件） | `FAIL`（`castvision.net` 15s timeout） | **`PASS`（`critical=0, warnings=0`・2周目 `<3s`）** | **未水和 stat キャッシュ自動正常化** |
| `eval_harness.py` / `test_verifiers.py` | `170/170` / `24/24` | **`177/177 PASS` / `28/28 PASS`（×2連続）** | **全件 PASS** |
| `verify_org.py --strict-ratchet` | `FAIL`（Drive `(1)` 競合3件） | **`PASS`（`errors: 0, warnings: 0` ×2連続）** | **PASS** |

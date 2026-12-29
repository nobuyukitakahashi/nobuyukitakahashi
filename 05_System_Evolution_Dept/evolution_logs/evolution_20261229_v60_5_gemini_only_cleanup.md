# 基盤進化ログ：Gemini 専用完全統一クリーンアップ（v60.5 / 2026-12-29）

## 1. 背景・目的
オーナー指示に基づき、ワークスペース内の常時マスタールール・オーケストレーション/デザインスキル・マルチPC同期パッチ（Obsidian Antigravity プラグイン）・画像生成マスターCLI・自動バトンタッチスクリプト・Hooks から他社LLM（Claude / OpenAI ChatGPT・GPT-Image）のモデル選択肢・API接続分岐・旧プロファイル表記を完全撤去し、Google Gemini シリーズ専用（全17種カタログ＋Nano Banana 3 `banana-dense` 基準）へ統一した。

## 2. 主な変更内容（Zero-Net-Bloat 達成）
- **常時ルール ＆ スキル統一**: [`global-master-rules/rules/AGENTS.md`](../../.agents/plugins/global-master-rules/rules/AGENTS.md)（`-35 B` 純減）、[`coo-orchestrator/SKILL.md`](../../.agents/skills/coo-orchestrator/SKILL.md)、[`model_routing.md`](../../.agents/skills/coo-orchestrator/references/model_routing.md)、[`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)、[`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md)、[`07_QA_Dept/AGENTS.md`](../../07_QA_Dept/AGENTS.md) を Gemini 専用カタログおよび `banana-dense` 基準へ更新。
- **画像生成CLI・自動バトンタッチ・マルチPC同期**: [`banana_image.py`](../../.agents/scripts/banana_image.py) から OpenAI Images API エンジン分岐を撤去し Gemini Nano Banana 3 専用化。[`memory_ctl.py`](../../.agents/scripts/memory_ctl.py) のモデル継承正規化を `gemini-*` / Gemini Tier のみに厳格化。[`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) の Obsidian プラグインパッチから Claude 選択肢を除去し非 Gemini 設定を `gemini-helium-high` へ自動正規化。
- **Hooks ＆ 回帰テスト整備**: [`subagent_mcp.js`](../../.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`fs_io.js`](../../.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`02_subagent_media_and_gci.json`](../state/eval_cases/02_subagent_media_and_gci.json) から旧 Claude 専用分岐を除去し、[`test_gemini_video.py`](../../.agents/skills/gemini-video/scripts/test_gemini_video.py) の `_import_genai` モック整合を追加。

## 3. 検証結果
- `test_banana_image.py` (5/5 OK)、`test_memory_handoff.py` (13/13 OK)、`test_gemini_video.py` (18/18 OK)
- `eval_harness.py` (237/237 OK)、`verify_org.py --strict-ratchet` 2サイクル連続 `STATUS: PASS`（`rule_files_total_bytes: 21,963 ➔ 21,928 B`, `warnings_count: 0`）
- `sync_pc_env.ps1` 実行完了（`OK=19, WARN=0, FAIL=0`）、独立 `qa-verifier` 検収通過。

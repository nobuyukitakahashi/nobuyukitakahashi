# 組織自律進化・監査レポート（20261225 — v60.0: 常駐MCP/Frontmatterラチェット復旧・Pre-QA物理検証・Blender 5.3多態ソケット検査）

- **監査対象**: 4軸センサー（AGY公式 `v2.43.1` & CLI `v1.6.4`・競合ハーネス23フィード・内部軌跡285会話・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: 改善実施]`

---

### 1. 外部差分 ＆ 内部軌跡マイニング結果
1. **外部公式・競合レーダー差分（Axis 1〜3）**:
   - **Antigravity App `v2.43.1` & CLI `v1.6.4`**: 再サインイン時の `Settings > Appearance > Language` 復元、およびローカル/SSH転送対応ブラウザ Web UI `agy --hub`（`https://antigravity.google/docs/cli/hub/`）の公式追加を検知。
   - **競合ハーネス・Eval・Design・Blender 5.x（23フィード）**: Claude Code `v2.1.358`、OpenAI Codex `0.181.0-alpha.22`、OpenHands `v1.60.0`（未完了0byte出力ガード）、LangChain DeepAgents `#8661`（キャッシュ済シークレット匿名化）、Emil Kowalski / Vercel / Impeccable の Anti-Slop 規則、Blender 5.3 多態ノードソケット仕様を取り込み。
2. **内部軌跡（直近14日・285会話・20,415 steps）＆ 機械監査の課題特定（Axis 4）**:
   - **ラチェット回帰2件**: ①新設 `kling-ai` プラグイン（3スキル `935 B`＋21 MCPツール）の `env_doctor.js` 既定OFFリスト未登録および `elevenlabs` リモートMCP（約235ツール名露出）の `core` 常駐化により `active_total_skills_frontmatter_bytes = 5,425 B > 天井 5,074 B`・`always_on_mcp_servers = 3 > 2` で `verify_org.py` が `FAIL` していた。②納品台帳 `INDEX.md` が `21,355 B > 20 KB` で警告を発していた。
   - **新設スキル休眠誤判定**: 当日新設・実戦稼働済みの `elevenlabs` スキルが `SKILL.md` 直読以外の `scripts/` 実行未集計＋グレース期間未設定により30日休眠候補に誤分類されていた。
   - **反復ツール失敗・QA差し戻し（合格率 `59.6%`）**: 別会話 `brain/<other-id>/*.png` 直読による `Access denied`、ディレクトリ誤読、会話内 `define_subagent` 重複定義、Mobile スライダー矢印 `.slick-prev` 文字被り、ループ動画境界 `MAE` 不一致、PDF `/Line` 注釈 `/AP` 欠落、納品フォルダ一時残骸を特定。

---

### 2. 機械監査（`verify_org.py` / `eval_harness.py` / `test_verifiers.py`）・コンテキスト予算結果
- **常時有効ルール合算**: **`21,350 B`（推定 `5,783 tokens` / `±0 B` 増加ゼロ）**（上限 `38,500 B` / `12,000 tokens`）
- **有効スキル Frontmatter 合算**: **`5,425 B ➔ 4,438 B`（`-987 B` 純減・天井 `5,074 B` 内へ完全復旧）**
- **常駐 MCP サーバー数（`core`）**: **`3 ➔ 1`（`notebooklm-research` 単独・約255ツール定義露出を削減し毎ターン約 `1,800 tokens` 節約）**
- **納品台帳 `INDEX.md`**: **`21,355 B ➔ 17,275 B`（`-4,080 B` 純減・全相対リンク実在性 PASS）**
- **2サイクル連続回帰テスト実測**:
  - `check_upstream_radar.py --strict --compact`: Cycle 2 で **22/23 フィードが `HTTP 304 Not Modified`**（`957 B`、`has_actionable_delta: false`）
  - `eval_harness.py`: **`213 / 213 PASS` × 2サイクル連続**（新規10ガードケース追加）
  - `test_verifiers.py`: **`39 / 39 PASS` × 2サイクル連続**（新規 `TestEvo600SelfEvolutionHardening` 5系統追加）
  - `verify_org.py --json --strict-ratchet`: **`STATUS: PASS`（`errors: 0`, `warnings: 0`）× 2サイクル連続**

---

### 3. 改善アクション / 減算結果（Tier分類・変更ファイル・トークン増減）

| ID | Tier | 施策内容 | 対象ファイル | 常時トークン増減 |
| :--- | :---: | :--- | :--- | :---: |
| **P1** | Tier 0/1 | `INDEX.md` 中間世代9件のアーカイブ分離（`-4,080 B`）、`upstream_state.json` 更新、`remote-agents` への `agy --hub` 追記 | [`INDEX.md`](../../04_Delivery_Dept/outputs/INDEX.md), [`INDEX_archive_2026_12_revisions.md`](../../04_Delivery_Dept/outputs/INDEX_archive_2026_12_revisions.md), [`upstream_state.json`](../state/upstream_state.json), [`remote-cli-and-3kit.md`](../../.agents/skills/remote-agents/references/remote-cli-and-3kit.md) | 台帳 `-4,080 B` / ルール `±0 B` |
| **P2** | Tier 1/2 | `kling-ai` JIT既定OFF化、`elevenlabs` リモートMCPの `-McpProfile full` オンデマンド隔離（Python CLIは常駐維持・リファレンス分離）、新設スキル休眠誤判定グレース期間実装 | [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js), [`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1), [`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh), [`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md), [`elevenlabs/SKILL.md`](../../.agents/skills/elevenlabs/SKILL.md), [`cli-and-mcp-setup.md`](../../.agents/skills/elevenlabs/references/cli-and-mcp-setup.md), [`mine_trajectories.py`](../scripts/mine_trajectories.py) | FM `-987 B` / 毎ターン約 `-1,800 tokens` |
| **P3** | Tier 1 | `org_guard` 強化（別会話 `brain/` 直読・ディレクトリ直読・未展開glob・会話内 `define_subagent` 重複定義遮断、エラー時シークレット匿名化、グローバルスキルの `castvision` 境界分離） | [`fs_io.js`](../../.agents/plugins/global-master-rules/scripts/guards/fs_io.js), [`subagent_mcp.js`](../../.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js), [`model_gate.js`](../../.agents/plugins/global-master-rules/scripts/guards/model_gate.js), [`hooks.json`](../../.agents/plugins/global-master-rules/hooks.json), [`07_model_and_dept_gate.json`](../state/eval_cases/07_model_and_dept_gate.json) | `±0 B` |
| **P4** | Tier 1 | Pre-QA物理・幾何検証（スライダー矢印文字被り・0byte/一時残骸・PDF `/Line` `/AP` 欠落・ループ動画境界 `MAE`）＆ `design_radar.py audit-craft` 13規則化 | [`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py), [`verify_deliverables.py`](../../07_QA_Dept/scripts/verify_deliverables.py), [`design_radar.py`](../../.agents/scripts/design_radar.py) | `±0 B` |
| **P5** | Tier 1 | Blender 5.x `inspect_node_trees.py` 多態ノード非表示ソケット結線・Zone未ペア・Named Grid・3DGS検査 ＆ 39件ユニットテスト整備 | [`inspect_node_trees.py`](../../.agents/skills/blender/scripts/inspect_node_trees.py), [`procedural-nodes-5x.md`](../../.agents/skills/blender/references/procedural-nodes-5x.md), [`test_verifiers.py`](../scripts/test_verifiers.py) | `±0 B` |

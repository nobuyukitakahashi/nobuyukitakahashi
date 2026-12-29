# 組織自律進化・監査適用レポート（20261229 / v60.4）

- **監査対象**: 4軸センサー（[`radar_20261229.md`](radar_20261229.md) 提案全件：削除候補＋Tier 0＋Tier 1 P1/P2）
- **判定ステータス**: `[UPDATED: 改善実施]`
- **常時コンテキスト増減**: 常時有効ルール `21,963 B` / `5,948 tokens`（**`±0 B`**）、スキル Frontmatter `4,259 B`（**`±0 B`**）、ラチェット天井 `active_total_skills_frontmatter_bytes` **`5,074 B ➔ 5,059 B`（`-15 B` 引き締め）**

---

### 1. 外部差分 ＆ 内部軌跡マイニング結果への対応

1. **Google Drive 競合コピー解消 ＆ 孤立同一競合コピー自動除去（Tier 0 ＋ 恒久対策）**:
   - `.agents/skills/blender/references/material-and-scene-recipes-5x (1).md` が正本と SHA-256 完全一致であることを実測確認して削除。
   - 従来の [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js) `heal-git` は `D <orig>` を伴う競合のみ対象だったため、正本が既に存在し未追跡 `?? <stem> (<n>)<ext>` のみが残留するケースでも **SHA-256 完全一致時のみ自動削除（不一致時は無削除で警告保全）** する恒久ロジックを追加。
2. **Upstream Radar 状態同期（Tier 0）**:
   - `check_upstream_radar.py --strict --compact --update-state` により新規5件（OpenAI Codex 1件・Terminal-Bench 4件）を消化し、[`upstream_state.json`](../state/upstream_state.json) の ETag ベースラインを最新化。
3. **QA 初回 PASS 率回復のための機械プリチェック強化（Tier 1 P1）**:
   - [`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py): `web` / `editorial` ビューポートにモバイル **`375×812`** を追加（計4画面）し、`.slick-prev` 等のオーバーレイ矢印UIと**インセット配置バナー画像・カード・CTA**の BBox 衝突検疫（`controlElementOverlaps`、フルブリード背景スライドは誤検知ゼロ除外）を実装。
   - [`verify_deliverables.py`](../../07_QA_Dept/scripts/verify_deliverables.py): 先頭フレーム `f0` と直後の静止ホールド区間（`f1..f3`）の隣接エッジ鮮鋭度比およびフレーム間 MAE 乖離を純Python PPM で計測する **`--check-f0-blur`**（`--check-loop` 時も自動併走）を実装。[`qa_and_autofix.md`](../../.agents/skills/coo-orchestrator/references/qa_and_autofix.md) §1-2 へ反映。
4. **Google Drive I/O 負荷下の 10秒サブプロセスタイムアウト耐性（Tier 1 P1）**:
   - [`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py)（`agy plugin list/validate`・`node --check` 20s＋1回リトライ）、[`eval_harness.py`](../scripts/eval_harness.py)（`org_guard.js` 25s＋1回リトライ）、[`verify_all_projects.py`](../../07_QA_Dept/scripts/verify_all_projects.py)（`git` 25s＋リトライ）、[`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js)（`agy plugin list` 20s＋リトライ）へ強化し、Drive 水和スパイク時の偽陰性 `FAIL` を解消。
5. **`file_not_found` / `already exists` / Hook 摩擦の削減（Tier 1 P1）**:
   - [`subagent_mcp.js`](../../.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js): `PostToolUse` で `define_subagent` 成功・重複エラー時に会話別レジストリへ記録して `PreToolUse` で再定義を遮断するとともに、`agent already exists`・`file_not_found`（親フォルダ実在エントリ自動列挙付き）・`Access denied`・ディレクトリ `read_file`・推論サマリー空応答の具体的 `FIX:` 回復ガイドを追加。
   - [`fs_io.js`](../../.agents/plugins/global-master-rules/scripts/guards/fs_io.js) / [`ps_command.js`](../../.agents/plugins/global-master-rules/scripts/guards/ps_command.js): 部門フォルダ候補探索の拡張と即貼り付け可能な `FIX:` ヒントへ改善。
6. **空レポート・空出力のサイレントパス防止（Terminal-Bench `#3118` 知見｜Tier 1 P1）**:
   - `verify_deliverables.py`（0ファイル対象）、`verify_all_projects.py`（0案件走査）、[`verify_media.py`](../../07_QA_Dept/scripts/verify_media.py)（0バイトファイル・ストリーム欠損動画/音声）、`verify_layout_geometry.py`（空ファイル・描画要素ゼロ白紙DOM）、`verify_org.py`（0スキル・`--inspect-files` 実ファイル0件）、`eval_harness.py`（空 stdout・0ケース）をすべて Fail-Closed 化。

---

### 2. 機械監査（`verify_org.py` / `eval_harness.py` / `test_verifiers.py`）・コンテキスト予算結果

- `eval_harness.py`: **`213 ➔ 218/218 PASS`**（新規5ケースを [`05_recovery_and_shell_hardening.json`](../state/eval_cases/05_recovery_and_shell_hardening.json) へ追加）
- `test_verifiers.py`: **`39 ➔ 43/43 PASS`**（[`test_verifiers.py`](../scripts/test_verifiers.py) `TestEvo604Radar20261229Hardening` 4テスト追加）
- `verify_org.py --update-baseline` ＆ `--strict-ratchet`: **`STATUS: PASS`**（`0 errors / 0 warnings`、[`org_quality_ratchet.json`](../state/org_quality_ratchet.json) の `active_total_skills_frontmatter_bytes` を `5,074 ➔ 5,059 B` へ引き締め）
- `verify_all_projects.py`: **`STATUS: PASS`**（`audited=41, critical=0, warnings=0`）

---

### 3. 改善アクション一覧（Tier分類・変更ファイル・トークン増減）

| Tier | 施策 | 主な変更ファイル | 常時ルール増減 |
| :---: | :--- | :--- | :---: |
| **Tier 0** | Drive `(1)` 競合コピー除去 ＆ `upstream_state.json` 同期 | `upstream_state.json`, `radar_20261229.md` | `±0 B` |
| **Tier 1 (P1)** | `375×812` インセットバナー矢印被り検疫 ＆ `f0` モーションブラー静止不整合検疫 | `verify_layout_geometry.py`, `verify_deliverables.py`, `qa_and_autofix.md` | `±0 B` |
| **Tier 1 (P1)** | Drive I/O 20〜25s リトライ耐性 ＆ 空出力/0件セット Fail-Closed 防御 ＆ `heal-git` 孤立同一競合自動除去 | `verify_org.py`, `eval_harness.py`, `verify_all_projects.py`, `verify_media.py`, `env_doctor.js` | `±0 B` |
| **Tier 1 (P1)** | 会話内 `define_subagent` レジストリ重複防止 ＆ `file_not_found`/権限エラー回復 `FIX:` 強化 | `subagent_mcp.js`, `fs_io.js`, `ps_command.js`, `05_recovery_and_shell_hardening.json`, `test_verifiers.py` | `±0 B` |
| **Tier 1 (P2)** | 品質ラチェット天井の自動引き締め（`5,074 ➔ 5,059 B`） | `org_quality_ratchet.json` | `±0 B` |

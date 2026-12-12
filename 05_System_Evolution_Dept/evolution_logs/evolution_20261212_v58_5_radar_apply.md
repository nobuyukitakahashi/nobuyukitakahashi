# 組織自律進化・適用レポート（20261212 / v58.5）

- **適用日時**: 2026-12-12 19:20 JST
- **根拠レポート**: [`radar_20261212.md`](radar_20261212.md)（オーナー承認：提案 1〜5 すべて実施）
- **判定ステータス**: `[UPDATED: 提案1〜5適用・eval_harness 145/145 PASS・test_verifiers 8/8 PASS・verify_org PASS]`

---

### 1. 適用した改善アクション（全5件）

1. **[Tier 0] `upstream_state.json` 同期 ＆ `check_upstream_radar.py` 既削除プラグイン誤検知解消**
   - [`check_upstream_radar.py`](../scripts/check_upstream_radar.py) に `detect_residual_superseded_plugins()` を追加し、`superseded_by_gwscli_plugins` がローカル実在プラグインとの積集合のみ出力するよう修正（削除済み環境で `[]` を返却）。
   - `--update-state` で [`upstream_state.json`](../state/upstream_state.json) を最新16ユニーク内蔵スキルへ同期（`builtin_skills_removed: []`）。
2. **[Tier 1] `org_guard.js` 自己回復ガード拡張 ＆ `eval_harness.py` 回帰テスト拡充**
   - [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) に以下3ガードを追加：
     - `PreToolUse (read_file)`: 不在パスに対し親ディレクトリ/リポジトリ定数ディレクトリの同名・類似実在候補（最大3件）が見つかった場合、`file does not exist` を待たず `deny` で実在候補パスを提示（候補0件時は `allow`）。
     - `PreToolUse (run_command)` §5e 統合拡張: `python -c` 検査を共通化し、PS 5.1 でクォート/変数破損する `node -e` / `--eval` / `-p` / `--print` と `Add-Type` ダブルクォートヒアストリング `@"..."@` 内無エスケープ `$` を `@'...'@ | node -` / 単一引用ヒアストリングへ誘導。
     - `PostToolUse (edit_file)`: `no edits were applied` / `target content not found` 検知時に行範囲付き `read_file` 再取得を促す回復ガイドを返却。
   - [`eval_harness.py`](../scripts/eval_harness.py) に 9 ケースを追加（**`136` ➔ `145/145 PASS`**）。
3. **[Tier 1] `mine_trajectories.py` 正常プローブ exit 1 分離 ＆ QA 集計厳密化**
   - [`mine_trajectories.py`](../scripts/mine_trajectories.py) に `is_benign_probe_exit_1()`（`where(?!-)` 境界・パイプ末尾整形コマンドレット限定・PowerShellエラー除外）とターン単位1対1 `process_transcript_lines()` を追加し、`Select-String` / `findstr` / `git grep` / `git diff --quiet` / `pip show` 等の正常探索 exit 1 を `benign_probe_exit_1` へ分離（14日窓で 4件の純粋プローブノイズ分離を確認、`true_tool_errors_total` から除外）。
   - `classify_qa_verdict()` を新設し、コードフェンス外・確定見出し/判定行のみを `PASS`/`FAIL` 集計（`PASS / FAIL` 併記の説明・依頼文を除外）。
4. **[Tier 1 / 減算] 4,000 B超スキル 3件の `references/` 分離 ＆ `INDEX.md` 圧縮 ＆ `verify_org.py` 閾値引き締め**
   - [`auto-git-sync/SKILL.md`](../../.agents/skills/auto-git-sync/SKILL.md): `4,324 B` ➔ **`2,487 B`**（`-1,837 B`、4防御詳細を [`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md) へ一元委任）。
   - [`gemini-video/SKILL.md`](../../.agents/skills/gemini-video/SKILL.md): `4,360 B` ➔ **`2,853 B`**（`-1,507 B`、モデル詳細仕様を [`cli-and-workflows.md`](../../.agents/skills/gemini-video/references/cli-and-workflows.md) §0 へ移管）。
   - [`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md): `4,238 B` ➔ **`2,850 B`**（`-1,388 B`、詳細CLI引数・5軸ルーブリックを [`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md) へ分離）。
   - [`INDEX.md`](../../04_Delivery_Dept/outputs/INDEX.md): `18,384 B` ➔ **`13,852 B`**（`-4,532 B`、12月納品行の冗長詳細を `output_*_full.md` へ委任）。
   - [`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py): `INDEX.md` 警告閾値を `30,000 B` ➔ **`20,000 B`** へ引き締め。
5. **[Tier 2 / 削除・統合] `gdocs`/`gsheets` プラグイン オンデマンド化 ＆ テストファイル統合**
   - `agy plugin disable gdocs` / `gsheets` を適用し、[`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`gwscli/SKILL.md`](../../.agents/skills/gwscli/SKILL.md) を常時コア1種（`global-master-rules`）＋ `gdocs`/`gsheets` オンデマンド切替統制へ統一（有効 `<skills>` Frontmatter **`5,338 B` ➔ `4,284 B`［`-1,054 B` / `-19.7%`］**）。
   - 旧 `test_verifiers_evo57.py`・`test_verifiers_evo58.py` を単一 [`test_verifiers.py`](../scripts/test_verifiers.py) へ統合し、v58.5 回帰テスト 2件を追加（**`8/8 PASS`**）。

---

### 2. Zero-Net-Bloat ＆ 検証実測

| 指標 | 改訂前 | 改訂後 | 増減 | 判定 |
| :--- | :---: | :---: | :---: | :---: |
| 常時有効ルール合算（11ファイル） | `18,254 B` | `18,254 B` | `±0 B` | **PASS** |
| 有効 `<skills>` Frontmatter 合算 | `5,338 B` (32) | **`4,284 B` (30)** | **`-1,054 B`** | **PASS** |
| 対象3スキル `SKILL.md` 合算 | `12,922 B` | **`8,190 B`** | **`-4,732 B`** | **PASS** |
| `04_Delivery_Dept/outputs/INDEX.md` | `18,384 B` | **`13,852 B`** | **`-4,532 B`** | **PASS** |
| 常駐 MCP サーバー数 | `1` | `1` | `±0` | **PASS** |
| `eval_harness.py` | `136/136` | **`145/145`** | `+9 cases` | **PASS** |
| `test_verifiers.py` | `6/6` (2分割) | **`8/8`** (単一統合) | `+2 cases / -1 file` | **PASS** |
| `verify_org.py` / `verify_all_projects.py` | `PASS` | **`PASS`** (`0 errors / 0 warnings`) | — | **PASS** |

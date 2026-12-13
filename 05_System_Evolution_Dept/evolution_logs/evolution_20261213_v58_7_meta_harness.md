# 組織自律進化・監査＆適用レポート（20261213 / v58.7）

- **監査・適用日時**: 2026-12-13 13:08 JST
- **監査対象**: 4軸センサー（AGY/Workspace公式・Claude Code・Cursor/Codex・内部軌跡264会話/28,947ステップ・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: P0/P1-A/P1-B/P1-C/P2 全5件適用・eval_harness 154/154 PASS・test_verifiers 11/11 PASS・verify_org PASS]`

---

### 1. 外部差分 ＆ 内部軌跡マイニング結果
- **外部公式レーダー（Axis 1）**: AGY CLI `1.5.30` / App `v2.40.0` で公式内蔵スキル2件（`document_deliverables`, `theme`）が新規追加され、内蔵スキル総数が `16 ➔ 18` 種へ拡大（モデル一覧20種・`gwscli 1.0.6` 差分なし）。
- **内部軌跡・実機突合（Axis 2〜4）**:
  1. `hooks.json` の `PostToolUse` `matcher` から `edit_file`・`send_message` が漏れていたため、`org_guard.js` 実装済みの回復ガイドが未発火となっていた死文化バグを特定。また `other_tool_error` に未有効 MCP ツール（`is not enabled for server`）の推測呼び出しを確認。
  2. 独立QA不合格（45件 / 合格率 `62.8%`）の主因として、`illustrator-mcp/server.js` の `preflight` がベクター/テキストのみを検査し、配置・埋め込みラスタ画像の CMYK 総インキ量超過（`TAC = 354% > 300%`）と RGB ラスタ混入を未検査だったことを確認。
  3. `verify_org.py` が `references/*.md` を未走査だったため、`photoshop`・`premiere` の `references/extendscript-guide.md` に破損相対リンク計4件が現存。また `mine_trajectories.py` が `read_file`（`Showing lines...`）や `exit 0` 標準出力本文中のエラー文字列引用を失敗へ誤計上していたことを確認。
  4. `rejected_proposals.json` の3件は `revisit_when` 未達につき再提案除外。コア `AGENTS.md` 2ファイル（計55行・`7,477 B`）の過度な追加削除案は毎会話初手の `read_file` 往復増を招くため反証棄却し、代わりに `org_guard.js` §4b の不変検証器保護ゲート強化を採用。

---

### 2. 適用した改善アクション（全5件）

1. **[Tier 0 / P0] `upstream_state.json` 18内蔵スキル同期 ＆ `references/*.md` 破損リンク4件修復**
   - [`upstream_state.json`](../state/upstream_state.json) を最新18内蔵スキルへ更新（再実行時 `builtin_skills_added: []` 確認済み）。
   - [`photoshop/references/extendscript-guide.md`](../../.agents/skills/photoshop/references/extendscript-guide.md)・[`premiere/references/extendscript-guide.md`](../../.agents/skills/premiere/references/extendscript-guide.md) の `../../mcp/...` 破損リンク計4件を `../../../mcp/...` へ修正し、残存していた旧重複 frontmatter を除去。
2. **[Tier 1 / P1-A] `hooks.json` 結線漏れ修正・未有効MCP回復ガイド ＆ Wiring Invariant 追加**
   - [`hooks.json`](../../.agents/plugins/global-master-rules/hooks.json) の `PostToolUse` `matcher` に `edit_file|send_message` を結線。
   - [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) の `PostToolUse` に未有効/不在 MCP ツール呼び出しエラー時のスキーマ確認・CLIブリッジ誘導ガイドを追加。
   - [`eval_harness.py`](../scripts/eval_harness.py) に `hooks.json` の `PreToolUse`/`PostToolUse` `matcher` が全対象ツール名を網羅することを機械検証する Wiring Invariant を追加。
3. **[Tier 1 / P1-B] Illustrator 配置/埋め込みラスタ CMYK TAC・RGB 検査追加 ＆ `illustrator/SKILL.md` 減算**
   - [`illustrator-mcp/server.js`](../../.agents/mcp/illustrator-mcp/server.js) に `inspectRasterTargetsTac()`（Pillow + numpy + pypdf、Adobe APP14 JPEG CMYK 二重反転防止付き）および `doc.rasterItems` / `doc.placedItems` 走査を追加し、`preflight` および `save(preflight: true)` で CMYK ラスタ `TAC > maxTac`・RGB ラスタ混入・リンク切れを決定論的に遮断。
   - [`illustrator/SKILL.md`](../../.agents/skills/illustrator/SKILL.md) を `4,621 B` ➔ **`3,633 B`（`-988 B`）** へ減算圧縮し、ラスタ TAC 管理詳細を [`extendscript-guide.md`](../../.agents/skills/illustrator/references/extendscript-guide.md) §4 鉄則⑦へ分離。
4. **[Tier 1 / P1-C] `verify_org.py` 深層監査・`mine_trajectories.py` 自己参照ノイズ浄化 ＆ スキル/台帳一括減算**
   - [`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py) に `.agents/{skills,agents,plugins}/**/*.md` 深層相対リンク・BOM検査（`customization://`・`conversation://` 対応）、`SKILL.md > 4,500 B` 警告、`INDEX.md` 単一行 `> 850 B` 警告を追加。
   - [`mine_trajectories.py`](../scripts/mine_trajectories.py) に `detect_generic_step_failure()` を導入し、正常な `read_file` や `Command exited with code 0.` の出力本文中に引用されたエラー文字列の自己参照誤検知を完全除去。
   - [`writing/SKILL.md`](../../.agents/skills/writing/SKILL.md) に内蔵 `document_deliverables` 併用境界を整理、[`dreamina/SKILL.md`](../../.agents/plugins/dreamina-plugin/skills/dreamina/SKILL.md) を `5,250 B` ➔ **`2,748 B`（`-2,502 B`）** へ減算（CLI例を [`seedance-prompt-and-api-guide.md`](../../.agents/plugins/dreamina-plugin/skills/dreamina/references/seedance-prompt-and-api-guide.md) §4 へ移管）、[`INDEX.md`](../../04_Delivery_Dept/outputs/INDEX.md) を `16,685 B` ➔ **`14,764 B`（`-1,921 B`）** へ圧縮。
5. **[Tier 2 / P2] 不変検証器保護ゲート（Immutable Test Invariants）のサブエージェント改ざん物理遮断**
   - [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) §4b の保護対象を `07_QA_Dept/scripts/verify_*.py`・`05_System_Evolution_Dept/scripts/{eval_harness,test_*}.py`・`.agents/skills/*/scripts/verify_*.py` へ拡大し、`normalizePath` のドットセグメント正規化（`./`・`../` バイパス防止）とともに全サブエージェント（`creative-dept`・`self`・動的定義部門等）からの編集を **`decision: "deny"` で物理遮断**（親エージェント時はオーナー承認 `decision: "ask"` を維持）。

---

### 3. 機械監査（`verify_org.py` / `eval_harness.py`）・コンテキスト予算実測

| 指標 | 改訂前 | 改訂後 | 増減 | 判定 |
| :--- | :---: | :---: | :---: | :---: |
| 常時有効ルール合算（11ファイル） | `19,237 B` (`5,196 tok`) | `19,237 B` (`5,196 tok`) | **`±0 B`** | **PASS** |
| 有効 `<skills>` Frontmatter 合算 | `4,284 B` (30) | `4,284 B` (30) | **`±0 B`** | **PASS** |
| `illustrator/SKILL.md` + `dreamina/SKILL.md` | `9,871 B` | **`6,381 B`** | **`-3,490 B`** | **PASS** |
| `04_Delivery_Dept/outputs/INDEX.md` | `16,685 B` | **`14,764 B`** | **`-1,921 B`** | **PASS** |
| 常駐 MCP サーバー数 | `1` | `1` | `±0` | **PASS** |
| `eval_harness.py`（2サイクル連続） | `145/145` | **`154/154`** (+Wiring Invariant) | `+9 cases` | **PASS** |
| `test_verifiers.py`（2サイクル連続） | `8/8` | **`11/11`** | `+3 cases` | **PASS** |
| `verify_org.py` / `verify_all_projects.py` | `PASS` | **`PASS`** (`0 errors / 0 warnings`) | — | **PASS** |

# 組織自律進化・基盤改修ログ（2026-12-12 v58.4：自己回復フック・Blender描画/印刷組版プリフライト強化・軌跡回帰ゲート ＆ 常時ルール `-744 B` 純減）

- **対象フェーズ**: Lane C（`/system-evolution` Deep モード承認分 EVO-01〜EVO-05 全実施 ＋ 留保事項2件［Auto-Handoff 40 steps 維持記録・`gcalendar`/`gmail` 重複プラグインアンインストール統制］）
- **実行モデル**: `Gemini 4 Carbon (High)`
- **判定ステータス**: `[UPDATED: EVO-01〜05 & プラグイン統制適用・eval_harness 136/136 PASS・test_verifiers_evo58 3/3 PASS・常時ルール -744 B 純減]`

## 1. 背景 ＆ Deep 監査（14日・213会話・25,359ステップ）知見
1. **Upstream 差分**: ローカル `agy` CLI `1.5.29` ➔ `1.5.30`、Antigravity App `v2.39.0` ➔ `v2.40.0`（2026-12-11）、新規内蔵スキル `document_deliverables` / `theme`、`llms.txt` URL更新を検知。
2. **内部軌跡ホットスポット**:
   - `other_tool_error`（168件）の大半が `org_guard.js` の正常な `PreToolUse` フック拒否（特に `>32KB read_file` ハード拒否）であり、真のツールエラーと混在していた。
   - `file_not_found`（227件）の多くがリポジトリ内スクリプトの相対パス誤認、その他にブラウザ要素 UID 失効・`send_message` 宛先不明・Workspace `401/403`・PS 5.1 クォート破損が確認された。
   - 直前の実運用で、番号付き承認選択肢（200文字超）で終わる応答に対し `handleStop` の承認待ち判定ウィンドウが届かず自動バトンタッチが誤発火するエッジケースを確認。
3. **独立QA（`qa-verifier`）合格率 `60.6%`（PASS 60 / FAIL 39）の2大主因**:
   - **Blender**: 透過 `.mov` / PNG のフレーム上端 `y=0` 見切れ切断、`Standard` ビュー変換＋過大 Emission による白飛び、`Solidify` アウトラインの床面 `z=0.0` 埋没消失。
   - **印刷組版（PDF/HTML）**: ページ右余白（`content-right`）を突き抜ける `.header-right` 横溢れ、`.data-table` 第1列 `th` の1〜2文字落ち、`.telop-legal` / `.se-box` 等の末尾1〜2文字追い出し。

## 2. 改修内容 ＆ Zero-Net-Bloat 実測収支
- **EVO-01（Tier 0）＆ 留保事項①②**:
  - [`upstream_state.json`](../state/upstream_state.json) を `agy 1.5.30`・App `v2.40.0`・内蔵スキル18種・重複プラグイン削除後の一覧へ更新。
  - [`rejected_proposals.json`](../state/rejected_proposals.json) に Auto-Handoff 閾値緩和案（40 ➔ 80 steps 見送り・現行40維持）および仕様外2案を記録。
  - `gwscli` と重複する `gcalendar` / `gmail` を `agy plugin uninstall` で削除し、[`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js) の `reconcile-plugins` / `plugins_gov` および [`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md) に全4台PC自動アンインストール統制を統合。
- **EVO-02（Tier 1）`org_guard.js` 自己回復化 ＆ 回帰テスト拡充**:
  - [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) にて、①`>32KB read_file`（行範囲未指定）をハード `deny` から公式 `PreToolUse` `overwrite: { StartLine: 1, EndLine: 200 }` 自動クランプへ置換、②`checkMissingScriptInCommand` でリポジトリ内実在候補パス（最大3件）を即時提示、③`PostToolUse` にブラウザ UID 失効・`send_message` 宛先不明・`401/403` 認証診断・PS 5.1 `ParserError` の4種回復ガイドを追加、④`inspectTranscriptForAutoHandoff` で番号付き/記号付き選択肢末尾の承認待ち検出ウィンドウを拡張。[`eval_harness.py`](../scripts/eval_harness.py) を **`128` ➔ `136/136 PASS`** へ拡充。
- **EVO-03（Tier 1）Blender 描画品質プリフライト新設**:
  - [`verify_render_frame.py`](../../.agents/skills/blender/scripts/verify_render_frame.py) を新設（PNG・連番ディレクトリ・透過 `.mov`/`.mp4` の FFmpeg raw RGBA ストリームスキャンにより、4辺見切れ接触幅・白飛び飽和率・空フレーム・`--check-outline` 底辺輪郭埋没を機械判定、Silent Success / Loud Failure 準拠）。[`blender/SKILL.md`](../../.agents/skills/blender/SKILL.md) §4 に統合（`3,600 B < 4,000 B`）。
- **EVO-04（Tier 1）軌跡マイニング精度化 ＆ 回帰比較ゲート**:
  - [`mine_trajectories.py`](../scripts/mine_trajectories.py) で `PreToolUse` フック拒否を `hook_guard_denial` として真のツールエラーから分離（実測で `other_tool_error` `168` ➔ `61` 件、`hook_guard_denials` `115` 件）し、`--compare-baseline` / `--fail-on-regression` による QA合格率・真エラー率・平均ステップ数の退行検知を実装。
- **EVO-05（Tier 2）印刷組版チェッカ補強 ＆ 毎ターン常時ルールの純減圧縮**:
  - [`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py) に①ページ右パディング基準線（`contentRight`）やヘッダ幅を超える `contentRightOverflows`、②表 `th`/第1列短ラベルの `table_label_runt_wrap`、③リーフボックス・テロップスロット（`.telop-legal` / `.se-box` / `td` 等）の1〜2文字追い出し検知を追加。
  - 章番号（`§1〜§7` / `§1〜§3`）・全リンク・全行動関門を保持したまま、[`global-master-rules/rules/AGENTS.md`](../../.agents/plugins/global-master-rules/rules/AGENTS.md)（`4,458` ➔ `4,013 B`［`-445 B`］）とルート [`AGENTS.md`](../../AGENTS.md)（`3,240` ➔ `2,941 B`［`-299 B`］）を圧縮し、**常時ルール合計 `-744 B`（`-203 tokens`）の純減**を達成。
- **コンテキスト予算（[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py) 実測）**:
  - **常時有効ルール合算（11ファイル）**: `18,998 B`（`5,127 tokens`）➔ **`18,254 B`（`4,924 tokens`）［純減 `-744 B` / `-203 tokens`］**（ルート毎ターン実ロード3ファイル `8,927 B` ➔ **`8,183 B`**）
  - **有効スキル Frontmatter 合算（30組織スキル＋2プラグインスキル）**: **`5,338 B`［増減 `±0 B`］**
  - **常駐 MCP サーバー**: **`1` サーバー維持［増減 `±0`］**

## 3. 検証結果
- `python 05_System_Evolution_Dept/scripts/eval_harness.py`: **`136/136 PASS`**
- `python 05_System_Evolution_Dept/scripts/test_verifiers_evo58.py`: **`3/3 PASS`**（静止画＋透過 `.mov` 見切れ/白飛び/輪郭埋没・軌跡分離＆退行検知・組版3欠陥＆フルブリード誤爆ゼロ）
- `python 05_System_Evolution_Dept/scripts/test_verifiers_evo57.py`: **`3/3 PASS`**
- `python .agents/scripts/test_memory_handoff.py`: **`7/7 PASS`**
- `python 07_QA_Dept/scripts/verify_org.py`: **`PASS`（`errors: 0 / warnings: 0`）**
- `python 07_QA_Dept/scripts/verify_all_projects.py`: **`PASS`（全37プロジェクト `critical: 0 / warnings: 0`）**

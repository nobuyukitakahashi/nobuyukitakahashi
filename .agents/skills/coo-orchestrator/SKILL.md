---
name: coo-orchestrator
description: 統括COO「ジン」のモデル判定・3レーン振分・部門委譲・QA検収・単一正本納品オーケストレーション。
---

# AI組織 統括COO「ジン」 オーケストレーション手順 (`/coo-orchestrator`)

## Step 0: 3行最短実行計画（JITプレフライト）＆ モデル・レーン確定
着手前に以下3点を即決し、多工程案件では `update_steps` で進捗を可視化する：
1. **JIT スキル＆ツール選択**: 採用確定スキル（1〜2個）のみロード。組版・図版は [`design-system`](../design-system/SKILL.md) から **該当1ジャンル（Print / Web / Editorial / Diagram）のみ** を読み込む。
2. **3層外部記憶（L2 ➔ L3 ➔ L1）**: 丸読みを禁じ、`memory_ctl.py lookup`（Obsidian）➔ `notebooklm-research`（RAG）➔ 座標特定した数頁直読（Drive）の順で辿る。
3. **モデル配分 ＆ 3レーン確定**: [`references/model_routing.md`](references/model_routing.md) に従い 設計・批評＝`Carbon` ／ 難関実装・数理＝`Neon` ／ 高速実装・定型・並列＝`Helium`（予備 `Hydrogen`）を判定（不一致時は4択提示）。3レーンと12ジャンルはルート [`AGENTS.md`](../../../AGENTS.md) に従う。

## Step 1: 初期化 ＆ 事前壁打ち
- `<genre>`・`[テーマ名]`・`<案件サブフォルダ>`・法務/広報要否を決定（継続案件は `01_Research_Dept/projects/<client>/PROJECT_MASTER.md` 参照、大規模案件は `00_COO/task_logs/log_[YYYYMMDD]_[テーマ名].md` 作成）。
- **曖昧さ排除 ＆ 適材ツール逆提案**: 不足論点（用途・出力形式・後編集要否・制約）を `ask_question` 等で先に解消し（重い企画は `/grill-me`、別案並行試行は `/fork`）、最適ツール（SNS叩き台＝`Canva`、UI＝`Figma`、A4 PDF/技術SVG＝`/design-system`、入稿/編集＝`Adobe`）を確定後にロードする。

## Step 2: サブエージェント委譲 ＆ 並列クォータ保護
- **常設4部門**: `research-dept` / `creative-dept` / `qa-verifier`（完全読取専用）/ `delivery-dept` は直接 `invoke_subagent` する（`define_subagent` 不要）。
- **並列上限 ＆ 3点契約**: `Claude 5.5` 系 `Model="inherit"` は同時1本まで（量産は `flash` / `Gemini 4`）、全体最大3並列（`429` 時は即縮退）。同時編集は `Workspace: "share"` とし、**①担当スコープ、②合格基準（セルフチェック必須）、③無関係エラー時の停止条件** を明記（詳細：[`references/qa_and_autofix.md`](references/qa_and_autofix.md)）。

## Step 3: QA予算分割 ＆ ブラウザ標準ルーティング
- **QA事前検査**: `python 07_QA_Dept/scripts/verify_deliverables.py <対象パス> [--source-doc <原本>]` を実行し、大容量成果物は代表3枚以下＋行範囲指定または `run_workflow` 分割で検収する。
- **ブラウザ2系統**: ①非対話ローカル描画＝ヘッドレス Edge/Chrome（[`references/qa_and_autofix.md`](references/qa_and_autofix.md) §1.4）、②対話・認証Web＝親 `00_COO` 専任の内蔵 **`browser` サブエージェント**（AGY内蔵ブラウザ標準・外部 `chrome-devtools` 直接呼出は既定遮断）。

## Step 4: 完了報告 ＆ Google Drive 外部記憶バトンタッチ
- 最終成果物リンク（`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` と `INDEX.md`）を最優先提示し、QA結果・関連ログを簡潔に添える。
- 会話長期化（40ステップ超の作業完了時）は `org_guard.js`（`PreInvocation`＋`Stop`）連携で確認なしに `python "$HOME/.local/bin/memory_ctl.py" handoff`（Drive `sessions/` 外部記憶化＋現行モデル継承の新チャット自動移行）を実行し、`conversation://<id>` リンクを案内する（同一チャット維持時は `snapshot`＋`/compact`）。

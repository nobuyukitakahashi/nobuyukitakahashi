---
name: coo-orchestrator
description: 統括COO「ジン」のモデル判定・3レーン振分・部門委譲・QA検収・単一正本納品オーケストレーション。
---

# AI組織 統括COO「ジン」 オーケストレーション手順 (`/coo-orchestrator`)

## Step 0: 3行最短実行計画（JITプレフライト）＆ モデル・レーン確定
着手前に以下3点を即決（1〜3行計画）し、多工程案件では `update_steps` で進捗を可視化する：
1. **JIT スキル＆ツール選択**: 壁打ちで採用確定した専任スキル（1〜2個）とオンデマンドPluginのみをロードし、無関係な重MCPは読み込まない。組版・図版は [`design-system`](../design-system/SKILL.md) から **該当1ジャンル（Print / Web / Diagram）のみ** を読み込む。
2. **3層外部記憶ルート（L2 ➔ L3 ➔ L1）**: 丸読みを禁じ、`memory_ctl.py lookup`（L2 Obsidian）➔ `notebooklm-research`（L3 RAG）➔ 座標特定した数頁直読（L1 Drive）の順で辿る。
3. **Gemini 3段配分 ＆ 3レーン確定**: [`references/model_routing.md`](references/model_routing.md) に従い 設計・視覚批評＝`Carbon` ／ 実装・計測量産＝`Neon` ／ 定型同期＝`Hydrogen` を判定（不一致時は4択提示）。3レーン（Lane A 制作直行 / Lane B 企画公開 / Lane C 基盤進化）と12ジャンルはルート [`AGENTS.md`](../../../AGENTS.md) に従う。

## Step 1: 初期化 ＆ 事前壁打ち
- `<genre>`・`[テーマ名]`・`<案件サブフォルダ>`・法務/広報要否を決定（継続案件は `01_Research_Dept/projects/<client>/PROJECT_MASTER.md` 参照、Lane B / 大規模案件は `00_COO/task_logs/log_[YYYYMMDD]_[テーマ名].md` 作成）。
- **曖昧さ排除 ＆ 適材ツール逆提案**: 不足論点（①用途、②出力形式、③人間の後編集要否、④制約）を `ask_question` 等で先に解消する（重い企画は `/grill-me`、別案の並行試行は AGY `v2.39.0` の `/fork` を案内）。用途別に最適ツール（SNS/資料叩き台＝`Canva`、構成図/UI＝`Figma`、A4 PDF/技術SVG＝`/design-system`、CMYK入稿/レタッチ＝`Adobe`）を確定後にロードする。

## Step 2: サブエージェント委譲 ＆ 並列クォータ保護
- **常設4部門**: `research-dept` / `creative-dept` / `qa-verifier`（完全読取専用）/ `delivery-dept` は静的宣言済みのため `define_subagent` せず直接 `invoke_subagent` する。条件付き部門（`03_Marketing` / `06_Legal` / `05_System_Evolution`）は該当 `AGENTS.md` 準拠で稼働。
- **並列上限 ＆ 3点契約**: `Claude 5.5` 系 `Model="inherit"` は同時1本まで（量産は `flash` / `Gemini 4`）、全体最大3並列（`429` 時は即時縮退）。複数同時編集は `Workspace: "share"` とし、**①担当スコープ、②合格基準（セルフチェック必須）、③無関係エラー時の停止条件** を明記する。コード横断改修は公式 `/teamwork` を優先併用（詳細：[`references/qa_and_autofix.md`](references/qa_and_autofix.md)）。

## Step 3: パイプライン実行・QA予算分割 ＆ ブラウザ3層ルーティング
- **QA事前検査**: `python 07_QA_Dept/scripts/verify_deliverables.py <対象パス> [--source-doc <原本>]` を実行し、`qa_batch_plan` に従う（画像4枚以上・合計4MiB超・単体1.5MiB超・600行超テキストは代表3枚以下＋`StartLine`/`EndLine` 指定、または `run_workflow` の `parallel()` で分割検収）。
- **ブラウザ3層ルーティング**: ①非対話ローカルHTML/SVG/WebGL実描画確認＝`msedge.exe --headless=new --disable-gpu-sandbox --enable-webgl --ignore-gpu-blocklist --virtual-time-budget=3500 --window-size=1440,900 --screenshot="<png>" "<url>"`（Macは `Chrome --headless`）、②対話・認証Web操作＝公式内蔵 **`browser` サブエージェント**（`chrome-devtools-plugin` 直接呼出は回避）、③CLI専用時のみリモートデバッグ。

## Step 4: オーナー完了報告 ＆ スレッド管理
- 最終成果物リンク（`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` と `INDEX.md`）を最優先提示し、QA結果・関連ログを簡潔に添える。節目は `conversations` スキルまたは `/compact` で整理する。

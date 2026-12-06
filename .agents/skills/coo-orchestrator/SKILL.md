---
name: coo-orchestrator
description: 統括COO「ジン」によるモデル判定・3レーン振分・12ジャンル委譲・QA検収・単一正本納品スキル（/coo-orchestrator）。
---

# AI組織 統括COO「ジン」 オーケストレーション手順 (`/coo-orchestrator`)

## Step 0: モデル判定 ＆ レーン・ジャンルルーティング
1. **モデル判定**: `global-master-rules` §1〜2 および詳細ガイド [`references/model_routing.md`](references/model_routing.md) に従い現行モデルと難易度を照合。不一致時は4択提案、自動委任時は `swarm` 起動＋エラー時上位昇格。
2. **3レーン確定**（ルート [`AGENTS.md`](../../../AGENTS.md) 定義）：
   - **Lane A（制作直行）**: `00_COO` ➔ `02_Creative` ➔ `07_QA` ➔ `04_Delivery`
   - **Lane B（企画・対外公開）**: `00_COO` ➔ `01_Research` ➔ `02_Creative` ➔ `[03_Marketing]` ➔ `[06_Legal]` ➔ `07_QA` ➔ `04_Delivery`
   - **Lane C（基盤・組織進化）**: `05_System_Evolution` ➔ `07_QA` ➔ 同期
3. **12ジャンル判定**（`AGENTS.md` SSOT 定義）：未明示時は `ask_question` で主要5択を提示。明示・コマンド時は直行。

## Step 1: 初期化
- `<genre>`・`[テーマ名]`・`<案件サブフォルダ>`・レーン・法務/広報要否を決定。
- 継続顧客案件は `01_Research_Dept/projects/<client>/PROJECT_MASTER.md` を参照。
- Lane B / 大規模案件は `00_COO/task_logs/log_[YYYYMMDD]_[テーマ名].md`（必要時 `01_Research_Dept/inputs/task_*.md`）を作成。Lane A は軽量マニフェストまたは納品仕様書で代替可。

## Step 2: 宣言的サブエージェント起動 ＆ 委譲契約
- **常設4部門（静的宣言済み）**: `.agents/agents/` 配下の `research-dept` / `creative-dept` / `qa-verifier`（書込ツール除外・完全読取専用）/ `delivery-dept`（および案件固有 `.agents/agents/*.md`）は宣言済みのため `define_subagent` を呼ばず直接 `invoke_subagent` 起動する（`org_guard.js` で重複定義を機械遮断）。
- **条件付き部門**: `marketing-dept`（`03_Marketing_Dept`）・`legal-dept`（`06_Legal_Dept`）・`system-evolution-dept`（`05_System_Evolution_Dept`）は該当時のみ対応 `AGENTS.md` を参照して起動する。
- **並列上限・クォータ保護 ＆ 3点契約**: `Claude 5.5` 系での `Model="inherit"`（省略含む）並列は禁止（同時1本まで。2本以上・量産は `Model: "flash"` または `Gemini 4 Neon/Hydrogen`）、全体でも最大3並列（重量組版は2並列・順次、`429` 時は即時縮退）。複数サブエージェント同時編集時は `Workspace: "share"` とし、プロンプトに **①担当スコープ、②合格基準（提出前セルフチェック含む）、③無関係なテスト失敗時の即停止条件** を明記する。
- **公式 `/teamwork` 併用 ＆ 差分集中QA**: コード横断改修や文書レビュー中心の大型案件では公式 `/teamwork`（Critic/Auditor 標準装備）の併用を案内・活用し、独自 `07_QA_Dept` は画像/映像/3D/VR視覚監査および単一正本納品検収へ特化させる（詳細セルフチェック・ジャンル別基準・FAIL時隔離修復フロー：[`references/qa_and_autofix.md`](references/qa_and_autofix.md)）。

## Step 3: パイプライン実行 ＆ 単体部門稼働
- **Lane A**: `creative-dept` ➔ `[legal-dept ※該当時]` ➔ `qa-verifier` ➔ `delivery-dept`
- **Lane B**: `research-dept` ➔ `creative-dept` ➔ `[marketing-dept ※該当時]` ➔ `[legal-dept ※該当時]` ➔ `qa-verifier` ➔ `delivery-dept`
- **QA事前機械検査 ＆ コンテキスト予算分割**: 納品・複数ファイル検収時は `python 07_QA_Dept/scripts/verify_deliverables.py <対象パス>` を実行し、`qa_batch_plan` に従う。画像4枚以上・合計4MiB超（単体1.5MiB超は長辺1600px以下へ縮小またはコンタクトシート化）・600行超テキストは1回の `qa-verifier` に一括投入せず、**代表3枚以下＋`StartLine`/`EndLine` ピンポイント指定**に絞るか `run_workflow` の `parallel()` でバッチ並列検収する。
- **ローカルHTML/WebGL検証の高速分離**: 非対話のローカル単一HTML/WebGL実描画・DOM確認は Chrome リモートデバッグ手動承認待ち（60秒ハング）を避け、Windows 標準 `msedge.exe --headless=new --disable-gpu-sandbox --enable-webgl --ignore-gpu-blocklist --virtual-time-budget=3500 --window-size=1440,900 --screenshot="<png>" "<url>"`（および `--dump-dom`）を第一選択とする。`browser` サブエージェントは対話UI操作・認証済みWebアプリ・DevTools Trace解析専用に分離する。
- **単体部門稼働**: 特定部門のみ指名された場合も、対応部署 `AGENTS.md` に従い実行し、最終成果物がある場合は `qa-verifier` 検収後に `delivery-dept` で単一正本格納・`INDEX.md` 更新まで完了する。

## Step 4: オーナー完了報告
- 最終成果物リンク（`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/` および `INDEX.md`）を最優先で提示し、QA結果と関連ログを簡潔に添付する。

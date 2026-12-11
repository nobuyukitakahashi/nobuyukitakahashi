# 組織自律進化・基盤改修ログ（2026-12-11 v58.3：長期会話の外部記憶退避 ＆ 新チャット自動バトンタッチ完全自動化）

- **対象フェーズ**: Lane C（基盤・組織進化 / Tier 1: `org_guard.js` 自動バトンタッチゲート・`memory_ctl.py` モデル継承＆子会話除外強化・回帰テスト拡充、Tier 0: `upstream_state.json` 更新）
- **実行モデル**: `Gemini 4 Carbon (High)`
- **判定ステータス**: `[UPDATED: 40ステップ完了時自動バトンタッチ実装・test_memory_handoff 7/7 PASS・eval_harness 128/128 PASS・verify_org PASS]`

## 1. 背景 ＆ 実機実証調査結果
1. **手動バトンタッチ確認の往復トークン課題**: 従来（v57.1）は `PreInvocation`（25ステップ超）で回答末尾に「バトンタッチしますか？（『バトンタッチして』の一言で自動移行できます）」と提案していたが、実運用（直近8セッションの `00_COO/task_logs/sessions/` 実測）ではオーナーが毎回手動で「バトンタッチして」と入力する手間に加え、バトンタッチ実行のためだけに巨大化した履歴（約18万 input tokens/回）をもう1往復再送するコストが発生していた。
2. **ランタイム環境 ＆ `transcript.jsonl` 構造の実証**:
   - `run_command` 実行環境には `ANTIGRAVITY_LS_ADDRESS`・`ANTIGRAVITY_CSRF_TOKEN`・`ANTIGRAVITY_CONVERSATION_ID`・`ANTIGRAVITY_PROJECT_ID` が自動注入されており、`ConversationService/{GetConversation,CreateConversation,UpdateConversation}` が承認プロンプトなしで即応答することを実測確認。
   - `Stop` フックの公式契約（`terminationReason: "NO_TOOL_CALL"`, `fullyIdle: true`, `continuationActive`）と `transcript.jsonl` 解析を組み合わせることで、①サブエージェント/バックグラウンドタスク待機中、②`ask_question` 直後の一時停止、③プラン承認待ち（`RequestFeedback: true`）や質問確認待ち（末尾 `?`/`？` 等）、④子サブエージェント・`run_workflow` 子会話、⑤ユーザー明示抑止（「このチャットで続けて」等）を厳密に除外し、**真に作業・回答が完了した時点でのみ確認なしで自動バトンタッチを発動**できることを実証。

## 2. 改修内容 ＆ Zero-Net-Bloat 実測収支
- **完全自動バトンタッチ・ハーネス（[`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js)）**:
  - **`PreInvocation`（事前合流・バケット遷移分離）**: 25〜39 steps（`context_rot` バケット）ではディスク正本確認のみを注入し手動確認質問を抑止。閾値 `>= 40` steps（`auto_handoff` バケット・`ORG_GUARD_AUTO_HANDOFF_STEPS` で変更可）へ初回遷移したターンでは25ステップ未満の経過でも即時発火し、作業・回答完了の最終ステップで確認なしに `memory_ctl.py handoff` を実行して `conversation://<new_id>` リンクを添える自動実行モードを注入。`run_workflow` 子会話（`finish` 未呼出ケース含むプロンプト署名・先頭 `SYSTEM_MESSAGE`）や会話内の過去ターン抑止（Opt-out 永続化）も `PreInvocation`・`Stop` 双方で厳密に除外。
  - **`Stop`（決定論的セーフティネット）**: ターン途中に 40 steps を突破した場合や `PreInvocation` 未発火時でも、`handleStop` が `transcript.jsonl` と `handoff_state.json` を検査し、構文エラーゼロ・`fullyIdle !== false`・非サブエージェント/非ワークフロー子会話・待機/質問中断なし・抑止なし・未 handoff の条件を満たす完了時に `{ "decision": "continue" }` で自動バトンタッチを強制完遂させる（`autohandoff_<convKey>.json` デバウンスにより無限ループを完全防止）。
- **Google Drive 正本ルート解決・モデル自動継承・子会話保護（[`memory_ctl.py`](../../.agents/scripts/memory_ctl.py)）**:
  - `~/.local/bin/memory_ctl.py`（実ファイルコピー）から実行された際もローカル `$HOME` へ誤出力せず、`AGY_REPO_ROOT` ➔ スクリプト階層 ➔ `cwd` 親階層 ➔ `touched_files`/`read_files` 実在ワークスペース接頭辞 ➔ Win/Mac Google Drive 既定パスの順で Google Drive 正本リポジトリを解決するよう `detect_repo_root()` を強化。
  - `transcript.jsonl` の直近モデル（スラグIDおよび `<USER_SETTINGS_CHANGE>` 表示名の正規化、`Orchestrator (Carbon/Neon/Argon)` 対応）を `CreateConversation` の `model` へ自動継承し、万一未知モデルでエラーが返った場合は `"pro"` へ自動フォールバックリトライする機構を実装。
  - `GetConversation` で `parentConversationId`（または異なる `rootConversationId`）を持つ子会話からの誤 `handoff` を自動スキップ（`--allow-child` 未指定時）。
  - `new_conversation_uri`（`conversation://<id>`）出力と `handoff_state.json` マーカー記録を追加。
- **スキル・リファレンス同期 ＆ Tier 0 外部レーダー更新**:
  - [`coo-orchestrator/SKILL.md`](../../.agents/skills/coo-orchestrator/SKILL.md)（`3,968 B < 4,000 B`）、[`model_routing.md`](../../.agents/skills/coo-orchestrator/references/model_routing.md)（`4,371 B`）、[`obsidian/SKILL.md`](../../.agents/skills/obsidian/SKILL.md)（`3,528 B < 4,000 B`）を40ステップ完了時の確認なし自動バトンタッチ仕様へ更新。
  - [`upstream_state.json`](../state/upstream_state.json) を最新実測値（ローカル `agy` `1.5.28` ➔ `1.5.29`、`llms.txt` 177 URL、全20モデル差分なし）へ更新。
- **コンテキスト予算（[`verify_org.py --json`](../../07_QA_Dept/scripts/verify_org.py) 実測）**:
  - **常時有効ルール合算（11ファイル）**: **`18,691 B`（`5,042 tokens`）［増減 `±0 B`］**
  - **常時ロード組織スキル Frontmatter（30スキル）**: **`4,284 B`［増減 `±0 B`］**
  - **有効プラグイン合算 Frontmatter（3コア維持・13既定OFF）**: **`1,054 B`（総有効 Frontmatter `5,338 B`）［増減 `±0 B`］**
  - **常駐 MCP サーバー**: **`1` サーバー維持［増減 `±0`］**

## 3. 検証結果
- `node --check .agents/plugins/global-master-rules/scripts/org_guard.js`: **`OK`**
- `python .agents/scripts/test_memory_handoff.py -v`: **`7/7 PASS`**（`~/.local/bin/` コピー実行時の Google Drive ワークスペース解決・モデル自動継承・400時 `pro` フォールバック・子会話自動スキップ・Tier-4隔離遮断・`handoff_state.json` 生成）
- `python 05_System_Evolution_Dept/scripts/eval_harness.py`: **`128/128 PASS`**（既存113件＋`Stop`/`PreInvocation` 自動バトンタッチ発火・バケット遷移即時発火・2回目デバウンス・`fullyIdle: false` 保留・サブエージェント待機保留・質問待ち保留・子サブエージェント除外・`finish` 未呼出 `run_workflow` 子会話除外・完了マーカー除外・複数ターン抑止永続化の15件追加）
- `python 07_QA_Dept/scripts/verify_org.py --json`: **`PASS`（`errors: 0 / warnings: 0`, `eval_harness_passed: true`）**

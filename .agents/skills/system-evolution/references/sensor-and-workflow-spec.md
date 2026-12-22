# 4軸決定論的センサー ＆ Deep 監査ワークフロー仕様

## 1. Step 1 センサーコマンド一覧（PSリダイレクト禁止・`--out` 使用）
```powershell
python 05_System_Evolution_Dept/scripts/check_upstream_radar.py --strict [--models-json <file_or_json>] [--update-state] [--out <path>]
python .agents/scripts/ai_capability_radar.py scan [--save-snapshot] [--out <path>]
python .agents/scripts/design_radar.py crawl-jp --limit-per-source 3 --strict [--out <path>]
python 05_System_Evolution_Dept/scripts/mine_trajectories.py --days 14 --dormant-days 30 [--emit-eval-candidates <path>] [--out <path>]
python 07_QA_Dept/scripts/verify_org.py --json [--out <path>]
python 07_QA_Dept/scripts/verify_all_projects.py --json
```
- **監視対象（Upstream Radar & AI Capability Radar）**:
  - `https://antigravity.google/llms.txt` ＆ `https://antigravity.google/docs/changelog.md`
  - **`https://blog.google/` 厳選6特化RSS ＋ `https://deepmind.google/blog/rss.xml` 公式RSS（計7フィード）**（`developers-tools` / `gemini` / `google-labs` / `google-deepmind` / `deepmind_google` / `workspace` / `ads-commerce`）：gzip自動展開・URL＆タイトル正規化クロスドメイン重複排除 ＋ **二重ノイズフィルタ**（PR・季節トレンド・事例コラム遮断 × 当組織スキル領域シグナル一致必須）により高シグナル記事のみを `matched_skills`・`signal_score` 付きで抽出
  - `https://developers.googleblog.com/rss/`（Google Developers Blog 最新15件・新規記事差分）
  - `https://dl.google.com/workspace-cli/windows/gwscli.exe`（ETag更新）＆ `README.md`（`*mcp.googleapis.com` エンドポイント差分）
  - Gemini API `v1beta/models`（Nano Banana / Omni / Veo / TTS / Transcribe / Live / Lyria / Gemini 4）・PyPI `google-genai`・`notebook.googleapis.com` Discovery
  - ローカル `agy` / `gwscli` バージョン・内蔵スキル一覧・インストール済みプラグイン・`swarm(action="models", all=true)` 差分
- **却下台帳照会**: `05_System_Evolution_Dept/state/rejected_proposals.json` を確認し、`revisit_when` 未達の却下案は再提案しない。

## 2. Step 2 Deep 監査ワークフロー（`deep_evolution_audit.py`）
`run_workflow(ScriptPath=".../05_System_Evolution_Dept/workflows/deep_evolution_audit.py", Args={"sensor_summary": {...}, "rejected_proposals": [...]})` で以下を実行する：
1. **Axis 1**: AGY公式・**`deepmind.google` / `blog.google` 高シグナル記事（`matched_skills` 連動の貪欲な技術取り込み）**・Google Developers Blog・Google Workspace公式エコシステム（`gwscli` / `*mcp.googleapis.com` / 公式プラグイン）の新機能採用と Native Supersession（自前回避策の代替・削除機会）。
2. **Axis 2**: Anthropic Claude Code 最新ハーネス設計（Lifecycle Hooks・Context Rot防止・不変テスト境界）。
3. **Axis 3**: Cursor / OpenAI Codex CLI ハーネス手法（Map & Gates・決定論的バックプレッシャー・回帰Evals）。
4. **Axis 4**: JIN 内部軌跡マイニング（エラー頻発ホットスポット・QA FAIL主因・休眠/肥大スキル分析）。
- **Synthesizer**: 常時有効ルール合算 `<= 38,500 B`（`12,000 tokens` 目安）の **Zero-Net-Bloat 原則** で最大5件に厳選する。

## 3. Unattended Radar モード仕様
`/automation` 定期バックグラウンド起動時（App `v2.38.0+` は `Same conversation each run` 推奨）は完全読み取り専用とし、コード・ルール編集や `git push` を一切行わず `05_System_Evolution_Dept/evolution_logs/radar_[YYYYMMDD].md` のみ出力して終了する。

## 4. 進化ログ標準フォーマット（`05_System_Evolution_Dept/evolution_logs/`）
```markdown
# 組織自律進化・監査レポート（[YYYYMMDD]）
- **監査対象**: 4軸センサー（AGY公式・競合・内部軌跡・容量/回帰テスト）
- **判定ステータス**: `[UPDATED: 改善実施]` / `[PROPOSED: 承認待ち]` / `[OPTIMAL: 変更なし]`
### 1. 外部差分 ＆ 内部軌跡マイニング結果
### 2. 機械監査（`verify_org.py` / `eval_harness.py`）・コンテキスト予算結果
### 3. 改善アクション / 減算候補（Tier分類・変更ファイル・トークン増減）
```

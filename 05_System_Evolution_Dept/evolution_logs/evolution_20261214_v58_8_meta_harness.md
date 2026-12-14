# 組織自律進化・監査レポート（20261214）

- **監査対象**: 4軸センサー（AGY公式・競合・内部軌跡・容量/回帰テスト）＋ `/design-system` 重点精査
- **判定ステータス**: `[UPDATED: 改善実施]`（Tier 0 ＋ 提案1〜5 オーナー全件承認適用 / `v58.8`）

---

### 1. 外部差分 ＆ 内部軌跡マイニング結果
- **Axis 1（外部公式レーダー）**: ローカル `agy 1.5.30` / App `v2.40.0` / CLI `v1.5.16` / SDK `v0.1.24` / `gwscli 1.0.6.1026726559` / 利用可能 20 モデル差分なし。`antigravity.google/llms.txt` に新規 2 URL（`https://antigravity.google/api/marketplace`, `https://antigravity.google/docs/llms.txt`）追加を検出し、[`upstream_state.json`](../state/upstream_state.json) を更新。AGY v2.40.0 のユーザー `PreToolUse` fail-open 仕様（未捕捉例外・不正JSON時）および内蔵サイドパネルブラウザ標準化を確認。
- **Axis 2 & 3（Claude Code / Cursor / Codex ハーネス比較）**: ユーザーフック fail-open 環境下での `exit 0 + {"decision":"deny"}` Fail-Closed 防衛、`PreToolUse` `overwrite` による相対パスゼロリトライ自己回復、および組版・デザイン規約の決定論的プリフライトへの落とし込みを抽出。
- **Axis 4（内部軌跡 14日・148会話・13,182 steps ＆ 実機衛生監査）**:
  - `qa-verifier` 初回合格率 `68.1%`（32 PASS / 15 FAIL）：番組表等の表 `rowspan` 結合枠への水平罫線貫通・列数ズレ空白枠、および Editorial Anti-Slop 基準の事前未計測を確認。
  - ツール失敗上位：`nonzero_exit_1`（121件：`iidajob.com`・`kumashiro.co.jp` 2本・`kumashiro-housing.com` 計4本の `wp-remote*.bat` における固定 `php.exe` / `wp-cli.phar` パス破損を実測確認）、`file_not_found`（92件）、`other_tool_error`（39件：相対パスによる `path is not absolute`・Artifact境界エラー）、`timeout_or_canceled_hang`（17件：`chrome_devtools` 承認待ち60秒タイムアウト）。
  - 実機スキル汚染：`~/.gemini/config/skills/` に Google Drive 競合コピー `gemini-video (1)`・`obsidian (1)` が残存して `<skills>` カタログに誤マウントされていた事象を発見。休眠スキル（30日起動0回）は `krpano`・`pano2vr` の2件。

---

### 2. 機械監査（`verify_org.py` / `eval_harness.py`）・コンテキスト予算結果
- **[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py)**: **`PASS`**（2サイクル連続 `0 errors / 0 warnings`）
  - 常時有効ルール合算（11ファイル）: `19,237 B`（`5,196 tokens`）➔ **`19,107 B`（`5,161 tokens`）［`-130 B` / `-35 tokens` 純減］**（上限 `38,500 B` / `12,000 tokens` の半分以下を維持）
  - 有効 `<skills>` カタログ: `30` ➔ **`29` スキル**、Frontmatter 合算 `4,284 B` ➔ **`4,176 B`［`-108 B` 純減］**
  - 常駐 MCP サーバー数: **`1`**（`notebooklm-research` のみ維持）
  - 公式プラグイン検証（`agy plugin validate`）: 6/6 Valid
- **[`eval_harness.py`](../scripts/eval_harness.py)**: `154` ➔ **`168/168 PASS`**（2サイクル連続）
- **[`test_verifiers.py`](../scripts/test_verifiers.py)**: `11` ➔ **`15/15 PASS`**（2サイクル連続）
- **[`verify_all_projects.py`](../../07_QA_Dept/scripts/verify_all_projects.py)**: **`PASS`**（37案件監査・`critical: 0 / warnings: 0`）

---

### 3. 改善アクション / 減算候補（Tier分類・変更ファイル・トークン増減）
1. **`[Tier 0]` 外部レーダースナップショット＆リンク整合**: [`upstream_state.json`](../state/upstream_state.json)、[`INDEX.md`](../../04_Delivery_Dept/outputs/INDEX.md)、[`AICHANGELOG.md`](../../AICHANGELOG.md) を更新。
2. **`[Tier 1]` `design-system` 幾何検証器の表結合・罫線貫通検知 ＆ `--mode editorial` 定量 Anti-Slop ゲート**: [`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py) に HTML Table `rowspan`/`colspan` 2D占有マトリクス整合検査、結合枠への水平罫線貫通検知、および `--mode editorial`（ジャンプ率 `< 2.5x`・均等3列以上有枠角丸カード・画像アスペクト比歪み・`< 40%` 端スリット押し込みの機械検出）を追加し、[`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)（`3,845 B < 4,000 B`）・[`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md) を同期。
3. **`[Tier 1]` `org_guard.js` Fail-Closed 防衛・相対パス自動絶対化・Artifact境界検証**: [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) に変更系 `PreToolUse` の内部例外・破損JSON時の `exit 0 + deny` 保証、`read_file`/`write_file`/`edit_file` の相対パス `overwrite: { Path }` 自動絶対化、および `ArtifactMetadata` 境界事前ガードを実装。
4. **`[Tier 1]` 破損 `wp-remote*.bat` 4本ポータブル修復・`.sql.gz` 圧縮・横断監査強化**: `iidajob.com`・`kumashiro.co.jp`（2本）・`kumashiro-housing.com` の `wp-remote*.bat` を動的 `php.exe` / `wp-cli.phar` 解決へ統一（`wp-remote.bat core version` `7.1.5` × 2サイクル確認）、`shinshu-cyclocross.com/backups/` の非圧縮 `.sql` 2件を `.sql.gz` へ圧縮（`26.66 MB` ➔ `2.73 MB`、`SHA256` 一致検証済み）、[`verify_all_projects.py`](../../07_QA_Dept/scripts/verify_all_projects.py) に固定バイナリパス警告を追加し、[`avada-snippets-and-wpcli.md`](../../.agents/skills/wordpress-avada-maintenance/references/avada-snippets-and-wpcli.md) を更新。
5. **`[Tier 1]` Chrome DevTools 連続ハング防止サーキットブレーカー・子エージェント `browser` 事前遮断 ＆ スキル減算**: [`org_guard.js`](../../.agents/plugins/global-master-rules/scripts/org_guard.js) に120秒サーキットブレーカーと子サブエージェント `browser` 起動の事前 `deny` を追加し、[`coo-orchestrator/SKILL.md`](../../.agents/skills/coo-orchestrator/SKILL.md)（`3,926 B < 4,000 B`）・[`qa_and_autofix.md`](../../.agents/skills/coo-orchestrator/references/qa_and_autofix.md) をスリム化。
6. **`[Tier 2]` 休眠VRスキル（`krpano` + `pano2vr` ➔ `vr-tour`）統合・Google Drive 競合スキル自動パージ ＆ 常時ルール純減**: 単一 [`vr-tour/SKILL.md`](../../.agents/skills/vr-tour/SKILL.md)（`2,453 B <= 2,600 B`）＋ [`krpano-124.md`](../../.agents/skills/vr-tour/references/krpano-124.md)・[`pano2vr-8.md`](../../.agents/skills/vr-tour/references/pano2vr-8.md) へ統合（[`ptgui/SKILL.md`](../../.agents/skills/ptgui/SKILL.md) 同期・納品12ジャンル構造完全維持）。[`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) を正規スキルホワイトリスト浄化へ強化して実機 `gemini-video (1)`・`obsidian (1)` 等を自動パージし、[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py) に競合コピー検出を追加。併せて [`AGENTS.md`](../../AGENTS.md)・[`02_Creative_Dept/AGENTS.md`](../../02_Creative_Dept/AGENTS.md)・[`global-master-rules/rules/AGENTS.md`](../../.agents/plugins/global-master-rules/rules/AGENTS.md) の重複記述を圧縮し常時ルール **`-130 B` 純減**を達成。

---
name: obsidian
description: Obsidian Vault（3層記憶CLI・Markdown・Bases・Canvas・Knap）操作と知見還流。
---

# Obsidian 統合スキル (`/obsidian`)

Obsidian Vault（`G:\マイドライブ\obsidian`）を **3層外部記憶の Layer 2（構造化インデックス・確定知見グラフ）** として運用し、Flavored Markdown・Bases・JSON Canvas・Knap テンプレート操作を行うオンデマンド入口。

## 1. 標準アクセス経路（常時MCPゼロ・JIT CLI ＆ 直読）
常駐トークン削減のため `obsidian` MCP は常時オフ（Coreプロファイル）とし、以下の2手段で高速・型安全に操作する：
1. **構造化検索・案件想起・QA通過還流（`memory_ctl.py`）**:
   ```powershell
   # 登録案件一覧・対応NotebookLM ID確認
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py projects

   # 案件カルテ＋確定知見を上限4KB以内で高密度想起（会話冒頭）
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py lookup --project kiribayashi-cc --query "出来高"

   # Vault横断検索（タグ・フォルダ絞込対応）
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py search --query "キーワード" --limit 10

   # 独立QA PASS済みレポートの確定知見還流（--qa-status PASS 必須・Tier 4 隔離遮断）
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py writeback --project kiribayashi-cc --file <report.md> --title "タイトル" --qa-status PASS --sync-nb --dry-run

   # 長期チャットのGoogle Drive案件フォルダ外部記憶化（HANDOFF_latest.md <=3KB ＋ 軽量ログ）＆ 新チャット自動バトンタッチ（40ステップ超完了時はHookにより確認なし自動実行）
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py snapshot [--project-dir <Drive案件フォルダ>] [--note "確定事項"] [--next "次タスク"]
   python G:\マイドライブ\git\nobuyukitakahashi\.agents\scripts\memory_ctl.py handoff  [--project-dir <Drive案件フォルダ>] [--note "確定事項"] [--next "次タスク"]
   ```
2. **個別ノートの読み書き**: `read_file` / `edit_file` / `write_file` で `G:\マイドライブ\obsidian\...` を直接 UTF-8（BOMなし）で操作する。

## 2. リファレンス一覧（必要時のみロード）
- **Obsidian CLI（Vault操作・プラグイン開発）**: [`references/cli.md`](references/cli.md)
- **Obsidian Flavored Markdown（Wikilink・Callout・Property・Embed）**: [`references/markdown.md`](references/markdown.md)（詳細：[`CALLOUTS.md`](references/CALLOUTS.md) / [`EMBEDS.md`](references/EMBEDS.md) / [`PROPERTIES.md`](references/PROPERTIES.md)）
- **Obsidian Bases（`.base` DBビュー・フィルタ・数式）**: [`references/bases.md`](references/bases.md)（関数リファレンス：[`FUNCTIONS_REFERENCE.md`](references/FUNCTIONS_REFERENCE.md)）
- **JSON Canvas（`.canvas` マインドマップ・フロー図）**: [`references/json-canvas.md`](references/json-canvas.md)（サンプル：[`EXAMPLES.md`](references/EXAMPLES.md)）
- **Knap CLI（JSON/CSV・Defuddle からの Markdown 一括生成）**: [`references/knap.md`](references/knap.md)
- **Video Studio × Google Flow 動画企画連携**: [`../gemini-video/references/obsidian-flow-workflow.md`](../gemini-video/references/obsidian-flow-workflow.md)

---
name: obsidian
description: Obsidian Vault操作（CLI/Markdown/Bases/Canvas/Knapテンプレート）統合スキル。ノート編集・検索・図表・テンプレート変換時に使用。
---

# Obsidian 統合スキル (`/obsidian`)

Obsidian Vault 向けの CLI・Flavored Markdown・Bases・JSON Canvas・Knap テンプレート操作を統合管理するオンデマンド入口。用途に応じて該当リファレンスを読み込むこと。

## プリフライト注意（MCP エラー防止）
- `obsidian` MCP の `write_note` / `update_frontmatter` 呼び出し時は、`frontmatter` 引数へ **必ず JSON object（例：`{"tags": ["memo"]}`）** を渡すこと（真偽値や文字列を渡すと `frontmatter must be a JSON object` エラーになる）。

## リファレンス一覧
- **Obsidian CLI（Vault操作・プラグイン開発）**: [`references/cli.md`](references/cli.md)
- **Obsidian Flavored Markdown（Wikilink・Callout・Property・Embed）**: [`references/markdown.md`](references/markdown.md)（詳細：[`CALLOUTS.md`](references/CALLOUTS.md) / [`EMBEDS.md`](references/EMBEDS.md) / [`PROPERTIES.md`](references/PROPERTIES.md)）
- **Obsidian Bases（`.base` DBビュー・フィルタ・数式）**: [`references/bases.md`](references/bases.md)（関数リファレンス：[`FUNCTIONS_REFERENCE.md`](references/FUNCTIONS_REFERENCE.md)）
- **JSON Canvas（`.canvas` マインドマップ・フロー図）**: [`references/json-canvas.md`](references/json-canvas.md)（サンプル：[`EXAMPLES.md`](references/EXAMPLES.md)）
- **Knap CLI（JSON/CSV・Defuddle からの Markdown 一括生成）**: [`references/knap.md`](references/knap.md)
- **Video Studio × Google Flow 動画企画連携**: [`../gemini-video/references/obsidian-flow-workflow.md`](../gemini-video/references/obsidian-flow-workflow.md)（`Video_Studio/` ハブ・企画書・シナリオ・コンテ原案 ➔ `storyboard.json` コンパイル＆進捗自動還流）

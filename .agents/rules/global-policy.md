---
trigger: always_on
---
# 組織権限境界 ＆ ストレージ責務（Global Policy）

共通行動原則は [`.agents/plugins/global-master-rules/rules/AGENTS.md`](../plugins/global-master-rules/rules/AGENTS.md)、レーン・組織マップはルート [`AGENTS.md`](../../AGENTS.md) に一元委任し、本ファイルは権限境界のみを規定する。

## 1. ディレクトリ権限境界
- 各サブエージェントは自部署フォルダおよび明示された入出力先以外のファイルを作成・変更・削除してはならない。
- **ルール・スキル・基盤改訂特権**: `01`〜`04`・`06`・`07` による `AGENTS.md` / `.agents/` 改訂は禁止。**`05_System_Evolution_Dept`** のみが `00_COO` 管理下で自律改訂特権を持つ。
- **`07_QA_Dept`（`qa-verifier`）は完全読み取り専用**とし、書込ツール（`write_file` / `edit_file`）を付与しない。

## 2. Git / Google Drive 責務分離
- Git はルール・スクリプト・Markdown仕様書・台帳・軽量アセットを管理し、大容量メディア/バイナリ（`.mp4`/`.wav`/`.blend`/`.glb`/`.psd`/`.aep`/`.drp` 等）は `.gitignore` により Google Drive 同期へ委ねる。

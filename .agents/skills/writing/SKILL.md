---
name: writing
description: 記事・調査レポート・企画書・会議資料・仕様書・スタンドアロンHTMLの作成・校正スキル（/writing）。
---

# 📝 Writing & Documents 専任スキル (`/writing`)

## 1. ディレクトリ・命名規約
- **最終納品フォルダ名**: `YYYY-MM-DD_<対象名>_<テーマ>/`（日本語で中身がひと目で分かる表記を基本とする。例：`2026-11-29_イイダカイシャナビ_GA4分析/`）
- **最終納品ファイル名**: `YYYY-MM-DD_<対象名>_<内容要約>.md`（`output_` 接頭辞や英語羅列を避け、エクスプローラー／Googleドライブ上で即判別できる日本語名にする。例：`2026-11-29_イイダカイシャナビ_2026年4月-11月アクセス分析と今後の対策.md`）
- 最終納品先：`04_Delivery_Dept/outputs/writing/<案件サブフォルダ>/`（単一正本・[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md) の `5. Writing & Documents` を更新）
- 中間下書きが必要な場合のみ：`02_Creative_Dept/writing/drafts/<案件サブフォルダ>/` を使用（最終成果物の重複コピーは禁止）

## 2. 実行手順
1. **インプット把握**: `01_Research_Dept/reports/report_[テーマ名].md`（または直接要件）のファクト・数値・出典を確認。
2. **初稿執筆**: `01_Research_Dept/reports/` の事実・出典のみに基づき、文体は「です・ます」調（別指定優先）、構成は「タイトル ➔ リード文 ➔ 本文（H2/H3）➔ まとめ ➔ 出典」を基本として `drafts/<案件サブフォルダ>/` へ初稿を作成。
3. **セルフ校正 ＆ 組版・横断SSOT機械検収**: 誤字・表記ゆれ・ハルシネーション（未裏付け数値/事実の創作）を排除。Office実ファイル（`.xlsx`/`.docx`/`.pptx`）や既存PDFフォーム編集はAGY内蔵 `document_deliverables` スキル（数式強制・`read_file` 実描画検収）を併用する。スタンドアロンHTML / A4印刷組版PDF / SVG図版は [`design-system`](../design-system/SKILL.md) の該当1ジャンル（`genre-print.md` / `genre-web.md`；Web/HTML着手時は `python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語UI要件>"` も動的参照）を適用し、`qa-verifier` 提出前に `python 07_QA_Dept/scripts/verify_layout_geometry.py --input <html/svg> --mode print|web` および `python 07_QA_Dept/scripts/verify_deliverables.py <案件フォルダ>` を **`errors: 0`** で通過させる（スクショは [`qa_and_autofix.md`](../coo-orchestrator/references/qa_and_autofix.md) §1.4 のヘッドレス Edge/Chrome・代表3枚以下）。
4. **出力・納品**: 校正済み原稿は `drafts/<案件サブフォルダ>/` から後続工程（`03` / 条件付き `06` / `qa-verifier`）を経て `04_Delivery_Dept` が `outputs/writing/<案件サブフォルダ>/` へ単一正本格納・`INDEX.md` 更新（`final_outputs/` への重複複製は行わない）。

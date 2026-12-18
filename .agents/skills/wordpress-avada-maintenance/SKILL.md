---
name: wordpress-avada-maintenance
description: WordPress・Avada（Fusion Builder）・WP-CLI/SSH・UTF-8保守ランブック（/wordpress-avada-maintenance）。
---

# WordPress & Avada Maintenance Guide (`/wordpress-avada-maintenance`)

**Avada (7.x+)** ＆ **Fusion Builder** 保守・日時切替・検証標準（詳細は [`references/avada-snippets-and-wpcli.md`](references/avada-snippets-and-wpcli.md)）。

## 1. Fusion Builder 保守性 ＆ 安全デプロイ原則
1. **Builder 保守性**: 生HTML/CSS/JS直書きを避け、標準階層（`container`➔`row`➔`column`➔要素）・必須メタ4点（`_wp_page_template=100-width.php`, `fusion_builder_status=active`, `_fusion`, `_fusion_google_fonts`）・`hide_on_mobile` を維持。
2. **Preview-First ＆ 2層日時切替**: `noindex` 確認後に反映。未来日時公開は **WP-Cron ＋ `template_redirect` 0秒フォールバック** の2層構成（同リファレンス §2）。
3. **UTF-8 転送 ＆ キャッシュクリア順序【厳守】**: `scp` 前の stdin パイプは CP932 化けのため厳禁。UTF-8（BOMなし）保存 ➔ `scp`（`-o ConnectTimeout=15 -o BatchMode=yes`）➔ リモートファイル指定 `wp post update` を実行。反映後は **DB整合確認 ➔ `wp cache flush` ➔ `( new Fusion_Cache() )->reset_all_caches()`（Avada 7.16+ 非 static）➔ ページキャッシュパージ** の順で実行（同 §3.3）。
4. **タクソノミー ＆ `nav_menu` 保全【厳守】**: `wp_update_term_count_now()` / `_update_post_term_count()` のアドホック `wp eval` 呼び出し・タクソノミー関連テーブルへの直接 SQL 書き込みを禁止（同 §3.4）。再集計は公式 `wp term recount <taxonomy>` のみ使用し、更新前後で `term_id`/`tt_id` と `nav_menu` の `count`・項目数・割当を確認する。
5. **子テーマ・Git 同期**: `filemtime()` キャッシュバスティングと `widget_custom_html_content` の `do_shortcode` を確認し、着手前 `git pull --rebase`・完了後 `commit/push`。
6. **SANKOU! ＆ Web 標準（普段 0 B）**: UI構築・改修時は着手前に `python "$HOME/.local/bin/design_radar.py" study-sankou "<検索語>" --limit 3 --ingest` と `python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語>"`（刷新は `scan`）を実行（同 §5・[`genre-web.md`](../design-system/references/genre-web.md) §4、スライドは同 §5 適用）。

## 2. Web・CMS 4大検証義務（表層チェック禁止）
1. **深層ジオメトリ ＆ 最悪スクロール整列**: `.fusion-column-wrapper` 左右余白対称性、横溢れ（`scrollWidth <= clientWidth`）、単語切断・1文字落ち、フローティング要素と CTA/チップ同Y座標交差面積 `= 0` を確認。
2. **親テーマ・フレームワーク実ソース確認**: 実装前に親テーマ/プラグイン/Shadow DOM の `!important`・`@media`・イベント構造を読解。
3. **実 DOM / `getComputedStyle` ＆ 全件検証**: ヘッドレス実DOMで**メインメニュー全項目の有効出力**と `getComputedStyle` を確認し、JSON-LD/テンプレートは全公開レコード機械スキャンで残骸・欠損 `0件` を確認。
4. **マルチデバイス目視監査**: PC（`1920`/`1440px`）・Tablet（`768px`）・SP（`375`/`390px`）を撮影して `read_file` 監査（`qa-verifier` 投入は代表3枚以下）。**全画面でメインメニュー可視表示（SP時は展開後含む）必須とし、欠落・0件は即 `FAIL`**。

## 3. 保守運用ガバナンス
1. **即時応答 ＆ バックアップ範囲**: 挨拶時は裏で SSH/Git を走らせず即答。更新前は対象投稿＋`terms`/`term_taxonomy`/`term_relationships`/`options` の保全と整合を確認し、`backups/*.sql.gz` は5〜10世代保持で `.gitignore` 除外（生 `<iframe>`/`<script>` はショートコード化、リビジョン30世代）。
2. **実行・検証分離（`global-master-rules` §1・§5 準拠）**: 軽微修正を除き、調査（`research`/`research-dept`）➔ バックアップ＆実装（`creative-dept`）➔ 独立目視検収（読取専用 `qa-verifier`、§2準拠）を分離し、`PASS` まで完了報告しない。

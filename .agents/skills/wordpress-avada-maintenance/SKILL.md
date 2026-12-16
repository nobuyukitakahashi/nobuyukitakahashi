---
name: wordpress-avada-maintenance
description: WordPress・Avada（Fusion Builder）・WP-CLI/SSH・UTF-8保守ランブック（/wordpress-avada-maintenance）。
---

# WordPress & Avada Maintenance Guide (`/wordpress-avada-maintenance`)

**Avada Theme (7.x+)** ＆ **Fusion Builder** 採用サイトの保守・日時切替・検証標準（実装例・WP-CLI/SSH・Web標準参照は [`references/avada-snippets-and-wpcli.md`](references/avada-snippets-and-wpcli.md)）。

## 1. Fusion Builder 保守性 ＆ 安全デプロイ原則
1. **Back-End Builder 保守性**: 生HTML/インラインCSS/独自JS直書きを避け、標準階層（`container`➔`row`➔`column`➔要素）・必須メタ4点（`_wp_page_template=100-width.php`, `fusion_builder_status=active`, `_fusion`, `_fusion_google_fonts`）・`hide_on_mobile` を維持する。
2. **Preview-First ＆ 2層日時切替**: `noindex` 確認後に反映。未来日時公開は **WP-Cron ＋ `template_redirect` 0秒フォールバック** の2層構成とする（同リファレンス §2）。
3. **UTF-8 安全転送 ＆ SSH 規約【厳守】**: PowerShell stdin パイプ（`Get-Content ... | wp post update`）は CP932 文字化けのため厳禁。UTF-8（BOMなし）保存 ➔ `scp` 転送 ➔ リモートファイル指定 `wp post update` を実行（全 `ssh`/`scp` に `-o ConnectTimeout=15 -o BatchMode=yes` 必須）。更新後は `wp cache flush` と `( new Fusion_Cache() )->reset_all_caches()`（Avada 7.16+ 非 static）を実行する。
4. **子テーマ・Git 同期**: `filemtime()` キャッシュバスティングと `widget_custom_html_content` の `do_shortcode` を確認し、着手前 `git pull --rebase`・完了後 `commit/push` を行う。
5. **SANKOU! 必須事前研究 ＆ Web 標準参照（普段 0 B）**: サイト構築・画面/UIデザイン修正時（URL差替等の純データ保守を除く）は、**着手前に必ず `python "$HOME/.local/bin/design_radar.py" study-sankou "<slug/検索語>" --limit 3 --ingest` で SANKOU!（`https://sankoudesign.com/`）実サイト CSS DNA を研究**し、`python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語UI要件>"`（刷新は `scan`）を併用する（同リファレンス §5・[`genre-web.md`](../design-system/references/genre-web.md) §4）。またスライドショー構築・改修時は [`genre-web.md`](../design-system/references/genre-web.md) §5（Slider Revolution テンプレート学習 ＆ 引き算・脱枠内原則）を必ず適用する。

## 2. Web・CMS 4大検証義務（表層チェック禁止）
1. **深層ジオメトリ ＆ 最悪スクロール整列**: `.fusion-column-wrapper` 左右余白対称性、横溢れ（`scrollWidth <= clientWidth`）、単語切断・1文字落ち、および **フローティング要素と CTA/チップ同Y座標での交差面積 `= 0`** を確認。
2. **親テーマ・フレームワーク実ソース確認**: 実装前に親テーマ/プラグイン/Shadow DOM の `!important`・`@media`・イベント構造を読解する。
3. **実 DOM / `getComputedStyle` ＆ 全件検証**: ヘッドレス実DOMで確認し、テンプレートや JSON-LD は **全公開レコード機械スキャン** で旧メタ残骸・欠損 `0件` を確認。
4. **マルチデバイス目視監査**: PC（`1920`/`1440px`）・Tablet（`768px`）・SP（`375`/`390px`）を撮影して `read_file` 監査（`qa-verifier` 投入は代表3枚以下）。

## 3. 保守運用ガバナンス
1. **即時応答 ＆ デュアル保守**: 挨拶時は裏で SSH/Git を走らせず即答し、指示後に最新ライブ状態を取得（手動編集上書き防止、生 `<iframe>`/`<script>` のショートコード化、リビジョン30世代、`backups/*.sql.gz` は5〜10世代保持で `.gitignore` 除外）。
2. **実行・検証分離（`global-master-rules` §1・§5 準拠）**: 軽微修正を除き、調査（`research`/`research-dept`）➔ バックアップ＆実装（`creative-dept`）➔ 独立目視検収（読取専用 `qa-verifier`、§2準拠）を分離し、`PASS` まで完了報告しない。

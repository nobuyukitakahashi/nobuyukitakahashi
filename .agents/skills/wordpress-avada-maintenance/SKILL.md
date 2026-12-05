---
name: wordpress-avada-maintenance
description: WordPress・Avada（Fusion Builder）・WP-CLI/SSH・UTF-8保守ランブック（/wordpress-avada-maintenance）。
---

# WordPress & Avada Maintenance Guide (`/wordpress-avada-maintenance`)

**Avada Theme (7.x+)** ＆ **Fusion Builder** 採用 WordPress サイトの保守・改修・日時指定切替・検証ガバナンス標準。具体的な PHP スニペット・WP-CLI/SSH コマンド例は [`references/avada-snippets-and-wpcli.md`](references/avada-snippets-and-wpcli.md) を参照。

---

## 1. Fusion Builder 保守性・安全デプロイ原則
1. **Back-End Builder 保守性最優先**: 生 HTML / インライン CSS / 独自 JS の直書きを避け、管理画面の Fusion Builder で人間が編集可能な標準構造（`container` ➔ `row` ➔ `column` ➔ ネイティブ要素）と必須メタ（`_wp_page_template=100-width.php`, `fusion_builder_status=active`, `_fusion`）を維持する。PC/スマホ表示切替（`hide_on_mobile`）は双方の要素を必ず確認する。
2. **Preview-First ＆ 2層日時切替**: 本番ページを直接編集せず `noindex` プレビューページで確認後に反映する。未来日時の自動公開は **WP-Cron ＋ `template_redirect` 即時フォールバック** の2層構成で0秒切替を保証する（コード例：[`references/avada-snippets-and-wpcli.md`](references/avada-snippets-and-wpcli.md) §2）。
3. **Windows PowerShell 文字化け防止 ＆ SSH 安全規約【厳守】**:
   - **PowerShell 標準入力パイプ（`Get-Content ... | wp post update`）は CP932 文字化けを起こすため絶対禁止**。ローカルで UTF-8（BOMなし）保存 ➔ `scp` 転送 ➔ サーバー側ファイルパス指定で `wp post update` を実行する。
   - すべての `ssh` / `scp` に `-o ConnectTimeout=15 -o BatchMode=yes` を付与し、Heteml 等では明示 PHP パスを使用する。
   - 更新後は `wp cache flush` と `( new Fusion_Cache() )->reset_all_caches()`（Avada 7.16+ は非 static 呼び出し必須）を実行する。
4. **子テーマ・Git 同期**: `Avada-Child-Theme` で `filemtime()` キャッシュバスティングと `widget_custom_html_content` の `do_shortcode` フィルタを確認。着手前に `git pull --rebase`、完了後に意図した変更ファイルのみ `commit` / `push` する。

---

## 2. Web・フロントエンド・CMS 4大検証義務（表層チェック禁止）
UI・CSS・HTML・Avadaショートコード・構造化データ改修時は、以下の4項目をすべて満たしてから完了報告する：
1. **要素単位の深層ジオメトリ ＆ 最悪スクロール整列検証**: `documentElement.scrollWidth` だけでなく、内部ラッパー（`.fusion-column-wrapper` 等）の左右余白対称性（`left` と `viewportWidth - right`）、横スクロール溢れ（`el.scrollWidth <= el.clientWidth`）、単語途中切断・1文字落ち、および **フローティング要素と CTA/チップを同 Y 座標へスクロール整列した最悪位置での交差面積 `= 0`** を検証する。
2. **親テーマ・フレームワーク実装ソースの事前確認**: CSS上書きやフック実装前に、親テーマ/プラグイン/Shadow DOM の実ソースを検索読解し、`!important` や `@media` 指定・イベント構造を特定してから実装する。
3. **実ブラウザ DOM / `getComputedStyle` ＆ 全件データ品質検証**: ヘッドレスブラウザ上の実DOMと `getComputedStyle(el)` で適用結果を確認する。一括テンプレートや JSON-LD 構造化データ出力時は少数サンプルで済ませず **全公開対象レコードの機械スキャン** で誤抽出・旧メタ残骸・必須欠損 `0件` を確認する。
4. **マルチデバイス実画面スクリーンショットの `read_file` 目視監査**: PC（`1920px`/`1440px`）・タブレット（`768px`）・スマホ（`375px`/`390px`）＋必要に応じ中間幅を撮影し、`read_file` で視覚監査する（`qa-verifier` 投入時は1パスあたり代表3枚以下またはコンタクトシートに集約）。

---

## 3. 全 WordPress 保守サイト共通ガバナンス
1. **再開確認時の即時応答**: 「再開OK？」等の挨拶段階では裏で SSH/Git コマンドを走らせず即答し、具体的な指示後に `start-maint.ps1` / `fetch_pages.py` を実行する。
2. **デュアル保守4原則**: ①更新前に必ず最新ライブ状態を取得（手動編集の上書き防止）、②`<iframe>`/`<script>` は子テーマでショートコード化、③リビジョン30世代・必須メタ維持、④更新後キャッシュ一掃。
3. **5部門分離体制（`global-master-rules` §1・§5 統合）**: 軽微修正を除き、①統括 ➔ ②計画（`planner`, 読取専用） ➔ ③バックアップ（`backup-manager`） ➔ ④実装（`implementer`） ➔ ⑤独立目視検証（`visual-qa-verifier`＝`qa-verifier`, 読取専用・§2準拠）に分離し、着手前に担当・推奨LLM表を1回提示して `PASS` まで完了報告しない。
4. **バックアップ世代管理**: ローカル `backups/` の `.sql.gz` は直近5〜10世代保持とし `.gitignore` で除外する。

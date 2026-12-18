# WordPress & Avada: ショートコード・日時自動切替・WP-CLI/SSH 実装スニペット集

[`SKILL.md`](../SKILL.md) から分離した実装コード例・サーバーコマンド集。

---

## 1. Fusion Builder 標準ネスト構造 ＆ 必須メタ

```text
[fusion_builder_container]
  └── [fusion_builder_row]
        └── [fusion_builder_column]
              └── [elements: fusion_title, fusion_text, fusion_image, etc.]
```

WP-CLI や DB 操作で固定ページを作成・複製する際の必須 post meta 4点：
1. `_wp_page_template`: `100-width.php`（Avada フル幅レイアウト用）
2. `fusion_builder_status`: `active`（未設定だとプレーンテキスト扱いになる）
3. `_fusion`: ページ個別設定のシリアライズ配列（余白・ヘッダー・ページタイトルバー等）
4. `_fusion_google_fonts`: カスタム Google Fonts 定義配列

レスポンシブ表示制御属性：
- PC/タブレットのみ表示（スマホ非表示）：`hide_on_mobile="small-visibility"`
- スマホのみ表示：`hide_on_mobile="medium-visibility,large-visibility"`

---

## 2. プレビュー複製 ＆ 日時指定ゼロ遅延自動切替（2層方式）

### 2.1 プレビューページ noindex 設定
```bash
wp post meta update <preview_id> _yoast_wpseo_meta-robots-noindex 1
```

### 2.2 日時指定自動切替（WP-Cron ＋ `template_redirect` 即時フォールバック）
1. **Layer 1（WP-Cron 登録・UTCタイムスタンプ指定）**：
   ```bash
   wp cron event schedule <action_hook> <timestamp_utc>
   ```
2. **Layer 2（`functions.php` の `template_redirect` 0秒フォールバック）**：
   深夜0時ちょうどにアクセスが少なくても最初の訪問者の描画直前に確実に切り替える：
   ```php
   add_action( 'template_redirect', function() {
       if ( is_page( <live_id> ) && ! get_option( '<option_key>' ) ) {
           if ( time() >= <target_timestamp> ) {
               do_action( '<action_hook>' );
           }
       }
   } );
   ```

---

## 3. Windows UTF-8 安全転送 ＆ Heteml SSH / WP-CLI コマンド

### 3.1 SCP 転送 ＋ サーバー側ファイル指定更新（CP932文字化け完全防止）
```powershell
# 1. ローカルで UTF-8 (BOMなし) 保存後、タイムアウト付きで直接転送
scp -o ConnectTimeout=15 -o BatchMode=yes -P <port> local_file.html <user>@<host>:~/remote_file.html

# 2. リモート上のファイルを直接指定して更新（PowerShell stdin パイプ厳禁）
ssh -o ConnectTimeout=15 -o BatchMode=yes -p <port> <user>@<host> "/usr/local/bin/php8.3 ~/bin/wp-cli.phar --path=/path/to/wordpress post update <id> ~/remote_file.html"
```

### 3.2 Heteml / 共有サーバー上の WP-CLI ＆ ローカル `wp-remote.bat` ポータブル規約
- 非対話 SSH では `PATH` が制限されるため PHP バイナリ（例：`/usr/local/bin/php8.3`）と `wp-cli.phar` フルパスを明示する（ラッパースクリプトは純粋 LF 改行）。
- ローカル `wp-remote.bat` で `C:\Users\<name>\...` の固定パスを直書きすると複数 PC 間で `php.exe`（WinGet パッケージパス差異等）や `wp-cli.phar` 不在エラーになるため、必ず `where.exe php` ➔ `%LOCALAPPDATA%\Programs\php\php.exe` ➔ `%LOCALAPPDATA%\Microsoft\WinGet\Packages\PHP.PHP.*\php.exe` と `%USERPROFILE%\.local\bin\wp-cli.phar` を動的解決するポータブル形式（または `wp.ps1` 経由 SSH 実行）に統一する。
- `backups/` へ DB ダンプを保存する際は非圧縮 `.sql` を放置せず、即時 `.sql.gz` へロスレス圧縮して Google Drive 容量肥大を防ぐ。
- PowerShell から `@alias` を渡す際はスプラッティング防止のためシングルクォートで囲む：`wp '@alias'`。

### 3.3 Avada 7.16+（PHP 8.3）キャッシュクリア実行順序（5段階）
`Fusion_Cache::reset_all_caches()` は非 static インスタンスメソッドのため、必ずインスタンス化して呼ぶ（静的呼び出しは Fatal Error）。キャッシュクリアは以下の5段階順序を厳守する：
1. **DB・タクソノミー整合確認**：§3.4 の `nav_menu` 健全性チェック（`count`・項目数・ロケーション割当）を通過させる。
2. **オブジェクトキャッシュ**：`wp cache flush`
3. **Avada 動的CSS/Fusion キャッシュ**：`Fusion_Cache` リセット
4. **ページキャッシュパージ**：WP-Optimize 等のページキャッシュをパージする（導入時）。
5. **非キャッシュ実到達確認**：本番URLへの非キャッシュ取得で `HTTP 200 OK` とメインメニュー全項目の出力を確認する。

```bash
wp term list nav_menu --format=json
wp cache flush
wp eval 'if ( class_exists( "Fusion_Cache" ) ) { ( new Fusion_Cache() )->reset_all_caches(); }'
# WP-Optimize 等が有効な場合
wp wpo cache flush 2>/dev/null || true
```

### 3.4 タクソノミー / nav_menu 保全規約 ＆ 禁止パターン【厳守】

#### 1. `term_id` / `term_taxonomy_id` 混同事故のメカニズム
WordPress の `wp_update_term_count_now( $terms, $taxonomy )` や `_update_post_term_count()` 等の内部関数は引数に `term_id` ではなく **`term_taxonomy_id`** を要求する。`term_id` と `term_taxonomy_id` が異なる環境（例：`Main iidajob` で `term_id=28`, `term_taxonomy_id=38`）で `term_id` を誤って渡したり、PowerShell 二重クォート内の `$変数` 展開で空値/誤値が渡されると、`wp_term_taxonomy.count` が **`0` に上書き**されフロントからメインメニューが丸ごと消失する。

#### 2. 完全禁止パターン（3項目）
1. **アドホック `wp eval` によるカウント関数呼び出し禁止**：`wp_update_term_count_now()` / `wp_update_term_count()` / `_update_post_term_count()` / `_update_generic_term_count()` / `wp_defer_term_counting()` 等をアドホック `wp eval` から直接呼ぶことを禁止する。
2. **タクソノミー関連テーブルへの直接書き込み SQL 禁止**：`wp_term_taxonomy` / `wp_terms` / `wp_term_relationships` / `wp_termmeta`（`wp_` は環境別プレフィックス）への直接 `UPDATE` / `DELETE` / `INSERT` / `REPLACE` を禁止する。
3. **二重クォート内 `$変数` インライン渡し禁止**：PowerShell / `wp-remote.bat` / SSH の二重クォート内で `$変数` を含むインライン PHP/SQL を渡すことを禁止する。

#### 3. 公式 WP-CLI 事前確認 ＆ `nav_menu` 健全性チェック（更新前後）
- 更新前の対象確認（`term_id`・`term_taxonomy_id` 両方と `post_type` を確認）：
  ```bash
  wp term list <taxonomy> --format=json
  wp post get <id> --fields=ID,post_type,post_status,post_title
  ```
- 更新前後の `nav_menu` 健全性チェック：
  ```bash
  wp term list nav_menu --format=json
  wp menu list --format=json
  wp menu item list <menu_term_id> --format=json
  wp menu location list --format=json
  ```

#### 4. `wp db prefix` ベース読み取り専用 SQL 照合
厳密照合が必要な場合は、UTF-8 `.sql` を `scp` 転送または SSH 単一クォートで読み取り専用 `SELECT` のみを実行する（プレフィックスは `wp db prefix` の出力に合わせて置換）：
```sql
SELECT t.term_id, tt.term_taxonomy_id, t.name, tt.count AS stored_count,
       COUNT(tr.object_id) AS rel_count,
       SUM(CASE WHEN p.post_status = 'publish' THEN 1 ELSE 0 END) AS published_items
FROM wp_terms t
JOIN wp_term_taxonomy tt ON tt.term_id = t.term_id AND tt.taxonomy = 'nav_menu'
LEFT JOIN wp_term_relationships tr ON tr.term_taxonomy_id = tt.term_taxonomy_id
LEFT JOIN wp_posts p ON p.ID = tr.object_id AND p.post_type = 'nav_menu_item'
GROUP BY t.term_id, tt.term_taxonomy_id, t.name, tt.count;
```
`stored_count = rel_count = published_items` の3値一致を確認する。

#### 5. 緊急復旧手順
- `count` のみ不整合時は直接 SQL `UPDATE` 禁止。公式 WP-CLI で再集計 ➔ §3.3 キャッシュクリア ➔ 健全性チェックで復旧する：
  ```bash
  wp term recount nav_menu
  ```
- リレーション（`term_relationships` 等）が破損している場合は `backups/*.sql.gz` から対象テーブルまたはフルDBを復元し、§3.3 と健全性チェックで復旧を確認する。

---

## 4. 子テーマ `functions.php` 定石スニペット

- **Custom HTML ウィジェット内のショートコード展開有効化**（生の `<iframe>`/`<script>` を子テーマショートコードへ移設した際に必須）：
  ```php
  if ( ! has_filter( 'widget_custom_html_content', 'do_shortcode' ) ) {
      add_filter( 'widget_custom_html_content', 'do_shortcode' );
  }
  ```
- **タイムゾーン整合**：日時判定には `time()` と UTC タイムスタンプの比較、または WordPress 設定タイムゾーン（`Asia/Tokyo`）に従う `current_time( 'timestamp' )` / `wp_date()` を使用する。
- **子テーマ CSS キャッシュバスティング**：`fusion-dynamic-css` または `avada-stylesheet` を依存配列に指定し、`filemtime()` をバージョン引数に渡す。

---

## 5. Modern Web Guidance 動的参照（普段 0 トークン・Web更新/保守時オンデマンド実行）

`modern-web-guidance-plugin` は普段の `<skills>` 消費を **`0 B`** に保つため既定 `disabled` に隔離し、Web サイトの HTML/CSS/JS コンポーネント作成・改修・モダナイズ時のみローカル SSD キャッシュ経由の `~/.local/bin/web_guidance.py`（全ワークスペース共通）を動的実行する。

```powershell
# 1. 新規UI・HTML/CSS/JS改修の着手前（2〜5語の英語UI機能名で一括検索＋ガイド取得）
python "$HOME/.local/bin/web_guidance.py" brief "responsive data table" "light dismiss dialog" --out web_brief.md

# 2. 既存サイト（静的HTML / 子テーマCSS・JS）の旧パターン監査（広域モダナイズ依頼時のみ）
python "$HOME/.local/bin/web_guidance.py" scan ./pages --out legacy_scan.json

# 3. 個別検索・取得（フレームワーク名を含めず、機能単位で検索）
python "$HOME/.local/bin/web_guidance.py" search "site navigation bar" "form validation"
python "$HOME/.local/bin/web_guidance.py" retrieve navbar,forms --out guides.md
```

- **Avada 共存原則**：Avada 固定ページ本体では Fusion Builder 標準階層（§1）を優先し、ショートコード出力・カスタム表・モーダル・LP・静的サイト（`castvision.net` / `iidacable.com` 等）の HTML/CSS/JS 設計に Baseline Widely Available パターン＋必須フォールバックを適用する。
- **フルプラグイン一時切替（任意）**：専用フロントエンド開発セッションでプラグイン自体を ON にしたい場合のみ `python "$HOME/.local/bin/web_guidance.py" plugin-on`（終了後は `plugin-off`、または次回 `/pc-env-sync` で自動 OFF 復帰）。

---

## 6. 保守バックアップ範囲 ＆ リリース前ナビゲーション QA 基準

### 6.1 バックアップ必須テーブル（4+1）
DB 更新作業前には、更新対象（`posts` / `postmeta` 等）に加え、タクソノミー・ナビ保全のため以下の 4+1 テーブル（またはフルDB `backups/*.sql.gz`）を必ず保全・スナップショット確認する：
1. `wp_terms`
2. `wp_term_taxonomy`
3. `wp_term_relationships`
4. `wp_termmeta`
5. `+1`: `wp_options`（`nav_menu_locations`・`theme_mods_*` 含む）

### 6.2 プレビュー ➔ 本番反映ガード
- プレビューページの更新・本番切替時、`wp_options` の `nav_menu_locations` やタクソノミー関連テーブル（`terms` / `term_taxonomy` / `term_relationships` / `termmeta`）を無断上書きしない。
- 本番反映直後に §3.4 健全性チェックと §3.3 キャッシュクリア5段階を完了させてから QA へ引き継ぐ。

### 6.3 PC / Tablet / SP 目視・DOM 必須 `FAIL` ゲート
更新種別に関わらず、トップページ（`/`）＋更新対象ページで以下を必須検証し、1項目でも欠ければ即 `FAIL` とする：
- **PC（`1440px` / `1920px`）**：メインナビゲーション（例：`nav.fusion-main-menu`）が可視表示され、全メニュー項目が有効な `href`・描画サイズ `> 0` で出力され、`read_file` 目視で欠落・崩れがないこと。
- **Tablet（`768px`） / SP（`375px` / `390px`）**：レスポンシブ仕様に応じ、通常時は全項目表示、モバイル切替時はモバイルメニューボタン（`.fusion-mobile-menu-icons` 等）が可視であり、展開時（`.fusion-mobile-nav-holder` 等）または DOM 上で全項目の有効リンクが存在し、目視で欠落・操作不能がないこと。

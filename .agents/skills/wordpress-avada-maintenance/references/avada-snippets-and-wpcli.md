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

### 3.3 Avada 7.16+（PHP 8.3）キャッシュクリア
`Fusion_Cache::reset_all_caches()` は非 static インスタンスメソッドのため、必ずインスタンス化して呼ぶ（静的呼び出しは Fatal Error）：
```bash
wp cache flush
wp eval 'if ( class_exists( "Fusion_Cache" ) ) { ( new Fusion_Cache() )->reset_all_caches(); }'
```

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

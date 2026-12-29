# Design System パイプライン詳細コマンド・自己改善8原則 ＆ 5軸審美ルーブリック

[`SKILL.md`](../SKILL.md) から分離した、全ビジュアル・UI・映像共通のデザイン自己改善8原則（Anti-Slop ＆ 脱・凡庸デザイン規約）、Phase 1〜4 の動的プリフライト CLI 引数・検収ルーブリック・Taste Ledger 還流仕様の単一正本です。

---

## 0. デザイン自己改善8原則（Anti-Slop ＆ 脱・凡庸デザイン強制規約：全ビジュアル/映像共通正本）

LLM特有の「座標チェックリスト化・足し算装飾・枠押し込み・タイポ画一化・商業テンプレ収束・手書きSVGクリップアート化・言葉だけの模倣・和文タイポ崩れ」を構造的に防ぐため、制作・監査の全工程で以下8つの定量ルールを強制する。

| 原則 | 対象弱点 | 強制ルール・定量キャップ |
| :--- | :--- | :--- |
| **1. 視覚先決の2段階制作** | 座標チェックリスト病 | HTML/CSS/JSX等の実装前に、**余白率（目標 `35〜50%`）** と **視線導線（Z/F/中央集中）** のみを定めた低要素の静止画ラフ（1号機/代表1フレーム）を1枚生成し、実画像目視（`read_file`）で空間バランスを確定してから本実装する。 |
| **2. 強制「減算パス」＋装飾キャップ** | 足し算装飾病 | 初稿完成後に「削っても意味が通じる要素をすべて消す」減算パスを必ず1回実施する。**1画面・1カットの装飾レイヤー上限は最大2個**。背景の透かし英字（例：`CALL NOW` 等）・上下飾り帯・多重境界線・過剰ドロップシャドウは**原則禁止**（残す場合は必然性を1行明記）。 |
| **3. 素材アスペクト保護ルール** | 素材の枠押し込み病 | 写真・支給素材・ロゴ投入時は **元比率のまま全幅（`100%`）または画面面積・幅の `60%` 以上** をデフォルトとする。横長写真を **`40%` 未満の端スリット枠へ押し込む行為や縦長強制トリミングは禁止**（演出上やむを得ない場合は事前ユーザー確認必須）。 |
| **4. タイポ階層トークン強制** | タイポ画一化病 | 全テキストを極太・斜体・帯乗せ・影付きにする画一処理（チラシ化）を禁止し、以下3階層を固定トークンで分離する：<br>・**`Hero`**: `Black/ExtraBold`・最大サイズ・主役1箇所のみ<br>・**`Sub`**: `Medium〜Bold`・中〜小サイズ・広めトラッキング（`+0.06〜0.14em`）<br>・**`Caption`**: `Regular`・非斜体・影/帯なし<br>さらに **「帯（背景プレート）に乗せる文字は1カット/1セクション最大1行」** とする。 |
| **5. リファレンスDNA数値抽出＋美的QA減点ゲート** | 平均テンプレ収束病 | 制作前にプロの参考映像・作例（または `design_radar.py` 取得例）から **①余白率、②色面積比（基準 `70:25:5`＝ベース:メイン:アクセント）、③装飾数** の3値を数値抽出して設計仕様へ明記する。検収では下記 §3 の美的減点即 `FAIL` ゲートを適用する。 |
| **6. 手計算インラインSVGイラスト全面禁止** | 素人図形・クリップアート化病 | LLMが `<svg>` 座標を手計算して人物・建物・風景・パステル挿絵を描くことを**全面禁止**する。挿絵・メインイラストは必ず `banana_image.py`（`--style-profile banana-dense --thinking-level high --transparent --no-embedded-text --hex-color`）でプロ品質・統一タッチの画像を生成し `read_file` 目視合格させるか、支給実写写真を使用する。インラインSVGは「公式ロゴ原本無改変・極小UIアイコン `<=24px`・単純幾何線/矢印」のみ許可。 |
| **7. 参考サイト実画面スクショ＆DOM実測並置義務** | 記憶・言語連想の劣化模倣病 | ユーザー指定の参考サイト／コピー元がある場合、言語要約だけで実装せず、必ず Headless ブラウザまたは `design_radar.py inspect-url` で本家の**実画面スクショ＋実DOM数値（ロゴ幅・見出し幅・`fontSize`/`letterSpacing`/`lineHeight`・セクション余白・色面積・イラスト画風）**を取得し、`read_file` で直接目視してから設計する。検収時も本家スクショと並置比較する。 |
| **8. 和文タイポ精密ロック ＆ 目視前完了禁止** | 文字詰め崩れ・QA素通り病 | ロゴと直下メインコピーの基準幅・左軸を全ブレークポイントで同期（幅誤差 `<= 2px`・左端誤差 `<= 1.5px`）、極太和文（`weight >= 800`）での `"palt" 1` × 負の `letter-spacing` 重複潰れ・ネガティブ `margin-left` 左端突き出し・和文1文字落ちを禁止する。また独立目視検収（`qa-verifier` / `visual-qa-verifier`）の `PASS` を得る前に本番配備を「完了」扱いしない。 |

---

## 1. Phase 1：Art Direction 動的プリフライト（`Gemini 4 Carbon (High)`）
- **Editorial / LP / ポスター / ブランド制作時**:
  ```powershell
  # 【サイト・LP構築/修正時は必須】SANKOU! (https://sankoudesign.com/) の該当カテゴリ/キーワードから実サイト CSS DNA を研究・登録
  python "$HOME/.local/bin/design_radar.py" study-sankou "<カテゴリslug または キーワード>" --limit 3 --ingest
  # コーパス鮮度更新（SANKOU!・I/O 3000・MUUUUU.ORG 掲載実サイトから計算済み CSS DNA を抽出）または参考URL直接計測
  python "$HOME/.local/bin/design_radar.py" crawl-jp --limit-per-source 4
  # ユーザー指定の参考サイトURLがある場合：実測 CSS DNA 抽出＋Stitch/Figma共通 DESIGN.md & design_spec.json 書き出し
  # python "$HOME/.local/bin/design_radar.py" inspect-url "<参考URL>" --ingest --strict
  # python "$HOME/.local/bin/design_radar.py" export-design-md --source "<参考URL または クエリ>" --out DESIGN.md --spec-out design_spec.json
  python "$HOME/.local/bin/design_radar.py" brief "<案件ジャンル・狙う質感>" --lane editorial
  ```
  実測 CSS DNA（`--font-display` / `--font-body` / 実pxジャンプ率 / 実HEXパレット / 角丸0px比率 / 非対称カラム比 / 余白率）・過去の高評価重み・禁止 Anti-Pattern を動的取得し、**Visual Anchor First**（参考画像または Nano Banana 3 `--svg-layers` / `--decompose-layers` 先行）で `design_spec.json`（および必要時 `DESIGN.md`）と表紙＋代表1頁（1号機）を設計し、Edge Headless PNG を目視確認して確定する。
- **Web 制作・更新時（デザイン・レイアウト・UI構築／修正）**:
  ```powershell
  python "$HOME/.local/bin/design_radar.py" study-sankou "<カテゴリslug または キーワード>" --limit 3 --ingest
  python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語UI要件>"
  ```
  SANKOU!（`https://sankoudesign.com/`）掲載実サイトの計算済み CSS DNA と Google 公式最新 HTML/CSS/JS ベストプラクティスを動的取得して組み込む。

## 2. Phase 2：機械幾何ゲート ＆ 参考サイト並置比較（`Gemini 4 Neon (High)`）
確定した1号機トークンで全頁・全図版を高速量産し、提出前に必ずジャンル対応モード（`print` / `web` / `editorial` / `diagram`）の機械監査で **`errors: 0`**（Print/Web/Editorial 全ブレークポイントの和文1文字落ち・見出し端数折れゼロ、大型手書きインラインSVG挿絵遮断、極太和文 `palt`×負字間潰れ・左端ネガティブマージン突き出し・ロックアップ軸ズレゼロ、WCAG AA コントラスト比、表 `rowspan` 2D列整合・結合枠罫線貫通ゼロ、Editorial ジャンプ率 `>= 2.5x`・均等有枠カード禁止・写真比率保護）まで自律修正する：
```powershell
python 07_QA_Dept/scripts/verify_layout_geometry.py --input <target.html_or_svg> --mode web
# Web / Editorial UIクラフト＆Anti-Slop決定論監査（Vercel Web Interface Guidelines / Rauno / Emil Kowalski <380ms・transition:all禁止・:focus-visible・Impeccable AI臭検知：LLMトークン0）
python "$HOME/.local/bin/design_radar.py" audit-craft <target.html_or_css> --strict
# 参考サイト（原則7）がある場合は本家と実DOM数値差分＋左右並置スクショを自動生成して目視検収
python "$HOME/.local/bin/design_radar.py" compare --ref "<参考URL_or_HTML>" --target <target.html> --out-dir ./qa_compare
```

## 3. Phase 3：5軸マルチモーダル審美ルーブリック（`qa-verifier` on `Gemini 4 Carbon (High)`）
機械計測 `0 errors` 通過後の代表レンダリング画像のみを `qa-verifier` へ渡し、各5点・25点満点（**全項目4点以上かつ合計21点以上で `PASS`**）で検収する：
1. **Hierarchy**（視線誘導・情報優先度）
2. **Whitespace**（余白設計・呼吸感）
3. **Precision**（文字詰め・整列・ノイズゼロ）
4. **Fitness**（媒体・目的に対する適合性）
5. **Tension ＆ Anti-Template**（脱・無難な枠収まり／ジャンプ率・非対称・切れ味。※Editorial レーンで均等カード枠羅列またはジャンプ率 `2.5x` 未満は即 `FAIL`）

### 美的減点ゲート（即 `FAIL` 条件：技術要件合格でも棄却）
以下のいずれかを実描画・実フレーム上で確認した場合、スコア合算や機械検証の成否にかかわらず一律 **`FAIL`** とする：
1. **過剰装飾**: 装飾レイヤーが1画面/1カットに3個以上、または必然性のない背景透かし英字・上下飾り帯・多重境界線が残存。
2. **素材の端押し込み・比率破壊**: 支給写真・ロゴを画面幅 `40%` 未満の端スリットへ押し込み、または不自然な縦長/非対称トリミングを実施（事前承認なし）。
3. **色数超過・比率破綻**: 基準色面積比（`70:25:5`）を著しく逸脱する多色乱用・汎用AIグラデ乱発。
4. **余白不足**: 要素詰め込みにより視覚的余白が明らかに不足（目標 `35〜50%` に対する圧迫感・息苦しさ）。
5. **タイポ画一化**: Hero/Sub/Caption のウェイト・サイズ差がなく全要素が極太・斜体・帯乗せ・影付き（または帯乗せ文字が1カット2行以上）。
6. **手計算インラインSVGイラスト残存**: 人物・建物・風景・パステル挿絵をコード直書きのプリミティブ `<svg>` で描画している、またはチャプター間でイラスト画風と実写仮写真が分断・`SAMPLE` 帯が主部に露出している。
7. **参考サイト並置未検証・空間比率乖離**: 指定参考サイトがあるのに実画面スクショ＆DOM実測の並置確認を行っていない、または本家比で余白・色数・密度・品格が明らかに劣化している。
8. **和文タイポ崩れ・ロックアップ幅不一致**: ロゴと直下メインコピーの基準幅・左軸が大きくズレている（誤差 `> 2px`）、極太和文での `"palt"` × 負トラッキングによる文字潰れ、ネガティブマージンによる左端突き出し、または和文1文字落ちが残存している。
9. **ショーケース案件の縦長LP・平面ベタ貼り退行**: ブランド・特設ショーケース提案で `100svh` 多層スライドショーUI（背景＋背面特大タイポ＋透過切り抜き前景＋四隅HUD＋時間差遷移＋1画面オーバーレイ統合）を適用すべき場面において、1枚ベタ写真×横並び文字の縦スクロールLPや単純フェード・色替え案へ退行している。

## 4. Phase 4：正本納品・記憶還流・Taste Ledger フィードバック（`Gemini 4 Hydrogen (Medium)`）
- `04_Delivery_Dept` 格納・`INDEX.md` 更新後、確定知見を還流：
  ```powershell
  python "$HOME/.local/bin/memory_ctl.py" writeback --qa-status PASS
  ```
- 審美評価とユーザーフィードバックを Taste Ledger へ記録し、次回以降のプリセット重みと Anti-Pattern を自動進化させる：
  ```powershell
  python "$HOME/.local/bin/design_radar.py" feedback --project <slug> --preset <preset> --tension <1-5> --overall <1-25>
  ```

---

## 5. 外部デザイン3プラグイン（Mobbin・Stitch Design・Figma）× `/design-system` 統合プロトコル

コンテキスト予算保護（Zero-Net-Bloat）のため、3プラグイン（計31スキル・`+16,970 B`）は **`design` プロファイル（既定12時間TTL付きJIT有効化）** で一括制御する：

```powershell
# デザイン制作セッション開始時（Mobbin + Stitch + Figma を一括ON・自動同期での勝手なOFFを抑止）
node .agents/skills/pc-env-sync/scripts/env_doctor.js plugin-profile design
# 非デザイン作業への復帰時（3プラグインを一括OFFにして毎ターン -16,970 B を即時回収 ※TTL期限切れ時も自動復帰）
node .agents/skills/pc-env-sync/scripts/env_doctor.js plugin-profile core
```

| 連携ツール | `/design-system` パイプライン内の役割と必須ゲート |
| :--- | :--- |
| **Mobbin**<br>（`best-practices` / `search` / `redesign-screen`） | **Phase 1（実在UI構造リサーチ）**：SaaS・アプリ・決済・オンボーディング等の画面設計時に `search_screens` / `search_flows` で実在出荷UIの根拠を収集する。日本語案件では必ず **`design_radar.py study-sankou`** の和文CSS DNAと掛け合わせ、欧文UI直訳の字詰まりを防ぐ（レポート出力時は `plain-writing` 準拠）。 |
| **Stitch Design**<br>（`design-md` / `explore-designs` / `code-to-design` / `design-critique` / `design-to-code`） | **Phase 1〜2（キャンバス複数案試作 ＆ コード化）**：`design_radar.py export-design-md --source "<URL_or_query>" --out DESIGN.md --spec-out design_spec.json` で国内実測DNAを `DESIGN.md` 化して Stitch へ適用し、複数レイアウト案・画面フロー・16:9スライドをライブ比較する。`design-to-code` でローカル実装した後は必ず **`verify_layout_geometry.py`**（手書きSVG遮断・和文1文字落ち・WCAG AA）を通過させる。 |
| **Figma**<br>（`figma-design-to-code` / `figma-use` / `figma-generate-design` / `figma-generate-library`） | **Phase 2（カンプ双方向実装）**：Figma URL からの実装時は `figma-design-to-code`（アニメーションは `figma-implement-motion`）を必読のうえ変数・Auto Layoutを取得し、生成コードに対して §0 の8原則（極太和文 `palt`×負字間禁止・ロックアップ軸同期・SVG挿絵禁止）と `verify_layout_geometry.py` を強制適用する。ローカルコードから Figma 画面・コンポーネント資産を書き出す際は必ず `figma-use` を先に読んでから `figma-generate-design` / `figma-generate-library` を実行する。 |

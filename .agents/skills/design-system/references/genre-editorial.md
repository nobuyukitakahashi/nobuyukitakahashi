# Genre E：エディトリアル・ブランド・LP・ポスター・高テンション表現規約（脱・安全枠収まり）

公文書・業務ダッシュボード（`genre-print.md` / `genre-web.md` の Utility レーン）とは意図的に分離した、**「切れ味・ダイナミズム・人間の審美眼に響く空間設計」** を実現するための表現レーン。固定化せず、`design_radar.py`（動的コーパス＋Taste Ledger）から着手時に最新トレンド構造を取得して進化させる。

---

## 1. Anti-Box ＆ Editorial Tension 6大鉄則（安全収まりバイアス打破）
1. **カード枠・角丸ボックスのデフォルト禁止**: 情報を枠線・角丸カードに閉じ込めない。区切りは **余白・タイポグラフィの対比・`1px` 極細罫線（Hairline）** のみで構成する。
2. **極端なジャンプ率（$4\text{x}$〜$8\text{x}$）**: 見出しと本文の落差を大胆に開ける（例：ディスプレイ見出し `clamp(52px, 8vw, 132px)` × `line-height: 0.94` × `letter-spacing: -0.03em` vs 本文 `14〜16px` × `line-height: 1.75`）。
3. **非対称グリッド強制**: `50:50` や `3等分均等カード` の羅列を禁止し、**`7:5` / `8:4` / `62:38`（黄金比）** の非対称カラムで視線の主役（Focal Point）を明確化する。
4. **Full-Bleed（裁ち落とし）＆ 意図的オーバーラップ**: 写真・ビジュアルを画面端まで突き抜けさせ、見出し文字や番号をビジュアル上へ **負のマージン／レイヤー重ね** で意図的に交差させる（安全マージン内にお行儀よく収めない）。
5. **大型ネガティブスペース（余白率 35〜45%）**: 空間を埋め尽くさず、「何もない大きな余白」と「高密度な主役」のコントラストで緊張感を作る。
6. **厳格な色数制限（2色＋鋭い1アクセント）**: 無難なパステル多用・汎用AIグラデーションを排し、高コントラストな地色＋墨/紙色＋エッジの効いたアクセント1色へ絞り込む。

---

## 2. 標準プリセット 3種（着手時に `design_radar.py brief` で最新重みを動的適用）

### Preset 1: `editorial-bold`（Web LP・ブランドサイト・プロモーション）
```css
:root {
  --font-display: "Syne", "Helvetica Neue", "Hiragino Kaku Gothic ProN", sans-serif;
  --font-body: "Inter", "Noto Sans JP", "Hiragino Sans", sans-serif;
  --bg-canvas: #0D0E11;          /* または #F5F3EE (Warm Paper) */
  --ink-primary: #F5F3EE;
  --ink-muted: #9CA3AF;
  --hairline: rgba(245, 243, 238, 0.22);
  --accent-edge: #FF4D2D;        /* 鋭い1点アクセント（案件ごとにHEX上書き） */
  --type-hero: clamp(52px, 8vw, 132px);
  --type-body: clamp(14px, 1.05vw, 16px);
  --grid-asym: minmax(0, 7fr) minmax(0, 5fr);
}
```

### Preset 2: `jp-magazine`（日本語エディトリアル・和文ブランド・ストーリーLP）
```css
:root {
  --font-display: "Shippori Mincho", "Yu Mincho", "Hiragino Mincho ProN", serif;
  --font-body: "Noto Sans JP", "Hiragino Sans", sans-serif;
  --bg-canvas: #F6F4EF;          /* 和紙系オフホワイト */
  --ink-primary: #141413;
  --ink-muted: #6B675E;
  --hairline: rgba(20, 20, 19, 0.18);
  --accent-edge: #B8332A;        /* 朱・藍など1色限定 */
  --type-hero: clamp(44px, 6.4vw, 96px);
  --vertical-accent: vertical-rl; /* 縦書き見出し/柱 × 横書き本文の異種リズム */
}
```

### Preset 3: `swiss-poster`（印刷ポスター・ブランド冊子・サムネイル・キービジュアル）
- **構成**: 12カラム極細罫線グリッド＋対角線の視線誘導＋特大ナンバリング/タイポ＋写真裁ち落とし（出血3mm）。
- **文字配置**: タイトルを枠外ギリギリまたは被写体の背面/前面にレイヤー合成（Nano Banana 3 `--decompose-layers` / `--svg-layers` と直結）。

### Preset 4: `fullscreen-showcase`（ブランド・番組/イベント特設サイト標準：`100svh` 多層スライドショーUI）
ブランド・特設サイトの構築および複数案提案時は、通常の縦スクロールLP（上部ナビ＋静止画＋縦積みセクションの色/書体着せ替え）を**原則禁止**し、Slider Revolution ハイエンドショーケース級の **`100svh`（1画面完結・`overflow: hidden`）フルスクリーン・スライドショーUI** で画面分割・遷移メカニクス自体が異なる構造案を提案する。
- **Z軸4層パララックス強制（1枚写真ベタ貼り禁止）**: `①背景空間（Ken Burns微動） ➔ ②背面特大タイポグラフィ/番号（被写体背後へ立体交差） ➔ ③透過切り抜き前景被写体（banana_image.py --transparent 等で文字手前へ突出しポインター/遷移で視差移動） ➔ ④四隅固定ミニマルHUD（公式ロゴ・導線・メタ・番号＆次スライドチラ見せ）`。
- **時間差ダイナミック遷移**: 単純 `opacity` フェード禁止。非対称スプリット（左右/上下逆方向カウンタースライド）・方向性 `clip-path` マスクワイプ・ホイール/ドラッグ/キーボード連動の3幕タイムライン（Zero-CLS `grid-area: 1/1`、`transform`/`opacity`/`clip-path` 限定、`prefers-reduced-motion` 対応）。
- **1画面情報統合**: 詳細・過去アーカイブ・協賛等を下へ縦積みせず、スライドステージ切替または1画面上に重なるオーバーレイドロワー／フィルムストリップでアクセスさせる。

---

## 3. Visual Anchor First ＆ 実測 CSS DNA 注入プロトコル（コード直書き禁止）
1. **日本語厳選ギャラリー（SANKOU! / I/O 3000 / MUUUUU.ORG）＆ 参考URLからの実測 CSS DNA 取得（普段0トークン）**:
   ```powershell
   # 【サイト構築・修正時必須】SANKOU! (https://sankoudesign.com/) の該当カテゴリslug または 検索語から実サイト CSS DNA を直接研究・登録
   python "$HOME/.local/bin/design_radar.py" study-sankou "<カテゴリslug または 検索語>" --limit 3 --ingest --strict
   # 必要時または週次更新：SANKOU!・I/O 3000・MUUUUU.ORG から実サイトを巡回し、Headless Edge/Chrome で計算済み CSS DNA を自動抽出
   python "$HOME/.local/bin/design_radar.py" crawl-jp --limit-per-source 4 --strict
   # ユーザー指定の参考サイトURLがある場合：そのサイトの実測 CSS DNA を直接抽出・コーパス登録
   python "$HOME/.local/bin/design_radar.py" inspect-url "<参考サイトURL>" --title "<案件参考>" --ingest --strict
   # 着手時必須：実測 CSS DNA トークン付き動的ブリーフを取得
   python "$HOME/.local/bin/design_radar.py" brief "<案件ジャンル・狙う質感>" --lane editorial --top 3
   ```
2. **ビジュアルアンカー先行 ＆ 多層分解（Nano Banana 3 × Google Flow Image Editor）**:
   - 取得した最新リファレンス構造を基に、まず **Nano Banana 3** で大胆な構図・重なりの「1号機ビジュアル」を生成する。
   - `fullscreen-showcase` 等の多層視差レイアウトでは `banana_image.py generate "<prompt>" -o hero.png --decompose-layers 4 --no-embedded-text`（3〜6枚のキャンバス位置揃え RGBA PNG レイヤー一括分解）または `--svg-layers` を活用し、Google Flow Web 新 Image Editor（最大5枚バッチ編集・Style Packs・ベクターSVG抽出）と併用して背景・背面タイポ・透過前景被写体を精密分離する。
3. **組版・実装 ＆ 出力0トークン視覚プレフライト（`Gemini Decision 2`）**:
   - 1号機ビジュアルの比率・ジャンプ率・重なりを基準に HTML/CSS/SVG/Adobe へ落とし込む。
   - 独立 `qa-verifier` 起動前に `python 07_QA_Dept/scripts/verify_deliverables.py <対象パス> --decision-preflight`（`gemini-decision-2`：出力トークン `0`・約 `300ms`）を実行し、3大即FAIL元凶（手書きSVG風チープ図版・`<40%` 端押し込み配置・1画面装飾過多）や複数テンプレート候補の適合度を事前スクリーニングして初回QA通過率を高める。
4. **5軸審美QA ＆ Taste Ledger 還流**: `qa-verifier` の第5軸（`Tension & Anti-Template`）で4点以上を確認し、完了後に `design_radar.py feedback` で評価を還流する。

---

## 4. 常時巡回リファレンスソース（週次自動更新対象）
- **Web・インタラクティブ**: `Siteinspire` / `Godly` / `Awwwards` / `Codrops`
- **日本語タイポ・和文余白**: `SANKOU!` / `MUUUUU.ORG` / `I/O 3000` / `81-web.com`
- **グラフィック・書体・組版**: `Fonts In Use` / `Are.na` / `BP&O` / `Behance`
- **プロダクトUI**: `Mobbin`（プラグイン連携可）

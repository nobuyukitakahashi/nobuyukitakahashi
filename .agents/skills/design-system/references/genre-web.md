# Genre W：Web LP・静的HTML・WordPress/Avada・ダッシュボード規約

## 1. ビューポート・リズム・タイポグラフィ絶対制約
- **3画面同時設計**: PC `1440×900` / Tablet `768×1024` / SP `390×844`。**SP横スクロール 1px 超過で即FAIL**。
- **8pxグリッド ＆ 垂直リズム**: コンポーネント内側 `16/24/32px`、セクション間余白 `clamp(48px, 7vw, 104px)`。
- **フルードタイポ**: 本文 `clamp(15px, 1.1vw, 16px)` / `line-height: 1.75` / 最大行長 `68ch`（日本語34〜42字）。H1 `clamp(28px, 3.6vw, 48px)`。
- **視線リズム変化**: 3カラム均等カードの2セクション連続を禁止し、「ヒーロー（1焦点＋主CTA1つ）➔ 数値帯 ➔ 非対称2カラム ➔ 比較表/図版 ➔ FAQ/CTA」と変化をつける。

## 2. 標準プリセット CSS トークン（`web-dashboard`）
```css
:root {
  --font-ui: "BIZ UDPGothic", "Inter", "Hiragino Sans", sans-serif;
  --surface-0: #FFFFFF;
  --surface-1: #F8FAFC;
  --surface-border: #E2E8F0;
  --text-strong: #0F172A;
  --text-body: #334155;
  --text-muted: #64748B;
  --accent-primary: #1D4ED8;
  --accent-danger: #B91C1C;
  --radius-sm: 6px;
  --radius-md: 10px;
  --container-max: 1120px;
}
```

## 3. Anti-Slop 禁止令 ＆ WordPress/Avada 連携
1. 紫〜シアン系AIネオングラデーション背景・過剰な `backdrop-filter: blur` 禁止。
2. コントラスト比 WCAG AA（本文 `4.5:1` / 大文字 `3:1`）未満禁止。
3. 外部リンクPDFは `target="_blank" rel="noopener noreferrer"`、表の桁揃え・挨拶文署名右寄せ等の公開文書常識を遵守。
4. WordPress/Avada 改修時は [wordpress-avada-maintenance](../../wordpress-avada-maintenance/SKILL.md) の4大検証義務を併用する。

## 4. SANKOU!（`https://sankoudesign.com/`）必須事前研究 ＆ Modern Web Guidance プリフライト（普段 0 トークン）
サイトの構築および既存サイトの画面・セクション・UI修正を指示された場合（URL 1箇所差替等の純データ保守を除く）、**実装前に必ず SANKOU!（`https://sankoudesign.com/`）の該当カテゴリまたは検索キーワードから実サイトの計算済み CSS DNA（フォント・実pxジャンプ率・HEX配色・角丸率・非対称比）を研究・注入**し、併せて最新 Web 標準を取得する：

```powershell
# 1. 【必須】SANKOU! 事前研究（カテゴリslug または 日本語キーワードで該当領域のプロ実サイト CSS DNA を実測抽出）
python "$HOME/.local/bin/design_radar.py" study-sankou "<カテゴリslug または 検索語>" --limit 3 --ingest --out sankou_study_brief.md
# 動的コーパス＋Taste Ledger 重み付きブリーフ取得（--lane web）
python "$HOME/.local/bin/design_radar.py" brief "<案件ジャンル・UI特徴>" --lane web --top 3

# 2. 【必須】Modern Web Guidance（実装するUI要素を2〜5語の英語機能名で指定・フレームワーク名除外）
python "$HOME/.local/bin/web_guidance.py" brief "responsive data table" "site navigation bar" --discipline css,accessibility --out web_guidance_brief.md
# 既存HTML/CSS/JSコードベース全体の旧記法モダナイズ診断時のみ：
python "$HOME/.local/bin/web_guidance.py" scan <target_dir> --out legacy_scan.json
```

- **SANKOU! 主要カテゴリ slug 早見表（`study-sankou <slug>` 直指定可）**：
  - **サイト種別**：`corporatesite`（コーポレート）、`lp`（LP）、`brandsite`（ブランド/サービス）、`recruit` / `recruit-corporate`（採用）、`portalsite-media`（ポータル/メディア）、`btob`、`btoc`、`ec-onlineshop`
  - **セクション・UI修正単位**：`strengths`（強み）、`process-steps`（流れ）、`pricing`（料金）、`comparison`（比較表）、`faq`（FAQ）、`recruitpage`（採用ページ）、`numbers`（数字表現）、`members` / `interview`（社員・対談）、`contactform`（フォーム）、`sitesearch`（検索）、`tabs` / `accordion` / `modal-popup`、`mobilefirst`（スマホ特化）
  - **書体・配色**：`mincho`、`gothic`、`monotone-color`、`luxury-color`、`stylish-intellect-color`、`key-color`、`dark-color`
- **Modern Web Guidance クエリ変換例**：モーダル確認 ➔ `"light dismiss dialog"`、料金・比較表 ➔ `"responsive data table"`、ヘッダーメニュー ➔ `"site navigation bar"`、お問い合わせ ➔ `"form validation"`、画像高速化 ➔ `"responsive images fetchpriority"`、カード整列 ➔ `"container queries subgrid"`。
- **Baseline 準拠**：取得ガイドの **Baseline Widely Available** 仕様（`<dialog>` / `popover` / Container Queries / Subgrid / `content-visibility` / `fetchpriority` 等）を優先採用し、Widely Available 未満の機能を使う場合は必ずガイド記載のフォールバックを実装する。

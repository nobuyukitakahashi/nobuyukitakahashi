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

## 4. Modern Web Guidance 動的プリフライト（普段 0 トークン・Web着手時のみ実行）
普段のコンテキスト消費を `0 B` に保つため `modern-web-guidance-plugin` は既定 OFF とし、Web LP・画面・UI コンポーネント作成／改修の冒頭で以下を動的実行して最新 Web 標準を組み込む：

```powershell
# 実装するUI要素を2〜5語の英語機能名で指定（フレームワーク名・固有名詞は除外）
python "$HOME/.local/bin/web_guidance.py" brief "responsive data table" "site navigation bar" --discipline css,accessibility --out web_guidance_brief.md
# 既存HTML/CSS/JSコードベース全体の旧記法モダナイズ診断時のみ：
python "$HOME/.local/bin/web_guidance.py" scan <target_dir> --out legacy_scan.json
```

- **クエリ変換例**：モーダル確認 ➔ `"light dismiss dialog"`、料金・比較表 ➔ `"responsive data table"`、ヘッダーメニュー ➔ `"site navigation bar"`、お問い合わせ ➔ `"form validation"`、画像高速化 ➔ `"responsive images fetchpriority"`、カード整列 ➔ `"container queries subgrid"`。
- **Baseline 準拠**：取得ガイドの **Baseline Widely Available** 仕様（`<dialog>` / `popover` / Container Queries / Subgrid / `content-visibility` / `fetchpriority` 等）を優先採用し、Widely Available 未満の機能を使う場合は必ずガイド記載のフォールバックを実装する。

# Genre P：印刷・A4 PDF組版・公式報告書・説明資料デザイン規約

## 1. 物理枠・余白・タイポグラフィ絶対制約
- **物理寸法固定**: A4縦 `210mm × 297mm`（余白 `18mm 16mm`）／A4横 `297mm × 210mm`（余白 `14mm 16mm`）。各 `.page` は `height: 297mm`（横は `210mm`）・`overflow: hidden` で物理1頁完結。
- **余白率 30% 以上**: 1頁1メッセージ。文字・表・図版の充填率は最大70%まで。
- **文字サイズ階層**:
  - 本文: `10pt`（横スライドは `11pt`） / `line-height: 1.7` / 1行 `38〜45字`
  - H1: `18〜20pt`（太字） / H2: `13pt`（左アクセントバーまたは下罫線） / 注釈・出典: `7.5〜8pt`
  - 全数値セル・金額・比率: `font-variant-numeric: tabular-nums; text-align: right;` 厳守。
- **和文禁則・見出し折り返し・PDFロック防御**:
  - 本文・リストには `line-break: strict; overflow-wrap: anywhere;` を指定し、段落最終行の **1文字＋句読点追い出し（`す。` 等の単独行）** をゼロにする（`verify_layout_geometry.py --mode print` で機械検出）。
  - 章ラベル・短見出し（`.chap-header` 等）は `white-space: nowrap` または十分な幅を確保し、多行折り返し・末尾1〜2文字落ちを防ぐ。
  - PDF書き出し前に出力先 `.pdf` の排他ロック（閲覧アプリでのオープン中 `PermissionError`）を確認し、ロック時は無理に上書きせずユーザーへクローズ案内または一時プレビュー名で検証する。

## 2. 標準プリセット CSS トークン（2種）
### Preset 1: `public-forensic-print`（A4縦・公文書/検証報告書/質問書）
```css
:root {
  --font-serif: "Yu Mincho", "Hiragino Mincho ProN", "Noto Serif JP", serif;
  --font-sans: "BIZ UDPGothic", "Yu Gothic UI", "Hiragino Sans", sans-serif;
  --ink-primary: #1A1D21;
  --ink-secondary: #4B5563;
  --ink-muted: #6B7280;
  --bg-page: #FFFFFF;
  --bg-tint: #F4F6F8;
  --border-subtle: #D1D5DB;
  --brand-primary: #1B365D;   /* 公文書深紺 */
  --accent-alert: #B8292F;    /* 矛盾・要確認の強調のみ限定使用 */
}
```
### Preset 2: `briefing-landscape`（A4横・住民/議会説明資料・図解重視）
```css
:root {
  --font-sans: "BIZ UDPGothic", "Yu Gothic UI", "Hiragino Sans", sans-serif;
  --ink-primary: #111827;
  --ink-secondary: #374151;
  --bg-page: #FFFFFF;
  --bg-tint: #F1F5F9;
  --border-subtle: #CBD5E1;
  --brand-primary: #0F4C81;   /* 高コントラスト青 */
  --accent-alert: #C2410C;    /* CUD準拠バーミリオン */
}
```

## 3. Anti-Slop 禁止令（1つでも違反で機械FAIL）
1. 背景グラデーション（`linear-gradient` / `radial-gradient`）禁止。
2. ドロップシャドウ・ガラスモーフィズム禁止（印刷で濁るため、区切りは `1px` 罫線または `--bg-tint` 面分けのみ）。
3. 見出し・箇条書きへの絵文字付与禁止（公的信頼性低下）。
4. 小箱カード（Bento風）の4個以上並置禁止。表または2カラム構成を優先。
5. 表・図版のページ跨ぎ断裂禁止（`break-inside: avoid;` 必須）。白黒コピーで判別不能な色分け禁止（線種・網掛け・記号を併用）。

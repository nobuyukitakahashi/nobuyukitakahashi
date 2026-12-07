# 部門別 標準出力テンプレート集（`01_Research` / `03_Marketing` / `04_Delivery`）

各部門 `AGENTS.md` からオンデマンド参照される定型 Markdown フォーマット定義（Map-Not-Manual 原則による常時コンテキスト軽量化用）。

---

## 1. `01_Research_Dept` 調査レポート出力フォーマット（`01_Research_Dept/reports/report_[テーマ名].md`）

```markdown
# 調査レポート：[テーマ名]
- **調査日**: 2026年XX月XX日
- **対応タスク**: `01_Research_Dept/inputs/task_[YYYYMMDD]_[テーマ名].md`
- **参照ソース区分**: NotebookLM（[ノートブック名 / なし]） ＋ Web検索（2026年最新）
- **概要**: （結論を3行以内）

### 1. 主要な事実と背景
- （NotebookLM由来は `[NotebookLM]`、Web由来は `[Web]` を付記）

### 2. メリットと強み / デメリットとリスク
- **メリット**: / **デメリット・課題**:

### 3. 具体的な実例・ケーススタディ
- （導入事例・比較データ・2026年トレンド）

### 4. 情報源・出典一覧
- **NotebookLM 参照ソース**: / **Web 出典URL**: `[タイトル](URL)`

### 5. 次工程（Creative / Delivery）への引き継ぎ事項
- 推奨ターゲット層 / 構成・切り口案 / 出力フォーマット留意点 / 注意点
```

---

## 2. `03_Marketing_Dept` PR・拡散テキスト出力フォーマット（`03_Marketing_Dept/promos/promo_[テーマ名].md`）

```markdown
# PR・拡散用テキスト：[テーマ名]
- **対象コンテンツ**: `<対象パス>`
- **作成日**: 2026年XX月XX日

### 1. 【X（旧Twitter）用投稿（140文字以内）】
（フック＋箇条書き1〜2個＋ハッシュタグ2〜3個）※文字数カウント：XX文字

### 2. 【ビジネス向け長文投稿（LinkedIn / Facebook / メルマガ：400文字程度）】
（背景・課題提起 ＞ 3つの学び ＞ 結論・誘導）

### 3. 【アプローチアドバイス】
- 最優先ターゲット層 / 推奨投稿時間帯・チャネル / 運用メモ
```

---

## 3. `04_Delivery_Dept` 統合納品フォーマット（`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/output_[YYYYMMDD]_[テーマ名]_full.md`）

※納品台帳 `04_Delivery_Dept/outputs/INDEX.md` の備考欄は肥大化防止のため **2〜3行（300字以内）の要点要約** に留め、技術詳細・検証ログ・全ファイル構成は必ず以下の `output_*_full.md` 側へ記述する。

```markdown
# 最終納品パッケージ：[テーマ名]
- **納品日**: 2026年XX月XX日
- **ジャンル**: `<genre>`
- **格納場所**: `04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/`
- **QA検証**: `PASS`（検証要点・数値）
- **法務審査**: `SKIPPED（通常案件）` または `審査済（[APPROVED / CONDITIONAL_APPROVED / HOLD]）`
- **同梱ファイル**: `output_[YYYYMMDD]_[テーマ名]_full.md` ほか列挙

## Part 1. 完成コンテンツ本編・制作仕様（※法務修正反映済み安全版）
## Part 2. SNS・マーケティング告知文（※稼働時のみ）
## Part 3. 調査ファクト＆出典サマリー（※稼働時のみ）
## Part 4. 法務・コンプライアンス審査サマリー（※稼働時のみ）
```

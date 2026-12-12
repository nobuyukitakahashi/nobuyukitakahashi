# 組織自律進化・適用レポート（20261212 / v58.6）

- **適用日時**: 2026-12-12 23:28 JST
- **契機・根拠**: 飯田高校花園出場15秒CM v3.1 改修振り返り（会話 `6fdba06c`）で特定された LLM デザイン5大弱点と恒久自己改善5対策（オーナー明示承認：Lane C 恒久組み込み）
- **判定ステータス**: `[UPDATED: デザイン自己改善5対策 恒久組み込み・verify_org PASS（0 errors / 0 warnings）・常時ルール +19 B]`

---

### 1. 組み込んだデザイン自己改善5対策（全6ファイル）

1. **視覚先決の2段階制作（座標チェックリスト病の解消）**
   - HTML/CSS/JSX 実装前に、**余白率 `35〜50%`** と視線導線のみを定めた低要素の静止画ラフ（1号機/代表1フレーム）を視覚確認してから本実装する規約を明文化。
2. **強制「減算パス」＋装飾キャップ（足し算装飾病の解消）**
   - 初稿から不要装飾を削る減算パスを必須化し、**装飾レイヤー上限＝1画面/1カット最大2個**、背景透かし英字・上下飾り帯・多重境界線は原則禁止（残す際は理由を1行明記）を固定。
3. **素材アスペクト保護ルール（枠押し込み病の解消）**
   - 支給写真・ロゴは **元比率のまま全幅（`100%`）または画面 `60%` 以上** を既定とし、**`<40%` 端スリット押し込み・縦長強制トリミングを禁止**（例外は事前ユーザー確認必須）。
4. **タイポ階層トークン固定（タイポ画一化病の解消）**
   - 全要素の極太・斜体・帯乗せ・影付け画一化を禁止し、`Hero（Black・大）/ Sub（Medium〜Bold・小・広トラッキング）/ Caption（Regular・非斜体）` のウェイト差＋**帯乗せ文字＝1カット最大1行**をトークン固定。
5. **リファレンスDNA数値抽出＋美的QA減点ゲート（平均テンプレ収束病の解消）**
   - 制作前に参考作例から **余白率・色面積比（`70:25:5`）・装飾数** を数値抽出して基準化し、`07_QA_Dept`（`qa-verifier`）に技術要件合格でも **過剰装飾・`<40%` 端押し込み・色数超過・余白不足・タイポ画一化** があれば一律 **`FAIL`** とする美的減点ゲートを追加。併せて `qa_and_autofix.md` §4 の旧「4軸17点」記述を現行の「5軸21/25点」へ統一。

### 2. 更新対象ファイル一覧
- [`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)（`2,850 B` ➔ `3,706 B`、`< 4,000 B` 維持）
- [`design-system/references/pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md)（§0 5原則SSOT・§3 美的減点即FAILゲート追加）
- [`aftereffects/SKILL.md`](../../.agents/skills/aftereffects/SKILL.md)（`2,439 B` ➔ `3,313 B`、`< 4,000 B` 維持）
- [`aftereffects/references/extendscript-guide.md`](../../.agents/skills/aftereffects/references/extendscript-guide.md)（§4-④ JSX実装前/監査チェック追加）
- [`07_QA_Dept/AGENTS.md`](../../07_QA_Dept/AGENTS.md)（`1,975 B` ➔ `1,994 B`［`+19 B`］、§1-3 美的減点即FAILゲート統合）
- [`coo-orchestrator/references/qa_and_autofix.md`](../../.agents/skills/coo-orchestrator/references/qa_and_autofix.md)（§4 映像・画像・文書組版へ美的減点ゲート統合＆5軸21/25点統一）

---

### 3. Zero-Net-Bloat ＆ 検証実測

| 指標 | 改訂前 | 改訂後 | 増減 | 判定 |
| :--- | :---: | :---: | :---: | :---: |
| 常時有効ルール合算（11ファイル） | `19,218 B` (`5,192 tok`) | **`19,237 B` (`5,196 tok`)** | **`+19 B` (`+4 tok`)** | **PASS** |
| 有効 `<skills>` Frontmatter 合算 | `4,284 B` (30) | **`4,284 B` (30)** | **`±0 B`** | **PASS** |
| `design-system/SKILL.md` | `2,850 B` | **`3,706 B`** | `+856 B` (`<4KB`) | **PASS** |
| `aftereffects/SKILL.md` | `2,439 B` | **`3,313 B`** | `+874 B` (`<4KB`) | **PASS** |
| 常駐 MCP サーバー数 | `1` | **`1`** | `±0` | **PASS** |
| `verify_org.py`（`eval_harness` 内蔵） | `PASS` | **`PASS`** (`0 errors / 0 warnings`) | — | **PASS** |

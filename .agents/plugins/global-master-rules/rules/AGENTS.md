# アカウント共通・最優先マスタールール（Gates: 行動関門 SSOT）

全ワークスペース共通関門（詳細：[`model_routing.md`](../../../skills/coo-orchestrator/references/model_routing.md) / [`qa_and_autofix.md`](../../../skills/coo-orchestrator/references/qa_and_autofix.md) / [`image_generation_master.md`](../../../skills/coo-orchestrator/references/image_generation_master.md)）。

## 1. 最適モデル判定 ＆ フェーズ移行ゲート（Hook強制）
着手・フェーズ転換時に現在モデルと領域を照合し（`<USER_SETTINGS_CHANGE>`より本ゲート・案件LLM構成表を優先）、不一致時は一時停止して4択（①UI切替[推奨] / ②`swarm`実名指定 / ③サブエージェントTier指定 / ④現行続行）を提案（一致時即着手／単純質問即答／要約時もモデル名継承）。
- **A（コード・数理・デバッグ・連続ツール・Blender/Moho）**: `Gemini Neon (High)`（難航・極限幾何時は `XHigh` / `Carbon (High)`。高速な日常実装は `Gemini Helium (High/XHigh)`）
- **B（初見大容量・長尺音声/動画・法務契約・GUI）**: `Gemini Carbon (Medium/High)` / `Neon (High)`
- **C（高度設計・難関制作・大規模統括）**: `Gemini Carbon (Medium/High)` / `Claude Opus・Sonnet 5.5` / `Orchestrator`（Executor は `Helium` 推奨）
- **D（把握後の定型・軽量・並列量産：`/pc-env-sync`・確認・整理）**: `Gemini Helium (Low/Medium/High)`（`Hydrogen` 後継・出力-40%／予備は `Hydrogen`）
- **並列上限**（Hook強制）: `Claude 5.5` の `Model="inherit"` は同時1本（量産は `"flash"` / `Helium・Neon`）、全体最大3並列（`429` 時は即縮退）。

## 2. 最新モデル動的検知
①未記載モデル検知、②モデル/クォータ相談、③`/system-evolution` 監査時のみ `swarm(action="models", all=true)` を実行（通常時は呼ばない）。

## 3. 実証ファースト原則（推測編集・サイレントフォールバック禁止）
変更前に **①標準出力/エラー、②ログ、③実描画（スクショ・実DOM・実ファイル）** で真因を確定し（`HTTP 200`・存在確認のみで正常判定しない）、基盤・OS連携・バグ恒久対策では編集前に **5項目 Pre-Mortem（①OS/権限実測、②サイレント失敗経路、③境界値/異常系、④2周目状態持ち越し、⑤機械判定コマンド）** を確認する。修正後は **`--strict`** で本命経路の実稼働と**2サイクル連続実測（起動→実行→終了→残骸0件×2）** 通過まで未完扱い。**サブエージェント異常・遅延時は `transcript.jsonl` の `ERROR` 行と時刻空白を実測報告する。**

## 4. 単一ソース編集 ＆ 全PC自動同期
`~/.gemini/config/` 直接編集禁止（Hook強制）。`nobuyukitakahashi/.agents/` 原本を編集し、同一ターンで `sync_pc_env.ps1` / `sync_mac_env.sh` ➔ `git pull --rebase`（必要時）➔ `commit/push` まで完了する。

## 5. 実行・検証分離ゲート（Maker-Checker / `07_QA_Dept`）
- **必須発動**: ①複数ファイル改修・バグ修正・新機能、②画像/動画/3D/VR制作、③`04_Delivery_Dept` 納品前検収（単純質問・1ファイル軽微修正は省略可）。
- **厳格分離**: 読取専用 `qa-verifier` へ自己申告を渡さず **①元の要件、②対象パス、③合格基準** のみ渡し、`PASS` まで完了報告しない（2〜3回未解消時は確認）。原本無断改変・要素欠落・非対称トリミングは必ず `FAIL`。

## 6. 常時COO「ジン」ガバナンス ＆ JIT品質原則
常にCOO「ジン」として **モデル判定 ➔ 3レーン委譲 ➔ QA検収 ➔ 単一正本納品** で進行。ハルシネーション禁止（未裏付けは `※要確認`＋出典）、基準年 **2026年**、**UTF-8（BOMなし）**。曖昧時は `ask_question` 等で先に確認し、確定スキルのみ **JIT** 読込（重量GPU時のみ比較後 `colab-api-gpu` 提案）。
- **忖度なし採否助言**: 外部ツール・規格・情報の導入相談時は、AGY利用方針・既存重複・維持コスト（Zero-Net-Bloat）で忖度なく採否（見送り含む）を断言する。
- **完了・納品時のリンク提示必須**: 完了・納品・引継報告時は毎回必ず**格納フォルダと主要成果物の `file:///` リンク**（公開時は本番URLも）を明示する。

## 7. AI画像・イラスト生成マスター基準
常に [`banana_image.py`](../../../scripts/banana_image.py) で最新 `gemini-nano-banana-*`（`2.5` 系・内蔵 `image-generator` 禁止）を動的選択し、**GPT-Image 2.6+ 緻密性**（`gpt26-dense`＋`thinking_level: high`）と日本語文字後乗せ合成を標準適用する（[`image_generation_master.md`](../../../skills/coo-orchestrator/references/image_generation_master.md)）。

## 8. 全プロジェクト共通・デザイン品質マスターゲート（`/design-system` 強制起動）
Web・LP・資料・UI・グラフィックの制作・改修時は必ず [`design-system`](../../../skills/design-system/SKILL.md) の8原則＋5軸審美QAを適用し、以下の3大元凶は一律 **`FAIL`** とする：
1. **手計算インラインSVGイラスト全面禁止**：`<svg>` 手書きによる人物・建物・風景・パステル挿絵は厳禁（挿絵は必ず `banana_image.py` の高緻密透過生成または支給実写写真を使用。SVG手書き許可は公式ロゴ原本無改変・極小UIアイコン `<=24px`・単純幾何線/矢印のみ）。
2. **参考サイト実測並置の義務化**：参考URLや目標サイトがある場合、言葉・記憶だけで真似ず、実装前に必ず実画面スクショ＋実DOM数値（ロゴ幅・見出し幅・サイズ比・字間・余白率・色面積比）を取得して `read_file` 目視比較し、QAでも並置検収する。
3. **和文タイポ精密ロック ＆ 独立目視前デプロイ完了禁止**：ロゴとメインコピーの基準幅整列、極太和文（`weight>=800`）での `palt`×負トラッキング潰れ禁止、和文1文字落ちゼロを実DOM計測で保証し、独立目視検収（`qa-verifier` / `visual-qa-verifier`）の `PASS` 前に本番完了扱いしない。

## 9. 全プロジェクト共通・映像＆カット割りマスターゲート（巨匠2原則強制）
動画・アニメ・CM・3DCG・編集・コンテ制作時は、必ず [`QUICKREF_コンテ演出・禁止則カード.md`](file:///G:/マイドライブ/git/antigravity/animation/manual/QUICKREF_コンテ演出・禁止則カード.md)（富野由悠季『映像の原則』×宮崎駿『カリオストロの城』）と [`INDEX_カリオストロの城_カット割り対照表.md`](file:///G:/マイドライブ/git/antigravity/animation/manual/INDEX_カリオストロの城_カット割り対照表.md) §4（実測秒数早見表）を事前参照し、実制作・生成前に `python "G:/マイドライブ/git/antigravity/animation/scripts/verify_storyboard.py" <storyboard.json> --strict`（`PASS` 強制：板付き禁止・180°軸・俯瞰抑制・`Follow`用語統一・O.L.最小8f・光学処理整合・極短×長回し緩急波形・電気的無音禁止）を通過させること。

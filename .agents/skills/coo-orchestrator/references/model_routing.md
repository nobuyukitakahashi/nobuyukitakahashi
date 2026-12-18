# モデル選定マトリクス・フェーズ移行 ＆ クォータ保護リファレンス

`global-master-rules` §1〜2 の詳細リファレンス。現行ライブカタログは全23種（2026-12-19 実測：`Claude Opus/Sonnet 5.5` Low/Medium/High、`Gemini Carbon`［`gemini-4-carbon-*`］Low/Medium/High、`Gemini Neon`［`gemini-4-neon-*`］Low/Medium/High/XHigh、`Gemini Helium`［`gemini-helium-*`／既定 `High`、Gemini API 名 `gemini-4-helium`］Low/Medium/High/XHigh、`Gemini Hydrogen`［`gemini-4-hydrogen-*`］Low/Medium/High/XHigh、`Orchestrator (Carbon/Neon)`［`gemini-pro-orchestrator` / `-neon`］※`Argon` はライブカタログ終了）。

## 1. 領域別 最適モデルマトリクス

| 領域・タスク特性 | 推奨モデル / 思考レベル | 選定理由 |
| :--- | :--- | :--- |
| **A. コード・デバッグ・ツール連続実行・数理・Blender・Moho** | **`Gemini Neon (High)`**（難航・極限幾何時は **`XHigh`**）／高速な日常実装・既存リポ修正は **`Gemini Helium (High/XHigh)`** | `Neon` は最高峰のコード精度・数理推論、`Helium` は重複読込 -54%・最大2倍高速で高頻度反復に最適。 |
| **B. 長尺動画/音声解析・大容量照合・議事録/法務・画面GUI操作** | **`Gemini Carbon (Medium/High)`** / **`Gemini Neon (High)`** | 長時間マルチモーダル・大容量文脈探索・GUI操作に強み。 |
| **C. 高度設計・難関クリエイティブ・大規模統括** | **`Gemini Carbon (Medium/High)`** / **`Claude Opus・Sonnet 5.5`** / **`Orchestrator (Carbon/Neon × Executor: Helium)`** | 統合推論・設計レビュー・多部門長時間オーケストレーションに最適（Executor に `Helium` 指定で高速・省クォータ）。 |
| **D. 把握後の定型・軽量作業・並列サブエージェント量産**（`/pc-env-sync`・引き継ぎ読込・終了同期・単純整理/確認・`/swarm` ワーカー） | **`Gemini Helium (Low/Medium/High)`**（既定 `High`、調査/バグ探索は **`XHigh`**／互換・Enterprise 固定・予備は `Gemini Hydrogen`） | `Hydrogen` 後継の効率特化主力モデル。同等知能を出力トークン 40%以上削減・重複ファイル読込 54%削減で達成。 |

## 2. 一時停止ゲート ＆ 共通4択テンプレート

不一致時およびフェーズ転換時（①初見大容量 `Carbon` ⇄ 実装/量産 `Neon` / `Helium`、②重作業 `Carbon/Neon` ➔ 定型整理・並列展開 `Helium`、③1号機確定後 `Claude 5.5/Carbon` ➔ HTML/PDF組版量産 `Neon` / `Helium`）は実作業前に一時停止し、以下の共通4択を提示する（一致時・ツール不要1手即答時・`finish_sync` 等の1コマンド即実行で往復より安く済む単発定型時は確認を挟まず即実行、要約時も `<USER_SETTINGS_CHANGE>` の選択モデル名を継承）：

1. **画面のモデル選択を推奨モデルへUI切替して実行（推奨）**
2. メインはこのままにし、`swarm` ワーカーに実名モデル（例：`gemini-4-neon-high` / `gemini-helium-high` / `gemini-helium-medium`）を指定実行
3. メインはこのままにし、サブエージェントを適正Tier（`Model: "pro"` または `"flash"`）で実行
4. 現行モデルのまま続行

## 3. 最新モデル動的検知 ＆ クォータ・トークン保護プロトコル

1. **`swarm(action="models", all=true)` 限定実行**: ①未記載モデル検知時、②モデル/クォータ相談時、③`/system-evolution` 監査時のみ実行する（連続エラー時は `swarm(action="model")` で `xhigh` 等へ動的昇格可）。
2. **並列上限 ＆ `429` 即時縮退（`org_guard.js` 強制）**:
   - `Claude 5.5` 系の `invoke_subagent(Model="inherit"/省略)` は **同時1本まで**（2本以上・量産は `Model: "flash"` または `Gemini Helium/Neon`）。
   - 全モデル共通で同時起動は **最大3並列**（重量コード・PDF組版は最大2並列または順次）。`429 RESOURCE_EXHAUSTED` 検知時は並列再試行を即中止し順次・軽量Tier（`Helium` / `"flash"`）へ縮退。
   - `Claude` 系での `.pdf` 直接 `read_file` は非対応のため Python 抽出または `Gemini` 系を使用する。
3. **コンテキスト膨張防止 ＆ Drive 外部記憶バトンタッチ**:
   - `32 KB` 超テキストは `StartLine`/`EndLine` 範囲指定必須、`1.5 MiB` 超実画像は `org_guard.js` が自動で長辺 `1600px` JPEG プレビューへ透過置換する。
   - `TypeName="self"` 複製は初回キャッシュ 0% のため最小化し、調査は `research` を優先。40ステップ超の作業完了時は `org_guard.js`（`PreInvocation`＋`Stop`）連携により確認なしで `memory_ctl.py handoff`（Google Drive 案件フォルダ外部記憶化＋現行モデル継承の新チャット自動生成＋旧チャット自動アーカイブ）を実行する（同一チャット維持指定時のみ `snapshot`＋`/compact`・`/fork`）。
4. **Gemini Helium ＆ Orchestrator 動的切替・Interactions API キャッシュ保護（2026-12 公式仕様）**:
   - **Gemini Helium vs Hydrogen 運用基準（2026-12-18 公式発表）**: `Gemini Helium`（AGY: `gemini-helium-{low,medium,high,xhigh}`・既定 `High`・512K コンテキスト / Gemini API: `gemini-4-helium`・1M コンテキスト・Hydrogen 同額 \$1.50/\$7.50 per 1M）は全プラン対応の `Hydrogen` 後継ワークホース。`High` で Hydrogen 最高知能に並びつつ**出力トークン 40%以上削減**、`Extra`（`xhigh`）で Artificial Analysis Intelligence Index v5.1 **55**・SWE-sweep **18.9%**（Hydrogen 13.5%）・コーディング最大 **2倍高速**・ライブコーディング重複ファイル読込 **54%削減** を達成。基本はすべて `Helium` を第一選択とし、`Hydrogen` は既存スクリプト互換・Enterprise Orchestrator 固定構成・予備枠として保持する。
   - **Orchestrator の実測優位性**: 単一タスク内で設計・検証の `Neon` / `Carbon` と高速実装の **`Helium`**（または `Hydrogen`）を双方向動的切替する（Settings > Models > Orchestrator Settings で Executor を `Gemini Helium` 推奨。Terminal-Bench 4.0 で Carbon 級の成功率を維持しつつ 19% 高速・24% クォータ削減）。複雑度が途中変化する長尺実装案件では固定単一モデルより `Orchestrator` または明示フェーズ切替を優先する（Google AI Ultra プランのクォータ枠は対応コーディングエージェントでも活用可）。
   - **Interactions API `system_input`（自作SDKスクリプト用）**: `google-genai`（`v1beta` Interactions API）で多ターンエージェントを組む際は、トップレベル `system_instruction` と `tools` 配列を毎ターン不変に保ち、`previous_interaction_id` 継続時の `input` 先頭へ `{"type": "system_input", "content": [...], "added_tools": [...], "removed_tools": [...]}`（function tools 対象）を渡すことで、**プロンプトキャッシュを無効化せずに**会話途中の制約強化や読取/書込ツール切替を行う。
   - **Gemini Decision 2 高速一次判定（`gemini-decision-2` / `.agents/scripts/gemini_decision.py`）**: テキスト・画像・音声・動画・PDF に対し `noul`（確率）・`choice`（単一選択）・`score`（ルーブリック）を **出力トークン 0・数百 ms** で一括評価する専用API（`v1beta/decisions`）。AGY対話枠とは別系統のため、大量QA一次スクリーニング・ファイル分類・ルーティングの軽量 Grader としてスクリプト経由で利用する。

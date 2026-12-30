# 差分集中 QA・完了前セルフチェック ＆ 隔離修復リファレンス（`07_QA_Dept` / `00_COO` 共通正本）

本リファレンスは、`07_QA_Dept/AGENTS.md` および `coo-orchestrator/SKILL.md` から外出しした詳細検証基準・初回通過率向上プロトコル・隔離修復フローの正本である。

---

## 1. 制作役（Maker）完了前セルフチェック（`qa-verifier` 提出前必須）

`qa-verifier` へ回付する前に、制作役は以下の機械チェックを必ず通す（初回差し戻し削減）：
1. **構文・テスト**: JS は `node --check`、Python は `python3 -m py_compile`＋単体テスト、PowerShell `.ps1` は純粋 ASCII・BOMなし、JSON/YAML はパース成功を確認。
2. **組織・メディア・組版・DTP機械監査**: ルール/スキル/台帳変更時は `python3 07_QA_Dept/scripts/verify_org.py`、映像/音声は `verify_media.py`（0バイト・ストリーム欠損Fail-Closed）、複数ファイル・動画納品時は `verify_deliverables.py`（原本テキストあり時は `--source-doc <原本>`、ループ/冒頭静止映像は `--check-loop` / `--check-f0-blur` で先頭 `f0` モーションブラー静止不整合を検疫）を事前実行。Illustrator 入稿データは **`node .agents/mcp/illustrator-mcp/cli.js preflight`**（CMYK・`TAC <= 300%`・`< 6°` 針状スパイクゼロ）、HTML/PDF/SVG 量産時は **`python3 07_QA_Dept/scripts/verify_layout_geometry.py --input <file> --mode print|web|editorial|diagram`**（`web`/`editorial` は `375x812` を含む全4画面でのスライダー矢印×インセットバナー/テキスト衝突・白紙DOMを自動検疫）を `0 errors` まで自律修正してから `qa-verifier` へ提出する。
3. **原本忠実性・体裁**: 参考原本（PC/SP派生含む）との直接比較、挨拶文・表揃え・Callout 直後の空行など公開文書の基本体裁を確認。
4. **非対話ローカル実描画スクリーンショット標準コマンド**:
   - Windows: `msedge.exe --headless=new --disable-gpu-sandbox --enable-webgl --ignore-gpu-blocklist --virtual-time-budget=3500 --window-size=1440,900 --screenshot="<png>" "<url>"`
   - macOS: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --virtual-time-budget=3500 --window-size=1440,900 --screenshot="<png>" "<url>"`
5. **独立QAへの実画面証跡引渡し**:
   - 子サブエージェント（`qa-verifier` 等）は親専任の内蔵 `browser` を直接呼び出せない（Hook事前遮断）。Web/UI実画面監査は、親が内蔵 `browser`（非対話やリモートデバッグ未承認時は即ヘッドレス Edge/Chrome へ切替）でスクショ・DOM計測を取得し、読取専用 `qa-verifier` へ「①元の要件、②対象パス、③証跡パス、④合格基準」のみを渡す。
6. **サブエージェント長時間停止の検知・正直報告プロトコル**:
   - ユーザーから稼働・進捗確認を受けた際や長時間応答がない場合は、`manage_subagents` の最新 `state` / `lastStepTime` だけで判断せず、必ず対象サブエージェントの `transcript.jsonl` 末尾（`ERROR` / `ERROR_MESSAGE` 行および直前ステップとの時刻空白）を直接確認する。ストリームタイムアウト・ネットワーク切断・一時停止歴が記録されていた場合は隠さず正確な時間帯と原因を事実そのまま報告する。

---

## 2. 役割分担：公式 `/teamwork` vs 独自 `qa-verifier`

| 対象領域 | 推奨検証方式 | 狙い |
| :--- | :--- | :--- |
| **コード横断改修・長文ドキュメントレビュー** | 公式 `/teamwork`（Critic / Auditor）優先併用 ＋ 必要時 `qa-verifier` へ **`git diff` と契約テスト結果に絞って** 投入 | 大量ソース全文投入によるトークン膨張・コンテキスト溢れを回避 |
| **大量ファイル・画像・ログの一次スクリーニング** | **`.agents/scripts/gemini_decision.py`**（`gemini-decision-2`・出力トークン0）を前段 Grader として利用 ＋ 最終検収は `qa-verifier` | 数百 ms・低コストで確信度付き分類/スコア化し、目視・詳細検証の対象を絞る |
| **画像・映像・3D・VR・印刷・単一正本納品** | **独自 `qa-verifier`（完全読み取り専用・必須）** | 原本比較・視覚監査ボード（代表 3 枚以下）・`04_Delivery_Dept` 単一正本規約を厳格判定 |

---

## 3. FAIL 時の `Workspace: "share"` 隔離修復ループ

1. `qa-verifier` が `FAIL` を返した場合、NG 指摘リスト（ファイル・実測根拠・必須修正要件）のみを制作役へ差し戻す。
2. 大規模改修・複数モジュール並列修復時は `invoke_subagent(..., Workspace="share")` または `run_workflow` の `parallel()` で隔離ワークスペース上で修正＋テスト通過を確認してから統合する。
3. 同一の `qa-verifier` インスタンスへ `send_message` で再検収を依頼し、2〜3 回差し戻しても未解消ならオーナーへエスカレーションする。

---

## 4. ジャンル別 客観合格基準（`07_QA_Dept` 正本マトリクス）

| 領域 | 必須チェック項目 | 利用ツール / スクリプト |
| :--- | :--- | :--- |
| **組織・ルール・台帳** | 全ルール `24,000 B` 以下、UTF-8（BOMなし）、YAML Frontmatter 正常、`INDEX.md` 相対リンク実在・直置きゼロ、JSON/JS/PS1/PY 構文エラーゼロ | `python3 07_QA_Dept/scripts/verify_org.py` |
| **映像・音声（DaVinci / Premiere / AE / Moho / Flow）** | 解像度・fps・尺・コーデック一致、黒画面/無音異常なし、ラウドネス基準適合、テロップ誤字・見切れ・透過破綻なし（代表フレーム目視）、**美的減点即FAILゲート（1カット装飾上限2個・不要透かし英字/上下帯ゼロ・写真/ロゴ `<40%` 端押し込み禁止・`Hero/Sub/Caption` 階層＆帯乗せ最大1行・色面積比 `70:25:5`・余白率 `35〜50%` 目安）** | `python3 07_QA_Dept/scripts/verify_media.py` ＋ `read_file` |
| **3D・画像・印刷（Blender / Illustrator / Photoshop / AI画像）** | シルエット・隙間・破綻ゼロ、CMYK/RGB・解像度・容量制限適合、**3DCG×AIハイブリッド時のGate-1（3DCG段階先行確認警告）＆3D物理・生活常識・3D↔AI 1対1自動矛盾検査（小物天板めり込み/重なりゼロ・人物死角遮蔽ゼロ・身長比/視線/土間靴・室内靴下境界・二重カーテン層数・道路/街並み連続性・白壁への偽窓捏造ゼロ・上流間取り/小道具設定資料SSOT一致）**、**Nano Banana 3 高緻密基準＆日本語文字後乗せ合成**、余白・安全領域適合、**参考原本・派生間の処置一致＆美的減点即FAILゲート** | `banana_image.py` ＋ 3D/AI整合検査スクリプト ＋ `read_file`（3D原画vs完成画1対1原寸並置比較） |
| **360°VR（Pano2VR / krpano / PTGui）** | ブラウザ実機描画エラーゼロ、ホットスポット遷移・座標/方位整合、スティッチ破綻ゼロ | 実機スクショ `read_file` ＋ コンソール確認 |
| **Web全般（静的HTML / WordPress・Avada）** | ①文書レイアウト・体裁常識（挨拶文・結び署名右寄せ、既存CSS活用、テーブル列幅揃え、PDF別タブ/`noopener`、全角/半角統一）、②WordPress/Avada は `wordpress-avada-maintenance` §2 の4大検証義務、③PC/SP 実描画目視（HTTP 200・HTML文字列のみの PASS 禁止） | ヘッドレス描画 / ブラウザ監査 ＋ `read_file` |
| **文書・組版・図版（Writing / Design-System）** | ①`verify_layout_geometry.py` 0エラー通過、②出典裏付け（捏造ゼロ）・数値整合・法務修正反映、③`Carbon High` **5軸審美ルーブリック**（Hierarchy / Whitespace / Precision / Fitness / Tension & Anti-Template：各5点・全項目4点以上かつ合計 **21/25点以上** で `PASS`）＋**美的減点即FAILゲート**（過剰装飾・`<40%` 端押し込み・色数超過・余白不足・タイポ画一化は即 `FAIL`、[`pipeline-and-rubric.md`](../../design-system/references/pipeline-and-rubric.md) §0・§3） | `verify_layout_geometry.py` ＋ `read_file` |

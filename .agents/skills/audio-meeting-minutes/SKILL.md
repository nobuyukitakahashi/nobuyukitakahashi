---
name: audio-meeting-minutes
description: 音声・動画録音のffmpeg分割と話者別逐語＋構造化要約議事録（MD/Google Docs）作成。
---

# Audio Meeting Minutes Generator v2 (`/audio-meeting-minutes`)

会議録音（室内騒音・遠距離マイク・事前情報なし・無発言出席者ありを含む実務条件）から、**「推測で話者を捏造しない」** 厳格な基準で2部構成議事録（`.md` ＋ A4最適化 Google Docs）を作成するスキル。音響プロファイル・逐語レイアウト・A4組版・4点更新・`gwscli` 個別構文は [`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) を参照。

## 1. 絶対原則
1. **ゼロ情報前提**: 事前情報なしでも即開始し、固有名詞辞書（`glossary/dictionary.md` 等）があれば最優先参照する。
2. **「出席者リスト ≠ 音声上の話者」**: 音声で発話確認できた話者のみを話者台帳へ計上し、発話未確認者は別枠（「未発言・または音声未特定」）へ分離する。
3. **入力2モード**: ①音声・動画のみ＝`prepare_audio.py` クリーン音声を直接聴取、②参考テキストあり＝**必ず先に実音声のみで話者台帳・逐語を構築**し、参考テキストは後段の固有名詞・差分確認のみに限定（食い違いは100%実音声正本）。
4. **4段階ラベリング規約（無理な断定の禁止）**:
   - **Lv.1 確定実名**（例：`山田課長`）：音声内で名乗り／明確な呼称＋声質一貫で確信度「高」の場合のみ。
   - **Lv.2 推定候補付き仮ID**（例：`話者A（男性・進行役／山田課長？）`）：有力候補はあるが決定的根拠なし（断定禁止）。
   - **Lv.3 匿名一貫ID**（例：`話者B（女性・声高め）`）：実名不明だが声質・音質から同一人物として追跡可能。
   - **Lv.4 特定不能**（例：`話者不明（遠距離／重複）`）：騒音・距離・重複等で紐づけ不能（既存話者へ無理に吸収しない）。
5. **相槌ズレ防止・不確実箇所明示**: 短い相槌で話者を切り替えない。聴取不能箇所は創作せず `[聴取不能: MM:SS付近（騒音/距離）]` / `[要確認: ○○？]` と明記し、第1部要約でも未確定話者を実名化しない。

## 2. 推奨モデル ＆ 4フェーズ標準パイプライン（1パス同時生成禁止）
- **推奨モデル**: `Gemini 4 Carbon (Medium/High)` または `Gemini 4 Neon (High)`（特段の指定がない限り Phase 0 ➔ 3 を一気通貫実行）。
1. **Phase 0（音響診断・前処理）**: `python "<skill_dir>/scripts/prepare_audio.py" "<audio_path>" --out-dir "work/<meeting_slug>"`（元音声不変・`large_room` 8分分割等の仕様は [`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) §1）。
2. **Phase 1（話者台帳 ＋ ケバ取り逐語記録）**: `manifest.json` 順に直接聴取して話者プロファイル表（未確定話者は初出時刻＋代表発言要約必須）を固定し、要約・言い換え厳禁のケバ取り逐語を `transcripts/YYYY-MM-DD_<会議名>_transcript.md`（UTF-8 BOMなし、`### 3-x.` 見出し＋`**【MM:SS】話者名**`＋150〜250字段落改行）へ保存。
3. **Phase 2（完全版 MD ＋ Google Docs 2形式出力）**: 逐語原本と辞書のみを根拠に `outputs/YYYY-MM-DD_<会議名>.md` を保存し、`list_plugin_accounts` で `gdocs` 接続確認後、`python "<skill_dir>/scripts/export_gdoc.py" "outputs/YYYY-MM-DD_<会議名>.md"` で A4最適化 Google Docs（`.gdoc.json` 付）を生成（詳細：同 §2）。
4. **Phase 3（独立QA検証）**: 読取専用 `qa-verifier` で①話者/数値/決定事項の捏造ゼロ、②Lv.2〜4の無断実名化ゼロ、③`[聴取不能]`/`[要確認]` の推測補完ゼロ、④逐語欠落・時刻逆転・BOMゼロ、⑤`gdocs readonly export <DOC_ID> --format png` 代表3枚以下の視覚監査を通過後に報告。

## 3. 話者確定更新 ＆ 後段連携
- **話者確定反映**: `scripts/replace_speaker.py` 実行後、**①話者表・②未発言者欄・③要確認欄・④`export_gdoc.py --update <DOC_ID>`** の4点セットを必ず整合更新する（同 §3）。
- **日程・ToDo・NotebookLM**: 候補表を提示して [`sync_workspace_items.py`](../gwscli/scripts/sync_workspace_items.py) で登録。NotebookLM 音声解説時は過去ソース混入防止のため **①全選択解除 ➔ ②今回1件のみ選択 ➔ ③事実限定プロンプト** を厳守。

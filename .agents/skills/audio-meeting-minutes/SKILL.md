---
name: audio-meeting-minutes
description: 音声・動画録音のffmpeg分割と話者別逐語＋構造化要約議事録（MD/Google Docs）作成。
---

# Audio Meeting Minutes Generator v2 (`/audio-meeting-minutes`)

会議録音（室内騒音・遠距離マイク・事前情報なし・無発言出席者ありを含む実務条件）から、**「推測で話者を捏造しない」** 厳格な基準で2部構成議事録（`.md` ＋ A4最適化 Google Docs）を作成するスキル。4段階ラベリング細則・音響プロファイル・逐語レイアウト・A4組版・4点更新・`gwscli` 構文は [`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) を参照。

## 1. 絶対原則
1. **ゼロ情報前提 ＆ 出席者分離**: 固有名詞辞書があれば最優先参照し、音声で発話確認できた話者のみを話者台帳へ計上（発話未確認者は「未発言・または音声未特定」枠へ分離）。
2. **入力2モード**: ①音声/動画のみ＝`prepare_audio.py` 出力を直接聴取、②参考テキストあり＝**必ず先に実音声のみで話者台帳・逐語を構築**し、参考テキストは後段の固有名詞確認のみに限定（食い違いは100%実音声正本）。
3. **4段階ラベリング（Lv.1確定実名 / Lv.2候補付仮ID / Lv.3匿名一貫ID / Lv.4特定不能）**: 決定的根拠なき実名断定を禁じ、聴取不能箇所は `[聴取不能: MM:SS付近]` / `[要確認: ○○？]` と明記する（詳細：[`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) §0）。

## 2. 推奨モデル ＆ 4フェーズ標準パイプライン（1パス同時生成禁止）
- **推奨モデル**: `Gemini 4 Carbon (Medium/High)` または `Gemini 4 Neon (High)`（Phase 0 ➔ 3 を一気通貫実行）。
1. **Phase 0（音響前処理）**: `python "<skill_dir>/scripts/prepare_audio.py" "<audio_path>" --out-dir "work/<meeting_slug>"`（元音声不変・同 §1）。
2. **Phase 1（話者台帳 ＋ ケバ取り逐語）**: `manifest.json` 順に聴取して話者プロファイル表を固定し、要約・言い換え厳禁の逐語を `transcripts/YYYY-MM-DD_<会議名>_transcript.md`（UTF-8 BOMなし）へ保存（同 §2.1）。
3. **Phase 2（完全版 MD ＋ Google Docs）**: `outputs/YYYY-MM-DD_<会議名>.md` を保存し、`list_plugin_accounts` で `gdocs` 確認後 `python "<skill_dir>/scripts/export_gdoc.py" "outputs/YYYY-MM-DD_<会議名>.md"` で A4 Google Docs（`.gdoc.json` 付）を生成（同 §2.2〜2.3）。
4. **Phase 3（独立QA検証）**: 読取専用 `qa-verifier` で①捏造ゼロ、②Lv.2〜4の無断実名化ゼロ、③`[聴取不能]`/`[要確認]` の推測補完ゼロ、④逐語欠落・時刻逆転・BOMゼロ、⑤`gdocs readonly export <DOC_ID> --format png` 代表3枚以下の視覚監査を通過後に報告。

## 3. 話者確定更新 ＆ 後段連携
- **話者確定反映**: `scripts/replace_speaker.py` 実行後、**①話者表・②未発言者欄・③要確認欄・④`export_gdoc.py --update <DOC_ID>`** の4点セットを必ず整合更新する（同 §3）。
- **日程・ToDo・NotebookLM**: [`sync_workspace_items.py`](../gwscli/scripts/sync_workspace_items.py) で一括登録。NotebookLM 音声解説時は過去ソース混入防止のため **①全選択解除 ➔ ②今回1件のみ選択 ➔ ③事実限定プロンプト** を厳守。

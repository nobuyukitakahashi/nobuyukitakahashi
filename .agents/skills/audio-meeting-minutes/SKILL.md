---
name: audio-meeting-minutes
description: 音声・動画録音をffmpeg分割し、構造化要約＋発言者別逐語記録をMarkdownとGoogle Docsで出力する議事録スキル。
---

# Audio Meeting Minutes Generator v2 (`/audio-meeting-minutes`)

会議の音声・動画録音（室内騒音・遠距離マイク・事前情報なし・無発言出席者ありを含む実務条件）から、**「推測で話者を捏造しない」** 厳格なルールで高精度な2部構成議事録（`.md` ＋ A4最適化 Google Docs）を作成する専門スキル。音響プロファイル・A4組版パラメータ・後段コマンド詳細は [`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) を参照。

---

## 1. 設計の絶対原則

1. **ゼロ情報前提（Zero-Context First）**：事前情報がなくても作業を止めず開始する。固有名詞辞書（`glossary/dictionary.md` 等）があれば最優先で参照する。
2. **「出席者リスト ≠ 音声上の話者」原則**：音声内で発話が確認できた話者のみを話者台帳へ計上し、発話未確認の出席者は別枠（「未発言・または音声未特定」）へ記載する。
3. **入力2モード ＆ 先入観汚染防止**：
   - **モードA（音声・動画のみ）**：`prepare_audio.py` で前処理・分割したクリーン音声を直接聴取して文字起こし。
   - **モードB（音声＋参考テキスト／旧議事録あり）**：**必ず先に実音声を直接聴取して話者台帳・逐語を構築**し、参考テキストは後段の固有名詞・聞き逃し差分確認のみに使う（食い違いは100%実音声を正本とする）。
4. **4段階ラベリング規約（無理に話者を確定させない）**：

| レベル | 表記例 | 適用条件（厳格） |
| :--- | :--- | :--- |
| **Lv.1 確定実名** | `山田課長` | 音声内で名乗った／明確に呼ばれた＋声質一貫で **確信度：高** の場合のみ |
| **Lv.2 推定候補付き仮ID** | `話者A（男性・進行役／山田課長？）` | 文脈から有力候補はあるが決定的根拠がない場合（**断定禁止**） |
| **Lv.3 匿名一貫ID** | `話者B（女性・声高め）` | 実名不明だが声質・音質から同一人物として追跡できる場合 |
| **Lv.4 特定不能** | `話者不明（遠距離）` / `話者不明（重複）` | 騒音・距離・反響・重複等で既存話者と紐づけられない場合（**既存話者へ無理に吸収しない**） |

5. **相槌ズレ防止・不確実箇所マーキング**：短い相槌では話者を切り替えない。聞き取れない箇所は創作せず `[聴取不能: MM:SS付近（騒音/距離）]` / `[要確認: ○○？]` と明記し、第1部（要約）でも未確定話者を実名化しない。

---

## 2. 推奨モデル・4フェーズ標準パイプライン（1パス同時生成の禁止）

- **推奨モデル**：`Gemini 4 Carbon (Medium/High)` または `Gemini 4 Neon (High)`。特段の指定がない限り **Phase 0 → Phase 3** まで一気通貫で実行する。

### Phase 0: 音響診断・前処理（元ファイル不変）
```bash
python "<skill_dir>/scripts/prepare_audio.py" "<audio_path>" --out-dir "work/<meeting_slug>"
```
- 自動判定プロファイル（`standard` / 大会議室・残響向け `large_room`［8分分割］ / `light` / `raw`）と `manifest.json` 仕様は [`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) §1 参照。

### Phase 1: 話者台帳（Speaker Roster）＋ ケバ取り逐語記録
1. `manifest.json` 順にクリーン音声を直接聴取し、先に **話者プロファイル表**（未確定話者は「初出時刻＋代表発言要約」必須）を固定する。
2. ケバ取り（無意味なフィラー除去のみ・**要約や言い換え厳禁**）の逐語記録を作成し、`transcripts/YYYY-MM-DD_<会議名>_transcript.md`（UTF-8 BOMなし）に保存する。トピック見出し（`### 3-x.`）＋話者ヘッダー太字行（`**【MM:SS】話者名**`）＋150〜250字ごとの意味段落改行を厳守（詳細：[`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) §2.1）。

### Phase 2: 完全版議事録（MD ＋ Google Docs 2形式標準出力）
1. `transcripts/..._transcript.md` と辞書のみを根拠に、基本情報＆話者表・第1部（詳細構造化要約）・第2部（逐語全文）を `outputs/YYYY-MM-DD_<会議名>.md` に保存する。
2. 直後に `export_gdoc.py` で日本語A4最適化 Google ドキュメント（`.gdoc.json` 同期メタ付）を自動生成する（事前に `list_plugin_accounts` で `gdocs` 接続を確認）：
   ```bash
   python "<skill_dir>/scripts/export_gdoc.py" "outputs/YYYY-MM-DD_<会議名>.md"
   ```

### Phase 3: 独立QA検証（Maker-Checker）
- 読取専用検証役（`qa-verifier` 等）により、①要約での話者/数値/決定事項の捏造ゼロ、②Lv.2〜4話者の勝手な実名断定ゼロ、③`[聴取不能]`/`[要確認]` の推測補完ゼロ、④逐語欠落・時刻逆転・BOM混入ゼロ、⑤`gdocs readonly export <DOC_ID> --format png` の代表ページ（**3枚以下**）視覚監査を確認し、`PASS` 後に `.md` と Google Docs リンクを報告する。

---

## 3. 話者確定更新 ＆ 後段連携（Calendar / ToDo / NotebookLM）

- **話者確定の一括反映**：`scripts/replace_speaker.py` 実行後、必ず **①話者表・②未発言者欄・③要確認欄・④`export_gdoc.py --update <DOC_ID>`** の4点セットを更新する（詳細：[`references/pipeline-and-gdoc-spec.md`](references/pipeline-and-gdoc-spec.md) §3）。
- **次回日程＆ToDo一括登録（公式 `gwscli`）**：抽出された候補を表形式で提示し、[`sync_workspace_items.py`](../gwscli/scripts/sync_workspace_items.py) で事前認証確認・重複検知・ToDo一括登録・カレンダー予定作成を実行する（[gwscli](../gwscli/SKILL.md) 参照）。
- **NotebookLM 投入＆音声解説**：`gemini-notebook` MCP の `add_text_source` で投入。音声解説生成時は過去ソース混入を防ぐため **①「すべて選択」解除 ➔ ②今回の議事録1件のみ選択 ➔ ③事実のみ解説するプロンプト指定** を厳守する。

## 4. 付属スクリプト
- `scripts/prepare_audio.py`：音響診断・プロファイル自動選択・無音境界チャンク分割
- `scripts/export_gdoc.py`：A4最適タイポグラフィ Google Docs 変換・`--update` 再同期
- `scripts/replace_speaker.py`：話者ラベル安全一括置換
- `scripts/generate_minutes.py`：Phase 2 プロンプト組立補助

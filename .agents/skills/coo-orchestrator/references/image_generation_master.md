# AI画像・イラスト生成マスター仕様（最新 Nano Banana 動的解決 ＆ GPT-Image 2.6+ 緻密性基準）

`global-master-rules` §7 から参照される全ワークスペース共通の AI 画像生成・編集リファレンス。

## 1. 基本原則（指定なし時のマスター既定動作）
1. **最新 Nano Banana 自動解決**: モデル未指定（`-m auto` 既定）でも [`banana_image.py`](../../../scripts/banana_image.py)（全PC同期先：`~/.local/bin/banana_image.py`）が Gemini API `v1beta/models` から最新の安定版 `gemini-nano-banana-*`（現在 `gemini-nano-banana-3`、将来の上位版へ自動追従・24hキャッシュ付・廃止 `2.5` 系除外）を動的選択する。モデル固定・プロファイル注入ができない AGY 内蔵 `image-generator` サブエージェントは使用しない（`org_guard.js` で自動誘導）。
2. **解像度ではなく「描き出すイラストの緻密性」最優先（GPT-Image 2.6+ 基準）**:
   - 既定で `--style-profile gpt26-dense` と `--thinking-level high`（課金対象外の中間思考画像による空間・遮蔽計画）を自動適用し、繊細な線画・エッジ制御・多層照明と微細陰影・材質テクスチャ・主役から背景小物までの高い情報密度を強制する。
   - 出力ピクセル解像度は無駄に肥大化させず既定 `1K`（`read_file` の `1.5 MiB` 上限内で即視覚監査可能）とし、印刷・大判納品時のみ `2K` / `4K` / `8K` を指定する。
3. **日本語テキスト破綻ゼロの2方式**:
   - **方式A（推奨：文字分離＋後乗せ合成）**: `--no-embedded-text`（必要に応じ `--transparent`）で文字なし高緻密イラスト／RGBA透過素材を生成し、日本語タイポグラフィは HTML/CSS（Edge Headless）・SVG・Illustrator/Photoshop・Pillow で1文字の狂いもなく合成する。
   - **方式B（レイヤーSVG／直接描画＋拡大視覚QA）**: `--svg-layers`（`svg_layering`：編集可能な `<text>` 付き `.svg`＋`.png` 同時出力）またはクォート明示で生成し、必ず `read_file` で実画像を拡大監査する。1文字でも誤字・崩れ・密度不足があればリトライまたは後乗せ修正するまで完了・納品しない。
4. **OpenAI エンジン併用**: 環境変数 `OPENAI_API_KEY` が設定済みの環境でネイティブ OpenAI 描画が必要な場合は `--engine openai`（既定 `gpt-image-2.6`、`quality="high"`）を呼び出し可能。

## 2. 標準コマンド例（Win/Mac 共通ゼロ依存）
```powershell
# 0. 最新モデル動的解決・APIキー診断
python "$HOME/.local/bin/banana_image.py" doctor

# 1. 標準：最新 Nano Banana ＋ GPT-Image 2.6+ 緻密イラスト生成（既定: gpt26-dense / thinking=high / 1K）
python "$HOME/.local/bin/banana_image.py" generate "精密な木造建築と四季の庭園の俯瞰イラスト" -o "02_Creative_Dept/illustrator/drafts/<project>/hero.png" --aspect-ratio 16:9

# 2. 日本語バナー・図版用：文字なしRGBA透過素材生成（後段で正確な日本語フォントを合成）
python "$HOME/.local/bin/banana_image.py" generate "精密な真鍮製コンパスと歯車のモチーフ" -o "02_Creative_Dept/photoshop/drafts/<project>/motif.png" --transparent --no-embedded-text

# 3. 編集可能な <text> レイヤー付き SVG ＋ PNG プレビュー同時出力（Nano Banana 3 専用）
python "$HOME/.local/bin/banana_image.py" generate "クリーンな技術インフォグラフィック背景とアイコン群" -o "02_Creative_Dept/illustrator/drafts/<project>/poster.svg" --svg-layers --aspect-ratio 3:4
```

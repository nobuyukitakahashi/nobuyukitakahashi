# Obsidian × Google Flow 完全連携ワークフロー仕様書（Video Studio Bridge）

本仕様書は、動画制作の **企画書・シナリオ案・コンテ原案の壁打ち（Obsidian Vault）** と **Google Flow × Gemini API 3層ハイブリッド動画制作（`/gemini-video`）** を、単一正本（SSOT）を崩さずにシームレスに双方向連携させるための正本リファレンスである。

---

## 1. 全体アーキテクチャ（SSOT 境界 ＆ 自動還流）

```mermaid
flowchart LR
    subgraph OBS["Obsidian Vault（思考・壁打ちの正本）"]
        D["Video_Studio/00_Video_Studio_Dashboard.md\n& Video_Projects.base"]
        P["Video_Studio/Projects/<案件>/\n00_プロジェクトハブ.md\n01_企画書.md\n02_シナリオ案.md\n03_コンテ原案.md\nStory_Board.canvas"]
        D --- P
    end

    subgraph AGY["AGY + obsidian_bridge.py"]
        W["obsidian MCP 壁打ち編集\n(read_note / patch_note / update_frontmatter)"]
        C["obsidian-compile\n(Markdown ➔ storyboard.json 検証・変換)"]
        E["obsidian-export\n(plan出力JSON ➔ Obsidian逆流)"]
        S["obsidian-sync\n(ステータス・進捗表・監査ボード自動還流)"]
    end

    subgraph PROD["02_Creative_Dept ➔ Google Flow ➔ 04_Delivery_Dept（制作の正本）"]
        SB["02_Creative_Dept/<genre>/drafts/<案件>/\nstoryboard.json / flow_agent_brief.md"]
        FL["flow-prep ➔ browser (Google Flow)\n➔ flow-ingest --compose --audit"]
        QA["qa-verifier 検収 ➔ 04_Delivery_Dept 納品"]
        SB --> FL --> QA
    end

    P <--> W
    P --> C --> SB
    SB -. "AI初稿から壁打ち" .-> E -.-> P
    FL -- "自動還流" --> S --> P
    QA -- "納品記録" --> S
```

### 破綻させない SSOT（単一正本）原則
- **壁打ちフェーズの正本＝Obsidian Vault**（`Video_Studio/Projects/<案件>/`）：何度書き換えても Git リポジトリ（`nobuyukitakahashi`）を汚さず、Google Drive 同期競合も起こしにくい。
- **制作・動画生成の正本＝`02_Creative_Dept/<genre>/drafts/<案件>/storyboard.json`**：コンテ確定時に `obsidian-compile` で片方向コンパイルして制作へ渡す。
- **ステータス還流＝自動・冪等**：`flow-prep` / `flow-ingest` / `storyboard-run` は `storyboard.json` 内の `obsidian_source` を自動検知し、`00_プロジェクトハブ.md` の frontmatter と `<!-- AGY_PRODUCTION_SYNC_START -->`〜`END` ブロックだけを安全に書き戻す（人間の手書きメモは一切上書きしない）。

---

## 2. Obsidian Vault ディレクトリ構成（Win / Mac 4台自動解決）

`obsidian_bridge.py` は `--vault` ➔ `OBSIDIAN_VAULT_PATH` ➔ `~/.gemini/config/mcp_config.json`（`mcpServers.obsidian.args`）➔ `<DriveRoot>/obsidian` の順で Vault を自動解決する。

```text
<Obsidian Vault>/
├── JIN_PA/
│   └── 00_JIN_Dashboard.md                 # Video Studio への相互リンク
└── Video_Studio/
    ├── 00_Video_Studio_Dashboard.md        # 動画制作コントロールセンター
    ├── Video_Projects.base                 # Obsidian Bases（Active / Cards / Delivered ビュー）
    ├── _assets/                            # 還流された audit_board.png 格納先
    ├── _templates/                         # 手動新規作成用テンプレート3種
    │   ├── tpl_01_企画書.md
    │   ├── tpl_02_シナリオ案.md
    │   └── tpl_03_コンテ原案.md
    └── Projects/
        └── <案件スラッグ>/
            ├── 00_プロジェクトハブ.md      # type: video_project_hub（Base集約対象）
            ├── 01_企画書.md                # 背景・目的・ターゲット・法務チェック
            ├── 02_シナリオ案.md            # ナレーション原稿（自動抽出対象）・BGM案
            ├── 03_コンテ原案.md            # Cut別メタデータ・prompt / keyframe ブロック
            └── Story_Board.canvas          # 企画➔シナリオ➔コンテのビジュアル俯瞰ボード
```

---

## 3. コマンドリファレンス（Win / Mac 共通）

```bash
# macOS
GV="$HOME/.gemini/config/skills/gemini-video/scripts/gemini_video.py"
# Windows (PowerShell)
# $GV = "$HOME\.gemini\config\skills\gemini-video\scripts\gemini_video.py"
```

1. **Video Studio 基盤の初期構築（または診断）**:
   ```bash
   python3 "$GV" doctor
   python3 "$GV" obsidian-init --setup-only
   ```
2. **新規案件の立ち上げ（ゼロから壁打ち開始）**:
   ```bash
   python3 "$GV" obsidian-init 2026-12-06_brand_pr \
     --title "地域ブランド30秒PR動画" --client "自社" \
     --concept "朝の南アルプスと職人の手仕事を描く" \
     --genre davinci --engine hybrid --aspect-ratio 16:9 --resolution 1080p --scenes 4
   ```
3. **AI 初稿（`plan`）を Obsidian へ逆流して壁打ち**:
   ```bash
   python3 "$GV" plan "南信州の四季を描く30秒PR" --preset flow_hybrid_30s --with-narration --with-bgm --project 2026-12-06_seasons
   python3 "$GV" obsidian-export 02_Creative_Dept/davinci/drafts/2026-12-06_seasons/storyboard.json --client "飯田市"
   ```
4. **コンテ確定 ➔ バリデーション ＆ `storyboard.json` コンパイル**:
   ```bash
   python3 "$GV" obsidian-compile 2026-12-06_brand_pr --validate-only
   python3 "$GV" obsidian-compile 2026-12-06_brand_pr
   ```
5. **Google Flow 3層ハイブリッド実行（自動で Obsidian へ進捗＆監査ボード還流）**:
   ```bash
   python3 "$GV" flow-prep 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json \
     --project 2026-12-06_brand_pr --genre davinci --engine hybrid \
     --generate-keyframes --run-api-scenes --with-narration --with-bgm
   # ➔ browser サブエージェントで Google Flow 生成・ダウンロード
   python3 "$GV" flow-ingest 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json \
     --project 2026-12-06_brand_pr --genre davinci --from-downloads --compose --audit
   ```
6. **QA 合格・最終納品ステータスの記録**:
   ```bash
   python3 "$GV" obsidian-sync 02_Creative_Dept/davinci/drafts/2026-12-06_brand_pr/storyboard.json \
     --status delivered \
     --delivery-path 04_Delivery_Dept/outputs/davinci/2026-12-06_brand_pr/
   ```

---

## 4. `03_コンテ原案.md` 記述規約（パーサー仕様）

- **Frontmatter**: `genre`, `engine` (`flow` / `api` / `hybrid`), `aspect_ratio` (`16:9` / `9:16`), `resolution` (`360p` / `720p` / `1080p` / `4k`), `transition`, `transition_duration`, `narration_voice`, `narration_style`, `bgm_prompt` を定義。
- **カット見出し**: `### Cut 01: タイトル`（`Scene` / `カット` / `シーン` も許容）。番号重複はエラー。
- **箇条書きメタデータ**:
  - `- engine: flow` または `api`
  - `- duration: 8`（`3`〜`15` 秒の整数）
  - `- flow_model: Veo` / `- flow_thinking: 高` / `- flow_count: 1`（`engine: flow` 時）
  - `- first_frame:` / `- last_frame:`（任意。相対または絶対画像パス）
  - `- visual_ja:` / `- narration_ja:`（日本語演出・ナレーションメモ）
- **プロンプトブロック**:
  - ```` ```prompt ````：必須。動画生成プロンプト（Google Flow / Gemini Omni 入力用）。
  - ```` ```keyframe ````：任意。参照キーフレーム画像プロンプト（最新 Nano Banana 動的解決入力用）。
- **ナレーション統合優先度**: `02_シナリオ案.md` の `## ナレーション原稿` 内コードブロックを優先抽出し、未記入時は各カットの `narration_ja` を結合する。

---

## 5. AGY チャット運用プロトコル（壁打ち ➔ 制作）

1. ユーザーから「Obsidian で動画企画を壁打ちしたい」と依頼されたら、まず `obsidian-init` でプロジェクト一式を生成し、以降は `obsidian` MCP（`read_note` / `patch_note` / `update_frontmatter` ※`frontmatter` は必ず JSON object を渡す）で `01_企画書.md` ➔ `02_シナリオ案.md` ➔ `03_コンテ原案.md` を対話更新する。
2. ユーザーが「コンテ確定」「Flow で作って」と指示したら、`obsidian-compile` で `storyboard.json` を生成し、そのまま `flow-prep` ➔ `browser` サブエージェント ➔ `flow-ingest --compose --audit` ➔ `qa-verifier` ➔ `04_Delivery_Dept` 納品 ➔ `obsidian-sync --status delivered` まで一気通貫で遂行する。

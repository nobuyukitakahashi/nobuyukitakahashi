# Google AI Media & Notebook API 巡回・検収済みマージ提案レポート（2026-12-16）

- **巡回日時**: 2026-12-16 07:30–07:41 JST
- **ベースラインレポート**: [`ai_capability_latest.md`](ai_capability_latest.md) / [`ai_capability_snapshot.json`](../state/ai_capability_snapshot.json)
- **Tier 1 ステータス**: `[APPLIED & PUSHED on main (80d1825)]`（`qa-verifier` PASS → `--save-snapshot` → `sync_pc_env.ps1` `OK=19/WARN=0/FAIL=0` → `main` push 済み）
- **Tier 2 ステータス**: `[READY TO MERGE on feat/lyria-4-bgm-integration]`（実装＋ユニットテスト＋`qa-verifier` 独立検収 **PASS** 完了）

---

## 1. 巡回検出サマリー（Live API / PyPI / Discovery / Web公式発表）

| 監視対象 | 前回ベースライン | 今回検出 (2026-12-16) | 分類 | 対応状況 |
| :--- | :---: | :---: | :---: | :--- |
| PyPI `google-genai` | `3.9.0` (Repo Min `3.8.0`) | **`3.10.0`** (2026-12-15公開) | **Tier 1** | `main` 適用・全PC同期完了 |
| 廃止モデル (`lyria_music`) | `lyria-realtime-exp` | **Live API 除外** (12/08終了) | **Tier 1** | コード内0件確認・スナップショット除外 |
| 新規 GA モデル (`lyria_music`) | `lyria-3.5` | **`lyria-4`** (12/15 GA) | **Tier 2** | `feat/lyria-4-bgm-integration` で実装・QA PASS |
| `nano_banana` / `omni_video` / `tts` | `gemini-nano-banana-3` / `gemini-omni-1.2-flash` / `gemini-3.8-flash-tts` | 変更なし | — | 維持 |
| Gemini Notebook API Discovery | `v1` (8メソッド) | `v1` (8メソッド・変化なし) | — | 維持 |

### Web公式リリースノート（`ai.google.dev` / `blog.google`）確認事項
1. **Lyria 4 (`lyria-4`) GA リリース（2026-12-15）**:
   - Paid tier 専用（`$0.10`/リクエスト、各編集ターン含む）。48 kHz ステレオ、45秒〜5分の楽曲生成、Plan-First 構造設計、テキスト生成＋インストゥルメンタル音声参照（WAV/MP3, 3秒〜約5分）＋`previous_interaction_id` によるマルチターン曲/ステム編集に対応。`v1beta` Interactions API（推奨タイムアウト `300_000` ms = `300s`）を使用。
   - `google-genai v3.10.0`（2026-12-15）にて `interactions.Model` enum へ `lyria-4` が正式追加（併せて `MediaProcessing.AUTO` enum・`cache_control` 応答除外修正）。
2. **`lyria-realtime-exp` 終了（2026-12-08）**:
   - `BidiGenerateMusic` / `live.music.connect` 含め公式シャットダウン。リポジトリ内参照は0件を確認し、ベースラインスナップショットから除外済み。
3. **`gemini-4-argon` Deprecation 告知（2026-12-15）** *(参考情報)*:
   - AI Studio で選択不可となり、`gemini-4-carbon` へ自動ルーティング開始（`v1beta/models` 一覧には残存）。リポジトリのアクティブなスキル・スクリプト内参照は既に0件であることを `git grep` で確認済み。
4. **Google Flow × Nano Banana 3（2026-12-08）・Gemini Notebook API**:
   - Google Flow 側の Nano Banana 3 統合エディタ・レイヤー抽出・8Kアップスケールは前回進化（v58.9）で反映済み。
   - Gemini Notebook API (`https://notebook.googleapis.com/v1` / リモートMCP `https://notebook.googleapis.com/mcp`) は Early Access Public Preview（個人 Google アカウント OAuth 2.0・100 RPM）のまま変更なく、削除 / Q&A クエリ / Audio Overview / Workspace 対応の API 公開は未到達。

---

## 2. Tier 1 完了記録（`main` コミット `80d1825`）

- **変更内容**:
  - [`gemini_video.py`](../../.agents/skills/gemini-video/scripts/gemini_video.py): `MIN_GENAI_VERSION = (3, 10, 0)` / `MIN_GENAI_VERSION_STR = "3.10.0"` へ引上げ。
  - [`test_gemini_video.py`](../../.agents/skills/gemini-video/scripts/test_gemini_video.py): `< 3.10.0` 否定・`>= 3.10.0` 肯定の境界テスト更新。
  - [`cli-and-workflows.md`](../../.agents/skills/gemini-video/references/cli-and-workflows.md): SDK 要件表記を `>= 3.10.0`（現行 `3.10.0`）へ更新。
  - [`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh): 管理 venv のバージョン判定を `(3, 10, 0)` へ更新。
  - [`ai_capability_radar.py`](../../.agents/scripts/ai_capability_radar.py): フォールバック最小値を `"3.10.0"` へ更新。
- **検証・同期実測**:
  - `qa-verifier` 独立検収 **`PASS`**（`verify_org.py` PASS・`test_ai_capability_radar.py` 3/3 OK・`test_verifiers.py` 16/16 OK・`test_gemini_video.py` 17/17 OK）。
  - `ai_capability_radar.py scan --save-snapshot` 実行後、2周目 `scan` で `diff.has_changes: false`（冪等性）を確認。
  - `sync_pc_env.ps1` 実行で `OK=19 / WARN=0 / FAIL=0`、`gemini_video.py doctor` で `google_genai_version: "3.10.0"`, `google_genai_up_to_date: true` を確認し `origin/main` へプッシュ済み。

---

## 3. Tier 2 検収済みマージ提案（ブランチ：`feat/lyria-4-bgm-integration`）

### 実装変更一覧
1. **[`gemini_video.py`](../../.agents/skills/gemini-video/scripts/gemini_video.py)**:
   - `DEFAULT_BGM_MODEL = "lyria-4"` へ更新。
   - 単一ペイロード構築関数 `build_bgm_request_payload()` を新設し、`--dry-run` と実リクエスト（`generate_bgm_audio()`）を統一。空プロンプト時は `ValueError` 送出。
   - `generate_bgm_audio()` の既定タイムアウトを `300` 秒・`api_version="v1beta"` へ変更。`reference_audio`（`resolve_asset()` による Files API アップロード＋`audio` / `text` マルチモーダル入力配列）および `previous_interaction_id`（マルチターン曲・ステム編集・延長）に対応。
   - `interaction.output_text`（構造プラン・歌詞）と `output_audio.mime_type` の抽出・返却（`steps` フォールバックとの重複防止含む）を実装。
   - CLI `bgm` サブコマンドに `--reference-audio` / `-a`・`--previous-interaction-id` / `-p` を追加（`--timeout` 既定 `300`）、`build_usage_guide()` も更新。
2. **[`SKILL.md`](../../.agents/skills/gemini-video/SKILL.md) / [`cli-and-workflows.md`](../../.agents/skills/gemini-video/references/cli-and-workflows.md) / [`flow-hybrid-architecture.md`](../../.agents/skills/gemini-video/references/flow-hybrid-architecture.md)**:
   - `lyria-4`（48kHz ステレオ / 45秒〜5分 / 音声参照 `-a` / マルチターン編集 `--previous-interaction-id` / Paid tier 情報）へ整合更新（`SKILL.md` は 35行・`2,851 B` のまま Zero-Net-Bloat 維持）。
3. **[`test_gemini_video.py`](../../.agents/skills/gemini-video/scripts/test_gemini_video.py)**:
   - 既定 BGM モデル検証を `lyria-4`（`v1beta` / `300s`）へ更新し、新規テスト `test_lyria4_bgm_reference_audio_multiturn_and_mock_e2e`（音声参照・マルチターン編集 dry-run、空プロンプト拒否、`v1beta` モック E2E）を追加。

### 独立 QA 検収・テスト実測結果
- **`qa-verifier` 判定**: **`PASS`**
- **`test_gemini_video.py`**（`~/.gemini/venvs/gemini-video/Scripts/python.exe`）: **`Ran 18 tests -> OK`**
- **`test_ai_capability_radar.py`**: **`Ran 3 tests -> OK`**
- **`verify_org.py`**: **`STATUS: PASS`**（`eval_harness_passed: true`, `direct_delivery_violations: 0`）
- **CLI 実測（`--dry-run`）**: `bgm "Test track" -a riff.wav -p v1_test --dry-run` にて `status="DRY_RUN"`, `model="lyria-4"`, `api_version="v1beta"`, `timeout_sec=300` を確認。

### マージ手順（オーナー確認後）
```powershell
git checkout main
git merge --no-ff feat/lyria-4-bgm-integration
git push origin main
```

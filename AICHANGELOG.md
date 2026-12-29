# AI変更履歴 (AICHANGELOG)

## 2026-12-29 (v60.5): Google GNM V4 Ecosystem（Body / Head / OpenXR / Head Prediction / Semantic CVAE）× Blender 5.3 完全制御・全身合体・動画フェイシャルキャプチャ統合（常時ルール ±0 B・FM ±0 B・両ブリッジ selftest --strict PASS×2・verify_org --strict-ratchet PASS・独立 qa-verifier PASS）

### 変更理由
1. Google 公式パラメトリック3D人体モデル **GNM V4**（`body` / `head` / `openxr_head`）および **GNM Head Prediction**（729点ランドマーク `GLR`・3D回帰 `GMR`・JAX精密最適化 `FirstOrderFitter`・LiteRT `OpenXR ExpressionMapper`・`Semantic CVAE Sampler`）の全エコシステムを取り込み、常時コンテキスト増 `±0 B`（Zero-Net-Bloat）のまま Blender 5.3 ネイティブ資産（`.blend` / `.glb` / `.mp4` / カメラ整合VFX / 全身アニメーション）としてワンストップ制御できるようにするため。

### Before / After
- **GNM V4 Shape × Blender 5.3 ネイティブ88ボーン構築ブリッジ（[`gnm_blender_bridge.py`](.agents/skills/blender/scripts/gnm_blender_bridge.py)・[`gnm-human-model.md`](.agents/skills/blender/references/gnm-human-model.md)・[`blender/SKILL.md`](.agents/skills/blender/SKILL.md)）**: 外部 `pip` 依存ゼロのデュアルランタイムCLI（`fetch` / `catalog` / `build` / `selftest --strict`）を新設。右手系純粋回転 $C \in SO(3)$（Z-up・`-Y`正面・`Z=0`接地）、37,000オールクアッド＋7 UDIMマテリアル（光学クリア角膜・Clay無彩色統一）、頂点グループ衝突ゼロ `mask_<name>` 分離、C++ネイティブ `SWING_TWIST_Y` ドライバ88ボーンArmature、68種OpenXR表情変換（$\lambda=10^{-4}$）および EEVEE H.264 `.mp4` 書き出しを実装し、公式LBS数式との全37,105頂点最大誤差 `2.017e-05 m < 1e-4 m` を達成。
- **写真・複数視点・単眼動画からの3D顔復元 ➔ 全身 `GNM Body` 段差ゼロ合体 ＆ Semantic CVAE（[`gnm_prediction_bridge.py`](.agents/skills/blender/scripts/gnm_prediction_bridge.py)）**: 隔離 Python 3.12 推論環境（`~/.cache/gnm/prediction_venv`、`tensorflow`/`mitsuba` 除外）への自動ディスパッチCLI（`setup-prediction` / `predict-image` / `predict-video` / `apply-capture` / `sample-semantic` / `selftest --strict`）を新設。Quad-BFS 厳密17,821頂点全単射、20リング離散調和関数（$Lw=0$）× $C^2$ `smootherstep` 広帯域フェード、公式 `IdentityPriorLoss({"teeth": 100.0})` 準拠 GMR Tikhonov 事前正則化、`fit_head_residual` Shape Key 焼込により、顔形状誤差 `0.000 mm`・首境界段差 `0.000 mm`・鎖骨ドーナツ膨張ゼロ（`0.452 mm`）を実現。さらに $R_X(\pi)$ 正立 `--match-camera`（OpenCV再投影誤差 `5.8e-05 px`）、`EDGE_XXS` 高速ROIトラッカー2段階動画キャプチャ、双方向アニメーション（`openxr` / `pca_exact`）を実装。進化ログ [`evolution_20261229_v60_5_gnm_ecosystem_blender_bridge.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261229_v60_5_gnm_ecosystem_blender_bridge.md) 記録。

---

## 2026-12-29 (v60.5): ワークスペース全体の Google Gemini 専用完全統一クリーンアップ — ルール・Obsidian同期・`banana_image.py`・`memory_ctl.py`・Hooks からの他社LLM分岐/旧表記撤去 ＆ `banana-dense` 標準化（常時ルール `-35 B` 純減・`eval_harness` 237/237・`test_banana_image` 5/5・`test_memory_handoff` 13/13・`test_gemini_video` 18/18・`verify_org --strict-ratchet` PASS×2・独立 `qa-verifier` PASS）

### 変更理由
1. オーナー明示指示に基づき、ルール・スキル・Obsidian Antigravity プラグイン同期パッチ・画像生成マスターCLI・自動バトンタッチ・Hooks に残存していた他社LLM（Claude / OpenAI ChatGPT・GPT-Image）のモデル選択肢・API接続コード・旧プロファイル名（`gpt26-dense`）をすべて撤去し、Google Gemini シリーズ専用へクリーンアップするため。

### Before / After
- **ルール・スキル・QA基準の Gemini 専用化（[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)・[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)・[`image_generation_master.md`](.agents/skills/coo-orchestrator/references/image_generation_master.md)・[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)・[`07_QA_Dept/AGENTS.md`](07_QA_Dept/AGENTS.md)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md)）**: 旧 Claude モデル表記と OpenAI 併用記述を撤去し、現行 Gemini 専用 全17種カタログおよび Nano Banana 3 高緻密プロファイル `banana-dense` へ統一（`rule_files_total_bytes: 21,963 B ➔ 21,928 B`, `-35 B` 純減）。
- **画像生成・バトンタッチ・PC同期・Hooks の純Gemini化（[`banana_image.py`](.agents/scripts/banana_image.py)・[`memory_ctl.py`](.agents/scripts/memory_ctl.py)・[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`subagent_mcp.js`](.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`test_gemini_video.py`](.agents/skills/gemini-video/scripts/test_gemini_video.py)）**: `banana_image.py` から OpenAI API 接続関数・オプションを削除、`memory_ctl.py` のモデル継承を Gemini のみに制限、Obsidian プラグインのモデル選択肢を Gemini 専用にパッチ更新し、`test_gemini_video.py` の標準 Python モック実行整合を追加。進化ログ [`evolution_20261229_v60_5_gemini_only_cleanup.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261229_v60_5_gemini_only_cleanup.md) 記録。

---

## 2026-12-29 (v60.4): Unattended Radar 提案全件適用 — Drive `(1)` 競合解消＆`heal-git` 孤立同一競合自動除去・`375×812` バナー矢印衝突＆動画 `f0` モーションブラー静止不整合検疫・Drive I/O タイムアウト耐性・空出力 Fail-Closed 防御・`org_guard` 重複定義レジストリ＆`file_not_found` 回復ガイド・ラチェット `5,059 B` 引締（常時ルール `±0 B`・FM `±0 B`・`eval_harness` 218/218×2・`test_verifiers` 43/43×2・`verify_org --strict-ratchet` PASS×2・`verify_all_projects` 41/41 PASS・独立 `qa-verifier` PASS）

### 変更理由
1. [`radar_20261229.md`](05_System_Evolution_Dept/evolution_logs/radar_20261229.md) で検出された①Blender リファレンス ` (1)` 競合コピー残存（および正本実在時の未追跡同一競合コピーを `heal-git` が残す抜け穴）、②Google Drive I/O スパイク時の10秒サブプロセスタイムアウト偽陰性 `FAIL`、③QA 初回差し戻し要因（モバイル `375px` での `.slick-prev` とインセットバナーの `17px` 重なり・動画先頭 `f0` と静止ホールド区間のモーションブラー不一致）、④`backup-manager` 重複定義・`file_not_found` 連鎖・Hook 摩擦、および⑤Terminal-Bench `#3118` 知見に基づく空レポート・0件対象のサイレントパスを常時コンテキスト増 `±0 B` で一括解消するため。

### Before / After
- **Tier 0 ＆ `heal-git` 恒久強化（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`radar_20261229.md`](05_System_Evolution_Dept/evolution_logs/radar_20261229.md)）**: 正本と SHA-256 完全一致を確認した `.agents/skills/blender/references/material-and-scene-recipes-5x (1).md` を削除し、`env_doctor.js heal-git` に未追跡 `?? <stem> (<n>)<ext>` が正本と SHA-256 完全一致する場合の自動除去（不一致時は無削除警告保全）を追加。`check_upstream_radar.py --strict --compact --update-state` で新規差分5件を同期消化。
- **Tier 1 P1：QAプリチェック強化・Driveタイムアウト耐性・空出力 Fail-Closed 防御（[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)・[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)・[`verify_all_projects.py`](07_QA_Dept/scripts/verify_all_projects.py)・[`verify_media.py`](07_QA_Dept/scripts/verify_media.py)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md)）**: `verify_layout_geometry.py` の `web`/`editorial` に `375×812` を追加し、オーバーレイ矢印UIとインセット配置バナー画像/カード/CTAの BBox 衝突検疫（フルブリード背景は除外）を実装。`verify_deliverables.py` に先頭 `f0` と静止区間（`f1..f3`）のエッジ鮮鋭度比・MAE 乖離を検出する `--check-f0-blur`（`--check-loop` 自動併走）を実装。各監査器のサブプロセスタイムアウトを `20〜25s`＋リトライ付きへ強化し、0ファイル成果物・0案件走査・0バイト/ストリーム欠損メディア・白紙DOM・空stdoutのサイレントパスをすべて Fail-Closed 化。
- **Tier 1 P1/P2：`org_guard` 回復ガイド強化・回帰テスト・ラチェット引き締め（[`subagent_mcp.js`](.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`ps_command.js`](.agents/plugins/global-master-rules/scripts/guards/ps_command.js)・[`05_recovery_and_shell_hardening.json`](05_System_Evolution_Dept/state/eval_cases/05_recovery_and_shell_hardening.json)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)・[`org_quality_ratchet.json`](05_System_Evolution_Dept/state/org_quality_ratchet.json)）**: 会話別 `define_subagent` 成功レジストリによる重複定義の事前遮断と `already exists` / `file_not_found`（親フォルダ実在候補列挙付き）/ `Access denied` / 空サマリー応答の `FIX:` 回復ガイドを実装。`org_quality_ratchet.json` の `active_total_skills_frontmatter_bytes` 天井を **`5,074 ➔ 5,059 B`** へ引き締め、`eval_harness.py` **`213 ➔ 218/218 PASS`**・`test_verifiers.py` **`39 ➔ 43/43 PASS`**・`verify_org.py --strict-ratchet` **`STATUS: PASS`**（2サイクル連続）を達成。進化ログ [`evolution_20261229_v60_4_radar_all_proposals_applied.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261229_v60_4_radar_all_proposals_applied.md) 記録。

---

## 2026-12-28 (v60.3): Unattended Radar 提案全件適用 — 常時ルール §9 圧縮ラチェット復帰（`-315 B`）・`blender/SKILL.md` 分離（`-1,555 B` / `warnings=0`）・Cycles OptiX 高速化3原則還流・透過白フチ検疫 `--check-halo`・100MB超PDF直読事前ガード・`ps_command.js` 最短 `FIX:` 化・`upstream_state` 同期・`iidajob.com` `.sql` 可逆 `.gz` 圧縮（`test_verifiers` 39/39×2・`verify_org --strict-ratchet` PASS×2・`verify_all_projects` 41/41 0 warnings・独立 `qa-verifier` PASS）

### 変更理由
1. `radar_20261228.md` で検出された `verify_org.py` ラチェット回帰3件（`d666277` 由来の `rule_files_total_bytes` `+221 B` 超過・`rule_estimated_tokens` `+73` 超過・`blender/SKILL.md` `4,586 B > 4,500 B`）を Zero-Net-Bloat 原則で完全解消するため。
2. 内部軌跡の QA 差し戻し要因（透過前景BOOKの白フチ抜き残り）・100MB超PDF `read_file` クラッシュ・`org_guard` Hook 摩擦を予防的に決定論コード化し、外部レーダーで得た Blender Cycles OptiX 最適化知見を `/blender` リファレンスへ還流するため。

### Before / After
- **Tier 2（[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)）**: §9 を必須2リンク・`verify_storyboard.py --strict`・制約全保持のまま圧縮（`7,436 B ➔ 7,121 B`, `-315 B`）。`rule_files_total_bytes` は **`22,278 B ➔ 21,963 B`**（上限 `22,057 B` 内）、`rule_estimated_tokens` は **`6,037 ➔ 5,948`**（上限 `5,964` 内）へ復帰。
- **Tier 1（[`blender/SKILL.md`](.agents/skills/blender/SKILL.md)・[`material-and-scene-recipes-5x.md`](.agents/skills/blender/references/material-and-scene-recipes-5x.md)・[`verify_render_frame.py`](.agents/skills/blender/scripts/verify_render_frame.py)・[`cli-and-workflows.md`](.agents/skills/gemini-video/references/cli-and-workflows.md)・[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`ps_command.js`](.agents/plugins/global-master-rules/scripts/guards/ps_command.js)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)・[`org_quality_ratchet.json`](05_System_Evolution_Dept/state/org_quality_ratchet.json)）**: `blender/SKILL.md` を **`4,586 B ➔ 3,031 B`**（`warnings_count: 1 ➔ 0`）へ分離し `material-and-scene-recipes-5x.md` に §4.5 Cycles OptiX 高速化3原則（`use_persistent_data` / Mist・Volume分離 / `sample_clamp_direct`）と §4.6 CLI補足を追加。`verify_render_frame.py` に白フチハロー検出 `--check-halo`（内部白被写体誤検知回避付き）を追加、`fs_io.js` に100MB超PDF直読事前遮断ガード（`FIX:` 付き）と `cli-and-workflows.md` §4 分割規約を追加、`ps_command.js` の `&&`/`||`・`rg` 拒否文を最短 `FIX:` 例へ改善。ラチェット上限 `skills_frontmatter_bytes` を `5,074 ➔ 5,059 B` へ自動引き締め。
- **Tier 0（[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・`iidajob.com` バックアップ）**: `check_upstream_radar.py --strict --update-state` でベースライン同期（Cycle 2: 304×26 / 差分0）、`iidajob.com/backups/20261224_c0404_tpm/*.sql` 4件を SHA-256 検証付きで `.sql.gz` 圧縮（`verify_all_projects.py`: `audited=41, critical=0, warnings=0`）。進化ログ [`evolution_20261228_v60_3_ratchet_restore_and_radar_remediation.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261228_v60_3_ratchet_restore_and_radar_remediation.md) 記録。

---

## 2026-12-26 (v60.2): 忖度なし採否助言ルールの永続化（常時ルール `-87 B` 純減）＆ デザイン・アニメ・ゲーム・3DCG表現力4領域自動リサーチ（`creative_craft` 第5ピラー・計32フィード）統合 — DADSカラー常設見送り却下記憶、実測選定8フィード（ETag/304キャッシュ＋専用信号/ノイズフィルタ・他ピラー非汚染）、無人定期監視権限同期（常時ルール `-87 B`・FM `±0 B`・`check_upstream_radar --strict` 32/32×2・`test_verifiers` 39/39×2・`verify_org --strict-ratchet` PASS・独立 `qa-verifier` PASS）

### 変更理由
1. 外部ツール・規格・設計手法の相談に対し、AGY利用方向性・既存環境との重複・維持コスト（Zero-Net-Bloat）の観点で一切忖度なく採否（「見送り」含む）を断言する原則を常時ルールへ定着させつつ、デジタル庁デザインシステム（DADS）カラー体系の常設見送り判断を不変記憶化するため。
2. 毎回LLMにWeb検索させずゼロ追加常駐コストで、デザイン/WebGL・アニメーション・ゲームVFX/シェーダー・3DCGルックデブの4領域から制作転用できる一次表現知見を自動巡回・蓄積する仕組みを既存の省トークン `Unattended Radar` へ統合するため。

### Before / After
- **忖度なし採否原則の永続化 ＆ 却下不変記憶（[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)・[`rejected_proposals.json`](05_System_Evolution_Dept/state/rejected_proposals.json)）**: `global-master-rules/rules/AGENTS.md` §6 に忖度なし採否助言ルールを追加しつつ冗長表現を整理し **`6,508 B ➔ 6,421 B`（`-87 B` 純減）** を達成。併せて DADS 13段階カラー体系の常設見送り根拠と再検討解禁条件を `rejected_proposals.json` へ不変記録。
- **第5ピラー `creative_craft`（8フィード・計32フィード）実測統合 ＆ 定期監視・回帰テスト同期（[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`jin-evolution-radar/sidecar.json`](.agents/sidecars/jin-evolution-radar/sidecar.json)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)・[`sensor-and-workflow-spec.md`](.agents/skills/system-evolution/references/sensor-and-workflow-spec.md)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: 候補RSSを実測検証し、不安定ソース（XML不正・SSL不備・403）を除外した安定8フィード（Codrops・Maxime Heckel・Sakugablog・Stash Media・Simon Schreibt・RealTimeVFX・CG Channel・BlenderNation）を `creative_craft` ピラーへ統合。他4ピラーと分離した `CREATIVE_CRAFT_SIGNAL_RE` / `CREATIVE_CRAFT_NOISE_RE` を実装し、`sidecar.json` の `read_url` 権限と全ドキュメントを5領域32フィードへ統一。`check_upstream_radar.py --strict --compact`（32/32 OK・25〜26/32 304キャッシュ・差分0）、`test_verifiers.py`（39/39）、`verify_org.py --strict-ratchet`（`0 errors / 0 warnings`）の全2サイクル連続 PASS および独立 `qa-verifier` PASS を確認。進化ログ [`evolution_20261226_v60_2_unvarnished_advice_and_creative_craft_radar.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261226_v60_2_unvarnished_advice_and_creative_craft_radar.md) 記録。

---

## 2026-12-25 (v60.1): `/suno-music` ＆ `suno-mcp-plugin` の Suno Premier × Suno Studio 2.1 全面刷新 — 公式MCP（約63ツール）・ブラウザ Studio DAW（`suno.com/studio`）・ローカル48kHz/24bit整音の3層ハイブリッド制御、12パートStemユニティ変換＆MIDI回収、商用権利プロビナンス監査、12h TTL `suno`/`media` JITリース統制、および『飯田まちづくり電力のうた』Studio最大活用パッケージ構築（常時ルール `±0 B`・FM `-169 B` 純減・`test_suno_studio` 6/6×2・`verify_org --strict-ratchet` PASS）

### 変更理由
1. Suno 契約の **Suno Premier**（10,000 credits/月・Suno Studio 2.1 開放＆Studio書き出し無制限・12パートStem・Audio-to-MIDI・Video Track同期）への移行に伴い、旧 Pro 前提の `/suno-music` と `suno-mcp-plugin` を見直し、Suno 上の『飯田まちづくり電力のうた』を MCP 制御＋ブラウザ Studio 制御＋ローカル NLE 連携で最大限に活用できるハイブリッド基盤へ刷新するため（併せて `suno-mcp-plugin` 有効化時に次回 `SessionStart` 自動同期で強制 OFF される競合を解消するため）。

### Before / After
- **3層ハイブリッド制御＆12パートStem/MIDI/商用権利対応（[`suno-music/SKILL.md`](.agents/skills/suno-music/SKILL.md)・[`suno_studio.py`](.agents/skills/suno-music/scripts/suno_studio.py)・[`test_suno_studio.py`](.agents/skills/suno-music/scripts/test_suno_studio.py)・[`premier-studio-hybrid-guide.md`](.agents/skills/suno-music/references/premier-studio-hybrid-guide.md)・[`presets.json`](.agents/skills/suno-music/references/presets.json)・[`cli-workflows.md`](.agents/skills/suno-music/references/cli-workflows.md)・[`suno-v5-metatags-guide.md`](.agents/skills/suno-music/references/suno-v5-metatags-guide.md)・[`suno-mcp-plugin/plugin.json`](.agents/plugins/suno-mcp-plugin/plugin.json)）**: ①Layer 1 公式 MCP（`library-search`/`account-usage`/`audio-create`/`audio-covers-create`/`audio-stems-create`［12パート］/`audio-midi`/`voices-*`）、②Layer 2 内蔵 `browser` × `https://suno.com/studio`（`Open in Studio`・Video Track CMカット同期・1–4kHzナレーション帯域メロディ抜き・Vocal Tune・無制限Studio書き出し）、③Layer 3 ローカル `suno_studio.py`（`-16.5 LUFS` `cm_online_mix` 2パス整音・ミックスバランスを壊さない12パートStemユニティゲイン `48kHz/24bit` 変換 `--master-stems`・`.mid`/`.midi` 回収・Free期間生成曲の遡及商用権誤認を防ぐ `06_Legal_Dept` プロビナンス検査）を実装（`test_suno_studio.py` **`6/6 PASS` × 2サイクル**）。
- **12時間TTL `suno` / `media` JIT プラグインリース統制 ＆ 飯田まちづくり電力 Studio パッケージ（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`README_iiden_premier_playbook.md`](02_Creative_Dept/davinci/drafts/20261225_iiden_suno_premier_studio/README_iiden_premier_playbook.md)・[`song_spec.json`](02_Creative_Dept/davinci/drafts/20261225_iiden_suno_premier_studio/song_spec.json)）**: `suno_studio.py mcp-lease hold|release|status` と `env_doctor.js plugin-profile suno|media` を連携させ、定常時0トークン隔離と音楽制作中12時間の自動OFF防止を両立。既存納品物（`04_Delivery_Dept`）を一切改変せず、『飯田まちづくり電力のうた』全3番の二重歌詞・30秒CM6カット同期マーカー・24.7秒サウンドロゴ復帰設定済みの Studio ハイブリッド実行パッケージを構築。進化ログ [`evolution_20261225_v60_1_suno_premier_studio_hybrid.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261225_v60_1_suno_premier_studio_hybrid.md) 記録。

---

## 2026-12-25 (v60.0): `/system-evolution` Deep 4軸監査 P1〜P5 全件適用 — `kling-ai` ＆ `elevenlabs` リモートMCPのオンデマンドJIT隔離（FM `-987 B`・毎ターン約 `-1,800 tokens` 削減・ラチェットFAIL完全復旧）、`INDEX.md` `-4,080 B` 減算アーカイブ、新設スキル休眠誤判定グレース期間、`org_guard` 決定論ガード強化（`eval_harness` 213/213）、Pre-QA物理・幾何・Anti-Slop 13規則化、Blender 5.3 多態非表示ソケット＆Zone/NamedGrid/3DGS検証（常時ルール `±0 B`・`test_verifiers` 39/39・`verify_org --strict-ratchet` 0 errors / 0 warnings PASS）

### 変更理由
1. `/system-evolution` Deep モード（4軸センサー＋4並列ベンチマーク監査）で検出された①`kling-ai` プラグイン常駐（`935 B`＋21ツール）と `elevenlabs` リモートMCP常駐（約235ツール名露出）による `verify_org.py` ラチェット回帰（`5,425 B > 5,074 B`、常駐MCP `3 > 2`）、②`INDEX.md` の `20 KB` 超過（`21,355 B`）、③当日新設スキルの30日休眠誤判定、④直近285会話の反復ツール失敗（別会話 `brain/` 直読・ディレクトリ直読・会話内 `define_subagent` 重複定義）と `qa-verifier` 差し戻し上位3原因（Mobileスライダー矢印文字被り・ループ動画境界不一致・PDF `/Line` `/AP` 欠落＆一時残骸）、および⑤Blender 5.3 多態ノードの非表示ソケット誤結線を一括解消するため。

### Before / After
- **P1・P2（台帳減算・プラグイン＆MCP JIT統制・新設スキルグレース期間：[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md)・[`INDEX_archive_2026_12_revisions.md`](04_Delivery_Dept/outputs/INDEX_archive_2026_12_revisions.md)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`remote-cli-and-3kit.md`](.agents/skills/remote-agents/references/remote-cli-and-3kit.md)・[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`elevenlabs/SKILL.md`](.agents/skills/elevenlabs/SKILL.md)・[`cli-and-mcp-setup.md`](.agents/skills/elevenlabs/references/cli-and-mcp-setup.md)・[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)）**: `INDEX.md` の中間世代9件をアーカイブ分離して `21,355 ➔ 17,275 B`（`-4,080 B`）へ圧縮し、`remote-agents` に AGY CLI `v1.6.4` 新機能 `agy --hub` を反映。`kling-ai` を既定 `disabled`（案件時のみJIT ON）へ追加し、`elevenlabs` はゼロ依存 `elevenlabs_cli.py` を常駐維持しつつ235ツールのリモートMCPを `-McpProfile full` へ隔離することで、常駐スキル Frontmatter **`5,425 ➔ 4,438 B`（`-987 B`）**・常駐MCP **`3 ➔ 1`** を達成。`mine_trajectories.py` に `scripts/`/`references/` 稼働集計と新設スキルグレース期間を実装。
- **P3（`org_guard` 決定論ガード強化＆シークレット匿名化：[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`subagent_mcp.js`](.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`model_gate.js`](.agents/plugins/global-master-rules/scripts/guards/model_gate.js)・[`hooks.json`](.agents/plugins/global-master-rules/hooks.json)・[`07_model_and_dept_gate.json`](05_System_Evolution_Dept/state/eval_cases/07_model_and_dept_gate.json)）**: `read_file` での別会話 `brain/<other-id>/` 画像直読（`.system_generated/` 除外）・ディレクトリ直読・未展開glob遮断、`transcript.jsonl` 参照による2周目汚染ゼロの会話内 `define_subagent` 重複定義遮断、エラー時キャッシュ済シークレット匿名化（`[REDACTED]`）、グローバル組織スキル実行時の `castvision` 境界分離（`PreToolUse` / `PreInvocation` 双方）を実装（`eval_harness.py` **`203 ➔ 213/213 PASS` × 2サイクル**）。
- **P4・P5（Pre-QA物理・幾何・Anti-Slop 13規則化 ＆ Blender 5.3 ノード検証強化：[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)・[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)・[`design_radar.py`](.agents/scripts/design_radar.py)・[`inspect_node_trees.py`](.agents/skills/blender/scripts/inspect_node_trees.py)・[`procedural-nodes-5x.md`](.agents/skills/blender/references/procedural-nodes-5x.md)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: Mobile `.slick-prev` 等のオーバーレイ操作UIとテキストのBBox衝突検知、0byte未確定ファイル/一時残骸遮断、PDF `/Subtype /Line` 等の `/AP` 欠落検知、`ffmpeg`＋純Python PPM によるループ動画境界 `MAE` 検査、`design_radar.py audit-craft` 新規4規則（`<=350ms`・入場 `ease-in` 警告・見出し文字グラデ遮断・左ボーダー3連警告・`<img>` CLS警告）、および Blender 5.3 多態ノード非表示ソケット（`enabled=False`/`is_unavailable=True`）誤結線・Zone未ペア・`Named Grid`・3DGS属性検査を実装（`test_verifiers.py` **`34 ➔ 39/39 PASS` × 2サイクル**、`verify_org.py --strict-ratchet` **`STATUS: PASS` × 2サイクル**）。進化ログ [`evolution_20261225_v60_0_mcp_jit_preqa_and_5x_nodes.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261225_v60_0_mcp_jit_preqa_and_5x_nodes.md) 記録。

---

## 2026-12-23 (v59.9): 4領域23フィード決定論学習レーダー（xAI Grok Build・ACP・Codex・Eval工学・Design Engineering・Blender 5.xノード）＆ 省トークン差分基盤 — ETag/304キャッシュ＋`--compact`（`-99.2%` 圧縮）、0トークンUIクラフト監査 `design_radar.py audit-craft`、Blender 5.3 実機ソケット逆引き＆結線検証ハーネス `inspect_node_trees.py`、`INDEX.md` `-6,080 B` 圧縮（常時ルール `±0 B`・FM `±0 B`・`test_verifiers` 34/34・`verify_org --strict-ratchet` 0 errors / 0 warnings PASS）

### 変更理由
1. AGY単体の弱点（ハーネス透過性・正確性Eval・UIインタラクション/Anti-Slopクラフト・Blender 5.x ノード手続き開発）を継続的に競合・一次情報から吸収して超えていく仕組みを自動化しつつ、差分ゼロ時の無駄なLLM検索トークン浪費と `INDEX.md` 容量超過警告（`25,481 B > 20 KB`）を根絶するため。

### Before / After
- **4領域23外部フィード決定論監視 ＆ ETag/304 省トークン差分ダイジェスト（[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`sensor-and-workflow-spec.md`](.agents/skills/system-evolution/references/sensor-and-workflow-spec.md)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)・[`jin-evolution-radar/sidecar.json`](.agents/sidecars/jin-evolution-radar/sidecar.json)）**: ①競合ハーネス（xAI `grok-build`・OpenAI `codex`・`claude-code` CHANGELOG・`agent-client-protocol`・`OpenHands`・`12-factor-agents`・LangChain `deepagents`・Martin Fowler・Simon Willison・Addy Osmani）、②正確性Eval（`terminal-bench`・`tau-bench`・UK AISI `inspect_ai`・`promptfoo`・Hamel Husain・Eugene Yan）、③Design Engineering（`vercel-labs/agent-skills`・`emilkowalski/skills`）、④Blender 5.x ノード開発（`code.blender.org`・`blender.org`・`nodebpy`・`NodeToPython`・`MolecularNodes`）の全23フィードを REST API クォータ消費ゼロ＋ETag/304 条件付き取得（2周目 22/23 フィード 304 即時応答）で統合。`--compact` で出力を約 `720 B`（`-99.2%`）に圧縮し、`deep_evolution_audit.py` に新規差分ゼロ時の4並列Web検索スキップゲートを実装。
- **0トークン Design Engineering ＆ Anti-Slop 決定論監査 `audit-craft`（[`design_radar.py`](.agents/scripts/design_radar.py)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)・[`weekly-design-radar/sidecar.json`](.agents/sidecars/weekly-design-radar/sidecar.json)）**: Vercel Web Interface Guidelines・Rauno Freiberg・Emil Kowalski・Impeccable の設計基準（`transition: all` 禁止・非ショーケースUI `<=380ms` 遷移予算・カスタムイージング・`prefers-reduced-motion`・`:focus-visible` なしの `outline: none` 遮断・AIネオングラデ/定型煽りコピー遮断・`100svh`・`tabular-nums`）をLLMトークン0で機械判定する `audit-craft` サブコマンドを追加（外部 `skills.sh` 等の `npx` サプライチェーンリスクを完全回避）。
- **Blender 5.3 実機ソケット逆引き＆結線検証ハーネス ＆ 台帳減算・回帰テスト（[`inspect_node_trees.py`](.agents/skills/blender/scripts/inspect_node_trees.py)・[`procedural-nodes-5x.md`](.agents/skills/blender/references/procedural-nodes-5x.md)・[`blender/SKILL.md`](.agents/skills/blender/SKILL.md)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: Blender 5.3.1 実機から正確な `bl_idname`・有効ソケット識別子・Enum を1秒で逆引きする `catalog` と、レンダリング前に壊れたリンク・未接続出力・空モディファイア・孤立ノード・`Named Attribute` スペル不一致を検出する `verify` を実装。`verify_org.py` のジャンル別スラッグ重複判定を精緻化して `INDEX.md` を `25,481 ➔ 19,401 B`（`-6,080 B`）へ圧縮し、`verify_org.py --strict-ratchet` **`STATUS: PASS`（`0 errors / 0 warnings`）**・`test_verifiers.py` **`31 ➔ 34/34 PASS`**（2サイクル連続）を達成。進化ログ [`evolution_20261223_v59_9_4pillar_learning_craft_and_blender_nodes.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261223_v59_9_4pillar_learning_craft_and_blender_nodes.md) 記録。

---

## 2026-12-22 (v59.8): `/design-system` 4大機能強化 ＆ Mobbin・Stitch Design・Figma 3プラグイン JIT 統合 — `verify_layout_geometry.py`（Web全3画面和文1文字落ち・手書きSVG挿絵遮断・極太`palt`×負字間・ロックアップ軸ズレ・WCAG AA・余白率）、`design_radar.py`（`compare` 並置比較ボード＋`export-design-md`）、12時間TTL付き `design ⇄ core` プラグインプロファイル統制（常時ルール `±0 B`・ローカルFM `±0 B`・`test_verifiers` 31/31・`eval_harness` 177/177 PASS）

### 変更理由
1. 新規導入したデザイン強化3プラグイン（Mobbin・Stitch Design・Figma）と `/design-system` をシームレスに統合するとともに、実測監査で判明した①Web/Editorialモードでの和文1文字落ち・手書きインラインSVG・極太和文文字潰れ・ロックアップ軸ズレ・WCAGコントラスト比の機械検査漏れ、②参考サイトとの実DOM数値＆スクショ並置比較（`compare`）および `DESIGN.md` 自動生成の不在、③3プラグイン常駐時の毎ターン `+16,970 B` 膨張と `SessionStart` 自動同期による `figma` 強制無効化競合を一括解決するため。

### Before / After
- **機械幾何ゲートの抜け穴解消（[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)）**: `web` / `editorial` 全3ブレークポイント（`1440×900` / `768×1024` / `390×844`）で和文1文字落ち（`widow_1char`）・表ラベル折れ・見出し折れを検出し、大型手書きインライン `<svg>` イラスト（単体 `diagram` SVG・`<=32px` アイコン・公式ロゴ除外）の自動遮断、極太和文（`weight >= 800`）の `"palt"` × 負 `letter-spacing` 文字潰れ・ネガティブ `margin-left` 左端突き出し・ロックアップ左軸/幅ズレ（`> 2.0px`）、アルファ合成対応 WCAG 2.1 AA コントラスト比、120点サンプリング余白率（`whitespaceRatio`）＆色面積比計測を実装。
- **参考サイト並置比較 `compare` ＆ `DESIGN.md` 一発生成（[`design_radar.py`](.agents/scripts/design_radar.py)・[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)）**: `design_radar.py compare --ref <URL_or_HTML> --target <HTML_or_URL> [--out-dir <dir>]`（実DOM数値差分表＋左右並置スクショ `side_by_side_compare.png`＋ジャンプ率/角丸率/余白率乖離判定）および `export-design-md`（Stitch/Figma互換 `DESIGN.md`＋`design_spec.json` 同時出力）を追加し、`pipeline-and-rubric.md` §5 に3プラグイン統合プロトコルを策定（`SKILL.md` `4,490 B <= 4,500 B`・FM `±0 B`）。
- **12時間TTL付き `design ⇄ core` プラグインプロファイル統制 ＆ 回帰テスト（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: `env_doctor.js plugin-profile design|core|status`（既定12h TTL・期限切れ時 Fail-Closed で `core` 自動復帰し毎ターン `-16,970 B` 回収）を実装。`org_quality_ratchet.json` の定常天井 `5,074 B` を維持したまま `core` / `design` 双方向で `verify_org.py --strict-ratchet` **`STATUS: PASS`（`0 errors / 0 warnings`）**・`test_verifiers.py` **`28 ➔ 31/31 PASS`**（2サイクル連続）を通過。進化ログ [`evolution_20261222_v59_8_design_system_and_3plugins_upgrade.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261222_v59_8_design_system_and_3plugins_upgrade.md) 記録。

---

## 2026-12-22 (v59.7): `/system-evolution` Deep 4軸監査 P1〜P5 全件適用 — 重複 `obsidian` プラグイン無効化＆有効Frontmatter単調減少ラチェット（毎ターン `-1,995 B` 純減）、Drive作業ツリー `(1)` 無損失修復＆クロスPC `git status` 未水和回復、旧会話Artifact誤書込＆連続エラーLoopDetectionガード、`Gemini Transcribe 1`（1,000語バイアシング）＆ `Gemini Decision 2`（出力0トークンQA事前検査）統合（常時ルール `±0 B`・`eval_harness` 177/177・`test_verifiers` 28/28 PASS）

### 変更理由
1. `/system-evolution` Deep モード（4軸センサー＋4並列ベンチマーク監査）で実測特定された①統合済み外部 `obsidian` プラグイン常駐による毎ターン `+1,995 B`（重複7スキル）のコンテキスト浪費、②Google Drive リネーム競合（`D <orig>`＋`?? <orig (1)>`）と他PCコミット後の `castvision.net` 未水和136ファイルによる `git status` 15秒タイムアウト、③旧会話 `brain/<uuid>/` 誤書込・ブラウザDOM空白一致待機タイムアウト・同一コマンド連続空転（14日間ツールエラー108件）、および④`Gemini Transcribe 1` 1,000語バイアシングと `Gemini Decision 2` 出力0トークンQA事前検査の未接続を一括解決するため。

### Before / After
- **P1・P2（プラグイン減算ラチェット ＆ Drive×Git 自動修復：[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`org_quality_ratchet.json`](05_System_Evolution_Dept/state/org_quality_ratchet.json)・[`verify_all_projects.py`](07_QA_Dept/scripts/verify_all_projects.py)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)）**: `env_doctor.js` の `disableList` に `"obsidian"` を追加して有効スキル Frontmatter を **`6,269 B ➔ 4,274 B`（毎ターン `-1,995 B` / `-31.8%` 純減）** へ圧縮し、`verify_org.py` と `org_quality_ratchet.json` に `active_total_skills_frontmatter_bytes`（天井 `5,074 B`）を追加。`healGitRepo()` に `HEAD` ハッシュ完全一致検証付きの作業ツリー `D <orig>`＋`(<n>)` 自動復元（不一致時無削除警告）と `__pycache__/* (<n>)*.pyc` 除去を追加し、`verify_all_projects.py` に初回タイムアウト時のロック安全確認付き `git update-index -q --refresh` 水和パスを追加（全38案件 `PASS`）。併せて `upstream_state.json` を `agy 1.6.2`（内蔵 `memory` スキル追加）へ更新。
- **P3（旧会話 Artifact 誤書込遮断 ＆ LoopDetection フック：[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`subagent_mcp.js`](.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`06_verifier_failclosed_and_boundaries.json`](05_System_Evolution_Dept/state/eval_cases/06_verifier_failclosed_and_boundaries.json)）**: 別会話UUIDの `brain/<stale-uuid>/` 書込を `PreToolUse` で遮断し、エラー時 `PostToolUse` にブラウザDOMテキスト待機タイムアウト回復ガイドと同一エラー2連続時の LoopDetection（成功時リセット）を実装（`eval_harness` `170 ➔ 177/177 PASS`）。
- **P4・P5（`Gemini Transcribe 1` アンカー ＆ `Gemini Decision 2` 出力0トークンQA事前検査・リファレンス統合：[`prepare_audio.py`](.agents/skills/audio-meeting-minutes/scripts/prepare_audio.py)・[`pipeline-and-gdoc-spec.md`](.agents/skills/audio-meeting-minutes/references/pipeline-and-gdoc-spec.md)・[`gemini_video.py`](.agents/skills/gemini-video/scripts/gemini_video.py)・[`test_gemini_video.py`](.agents/skills/gemini-video/scripts/test_gemini_video.py)・[`ai_capability_radar.py`](.agents/scripts/ai_capability_radar.py)・[`test_ai_capability_radar.py`](.agents/scripts/test_ai_capability_radar.py)・[`ai_capability_snapshot.json`](05_System_Evolution_Dept/state/ai_capability_snapshot.json)・[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)・[`genre-editorial.md`](.agents/skills/design-system/references/genre-editorial.md)・[`genre-diagram.md`](.agents/skills/design-system/references/genre-diagram.md)・[`lyria4-prompt-guide.md`](.agents/skills/flow-music/references/lyria4-prompt-guide.md)・[`sensor-and-workflow-spec.md`](.agents/skills/system-evolution/references/sensor-and-workflow-spec.md)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: `prepare_audio.py` に `--transcribe`・`--glossary`（最大1,000語バイアシング・空応答バックオフリトライ・ライブ実証 PASS）と `Live Translate` 原音正本規約、`MIN_GENAI_VERSION_STR = "3.12.0"` を反映。`verify_deliverables.py` に `--decision-preflight`（`gemini-decision-2` 出力トークン `0` 視覚スクリーニング・ライブ実証 PASS）および `Nano Banana 3` 多層分解・`Lyria 4` 5分構成/多言語翻訳・`WikiSkill` 昇格ゲートを統合（常時ルール `20,665 B`［`±0 B`］、`test_verifiers` `24 ➔ 28/28 PASS`）。進化ログ [`evolution_20261222_v59_7_deep_audit_apply_p1_to_p5.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261222_v59_7_deep_audit_apply_p1_to_p5.md) 記録。

---

## 2026-12-22 (v59.6): `https://deepmind.google/` 公式RSS（`https://deepmind.google/blog/rss.xml`）をシステム進化レーダー＆無人巡回 sidecar 3種へ正式組み込み（gzip自動展開・クロスドメイン重複統合・常時ルール `±0 B`・`test_verifiers` 24/24 PASS）

### 変更理由
1. 従来の `blog.google/technology/google-deepmind/rss/` のみでは、`https://deepmind.google/blog/rss.xml` 独自配信の主要モデル・Antigravity 連携記事（`Gemini Helium`・`Gemini Live Duplex 1`・`Gemini 4 Neon`・`Mass Spec Skills for Google Antigravity` 等）が漏れていたため、`deepmind.google` 本体を正式な定期巡回・差分検知対象へ組み込むため。

### Before / After
- **レーダー本体 ＆ シグナル強化（[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)）**: `BLOG_GOOGLE_FEEDS` に `"deepmind_google": "https://deepmind.google/blog/rss.xml"`（取得上限20件）を追加し、エッジキャッシュ時の `Content-Encoding: gzip`（`\x1f\x8b`）および `deflate` 自動展開（`_decode_http_bytes`）・`blog.google` との正規化タイトル（`&`/`&amp;` ⇄ `and` 統一含む）によるクロスドメイン重複統合（`alternate_links` 保持）・欠落シグナル補完（`Gemini Helium`・`Gemini Live (Duplex) 1`・`transcription for real-world audio`）・フィード別件数統計（`feed_fetched_counts` / `feed_accepted_counts`）を実装。`--strict` 2サイクル連続実測（72ユニーク記事中43ノイズ遮断・29高シグナル採用［うち `deepmind_google` 20件取得/12件採用］・2周目新規差分 `0`）および `test_verifiers.py` **`23` ➔ `24/24 PASS`**（2サイクル連続）を通過。
- **ワークフロー・スキル・無人巡回 sidecar 同期（[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)・[`sensor-and-workflow-spec.md`](.agents/skills/system-evolution/references/sensor-and-workflow-spec.md)・[`jin-evolution-radar/sidecar.json`](.agents/sidecars/jin-evolution-radar/sidecar.json)・[`google-ai-capability-watcher/sidecar.json`](.agents/sidecars/google-ai-capability-watcher/sidecar.json)・[`jin-pa-gemini-radar/sidecar.json`](.agents/sidecars/jin-pa-gemini-radar/sidecar.json)）**: 3種すべての無人定期巡回 sidecar へ `deepmind.google` と `read_url(deepmind.google)` 権限を追加し、`verify_org.py --strict-ratchet` **`STATUS: PASS`**（常時有効ルール `20,665 B`［`±0 B`］・FM `4,274 B`［`±0 B`］・`eval_harness` 170/170・全4 sidecar 検査合格）を確認。

---

## 2026-12-20 (v59.5): Radar 提案 1〜5 全件適用 — `org_guard.js` 5モジュール分割（`106.3KB ➔ <27KB`）・`verify_all_projects.py` 85倍高速化（`3m13s ➔ 2.3s`）・SP `390×844` 厳密計測＆CTA 1文字落ち検知・`sidecar.json` 権限監査・`Gemini Decision 2` レーダー追加・フリート休眠合算＆`auto-git-sync` 減算統合（常時ルール `±0 B`・FM `-128 B` 純減・`eval_harness` 170/170・`test_verifiers` 23/23 PASS）

### 変更理由
1. [`radar_20261220.md`](05_System_Evolution_Dept/evolution_logs/radar_20261220.md) で特定された①環境同期・競合コピー混入防止と `upstream_state.json` 更新、②Google Drive FUSE 上での `verify_all_projects.py` の `git fsmonitor--daemon` 誘発による遅延（`3m13s`）、③`python -c` Hook 摩擦（57.8%）と `ai_capability_radar.py` の `Gemini Decision 2` 未監視・`google-genai 3.12.0` 追従、④`sidecar.json` 権限設定漏れと Windows Headless Edge の `390×844` ➔ `504×749` クランプによる SP メディアクエリ未発火・CTA 1文字落ち見逃し、⑤`org_guard.js`（`106.3 KB`）単一ファイル肥大と単一PC依存の休眠スキル誤判定・重複スキル（`auto-git-sync`）を一括解消するため。

### Before / After
- **環境整合・競合防止 ＆ `verify_all_projects.py` 85倍高速化（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`finish_sync.ps1`](.agents/skills/pc-env-sync/scripts/finish_sync.ps1)・[`finish_sync.sh`](.agents/skills/pc-env-sync/scripts/finish_sync.sh)・[`.gitignore`](.gitignore)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`verify_all_projects.py`](07_QA_Dept/scripts/verify_all_projects.py)）**: `writeJsonAtomic` の Windows FUSE フォールバック＋`.tmp` 削除と `finish_sync` の新規 ` (1)` 競合コピー混入遮断を追加し、`upstream_state.json` を最新化。`verify_all_projects.py` に `-c core.fsmonitor=false --no-optional-locks`・タイムアウト時プロセスツリー回収・4並列監査を導入し、38案件監査を **`3m13s` ➔ `2.26s`**（`critical=0, warnings=0`・残骸プロセス `0`）へ短縮。
- **`python -c` 摩擦低減・`Gemini Decision 2` 監視 ＆ `sidecar.json` / SP `390×844` 事前QA強化（[`verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)・[`ai_capability_radar.py`](.agents/scripts/ai_capability_radar.py)・[`test_ai_capability_radar.py`](.agents/scripts/test_ai_capability_radar.py)・[`ai_capability_snapshot.json`](05_System_Evolution_Dept/state/ai_capability_snapshot.json)）**: `verify_org.py` に `--inspect-files`（インライン `python -c` 不要のサイズ/BOM/構文JSON診断）・全 `guards/*.js` 構文検査・`audit_sidecars()`（`sidecar.json` プロンプトと `access_grants` 静的一致検査）を追加。`verify_layout_geometry.py` に `width < 600` 時の厳密 `iframe + postMessage` ビューポート計測（`390×844` 実発火）と CTA ボタン1〜2文字落ち（`cta_runt_wrap`）検知を実装。`ai_capability_radar.py` に `decision` ファミリー（`gemini-decision-1` / `gemini-decision-2` 実測捕捉）を追加し、管理 venv を `google-genai==3.12.0` へ更新（全関連テスト `32/32 OK`）。
- **`org_guard.js` 5モジュール分割・フリート休眠合算 ＆ `auto-git-sync` 減算統合（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`shared.js`](.agents/plugins/global-master-rules/scripts/guards/shared.js)・[`ps_command.js`](.agents/plugins/global-master-rules/scripts/guards/ps_command.js)・[`fs_io.js`](.agents/plugins/global-master-rules/scripts/guards/fs_io.js)・[`subagent_mcp.js`](.agents/plugins/global-master-rules/scripts/guards/subagent_mcp.js)・[`handoff_stop.js`](.agents/plugins/global-master-rules/scripts/guards/handoff_stop.js)・[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)・[`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)・[`org_quality_ratchet.json`](05_System_Evolution_Dept/state/org_quality_ratchet.json)）**: `org_guard.js` を `5,049 B` の Fail-Closed ディスパッチャ＋5モジュール（各 `< 27 KB`）へ分割。`mine_trajectories.py` に `_private_backup/fleet/` 経由の端末横断稼働スキル合算と正本16スキルの誤廃棄保護を追加。`auto-git-sync` を `pc-env-sync` へ統合廃止してスキル数を `30 ➔ 29`・Frontmatter を `4,402 ➔ 4,274 B`（`-128 B` 純減・ラチェット上限 `5,202 ➔ 5,074 B` 引き締め、常時ルール `20,665 B`［`±0 B`］）とし、2サイクル連続実測（`eval_harness` `170/170`・`test_verifiers` `23/23`・`verify_org --strict-ratchet` PASS）を通過。進化ログ [`evolution_20261220_v59_5_radar_apply_1_to_5.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261220_v59_5_radar_apply_1_to_5.md) 記録。

---

## 2026-12-19 (v59.4): `Gemini Helium`（2026-12-18 公式公開）全PC共通ルール・モデル選定マトリクス・`memory_ctl` 正規化・レーダー状態ファイルへの最新セットアップ（ライブカタログ全23種・`verify_org --strict-ratchet` PASS・テスト 15/15 OK）

### 変更理由
1. 2026年12月18日に Google Antigravity / Gemini Developer API（`gemini-helium-*` / `gemini-4-helium`）へ公開された `Gemini Helium`（`Hydrogen` 後継の効率特化主力モデル・出力トークン40%以上削減・重複ファイル読込54%削減・Orchestrator Executor 対応）および `Orchestrator (Argon)` 終了を含む最新モデルカタログ（全23種）を、アカウント共通マスタールール・選定マトリクス・スクリプト・監視状態へ一括反映するため。

### Before / After
- **共通ルール ＆ モデル選定マトリクス（[`.agents/plugins/global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)・[`.agents/skills/coo-orchestrator/references/model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)・[`.agents/skills/coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)・[`.agents/plugins/global-master-rules/scripts/org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)）**: ライブカタログを2026-12-19実測の全23種へ更新。領域D（定型・軽量・並列サブエージェント量産）・高速日常実装・Orchestrator Executor・`429` 縮退先として `Gemini Helium` を第一選択に組み込み、`Hydrogen` を互換/Enterprise固定・予備枠として明確化（常時有効ルール `20,665 B`［ラチェット上限 `22,057 B` 以内］・スキルfrontmatter `±0 B`）。
- **ハンドオフモデル正規化 ＆ レーダー対応（[`.agents/scripts/memory_ctl.py`](.agents/scripts/memory_ctl.py)・[`test_memory_handoff.py`](.agents/scripts/test_memory_handoff.py)・[`.agents/scripts/ai_capability_radar.py`](.agents/scripts/ai_capability_radar.py)・[`test_ai_capability_radar.py`](.agents/scripts/test_ai_capability_radar.py)）**: AGY最新表示名（`Gemini Helium (High/Extra)`・`Gemini Neon/Carbon/Hydrogen`［`4`省略形］）の正確なモデルID正規化を追加し、`ai_capability_radar.py` の `gemini_4` ファミリーへ `gemini-helium` を追加（`test_memory_handoff` 12/12 OK・`test_ai_capability_radar` 3/3 OK）。
- **監視ベースライン最新化（[`05_System_Evolution_Dept/state/upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`05_System_Evolution_Dept/state/ai_capability_snapshot.json`](05_System_Evolution_Dept/state/ai_capability_snapshot.json)）**: `check_upstream_radar.py --strict --update-state`（`agy 1.6.1`・App `v2.42.0`・ライブモデル23種）および `ai_capability_radar.py scan --save-snapshot`（`gemini-4-helium` 収録）を実行して最新化。

---

## 2026-12-18 (v59.3): OpenAI/Anthropic 先端ハーネス知見の最小厳選導入（`verify_org.py` `FIX:` 修復手順＋ラチェット式ガードレール、`mine_trajectories.py` Dreaming 蒸留出力・常時ルール `±0 B`・`test_verifiers` 19/19 OK）

### 変更理由
1. OpenAI *Harness Engineering*（修復手順入りエラー・Ratcheting Guardrails）および Anthropic *Dreaming*（オフライン記憶蒸留・ノイズ廃棄）のうち、現行 AGY に未実装かつ Zero-Net-Bloat に直結する3施策のみを最小差分で組み込むため。

### Before / After
- **修復手順（`FIX:`）標準添付 ＆ ラチェット式ガードレール（[`07_QA_Dept/scripts/verify_org.py`](07_QA_Dept/scripts/verify_org.py)・[`05_System_Evolution_Dept/state/org_quality_ratchet.json`](05_System_Evolution_Dept/state/org_quality_ratchet.json)）**: 全 `errors` / `warnings` へ具体的な修復手順（`| FIX: ...`）を自動付与し、さらに `warnings_count` / `direct_delivery_violations` / `rule_files_total_bytes` / `rule_estimated_tokens` / `skills_frontmatter_bytes` の単調減少上限（ラチェット）を機械強制（`--strict-ratchet` / `--update-baseline` / `--allow-raise` 対応・破損/欠落時は明示 `FAIL`）。
- **Dreaming 蒸留出力（[`05_System_Evolution_Dept/scripts/mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)）**: JSON レポートへ `dreaming_distillation`（休眠スキルの回収可能バイト数・反復失敗カテゴリの是正層・Hook摩擦・QA品質シグナル・P1/P2優先アクション）を常時出力し、Markdown ダイジェストを書き出す `--dreaming-out` と `--dreaming-min-recurrence` を追加。
- **回帰テスト拡充（[`05_System_Evolution_Dept/scripts/test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py)）**: `TestHarnessUpgradeVerifiers`（3テスト追加、`16` ➔ `19/19 OK`）を追加し、2サイクル連続実測（`verify_org.py --strict-ratchet` PASS・常時ルール `20,557 B`［`±0 B`］維持）を通過。

---

## 2026-12-16 (v59.2): Google Flow Music（`www.flowmusic.app`）× Lyria 4（`v1beta/lyria-4`）ハイブリッド音楽制作スキル `/flow-music` 組み込み ＆ `gemini_video.py bgm` 無圧縮WAV対応（常時ルール `±0 B`・`verify_org` PASS・独立 `qa-verifier` PASS）

### 変更理由
1. 2026年12月15日発表の音楽生成モデル **Lyria 4** を、Google AI Ultra 付帯の **Google Flow Music Member 特典枠**（`www.flowmusic.app`・月30,000クレジット・WAV/Stem書き出し）と **Gemini API（`v1beta` / `lyria-4`）** のハイブリッド方式で最大限活用できる専用スキルを全PC共通環境へ組み込むため。

### Before / After
- **新規スキル `/flow-music` 組み込み（[`.agents/skills/flow-music/SKILL.md`](.agents/skills/flow-music/SKILL.md)・[`flow_music.py`](.agents/skills/flow-music/scripts/flow_music.py)・[`presets.json`](.agents/skills/flow-music/references/presets.json)・[`cli-and-workflows.md`](.agents/skills/flow-music/references/cli-and-workflows.md)・[`lyria4-prompt-guide.md`](.agents/skills/flow-music/references/lyria4-prompt-guide.md)）**:
  - Engine A（既定・追加課金ゼロ：`www.flowmusic.app` 実測DOM準拠の `browser` サブエージェント指示書＋Downloads差分自動回収＋2段階セレクション・ゲート）、Engine B（自動生成・バッチ：`v1beta` Interactions API `lyria-4` 直結・`--format wav|mp3`・インスト参照音声 `-a`・マルチターン部分/ステム編集 `edit`＋`interactions_history.json`）、Engine C（FFmpeg 2-pass線形 EBU R128 48kHz/24bit マスタリング・`audio_audit_board.png` 視覚QA・DaVinci/Premiere/`/gemini-video` NLE書き出し）を統合（`doctor --strict` PASS・2サイクル連続E2Eテスト PASS・`SKILL.md` 30行 / 3,913 B）。
- **`gemini_video.py` BGM コマンド拡張（[`.agents/skills/gemini-video/scripts/gemini_video.py`](.agents/skills/gemini-video/scripts/gemini_video.py)）**: `bgm` サブコマンドに `--format mp3|wav`（無圧縮 48kHz `response_format: audio/wav`）および Files API `uri` 返却ダウンロード対応を追加し、`--with-bgm` ヘルプ表記を `Lyria 4` へ統一（`test_gemini_video.py` `18/18 OK`）。独立 `qa-verifier` **`PASS`**・`verify_org.py` **`STATUS: PASS`**（常時有効ルール `19,107 B`［`±0 B`］維持）。

---

## 2026-12-16 (v59.1): Google Drive 同期衝突（` (1)` 46件）完全復旧 ＆ `Lyria 4` / `google-genai >= 3.10.0` 統合・堅牢化（常時ルール `±0 B`・`verify_org` PASS・全テスト `52/52 OK`）

### 変更理由
1. Google Drive 同期衝突により46件のファイル/ディレクトリが ` (1)` コピー化し、`verify_org.py` で70件以上のリンク切れ・衝突エラーが発生していた状態、および `17b2837` で一時巻き戻されていた `80d1825`（`google-genai >= 3.10.0`）・`6511664`（`Lyria 4` BGM 統合）の差分を正常統合・最適化するため。

### Before / After
- **同期衝突の完全復旧 ＆ 環境パージ**: リポジトリ内の ` (1)` 衝突46件を正規パスへ復旧・重複 `.pyc` 6件を削除し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) で `~/.gemini/config/skills/vr-tour (1)` を自動パージ（`OK=19 / WARN=0 / FAIL=0`、`verify_org.py` **`STATUS: PASS`［0 errors / 0 warnings］**）。
- **`Lyria 4` 統合復元 ＆ 堅牢化（[`gemini_video.py`](.agents/skills/gemini-video/scripts/gemini_video.py)・[`test_gemini_video.py`](.agents/skills/gemini-video/scripts/test_gemini_video.py)・[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`ai_capability_radar.py`](.agents/scripts/ai_capability_radar.py)）**: `google-genai >= 3.10.0` 判定と `lyria-4`（48kHzステレオ・音声参照 `-a`・マルチターン編集 `-p`）統合を復元した上で、`build_bgm_request_payload()` の `previous_interaction_id` 空白トリム処理を追加し、[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) `--strict --update-state` で [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) を最新化（常時ルール `19,107 B`［`±0 B`］、全テスト `52/52 OK`）。進化ログ [`evolution_20261216_v59_1_conflict_recovery_lyria4.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261216_v59_1_conflict_recovery_lyria4.md) 記録。

---

## 2026-12-15 (v59.0): Webサイト構築・画面/UI修正時の SANKOU!（`https://sankoudesign.com/`）必須事前研究ルール化 ＆ `design_radar.py study-sankou` 実サイト CSS DNA 自動抽出統合（常時ルール `±0 B`・全 `SKILL.md < 4,000 B`・`verify_org` PASS）

### 変更理由
1. オーナー指示に基づき、サイトの構築および既存サイトの画面・セクション・UIデザイン修正を行う際、必ず国内厳選Webデザインギャラリー **SANKOU!（`https://sankoudesign.com/`）** の該当カテゴリ・検索結果からプロ実サイトの設計（計算済みCSS DNA）を事前研究するワークフローを決定論的にルール化・自動化するため。

### Before / After
- **SANKOU! オンデマンド研究 CLI（`study-sankou`）＆ 週次巡回統合（[`design_radar.py`](.agents/scripts/design_radar.py)・[`test_design_radar.py`](.agents/scripts/test_design_radar.py)・[`weekly-design-radar/sidecar.json`](.agents/sidecars/weekly-design-radar/sidecar.json)）**: `sankoudesign.com/feed/` が1件空要約のみである実測仕様を踏まえ、トップ・カテゴリ（`/category/<slug>/`）・キーワード検索（`/?s=<keyword>`）のカードDOMから外部実サイトURLを直接解決（フッターノイズ遮断・ドメイン境界検証・重複排除・`lane: "web"` 出力で `--lane web` / `--lane editorial` 両対応）し、Headless Edge/Chrome で計算済み CSS DNA を計測・コーパス登録する `study-sankou` サブコマンドを追加、併せて `crawl-jp` を3大日本語ギャラリー（SANKOU!・I/O 3000・MUUUUU.ORG）巡回へ拡張（`test_design_radar.py` **`5` ➔ `6/6 PASS`**、`--strict` 2サイクル冪等・ブラウザ残骸 `0`）。
- **Webサイト構築・修正スキルへの必須事前研究ルール組み込み ＆ `< 4,000 B` 減算維持（[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)・[`genre-web.md`](.agents/skills/design-system/references/genre-web.md)・[`genre-editorial.md`](.agents/skills/design-system/references/genre-editorial.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)・[`wordpress-avada-maintenance/SKILL.md`](.agents/skills/wordpress-avada-maintenance/SKILL.md)）**: サイト構築・UIデザイン修正時（URL差替等の純データ保守を除く）の着手前必須工程として `design_radar.py study-sankou "<カテゴリslug または 検索語>" --limit 3 --ingest`（サイト種別・セクション単位・配色/書体の31主要カテゴリslug早見表付き）を規定し、両 `SKILL.md` を `< 4,000 B` に減算整形、常時有効ルール11ファイル `19,107 B`（`±0 B`）維持。併せて Google Drive ` (1)` 競合フォルダに分散していた `.gitignore` バイナリ成果物を正規フォルダへ統合し、`verify_org.py` **`STATUS: PASS`**・独立 `qa-verifier` **`PASS`** 取得。進化ログ [`evolution_20261215_v59_0_sankou_study_rule.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261215_v59_0_sankou_study_rule.md) 記録。

---

## 2026-12-15 (v58.9): `blog.google` 二重ノイズ遮断・正規スキル直結レーダー化 ＆ 日本語厳選ギャラリー（I/O 3000 / MUUUUU.ORG）実測 CSS DNA 自動抽出基盤 ＆ 2026-12 Google AI 新機能還元（常時ルール `±0 B`・`eval_harness` 170/170・`test_verifiers` 16/16 PASS）

### 変更理由
1. 従来の外部レーダー（`developers.googleblog.com/rss/`）の死角となっていた Google AI / Gemini / Flow / Workspace / Analytics / Ads のプロダクト先行発表を `blog.google` 特化フィードから自動検知しつつ、一般PR・地域展開告知・ポッドキャスト・消費者コラムのノイズ混入を決定論的に遮断して当組織の各スキルへ貪欲に還元するため。
2. AGY の「凡庸なデザイン（均等ボックス・低ジャンプ率）」収束を打破するため、文字プロンプトのみに頼らず日本の洗練デザインギャラリー（**I/O 3000**・**MUUUUU.ORG**）掲載の実サイトから Headless ブラウザで計算済み CSS の数値 DNA（実フォントペアリング・実pxジャンプ率・HEX配色・角丸 `0px` 率・非対称カラム比）を自動抽出して制作ブリーフへ直接注入するため。

### Before / After
- **`blog.google` 6特化RSS 二重ノイズゲート ＆ `workflows/*.py` 構文ゲート改修（[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)・[`sensor-and-workflow-spec.md`](.agents/skills/system-evolution/references/sensor-and-workflow-spec.md)・[`jin-evolution-radar/sidecar.json`](.agents/sidecars/jin-evolution-radar/sidecar.json)）**: `developers-tools` / `gemini` / `google-labs` / `google-deepmind` / `workspace` / `ads-commerce` の6フィードを URL正規化重複排除し、RSS `<category>` 自己一致を除外した単語境界正規表現シグナル（全14キー `.agents/skills/` 実在保証）× PRノイズ遮断の二重ゲートと `--strict` モードを実装（実測61件中ノイズ45件遮断・高シグナル16件抽出、[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新）。併せて `org_guard.js` の `Stop` 構文ゲートで `workflows/*.py` のトップレベル `await`（`ast.PyCF_ALLOW_TOP_LEVEL_AWAIT`）を正規許容し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) **`168` ➔ `170/170 PASS`**・[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) **`15` ➔ `16/16 PASS`**（2サイクル連続）。
- **日本語デザインギャラリー自動巡回 ＆ 実サイト計算済み CSS DNA 抽出実装（[`design_radar.py`](.agents/scripts/design_radar.py)・[`test_design_radar.py`](.agents/scripts/test_design_radar.py)・[`genre-editorial.md`](.agents/skills/design-system/references/genre-editorial.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)・[`weekly-design-radar/sidecar.json`](.agents/sidecars/weekly-design-radar/sidecar.json)）**: `crawl-jp` および `inspect-url` サブコマンドを追加し、I/O 3000・MUUUUU.ORG からホスト名境界判定で外部実サイトURLを解決、`<video>`/`<iframe>` ストリーム遮断＋タイムアウト時プロセスツリー回収付きの Headless DOM 計測で実測 CSS DNA を抽出して `brief` へ `Measured CSS DNA` トークンを出力（`sans-serif` 誤判定防止・`< 2.5x` 低ジャンプ率 px 逆汚染遮断内蔵、`test_design_radar.py` **`3` ➔ `5/5 PASS`** × 2サイクル・ブラウザ残骸プロセス増加 `0`）。
- **2026年12月 Google AI 実測知見の即時取り込み（常時ルール `±0 B` 完全 Zero-Net-Bloat）**: [`ai_capability_radar.py`](.agents/scripts/ai_capability_radar.py)（＋[`test_ai_capability_radar.py`](.agents/scripts/test_ai_capability_radar.py) `3/3 PASS`・[`ai_capability_snapshot.json`](05_System_Evolution_Dept/state/ai_capability_snapshot.json)）に `transcribe_audio`（`gemini-transcribe-1` / `gemini-transcribe-live-1`）・`live_audio` 監視を追加し、[`pipeline-and-gdoc-spec.md`](.agents/skills/audio-meeting-minutes/references/pipeline-and-gdoc-spec.md)（`gemini-transcribe-1` 8時間バッチ・1,000語バイアス併用基準）、[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)（`Orchestrator` `19%` 高速/`24%` クォータ削減特性＆Interactions API `system_input` キャッシュ保護）、[`flow-hybrid-architecture.md`](.agents/skills/gemini-video/references/flow-hybrid-architecture.md)（Google Flow 8種新ツール・5枚バッチ編集・クリーンベクターSVG抽出）へ反映。独立 `qa-verifier` **`PASS`**（常時有効ルール `19,107 B` / `5,161 tokens`［`±0 B`］維持）。進化ログ [`evolution_20261215_v58_9_blog_google_and_jp_design_dna.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261215_v58_9_blog_google_and_jp_design_dna.md) 記録。

---

## 2026-12-14 (v58.8): `/system-evolution` × `/design-system` ディープ監査全件適用 — 組版表結合/Editorial定量幾何ゲート・`org_guard.js` v2.40.0 Fail-Closed＆相対パス自己回復・全案件 `wp-remote*.bat` ポータブル化・競合スキル自動パージ＆`vr-tour` 統合 ＆ 常時ルール `-130 B` 純減（`eval_harness` 168/168・`test_verifiers` 15/15 PASS）

### 変更理由
1. 直近14日（148会話/13,182ステップ）の内部軌跡および実機監査で判明した①番組表等の表 `rowspan` 結合枠への水平罫線貫通・列数不一致と Editorial Anti-Slop 定量基準の事前未計測、②AGY v2.40.0 フック fail-open 仕様変更および相対パス指定（`path is not absolute` 39件）・Artifact境界エラー、③4案件の `wp-remote*.bat` 固定パス破損（`nonzero_exit_1` 121件主因）と非圧縮 `.sql`（26.7 MiB）、④`chrome_devtools` 承認タイムアウト後の連続ハング再試行と子エージェントからの `browser` 誤起動、⑤`~/.gemini/config/skills/` 内に残存していた Google Drive 競合コピー（`gemini-video (1)`・`obsidian (1)`）によるスキルカタログ汚染を決定論的に根絶するため。
2. 30日間起動0回の休眠VRスキル2件（`krpano` / `pano2vr`）を納品12ジャンル構造を一切崩さず単一 `vr-tour` スキルへ集約し、常時有効ルールと `<skills>` Frontmatter を純減（Zero-Net-Bloat）させるため。

### Before / After
- **`design-system` 組版表結合・罫線貫通検知 ＆ `--mode editorial` 定量 Anti-Slop ゲート実装（[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)・[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)）**: HTML `<table>` の `rowspan`/`colspan` 2D占有マトリクス整合検査（セル衝突・列数不一致）と結合枠内部を横切る水平罫線 BBox 交差検知、および `--mode editorial`（見出し/本文ジャンプ率 `< 2.5x`・均等3列以上有枠角丸カード・画像アスペクト比歪み・横長写真の `< 40%` 縦長スリット押し込み検出）を実装（`design-system/SKILL.md` `3,845 B < 4,000 B`）。
- **`org_guard.js` Fail-Closed 防衛・相対パス自動絶対化・Artifact境界検証・DevTools連続ハング遮断（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md)）**: 変更系 `PreToolUse` の破損入力・内部例外時の `exit 0 + {"decision":"deny"}` Fail-Closed 保証、`read_file`/`write_file`/`edit_file` の相対パス `overwrite: { Path }` 自動絶対化、`ArtifactMetadata` 境界事前遮断、子サブエージェント `browser` 起動の事前 `deny`、および `chrome_devtools` タイムアウト後の120秒サーキットブレーカーを追加し、`coo-orchestrator/SKILL.md`（`3,926 B < 4,000 B`）・`qa_and_autofix.md` を減算。[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **`154` ➔ `168/168 PASS`**（2サイクル連続）へ拡充。
- **全案件 `wp-remote*.bat` ポータブル動的解決化・`.sql.gz` ロスレス圧縮 ＆ 横断監査強化（[`verify_all_projects.py`](07_QA_Dept/scripts/verify_all_projects.py)・[`avada-snippets-and-wpcli.md`](.agents/skills/wordpress-avada-maintenance/references/avada-snippets-and-wpcli.md)）**: `iidajob.com`・`kumashiro.co.jp`（2本）・`kumashiro-housing.com` の `wp-remote*.bat` 4本を動的 `php.exe` / `wp-cli.phar` 解決へ統一（`wp-remote.bat core version` `7.1.5` × 2サイクル確認）、`shinshu-cyclocross.com/backups/` の非圧縮 `.sql` 2件を `.sql.gz` へ圧縮（`26.66 MB` ➔ `2.73 MB`、`SHA256` 一致確認）、`verify_all_projects.py` に固定実行パス警告を追加し **37案件 `critical: 0 / warnings: 0` PASS**。
- **休眠VRスキル統合（`vr-tour`）・Google Drive 競合スキル自動パージ ＆ 常時ルール `-130 B` 純減**: 旧 `krpano`・`pano2vr` を単一 [`vr-tour/SKILL.md`](.agents/skills/vr-tour/SKILL.md)（`2,453 B <= 2,600 B`）＋ [`krpano-124.md`](.agents/skills/vr-tour/references/krpano-124.md)・[`pano2vr-8.md`](.agents/skills/vr-tour/references/pano2vr-8.md) へ統合（[`ptgui/SKILL.md`](.agents/skills/ptgui/SKILL.md)・[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新、納品12ジャンル構造完全維持）。[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) を正規スキルホワイトリスト浄化へ強化して実機の `gemini-video (1)`・`obsidian (1)` 等を自動パージし、[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) に競合コピー検出を追加（[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) **`11` ➔ `15/15 PASS`** × 2サイクル）。[`AGENTS.md`](AGENTS.md)・[`02_Creative_Dept/AGENTS.md`](02_Creative_Dept/AGENTS.md)・[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) の重複記述を圧縮し、`verify_org.py` **`PASS`**（`0 errors / 0 warnings`、常時ルール `19,237` ➔ **`19,107 B`［`-130 B` / `-35 tokens` 純減］**、有効 `<skills>` `30` ➔ **`29` 件**・Frontmatter `4,284` ➔ **`4,176 B`［`-108 B` 純減］**、常駐 MCP `1` 維持）。進化ログ [`evolution_20261214_v58_8_meta_harness.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261214_v58_8_meta_harness.md) 記録。

---

## 2026-12-13 (v58.7): `/system-evolution` 4軸ディープ監査適用 — `hooks.json` 結線修正・Illustrator ラスタ CMYK TAC/RGB プリフライト・深層リンク/肥大監査・軌跡自己参照ノイズ浄化・検証器改ざん物理遮断 ＆ スキル/台帳 `-5,411 B` 減算（`eval_harness` 154/154 PASS）

### 変更理由
1. 4軸センサー＋実機コード突合で判明した①`hooks.json` の `PostToolUse` `matcher` 結線漏れ（`edit_file`/`send_message` 回復ガイド未発火）と未有効MCPツール推測呼び出し、②Illustrator `preflight` の配置・埋め込みラスタ画像 CMYK 総インキ量超過（`TAC > 300%`）・RGB混入未検査、③`verify_org.py` の `references/*.md` 未走査による破損リンク4件残存、④`mine_trajectories.py` の `read_file`/`exit 0` 本文引用による自己参照ノイズ誤計上を決定論的に解消するため。
2. 4KB超スキル2件（`illustrator/SKILL.md`・`dreamina/SKILL.md`）と `INDEX.md` を減算圧縮してリポジトリ内全 `SKILL.md` を `< 4,000 B` に収め、あわせてサブエージェントによる品質検証・回帰テストスクリプト改ざん（Test-Tampering）を `org_guard.js` で物理遮断するため。

### Before / After
- **Hook 結線不変保証・未有効MCP回復 ＆ 不変検証器改ざん物理遮断（[`hooks.json`](.agents/plugins/global-master-rules/hooks.json)・[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)）**: `hooks.json` の `PostToolUse` `matcher` に `edit_file|send_message` を結線し、未有効 MCP ツールエラー回復ガイドを追加。`org_guard.js` §4b の保護対象を `verify_*.py`・`eval_harness.py`・`test_*.py`・`.agents/skills/*/scripts/verify_*.py` へ拡大し、`normalizePath` のドットセグメント正規化（`./`・`../` バイパス防止）とともに全サブエージェントからの変更を `decision: "deny"` で物理遮断（親コンテキストは `ask` 維持）。`eval_harness.py` に `hooks.json` 結線網羅テスト（Wiring Invariant）＋9ケースを追加し **`145` ➔ `154/154 PASS`**（2サイクル連続確認）。
- **Illustrator 配置/埋め込みラスタ CMYK TAC・RGB プリフライト実装（[`illustrator-mcp/server.js`](.agents/mcp/illustrator-mcp/server.js)・[`illustrator/SKILL.md`](.agents/skills/illustrator/SKILL.md)・[`extendscript-guide.md`](.agents/skills/illustrator/references/extendscript-guide.md)）**: `inspectRasterTargetsTac()`（Pillow + numpy + pypdf、Adobe APP14 JPEG CMYK 対応）と `rasterItems`/`placedItems` 検査を統合し、リンクTIFF/PSDおよび保存 `.ai`/`.pdf` 内ラスタの `TAC > 300%`・RGB混入・リンク切れを決定論的に検出・保存ブロック化。
- **深層リンク監査・軌跡ノイズ浄化・公式18内蔵スキル同期 ＆ 一括減算**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) を公式18内蔵スキル（`document_deliverables`, `theme` 追加）へ更新し、[`photoshop/references/extendscript-guide.md`](.agents/skills/photoshop/references/extendscript-guide.md)・[`premiere/references/extendscript-guide.md`](.agents/skills/premiere/references/extendscript-guide.md) の破損リンク計4件を修復。[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) に `.agents/{skills,agents,plugins}/**/*.md` 全リンク/BOM検査と `SKILL.md > 4,500 B`・`INDEX.md` 単一行 `> 850 B` 警告を追加。[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py) で正常 `read_file`/`exit 0` 本文引用の誤計上を除去（[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) **`8` ➔ `11/11 PASS`** × 2サイクル）。[`writing/SKILL.md`](.agents/skills/writing/SKILL.md) に内蔵 `document_deliverables` 併用境界を明記し、`illustrator/SKILL.md`（`4,621 ➔ 3,633 B`）・[`dreamina/SKILL.md`](.agents/plugins/dreamina-plugin/skills/dreamina/SKILL.md)（`5,250 ➔ 2,748 B`）・[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md)（`16,685 ➔ 14,764 B`）で計 **`-5,411 B`** 減算。`verify_org.py` **`PASS`**（`0 errors / 0 warnings`、常時ルール `19,237 B`［`±0 B`］、有効 Frontmatter `4,284 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261213_v58_7_meta_harness.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261213_v58_7_meta_harness.md) 記録。

---

## 2026-12-12 (v58.6): デザイン品質 自己改善5対策（Anti-Slop・減算設計・美的QA即FAILゲート）の恒久組み込み（常時ルール `+19 B`・`verify_org` PASS）

### 変更理由
1. TVCM/グラフィック制作で露呈した LLM 固有の5大デザイン弱点（座標チェックリスト化・足し算装飾・写真の `<40%` 端押し込み・全極太/斜体タイポ画一化・商業テンプレ収束）を精神論ではなくワークフロー・定量キャップ・独立QA即FAILゲートとして構造的に防止するため。
2. 併せて `qa_and_autofix.md` §4 に残っていた旧「4軸17点」記述を現行の「5軸21/25点」審美ルーブリックへ統一するため。

### Before / After
- **共通デザイン・映像スキル ＆ 詳細正本（[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)・[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md)・[`aftereffects/SKILL.md`](.agents/skills/aftereffects/SKILL.md)・[`extendscript-guide.md`](.agents/skills/aftereffects/references/extendscript-guide.md)）**: ①視覚先決2段階（余白率 `35〜50%` ラフ先行）、②強制減算パス＋装飾上限2個（背景透かし英字/上下飾り帯/多重境界線の原則禁止）、③素材アスペクト保護（全幅または `60%` 以上既定・`<40%` 端スリット押し込み禁止）、④タイポ階層固定（`Hero/Sub/Caption` 落差＋帯乗せ文字1カット最大1行）、⑤リファレンスDNA数値抽出（余白率・色面積比 `70:25:5`・装飾数）を恒久規約化（2スキルとも `< 4,000 B`・Frontmatter `±0 B` 維持）。
- **独立QA美的減点ゲート（[`07_QA_Dept/AGENTS.md`](07_QA_Dept/AGENTS.md)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md)）**: 技術要件合格でも過剰装飾・`<40%` 端押し込み・色数超過・余白不足・タイポ画一化があれば一律 `FAIL` とする美的減点ゲートを統合し、`qa_and_autofix.md` §4 の5軸審美ルーブリック（21/25点）と完全整合化。
- **Zero-Net-Bloat ＆ 検証**: `verify_org.py`（`eval_harness` 内蔵）**`PASS`**（`0 errors / 0 warnings`、常時有効ルール `19,218 ➔ 19,237 B`［`+19 B` / `+4 tokens`］、有効 Frontmatter `4,284 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261212_v58_6_design_anti_slop.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261212_v58_6_design_anti_slop.md) 記録。

---

## 2026-12-12 (v58.5): Unattended Radar 提案1〜5 全件適用（`org_guard.js` 自己回復拡張・軌跡ノイズ分離・3スキル＆`INDEX.md`減算・`gdocs`/`gsheets`オンデマンド化・テスト単一統合 / `eval_harness` 145/145 PASS）

### 変更理由
1. [`radar_20261212.md`](05_System_Evolution_Dept/evolution_logs/radar_20261212.md) で特定された残存ツール摩擦（`read_file` 不在パス推測、PS 5.1 `node -e` / `Add-Type @"` 破損、`edit_file` Target 不一致）と計測ノイズ（`Select-String` / `git diff --quiet` 等の正常 exit 1 混入・既削除 `gcalendar`/`gmail` 静的誤検知）を決定論的に解消するため。
2. 4,000 B超スキル 3件と肥大化しつつあった `INDEX.md`（18.4 KB）、および毎ターン `1,054 B` を消費していた `gdocs`/`gsheets` プラグインをオンデマンド化・減算圧縮し、Zero-Net-Bloat とテスト資産の単一化（`test_verifiers.py`）を徹底するため。

### Before / After
- **監視・軌跡分析の精度向上（[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)）**: `superseded_by_gwscli_plugins` を実在インストールとの積集合へ修正し、`upstream_state.json` を最新16ユニーク内蔵スキルへ同期。`mine_trajectories.py` に `benign_probe_exit_1` 分離（ターン単位1対1対応＋`where(?!-)`/PSエラー除外・14日窓4件ノイズ除去）と `classify_qa_verdict()` 厳密化を追加。
- **`org_guard.js` 自己回復ガード拡張 ＆ 回帰テスト拡充（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)）**: ①`PreToolUse (read_file)` の不在パス実在候補提示（最大3件）、②§5e への `node -e`/`--eval`/`-p`/`--print`（`=` 付き前置オプション対応）＆ `Add-Type @"` 無エスケープ `$` 遮断統合、③`PostToolUse (edit_file)` の `Target` 不一致回復ガイドを追加し、`eval_harness.py` を **`136` ➔ `145/145 PASS`** へ拡充。
- **スキル・台帳減算 ＆ プラグインオンデマンド化 ＆ テスト単一統合**: `auto-git-sync`（`4,324 ➔ 2,487 B`）・`gemini-video`（`4,360 ➔ 2,853 B`）・`design-system`（`4,238 ➔ 2,850 B`、[`pipeline-and-rubric.md`](.agents/skills/design-system/references/pipeline-and-rubric.md) 分離）の計 **`-4,732 B`** 圧縮、[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) の **`18,384 ➔ 13,852 B`**（`-4,532 B`）圧縮＋[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) 警告閾値 `30KB ➔ 20KB` 引き締めを実施。`gdocs`/`gsheets` を常駐 OFF・オンデマンド化（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)・[`gwscli/SKILL.md`](.agents/skills/gwscli/SKILL.md) 同期）して有効 `<skills>` Frontmatter を **`5,338 ➔ 4,284 B`（`-1,054 B`）** 削減。旧 `test_verifiers_evo57/58.py` を単一 [`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) へ統合（**`8/8 PASS`**）。`verify_org.py` / `verify_all_projects.py` とも `PASS`（`0 errors / 0 warnings`、常時ルール `18,254 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261212_v58_5_radar_apply.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261212_v58_5_radar_apply.md) 記録。

---

## 2026-12-12 (v58.4): `/system-evolution` 自己回復フック・Blender描画/印刷組版プリフライト強化・軌跡回帰比較ゲート ＆ 常時ルール `-744 B` 純減（`eval_harness` 136/136 PASS）

### 変更理由
1. 直近14日・213会話の内部軌跡マイニングで判明したツール摩擦（`>32KB read_file` ハード拒否リトライ、不在スクリプト `file_not_found`、ブラウザ UID 失効、`send_message` 宛先不明、Workspace `401/403`、PS 5.1 構文破損、および番号付き承認選択肢末尾での `Stop` 自動バトンタッチ誤発火）をフック層で自己回復化し、かつフック正常拒否と真のツールエラーを分離集計して改訂前後の退行を機械検知するため。
2. 独立QA（`qa-verifier`）合格率 `60.6%` の2大FAIL主因である①Blender 透過 `.mov`/PNG の上端 `y=0` 見切れ・白飛び・`Solidify` 底辺輪郭埋没と、②印刷組版のヘッダ右端横溢れ・表第1列1文字落ち・短尺ボックス末尾1〜2文字追い出しを提出前に決定論的プリフライトで遮断し、同時に毎ターン常時ロードされるコア `AGENTS.md` を純減圧縮するため。

### Before / After
- **`org_guard.js` 自己回復化 ＆ 回帰テスト拡充（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)・[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)）**: ①行範囲未指定の `>32KB read_file` をハード `deny` から公式 `PreToolUse` `overwrite: { StartLine: 1, EndLine: 200 }` 自動クランプへ置換、②不在スクリプト実行時にリポジトリ内実在候補パスを自動提示、③`PostToolUse` にブラウザ UID 失効・`send_message` 宛先不明・`401/403` 認証診断・PS 5.1 `ParserError` 回復ガイドを追加、④番号付き承認選択肢末尾での `handleStop` 誤発火を修正（`eval_harness.py` **`128` ➔ `136/136 PASS`**）。
- **Blender 描画品質プリフライト新設 ＆ 印刷組版チェッカ補強（[`verify_render_frame.py`](.agents/skills/blender/scripts/verify_render_frame.py)・[`blender/SKILL.md`](.agents/skills/blender/SKILL.md)・[`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)）**: PNG/連番/透過 `.mov` の4辺見切れ接触幅・白飛び率・底辺輪郭埋没を検査する `verify_render_frame.py`（Silent Success / Loud Failure）を新設して `blender/SKILL.md`（`3,600 B < 4,000 B`）へ統合。`verify_layout_geometry.py` にページ右パディング基準線を超える `contentRightOverflows`・表 `th`/第1列の `table_label_runt_wrap`・`.telop-legal`/`.se-box`/`td` 等の末尾1〜2文字追い出し検知を追加（[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) 統合済み **3/3 PASS**）。
- **軌跡分離・回帰比較・プラグイン整理 ＆ 常時ルール `-744 B` 純減**: [`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py) に `hook_guard_denial` 分離と `--compare-baseline` 退行検知を追加。[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)（`agy 1.5.30` / App `v2.40.0`）・[`rejected_proposals.json`](05_System_Evolution_Dept/state/rejected_proposals.json) を更新し、重複 `gcalendar` / `gmail` プラグインをアンインストール（[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md) に全PC自動削除統制を追加）。[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)（`4,458` ➔ `4,013 B`）とルート [`AGENTS.md`](AGENTS.md)（`3,240` ➔ `2,941 B`）を圧縮し、`verify_org.py` **`PASS`**（常時ルール `18,998` ➔ **`18,254 B`［`-744 B` / `-203 tokens` 純減］**、有効 Frontmatter `5,338 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261212_v58_4_meta_harness.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261212_v58_4_meta_harness.md) 記録。

---

## 2026-12-11 (v58.3): 長期会話の外部記憶退避 ＆ 新チャット自動バトンタッチ（Auto-Handoff）完全自動化（`eval_harness` 128/128 PASS・常時ルール `±0 B`）

### 変更理由
1. 従来（v57.1）は25ステップ超で「バトンタッチしますか？」と回答末尾でオーナーに提案し、オーナーが手動で「バトンタッチして」と入力する運用だったため、毎回の手入力負荷とバトンタッチ実行ターンのみの履歴再送トークン（約18万 tokens/回）を完全にゼロ化するため。
2. `~/.local/bin/memory_ctl.py`（実ファイルコピー）からの呼び出しでも確実に Google Drive 側ワークスペースへ保存し、サブエージェント待機中・質問/承認確認中・子エージェント/`run_workflow` 子会話での誤発火を防ぎつつ、作業と回答が完了したタイミングで確認なしに新チャット自動移行を完結させるため。

### Before / After
- **`PreInvocation`＋`Stop` 二段構えの完全自動バトンタッチ（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)）**: 閾値 `40` steps（`ORG_GUARD_AUTO_HANDOFF_STEPS` で変更可）以上の親会話において、`< 40` ➔ `>= 40` バケット遷移時に即時発火し作業完了時に確認なしで `memory_ctl.py handoff` を実行させる `PreInvocation` 自動実行モードと、ターン途中で閾値を超えた場合でも完了時に `transcript.jsonl`・`handoff_state.json` を検査して `{ "decision": "continue" }` で自動完遂させる `handleStop` 決定論的ゲートを実装（`fullyIdle: false`・サブエージェント/非同期待機中・`ask_question` 直後停止・`RequestFeedback` 承認待ち・質問応答待ち・子サブエージェント・`finish` 未呼出含む `run_workflow` 子会話・複数ターンにわたるユーザー抑止指定時は自動保留/除外）。
- **Google Drive 正本ルート解決・現行モデル自動継承・子会話保護（[`memory_ctl.py`](.agents/scripts/memory_ctl.py)・[`test_memory_handoff.py`](.agents/scripts/test_memory_handoff.py)）**: `~/.local/bin/memory_ctl.py` コピー実行時にも `cwd`/履歴パス/Drive候補から Google Drive 正本リポジトリを解決するよう `detect_repo_root()` を強化。あわせて直近モデルの `CreateConversation` 自動継承（非対応エラー時は `"pro"` フォールバック）、`GetConversation` による子会話誤実行スキップ、`new_conversation_uri`（`conversation://<id>`）・`handoff_state.json` マーカー出力を追加（単体・モックE2Eテスト **4 ➔ 7/7 PASS**）。
- **スキル同期・回帰テスト拡充 ＆ Zero-Net-Bloat 実測**: [`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)（`3,968 B < 4,000 B`）・[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)・[`obsidian/SKILL.md`](.agents/skills/obsidian/SKILL.md)（`3,528 B < 4,000 B`）・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)（`agy` `1.5.29` 反映）を更新。[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) に自動バトンタッチ・バケット遷移・`run_workflow` 子会話・複数ターン抑止永続化検証 15 ケースを追加し **`113` ➔ `128/128 PASS`**、`verify_org.py` **`PASS`**（`errors: 0 / warnings: 0`、常時有効ルール `18,691 B`［`±0 B`］、有効スキル Frontmatter 合算 `5,338 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261211_v58_3_auto_handoff.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261211_v58_3_auto_handoff.md) 記録。

---

## 2026-12-11 (v58.2): Google公式 `modern-web-guidance` 普段0トークン隔離 ＆ Webサイト更新・メンテ・制作時の動的参照ブリッジ（`web_guidance.py`）統合（常時ルール `±0 B`・有効スキルFrontmatter `±0 B`）

### 変更理由
1. Google 公式 `modern-web-guidance-plugin`（最新 HTML/CSS/JS ベストプラクティス 214 ガイド＋`legacy-scan` 内蔵）を普段の非 Web 作業時には完全非常駐（`enabled: false` ＝ 毎ターンのトークン消費 `0 B`）に隔離しつつ、Web サイトの作成・更新・保守・モダナイズ時には全ワークスペースから即座に動的参照・組み込みできるようにするため。
2. 毎回 `npx -y` でネットワーク照会する遅延とオフライン失敗を防ぎ、かつ Google Drive 配下に `node_modules` を一切置かないローカル SSD ステージング設計（`~/.gemini/runtime/modern-web-guidance/`）で高速実行するため。

### Before / After
- **オンデマンド動的参照 CLI ＆ 自動回帰テスト新設（[`.agents/scripts/web_guidance.py`](.agents/scripts/web_guidance.py)・[`test_web_guidance.py`](.agents/scripts/test_web_guidance.py)）**: ローカル SSD への初回オンデマンド展開（14日キャッシュ・オフラインフォールバック付き）と、複数英語 UI クエリの一括検索＋全文ガイド取得 `brief`、個別 `search` / `retrieve` / `list`、既存コードの旧記法検出 `scan`（`legacy-scan --json`）、および一時プラグイン切替 `plugin-on` / `plugin-off` / `status` を実装（`plugin-off` 状態での E2E テスト **5/5 PASS**）。[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) で全4台 PC の `~/.local/bin/web_guidance.py` へ自動配布化し、[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md) に普段 OFF 自動復帰統制を明記。
- **Web 制作・保守 3スキルへの動的プリフライト統合（全スキル `< 4,000 B` 維持）**: [`wordpress-avada-maintenance/SKILL.md`](.agents/skills/wordpress-avada-maintenance/SKILL.md)（`3,940 B`・詳細 [`avada-snippets-and-wpcli.md`](.agents/skills/wordpress-avada-maintenance/references/avada-snippets-and-wpcli.md) §5）、[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md)（`2,739 B`・詳細 [`genre-web.md`](.agents/skills/design-system/references/genre-web.md) §4）、[`writing/SKILL.md`](.agents/skills/writing/SKILL.md)（`3,132 B`）に Web UI/HTML/CSS/JS 着手時の `web_guidance.py brief` / `scan` 動的参照を組み込み。
- **Zero-Net-Bloat 実測 ＆ 検証**: `verify_org.py` **`PASS`**（`errors: 0 / warnings: 0`、`eval_harness` 113/113 PASS、常時有効ルール `18,691 B`［`±0 B`］、組織スキル Frontmatter `4,284 B`［`±0 B`］、有効プラグイン Frontmatter `1,054 B` / 合算 `5,338 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261211_v58_2_modern_web_guidance.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261211_v58_2_modern_web_guidance.md) 記録。

---

## 2026-12-10 (v58.1): `org_guard.js` 公式内蔵 `browser` サブエージェント実行コンテキスト許可 ＆ 残留 `DevToolsActivePort` TCP疎通ガード強化（`eval_harness` 113/113 PASS・常時ルール `±0 B`）

### 変更理由
1. [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) の `PreToolUse`（`checkMcpTool`）がユーザー発話の `chrome-devtools` 明示指定なしに `/^mcp_chrome_devtools_/i` を一律遮断していたため、親 `00_COO` から正規委譲した公式内蔵 `browser` サブエージェント自身の内部 `mcp_chrome_devtools_*` 呼び出しまで遮断される問題を解消するため。
2. Chrome 終了後もディスクに残存する残留 `DevToolsActivePort` ファイルを `fs.existsSync()` のみで誤許可して接続失敗・ハングを招くリスクを排除するため。

### Before / After
- **`browser` サブエージェント厳密識別 ＆ TCP疎通確認付き許可（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)）**: `artifactDirectoryPath` / `transcriptPath` / `conversationId` から `.system_generated/messages/` 内の `invoke_subagent` 起点 JSON を厳密パース（`recipient` 一致確認・`Prompt`/`Role` 文字列偽装耐性付き）する `detectSubagentType` と、`DevToolsActivePort` 記載ポートへループバック TCP 疎通確認（`127.0.0.1` / `::1`・`250ms` 上限、実測 `0〜2ms`）を行う `inspectDevToolsPort` を実装。公式内蔵 `browser` サブエージェントかつポート疎通 OK 時は `mcp_chrome_devtools_*` を `allow`（未起動・残留ポート時はリトライ抑止＋親 `00_COO` 報告ガイド付き `deny`）とし、親 `00_COO` や他部門サブエージェントからの直接呼び出しは引き続き既定 `deny` を維持。あわせて `PostToolUse` に `server "chrome_devtools" timed out` 回復ガイドを追加。
- **回帰テスト拡充 ＆ Zero-Net-Bloat 実測**: [`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) に実エフェメラル TCP ポート（疎通／閉鎖残留／不在）と模擬 `.system_generated/messages/` を用いた 8 ケースを追加し **`105` ➔ `113/113 PASS`**、`verify_org.py` **`PASS`**（`errors: 0 / warnings: 0`、常時有効ルール `18,691 B`［`±0 B`］、常時 Frontmatter `4,284 B`［`±0 B`］、常駐 MCP `1` 維持）。進化ログ [`evolution_20261210_v58_1_org_guard_browser.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261210_v58_1_org_guard_browser.md) 記録。

---

## 2026-12-10 (v58): Adobe Express × AGY 3層ハイブリッド制御基盤（`adobe-express-mcp` ＋ 普段0トークン隔離 `adobe-express-plugin`）新設（常時ルール `±0 B`・常時Frontmatter `±0 B`・常駐MCP `1` 維持）

### 変更理由
1. 有料契約中の Adobe Express（`new.express.adobe.com`）の公式テンプレート・内蔵 Firefly AI（Layer 1: `browser` サブエージェント）と、キャンバス内の精密テキスト/座標/画像制御・直接書き出し（Layer 2: Add-on Document SDK ローカルブリッジ、Layer 3: `banana_image.py` ＆ `createRenditions` 視覚QA）を統合制御するため。
2. Google Drive 同期下に `node_modules` を置かないローカルSSDステージング設計（`~/.gemini/runtime/adobe-express-addon/`）と、既定 OFF オンデマンドプラグイン隔離により、普段のトークン消費増減を完全ゼロ（`±0 B`）に保つため。

### Before / After
- **ローカル HTTPS/WSS ブリッジ ＆ CLI/MCP（[`.agents/mcp/adobe-express-mcp/`](.agents/mcp/adobe-express-mcp/README.md)）**: 外部 npm 依存ゼロで [`ssl-manager.js`](.agents/mcp/adobe-express-mcp/lib/ssl-manager.js)（OpenSSL 397日 SAN 証明書＋`add-on-preferences.json` 連携＋OS証明書ストア登録）、[`bridge-daemon.js`](.agents/mcp/adobe-express-mcp/lib/bridge-daemon.js)（`:5242` WSS＋HTTPS Long-Poll自動フォールバック・COEP/Chrome LNAヘッダー対応、`:5243` CSRF遮断コントロールプレーン）、[`dual-stack-preload.js`](.agents/mcp/adobe-express-mcp/lib/dual-stack-preload.js)（`:5241` IPv4/IPv6 Dual-Stack 待受）、[`addon-template/`](.agents/mcp/adobe-express-mcp/addon-template/src/manifest.json)（`hasUnavailableFonts()` 日本語フォント自動回復・`pages.visitPages` 対応精密 Bitmap 配置・`createRenditions` PNG/JPG/PDF/MP4 直接書き出し）、[`server.js`](.agents/mcp/adobe-express-mcp/server.js)・[`cli.js`](.agents/mcp/adobe-express-mcp/cli.js)（`start --foreground` 対応）・[`test-e2e.js`](.agents/mcp/adobe-express-mcp/test-e2e.js)（5/5 PASS＋実機 Adobe Express WSS 一気通貫パイロット制作完走）を新設。
- **オンデマンドプラグイン隔離 ＆ 4台マルチPC自動OFF統制（[`.agents/plugins/adobe-express-plugin/`](.agents/plugins/adobe-express-plugin/plugin.json)）**: [`SKILL.md`](.agents/plugins/adobe-express-plugin/skills/adobe-express/SKILL.md)（`3,743 B`・既存12ジャンル単一正本格納）と [`hybrid-bridge-guide.md`](.agents/plugins/adobe-express-plugin/skills/adobe-express/references/hybrid-bridge-guide.md) を配備し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md) へ自動同期・`reconcile-plugins` 自動OFF復帰を登録。
- **Zero-Net-Bloat 実測 ＆ 検証**: 常時有効ルール `18,691 B`（`±0 B`）、常時組織スキル Frontmatter `4,284 B`（`±0 B`）、常駐 MCP `1` 維持、`repo_plugins_validated: 6`（`agy_plugin_valid: true`）、`verify_org.py` PASS（`errors: 0 / warnings: 0`）、進化ログ [`evolution_20261210_adobe_express_hybrid.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261210_adobe_express_hybrid.md) 記録。

---

## 2026-12-10 (v57.1): 長期会話時の回答末尾「自動リセット（外部記憶バトンタッチ）提案」強制化（常時ルール `±0 B`・`coo-orchestrator` `-1 B`）

### 変更理由
1. `PreInvocation` フック（25ステップ閾値・25ステップ間隔）の注入文がエージェント向けの内部推奨表現にとどまっていたため、議論や軽微なやり取りの継続中にオーナーへのリセット提案が省略される余地をなくし、確定動作として回答末尾で自動提案させるため。

### Before / After
- **Hook強制提案化（[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) ＆ [`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)）**: `handlePreInvocation` の注入システムメッセージに現在ステップ数（`${numSteps} steps`、50ステップ以上は高負荷警告）と `【回答末尾の必須アクション（省略禁止）】` を明記し、本来の回答完了後に必ずオーナーへ外部記憶退避＋新チャットリセット（`memory_ctl.py handoff`）を一言提案する仕様へ強化。常時有効ルール増減 `±0 B`（`18,691 B`）、`coo-orchestrator/SKILL.md` `3,868 B ➔ 3,867 B`（4KB未満維持）。

---

## 2026-12-10 (v57): `/system-evolution` Deep監査・EVO-01〜05全実施 — Google Drive チャット外部記憶化＆新チャット自動バトンタッチ（`memory_ctl.py handoff`）・AE `aerender` 標準化・`org_guard.js` 大画像透過縮小/ハング遮断（`eval_harness` 105/105 PASS）・組版/横断SSOT検収強化 ＆ 4KB超スキルゼロ化・常時ルール純減（`-359 B`）

### 変更理由
1. 直近14日（103会話・10,230ステップ）の実測で判明した①長期会話の再送トークン膨張（累積入力 `1.3〜1.57億 tokens`）、②After Effects JSX 同期 `renderQueue.render()` の60秒タイムアウトと孤立 `.m4v`/`.aac` 残置、③`>1.5 MiB` 画像 `read_file` 拒否リトライ・`chrome_devtools` 権限ハング（31件）・スクリプト不在（53件）、④QA FAIL 主因（オーバーレイ見出し折り返し・フッター不整合・複数成果物間の数値/同音異字ゆれ）を決定論的に解消するため。
2. Zero-Net-Bloat 原則に基づき、残存していた 4KB 超組織スキル3件の `references/` 分離とコア `AGENTS.md` §7 の重複フラグ記述一元化により、常時・起動時コンテキスト予算をさらに純減させるため。

### Before / After
- **EVO-01（Google Drive 案件フォルダ外部記憶化 ＆ 履歴ゼロ新チャット自動バトンタッチ）**: [`memory_ctl.py`](.agents/scripts/memory_ctl.py) に `snapshot` / `handoff` を追加（`HANDOFF_latest.md <= 3KB` ＋ 軽量検索ログ `sessions/chat_*.md` を Google Drive 該当案件フォルダへ自動保存し、AGY 公式 `ConversationService/CreateConversation` で新チャット作成＋旧チャット `archived: true` 化）。[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) で全PC `~/.local/bin/` 配布化、[`obsidian/SKILL.md`](.agents/skills/obsidian/SKILL.md) 追記、[`test_memory_handoff.py`](.agents/scripts/test_memory_handoff.py)（4/4 PASS）新設。
- **EVO-02（After Effects `aerender` ヘッドレス標準化 ＆ 残骸自動清掃）**: [`aftereffects-mcp/server.js`](.agents/mcp/aftereffects-mcp/server.js) / [`cli.js`](.agents/mcp/aftereffects-mcp/cli.js) に `render`（Win/Mac `aerender` 自動検出・異常時 `.m4v`/`.aac` 清掃）を追加し、`save --render-out` もヘッドレス委譲化（[`aftereffects/SKILL.md`](.agents/skills/aftereffects/SKILL.md) 更新）。
- **EVO-03（`org_guard.js` 自己修復・ハング遮断 ＆ 回帰テスト105件化）**: [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) に①`>1.5 MiB` 実画像の長辺 `1600px` JPEG 自動生成＋`PreToolUse overwrite` 1ターン透過読込、②`chrome_devtools` 既定遮断、③AE JSX 同期レンダー遮断、④`python`/`node` スクリプト不在事前検査、⑤子エージェントの `browser` 誤呼出回復＆`PreInvocation` バトンタッチ案内を追加（[`creative-dept.md`](.agents/agents/creative-dept.md)・[`research-dept.md`](.agents/agents/research-dept.md) 追記、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) **97 ➔ 105/105 PASS**）。
- **EVO-04（4KB超組織スキル完全ゼロ化 ＆ `model_routing.md` 最新化）**: [`suno-music/SKILL.md`](.agents/skills/suno-music/SKILL.md)（[`cli-workflows.md`](.agents/skills/suno-music/references/cli-workflows.md) 分離）・[`audio-meeting-minutes/SKILL.md`](.agents/skills/audio-meeting-minutes/SKILL.md)（[`pipeline-and-gdoc-spec.md`](.agents/skills/audio-meeting-minutes/references/pipeline-and-gdoc-spec.md) 移管）・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)（[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md) 集約）・[`design-system/SKILL.md`](.agents/skills/design-system/SKILL.md) をスリム化し、[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md) に `Orchestrator (Argon)` 反映＆重複4択統合圧縮。
- **EVO-05 ＆ Tier 0（組版・横断SSOT検収強化 ＆ 常時ルール純減）**: [`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py)・[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)・[`writing/SKILL.md`](.agents/skills/writing/SKILL.md) を強化（[`test_verifiers.py`](05_System_Evolution_Dept/scripts/test_verifiers.py) 統合済み 3/3 PASS）。[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) §7 を最適化し、常時ルール合計 `19,050 B` ➔ **`18,691 B`（`-359 B` / `-100 tokens` 純減）**。[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新・監査ログ [`evolution_20261210_v57.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261210_v57.md) 記録。

---

## 2026-12-09 (v56): Dreamina × AGY ハイブリッド映像・画像制作スイート（`dreamina-plugin`）新設 ＆ 普段0トークン自動OFF隔離（常時ルール `±0 B`・常時Frontmatter `±0 B`）

### 変更理由
1. ByteDance Dreamina（`dreamina.capcut.com`：Seedance 2.0/2.5 動画・Seedream 画像・Avatar リップシンク）を、非公式ラッパー不使用で **AGY 内蔵 `browser` サブエージェント協調（Chrome `DevToolsActivePort` 事前診断付き）** と **BytePlus ModelArk 公式 REST API**、および DaVinci Resolve（FCPXML v1.10）/ Premiere Pro（CMX3600 EDL）/ `/gemini-video` 連携まで一気通貫で扱えるようにするため。
2. 普段は使用しない機能による毎ターンの `<skills>` Frontmatter トークン消費すら完全にゼロ（`0 B`）に抑え、一時的に有効化した後も切り忘れでクォータを消費しない自動OFF復帰機構を組み込むため。

### Before / After
- **オンデマンドプラグイン隔離（[`.agents/plugins/dreamina-plugin/`](.agents/plugins/dreamina-plugin/plugin.json)）**: 既定 `"disabled": true` のプラグインバンドルとして [`SKILL.md`](.agents/plugins/dreamina-plugin/skills/dreamina/SKILL.md)、Win/Mac 共通ゼロ依存 CLI [`dreamina_studio.py`](.agents/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py)（全9サブコマンド）、6種プリセット [`presets.json`](.agents/plugins/dreamina-plugin/skills/dreamina/references/presets.json)、Seedance/ModelArk ガイド [`seedance-prompt-and-api-guide.md`](.agents/plugins/dreamina-plugin/skills/dreamina/references/seedance-prompt-and-api-guide.md)、E2E 自動テスト [`test_dreamina_studio.py`](.agents/plugins/dreamina-plugin/skills/dreamina/scripts/test_dreamina_studio.py)（4/4 PASS）を配備。
- **自動OFF復帰ガバナンス（切り忘れ防止仕掛け）**: [`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md) に `dreamina-plugin` の同期・旧 `skills/dreamina` 自動削除・`reconcile-plugins` 自動 `disable` 統制を登録（使う時だけ `agy plugin enable dreamina-plugin` または UI でライブON、次回同期で自動OFF復帰）。
- **Zero-Net-Bloat 実測 ＆ 検証**: 常時有効ルール増減 **`±0 B`**（`19,050 B` / `5,142 tokens`）、常時組織スキル `30`件・Frontmatter **`4,284 B`（増減 `±0 B`＝普段の追加消費完全ゼロ）**、常駐 MCP `1` サーバー維持、`repo_plugins_validated: 5`（`agy_plugin_valid: true`）。`verify_org.py` PASS（`errors: 0 / warnings: 0`）、`eval_harness.py` 97/97 PASS。進化ログ [`evolution_20261209_dreamina_hybrid.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261209_dreamina_hybrid.md) 記録。

---

## 2026-12-09 (v55): AI画像・イラスト生成マスター仕様確立（最新 Nano Banana 3+ 動的解決 × GPT-Image 2.6+ 緻密性基準）＆ ルール・スキル最適化（常時ルール `-1,342 B` 純減・`eval_harness` 97/97 PASS）

### 変更理由
1. 明示指定なしでも常に最新の Nano Banana モデル（現行 `gemini-nano-banana-3`、将来の上位版へ自動追従・廃止 `2.5` 系排除）を動的選択しつつ、ピクセル解像度拡大ではなく **「GPT-Image 2.6 以上の描き込み緻密性（線画・エッジ・多層陰影・材質テクスチャ・背景小物密度＋`thinking_level: high`）」** と **「日本語テキスト崩れゼロ（文字分離後乗せ合成 / レイヤーSVG＋拡大視覚QA）」** を全ワークスペース共通のデフォルト動作として強制するため。
2. Zero-Net-Bloat 原則に基づき、`gemini-video` 内の旧 `2.1` 固定・`wordpress-avada-maintenance` の廃止サブエージェント残骸・`writing` のパス矛盾・部門 `AGENTS.md` および 4KB超スキルの重複記述を一掃して常時コンテキスト予算をさらに純減させるため。

### Before / After
- **共通マスターCLI ＆ リファレンス新設**: ゼロ依存クロスプラットフォーム CLI [`banana_image.py`](.agents/scripts/banana_image.py)（[`test_banana_image.py`](.agents/scripts/test_banana_image.py) 4/4 PASS）および [`image_generation_master.md`](.agents/skills/coo-orchestrator/references/image_generation_master.md) を新設し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) で全PC `~/.local/bin/` へ自動配布化。`1.5 MiB` 超出力時の自動監査JPEGプレビュー生成と `OPENAI_API_KEY` 設定時の `gpt-image-2.6` エンジン呼び出しにも対応。
- **マスタールール §7 ＆ Hook 機械誘導**: [`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) §7・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md) に緻密イラスト＆日本語文字基準を統合し、[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) にてモデル固定不可の内蔵 `image-generator` 直呼出を `banana_image.py` へ一貫誘導（[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) **96 ➔ 97/97 PASS**）。
- **既存スキル刷新 ＆ ルール純減**: [`gemini-video`](.agents/skills/gemini-video/SKILL.md)（[`gemini_video.py`](.agents/skills/gemini-video/scripts/gemini_video.py)・[`obsidian_bridge.py`](.agents/skills/gemini-video/scripts/obsidian_bridge.py)・リファレンス・単体テスト 14/14 PASS）を最新 Nano Banana 動的解決へ統一。部門 `AGENTS.md`（`01`/`03`/`05`/`06`/`07`）と [`audio-meeting-minutes`](.agents/skills/audio-meeting-minutes/SKILL.md)・[`wordpress-avada-maintenance`](.agents/skills/wordpress-avada-maintenance/SKILL.md)・[`writing`](.agents/skills/writing/SKILL.md) を最適化し、常時ルール合計 `20,392 B` ➔ **`19,050 B`（`-1,342 B` / `-384 tokens` 純減）**。実描画監査＆独立 `qa-verifier` PASS。監査ログ [`evolution_20261209_v55.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261209_v55.md) 記録。

---

## 2026-12-08 (v54): `/system-evolution` Deep監査・EVO-54-01〜05全実施 — `org_guard.js` バグ修正＆`PreInvocation`（`eval_harness` 96/96 PASS）・Drive `.git` 自動修復 `heal-git`・Illustrator TAC/スパイク自動プリフライト・スキル段階的開示（Frontmatter `-502 B`）＆ Map & Gates 型 `AGENTS.md` 純減（`-3,092 B`）

### 変更理由
1. 直近14日（186会話・21,536ステップ）の軌跡分析と実コード監査で特定された①`org_guard.js` の未定義変数混入バグおよび未登録サブエージェント（`planner` 等）による `define_subagent` デッドロック（36件）、②Google Drive 同期競合による `.git/objects/?? (1)`・`bad object HEAD` 破損（60フォルダ）、③`qa-verifier` 初回合格率 52.3% の主因（Illustrator CMYK TAC超過・Pathfinder 針状スパイク・原本無断追記）を決定論的なフック・自動修復・機械プリフライトで根絶するため。
2. AGY `v2.39.0`（`/fork`・粒度別プラグイン権限・`update_steps`）および Google Developers Blog RSS 監視を取り込みつつ、Zero-Net-Bloat 原則に基づき 4KB超スキルの `references/` 分離と Map & Gates 型 `AGENTS.md` 重複剪定で常時コンテキスト予算を大幅削減するため。

### Before / After
- **EVO-54-01 ＆ 05-Hook（`org_guard.js` 修正・`PreInvocation` 長期会話防御・回帰テスト96件化）**: [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) の未定義変数混入35行と未登録 `STATIC_SUBAGENT_NAMES` 6種を削除し、`PostToolUse` 未定義 subagent 回復ガイドおよび [`hooks.json`](.agents/plugins/global-master-rules/hooks.json) の `PreInvocation`（25ステップ閾値デバウンス Context Rot 防御・平常時 `0 B`）を実装。[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **89 ➔ 96/96 ケース PASS** へ拡充。
- **EVO-54-02（Google Drive `.git` 競合破損 自動修復 `heal-git`）**: [`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js) に `heal-git`（`objects/?? (1)` 安全統合・重複削除・`HEAD`/`refs` 修復・`index` 再構築・`fsck`）を新設し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`finish_sync.ps1`](.agents/skills/pc-env-sync/scripts/finish_sync.ps1)・[`finish_sync.sh`](.agents/skills/pc-env-sync/scripts/finish_sync.sh)・`auto-git-sync/SKILL.md`（現 [`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)）へ統合。
- **EVO-54-03（QA初回合格率改善：Illustrator `preflight` ＆ `--source-doc` 原本差分検査）**: [`illustrator-mcp/server.js`](.agents/mcp/illustrator-mcp/server.js) / [`cli.js`](.agents/mcp/illustrator-mcp/cli.js) に `preflight`（CMYK・`TAC <= 300%`・`< 6°` 針状スパイク・孤立点検査）を追加し、[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py) に `--source-doc` 無断追記/新規数値検出を実装（[`illustrator/SKILL.md`](.agents/skills/illustrator/SKILL.md)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md) 更新）。
- **EVO-54-04（4KB超スキルの `references/` 分離 ＆ Frontmatter 圧縮）**: [`remote-agents`](.agents/skills/remote-agents/SKILL.md)・[`system-evolution`](.agents/skills/system-evolution/SKILL.md)・[`colab-api-gpu`](.agents/skills/colab-api-gpu/SKILL.md)・[`google-ads`](.agents/skills/google-ads/SKILL.md) の詳細を各 `references/*.md` へ分離し、[`coo-orchestrator`](.agents/skills/coo-orchestrator/SKILL.md)・[`gwscli`](.agents/skills/gwscli/SKILL.md) を `v2.39.0` 準拠へ更新。組織スキル Frontmatter `4,786 B` ➔ **`4,284 B`（`-502 B` 純減）**。
- **EVO-54-05 ＆ Tier 0（Map & Gates 型 `AGENTS.md` 純減・Google Developers Blog RSS 統合）**: [`AGENTS.md`](AGENTS.md)・[`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)・[`00_COO/AGENTS.md`](00_COO/AGENTS.md)・[`02_Creative_Dept/AGENTS.md`](02_Creative_Dept/AGENTS.md)・[`04_Delivery_Dept/AGENTS.md`](04_Delivery_Dept/AGENTS.md) の重複記述を剪定し、常時ルール合計 `23,484 B` ➔ **`20,392 B`（`-3,092 B` / `-839 tokens` 純減）**。[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) に Google Developers Blog RSS を統合・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新・監査ログ [`evolution_20261208_v54.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261208_v54.md) 記録。

---

## 2026-12-08 (v53): Suno × AGY ハイブリッド音楽制作スイート（`/suno-music` ＆ `suno-mcp-plugin`）新設（常時ルール増 `±0 B`・独立QA PASS）

### 変更理由
1. Suno Pro（v5 / v5.5）の高品質音楽生成を Antigravity から安全かつ高品質に制御するため、即日稼働の AGY 内蔵 `browser` 協調制御と、公式リモート MCP（`https://api.suno.com/mcp` / OAuth 2.1）へのワンクリック昇格を両立するハイブリッド基盤を構築するため。
2. 優先用途（①CM/映像用インストBGM ➔ ②日本語ボーカル曲 ➔ ③DaVinci/Premiere・`/gemini-video` 連携）に直結する 48kHz/24bit PCM WAV マスタリング・EBU R128 ラウドネス正規化・視覚QAボード（`audio_audit_board.png`）を標準装備するため。

### Before / After
- **新規スキル（[`.agents/skills/suno-music/`](.agents/skills/suno-music/SKILL.md)）**: Win/Mac 共通ゼロ依存 CLI [`suno_studio.py`](.agents/skills/suno-music/scripts/suno_studio.py)（`doctor` / `plan` / `validate` / `prep` / `ingest` / `audit` / `export-nle`）、CM/ボーカル8プリセット＆4ラウドネス基準 [`presets.json`](.agents/skills/suno-music/references/presets.json)、v5.5 メタタグ＆日本語発音ガイド [`suno-v5-metatags-guide.md`](.agents/skills/suno-music/references/suno-v5-metatags-guide.md)、自動テスト [`test_suno_studio.py`](.agents/skills/suno-music/scripts/test_suno_studio.py)（4/4 PASS）を新設。Pro 月間DL枠保護の2段階ゲートと CAPTCHA Human-in-the-Loop 原則を明文化。
- **新規オンデマンドプラグイン（[`.agents/plugins/suno-mcp-plugin/`](.agents/plugins/suno-mcp-plugin/plugin.json)）**: 既定 `"disabled": true` で `https://api.suno.com/mcp` 接続定義を配備し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md) へ登録。
- **検証・QA**: `eval_harness.py` 89/89 PASS、`verify_org.py` PASS（常時ルール増 `±0 B`・`repo_plugins_validated: 4`）、独立 `qa-verifier` PASS。進化ログ [`evolution_20261208_suno_hybrid.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261208_suno_hybrid.md) 記録。

---

## 2026-12-08 (v52): `/system-evolution` Deep監査・P1〜P5全実施 — `PreToolUse` Chrome DevTools/gwscli事前遮断（`eval_harness` 89/89 PASS）・スキル段階的開示・503フォールバック・`AGENTS.md` 純減（`-1,952 B`）

### 変更理由
1. 過去30日（136会話・8,994ステップ）のログ集計で上位を占めた `chrome_devtools` 接続・権限プロンプトハング（96回）、`gemini-3.1-flash-image` 503混雑（19回）、`gwscli` フラグ誤記（7回）を決定論的な `PreToolUse` 事前遮断・フォールバック規定により根絶するため。
2. Zero-Net-Bloat 原則に基づき、肥大化スキル（`pc-env-sync` / `gemini-video` / `adsense`）の `references/` 分離と、`global-master-rules/rules/AGENTS.md`・ルート `AGENTS.md` の重複圧縮によって常時ルールを純減させるため。

### Before / After
- **P1・P4（`PreToolUse` 事前遮断 ＆ 回帰テスト89件化）**: [`hooks.json`](.agents/plugins/global-master-rules/hooks.json) に `call_mcp_tool|mcp_.*` を追加し、[`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) にて `DevToolsActivePort` 未接続時の `chrome_devtools` 事前 `deny`、`gwscli tasks complete_task --taskListId` 無効フラグ `deny`、`gwscli auth setup/login` 非対話 `deny` を実装。[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **84 ➔ 89/89 ケース PASS** へ拡充。
- **P2（`gwscli` `--schema` 徹底 ＆ Radar ノイズ除去）**: [`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) から `gwscli` 一本化済みの `gcalendar`/`gmail` を分離し、[`gwscli-commands-and-setup.md`](.agents/skills/gwscli/references/gwscli-commands-and-setup.md) へ全9サービス `--schema` 確認を明記。
- **P3（肥大化スキル段階的開示 ＆ 503フォールバック）**: [`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md)・[`gemini-video/SKILL.md`](.agents/skills/gemini-video/SKILL.md)・[`adsense/SKILL.md`](.agents/skills/adsense/SKILL.md) の詳細を各 `references/` へ分離し、`gemini-video` へ `503` 時 `gemini-nano-banana-2.1` 切替を明記。
- **P5 ＆ Tier 0（`AGENTS.md` 圧縮・状態更新）**: [`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md)・[`AGENTS.md`](AGENTS.md) の重複表現を圧縮し、常時ルール合計 `25,436 B` ➔ **`23,484 B`（`-1,952 B` / `-538 tokens` 純減）**。[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新・監査ログ [`evolution_20261208_v52.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261208_v52.md) 記録。

---

## 2026-12-07 (v51): `/system-evolution` Deep監査・EVO-01〜05全実施 — Canva/Figma JIT統制化（Frontmatter `-12,492 B`）・Hooks強化（`eval_harness` 84/84 PASS）・組版1文字追い出し機械検知・休眠スキル廃止＆常時ルール純減（`-634 B`）

### 変更理由
1. 新規連携した `canva`・`figma` プラグインの常駐化による `<skills>` Frontmatter 膨張（57件 / `18,114 B`）と常駐MCP超過警告、および直近83会話・8,173ステップの反復ボトルネック（`chrome_devtools` 権限ハング29件、`Get-ChildItem` Windowsパス末尾 `\` 境界抜け、QA初回合格率 53.8% の組版1文字追い出し/見出し折り返し、Drive 上 `git status` 単発タイムアウト）を決定論的に根絶するため。
2. Zero-Net-Bloat 原則に基づき、稼働ゼロの外来スキル `defuddle` 廃止と部門 `AGENTS.md` のジャンル固有重複細則の専任スキル移管によって常時ルールをさらに純減させるため。

### Before / After
- **EVO-01（`canva` / `figma` JITオンデマンド統制）**: [`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js) / [`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md) へ `canva`・`figma` の既定 `disabled` 統制を統合（アクティブスキル `57`件/`18,114 B` ➔ **`31`件/`5,622 B`［`-12,492 B` / ▲69.0%］**、常駐MCP `3` ➔ **`1`サーバー**）。
- **EVO-02（`org_guard.js` 決定論的 Hook 強化 ＆ 回帰テスト84件化）**: [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) / [`hooks.json`](.agents/plugins/global-master-rules/hooks.json) にて①`Get-ChildItem` 境界修正（Windowsパス末尾 `\` クォート解析・`-r`/`dir`/`ls`・`G:\`・`..`・`My Drive` 遮断、括弧式サブフォルダ許可）、②`Get-Content` 32KB超テキスト丸流し遮断、③不変検証器保護（`verify_*.py`・`eval_harness.py` 書込時 `ask`）、④`chrome_devtools/` 権限失敗時の内蔵 `browser` 誘導を追加。[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **73 ➔ 84/84 ケース PASS** へ拡充。
- **EVO-03（AGY v2.38.0 ブラウザ3層ルーティング・`/fork`・`gwscli --schema` 標準化）**: [`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)・[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)・[`gwscli/SKILL.md`](.agents/skills/gwscli/SKILL.md) を更新。
- **EVO-04（QA初回合格率改善 ＆ Drive Git 耐性）**: [`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py) に実描画行計測（段落最終行1文字追い出し・見出し多行折り返し検知、Python 3.15 `re.sub` 安全化）を追加し [`genre-print.md`](.agents/skills/design-system/references/genre-print.md) 更新。[`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py) / [`review-template.md`](.agents/skills/legal-dept/references/review-template.md) に証拠 Tier 矛盾検査、[`verify_all_projects.py`](07_QA_Dept/scripts/verify_all_projects.py) / `auto-git-sync/SKILL.md`（現 [`fleet-and-governance.md`](.agents/skills/pc-env-sync/references/fleet-and-governance.md)）に Drive Git リトライ耐性を追加（36案件全PASS）。
- **EVO-05 ＆ Tier 0（`defuddle` 廃止・部門 `AGENTS.md` 純減算・状態更新）**: `defuddle` を廃止し [`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) で自動パージ化。[`02_Creative_Dept/AGENTS.md`](02_Creative_Dept/AGENTS.md)・[`04_Delivery_Dept/AGENTS.md`](04_Delivery_Dept/AGENTS.md) の重複細則を [`writing/SKILL.md`](.agents/skills/writing/SKILL.md)・[`department-templates.md`](.agents/skills/coo-orchestrator/references/department-templates.md) へ移管し、常時ルール合計 `26,070 B` ➔ **`25,436 B`（`-634 B` / `-173 tokens` 純減）**。[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新・監査ログ [`evolution_20261207_v51.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261207_v51.md) 記録。

---

## 2026-12-06 (v50): JIT可変MCP（397➔6ツール）・3層外部記憶（`memory_ctl.py`）・脱Claude 3ジャンルデザインシステム＆COO最短計画プロトコル実装（常時ルール増 `±0 B`）

### 変更理由
1. 常時ロードされていた重量MCP（キャッシュ22サーバー/397ツール、`mcp-server-neon` 143ツール・`GitKraken` 33ツール・自作10 MCP等）と単発用途プラグインによる毎ターンのコンテキスト圧迫・常駐プロセス負荷を抜本解消するため。
2. NotebookLM（RAG検索）× Obsidian（構造化インデックス）× Google Drive（一次原本）の3層外部記憶と、印刷/Web/図版を分離した脱Claudeデザインシステム（Carbon設計批評×Neon機械幾何計測量産）＋依頼冒頭の3行最短実行計画を確立し、実業務の生産性を最大化するため。

### Before / After
- **JIT MCP Core化 ＆ プラグイン統制**: [`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) をデフォルト `-McpProfile core` へ刷新（常時MCP `18`稼働/`397`ツール ➔ **`1`サーバー/`6`ツール**、19残骸キャッシュ自動パージ）。`neon-db-plugin` / `blender-live-plugin` を普段OFFのオンデマンドプラグインへ隔離し、[`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js) で単発用途プラグイン5種を自動OFF統制（アクティブスキル `32`件 / `5,707 B`）。
- **3層外部記憶基盤**: Obsidian `00_System_Hub/` とゼロ依存CLI [`memory_ctl.py`](.agents/scripts/memory_ctl.py)（上限4KB想起・QA PASS必須＆Tier 4隔離ゲート付き還流）を新設し、[`obsidian/SKILL.md`](.agents/skills/obsidian/SKILL.md) へ統合。
- **脱Claude 3ジャンルデザインシステム ＆ COO最短計画**: [`design-system`](.agents/skills/design-system/SKILL.md)（`genre-print.md` / `genre-web.md` / `genre-diagram.md`）と Edge Headless 機械幾何検証 [`verify_layout_geometry.py`](07_QA_Dept/scripts/verify_layout_geometry.py) を実装。[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) へ依頼冒頭の3行最短実行計画、[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) へ全ローカルPlugin検証＆MCPバジェット監査を追加。`verify_org.py` 0エラー/0警告 PASS・常時ルール増 `±0 B`。監査ログ [`evolution_20261206_v50.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261206_v50.md) 記録。

---

## 2026-12-06 (v49): `/system-evolution` クォータ保護・トークン爆食防止・並列暴走遮断フック実装（`eval_harness` 73/73 PASS・常時増 `+302 B`）

### 変更理由
1. 高負荷モデル（`Claude Opus 5.5` 等）での `invoke_subagent(Model="inherit")` 4並列一斉起動による `429 RESOURCE_EXHAUSTED` 全滅を物理的に再発防止するため。
2. 直近14日軌跡（160会話 / 18,631ステップ）の反復エラー（`define_subagent` 重複30件・Claude系PDF直読・QA初回合格率51%）と、巨大ファイル丸読み・無圧縮画像直読によるトークン浪費を機械強制ガードで根絶するため。

### Before / After
- **Hooks 機械強制強化（[`hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js)）**: `invoke_subagent`（`Claude` 系 `inherit` 同時1本上限・全モデル最大3並列）、`define_subagent`（常設14種＋`.agents/agents/*.md` 重複遮断）、`read_file`（`Claude` 系 `.pdf` 直読遮断・32KB超テキスト行範囲未指定丸読み遮断・1.5MiB超画像直読遮断）、`PostToolUse`（`429` 即時縮退ガイド）を実装。
- **ルール・スキル更新**: [`global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) §1 へ並列＆クォータ保護（`+302 B`、常時ルール合計 `25,541 B` / `6,929 tokens`）、[`model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md)・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md)・[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md) へ量産フェーズ移行（`Claude 5.5` ➔ `Neon`）・429縮退・トークン節約・量産前機械セルフチェックを明記。
- **回帰テスト ＆ 監査**: [`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **73/73 ケース PASS** へ拡充、`verify_org.py` 警告0 PASS。監査ログ [`evolution_20261206_v49.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261206_v49.md) 記録。

---

## 2026-12-06 (v48): `/system-evolution` Deep監査・EVO-01〜05全実施 — 12重量プラグイン無効化（Frontmatter `-45,343 B`）・`check_upstream_radar.py` 3バグ修正・Pre/Post/Stop Hooks強化（53ケース全PASS）・コア`AGENTS.md`地図圧縮（`-7,161 B`）＆`INDEX.md`月次アーカイブ化

### 変更理由
1. 有効プラグイン増加（20件/132スキル）による `<skills>` 予算超過（161件/`59,449 B`）、古い `~/.local/bin/agy`（`1.5.14`）による最新 CLI（`1.5.25`）隠蔽、および `check_upstream_radar.py` の macOS SSL・`--models-json` 長文クラッシュ・Python 3.9 互換不具合を一掃するため。
2. 内部軌跡の上位エラー（行範囲逆転・空編集・`DevToolsActivePort` 遮断ループ）を `AGENTS.md` 純増ゼロで Hooks 機械強制し、コア `AGENTS.md` 4 ファイルの「地図化」と `INDEX.md` 月次アーカイブ分割により Zero-Net-Bloat を一段と推進するため。

### Before / After
- **EVO-01（プラグイン統治・CLI単一化・`INDEX.md` 分割）**: [`env_doctor.js`](.agents/skills/pc-env-sync/scripts/env_doctor.js) へ未使用重量 12 プラグイン（`flutter`/`firebase`/`chemistry`/`genomics`/`scientific-literature`/`structural-biology` 等）の自動無効化を追加・実機適用（アクティブスキル `161` 件/`59,449 B` ➔ **`49` 件/`14,106 B`［`-45,343 B`］**）。古い `~/.local/bin/agy` を整理し `~/.gemini/bin/agy`（`1.5.25`）へ単一化。[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) から 2026年11月完了案件 16 件を [`INDEX_archive_2026_11.md`](04_Delivery_Dept/outputs/INDEX_archive_2026_11.md) へ退避（`21,940 B` ➔ **`10,073 B`［`-11,867 B`］**）。
- **EVO-02（上流監視 ＆ Python 3.9 互換修正）**: [`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) の macOS SSL 証明書検証エラー（`certifi`/`curl` フォールバック）、`--models-json` 生 JSON 引数クラッシュ、および `agy` 探索順を修正（`network_errors: 3` ➔ **`0`**、`upstream_state.json` へ公式 SDK 9 URL 反映）。[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) も `~/.gemini/bin/agy` 優先と Python 3.9 `--out` 互換へ統一。
- **EVO-03（Pre/Post/Stop Hooks 強化）**: [`hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) へ `read_file` 行範囲ガード、`edit_file` 空編集ガード（配列・JSON文字列 `Edits` 両対応）、`PostToolUse` の `DevToolsActivePort` エラー限定回復ガイド、`Stop` の `continuationActive: true` 無限ループ防止付き軽量構文検証ゲートを追加。
- **EVO-04（軌跡連動 Eval ＆ 差分集中 QA）**: [`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py) へ `--emit-eval-candidates` を実装し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **53/53 ケース PASS** へ拡充。[`qa_and_autofix.md`](.agents/skills/coo-orchestrator/references/qa_and_autofix.md) を新設して [`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) へ統合。
- **EVO-05（コア `AGENTS.md` 4 ファイル地図圧縮 ＆ AI Tools Addendum 明記）**: `global-master-rules/rules/AGENTS.md`・`07_QA_Dept/AGENTS.md`・`00_COO/AGENTS.md`・`05_System_Evolution_Dept/AGENTS.md` の安全制約・禁止境界を完全維持しつつ詳細手続きを `references/` へ委譲し、常時ルール合計 `32,400 B` ➔ **`25,239 B`（`-7,161 B` / `-1,971 tokens`）** へ削減。[`gwscli/SKILL.md`](.agents/skills/gwscli/SKILL.md) へ 2027-02 AI Tools Addendum の 30 日保持・学習利用禁止制約を追記。独立 `qa-verifier` PASS・`verify_org.py` 警告 0 PASS。監査ログ [`evolution_20261206_v48.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261206_v48.md) 記録。

---

## 2026-12-05 (v47): `/system-evolution` Deep監査・全5提案適用 — PS5.1 `python -c` 構文ガード・QAコンテキスト分割＆Headless Edge標準化・上位3スキル分離（`-28,238 B`）・6プラグイン常駐解除＆案件ルール目次化（`-6,411 B`）

### 変更理由
1. 導入プラグイン急増（5→14件）に伴う `<skills>` コンテキスト予算超過、直近14日（144会話/16,882ステップ）で残存していた PowerShell 5.1 の `python -c` 構文エラー（55件）、`qa-verifier` への高解像度画像一括投入クラッシュ、および Chrome DevTools 手動 Allow 60秒待ちハング（23件）を決定論的に解消するため。
2. 肥大化した上位3スキル（`audio-meeting-minutes` / `wordpress-avada-maintenance` / `gwscli`）および個別案件常時ルールを Progressive Disclosure / 目次化により大幅減量しつつ、常時有効ルールの Zero-Net-Bloat（`±0 B`）を維持するため。

### Before / After
- **P1（Tier 0：状態同期）**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) を14プラグイン構成・最新バージョンで更新。
- **P2（PS5.1 `python -c` 事前遮断 ＆ 回帰テスト36件化）**: [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) にルール `5e`（複数行・`\"`・バッククォート・`$` 変数展開・`'... '` 内 `"`・未クォートの `python -c` / `py -c` を事前 `deny` し `@'...'@ | python -` へ誘導）を追加し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **36ケース全 PASS** へ拡充（常時ルール `±0 B`）。
- **P3（QAコンテキスト予算プリフライト ＆ Headless Edge 標準化）**: [`verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py) に `qa_batch_plan`（画像3枚・合計4MiB・単体1.5MiB・600行閾値）を実装し、[`coo-orchestrator`](.agents/skills/coo-orchestrator/SKILL.md)・[`writing`](.agents/skills/writing/SKILL.md)・[`krpano`](.agents/skills/vr-tour/references/krpano-124.md)・[`pano2vr`](.agents/skills/vr-tour/references/pano2vr-8.md) で非対話ローカルHTML/WebGL検証の `msedge.exe --headless=new` 第一選択を標準化。
- **P4（上位3スキル `references/` 分離・7 Frontmatter 圧縮・プラグイン予算監視）**: [`audio-meeting-minutes`](.agents/skills/audio-meeting-minutes/SKILL.md)・[`wordpress-avada-maintenance`](.agents/skills/wordpress-avada-maintenance/SKILL.md)（[`07_QA_Dept/AGENTS.md`](07_QA_Dept/AGENTS.md) 参照節同期）・[`gwscli`](.agents/skills/gwscli/SKILL.md) の詳細仕様を各 `references/*.md` へ分離（起動本文計 **`-28,238 B`** 純減）、上位7スキル Frontmatter 圧縮（**`-870 B`** 純減）、[`sync_workspace_items.py`](.agents/skills/gwscli/scripts/sync_workspace_items.py) に `--preflight-only` ＆ 事前ヘルスチェック追加、[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) に有効プラグイン `<skills>` 予算監視を追加。
- **P5（6プラグイン常駐解除・`gwscli` 集約・案件常時ルール目次化）**: `robotics`・`cloudflare`・Workspace重複4種（`gcalendar`/`gdrive`/`gmail`/`gslides`）を `agy plugin disable` で無効化（常駐スキル `96` ➔ **`44件`**、予算超過を完全解消）、[`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md) に常駐台帳＆`meshy_meshy` 二重登録禁止を追記、桐林プロジェクト常時ルールを目次化スリム化（`17,181 B` ➔ **`10,770 B`［`-6,411 B`］**）。監査ログ [`evolution_20261205_v47.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261205_v47.md) 記録。

---

## 2026-12-04 (v46): 公式 Google Workspace CLI（`gwscli`）導入・`pc-env-sync` 自動同期化・議事録後段（Calendar＋Google ToDo）一気通貫連携

### 変更理由
1. 2027年2月施行の *Google Workspace AI Tools Addendum* へ先行準拠し、Antigravity 上で HITL 承認が正常機能する公式 `gwscli`（Google カレンダー・Google ToDo［Tasks］・Drive 等9サービス対応）を Windows/macOS 全端末で標準利用可能にするため。
2. 議事録（`audio-meeting-minutes`）出力直後に、抽出された「次回会議日程」の Google カレンダー登録と「決定アクションアイテム」の Google ToDo 一括追加（Google Docs 議事録URLリンク付）をワンストップで実行できるようにするため。

### Before / After
- **公式 `gwscli` 実機導入・ETag 自動更新・全PC同期化**: `$HOME\.local\bin\gwscli.exe`（`v1.0.6`）を導入し、[`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)（純ASCII）・[`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)（LF改行）・[`pc-env-sync/SKILL.md`](.agents/skills/pc-env-sync/SKILL.md) へ自動導入・上流 `ETag` 比較による自動アップデート・User PATH 登録・認証状態チェックを組み込み。`.gwscli/` 等を [`.gitignore`](.gitignore) へ追加。
- **`gwscli` スキル・一括登録補助CLI新設 ＆ 議事録後段連携**: [`.agents/skills/gwscli/SKILL.md`](.agents/skills/gwscli/SKILL.md) および [`sync_workspace_items.py`](.agents/skills/gwscli/scripts/sync_workspace_items.py)（`.gdoc.json` Google Docs URL 自動付与・既存 ToDo 二重登録スキップ・カレンダー時間帯ダブルブッキング事前検知・ToDo 一括追加）を新設し、[`audio-meeting-minutes/SKILL.md`](.agents/skills/audio-meeting-minutes/SKILL.md) §5 へ統合。
- **Google Workspace 公式エコシステム常時レーダー化**: [`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)・[`deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)・[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md) を拡張し、`gwscli` 新バージョン/新サービス・公式 `*mcp.googleapis.com` エンドポイント追加・Antigravity 公式 Workspace プラグイン群の差分を常時監視・積極提案する体制へ強化。

---

## 2026-12-04 (v45): `/system-evolution` Deep監査・全5提案適用 — `org_guard.js` 頻発エラー事前遮断・AGY `v2.38.0`/`1.5.24` 追随・`verify_deliverables.py` 新設・常駐 `-3,893 B` 純減

### 変更理由
1. Antigravity App `v2.38.0`・IDE Extensions `v1.14.0`・ローカル `agy` CLI `1.5.24` への更新差分追随、および直近14日（73会話/6,952ステップ）の失敗上位（`.gdoc` 直読・Windows裸 `rg`・無制限再帰走査・QA差し戻し）を自然言語ルール純増ゼロで決定論的に防止するため。
2. 部門 `AGENTS.md` 定型書式の `references/` 分離・13スキル Frontmatter 圧縮・`AICHANGELOG.md` 月次アーカイブにより常時コンテキストを一段と軽量化するため。

### Before / After
- **P1（`PreToolUse` ガード拡張 ＆ 監査 `--out` 標準化）**: [`.agents/plugins/global-master-rules/hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) へ `.gdoc`/`.gsheet`/`.gslides` 直読 `deny`・Windows裸 `rg` `deny`・ルート直下 `-Depth` なし `Get-ChildItem -Recurse` `deny` を追加。[`check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py)・[`mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py)・[`verify_org.py`](07_QA_Dept/scripts/verify_org.py) へ `--out <path>` を追加し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を **30ケース全 PASS** へ拡充。
- **P2（AGY 公式仕様追随 ＆ `agy plugin validate` 統合）**: [`plugin.json`](.agents/plugins/global-master-rules/plugin.json) へ `"version": "1.1.0"` を追加し [`verify_org.py`](07_QA_Dept/scripts/verify_org.py) §5.5 へ公式 `agy plugin validate` を統合（警告0 PASS）。[`remote-agents/SKILL.md`](.agents/skills/remote-agents/SKILL.md) §4 の解消済み旧制限を撤去し、[`system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md) へ `Same conversation each run` を反映。
- **P3（QA 事前検証スクリプト新設）**: 読取専用 [`07_QA_Dept/scripts/verify_deliverables.py`](07_QA_Dept/scripts/verify_deliverables.py)（実ファイル数/容量/SHA256・`#anchor`/相対リンク実在・表記ゆれ検査）を新設し、[`qa-verifier.md`](.agents/agents/qa-verifier.md)・[`coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) へ統合。
- **P4（部門ルール分離 ＆ スキル Frontmatter 圧縮）**: `01_Research` / `03_Marketing` / `04_Delivery` の `AGENTS.md` 定型書式を [`department-templates.md`](.agents/skills/coo-orchestrator/references/department-templates.md) へ分離し、13スキルの Frontmatter を1行圧縮（常時ルール `33,256 B` ➔ **`31,436 B`［`-1,820 B` / `8,549 tokens`］**、Frontmatter `7,194 B` ➔ **`5,121 B`［`-2,073 B`］**、計 **`-3,893 B` 純減**、単体閾値 `400 B` 引き締め済）。
- **P5（Tier 0 状態更新 ＆ 月次アーカイブ）**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json) 更新、2026-11（v32〜v41）を [`AICHANGELOG_2026-11_v32-v41.md`](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md) へ移管、監査ログ [`evolution_20261204_v45.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261204_v45.md) 記録。

---

## 2026-12-04 (v44): 木下建設（`kinoshitakensetsu.jp`）業務一式の独立プロジェクト分離・GitHub非公開リポジトリ化

### 変更理由
1. `nobuyukitakahashi` 内の各部門フォルダに分散していた木下建設株式会社のサイト・採用広報業務資産全101件（ユニーク90件＋重複残置JPG 11件）を、他クライアント21サイトと同一階層の独立プロジェクト `G:\マイドライブ\git\antigravity\kinoshitakensetsu.jp` へ完全分離し、リポジトリの責務分離と軽量化を図るため。

### Before / After
- **新設独立プロジェクト（`antigravity/kinoshitakensetsu.jp`）**: `AGENTS.md`・`.gitignore`・`AICHANGELOG.md`・`for_agent/`（`PROJECT_MASTER.md`・調査/法務/広報/ログ）・`sources/`（原典PDF・録音・本番スクショ・抽出写真37枚）・`aimeikai_2027/`（汎用相対パス化した生成スクリプト3点・HTML 7点・プレビュー13点・本番PDF 3点・JPG 11点）・`site/` へ単一正本集約し、Google Drive 4防御適用ローカル Git 初期化 ＆ GitHub 非公開リポジトリ（`nobuyukitakahashi/kinoshitakensetsu.jp`）へ Push。
- **`nobuyukitakahashi` 軽量化**: SHA-256 ハッシュ一致検証後に移管対象90ファイル＋重複残置 JPG 11枚（計101ファイル）を撤去し、[`04_Delivery_Dept/outputs/INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) を整合更新。

---

## 2026-12-03 (v43): `/system-evolution` Deep監査・全5提案適用 — Zero-Net-Bloat超過解消（-5,860 B）・`org_guard.js` PS5.1事前遮断・宣言的 `.agents/agents/` 移行・休眠スキル統合

### 変更理由
1. 常時ルール合計が `39,116 B`（目標 `38,500 B` 超過）に達し、かつ `.agents/rules/global-policy.md` が `trigger:` 欠落でサイレント破棄されていたため、Map-Not-Manual 原則で抜本軽量化・修復するため。
2. 内部軌跡マイニング（14日・127会話）で顕在化した PowerShell 5.1 構文エラー（51件）・サブエージェント重複定義エラー・QA FAIL 根拠の180文字切り詰め盲点・休眠12スキルによる常時 Frontmatter 圧迫を決定論的に解消するため。

### Before / After
- **P1（コアルール軽量化・修復）**:
  - [`.agents/plugins/global-master-rules/rules/AGENTS.md`](.agents/plugins/global-master-rules/rules/AGENTS.md) の詳細モデル表・4択定型文・`swarm` 昇格手順を [`.agents/skills/coo-orchestrator/references/model_routing.md`](.agents/skills/coo-orchestrator/references/model_routing.md) へ分離し廃止 `Argon` 注記を削除。
  - [`.agents/rules/global-policy.md`](.agents/rules/global-policy.md) へ `trigger: always_on` を付与し重複を削除。[`07_QA_Dept/scripts/verify_org.py`](07_QA_Dept/scripts/verify_org.py) へ `trigger:` および `.agents/agents/*.md` 検証を追加（ルール合算 `39,116 B` → `33,256 B`、`-5,860 B` 純減・警告0）。
- **P2（PS5.1 `PreToolUse` 事前遮断 ＆ 回帰テスト）**:
  - [`.agents/plugins/global-master-rules/hooks.json`](.agents/plugins/global-master-rules/hooks.json) / [`org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js) へ `run_command` 監視（裸 `&&`/`||`・コード/文書リダイレクト遮断）を追加し、[`eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py) を18テスト全 PASS へ拡充。
- **P3（宣言的サブエージェント移行）**:
  - `.agents/agents/` に `qa-verifier.md`（書込ツール除外・静的読取専用）・`research-dept.md`・`creative-dept.md`・`delivery-dept.md` を新設し、[`.agents/skills/coo-orchestrator/SKILL.md`](.agents/skills/coo-orchestrator/SKILL.md) の動的定義表を削除。
- **P4（軌跡マイナー高度化 ＆ 画像プリフライト）**:
  - [`05_System_Evolution_Dept/scripts/mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py) へ `NG指摘` 優先本文抽出（400文字）と5細分類バケットを追加。`photoshop` / `blender` スキルへ高解像度画像読込前リサイズ確認を追記。
- **P5（休眠スキル整理・`06_Legal_Dept` 分離・全PC同期対応）**:
  - Obsidian/ノート系5スキルを単一 [`.agents/skills/obsidian/SKILL.md`](.agents/skills/obsidian/SKILL.md)＋`references/` へ統合、休眠6スキル Frontmatter 1行圧縮（Frontmatter `9,409 B` → `7,121 B`、`-2,288 B`）、[`06_Legal_Dept/AGENTS.md`](06_Legal_Dept/AGENTS.md) テンプレートを `legal-dept/references/review-template.md` へ分離。
  - [`sync_pc_env.ps1`](.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1) / [`sync_mac_env.sh`](.agents/skills/pc-env-sync/scripts/sync_mac_env.sh) へ旧5スキル自動削除＋`.agents/agents/*.md` 同期を追加。
- **T0（状態更新・監査ログ）**: [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json)（`v2.37.0` / CLI `1.5.22` / 20モデル）、[`evolution_20261203_v43.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261203_v43.md)。

---

## 2026-12-01 (v42): JIN 自己改善システム v2.0（Meta-Harness）構築 — 4軸センサー・軌跡マイニング・Zero-Net-Bloat監査・並列調査ワークフロー・定期Automation統合

### 変更理由
1. AGY公式最新仕様（`llms.txt`・`changelog.md`・内蔵スキル）の取り込みと、競合エージェント（Claude Code / Cursor / OpenAI Codex）の優良ハーネス設計のAGYネイティブ翻訳、および自身の実行ログ（`transcript.jsonl`）からの失敗パターン抽出を人手頼みでなく決定論的に継続実行するため。
2. 常時有効ルールの合算トークン予算（`defaultRulesBudget = 20,000 tokens`）超過によるサイレント降格を防ぐ **Zero-Net-Bloat（純増ゼロ・減算優先）ガバナンス** と、無人定期実行（読取・提案専用）／有人承認適用の安全分離を確立するため。

### Before / After
- **4軸センサー ＆ 状態管理新設**:
  - [`05_System_Evolution_Dept/scripts/check_upstream_radar.py`](05_System_Evolution_Dept/scripts/check_upstream_radar.py) ＋ [`upstream_state.json`](05_System_Evolution_Dept/state/upstream_state.json): 公式 `llms.txt`（145 URL）・5製品 Changelog・内蔵16スキル・27モデルの差分および自前コード代替候補を自動検出。
  - [`05_System_Evolution_Dept/scripts/mine_trajectories.py`](05_System_Evolution_Dept/scripts/mine_trajectories.py): 直近 `transcript.jsonl`（95会話/10,544ステップ）から失敗ホットスポット（PS1非ASCII 40件等）・`qa-verifier` 実績・死蔵スキル・モデル別キャッシュ率を定量集計（秘密情報マスク付き）。
  - [`05_System_Evolution_Dept/state/rejected_proposals.json`](05_System_Evolution_Dept/state/rejected_proposals.json): 不採用案の再提案ループ防止ストア。
- **ガードレール事前遮断 ＆ 回帰テスト自動化**:
  - [`.agents/plugins/global-master-rules/scripts/org_guard.js`](.agents/plugins/global-master-rules/scripts/org_guard.js): `.agents/` 配下 `.ps1` への非ASCII書き込みを `PreToolUse` で事前 `deny` し、`edit_file` 時の 24KB 超過検知も追加。
  - [`05_System_Evolution_Dept/scripts/eval_harness.py`](05_System_Evolution_Dept/scripts/eval_harness.py)（9ケース単体テスト PASS）を [`07_QA_Dept/scripts/verify_org.py`](07_QA_Dept/scripts/verify_org.py) v2（合算トークン・Frontmatter容量監視追加）へ統合。
  - [`.agents/skills/pc-env-sync/references/windows-noninteractive-install.md`](.agents/skills/pc-env-sync/references/windows-noninteractive-install.md): Windows UAC ハング回避定石をオンデマンド参照化。
- **並列調査ワークフロー ＆ 定期 Automation**:
  - [`05_System_Evolution_Dept/workflows/deep_evolution_audit.py`](05_System_Evolution_Dept/workflows/deep_evolution_audit.py)、[`.agents/skills/system-evolution/SKILL.md`](.agents/skills/system-evolution/SKILL.md)、[`05_System_Evolution_Dept/AGENTS.md`](05_System_Evolution_Dept/AGENTS.md) を v2 へ刷新（常時ルール合算 `38,364 B` → `38,310 B`、`-54 B` 純減達成）。
  - 定期バックグラウンド Automation **`JIN Self-Evolution Radar`**（毎月1日・15日 09:00 `Asia/Tokyo`、読取・レポート生成専用）を構成。
- **監査ログ**: [`05_System_Evolution_Dept/evolution_logs/evolution_20261201_v42.md`](05_System_Evolution_Dept/evolution_logs/evolution_20261201_v42.md)

---

> 過去の変更履歴アーカイブ:
> - 2026年11月後半（v32〜v41）: [05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v32-v41.md)
> - 2026年11月前半（v01〜v31）: [05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v01-v31.md](05_System_Evolution_Dept/changelogs/AICHANGELOG_2026-11_v01-v31.md)

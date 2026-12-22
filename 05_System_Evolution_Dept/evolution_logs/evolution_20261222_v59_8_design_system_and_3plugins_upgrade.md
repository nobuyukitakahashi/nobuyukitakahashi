# 組織自律進化・改善実施ログ（20261222 / v59.8: `/design-system` 機械検査強化・並置比較 `compare` / `DESIGN.md` 生成 ＆ Mobbin・Stitch・Figma 3プラグイン JIT 統合）

- **実施日時**: 2026-12-22 22:00 JST
- **対象部門**: `05_System_Evolution_Dept`（Lane C）× `07_QA_Dept` × `/design-system` × `/pc-env-sync`
- **判定ステータス**: `[UPDATED: ①〜④全件実装・常時ルール ±0 B / ローカルスキルFM ±0 B・全31回帰テスト PASS・双方向プロファイル verify_org PASS]`

---

### 1. 背景 ＆ 実測で特定した4つの課題

1. **機械幾何検査の抜け穴（[`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py)）**:
   - `MEASURE_JS` で計測していた和文1文字落ち（`widow_1char`）・見出し端数折れ・表ラベル折れが `--mode print` のみで評価されており、`--mode web` / `editorial` の全3画面幅（`1440×900` / `768×1024` / `390×844`）で素通りしていた。
   - 原則6「手計算インラインSVGイラスト全面禁止」、原則8「極太和文 `weight >= 800` × `palt` × 負 `letter-spacing` 重複潰れ・ネガティブ `margin-left` 左端突き出し・ロックアップ左軸/幅ズレ（`> 2px`）」、および WCAG 2.1 AA コントラスト比・余白率の実DOM検査が未実装だった。
2. **参考サイト並置比較・`DESIGN.md` 変換の自動化不在（[`design_radar.py`](../../.agents/scripts/design_radar.py)）**:
   - 原則7「参考サイトとの実DOM数値＆スクショ並置比較」を決定論的に一発出力する CLI がなく、抽出した CSS DNA を Stitch Design / Figma 用の `DESIGN.md` および `design_spec.json` へ変換する導線が未接続だった。
3. **3大デザインプラグインとのパイプライン未統合（[`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)・[`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md)）**:
   - 新規導入した **Mobbin**・**Stitch Design**・**Figma** と国内和文 CSS DNA（SANKOU! 等）・機械幾何QAの役割分担が未定義だった。
4. **プラグイン常駐膨張と自動同期競合（[`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py)）**:
   - 3プラグイン同時有効時は `+31` スキル・`+16,970 B` が毎ターン注入され、`SessionStart` 自動同期で `figma` が強制 `disable` される一方、`mobbin`・`stitch` が残って `verify_org.py` ラチェット（`5,074 B`）が `FAIL` となる競合が発生していた。

---

### 2. 改善アクション実施詳細（柱①〜④）

1. **[柱① / Tier 2] [`verify_layout_geometry.py`](../../07_QA_Dept/scripts/verify_layout_geometry.py) 機械検査の全面強化（常時トークン `±0 B`）**:
   - `web` / `editorial` 全3ブレークポイントでも `widow_1char`（和文1文字落ち）・表ラベル端数折れ・見出し折れを自動検出するよう拡張。
   - HTML 内インライン大型手書き `<svg>` イラスト（`> 36×36px` かつ複合図形プリミティブ構成。単体 `--mode diagram` SVG・`<= 32px` UIアイコン・`<= 16px` 線/矢印・公式ロゴ原本は誤検知除外）の自動遮断を実装。
   - 極太和文（`weight >= 800`）の `"palt"` × 負 `letter-spacing` 文字潰れ、ネガティブ `margin-left` 左端突き出し、`[data-lockup]` / `.hero-lockup` 等の左軸・幅同期ズレ（`> 2.0px`）検出を実装。
   - アルファ合成対応の実効背景色×文字色 WCAG 2.1 AA コントラスト比検査（画像/グラデ背景・装飾透かし除外）および 120点 `elementFromPoint` による実測 `whitespaceRatio`・上位色面積比 `paletteTop` 出力を実装し、タイムアウト時の Windows `taskkill /F /T` プロセス回収を追加。
2. **[柱② / Tier 1] [`design_radar.py`](../../.agents/scripts/design_radar.py) に `compare` 並置比較 ＆ `export-design-md` を追加（常時トークン `±0 B`）**:
   - `CSS_DNA_PROBE_JS` を拡張し、`logoWidthPx`・`headingWidthPx`・`sectionPadYPx`・`whitespaceRatio`・`colorDistribution` を実測抽出（URL・ローカルHTML両対応）。
   - `design_radar.py compare --ref <URL_or_HTML> --target <HTML_or_URL> [--out-dir <dir>] [--strict]` を追加し、本家と制作物の数値差分表＋`1440×900` スクショ＋左右並置ボード `side_by_side_compare.png`（ジャンプ率崩壊・丸角カード退行・余白圧迫の `PASS/WARN/FAIL` 判定付き）を自動生成。
   - `design_radar.py export-design-md --source <URL_or_HTML_or_query> --out DESIGN.md --spec-out design_spec.json` を追加し、Stitch / Figma 互換の `DESIGN.md`（`70:25:5` 配色・和文ロックアップ規約入り）と `/design-system` 用 `design_spec.json` を一発出力。
3. **[柱③ / Tier 1] `/design-system` × Mobbin・Stitch・Figma 統合プロトコル定義**:
   - [`design-system/SKILL.md`](../../.agents/skills/design-system/SKILL.md)（`4,490 B <= 4,500 B`・FM `±0 B`）と [`pipeline-and-rubric.md`](../../.agents/skills/design-system/references/pipeline-and-rubric.md) §5 に、Mobbin（実在UI構造）× SANKOU!（和文DNA）× Stitch（`DESIGN.md` 注入キャンバス試作）× Figma（カンプ双方向変換）× `verify_layout_geometry.py` / `compare` 検収の一気通貫フローを統合。
4. **[柱④ / Tier 2] 12時間TTL付き `design` ⇄ `core` プラグインJITプロファイル統制**:
   - [`env_doctor.js`](../../.agents/skills/pc-env-sync/scripts/env_doctor.js)・[`sync_pc_env.ps1`](../../.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1)・[`sync_mac_env.sh`](../../.agents/skills/pc-env-sync/scripts/sync_mac_env.sh)・[`verify_org.py`](../../07_QA_Dept/scripts/verify_org.py)・[`fleet-and-governance.md`](../../.agents/skills/pc-env-sync/references/fleet-and-governance.md) に `plugin-profile design|core|status`（既定12時間TTL・期限切れ/破損時 Fail-Closed で `core` 自動縮退）を実装。
   - `design` 有効中は `mobbin`・`stitch`・`figma` 全3種を一括 `enable` して `SessionStart` での勝手な無効化を抑止しつつ、デザイン3種以外のベースラインを [`org_quality_ratchet.json`](../state/org_quality_ratchet.json) の天井 `5,074 B` で厳格監視。非デザイン時（`core` または TTL 満了後）は3種を一括 `disable` して毎ターン `-16,970 B` を自動回収。

---

### 3. 検証結果（2サイクル連続実測 ＆ 回帰テスト）

- [`test_verifiers.py`](../scripts/test_verifiers.py) に `TestDesignSystemUpgrade598`（3テスト）を追加し、全 **31/31 PASS**（2サイクル連続 OK）。
- [`eval_harness.py`](../scripts/eval_harness.py) **177/177 PASS**。
- [`verify_org.py --strict-ratchet`](../../07_QA_Dept/scripts/verify_org.py)：`core` プロファイル（FM `4,274 B <= 5,074 B`）および `design` プロファイル（コア基準 `4,274 B <= 5,074 B` ＋ デザインJIT枠内）の双方向で **`STATUS: PASS`（`errors: 0, warnings: 0`）** を確認。

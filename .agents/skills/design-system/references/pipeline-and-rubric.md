# Design System パイプライン詳細コマンド ＆ 5軸審美ルーブリック

[`SKILL.md`](../SKILL.md) から分離した Phase 1〜4 の動的プリフライト CLI 引数・検収ルーブリック・Taste Ledger 還流仕様です。

---

## 1. Phase 1：Art Direction 動的プリフライト（`Gemini 4 Carbon (High)`）
- **Editorial / LP / ポスター / ブランド制作時**:
  ```powershell
  python "$HOME/.local/bin/design_radar.py" brief "<案件ジャンル・狙う質感>" --lane editorial
  ```
  最新の洗練構造パターン・過去の高評価重み・禁止 Anti-Pattern を動的取得し、**Visual Anchor First**（参考画像または Nano Banana 3 `--svg-layers` / `--decompose-layers` 先行）で `design_spec.json` と表紙＋代表1頁（1号機）を設計し、Edge Headless PNG を目視確認して確定する。
- **Web 制作・更新時**:
  ```powershell
  python "$HOME/.local/bin/web_guidance.py" brief "<英語2〜5語UI要件>"
  ```
  Google 公式最新 HTML/CSS/JS ベストプラクティスを動的取得して組み込む。

## 2. Phase 2：機械幾何ゲート（`Gemini 4 Neon (High)`）
確定した1号機トークンで全頁・全図版を高速量産し、提出前に必ず機械監査で **`errors: 0`** まで自律修正する：
```powershell
python 07_QA_Dept/scripts/verify_layout_geometry.py --input <target.html_or_svg> --mode print
```

## 3. Phase 3：5軸マルチモーダル審美ルーブリック（`qa-verifier` on `Gemini 4 Carbon (High)`）
機械計測 `0 errors` 通過後の代表レンダリング画像のみを `qa-verifier` へ渡し、各5点・25点満点（**全項目4点以上かつ合計21点以上で `PASS`**）で検収する：
1. **Hierarchy**（視線誘導・情報優先度）
2. **Whitespace**（余白設計・呼吸感）
3. **Precision**（文字詰め・整列・ノイズゼロ）
4. **Fitness**（媒体・目的に対する適合性）
5. **Tension ＆ Anti-Template**（脱・無難な枠収まり／ジャンプ率・非対称・切れ味。※Editorial レーンで均等カード枠羅列またはジャンプ率 `2.5x` 未満は即 `FAIL`）

## 4. Phase 4：正本納品・記憶還流・Taste Ledger フィードバック（`Gemini 4 Hydrogen (Medium)`）
- `04_Delivery_Dept` 格納・`INDEX.md` 更新後、確定知見を還流：
  ```powershell
  python "$HOME/.local/bin/memory_ctl.py" writeback --qa-status PASS
  ```
- 審美評価とユーザーフィードバックを Taste Ledger へ記録し、次回以降のプリセット重みと Anti-Pattern を自動進化させる：
  ```powershell
  python "$HOME/.local/bin/design_radar.py" feedback --project <slug> --preset <preset> --tension <1-5> --overall <1-25>
  ```

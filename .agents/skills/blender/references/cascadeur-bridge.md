# Cascadeur 2026.3+ 連携 ＆ 2系統ブリッジ設計リファレンス

Blender 5.3（空間・カメラ・照明・顔表情・物理検収）と Cascadeur 2026.3+（全身物理モーション・AutoPosing・AutoPhysics・AI Cloud）の重複なしハイブリッド運用ガイド。

---

## 1. 接続方式（オンデマンド・プラグイン ＋ 0トークン CLI）

Cascadeur 2026.3.2 以降はローカル Streamable HTTP MCP サーバー（`http://127.0.0.1:8765/mcp`）と Plain HTTP（`/health`, `/run`）を標準搭載する。

1. **Cascadeur 側起動**: シーンを1つ開いた状態で上部メニュー `Scripts` ➔ `MCP` ➔ `Start script server` をクリック（常時自動起動は Settings の `Launch MCP server` を ON）。※ `Register MCP` は Claude Code / Codex 用なので実行不要。
2. **AGY オンデマンド MCP プラグイン**（普段 `disabled: true` で 0トークン隔離）：
   - 原本：`nobuyukitakahashi/.agents/plugins/cascadeur-mcp-plugin/`（`url: http://127.0.0.1:8765/mcp`）
   - 対話的に 12 MCP ツール＋7 公式ドキュメントを使う時のみ `agy plugin enable cascadeur-mcp-plugin`（または UI 1クリック）で ON。
3. **ゼロ依存 Python CLI（プラグイン OFF でも常時 0トークン実行可）**：
   - `python "$HOME/.local/bin/cascadeur_cli.py" health --strict`
   - 主要コマンド：`health --strict` / `tools` / `doc <guide|operations|traps|...>` / `scene-info` / `open <path>` / `close --discard` / `run --code "..."` / `render <out.png>` / `export-motion-json <out.json>`

---

## 2. 対象別の 2系統ブリッジ設計（既存資産の保護）

| 対象 | Cascadeur の役割 | Blender 5.3 側への統合方式 | 狙い |
| :--- | :--- | :--- | :--- |
| **① GNM V4 リアル人体** ([`gnm-human-model.md`](gnm-human-model.md)) | Kimodo / Video MoCap / AutoPosing＋AutoPhysics で全身モーション生成（FBX / GLB） | **64制御ボーンへ直接リターゲット**（88変形 Swing-Twist は C++ ドライバ自動追従＋顔 383D PCA / OpenXR 68種を重畳） | 実寸身長比・接地・LBS誤差 `<1e-4m` を維持したまま全身演技を量産 |
| **②-A 通常リグ・マスコット**（頭身あり／四肢・尻尾） | クイックリグまたは IK チェーンで AutoPhysics 適用（FBX / GLB） | Blender 側の標準アーマチュアへ直接リターゲット | 跳躍・着地・重心移動・尻尾揺れを物理ベース自動化 |
| **②-B 丸胴体・超短手足マスコット** ([`mascot-animation-v8.md`](mascot-animation-v8.md)) | **物理モーション軌道ソースとして利用**（Root 重心軌道・体幹傾き・手足タイミング角のみ） | **スキニング直当て禁止**。`cascadeur_cli.py export-motion-json` で抽出した重心軌道・角度カーブを v8 の `SO(3)` 剛体腕・`z_crotch` ドーム足ドライバ＋48kHz同期SEへ投入 | 「Cascadeurの自然な重心・間（ま）」と「v8のしわ・ひれ・影スジゼロ造形」を両立（**Free版でもJSON抽出可**） |

---

## 3. ライセンス選定基準（2026年時点）

- **検証・プロトタイプ／②-B JSON軌道抽出のみ**: **Free（\$0）** で MCP 接続・AutoPosing・AutoPhysics・`RenderToFile`・JSON 軌道抽出まで完結可能（`.casc` 専用・FBX/GLB 出力不可・商用不可）。
- **商用法人案件（GNM V4 / 通常リグへの FBX・GLB・USD 書き出し＋リターゲット）**: **Pro**（商用制限なし＋Animation Retargeting 標準搭載＋AI Cloud クレジット枠大）を選定。Indie は年商上限＋リターゲット非対応のため商用案件では非推奨。

---

## 4. API 実運用メモ（公式 `operations` / `traps` 準拠）

- 画面キャプチャ（ウィンドウ撮影）は厳禁。確認画像は必ず `RenderToFile` ツール（`cascadeur_cli.py render`）で書き出し、非同期書込完了と PNG ヘッダを検証してから `read_file` 目視確認する。
- AutoPosing 操作時は `AutoPosingTool` の `Strategy` + `store_entity_data` を使い、`Locked` を `Position` より先に設定して解決する（アンロック部位はソルバーに再配置される）。
- 検証後にテストシーンを残さないよう `close --discard` でクリーンアップする。

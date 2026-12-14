---
name: vr-tour
description: krpano 1.24 / Pano2VR 8（MCP/CLI）による360°VRツアー・WebXR/3DGS・Skin制作とHTML5書き出し（/vr-tour）。
---

# 360°VRツアー・WebXR統合制作スキル (`/vr-tour` — krpano 1.24 / Pano2VR 8)

12大制作ジャンルの **`krpano`** と **`pano2vr`** の共通制作・WebGL実描画監査・単一正本納品を統合管理する（上流スティッチは [`ptgui`](../ptgui/SKILL.md)）。エンジン別の専用CLI・XML・Skin手順は該当1リファレンスのみをJIT読込する。

## 1. エンジン判定 ＆ 単一正本パス（12ジャンル維持）
| エンジン（`<genre>`） | JIT読込リファレンス | 作業・中間パス | 最終納品正本（[`INDEX.md`](../../../04_Delivery_Dept/outputs/INDEX.md)） |
| :--- | :--- | :--- | :--- |
| **`krpano`**（CLI / XML・JS・WebXR・3DGS） | [`references/krpano-124.md`](references/krpano-124.md) | `02_Creative_Dept/krpano/{drafts,final_outputs}/<案件>/` | `04_Delivery_Dept/outputs/krpano/<案件>/` |
| **`pano2vr`**（MCP `pano2vr` / `.ggsk` / CLI） | [`references/pano2vr-8.md`](references/pano2vr-8.md) | `02_Creative_Dept/pano2vr/{drafts,final_outputs}/<案件>/` | `04_Delivery_Dept/outputs/pano2vr/<案件>/` |

- 未指定時は用途（カスタムXML/3DGS/暗号化＝`krpano`、`.ggsk` スキン/パッケージ出力＝`pano2vr`）に基づき `ask_question` で確定する。

## 2. 共通実行・WebGL実描画監査ゲート【必須】
1. **UTF-8（BOMなし）徹底**: `tour.xml` / `.config` / `.p2vr` / `tour.html` 等はすべて UTF-8（BOMなし）で保存する。
2. **承認ゼロのヘッドレス WebGL 初期描画・DOM監査（第一選択）**:
   ```powershell
   msedge.exe --headless=new --disable-gpu-sandbox --enable-webgl --ignore-gpu-blocklist --virtual-time-budget=3500 --window-size=1440,900 --screenshot="<audit.png>" "<local_url_or_file>"
   ```
   - `read_file` で初期視野角・ホットスポット重なり・UI余白・文字化け・天頂/天底破綻を監査する（対話クリック遷移のみ親 `00_COO` の内蔵 `browser` を併用）。
   - `testserver` や Pano2VR プレビュー起動時は監査後に必ず停止し、残骸プロセス `0` 件を確認する。
3. **独立QA ＆ 納品**: `qa-verifier`（代表3枚以下）の `PASS` 後、該当 `04_Delivery_Dept/outputs/<genre>/<案件>/` へ格納し `INDEX.md` を更新する。

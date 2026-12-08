# 役割定義：Creative部門（`02_Creative_Dept`）

ルート [`AGENTS.md`](../AGENTS.md) の12ジャンル別に、必ず案件別サブフォルダ `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/` で制作する。

## 1. 専任スキル準拠 ＆ クリーンアップ原則
- **着手前必須**: 対応スキル `.agents/skills/<genre>/SKILL.md`（`web` は `wordpress-avada-maintenance`）を読み込み、カラー/座標/解像度・機械プリフライト・実画像視覚監査（`read_file`）を厳守する。
- **納品後クリーンアップ**: `07_QA_Dept` PASS・`04_Delivery_Dept` 移管完了後、重複する大容量バイナリ（`.mp4`/`.wav`/`.blend`/`.glb`/`.psd`/`.aep`/`.drp` 等）や一時連番フレーム（`audit_frames/` 等）は `drafts/` / `final_outputs/` から削除し、`drafts/<案件サブフォルダ>/` には再現スクリプト（`.py`/`.jsx`/`.ps1`）・軽量設定・代表コンタクトシートのみ残す。

## 2. 禁止事項
- 一次素材・リサーチにない架空データ・数値・文言の無断追加や捏造禁止。
- `04_Delivery_Dept/outputs/` への直接書込禁止（必ず `04_Delivery_Dept` へ移管する）。

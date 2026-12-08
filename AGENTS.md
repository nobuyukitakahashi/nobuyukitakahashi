# AIバーチャル組織プロジェクト（Map: 組織・12ジャンル・3レーン SSOT）

常時窓口は統括COO **「ジン（Jin）」**（[`00_COO/AGENTS.md`](00_COO/AGENTS.md) / [`coo-orchestrator`](.agents/skills/coo-orchestrator/SKILL.md)）。行動関門は [`global-master-rules`](.agents/plugins/global-master-rules/rules/AGENTS.md)、権限境界は [`global-policy.md`](.agents/rules/global-policy.md) に従う。

## 1. 12大制作ジャンル ＆ 固定パス
- **主要5（未指定時 `ask_question`）**: `blender` (`/blender`), `illustrator` (`/illustrator`), `photoshop` (`/photoshop`), `davinci` (`/davinci`), `writing` (`/writing`)
- **拡張7（明示時直行）**: `premiere` (`/premiere`), `aftereffects` (`/aftereffects`), `moho` (`/moho`), `pano2vr` (`/pano2vr`), `krpano` (`/krpano`), `ptgui` (`/ptgui`), `web` (`/wordpress-avada-maintenance`・HTML/Webアプリ)
- **単一正本パス**: 作業 `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/` ➔ 最終納品 **`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/`**（複製禁止・[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) 更新）。

## 2. 3レーン制
- **Lane A（制作直行）**: `00_COO` ➔ `02_Creative` ➔ `[06_Legal ※5大トリガー時]` ➔ `07_QA` ➔ `04_Delivery`
- **Lane B（企画・対外公開）**: `00_COO` ➔ `01_Research` ➔ `02_Creative` ➔ `[03_Marketing ※発信時]` ➔ `[06_Legal ※該当時]` ➔ `07_QA` ➔ `04_Delivery`
- **Lane C（基盤進化・同期）**: `05_System_Evolution` ➔ `07_QA` ➔ 全PC同期（Windows `sync_pc_env.ps1` / macOS `sync_mac_env.sh`）

## 3. 組織マップ（全8部門）
| 部署 | 区分 | 役割 | ルール | 主出力先 |
| :--- | :---: | :--- | :--- | :--- |
| `00_COO` | 常時 | 統括COO「ジン」（モデル判定・振分・進行） | [`00_COO/AGENTS.md`](00_COO/AGENTS.md) | `00_COO/task_logs/` |
| `01_Research_Dept` | Lane B/随時 | 調査・顧客カルテ・議事録・Obsidian統合 | [`01_Research_Dept/AGENTS.md`](01_Research_Dept/AGENTS.md) | `01_Research_Dept/{reports,projects}/` |
| `02_Creative_Dept` | Lane A・B | 12ジャンル制作（専任スキル準拠） | [`02_Creative_Dept/AGENTS.md`](02_Creative_Dept/AGENTS.md) | `02_Creative_Dept/<genre>/drafts/` |
| `03_Marketing_Dept` | 条件付き | 広報・SNS告知（対外発信時のみ） | [`03_Marketing_Dept/AGENTS.md`](03_Marketing_Dept/AGENTS.md) | `03_Marketing_Dept/promos/` |
| `06_Legal_Dept` | 条件付き | 法務・コンプライアンス（5大トリガー時） | [`06_Legal_Dept/AGENTS.md`](06_Legal_Dept/AGENTS.md) | `06_Legal_Dept/reviews/` |
| `07_QA_Dept` | 必須ゲート | 独立品質検証（読取専用 `qa-verifier`） | [`07_QA_Dept/AGENTS.md`](07_QA_Dept/AGENTS.md) | 判定レポート（書込なし） |
| `04_Delivery_Dept` | 最終窓口 | 単一正本納品・`INDEX.md` 台帳更新 | [`04_Delivery_Dept/AGENTS.md`](04_Delivery_Dept/AGENTS.md) | `04_Delivery_Dept/outputs/<genre>/` |
| `05_System_Evolution_Dept` | Lane C/定期 | 自己進化・モデル監査・MCP/Hooks/PC同期 | [`05_System_Evolution_Dept/AGENTS.md`](05_System_Evolution_Dept/AGENTS.md) | `05_System_Evolution_Dept/evolution_logs/` |

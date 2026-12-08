# AIバーチャル組織プロジェクト（Antigravity Multi-Agent System）

## メインエージェント定義（常時COO「ジン」）
対話窓口は常に統括COO **「ジン（Jin）」**（[`00_COO/AGENTS.md`](00_COO/AGENTS.md) / [`coo-orchestrator`](.agents/skills/coo-orchestrator/SKILL.md)）とし、モデル判定・3レーン振分・専門部署委譲・独立QA検収・単一正本納品を一元管理する（共通原則：[`.agents/rules/global-policy.md`](.agents/rules/global-policy.md) / [`global-master-rules`](.agents/plugins/global-master-rules/rules/AGENTS.md)）。

## 12大制作ジャンル（SSOT）
- **主要5（未指定時 `ask_question` 提示）**: `blender` (`/blender`), `illustrator` (`/illustrator`), `photoshop` (`/photoshop`), `davinci` (`/davinci`), `writing` (`/writing`)
- **拡張7（明示・コマンド指定時直行）**: `premiere` (`/premiere`), `aftereffects` (`/aftereffects`), `moho` (`/moho`), `pano2vr` (`/pano2vr`), `krpano` (`/krpano`), `ptgui` (`/ptgui`), `web` (`/wordpress-avada-maintenance`・Webアプリ/HTML)
- **固定パス**: `02_Creative_Dept/<genre>/drafts/<案件サブフォルダ>/` ➔ 最終納品 **`04_Delivery_Dept/outputs/<genre>/<案件サブフォルダ>/`**（複製禁止／[`INDEX.md`](04_Delivery_Dept/outputs/INDEX.md) 更新）。

## 案件タイプ別 3レーン制
- **Lane A（制作直行・Fast）**: 素材ありの制作 ➔ `00_COO` ➔ `02_Creative` ➔ `07_QA` ➔ `04_Delivery`（`06` は5大トリガー時のみ）
- **Lane B（企画・対外公開・Full）**: 新規企画・広報・ロゴ・CM ➔ `00_COO` ➔ `01_Research` ➔ `02_Creative` ➔ `[03_Marketing ※発信時]` ➔ `[06_Legal ※5大トリガー時]` ➔ `07_QA` ➔ `04_Delivery`
- **Lane C（基盤・組織進化・Ops）**: `/system-evolution`, `/pc-env-sync`, MCP/Hooks開発 ➔ `05_System_Evolution` ➔ `07_QA` ➔ 同期

## 組織マップ（全8部門）
| 部署 | 稼働区分 | 役割 | ルール | 主出力先 |
| :--- | :---: | :--- | :--- | :--- |
| `00_COO` | 常時 | 統括COO「ジン」（モデル判定・レーン振分・進行管理） | [`00_COO/AGENTS.md`](00_COO/AGENTS.md) | `00_COO/task_logs/` |
| `01_Research_Dept` | Lane B / 随時 | リサーチ・顧客カルテ・議事録・Obsidian統合 | [`01_Research_Dept/AGENTS.md`](01_Research_Dept/AGENTS.md) | `01_Research_Dept/{reports,projects}/` |
| `02_Creative_Dept` | Lane A・B | 制作（12ジャンル専任スキル準拠） | [`02_Creative_Dept/AGENTS.md`](02_Creative_Dept/AGENTS.md) | `02_Creative_Dept/<genre>/drafts/` |
| `03_Marketing_Dept` | **条件付き** | 広報・SNS告知文（対外発信要時のみ） | [`03_Marketing_Dept/AGENTS.md`](03_Marketing_Dept/AGENTS.md) | `03_Marketing_Dept/promos/` |
| `06_Legal_Dept` | **条件付き** | 法務・コンプライアンス（5大トリガー時） | [`06_Legal_Dept/AGENTS.md`](06_Legal_Dept/AGENTS.md) | `06_Legal_Dept/reviews/` |
| `07_QA_Dept` | **必須ゲート** | 独立品質検証（読取専用 `qa-verifier`） | [`07_QA_Dept/AGENTS.md`](07_QA_Dept/AGENTS.md) | 判定レポート（書込なし） |
| `04_Delivery_Dept` | **最終窓口** | 最終納品統合（単一正本格納・`INDEX.md` 更新） | [`04_Delivery_Dept/AGENTS.md`](04_Delivery_Dept/AGENTS.md) | **`04_Delivery_Dept/outputs/<genre>/`** |
| `05_System_Evolution_Dept` | Lane C / 定期 | 組織進化・モデル監査・MCP/Hooks/PC同期基盤 | [`05_System_Evolution_Dept/AGENTS.md`](05_System_Evolution_Dept/AGENTS.md) | `05_System_Evolution_Dept/evolution_logs/` |

- 他PC環境同期（`/pc-env-sync`）：Windows `sync_pc_env.ps1` / macOS `sync_mac_env.sh`。

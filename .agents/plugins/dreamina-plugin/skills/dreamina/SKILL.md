---
name: dreamina
description: Dreamina公式Remote MCP・dreamina-canvas CLI・browser協調＋ModelArk APIによる動画/画像/音声/3D生成とNLE連携。
---

# 🎬 Dreamina × AGY 完全制御スイート (`/dreamina`)

ByteDance **Dreamina (`dreamina.capcut.com`)** の動画（**Seedance**）・画像（**Seedream**）・音声/TTS・3Dモデル・Director Stage・Canvas グラフを、① **公式 Remote MCP (`https://www.dreamina.com/mcp`)**、② **公式ネイティブ CLI (`dreamina-canvas`)**、③ **AGY `browser` 協調 / BytePlus ModelArk API**、④ **FFmpeg NLE規格化（CFR/ProRes/48kHz）・視覚QA・FCPXML/EDL連携**で統合制御するスキル。

## 1. オンデマンド隔離 ＆ 単一正本パス
- **普段 0 トークン隔離**: `dreamina-plugin`（既定 `disabled`）にスキルと `mcp_config.json` を同梱。MCP 利用時のみ `agy plugin enable dreamina-plugin`、完了後は `disable`（次回 `/pc-env-sync` で自動OFF）。
- **補助 CLI**: `python "$HOME/.gemini/config/plugins/dreamina-plugin/skills/dreamina/scripts/dreamina_studio.py" <subcmd>`（Win/Mac共通）。コマンド例は [`references/seedance-prompt-and-api-guide.md`](references/seedance-prompt-and-api-guide.md) §4。
- **公式 CLI (`dreamina-canvas`)**: `~/.local/bin/dreamina-canvas`（未導入時は `dreamina_studio.py cli-install` で導入）。公式詳細リファレンスは `~/.agents/skills` を汚染しない隔離先（Win: `%LOCALAPPDATA%\dreamina-canvas\skills\dreamina-canvas-cli\SKILL.md` / Mac: `~/.local/share/dreamina-canvas/skills/dreamina-canvas-cli/SKILL.md`）を必要時のみ JIT 参照する。
- **正本パス**: 作業 `02_Creative_Dept/<genre>/drafts/<案件>/`（既定 `davinci` / `premiere` / `aftereffects`）➔ QA合格後 `04_Delivery_Dept/outputs/<genre>/<案件>/` へ単一納品・[`INDEX.md`](../../../../../04_Delivery_Dept/outputs/INDEX.md) 更新。

## 2. エンジン優先順位 ＆ 安全ゲート（厳守）
1. **Engine 1（最優先：公式 Remote MCP `dreamina`）**: `dreamina-plugin` 有効時に `https://www.dreamina.com/mcp`（OAuth 2.1 + PKCE）へ直結。まず `doctor` で認証状態を確認し、Canvas 作成・モデル/音声のライブ取得・ノード作成/実行・結果ダウンロードを MCP ツールで完結させる。
2. **Engine 2（公式ネイティブ CLI `dreamina-canvas`）**: プラグイン OFF 時の JIT 実行やバッチ制御・Director Stage・3Dモデル生成・冪等 `operation wait` に使用（常に `--format json` 指定）。未認証時は `dreamina-canvas auth login` ➔ 返却された `data.challenge.deviceCode` で `dreamina-canvas auth wait --device-code '<deviceCode>' --timeout 5m --format json` を実行する（`auth status` ポーリング代替は禁止）。
3. **Engine 3 / 4（フォールバック：`browser` 協調 / ModelArk REST API）**: MCP・CLI 未対応の Web 限定 UI 機能は `prep` ➔ `browser` 協調、`ARK_API_KEY` 設定時の大量 API バッチは `api-run`（事前 `--dry-run` 対応）を使用。**非公式 Cookie 抜き取りラッパー・サードパーティ製 Dreamina MCP は全面禁止**。
4. **クレジット上限承認（HITL）＆ 2段階生成保護**: 生成実行前に必ず公式見積り（クレジット消費上限）を確認し、高額・複数本・Stage 2（HD Upscale / Interpolate）実行時はユーザー承認を取得する。ログイン/CAPTCHA 検知時は即停止して人間操作を依頼する。

## 3. リファレンス ＆ QA 必須手順
- プリセット定義：[`references/presets.json`](references/presets.json)
- 公式 MCP・`dreamina-canvas` CLI・プロンプト6要素構文・ModelArk API ガイド：[`references/seedance-prompt-and-api-guide.md`](references/seedance-prompt-and-api-guide.md)
- **QA必須**: 取得・マスタリング後は必ず `audit`（または `ingest --master --audit`）で **`dreamina_audit_board.png`**（`<= 1.5 MiB`）を生成し、`read_file` で破綻・文字崩れ・黒フレーム有無を視覚確認した上で読取専用 `qa-verifier` の `PASS` を取得すること。

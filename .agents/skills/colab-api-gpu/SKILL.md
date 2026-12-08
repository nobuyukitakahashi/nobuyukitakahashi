---
name: colab-api-gpu
description: Google Colab API（colab_api.py/CLI）によるGPU実行・残高確認・自動解放。
---

# Google Colab GPU 実行（`colab_api.py`）ルール (`/colab-api-gpu`)

HTTPS + SSE / Runtime Proxy 経由で GPU 実行する [`colab_api.py`](../../scripts/colab_api.py)（`~/.local/bin/colab_api.py`）と公式 `colab` CLI の運用規約。認証参照順・`--in`/`--out` 転送書式・PyTorch / T4 GPU（`bf16` 非対応等）の詳細注意点は [`references/colab-runtime-notes.md`](references/colab-runtime-notes.md) を参照。

## 1. 安全・コスト保護の厳守事項
1. **秘密情報の非出力・非送信**: `keyring_pass.cfg` / `token_cache.json` / `.env` / `token.json` / `client_secret*.json` / `.clasprc.json` 等の中身を出力せず、Colab 側へも一切送信しない。
2. **確認操作でランタイムを起動しない**:
   - 状態確認：`python ~/.local/bin/colab_api.py status` ／ GPU種別：`specs` ／ 残ユニット詳細：`colab usage`
   - ランタイム確保（`run` / `exec`）はユーザーの明示依頼時のみ実行する。
3. **完了後のランタイム確実解放**:
   - `run` / `exec` は完了時に自動削除される。`--keep` 使用時は作業完了後に必ず `colab_api.py release` ➔ `colab_api.py status` で稼働数 `0` を確認する（自前台帳 `ledger.json` 記録分のみ安全削除）。
4. **URL 提示書式**: 承認 URL や GCP Console URL は Markdown リンク化せず ` ```text ` コードブロック1行で提示する。

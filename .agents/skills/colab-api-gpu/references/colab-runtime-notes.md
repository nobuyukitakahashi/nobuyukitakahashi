# Google Colab API（`colab_api.py`）詳細運用・PyTorch / GPU 注意事項

## 1. 認証参照順 ＆ クォータプロジェクト設定
- **認証参照元（すべて読み取り専用）**:
  1. Linux: `~/.local/share/python_keyring/keyring_pass.cfg`
  2. Remote Agents Upload Files: `/home/antigravity/upload/colab-keyring.cfg`（未導入時は `bash .agents/scripts/bootstrap_remote_3kit.sh`）
  3. Windows / macOS: OS キーリング（`google-colab-cli` の `colab usage` ログイン情報）
  - トークン更新キャッシュのみ `~/.config/colab-api/token_cache.json`（`0600`）へ保存。
- **クォータプロジェクト設定（`x-goog-user-project`）**:
  - `python ~/.local/bin/colab_api.py config --project <GCPプロジェクトID>`（既定候補：`gemini-notebook-mcp-515611`、または環境変数 `COLAB_QUOTA_PROJECT`）。
  - `HTTP 403`（API未有効）時は以下を ` ```text ` コードブロック1行で案内する（Markdownリンク化しない）：
    ```text
    https://console.cloud.google.com/apis/library/colaboratory.googleapis.com?project=<ID>
    ```

## 2. ファイル転送（`--in` / `--out`）書式とランタイム台帳
- ジョブ作業ディレクトリは Colab 側の `/content/job`。
- **入力指定**: `--in 手元のパス::content/job/ファイル名`（Colab側パスの先頭 `/` は付けない）
- **出力回収**: `--out content/job/出力ファイル::手元のパス`（スクリプト内では `/content/job/` へ書き出す）
- **台帳保護**: `colab_api.py release` は自前台帳（`~/.config/colab-api/ledger.json`）記録分のみを削除し、他ランタイム・ノートには触れない。

## 3. GitHub モデル・PyTorch / T4 GPU 実行時の鉄則
1. **既存 PyTorch / CUDA 保護**: Colab 標準の `torch` / CUDA は再インストールしない。`pyproject.toml` / `requirements.txt` の `git+` 依存を先に入れる。
2. **ダウングレード防止**: `pip install --upgrade-strategy only-if-needed` を使用する。
3. **事前 import 検証**: `--no-deps` 使用時は本番推論の前に主要モジュールを import チェックする。
4. **T4 GPU の `bf16` 非対応**: T4 割り当て時は推論 CLI を `--help` で確認し、`fp16`（非対応なら `fp32`）を明示指定する。

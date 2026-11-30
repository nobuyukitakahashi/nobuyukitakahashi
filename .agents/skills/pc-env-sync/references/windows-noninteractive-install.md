# Windows 非対話シェル（Antigravity `run_command`）でのツール導入定石

## 1. UAC 待ちハングの回避
- `winget install` の標準インストーラー（Inno Setup / MSI 等）でシステム領域昇格を要求するパッケージ（例：`Git.Git` 標準 `.exe`）は、非対話バックグラウンドセッションでは UAC プロンプトが表示されず無応答ハングまたは終了コード `1` になる。
- **定石**:
  1. まず `winget install --scope user` または公式の **Portable / Zip / `.7z.exe` 自己解凍アーカイブ**（例：`PortableGit-<ver>-64-bit.7z.exe -o"$env:LOCALAPPDATA\Programs\Git" -y`）を優先する。
  2. 展開先（`%LOCALAPPDATA%\Programs\<Tool>\cmd` / `bin` 等）を User スコープ `PATH` の先頭へ追加し、旧軽量版（`MinGit` 等）より優先させる。
  3. Claude Code 併用端末で Git Bash パス明示が必要な場合は、User 環境変数 `CLAUDE_CODE_GIT_BASH_PATH` に `<GitDir>\bin\bash.exe` を設定する。

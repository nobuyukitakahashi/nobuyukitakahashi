#!/usr/bin/env python3
"""
generate_minutes.py - 逐語テキスト＋辞書から Phase 2 議事録生成プロンプトを組み立てる補助CLI
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def generate_meeting_minutes_prompt(
    transcript_text: str,
    title: str = "",
    attendees: str = "",
    glossary_text: str = "",
) -> str:
    prompt = f"""以下の逐語記録テキストおよび固有名詞辞書のみを根拠として、
「基本情報・話者プロファイル表」「第1部：詳細構造化要約」「第2部：発言者別 逐語議事記録」
からなる完全版議事録を日本語のMarkdown形式で作成してください。

# 厳守ルール
1. 逐語記録に存在しない発言・数値・決定事項・実名を創作しないこと。
2. 確信度が中・低の話者や「話者不明」の発言を、第1部（要約）で勝手に実名断定しないこと。
3. 出席者リストに名前があっても逐語記録に発話が確認できない人物は「未発言・または音声未特定」として区別すること。
4. `[聴取不能]` や `[要確認]` の箇所は推測で埋めず、そのまま要確認事項として引き継ぐこと。
5. 第2部（逐語議事記録）はトピック見出し（`### 3-x.`）＋話者ヘッダー独立行（`**【MM:SS】話者名**`）＋空行区切りの意味段落分け（発言の言葉自体は一切削らず・言い換えない）で読みやすく組むこと。
6. 出力全体をコードブロック（```）で囲まず、直接 `#` 見出しから開始すること。

# 前提情報
- 会議名/テーマ: {title if title else "未指定（内容から簡潔に仮題を設定し ※要確認 を付記）"}
- 参加者リスト（参考候補・無発言者を含む可能性あり）: {attendees if attendees else "未指定"}

# 固有名詞・専門用語辞書
{glossary_text.strip() if glossary_text.strip() else "（指定なし）"}

# 逐語記録テキスト（Phase 1 出力）
{transcript_text.strip()}
"""
    return prompt.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Audio Meeting Minutes Prompt Builder (Phase 2 Helper)")
    parser.add_argument("transcript_path", help="Phase 1 逐語テキストファイルのパス")
    parser.add_argument("--title", default="", help="会議名/テーマ")
    parser.add_argument("--attendees", default="", help="参加者リスト（任意）")
    parser.add_argument("--glossary", default="", help="固有名詞辞書Markdownのパス（任意）")
    parser.add_argument("--output", default="", help="組み立てたプロンプトの保存先（未指定時は標準出力）")
    args = parser.parse_args()

    transcript_file = Path(args.transcript_path)
    if not transcript_file.exists():
        print(f"[ERROR] File not found: {transcript_file}", file=sys.stderr)
        sys.exit(1)

    transcript_text = transcript_file.read_text(encoding="utf-8")
    glossary_text = ""
    if args.glossary:
        gpath = Path(args.glossary)
        if not gpath.exists():
            print(f"[ERROR] Glossary file not found: {gpath}", file=sys.stderr)
            sys.exit(1)
        glossary_text = gpath.read_text(encoding="utf-8")

    prompt = generate_meeting_minutes_prompt(
        transcript_text=transcript_text,
        title=args.title,
        attendees=args.attendees,
        glossary_text=glossary_text,
    )

    if args.output:
        Path(args.output).write_text(prompt + "\n", encoding="utf-8", newline="\n")
        print(f"[OK] Prompt saved to: {args.output}")
    else:
        print(prompt)


if __name__ == "__main__":
    main()

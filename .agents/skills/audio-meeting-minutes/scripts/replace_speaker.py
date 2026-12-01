#!/usr/bin/env python3
"""
replace_speaker.py - 議事録・文字起こしファイル内の話者ラベルを安全に一括置換するツール

例:
  python replace_speaker.py transcripts/2026-12-01_test_transcript.md outputs/2026-12-01_test.md \
    --map "話者A（男性・進行役／山田課長？）=山田課長" \
    --map "話者B（女性・声高め）=佐藤係長"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_mappings(map_args: list[str], map_file: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    if map_file:
        data = json.loads(Path(map_file).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("--map-file は {\"旧ラベル\": \"新ラベル\"} 形式のJSONオブジェクトにしてください。")
        for k, v in data.items():
            old_label = str(k).strip()
            new_label = str(v).strip()
            if not old_label or not new_label:
                raise ValueError(f"--map-file に空のキーまたは値が含まれています: {k!r}: {v!r}")
            pairs.append((old_label, new_label))

    for item in map_args:
        if "=" not in item:
            raise ValueError(f"--map の書式が不正です（旧=新 の形式で指定）: {item}")
        old_label, new_label = item.split("=", 1)
        old_label = old_label.strip()
        new_label = new_label.strip()
        if not old_label or not new_label:
            raise ValueError(f"--map の旧ラベルまたは新ラベルが空です: {item}")
        pairs.append((old_label, new_label))

    if not pairs:
        raise ValueError("置換ルールが指定されていません。--map または --map-file を指定してください。")

    # 長い文字列から先に置換することで部分一致による誤置換を防止
    pairs.sort(key=lambda x: len(x[0]), reverse=True)
    return pairs


def apply_replacements(text: str, pairs: list[tuple[str, str]]) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    updated = text
    for old_label, new_label in pairs:
        c = updated.count(old_label)
        counts[f"{old_label} -> {new_label}"] = c
        if c > 0:
            updated = updated.replace(old_label, new_label)
    return updated, counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="議事録・逐語記録内の話者ラベルを安全に一括置換します（UTF-8 BOMなし）"
    )
    parser.add_argument("files", nargs="+", help="置換対象のMarkdown/テキストファイル（複数指定可）")
    parser.add_argument(
        "--map",
        dest="mappings",
        action="append",
        default=[],
        help="置換ルール（旧ラベル=新ラベル）。複数回指定可能",
    )
    parser.add_argument(
        "--map-file",
        default="",
        help="置換ルールを記述したJSONファイルパス（{\"旧\": \"新\"}）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="ファイルを書き換えずに置換件数のみ確認する",
    )
    args = parser.parse_args()

    try:
        pairs = parse_mappings(args.mappings, args.map_file)
    except ValueError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    total_changes = 0
    for f in args.files:
        path = Path(f)
        if not path.exists():
            print(f"[ERROR] ファイルが見つかりません: {path}", file=sys.stderr)
            sys.exit(1)

        original = path.read_text(encoding="utf-8")
        updated, counts = apply_replacements(original, pairs)
        file_changes = sum(counts.values())
        total_changes += file_changes

        mode_tag = "[DRY-RUN]" if args.dry_run else "[UPDATED]"
        print(f"{mode_tag} {path} (計 {file_changes} 箇所)")
        for rule, cnt in counts.items():
            print(f"  - {rule}: {cnt} 箇所")

        if not args.dry_run and file_changes > 0:
            path.write_text(updated, encoding="utf-8", newline="\n")

    if total_changes == 0:
        print("[WARN] 置換対象に一致する箇所がありませんでした。ラベル表記を確認してください。")
    elif not args.dry_run:
        print(
            "\n[NEXT CHECK] 話者ラベル一括置換後、以下3点の付帯箇所も必ず整合更新してください:\n"
            "  1. 話者プロファイル表のレベル (Lv.2/3 -> Lv.1) と確信度 (高（ユーザー確定）)\n"
            "  2. 「出席者リスト上の未発言・音声未特定の参加者」欄の整合\n"
            "  3. 第1部「要確認箇所」欄から確定済み話者の未確定注記を削除"
        )


if __name__ == "__main__":
    main()

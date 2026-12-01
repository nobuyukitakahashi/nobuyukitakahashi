#!/usr/bin/env python3
"""
export_gdoc.py - Markdown議事録を日本語公的/ビジネス文書向けに最適化された
美しいGoogleドキュメント（ページ付きA4レイアウト）へ自動変換・出力するCLI。

特徴:
- タイトル文字サイズ過大を防止（タイトル 14pt / H2 11.5pt / H3 10.5pt / H4 9.5pt / 本文 9.5pt / 表 8.5pt）
- 第1部と第2部の間に自動改ページ（--pageless=false）
- 第2部（逐語議事記録）は「話者ヘッダー帯（淡グレー）＋左インデント12pt揃え本文＋行間120%」で高い可読性を実現
- 場内応答注記（〇〇：〜）を控えめグレー、[聴取不能]/[要確認]を赤ハイライト自動装飾
- 表ヘッダー淡青＋ゼブラ行＋罫線＋日本語表示幅ベース列幅配分（最小幅保護つき）で印刷・PDF配布に最適化
- 長尺議事録でも安定動作するよう batch 操作を安全チャンク分割実行

使い方:
  python export_gdoc.py outputs/2026-11-30_meeting.md
  python export_gdoc.py outputs/2026-11-30_meeting.md --title "〇〇会議 議事録"
  python export_gdoc.py outputs/2026-11-30_meeting.md --update <DOC_ID>
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# 日本語・A4印刷向けタイポグラフィ & カラーパレット（Executive Slate Navy）
FONT_FAMILY = "Noto Sans JP"
COLOR_PRIMARY = "#1B365D"      # 濃紺（タイトル・H2・話者名）
COLOR_SECONDARY = "#2B5B84"    # 落ち着いたブルー（H3）
COLOR_TERTIARY = "#334155"     # ダークスレート（H4）
COLOR_BODY = "#202124"         # 本文ダークグレー
COLOR_MUTED = "#5F6368"        # メタ情報・時刻・場内応答・フッター
COLOR_ALERT_TEXT = "#C5221F"   # 要確認・聴取不能（文字）
COLOR_ALERT_BG = "#FCE8E6"     # 要確認・聴取不能（背景）

BG_H2 = "#EEF3F8"              # 大見出し帯
BG_META = "#F8FAFC"            # 基本情報カード
BG_SUMMARY = "#F0F5FA"         # エグゼクティブサマリー帯
BG_QUOTE = "#F4F6F8"           # 引用・注記コールアウト
BG_SPEAKER = "#F1F3F4"         # 話者ヘッダー帯
BG_TABLE_HEADER = "#E8EEF5"    # 表ヘッダー（淡青・白黒印刷でも潰れない）
BG_TABLE_STRIPE = "#F8FAFC"    # 表の偶数行ゼブラ
BORDER_TABLE = "#CBD5E1"       # 表の罫線

# 文字サイズ（pt）— 日本語の長い会議名でも1〜2行に品良く収まるバランス
SIZE_LABEL = 8.0
SIZE_TITLE = 14.0
SIZE_H2 = 11.5
SIZE_H3 = 10.5
SIZE_H4 = 9.5
SIZE_BODY = 9.5
SIZE_TABLE = 8.5
SIZE_NOTE = 8.5
SIZE_FOOTER = 8.0

# 正規表現パターン
RE_SPEAKER_NEW = re.compile(r"^\*\*【(\d{1,2}:\d{2}(?::\d{2})?)】(.+?)\*\*\s*$")
RE_SPEAKER_LEGACY = re.compile(r"^-\s*`\[(\d{1,2}:\d{2}(?::\d{2})?)\]`\s*\*\*(.+?)\*\*:\s*(.+)$")
RE_TABLE_SEP = re.compile(r"^\|\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?$")
RE_ORDERED = re.compile(r"^(\d+)\.\s+(.+)$")
RE_CHECKBOX = re.compile(r"^(\s*)[-*]\s+\[([ xX])\]\s+(.+)$")
RE_BULLET = re.compile(r"^(\s*)[-*]\s+(.+)$")

# インライン装飾パーサー（太字・インラインコード・要確認/聴取不能・場内応答）
RE_INLINE_TOKEN = re.compile(
    r"(`[^`]+`)"                                      # 1: インラインコード
    r"|(\*\*[^*]+\*\*)"                               # 2: 太字
    r"|(\[(?:聴取不能|要確認)[^\]]*\])"               # 3: [聴取不能:...] / [要確認:...]
    r"|(※要確認)"                                     # 4: ※要確認
    r"|(\[[^\]]+\]\([^)]+\))"                         # 5: Markdownリンク
)
RE_ASIDE = re.compile(r"(（[^（）]{1,40}：[^（）]{1,60}）)")


def make_run(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    font_size: float = SIZE_BODY,
    text_color: str = COLOR_BODY,
    background_color: str | None = None,
    url: str | None = None,
) -> dict[str, Any]:
    run: dict[str, Any] = {
        "text": text,
        "font_family": FONT_FAMILY,
        "font_size": font_size,
        "bold": bold,
        "italic": italic,
        "text_color": text_color,
    }
    if background_color:
        run["background_color"] = background_color
    if url:
        run["url"] = url
    return run


def parse_inline_runs(
    text: str,
    *,
    base_size: float = SIZE_BODY,
    base_color: str = COLOR_BODY,
    base_bold: bool = False,
    style_asides: bool = False,
) -> list[dict[str, Any]]:
    """Markdownのインライン装飾と要確認・場内応答をrich-text runsに変換する。"""
    runs: list[dict[str, Any]] = []
    pos = 0

    def emit_plain(chunk: str) -> None:
        if not chunk:
            return
        if not style_asides:
            runs.append(make_run(chunk, bold=base_bold, font_size=base_size, text_color=base_color))
            return
        sub_pos = 0
        for m_aside in RE_ASIDE.finditer(chunk):
            if m_aside.start() > sub_pos:
                runs.append(
                    make_run(
                        chunk[sub_pos : m_aside.start()],
                        bold=base_bold,
                        font_size=base_size,
                        text_color=base_color,
                    )
                )
            runs.append(
                make_run(
                    m_aside.group(1),
                    bold=False,
                    font_size=max(base_size - 0.5, 8.0),
                    text_color=COLOR_MUTED,
                )
            )
            sub_pos = m_aside.end()
        if sub_pos < len(chunk):
            runs.append(
                make_run(
                    chunk[sub_pos:],
                    bold=base_bold,
                    font_size=base_size,
                    text_color=base_color,
                )
            )

    for m in RE_INLINE_TOKEN.finditer(text):
        if m.start() > pos:
            emit_plain(text[pos : m.start()])

        if m.group(1):  # `code`
            inner = m.group(1)[1:-1]
            if inner.startswith("[聴取不能") or inner.startswith("[要確認"):
                runs.append(
                    make_run(
                        inner,
                        bold=True,
                        font_size=base_size,
                        text_color=COLOR_ALERT_TEXT,
                        background_color=COLOR_ALERT_BG,
                    )
                )
            else:
                runs.append(
                    make_run(
                        inner,
                        bold=False,
                        font_size=max(base_size - 0.5, 8.0),
                        text_color=COLOR_SECONDARY,
                        background_color="#F1F5F9",
                    )
                )
        elif m.group(2):  # **bold**（内側の `code` や要確認も再帰的に処理）
            inner = m.group(2)[2:-2]
            if ("`" in inner) or ("※要確認" in inner) or ("[聴取不能" in inner) or ("[要確認" in inner):
                runs.extend(
                    parse_inline_runs(
                        inner,
                        base_size=base_size,
                        base_color=base_color,
                        base_bold=True,
                        style_asides=style_asides,
                    )
                )
            else:
                runs.append(make_run(inner, bold=True, font_size=base_size, text_color=base_color))
        elif m.group(3):  # [聴取不能:...] / [要確認:...]
            runs.append(
                make_run(
                    m.group(3),
                    bold=True,
                    font_size=base_size,
                    text_color=COLOR_ALERT_TEXT,
                    background_color=COLOR_ALERT_BG,
                )
            )
        elif m.group(4):  # ※要確認
            runs.append(
                make_run(
                    m.group(4),
                    bold=True,
                    font_size=base_size,
                    text_color=COLOR_ALERT_TEXT,
                    background_color=COLOR_ALERT_BG,
                )
            )
        elif m.group(5):  # [label](url)
            lm = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", m.group(5))
            if lm:
                runs.append(
                    make_run(
                        lm.group(1),
                        bold=base_bold,
                        font_size=base_size,
                        text_color="#1A73E8",
                        url=lm.group(2),
                    )
                )
        pos = m.end()

    if pos < len(text):
        emit_plain(text[pos:])

    if not runs:
        runs.append(make_run(text or " ", bold=base_bold, font_size=base_size, text_color=base_color))
    return runs


def strip_md_inline(text: str) -> str:
    """表セル用にMarkdownインライン記号をプレーン整形する。"""
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.strip()


def split_table_row(line: str) -> list[str]:
    trimmed = line.strip()
    if trimmed.startswith("|"):
        trimmed = trimmed[1:]
    if trimmed.endswith("|"):
        trimmed = trimmed[:-1]
    return [cell.strip() for cell in trimmed.split("|")]


def visual_width(text: str) -> float:
    """日本語全角文字を約1.8幅、ASCIIを1.0幅として表示幅を見積もる。"""
    w = 0.0
    for ch in text:
        w += 1.8 if ord(ch) > 127 else 1.0
    return w


def compute_col_widths(table_data: list[list[str]], total_pt: float = 468.0) -> list[float]:
    """日本語テキストの実表示幅に基づきA4幅（468pt）内で最適な列幅を算出する（最小幅保護つき）。"""
    num_cols = len(table_data[0])
    min_widths: list[float] = []
    weights: list[float] = []

    for c in range(num_cols):
        header_txt = table_data[0][c]
        header_w = visual_width(header_txt)
        body_txts = [row[c] for row in table_data[1:]] if len(table_data) > 1 else [header_txt]
        body_ws = [visual_width(t) for t in body_txts]
        avg_w = sum(body_ws) / max(len(body_ws), 1)
        max_w = max(body_ws) if body_ws else header_w

        # 8.5ptフォント＋左右セルパディング(約12pt)を考慮し、短い列（ID・レベル・時刻・確信度等）が
        # 1文字折り返しにならない最小幅を保護する
        if num_cols >= 6:
            # 1語（5〜6幅程度、例: 00:00 / レベル / 確信度 / Lv.1）が1行で収まる幅を保護
            col_min = max(38.0, min(52.0, min(header_w, 6.2) * 5.2 + 14.0))
            if max_w >= 8.0 and avg_w <= 6.0:
                # 普段は短いが一部やや長いセル（例: 高（ユーザー確定））がある列は少し広めに保護
                col_min = max(col_min, 50.0)
            if any(re.match(r"^\d{1,2}:\d{2}(?::\d{2})?$", t.strip()) for t in body_txts):
                # タイムスタンプ列（00:00）が絶対に改行されない幅を保護
                col_min = max(col_min, 44.0)
        else:
            col_min = max(48.0, min(68.0, min(header_w, 8.0) * 5.0 + 14.0))

        min_widths.append(col_min)

        effective = max(header_w * 0.85, (avg_w * 0.65 + max_w * 0.35))
        # 最小幅を超える分を配分重みにする
        excess = max(0.0, effective - (col_min / 6.5))
        weights.append(excess ** 0.78 if excess > 0 else 0.05)

    # 最小幅の合計が total_pt を超える場合のみ全体縮小、通常は最小幅を厳守して余剰幅のみ配分
    min_sum = sum(min_widths)
    if min_sum >= total_pt:
        scale = total_pt / min_sum
        return [round(w * scale, 1) for w in min_widths]

    rem = total_pt - min_sum
    w_sum = sum(weights) or 1.0
    widths = [min_widths[c] + rem * (weights[c] / w_sum) for c in range(num_cols)]
    return [round(w, 1) for w in widths]


def build_table_op(table_lines: list[str]) -> dict[str, Any]:
    rows_raw = [split_table_row(ln) for ln in table_lines if not RE_TABLE_SEP.match(ln.strip())]
    if not rows_raw:
        return {}
    num_cols = max(len(r) for r in rows_raw)
    table_data: list[list[str]] = []
    cell_colors: list[list[str]] = []
    cell_bold: list[list[bool]] = []
    cell_text_colors: list[list[str]] = []

    for r_idx, row in enumerate(rows_raw):
        padded = row + [""] * (num_cols - len(row))
        clean_row = [strip_md_inline(c) for c in padded]
        table_data.append(clean_row)

        if r_idx == 0:
            cell_colors.append([""] * num_cols)
            cell_bold.append([True] * num_cols)
            cell_text_colors.append([COLOR_PRIMARY] * num_cols)
        else:
            bg = BG_TABLE_STRIPE if r_idx % 2 == 0 else ""
            row_bgs = []
            row_bolds = []
            row_colors = []
            for c_idx, raw_cell in enumerate(padded):
                is_first_bold = c_idx == 0 and raw_cell.strip().startswith("**")
                has_alert = ("※要確認" in raw_cell) or ("[聴取不能" in raw_cell) or ("[要確認" in raw_cell)
                row_bgs.append(COLOR_ALERT_BG if has_alert else bg)
                row_bolds.append(is_first_bold or has_alert)
                row_colors.append(COLOR_ALERT_TEXT if has_alert else (COLOR_PRIMARY if is_first_bold else COLOR_BODY))
            cell_colors.append(row_bgs)
            cell_bold.append(row_bolds)
            cell_text_colors.append(row_colors)

    return {
        "op": "insert-table",
        "table_data": table_data,
        "table_col_widths": compute_col_widths(table_data, total_pt=468.0),
        "table_header_bg_color": BG_TABLE_HEADER,
        "table_header_text_color": COLOR_PRIMARY,
        "table_header_bold": True,
        "table_font_family": FONT_FAMILY,
        "table_font_size": SIZE_TABLE,
        "table_cell_colors": cell_colors,
        "table_cell_bold": cell_bold,
        "table_cell_text_colors": cell_text_colors,
        "table_border_color": BORDER_TABLE,
        "table_border_width": 0.5,
    }


def extract_title(md_text: str, fallback: str) -> str:
    for line in md_text.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
    return fallback


def markdown_to_batch_ops(md_text: str, source_name: str = "") -> list[dict[str, Any]]:
    """議事録MarkdownをGoogle Docs batch操作リストへ変換する。"""
    lines = md_text.splitlines()
    ops: list[dict[str, Any]] = []

    in_basic_info = False
    in_summary = False
    in_transcript = False
    in_speaker_block = False
    first_h1_seen = False

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        # 空行スキップ
        if not stripped:
            i += 1
            continue

        # 水平線
        if stripped in ("---", "***", "___"):
            # セクション区切りの水平線は最小限に（見出し帯・改ページで区切る）
            i += 1
            continue

        # H1: 文書タイトル（控えめな14pt＋上部に小さなカテゴリラベル）
        if stripped.startswith("# ") and not first_h1_seen:
            first_h1_seen = True
            title_text = stripped[2:].strip()
            ops.append(
                {
                    "op": "append",
                    "text": "MEETING MINUTES  |  議事録",
                    "font_family": FONT_FAMILY,
                    "font_size": SIZE_LABEL,
                    "bold": True,
                    "text_color": COLOR_MUTED,
                    "space_above": 0,
                    "space_below": 2,
                    "line_spacing": 110,
                }
            )
            ops.append(
                {
                    "op": "heading",
                    "text": title_text,
                    "level": "1",
                    "font_family": FONT_FAMILY,
                    "font_size": SIZE_TITLE,
                    "bold": True,
                    "text_color": COLOR_PRIMARY,
                    "space_above": 0,
                    "space_below": 6,
                    "line_spacing": 120,
                }
            )
            ops.append({"op": "horizontal-rule"})
            i += 1
            continue

        # H2: 大セクション見出し
        if stripped.startswith("## "):
            heading_text = stripped[3:].strip()
            in_basic_info = "基本情報" in heading_text
            in_summary = False
            in_speaker_block = False

            # 第2部（逐語記録）の直前で自動改ページ（A4印刷対応）
            if ("第2部" in heading_text) or ("逐語" in heading_text):
                in_transcript = True
                ops.append({"op": "page-break"})
            else:
                in_transcript = False

            ops.append(
                {
                    "op": "heading",
                    "text": f" {heading_text}",
                    "level": "2",
                    "font_family": FONT_FAMILY,
                    "font_size": SIZE_H2,
                    "bold": True,
                    "text_color": COLOR_PRIMARY,
                    "paragraph_bg_color": BG_H2,
                    "space_above": 12 if not in_transcript else 4,
                    "space_below": 6,
                    "line_spacing": 120,
                }
            )
            i += 1
            continue

        # H3: 中見出し（2-1. / 議題一覧 / 第2部トピック見出し等）
        if stripped.startswith("### "):
            heading_text = stripped[4:].strip()
            in_basic_info = False
            in_summary = "エグゼクティブサマリー" in heading_text
            in_speaker_block = False
            ops.append(
                {
                    "op": "heading",
                    "text": heading_text,
                    "level": "3",
                    "font_family": FONT_FAMILY,
                    "font_size": SIZE_H3,
                    "bold": True,
                    "text_color": COLOR_SECONDARY,
                    "space_above": 11 if not in_transcript else 13,
                    "space_below": 4,
                    "line_spacing": 115,
                }
            )
            i += 1
            continue

        # H4: 小見出し（議題1等）
        if stripped.startswith("#### "):
            heading_text = stripped[5:].strip()
            in_basic_info = False
            in_summary = False
            in_speaker_block = False
            ops.append(
                {
                    "op": "heading",
                    "text": heading_text,
                    "level": "4",
                    "font_family": FONT_FAMILY,
                    "font_size": SIZE_H4,
                    "bold": True,
                    "text_color": COLOR_TERTIARY,
                    "space_above": 9,
                    "space_below": 3,
                    "line_spacing": 115,
                }
            )
            i += 1
            continue

        # テーブルブロック
        if stripped.startswith("|") and i + 1 < n and RE_TABLE_SEP.match(lines[i + 1].strip()):
            table_lines = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            tbl_op = build_table_op(table_lines)
            if tbl_op:
                ops.append(tbl_op)
            continue

        # 引用・注記ブロック（> ...）
        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q = lines[i].strip()[1:].strip()
                if q:
                    quote_lines.append(q)
                i += 1
            quote_text = " ".join(quote_lines)
            ops.append(
                {
                    "op": "rich-text",
                    "runs": parse_inline_runs(quote_text, base_size=SIZE_NOTE, base_color="#475569"),
                    "paragraph_bg_color": BG_QUOTE,
                    "indent_start": 10,
                    "indent_first_line": 10,
                    "indent_end": 10,
                    "space_above": 3,
                    "space_below": 6,
                    "line_spacing": 115,
                }
            )
            continue

        # 第2部：新形式の話者ヘッダー行（**【MM:SS】話者名**）
        m_spk = RE_SPEAKER_NEW.match(stripped)
        if m_spk:
            ts, speaker_name = m_spk.group(1), m_spk.group(2).strip()
            in_speaker_block = True
            is_unknown = "話者不明" in speaker_name
            spk_color = COLOR_ALERT_TEXT if is_unknown else COLOR_PRIMARY
            ops.append(
                {
                    "op": "rich-text",
                    "runs": [
                        make_run(f" {speaker_name}", bold=True, font_size=SIZE_BODY, text_color=spk_color),
                        make_run(f"  [{ts}]", bold=False, font_size=SIZE_NOTE, text_color=COLOR_MUTED),
                    ],
                    "paragraph_bg_color": BG_SPEAKER,
                    "space_above": 7,
                    "space_below": 2,
                    "line_spacing": 115,
                }
            )
            i += 1
            continue

        # 第2部：旧形式の逐語行（- `[00:00]` **話者名**: 本文）も後方互換で美しく描画
        m_legacy = RE_SPEAKER_LEGACY.match(stripped)
        if m_legacy and in_transcript:
            ts, speaker_name, body = m_legacy.group(1), m_legacy.group(2).strip(), m_legacy.group(3).strip()
            in_speaker_block = True
            is_unknown = "話者不明" in speaker_name
            spk_color = COLOR_ALERT_TEXT if is_unknown else COLOR_PRIMARY
            ops.append(
                {
                    "op": "rich-text",
                    "runs": [
                        make_run(f" {speaker_name}", bold=True, font_size=SIZE_BODY, text_color=spk_color),
                        make_run(f"  [{ts}]", bold=False, font_size=SIZE_NOTE, text_color=COLOR_MUTED),
                    ],
                    "paragraph_bg_color": BG_SPEAKER,
                    "space_above": 7,
                    "space_below": 2,
                    "line_spacing": 115,
                }
            )
            ops.append(
                {
                    "op": "rich-text",
                    "runs": parse_inline_runs(body, base_size=SIZE_BODY, base_color=COLOR_BODY, style_asides=True),
                    "indent_start": 12,
                    "indent_first_line": 12,
                    "space_above": 0,
                    "space_below": 4,
                    "line_spacing": 120,
                }
            )
            i += 1
            continue

        # チェックボックス付きアクションアイテム（- [ ] ...）
        m_chk = RE_CHECKBOX.match(raw)
        if m_chk:
            item_text = m_chk.group(3).strip()
            ops.append(
                {
                    "op": "rich-text",
                    "runs": parse_inline_runs(item_text, base_size=SIZE_BODY, base_color=COLOR_BODY),
                    "bullet_preset": "BULLET_CHECKBOX",
                    "space_above": 2,
                    "space_below": 3,
                    "line_spacing": 120,
                }
            )
            i += 1
            continue

        # 番号付きリスト（エグゼクティブサマリーは淡青カード風）
        m_ord = RE_ORDERED.match(stripped)
        if m_ord:
            num, item_text = m_ord.group(1), m_ord.group(2).strip()
            runs = [make_run(f"{num}. ", bold=True, font_size=SIZE_BODY, text_color=COLOR_PRIMARY)]
            runs.extend(parse_inline_runs(item_text, base_size=SIZE_BODY, base_color=COLOR_BODY))
            op: dict[str, Any] = {
                "op": "rich-text",
                "runs": runs,
                "indent_start": 8,
                "indent_first_line": 8,
                "space_above": 3,
                "space_below": 4,
                "line_spacing": 120,
            }
            if in_summary:
                op["paragraph_bg_color"] = BG_SUMMARY
                op["indent_start"] = 10
                op["indent_first_line"] = 10
                op["indent_end"] = 8
            ops.append(op)
            i += 1
            continue

        # 箇条書き（インデント階層対応）
        m_bul = RE_BULLET.match(raw)
        if m_bul:
            indent_spaces = len(m_bul.group(1).replace("\t", "  "))
            level = min(indent_spaces // 2, 2)
            item_text = m_bul.group(2).strip()

            if in_basic_info and level == 0:
                # 基本情報リストは淡グレーカードとしてスッキリ整列
                ops.append(
                    {
                        "op": "rich-text",
                        "runs": parse_inline_runs(item_text, base_size=SIZE_NOTE + 0.5, base_color=COLOR_BODY),
                        "paragraph_bg_color": BG_META,
                        "indent_start": 8,
                        "indent_first_line": 8,
                        "indent_end": 8,
                        "space_above": 1,
                        "space_below": 2,
                        "line_spacing": 115,
                    }
                )
            else:
                runs = parse_inline_runs(item_text, base_size=SIZE_BODY, base_color=COLOR_BODY)
                if level == 0:
                    ops.append(
                        {
                            "op": "rich-text",
                            "runs": runs,
                            "bullet_preset": "BULLET_DISC_CIRCLE_SQUARE",
                            "space_above": 2,
                            "space_below": 2,
                            "line_spacing": 120,
                        }
                    )
                else:
                    # ネスト箇条書きは \t + createParagraphBullets のインデックス消費バグを回避し、
                    # 明示インデント＋サブマーカー（◦ / ▪）で安全かつ美しく描画する
                    glyph = "◦  " if level == 1 else "▪  "
                    sub_runs = [make_run(glyph, bold=False, font_size=SIZE_BODY, text_color=COLOR_SECONDARY)] + runs
                    ops.append(
                        {
                            "op": "rich-text",
                            "runs": sub_runs,
                            "indent_start": 28 * level,
                            "indent_first_line": 18 * level,
                            "space_above": 1,
                            "space_below": 2,
                            "line_spacing": 120,
                        }
                    )
            i += 1
            continue

        # 通常段落（第2部の話者ブロック内なら左インデント＆ゆったり行間＆場内応答色分け）
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("|")
                or nxt.startswith(">")
                or nxt in ("---", "***", "___")
                or RE_SPEAKER_NEW.match(nxt)
                or RE_ORDERED.match(nxt)
                or RE_BULLET.match(lines[i])
            ):
                break
            para_lines.append(nxt)
            i += 1

        para_text = " ".join(para_lines)
        if in_transcript and in_speaker_block:
            ops.append(
                {
                    "op": "rich-text",
                    "runs": parse_inline_runs(
                        para_text,
                        base_size=SIZE_BODY,
                        base_color=COLOR_BODY,
                        style_asides=True,
                    ),
                    "indent_start": 12,
                    "indent_first_line": 12,
                    "space_above": 0,
                    "space_below": 4,
                    "line_spacing": 120,
                }
            )
        else:
            ops.append(
                {
                    "op": "rich-text",
                    "runs": parse_inline_runs(para_text, base_size=SIZE_BODY, base_color=COLOR_BODY),
                    "space_above": 2,
                    "space_below": 4,
                    "line_spacing": 120,
                }
            )

    # フッター
    ops.append({"op": "horizontal-rule"})
    footer_text = "本議事録は音声記録に基づき作成されたMarkdown原本と同期生成されています。"
    if source_name:
        footer_text = f"原本: {source_name}  |  {footer_text}"
    ops.append(
        {
            "op": "append",
            "text": footer_text,
            "font_family": FONT_FAMILY,
            "font_size": SIZE_FOOTER,
            "italic": True,
            "text_color": COLOR_MUTED,
            "alignment": "CENTER",
            "space_above": 4,
            "space_below": 0,
            "line_spacing": 110,
        }
    )

    return ops


def run_gdocs(args: list[str]) -> str:
    gdocs_bin = shutil.which("gdocs")
    if not gdocs_bin:
        raise RuntimeError(
            "gdocs CLI が PATH 上に見つかりません。先に gdocs プラグインのセットアップスクリプトを実行してください。"
        )
    cmd = [gdocs_bin] + args
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(
            f"gdocs コマンド失敗 (exit {proc.returncode}): {' '.join(args)}\n"
            f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
        )
    return proc.stdout


def parse_doc_id_and_url(output: str) -> tuple[str, str]:
    url_match = re.search(r"https://docs\.google\.com/document/d/([a-zA-Z0-9_-]+)/[^\s]*", output)
    if url_match:
        return url_match.group(1), url_match.group(0)
    id_match = re.search(r"(?:Document ID|ID|id)[:\s]+([a-zA-Z0-9_-]{20,})", output)
    if id_match:
        doc_id = id_match.group(1)
        return doc_id, f"https://docs.google.com/document/d/{doc_id}/edit"
    raise RuntimeError(f"gdocs 出力から Document ID を取得できませんでした:\n{output}")


def apply_batch_chunked(doc_id: str, ops: list[dict[str, Any]], chunk_size: int = 75) -> None:
    default_style = {
        "op": "set-default-style",
        "font_family": FONT_FAMILY,
        "font_size": SIZE_BODY,
        "text_color": COLOR_BODY,
        "line_spacing": 120,
    }
    total_chunks = (len(ops) + chunk_size - 1) // chunk_size
    with tempfile.TemporaryDirectory(prefix="gdoc_minutes_") as tmpdir:
        for idx in range(total_chunks):
            chunk = [default_style] + ops[idx * chunk_size : (idx + 1) * chunk_size]
            batch_file = Path(tmpdir) / f"batch_{idx:03d}.json"
            batch_file.write_text(json.dumps(chunk, ensure_ascii=False, indent=2), encoding="utf-8")
            cmd = ["mutate", "batch", doc_id, "-f", str(batch_file)]
            if idx == 0:
                cmd.append("--replace-all")
            print(f"[INFO] Applying batch chunk {idx + 1}/{total_chunks} ({len(chunk) - 1} ops)...", flush=True)
            run_gdocs(cmd)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Markdown議事録を美しいGoogleドキュメント（A4ページ設定）へ変換・出力します"
    )
    parser.add_argument("markdown_path", help="入力Markdown議事録ファイルのパス")
    parser.add_argument("--title", default="", help="Googleドキュメントのタイトル（省略時はMDの#見出しを使用）")
    parser.add_argument("--update", default="", help="既存のGoogleドキュメントIDを上書き更新する場合に指定")
    parser.add_argument("--chunk-size", type=int, default=75, help="1回のbatch APIで送る操作数（デフォルト: 75）")
    parser.add_argument("--dump-json", default="", help="デバッグ用：生成したbatch JSONをファイルへ保存して終了")
    parser.add_argument("--no-meta", action="store_true", help=".gdoc.json メタデータファイルを保存しない")
    args = parser.parse_args()

    md_path = Path(args.markdown_path)
    if not md_path.exists():
        print(f"[ERROR] Markdownファイルが見つかりません: {md_path}", file=sys.stderr)
        sys.exit(1)

    md_text = md_path.read_text(encoding="utf-8")
    title = args.title.strip() or extract_title(md_text, fallback=md_path.stem)
    ops = markdown_to_batch_ops(md_text, source_name=md_path.name)

    if args.dump_json:
        out_json = Path(args.dump_json)
        out_json.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Dumped {len(ops)} batch ops to: {out_json}")
        return

    meta_path = md_path.with_suffix(".gdoc.json")
    doc_id = args.update.strip()

    if not doc_id:
        print(f"[INFO] Creating Google Doc (paged A4): {title}", flush=True)
        create_out = run_gdocs(["mutate", "create", "--title", title, "--pageless=false"])
        doc_id, doc_url = parse_doc_id_and_url(create_out)
    else:
        print(f"[INFO] Updating existing Google Doc: {doc_id}", flush=True)
        doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"

    apply_batch_chunked(doc_id, ops, chunk_size=args.chunk_size)

    # 公式 get-url で検証済みリンクを取得
    url_out = run_gdocs(["readonly", "get-url", doc_id]).strip()
    m_url = re.search(r"https://docs\.google\.com/document/d/[^\s]+", url_out)
    if m_url:
        doc_url = m_url.group(0)

    if not args.no_meta:
        meta = {
            "title": title,
            "doc_id": doc_id,
            "url": doc_url,
            "source_markdown": md_path.name,
            "ops_count": len(ops),
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[INFO] Saved metadata: {meta_path}", flush=True)

    print(f"[OK] Google Doc ready ({len(ops)} ops applied)")
    print(f"DOC_ID: {doc_id}")
    print(f"Link: {doc_url}")


if __name__ == "__main__":
    main()

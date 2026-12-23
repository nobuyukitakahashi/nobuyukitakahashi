# -*- coding: utf-8 -*-
"""Build Final v4 Watercolor 2D 30s TV-CM Storyboard (A4 Portrait, 2 Pages):
  - Source of truth:
      Video: 04_Delivery_Dept/outputs/davinci/20261223_iiden_home_cm36_v2/20261223_iiden_home_wc_2d_30s_v4_master.mp4
      Audio: v4_clay_narration/audio/audio_mix_report_v4.json (Kore single female narrator, 1.00x natural speed)
      Metrics: v4_wc_spec/audit_v4_wc/verify_final_v4_wc_summary.json
  - Design standard: /design-system Genre P (public-forensic-print) + 8 principles
      - Physical A4 portrait (210mm x 297mm), exact 1-page overflow:hidden locking
      - 3 cuts per page x 2 pages = 6 cuts (30.0s exact), exact 16:9 frames (88mm x 49.5mm)
      - Zero gradients, zero drop-shadows, zero emojis/symbols, print & B&W copy safe
      - Japanese strict line-breaking, zero single-char orphan lines, tabular-nums on all timecodes & specs
"""
from __future__ import annotations

import base64
import io
import subprocess
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(r"G:\マイドライブ\git\nobuyukitakahashi")
WORK = ROOT / r"02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2"
SB_DIR = WORK / "storyboard_a4_v4_wc"
FRAMES_DIR = SB_DIR / "frames_final"
RENDER_DIR = SB_DIR / "renders"
for d in (SB_DIR, FRAMES_DIR, RENDER_DIR):
    d.mkdir(parents=True, exist_ok=True)

VIDEO_30S = ROOT / r"04_Delivery_Dept\outputs\davinci\20261223_iiden_home_cm36_v2\20261223_iiden_home_wc_2d_30s_v4_master.mp4"

OUT_HTML = SB_DIR / "20261223_iiden_home_wc_2d_30s_v4_storyboard_a4.html"
OUT_PDF = SB_DIR / "20261223_iiden_home_wc_2d_30s_v4_storyboard_a4.pdf"

EDGE_BIN = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CHROME_BIN = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# Exact 6 cuts of Final v4 Watercolor 2D 30s CM (5s + 6s + 5s + 5s + 4s + 5s = 30.0s)
CUTS = [
    {
        "cut": 1,
        "tc30": "00:00 – 00:05",
        "tc36": "03:00–08:00",
        "dur": "5秒",
        "extract_s": "4.20",
        "frame_file": "wc_v4_cut01.png",
        "scene_title": "基本料金 0円 のインパクト提示",
        "video": (
            "電気明細を見つめる母娘の右上へ緑と赤の棒グラフが伸びる。"
            "右中央へ「シンプル1／基本料金 0円」が落下、右下に「シンプルプラン」。"
        ),
        "telop": "シンプル1・基本料金 0円（右中央・無反射粘土3D落下）<br>シンプルプラン（右下・全カット統一配置）",
        "na_tone": "女性NA・ワクワク調",
        "na_time": "00:00.06–00:04.95 (4.89s)",
        "na_text": "「飯田まちづくり電力のシンプルプランは、<br>　基本料金ゼロ円！」",
        "audio_note": "CM公式BGM開始（NA中は -9dB 自動ダッキング）。",
    },
    {
        "cut": 2,
        "tc30": "00:05 – 00:11",
        "tc36": "08:00–14:00",
        "dur": "6秒",
        "extract_s": "10.30",
        "frame_file": "wc_v4_cut02.png",
        "scene_title": "使った分だけお支払い（明快な仕組み）",
        "video": (
            "拍手して喜ぶ母娘の横で階段が緑に色づき3つの電球が点灯。"
            "電球上に「シンプル2／使った分だけ」、階段下に「お支払い」が時間差落下、右下に「シンプルプラン」。"
        ),
        "telop": "シンプル2・使った分だけ（右上）＋ お支払い（階段下・時間差落下）<br>シンプルプラン（右下）",
        "na_tone": "女性NA・ワクワク調",
        "na_time": "00:05.53–00:08.39 (2.86s)",
        "na_text": "「金額は、使った分だけお支払い！」",
        "audio_note": "BGM継続。NA後に軽快なリズムの間（2.6秒）を確保。",
    },
    {
        "cut": 3,
        "tc30": "00:11 – 00:16",
        "tc36": "14:00–19:00",
        "dur": "5秒",
        "extract_s": "15.20",
        "frame_file": "wc_v4_cut03.png",
        "scene_title": "わかりやすいワンプライス料金設定",
        "video": (
            "複雑な塊がほどけ1つの緑のキューブにまとまり、両手を広げて喜ぶ母娘。"
            "右上へ「シンプル3／ワンプライス料金設定！」が落下、右下に「シンプルプラン」。"
        ),
        "telop": "シンプル3・ワンプライス料金設定！（右上・落下）<br>シンプルプラン（右下）",
        "na_tone": "女性NA・ワクワク調",
        "na_time": "00:11.53–00:14.56 (3.03s)",
        "na_text": "「わかりやすい、ワンプライス、料金設定！」",
        "audio_note": "BGM継続。シンプル1〜3の特長をテンポよく完結。",
    },
    {
        "cut": 4,
        "tc30": "00:16 – 00:21",
        "tc36": "19:00–24:00",
        "dur": "5秒",
        "extract_s": "20.20",
        "frame_file": "wc_v4_cut04.png",
        "scene_title": "地域の電力会社への信頼・見直し提案",
        "video": (
            "光るメーターの横で母娘が笑顔でジャンプしハイタッチ。"
            "右側へ蜂蜜ブラウンの3Dコピーが時間差落下、右下に「シンプルプラン」。"
        ),
        "telop": "おうちの電気代・地域の電力会社で賢くお得に（右・時間差落下）<br>シンプルプラン（右下）",
        "na_tone": "女性NA・温かい呼びかけ",
        "na_time": "00:16.52–00:20.27 (3.76s)",
        "na_text": "「地域の電力会社で、電気代を見直してみませんか？」",
        "audio_note": "BGM継続。安心感のある温かい呼びかけトーンへ転換。",
    },
    {
        "cut": 5,
        "tc30": "00:21 – 00:25",
        "tc36": "24:00–28:00",
        "dur": "4秒",
        "extract_s": "24.30",
        "frame_file": "wc_v4_cut05.png",
        "scene_title": "検針票をお手元にご相談（行動喚起）",
        "video": (
            "検針票とスマホを持つ母、虫眼鏡を手にした娘の頭上にチェックが点灯。"
            "右側へ版画調3Dロゴ「検針票をおてもとにご相談下さい」が落下、右下に「シンプルプラン」。"
        ),
        "telop": "検針票を おてもとに ご相談下さい（右・オリジナル3D落下）<br>シンプルプラン（右下）",
        "na_tone": "女性NA・温かい呼びかけ",
        "na_time": "00:21.35–00:24.08 (2.73s)",
        "na_text": "「まずは、お気軽にご相談ください！」",
        "audio_note": "00:24.08 でNA完全終了（公式サウンドロゴと非干渉）。",
    },
    {
        "cut": 6,
        "tc30": "00:25 – 00:30",
        "tc36": "28:00–33:00",
        "dur": "5秒",
        "extract_s": "29.00",
        "frame_file": "wc_v4_cut06.png",
        "scene_title": "企業ロゴ・電話番号ロックアップ（エンド）",
        "video": (
            "左側で母娘が笑顔で手を振る。中央右へ公式ロゴ「飯田まちづくり電力株式会社」と"
            "「Tel:0265-53-0130」が無反射粘土3Dで出現、右下に「シンプルプラン」。"
        ),
        "telop": "公式ロゴ 飯田まちづくり電力株式会社 ＋ Tel:0265-53-0130<br>シンプルプラン（右下）",
        "na_tone": "公式サウンドロゴ（歌唱）",
        "na_time": "00:24.70頃–00:30.00",
        "na_text": "公式サウンドロゴ歌唱「飯田まちづくり電力〜」（NAなし）",
        "audio_note": "原盤サウンドロゴを無改変・フル音量再生し余韻よく終了。",
    },
]


def extract_frames() -> None:
    if not VIDEO_30S.exists():
        raise FileNotFoundError(f"Final v4 Watercolor 30s master video not found: {VIDEO_30S}")
    for c in CUTS:
        out_p = FRAMES_DIR / c["frame_file"]
        cmd = [
            "ffmpeg", "-y",
            "-ss", c["extract_s"],
            "-i", str(VIDEO_30S),
            "-frames:v", "1",
            "-q:v", "2",
            str(out_p),
        ]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not out_p.exists():
            raise RuntimeError(f"ffmpeg failed for cut {c['cut']}:\n{p.stderr}")
    print(f"Extracted {len(CUTS)} frames from {VIDEO_30S.name}")


def img_to_data_uri(path: Path, max_w: int = 1280) -> str:
    im = Image.open(path)
    if im.width > max_w:
        nh = max(1, int(round(im.height * (max_w / im.width))))
        im = im.resize((max_w, nh), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=93, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def build_cut_row(c: dict) -> str:
    uri = img_to_data_uri(FRAMES_DIR / c["frame_file"], max_w=1280)
    is_sound_logo = c["cut"] == 6
    na_cls = "na-box na-logo" if is_sound_logo else "na-box"
    return f"""
    <section class="cut-row">
      <div class="cut-left">
        <div class="cut-bar">
          <span class="cut-id">CUT {c['cut']:02d}</span>
          <span class="cut-tc">本編 {c['tc30']} <span class="tc-sub">（36s: {c['tc36']}）</span></span>
          <span class="cut-dur">{c['dur']}</span>
        </div>
        <div class="frame-wrap">
          <img src="{uri}" alt="CUT {c['cut']:02d} 水彩2D版 最終版フレーム">
        </div>
      </div>

      <div class="cut-right">
        <div class="cut-heading">{c['scene_title']}</div>

        <div class="spec-block">
          <div class="blk-label">映像・演出</div>
          <p class="blk-text">{c['video']}</p>
        </div>

        <div class="spec-block">
          <div class="blk-label">表示CG・テロップ</div>
          <p class="blk-text telop-text">{c['telop']}</p>
        </div>

        <div class="{na_cls}">
          <div class="na-head">
            <span class="na-badge">{c['na_tone']}</span>
            <span class="na-time">{c['na_time']}</span>
          </div>
          <p class="na-quote">{c['na_text']}</p>
        </div>

        <div class="audio-line">
          <span class="audio-tag">BGM・音</span>
          <span class="audio-val">{c['audio_note']}</span>
        </div>
      </div>
    </section>"""


def build_html() -> str:
    p1_cuts = "\n".join(build_cut_row(c) for c in CUTS[:3])
    p2_cuts = "\n".join(build_cut_row(c) for c in CUTS[3:])

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>飯田まちづくり電力 戸建てCM「シンプルプラン」水彩2D版 絵コンテ（30秒・最終版v4）</title>
<style>
  :root {{
    --font-sans: "BIZ UDPGothic", "Yu Gothic UI", "Hiragino Sans", sans-serif;
    --ink-primary: #1A1D21;
    --ink-secondary: #4B5563;
    --ink-muted: #6B7280;
    --bg-page: #FFFFFF;
    --bg-tint: #F4F6F8;
    --bg-na: #EEF5F5;
    --border-strong: #1B365D;
    --border-mid: #94A3B8;
    --border-subtle: #CBD5E1;
    --brand-primary: #1B365D;
    --brand-teal: #1E6E73;
  }}

  @page {{
    size: A4 portrait;
    margin: 0;
  }}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    background: #E5E7EB;
    color: var(--ink-primary);
    font-family: var(--font-sans);
    font-size: 9pt;
    line-height: 1.46;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .page {{
    width: 210mm;
    height: 297mm;
    padding: 13mm 14mm 11mm 14mm;
    background: var(--bg-page);
    margin: 0 auto 8mm auto;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    display: flex;
    flex-direction: column;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
    margin-bottom: 0;
  }}

  @media print {{
    html, body {{
      background: #FFFFFF;
    }}
    .page {{
      margin: 0;
    }}
  }}

  /* ===== PAGE 1 HEADER ===== */
  .doc-header {{
    border-bottom: 2px solid var(--brand-primary);
    padding-bottom: 2.6mm;
    margin-bottom: 3mm;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 4mm;
  }}
  .header-left {{
    min-width: 0;
  }}
  .doc-kicker {{
    font-size: 7.2pt;
    font-weight: 700;
    color: var(--brand-primary);
    letter-spacing: 0.06em;
    margin-bottom: 0.7mm;
    white-space: nowrap;
  }}
  .doc-title {{
    font-size: 13.8pt;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.25;
    white-space: nowrap;
  }}
  .meta-tbl {{
    border-collapse: collapse;
    font-size: 7.3pt;
    flex-shrink: 0;
  }}
  .meta-tbl th {{
    background: var(--bg-tint);
    color: var(--ink-secondary);
    font-weight: 700;
    padding: 0.9mm 2mm;
    border: 1px solid var(--border-mid);
    text-align: left;
    white-space: nowrap;
  }}
  .meta-tbl td {{
    padding: 0.9mm 2.4mm;
    border: 1px solid var(--border-mid);
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}

  .summary-strip {{
    background: var(--bg-tint);
    border-left: 3px solid var(--brand-primary);
    padding: 1.9mm 2.8mm;
    margin-bottom: 3.6mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 3mm;
    font-size: 7.1pt;
    color: var(--ink-primary);
  }}
  .summary-strip strong {{
    color: var(--brand-primary);
  }}
  .sum-item {{
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }}

  /* ===== PAGE 2 SUB-HEADER ===== */
  .sub-header {{
    border-bottom: 2px solid var(--brand-primary);
    padding-bottom: 2mm;
    margin-bottom: 3.6mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 3mm;
  }}
  .sh-left {{
    display: flex;
    align-items: center;
    gap: 2.5mm;
    min-width: 0;
  }}
  .ver-pill {{
    background: var(--brand-primary);
    color: #FFFFFF;
    font-size: 7.8pt;
    font-weight: 700;
    padding: 0.7mm 2.4mm;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  .sh-title {{
    font-size: 10.2pt;
    font-weight: 700;
    color: var(--ink-primary);
    white-space: nowrap;
  }}
  .sh-right {{
    font-size: 7.4pt;
    color: var(--ink-secondary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    flex-shrink: 0;
  }}

  /* ===== CUT STACK & ROWS ===== */
  .cuts-stack {{
    display: flex;
    flex-direction: column;
    gap: 3.6mm;
  }}

  .cut-row {{
    display: flex;
    gap: 3.6mm;
    border: 1px solid var(--border-mid);
    padding: 2.6mm;
    height: 71.5mm;
    break-inside: avoid;
    background: #FFFFFF;
    overflow: hidden;
  }}

  .cut-left {{
    width: 88mm;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .cut-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--bg-tint);
    border-left: 3px solid var(--brand-primary);
    padding: 0.8mm 1.8mm;
    margin-bottom: 1.5mm;
  }}
  .cut-id {{
    font-size: 8.8pt;
    font-weight: 700;
    color: var(--brand-primary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .cut-tc {{
    font-size: 7.2pt;
    font-weight: 700;
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .tc-sub {{
    font-weight: 400;
    color: var(--ink-secondary);
    font-size: 6.6pt;
  }}
  .cut-dur {{
    font-size: 7.4pt;
    font-weight: 700;
    color: var(--ink-primary);
    border: 1px solid var(--border-mid);
    background: #FFFFFF;
    padding: 0.1mm 1.5mm;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}

  .frame-wrap {{
    width: 88mm;
    height: 49.5mm; /* Exact 16:9 ratio (1920x1080) */
    border: 1px solid #64748B;
    overflow: hidden;
    background: #FFFFFF;
    flex-shrink: 0;
    margin-top: auto;
    margin-bottom: auto;
  }}
  .frame-wrap img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  /* Right column: structured storyboard details */
  .cut-right {{
    flex: 1;
    min-width: 0;
    border-left: 1px solid var(--border-subtle);
    padding-left: 3.2mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    overflow: hidden;
  }}

  .cut-heading {{
    font-size: 9pt;
    font-weight: 700;
    color: var(--brand-primary);
    border-bottom: 1px solid var(--border-subtle);
    padding-bottom: 0.8mm;
    margin-bottom: 1mm;
    white-space: nowrap;
  }}

  .spec-block {{
    margin-bottom: 1mm;
  }}
  .blk-label {{
    font-size: 6.6pt;
    font-weight: 700;
    color: var(--ink-secondary);
    letter-spacing: 0.04em;
    margin-bottom: 0.3mm;
    white-space: nowrap;
  }}
  .blk-text {{
    font-size: 7.6pt;
    line-height: 1.42;
    color: var(--ink-primary);
    line-break: strict;
    overflow-wrap: anywhere;
  }}
  .telop-text {{
    font-size: 7.4pt;
    color: var(--ink-primary);
  }}

  .na-box {{
    background: var(--bg-na);
    border-left: 2.5px solid var(--brand-teal);
    padding: 1.4mm 2mm;
    margin-bottom: 1mm;
  }}
  .na-box.na-logo {{
    background: var(--bg-tint);
    border-left-color: var(--brand-primary);
  }}
  .na-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 2mm;
    margin-bottom: 0.5mm;
  }}
  .na-badge {{
    font-size: 6.7pt;
    font-weight: 700;
    color: var(--brand-teal);
    white-space: nowrap;
  }}
  .na-box.na-logo .na-badge {{
    color: var(--brand-primary);
  }}
  .na-time {{
    font-size: 6.5pt;
    color: var(--ink-secondary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .na-quote {{
    font-size: 8.3pt;
    font-weight: 700;
    line-height: 1.4;
    color: var(--ink-primary);
    line-break: strict;
    overflow-wrap: anywhere;
  }}

  .audio-line {{
    display: flex;
    align-items: baseline;
    gap: 1.6mm;
    font-size: 7.1pt;
    line-height: 1.36;
    color: var(--ink-secondary);
  }}
  .audio-tag {{
    font-size: 6.3pt;
    font-weight: 700;
    color: var(--brand-primary);
    background: var(--bg-tint);
    border: 1px solid var(--border-subtle);
    padding: 0 1.2mm;
    flex-shrink: 0;
    white-space: nowrap;
  }}
  .audio-val {{
    line-break: strict;
    overflow-wrap: anywhere;
  }}

  /* ===== PAGE 2 BOTTOM SPEC TABLE ===== */
  .master-spec-sec {{
    margin-top: 2.8mm;
    border-top: 1.5px solid var(--brand-primary);
    padding-top: 1.6mm;
  }}
  .ms-title {{
    font-size: 8.2pt;
    font-weight: 700;
    color: var(--brand-primary);
    margin-bottom: 1.5mm;
    white-space: nowrap;
  }}
  .spec-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.2pt;
    line-height: 1.4;
    table-layout: fixed;
  }}
  .spec-tbl th {{
    background: var(--bg-tint);
    color: var(--brand-primary);
    font-weight: 700;
    text-align: left;
    padding: 1.2mm 2mm;
    border: 1px solid var(--border-subtle);
    white-space: nowrap;
  }}
  .spec-tbl td {{
    padding: 1.2mm 2mm;
    border: 1px solid var(--border-subtle);
    color: var(--ink-primary);
    font-variant-numeric: tabular-nums;
    line-break: strict;
    overflow-wrap: anywhere;
  }}

  /* ===== FOOTER ===== */
  .page-foot {{
    margin-top: auto;
    padding-top: 1.8mm;
    border-top: 1px solid var(--border-subtle);
    display: flex;
    justify-content: space-between;
    font-size: 7.1pt;
    color: var(--ink-muted);
  }}
  .foot-num {{
    font-weight: 700;
    color: var(--ink-secondary);
    font-variant-numeric: tabular-nums;
  }}
</style>
</head>
<body>

  <!-- PAGE 1: HEADER + CUT 01..03 -->
  <article class="page">
    <header class="doc-header">
      <div class="header-left">
        <div class="doc-kicker">IIDA MACHIZUKURI DENRYOKU / TV-CM 30sec STORYBOARD（FINAL v4）</div>
        <h1 class="doc-title">戸建てCM「シンプルプラン」水彩2D版 絵コンテ</h1>
      </div>
      <table class="meta-tbl">
        <tr><th>制作日・版数</th><td>2026/12/23・最終版 v4</td></tr>
        <tr><th>尺・構成</th><td>本編30秒（全6カット）</td></tr>
      </table>
    </header>

    <div class="summary-strip">
      <span class="sum-item"><strong>映像：</strong>1920×1080 30p（水彩2D・無反射粘土3DCG）</span>
      <span class="sum-item"><strong>音声：</strong>女性NA統一（1.00x自然話速）＋公式BGM・ロゴ</span>
      <span class="sum-item"><strong>尺：</strong>5+6+5+5+4+5＝30秒</span>
    </div>

    <div class="cuts-stack">
      {p1_cuts}
    </div>

    <footer class="page-foot">
      <span>飯田まちづくり電力株式会社 戸建て向け30秒CM（水彩2D版・最終版 v4）絵コンテ</span>
      <span class="foot-num">P. 1 / 2</span>
    </footer>
  </article>

  <!-- PAGE 2: CUT 04..06 + MASTER SPEC -->
  <article class="page">
    <header class="sub-header">
      <div class="sh-left">
        <span class="ver-pill">水彩 2D版 v4</span>
        <h2 class="sh-title">戸建てCM 絵コンテ（CUT 04 – 06）</h2>
      </div>
      <div class="sh-right">本編 00:16 – 00:30（後半14秒）</div>
    </header>

    <div class="cuts-stack">
      {p2_cuts}
    </div>

    <section class="master-spec-sec">
      <div class="ms-title">完パケ納品仕様サマリー（最終版 v4）</div>
      <table class="spec-tbl">
        <colgroup>
          <col style="width: 28mm;">
          <col style="width: 63mm;">
          <col style="width: 25mm;">
          <col style="width: 66mm;">
        </colgroup>
        <tr>
          <th>30秒 Web/SNS版</th>
          <td>1920×1080 30p（900f）／ H.264 ＋ AAC 48kHz 192kbps</td>
          <th>音声ラウドネス</th>
          <td>36s: -16.6 LUFS ／ TP -2.3 dBFS<br>30s: -16.6 LUFS ／ TP -2.5 dBFS（放送適正）</td>
        </tr>
        <tr>
          <th>36秒 放送完パケ</th>
          <td>前3秒 SMPTE HDカラーバー無音＋本編30秒＋後3秒 無音</td>
          <th>ナレーション</th>
          <td>女性NA 1名統一（1.00x自然話速）<br>S1–S3 ワクワク調 ／ S4–S5 温かい呼びかけ</td>
        </tr>
      </table>
    </section>

    <footer class="page-foot">
      <span>飯田まちづくり電力株式会社 戸建て向け30秒CM（水彩2D版・最終版 v4）絵コンテ</span>
      <span class="foot-num">P. 2 / 2</span>
    </footer>
  </article>

</body>
</html>
"""


def export_pdf(html_path: Path, pdf_path: Path) -> None:
    browser = EDGE_BIN if EDGE_BIN.exists() else CHROME_BIN
    if not browser.exists():
        raise FileNotFoundError("Neither msedge.exe nor chrome.exe found")
    if pdf_path.exists():
        try:
            with open(pdf_path, "ab"):
                pass
        except PermissionError as e:
            raise PermissionError(f"PDF is locked/open in another app: {pdf_path}") from e

    url = html_path.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={str(pdf_path.resolve())}",
        url,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"PDF export failed (rc={p.returncode}):\n{p.stderr}")
    print(f"Exported PDF: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


def render_pdf_pages(pdf_path: Path) -> list[Path]:
    doc = pdfium.PdfDocument(str(pdf_path))
    n = len(doc)
    print(f"PDF page count: {n}")
    out_paths = []
    for i in range(n):
        pg = doc[i]
        w_pt, h_pt = pg.get_size()
        im = pg.render(scale=2.0).to_pil().convert("RGB")
        out_png = RENDER_DIR / f"page_{i+1:02d}.png"
        im.save(out_png)
        out_paths.append(out_png)
        print(f"  Page {i+1}: {w_pt:.1f}x{h_pt:.1f} pt -> {out_png.name} ({im.size[0]}x{im.size[1]})")
    return out_paths


def main() -> None:
    extract_frames()
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote HTML: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    export_pdf(OUT_HTML, OUT_PDF)
    render_pdf_pages(OUT_PDF)


if __name__ == "__main__":
    main()

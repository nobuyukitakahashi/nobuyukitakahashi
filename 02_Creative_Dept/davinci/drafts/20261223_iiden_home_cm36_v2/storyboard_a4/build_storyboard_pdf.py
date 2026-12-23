# -*- coding: utf-8 -*-
"""Build A4 Portrait CM Storyboard & Text-CG Instruction Sheet (5 pages):
  Page 1: Header + Official Text-CG Parts Catalog (A01-A11, B01) + Global Notes
  Page 2: Paper-Clay 3DCG Version - Cut 01..03 (Raw frames without CG + Writing Area)
  Page 3: Paper-Clay 3DCG Version - Cut 04..06 (Raw frames without CG + Writing Area)
  Page 4: Watercolor 2D Version   - Cut 01..03 (Raw frames without CG + Writing Area)
  Page 5: Watercolor 2D Version   - Cut 04..06 (Raw frames without CG + Writing Area)

Follows design-system Genre P (public-forensic-print):
  - Physical A4 portrait (210mm x 297mm), exact 1-page overflow:hidden locking
  - Zero gradients, zero drop-shadows, zero emojis, zero Bento cards, print/B&W safe
  - High-contrast clean writing grids for pen / iPad Apple Pencil markup
"""
from __future__ import annotations

import base64
import io
import subprocess
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
SB_DIR = WORK / "storyboard_a4"
FRAMES_DIR = SB_DIR / "assets" / "frames"
CG_DIR = SB_DIR / "assets" / "cg_parts"
RENDER_DIR = SB_DIR / "renders"
RENDER_DIR.mkdir(parents=True, exist_ok=True)

OUT_HTML = SB_DIR / "20261223_iiden_home_cm_storyboard_a4.html"
OUT_PDF = SB_DIR / "20261223_iiden_home_cm_storyboard_a4.pdf"

EDGE_BIN = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CHROME_BIN = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def img_to_data_uri(path: Path, max_w: int | None = None, as_jpeg: bool = False) -> str:
    im = Image.open(path)
    if max_w and im.width > max_w:
        nh = max(1, int(round(im.height * (max_w / im.width))))
        im = im.resize((max_w, nh), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    if as_jpeg:
        im.convert("RGB").save(buf, format="JPEG", quality=92, optimize=True)
        mime = "image/jpeg"
    else:
        im.save(buf, format="PNG", optimize=True)
        mime = "image/png"
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:{mime};base64,{b64}"


CATALOG_ITEMS = [
    ("A01", "A01_ouchi_no_denkidai.png", "おうちの電気代", "公式AI・茶明朝", "single"),
    ("A02", "A02_chiiki_de_kashikoku.png", "地域の電力会社で<br>賢くお得に", "公式AI・茶明朝", "single"),
    ("A03", "A03_simple_plan.png", "シンプルプラン", "公式AI・青緑大見出し", "single"),
    ("A04", "A04_simple1_kihon0.png", "シンプル1／<br>基本料金 0円", "公式AI（小ラベル有無可）", "tall"),
    ("A05", "A05_simple2_tsukatta.png", "シンプル2／<br>使った分だけお支払い", "公式AI（小ラベル有無可）", "tall"),
    ("A06", "A06_simple3_oneprice.png", "シンプル3／<br>ワンプライス料金設定！", "公式AI（小ラベル有無可）", "tall"),
    ("A07a", "A07a_keizaiteki.png", "経済的", "公式AI・黒ゴシック補足", "compact"),
    ("A07b", "A07b_setsuden_kantan.png", "節電分の計算簡単", "公式AI・黒ゴシック補足", "compact"),
    ("A07c", "A07c_wakariyasui.png", "わかりやすい", "公式AI・黒ゴシック補足", "compact"),
    ("A08", "A08_kouji_fuyo.png", "原則工事不要", "公式AI・レンガ茶", "single"),
    ("A09", "A09_chisan_chisho.png", "地産・地消に貢献", "公式AI・黄土茶", "single"),
    ("A10", "A10_official_logo.png", "飯田まちづくり電力<br>株式会社", "公式ロゴ（シンボル付）", "tall"),
    ("A11", "A11_tel_number.png", "Tel: 0265-53-0130", "公式AI・緑電話番号", "single"),
    ("B01", "B01_otoiawase.png", "まずはお問い合わせ<br>ください", "制作追加コピー（変更可）", "tall"),
]

CLAY_CUTS = [
    {
        "cut": 1, "tc30": "00:00 - 00:05", "tc36": "03:00 - 08:00", "dur": "5秒",
        "img": "clay_cut01_raw.png",
        "na": "娘：「わぁ、ゼロ！」",
        "cur_cg": "A03 シンプルプラン（右上・3D落下）",
    },
    {
        "cut": 2, "tc30": "00:05 - 00:10", "tc36": "08:00 - 13:00", "dur": "5秒",
        "img": "clay_cut02_raw.png",
        "na": "母：「基本料金、ゼロ円。」",
        "cur_cg": "A04 基本料金0円 ※小ラベル無（右・3D落下）",
    },
    {
        "cut": 3, "tc30": "00:10 - 00:16", "tc36": "13:00 - 19:00", "dur": "6秒",
        "img": "clay_cut03_raw.png",
        "na": "母：「使った分だけ、ワンプライス。」",
        "cur_cg": "A06（左上）＋A05（右上）※小ラベル無・3D落下",
    },
    {
        "cut": 4, "tc30": "00:16 - 00:21", "tc36": "19:00 - 24:00", "dur": "5秒",
        "img": "clay_cut04_raw.png",
        "na": "（BGMのみ／セリフなし）",
        "cur_cg": "A08 原則工事不要＋A09 地産・地消に貢献（中央上・3D落下）",
    },
    {
        "cut": 5, "tc30": "00:21 - 00:25", "tc36": "24:00 - 28:00", "dur": "4秒",
        "img": "clay_cut05_raw.png",
        "na": "母：「まずはお問い合わせください。」",
        "cur_cg": "B01 まずはお問い合わせください（右・3D落下）",
    },
    {
        "cut": 6, "tc30": "00:25 - 00:30", "tc36": "28:00 - 33:00", "dur": "5秒",
        "img": "clay_cut06_raw.png",
        "na": "（公式サウンドロゴ歌唱）",
        "cur_cg": "A10 公式ロゴ（2秒ワイヤー＋社名一括）＋A11 電話番号（右・落下）",
    },
]

WC_CUTS = [
    {
        "cut": 1, "tc30": "00:00 - 00:05", "tc36": "03:00 - 08:00", "dur": "5秒",
        "img": "wc_cut01_raw.png",
        "na": "母：「おうちの電気、シンプルに。」",
        "cur_cg": "A03 シンプルプラン（右・2D落下）",
    },
    {
        "cut": 2, "tc30": "00:05 - 00:10", "tc36": "08:00 - 13:00", "dur": "5秒",
        "img": "wc_cut02_raw.png",
        "na": "母：「基本料金、ゼロ円。」",
        "cur_cg": "A04 基本料金0円 ※小ラベル無（右上・2D落下）",
    },
    {
        "cut": 3, "tc30": "00:10 - 00:16", "tc36": "13:00 - 19:00", "dur": "6秒",
        "img": "wc_cut03_raw.png",
        "na": "母：「使った分だけ、ワンプライス。」",
        "cur_cg": "A06（右上）＋A05（右下）※小ラベル無・2D落下",
    },
    {
        "cut": 4, "tc30": "00:16 - 00:21", "tc36": "19:00 - 24:00", "dur": "5秒",
        "img": "wc_cut04_raw.png",
        "na": "（BGMのみ／セリフなし）",
        "cur_cg": "A08 原則工事不要＋A09 地産・地消に貢献（右上・2D落下）",
    },
    {
        "cut": 5, "tc30": "00:21 - 00:25", "tc36": "24:00 - 28:00", "dur": "4秒",
        "img": "wc_cut05_raw.png",
        "na": "母：「まずはお問い合わせください。」",
        "cur_cg": "B01 まずはお問い合わせください（右・2D落下）",
    },
    {
        "cut": 6, "tc30": "00:25 - 00:30", "tc36": "28:00 - 33:00", "dur": "5秒",
        "img": "wc_cut06_raw.png",
        "na": "（公式サウンドロゴ歌唱）",
        "cur_cg": "A10 公式ロゴ（2秒ワイヤー＋社名一括）＋A11 電話番号（右・落下）",
    },
]


def build_catalog_table_rows() -> str:
    left = CATALOG_ITEMS[:7]
    right = CATALOG_ITEMS[7:]
    rows_html = []
    for l_item, r_item in zip(left, right):
        l_uri = img_to_data_uri(CG_DIR / l_item[1], max_w=520, as_jpeg=False)
        r_uri = img_to_data_uri(CG_DIR / r_item[1], max_w=520, as_jpeg=False)
        l_alt = l_item[2].replace("<br>", "")
        r_alt = r_item[2].replace("<br>", "")
        rows_html.append(f"""
        <tr>
          <td class="col-id">{l_item[0]}</td>
          <td class="col-img"><img class="img-{l_item[4]}" src="{l_uri}" alt="{l_item[0]} {l_alt}"></td>
          <td class="col-meta"><div class="meta-name">{l_item[2]}</div><div class="meta-note">{l_item[3]}</div></td>
          <td class="col-sep"></td>
          <td class="col-id">{r_item[0]}</td>
          <td class="col-img"><img class="img-{r_item[4]}" src="{r_uri}" alt="{r_item[0]} {r_alt}"></td>
          <td class="col-meta"><div class="meta-name">{r_item[2]}</div><div class="meta-note">{r_item[3]}</div></td>
        </tr>""")
    return "\n".join(rows_html)


def build_cut_block(item: dict) -> str:
    uri = img_to_data_uri(FRAMES_DIR / item["img"], max_w=1000, as_jpeg=True)
    return f"""
    <section class="cut-row">
      <div class="cut-left">
        <div class="cut-meta-bar">
          <span class="cut-num">CUT {item['cut']:02d}</span>
          <span class="cut-tc">本編 {item['tc30']}　/　36s {item['tc36']}</span>
          <span class="cut-dur">{item['dur']}</span>
        </div>
        <div class="frame-box">
          <img src="{uri}" alt="Cut {item['cut']:02d} 元絵（CGなし）">
        </div>
        <div class="ref-box">
          <div class="ref-line"><span class="ref-tag">現行NA</span><span class="ref-val">{item['na']}</span></div>
          <div class="ref-line"><span class="ref-tag">現行CG</span><span class="ref-val">{item['cur_cg']}</span></div>
        </div>
      </div>

      <div class="cut-right">
        <div class="field-row">
          <span class="field-label label-wide">使用CG番号</span>
          <span class="write-line"></span>
          <span class="chk-inline"><span class="box"></span>CGなし</span>
        </div>
        <div class="field-row chk-row">
          <span class="field-label label-short">表現</span>
          <span class="chk-group">
            <span class="chk"><span class="box"></span>3D立体</span>
            <span class="chk"><span class="box"></span>2D</span>
            <span class="chk"><span class="box"></span>ワイヤー</span>
            <span class="chk"><span class="box"></span>現行維持</span>
          </span>
        </div>
        <div class="field-row chk-row">
          <span class="field-label label-short">動き</span>
          <span class="chk-group">
            <span class="chk"><span class="box"></span>落下</span>
            <span class="chk"><span class="box"></span>すっと表示</span>
            <span class="chk"><span class="box"></span>現行どおり</span>
            <span class="chk"><span class="box"></span>指定あり</span>
          </span>
        </div>
        <div class="memo-area">
          <div class="memo-header">配置・サイズ・小ラベル有無・NA修正（左絵へ直接記入可）</div>
          <div class="memo-lines">
            <div class="mline"></div>
            <div class="mline"></div>
            <div class="mline"></div>
            <div class="mline"></div>
            <div class="mline"></div>
            <div class="mline"></div>
          </div>
        </div>
      </div>
    </section>"""


def build_storyboard_page(version_label: str, version_sub: str, cuts: list[dict], page_no: int, total_pages: int) -> str:
    cuts_html = "\n".join(build_cut_block(c) for c in cuts)
    cut_range = f"CUT {cuts[0]['cut']:02d} - {cuts[-1]['cut']:02d}"
    return f"""
  <article class="page sb-page">
    <header class="page-head">
      <div class="ph-left">
        <span class="ver-badge">{version_label}</span>
        <h2 class="ph-title">{version_sub}（{cut_range}）</h2>
      </div>
      <div class="ph-right">CGなし元絵 / 16:9枠内に直接配置を記入可</div>
    </header>

    <div class="cuts-stack">
      {cuts_html}
    </div>

    <footer class="page-foot">
      <span>飯田まちづくり電力 戸建てCM（30秒／36秒）テキストCG 絵コンテ指示書</span>
      <span class="foot-num">P.{page_no} / {total_pages}</span>
    </footer>
  </article>"""


def build_html() -> str:
    cat_rows = build_catalog_table_rows()
    p2 = build_storyboard_page("紙粘土 3DCG版", "絵コンテ・テキストCG指示欄 1/2", CLAY_CUTS[:3], 2, 5)
    p3 = build_storyboard_page("紙粘土 3DCG版", "絵コンテ・テキストCG指示欄 2/2", CLAY_CUTS[3:], 3, 5)
    p4 = build_storyboard_page("水彩 2D版", "絵コンテ・テキストCG指示欄 1/2", WC_CUTS[:3], 4, 5)
    p5 = build_storyboard_page("水彩 2D版", "絵コンテ・テキストCG指示欄 2/2", WC_CUTS[3:], 5, 5)

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>飯田まちづくり電力 戸建てCM テキストCG 絵コンテ指示書（A4縦）</title>
<style>
  :root {{
    --font-sans: "BIZ UDPGothic", "Yu Gothic UI", "Hiragino Sans", sans-serif;
    --ink-primary: #1A1D21;
    --ink-secondary: #4B5563;
    --ink-muted: #6B7280;
    --bg-page: #FFFFFF;
    --bg-tint: #F4F6F8;
    --border-strong: #1B365D;
    --border-mid: #94A3B8;
    --border-subtle: #CBD5E1;
    --brand-primary: #1B365D;
    --accent-alert: #B8292F;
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
    line-height: 1.45;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .page {{
    width: 210mm;
    height: 297mm;
    padding: 13mm 13mm 11mm 13mm;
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

  /* ===== PAGE 1: COVER & CATALOG ===== */
  .doc-header {{
    border-bottom: 2px solid var(--brand-primary);
    padding-bottom: 3.5mm;
    margin-bottom: 4mm;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 6mm;
  }}
  .doc-kicker {{
    font-size: 8pt;
    font-weight: 700;
    color: var(--brand-primary);
    letter-spacing: 0.08em;
    margin-bottom: 1mm;
  }}
  .doc-title {{
    font-size: 16.5pt;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.25;
    white-space: nowrap;
  }}
  .doc-meta-box {{
    border: 1px solid var(--border-mid);
    font-size: 8pt;
    border-collapse: collapse;
    flex-shrink: 0;
  }}
  .doc-meta-box th {{
    background: var(--bg-tint);
    color: var(--ink-secondary);
    font-weight: 700;
    padding: 1.2mm 2.5mm;
    border: 1px solid var(--border-mid);
    text-align: left;
    white-space: nowrap;
  }}
  .doc-meta-box td {{
    padding: 1.2mm 3mm;
    border: 1px solid var(--border-mid);
    min-width: 28mm;
    font-variant-numeric: tabular-nums;
  }}

  .guide-strip {{
    background: var(--bg-tint);
    border-left: 3px solid var(--brand-primary);
    padding: 2.5mm 3.5mm;
    margin-bottom: 4.5mm;
    font-size: 8.2pt;
    line-height: 1.5;
    color: var(--ink-primary);
    line-break: strict;
  }}
  .guide-strip strong {{
    color: var(--brand-primary);
  }}

  .sec-h2 {{
    font-size: 10.5pt;
    font-weight: 700;
    color: var(--brand-primary);
    border-left: 3.5px solid var(--brand-primary);
    padding-left: 2.5mm;
    margin-bottom: 2.5mm;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }}
  .sec-h2 .sec-sub {{
    font-size: 7.5pt;
    font-weight: 400;
    color: var(--ink-secondary);
  }}

  .catalog-table {{
    width: 100%;
    border-collapse: collapse;
    table-layout: fixed;
    margin-bottom: 5mm;
  }}
  .catalog-table thead th {{
    background: var(--brand-primary);
    color: #FFFFFF;
    font-size: 7.5pt;
    font-weight: 700;
    padding: 1.5mm 1.8mm;
    text-align: left;
    border: 1px solid var(--brand-primary);
    white-space: nowrap;
  }}
  .catalog-table thead th.th-sep {{
    background: #FFFFFF;
    border-top: none;
    border-bottom: none;
    border-left: 1px solid var(--brand-primary);
    border-right: 1px solid var(--brand-primary);
    padding: 0;
  }}
  .catalog-table tbody td {{
    border: 1px solid var(--border-subtle);
    padding: 1.4mm 1.8mm;
    vertical-align: middle;
    height: 19.5mm;
  }}
  .catalog-table tbody td.col-sep {{
    border-top: none;
    border-bottom: none;
    background: #FFFFFF;
    padding: 0;
  }}
  .catalog-table .col-id {{
    font-size: 9pt;
    font-weight: 700;
    color: var(--brand-primary);
    text-align: center;
    background: var(--bg-tint);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .catalog-table .col-img {{
    text-align: center;
    background: #FFFFFF;
  }}
  .catalog-table .col-img img {{
    max-width: 100%;
    max-height: 12mm;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    margin: 0 auto;
  }}
  .catalog-table .col-img img.img-tall {{
    max-height: 15.5mm;
  }}
  .catalog-table .col-img img.img-compact {{
    max-height: 8.5mm;
  }}
  .catalog-table .col-meta {{
    font-size: 7.2pt;
    line-height: 1.32;
    line-break: strict;
  }}
  .meta-name {{
    font-weight: 700;
    color: var(--ink-primary);
    margin-bottom: 0.6mm;
  }}
  .meta-note {{
    font-size: 6.8pt;
    color: var(--ink-secondary);
  }}

  .global-notes {{
    border: 1px solid var(--border-mid);
    padding: 2.5mm 3.5mm 3mm 3.5mm;
    flex: 1;
    display: flex;
    flex-direction: column;
  }}
  .gn-head {{
    font-size: 8.5pt;
    font-weight: 700;
    color: var(--brand-primary);
    margin-bottom: 1.5mm;
    display: flex;
    justify-content: space-between;
  }}
  .gn-head span.gn-hint {{
    font-size: 7.2pt;
    font-weight: 400;
    color: var(--ink-secondary);
  }}
  .gn-lines {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding-top: 1mm;
  }}
  .gn-line {{
    border-bottom: 1px dashed var(--border-subtle);
    height: 7.2mm;
  }}

  /* ===== PAGES 2-5: STORYBOARD SHEETS ===== */
  .page-head {{
    border-bottom: 2px solid var(--brand-primary);
    padding-bottom: 2.2mm;
    margin-bottom: 4mm;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .ph-left {{
    display: flex;
    align-items: center;
    gap: 3mm;
  }}
  .ver-badge {{
    background: var(--brand-primary);
    color: #FFFFFF;
    font-size: 9pt;
    font-weight: 700;
    padding: 1mm 3mm;
    letter-spacing: 0.04em;
    white-space: nowrap;
  }}
  .ph-title {{
    font-size: 10.8pt;
    font-weight: 700;
    color: var(--ink-primary);
    white-space: nowrap;
  }}
  .ph-right {{
    font-size: 7.3pt;
    color: var(--ink-secondary);
    white-space: nowrap;
  }}

  .cuts-stack {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 3.8mm;
  }}

  .cut-row {{
    display: flex;
    gap: 3.5mm;
    border: 1px solid var(--border-mid);
    padding: 2.6mm;
    height: 80.5mm;
    break-inside: avoid;
    background: #FFFFFF;
    overflow: hidden;
  }}

  .cut-left {{
    width: 90mm;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .cut-meta-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--bg-tint);
    border-left: 3px solid var(--brand-primary);
    padding: 0.8mm 2mm;
    margin-bottom: 1.5mm;
  }}
  .cut-num {{
    font-size: 9.2pt;
    font-weight: 700;
    color: var(--brand-primary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .cut-tc {{
    font-size: 7.1pt;
    color: var(--ink-secondary);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .cut-dur {{
    font-size: 7.8pt;
    font-weight: 700;
    color: var(--ink-primary);
    border: 1px solid var(--border-mid);
    background: #FFFFFF;
    padding: 0.2mm 1.6mm;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}

  .frame-box {{
    width: 90mm;
    height: 50.625mm; /* Exact 16:9 aspect ratio */
    border: 1px solid #64748B;
    overflow: hidden;
    background: #FFFFFF;
    flex-shrink: 0;
  }}
  .frame-box img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}

  .ref-box {{
    margin-top: 1.5mm;
    font-size: 7.1pt;
    line-height: 1.38;
    color: var(--ink-secondary);
  }}
  .ref-line {{
    display: flex;
    gap: 1.5mm;
    align-items: baseline;
    margin-bottom: 0.5mm;
  }}
  .ref-tag {{
    font-size: 6.5pt;
    font-weight: 700;
    color: var(--brand-primary);
    background: var(--bg-tint);
    border: 1px solid var(--border-subtle);
    padding: 0 1.2mm;
    flex-shrink: 0;
    white-space: nowrap;
  }}
  .ref-val {{
    color: var(--ink-primary);
    line-break: strict;
  }}

  .cut-right {{
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    border-left: 1px solid var(--border-subtle);
    padding-left: 3.2mm;
    overflow: hidden;
  }}

  .field-row {{
    display: flex;
    align-items: center;
    gap: 1.8mm;
    margin-bottom: 2mm;
    font-size: 7.8pt;
  }}
  .field-label {{
    font-size: 7.5pt;
    font-weight: 700;
    color: var(--brand-primary);
    flex-shrink: 0;
    white-space: nowrap;
  }}
  .field-label.label-wide {{
    width: 16.5mm;
  }}
  .field-label.label-short {{
    width: 9.5mm;
  }}
  .write-line {{
    flex: 1;
    min-width: 10mm;
    border-bottom: 1.2px solid var(--ink-primary);
    height: 4.5mm;
  }}
  .chk-inline {{
    font-size: 7.3pt;
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    gap: 1mm;
    color: var(--ink-primary);
    flex-shrink: 0;
  }}
  .chk-row {{
    margin-bottom: 1.7mm;
  }}
  .chk-group {{
    display: flex;
    flex-wrap: nowrap;
    gap: 2.2mm;
    font-size: 7.2pt;
    color: var(--ink-primary);
  }}
  .chk {{
    display: inline-flex;
    align-items: center;
    gap: 0.9mm;
    white-space: nowrap;
  }}
  .box {{
    display: inline-block;
    width: 2.9mm;
    height: 2.9mm;
    border: 1px solid var(--ink-primary);
    background: #FFFFFF;
    flex-shrink: 0;
  }}

  .memo-area {{
    flex: 1;
    min-height: 0;
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border-subtle);
    background: #FFFFFF;
    padding: 1.5mm 2mm 1.5mm 2mm;
  }}
  .memo-header {{
    font-size: 6.6pt;
    color: var(--ink-muted);
    margin-bottom: 0.8mm;
    white-space: nowrap;
  }}
  .memo-lines {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .mline {{
    border-bottom: 1px dashed var(--border-subtle);
    flex: 1;
  }}
  .mline:last-child {{
    border-bottom: none;
  }}

  /* ===== FOOTER ===== */
  .page-foot {{
    margin-top: 3.2mm;
    padding-top: 1.8mm;
    border-top: 1px solid var(--border-subtle);
    display: flex;
    justify-content: space-between;
    font-size: 7.2pt;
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

  <!-- PAGE 1: CATALOG & GLOBAL NOTES -->
  <article class="page cover-page">
    <header class="doc-header">
      <div>
        <div class="doc-kicker">IIDA MACHIZUKURI DENRYOKU / TV-CM 30s &amp; 36s</div>
        <h1 class="doc-title">戸建てCM テキストCG 絵コンテ指示書</h1>
      </div>
      <table class="doc-meta-box">
        <tr><th>記入日</th><td>2026 / &nbsp;&nbsp;&nbsp;&nbsp; / &nbsp;&nbsp;&nbsp;&nbsp;</td></tr>
        <tr><th>記入者</th><td></td></tr>
      </table>
    </header>

    <div class="guide-strip">
      <strong>記入方法：</strong>① 下表のテキストCGパーツ番号（<strong>A01〜A11・B01</strong>）から各シーンで使用するものを選びます。② 2〜5頁の<strong>CGなし元絵の上に配置位置を直接記入</strong>し、右欄へ番号・表現・動き・修正内容を書き込んでください。③ 記入後の写真・スキャン・PDFをそのままお送りいただければ即反映します。
    </div>

    <h2 class="sec-h2">
      <span>テキストCGパーツ番号カタログ（全14種）</span>
      <span class="sec-sub">支給公式AI素材（A01〜A11）＋制作追加コピー（B01）</span>
    </h2>

    <table class="catalog-table">
      <colgroup>
        <col style="width: 11mm;">
        <col style="width: 41mm;">
        <col style="width: 38mm;">
        <col style="width: 4mm;">
        <col style="width: 11mm;">
        <col style="width: 41mm;">
        <col style="width: 38mm;">
      </colgroup>
      <thead>
        <tr>
          <th>番号</th>
          <th>実物プレビュー</th>
          <th>表記・備考</th>
          <th class="th-sep"></th>
          <th>番号</th>
          <th>実物プレビュー</th>
          <th>表記・備考</th>
        </tr>
      </thead>
      <tbody>
        {cat_rows}
      </tbody>
    </table>

    <section class="global-notes">
      <div class="gn-head">
        <span>全体共通の指示・要望メモ</span>
        <span class="gn-hint">例：全カット3D立体で統一 ／ A04〜A06は小ラベルなし ／ 新規コピー追加・NA調整 等</span>
      </div>
      <div class="gn-lines">
        <div class="gn-line"></div>
        <div class="gn-line"></div>
        <div class="gn-line"></div>
        <div class="gn-line"></div>
        <div class="gn-line"></div>
        <div class="gn-line"></div>
        <div class="gn-line"></div>
      </div>
    </section>

    <footer class="page-foot">
      <span>飯田まちづくり電力 戸建てCM（30秒／36秒）テキストCG 絵コンテ指示書</span>
      <span class="foot-num">P.1 / 5</span>
    </footer>
  </article>

  {p2}
  {p3}
  {p4}
  {p5}

</body>
</html>
"""


def export_pdf(html_path: Path, pdf_path: Path) -> None:
    browser = EDGE_BIN if EDGE_BIN.exists() else CHROME_BIN
    if not browser.exists():
        raise FileNotFoundError("Neither msedge.exe nor chrome.exe found")
    # Check exclusive file lock before overwriting
    if pdf_path.exists():
        try:
            with open(pdf_path, "ab"):
                pass
        except PermissionError as e:
            raise PermissionError(f"PDF is currently locked/open in another app: {pdf_path}") from e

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
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote HTML: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    export_pdf(OUT_HTML, OUT_PDF)
    render_pdf_pages(OUT_PDF)


if __name__ == "__main__":
    main()

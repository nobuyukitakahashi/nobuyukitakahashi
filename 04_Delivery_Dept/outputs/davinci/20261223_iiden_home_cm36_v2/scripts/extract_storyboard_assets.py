# -*- coding: utf-8 -*-
"""Extract clean raw video frames (no CG) and crisp official AI text-CG thumbnails
for the A4 Portrait Storyboard Instruction Sheet."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
SB_DIR = WORK / "storyboard_a4"
ASSETS_DIR = SB_DIR / "assets"
FRAMES_DIR = ASSETS_DIR / "frames"
CG_DIR = ASSETS_DIR / "cg_parts"
for d in (SB_DIR, ASSETS_DIR, FRAMES_DIR, CG_DIR):
    d.mkdir(parents=True, exist_ok=True)

PDF_AI = WORK / "inspect" / "machizukuri_logo_all.pdf"
SVG_MANIFEST = WORK / "assets_svg" / "manifest_ai_svg.json"

CLAY_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_cut1_proto\clips\dreamina_clay_cut1_v1_raw.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut2_v1_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut4_v1_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut5_v1_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut6_v1_raw.mp4",
}

WC_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_cut1_proto\dreamina_cut1_v2_1080p_30fps_silent.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut2_v2_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut4_v2_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut5_v2_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut6_v2_raw.mp4",
}

# Representative timestamp per cut (matching settled composition from audit boards)
CLAY_TS = {1: 2.50, 2: 2.80, 3: 3.20, 4: 2.80, 5: 2.40, 6: 2.80}
WC_TS = {1: 2.50, 2: 2.80, 3: 3.20, 4: 2.80, 5: 2.40, 6: 2.80}


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{p.stderr}")
    return p.stdout


def extract_raw_frames() -> None:
    for variant, mapping, ts_map in (("clay", CLAY_RAW, CLAY_TS), ("wc", WC_RAW, WC_TS)):
        board = Image.new("RGB", (640 * 3 + 40, 360 * 2 + 90), (245, 246, 248))
        draw = ImageDraw.Draw(board)
        for cut in range(1, 7):
            src = Path(mapping[cut])
            if not src.exists():
                raise FileNotFoundError(f"Missing raw video: {src}")
            # Probe duration so timestamp never exceeds length
            dur = float(run([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(src)
            ]).strip())
            ts = min(ts_map[cut], max(0.3, dur - 0.5))
            out_png = FRAMES_DIR / f"{variant}_cut{cut:02d}_raw.png"
            run([
                "ffmpeg", "-y", "-ss", f"{ts:.3f}", "-i", str(src),
                "-frames:v", "1", "-vf", "scale=1280:720:flags=lanczos", str(out_png)
            ])
            im = Image.open(out_png).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
            r, c = divmod(cut - 1, 3)
            x0, y0 = 10 + c * 650, 35 + r * 395
            draw.text((x0 + 4, y0 - 20), f"{variant.upper()} Cut {cut:02d} (t={ts:.2f}s / dur={dur:.2f}s)", fill=(25, 29, 33))
            board.paste(im, (x0, y0))
        board.save(ASSETS_DIR / f"preview_raw_{variant}_6cuts.png")
        print(f"Extracted 6 raw frames for {variant}")


def trim_white_rgba(im_rgb: Image.Image, pad: int = 8) -> Image.Image:
    arr = np.array(im_rgb, dtype=np.float32)
    dist = 255.0 - np.min(arr, axis=2)
    mask = dist > 18.0
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return im_rgb.convert("RGBA")
    y0, y1 = max(0, int(ys.min()) - pad), min(arr.shape[0], int(ys.max()) + pad + 1)
    x0, x1 = max(0, int(xs.min()) - pad), min(arr.shape[1], int(xs.max()) + pad + 1)
    sub = arr[y0:y1, x0:x1]
    d = 255.0 - np.min(sub, axis=2)
    alpha = np.clip((d / 220.0 - 0.03) / 0.52, 0.0, 1.0)
    a3 = np.maximum(alpha[:, :, None], 1e-4)
    fg = np.clip((sub - 255.0 * (1.0 - a3)) / a3, 0.0, 255.0)
    rgba = np.dstack([fg.astype(np.uint8), (alpha * 255.0).astype(np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def extract_cg_parts() -> None:
    manifest = json.loads(SVG_MANIFEST.read_text(encoding="utf-8"))
    doc = pdfium.PdfDocument(str(PDF_AI))
    page = doc[0]
    W_pt, H_pt = page.get_size()
    scale = 4.0
    pil_full = page.render(scale=scale).to_pil().convert("RGB")
    im_w, im_h = pil_full.size
    sx, sy = im_w / W_pt, im_h / H_pt

    def crop_pt(x0: float, y0: float, x1: float, y1: float) -> Image.Image:
        px0 = max(0, int(x0 * sx) - 10)
        py0 = max(0, int(y0 * sy) - 10)
        px1 = min(im_w, int(x1 * sx) + 10)
        py1 = min(im_h, int(y1 * sy) + 10)
        return trim_white_rgba(pil_full.crop((px0, py0, px1, py1)), pad=10)

    def union_bbox(*keys: str) -> tuple[float, float, float, float]:
        bbs = [manifest[k]["page_bbox"] for k in keys]
        return (
            min(b[0] for b in bbs),
            min(b[1] for b in bbs),
            max(b[2] for b in bbs),
            max(b[3] for b in bbs),
        )

    parts_spec = {
        "A01_ouchi_no_denkidai": manifest["ouchi_no_denkidai"]["page_bbox"],
        "A02_chiiki_de_kashikoku": manifest["chiiki_de_kashikoku"]["page_bbox"],
        "A03_simple_plan": manifest["simple_plan"]["page_bbox"],
        "A04_simple1_kihon0": union_bbox("simple1_label", "simple1_main"),
        "A05_simple2_tsukatta": union_bbox("simple2_label", "simple2_main"),
        "A06_simple3_oneprice": union_bbox("simple3_label", "simple3_main"),
        # The 3 black gothic sub-captions right underneath simple1/2/3 in the AI sheet
        "A07a_keizaiteki": (90.0, 360.0, 195.0, 395.0),
        "A07b_setsuden_kantan": (285.0, 360.0, 465.0, 395.0),
        "A07c_wakariyasui": (555.0, 360.0, 710.0, 395.0),
        "A08_kouji_fuyo": manifest["kouji_fuyo"]["page_bbox"],
        "A09_chisan_chisho": manifest["chisan_chisho"]["page_bbox"],
        "A10_official_logo": manifest["official_logo_ai"]["page_bbox"],
        "A11_tel_number": manifest["tel_number"]["page_bbox"],
    }

    for name, (x0, y0, x1, y1) in parts_spec.items():
        im = crop_pt(x0, y0, x1, y1)
        im.save(CG_DIR / f"{name}.png")
        print(f"  Saved {name}.png ({im.size[0]}x{im.size[1]})")

    # Build B01 ("まずはお問い合わせください") matching current Cut 05 visual style
    b01 = Image.new("RGBA", (920, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(b01)
    fnt = ImageFont.truetype(r"C:\Windows\Fonts\DFPOP1-W9.ttf", 72)
    lines = ["まずはお問い合わせ", "ください"]
    yy = 36
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=fnt)
        tw = bb[2] - bb[0]
        tx = (920 - tw) // 2
        d.text((tx + 4, yy + 4), ln, font=fnt, fill=(32, 102, 102, 150))
        d.text((tx, yy), ln, font=fnt, fill=(55, 176, 176, 255))
        yy += 96
    b01 = trim_white_rgba(Image.alpha_composite(Image.new("RGBA", b01.size, (255, 255, 255, 255)), b01).convert("RGB"), pad=10)
    b01.save(CG_DIR / "B01_otoiawase.png")
    print(f"  Saved B01_otoiawase.png ({b01.size[0]}x{b01.size[1]})")

    # Save contact sheet of all CG parts to verify zero clipping
    names = list(parts_spec.keys()) + ["B01_otoiawase"]
    cols = 3
    rows = (len(names) + cols - 1) // cols
    cw, ch = 460, 150
    sheet = Image.new("RGB", (cols * cw + 20, rows * ch + 20), (248, 249, 250))
    ds = ImageDraw.Draw(sheet)
    for idx, nm in enumerate(names):
        r, c = divmod(idx, cols)
        x0, y0 = 10 + c * cw, 10 + r * ch
        ds.rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + ch - 4], fill=(255, 255, 255), outline=(209, 213, 219))
        ds.text((x0 + 12, y0 + 10), nm, fill=(27, 54, 93))
        im = Image.open(CG_DIR / f"{nm}.png").convert("RGBA")
        im.thumbnail((cw - 40, ch - 48), Image.Resampling.LANCZOS)
        px = x0 + (cw - im.size[0]) // 2
        py = y0 + 34 + (ch - 44 - im.size[1]) // 2
        sheet.paste(im, (px, py), im)
    sheet.save(ASSETS_DIR / "preview_cg_parts_sheet.png")
    print("Saved CG parts preview sheet.")


if __name__ == "__main__":
    extract_raw_frames()
    extract_cg_parts()

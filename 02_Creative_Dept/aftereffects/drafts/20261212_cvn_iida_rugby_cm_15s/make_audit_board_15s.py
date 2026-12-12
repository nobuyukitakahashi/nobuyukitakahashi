# -*- coding: utf-8 -*-
"""Build 4x3 visual audit contact sheet with 90% title-safe cyan guides for 15s CM."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_15s"
IN_DIR = os.path.join(BASE, "audit_frames")
OUT_PNG = os.path.join(BASE, "audit_board_15s.png")

SHOTS = [
    ("01_c1_start_000.png",  "01 | C1 Start / Pre-Hold (0.00s)"),
    ("02_c1_pass_035.png",   "02 | C1 Lens-Pass Motion (0.35s)"),
    ("03_c1_hero_160.png",   "03 | C1 Hero Iida Hanazono (1.60s)"),
    ("04_tr1_wipe_330.png",  "04 | TR1 3D Origami Wipe (3.30s)"),
    ("05_c2_clash_410.png",  "05 | C2 Diagonal Split VS (4.10s)"),
    ("06_c2_lift_560.png",   "06 | C2 Origami Unfold (5.60s)"),
    ("07_c2_orig_660.png",   "07 | C2 Matchup + JS4 Live (6.60s)"),
    ("08_tr2_wipe_890.png",  "08 | TR2 3D Origami Wipe (8.90s)"),
    ("09_c3_cta_970.png",    "09 | C3 Call CTA Entry (9.70s)"),
    ("10_c3_full_1100.png",  "10 | C3 Full CTA + 0800 (11.00s)"),
    ("11_tr3_wipe_1260.png", "11 | TR3 3D Origami Wipe (12.60s)"),
    ("12_c4_hold_1400.png",  "12 | C4 White Logo Hold (14.00s)"),
]

tw, th = 640, 360
pad, hdr = 14, 34
cols, rows = 3, 4
bw = cols * tw + (cols + 1) * pad
bh = rows * (th + hdr) + (rows + 1) * pad
board = Image.new("RGB", (bw, bh), (16, 20, 30))
draw = ImageDraw.Draw(board)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
except Exception:
    font = ImageFont.load_default()

for idx, (fn, label) in enumerate(SHOTS):
    r, c = idx // cols, idx % cols
    x0 = pad + c * (tw + pad)
    y0 = pad + r * (th + hdr + pad)
    p = os.path.join(IN_DIR, fn)
    im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    board.paste(im, (x0, y0 + hdr))
    # 90% title safe dashed cyan box
    sx0, sy0 = x0 + int(tw * 0.05), y0 + hdr + int(th * 0.05)
    sx1, sy1 = x0 + int(tw * 0.95), y0 + hdr + int(th * 0.95)
    for x in range(sx0, sx1, 12):
        draw.line([(x, sy0), (min(x + 6, sx1), sy0)], fill=(0, 220, 255), width=1)
        draw.line([(x, sy1), (min(x + 6, sx1), sy1)], fill=(0, 220, 255), width=1)
    for y in range(sy0, sy1, 12):
        draw.line([(sx0, y), (sx0, min(y + 6, sy1))], fill=(0, 220, 255), width=1)
        draw.line([(sx1, y), (sx1, min(y + 6, sy1))], fill=(0, 220, 255), width=1)
    # Center vertical hairline
    draw.line([(x0 + tw // 2, y0 + hdr), (x0 + tw // 2, y0 + hdr + th)], fill=(255, 100, 180), width=1)
    draw.rectangle([x0, y0 + hdr, x0 + tw, y0 + hdr + th], outline=(80, 92, 115), width=1)
    draw.text((x0 + 4, y0 + 7), label, fill=(235, 242, 255), font=font)

board.save(OUT_PNG)
print("Saved:", OUT_PNG)

# -*- coding: utf-8 -*-
"""Stitch 12 audit PNG frames into a 3x4 visual inspection board with 90% title-safe overlay guide."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_30s"
IN_DIR = os.path.join(BASE, "audit_frames")
OUT_PNG = os.path.join(BASE, "audit_board_30s.png")

SHOTS = [
    ("f01_00_00_cut1_start",     "00.00s | CUT1 Frame0 (Pre-10f Hold)"),
    ("f02_00_45_cut1_slices",    "00.45s | CUT1 3D Photo Slices Lock-In"),
    ("f03_02_60_cut1_hero",      "02.60s | CUT1 Hanazono + Iida Hero"),
    ("f04_05_80_wipe1",          "05.80s | WIPE 1 -> CUT2"),
    ("f05_07_40_cut2_scrum",     "07.40s | CUT2 Iida Scrum Close-Up"),
    ("f06_10_00_cut2_cheer",     "10.00s | CUT2 Local Cheer Ribbon"),
    ("f07_13_20_cut3_matchup",   "13.20s | CUT3 Matchup + Indigo Photo"),
    ("f08_17_20_cut3_lower3rd",  "17.20s | CUT3 3D Origami Lower-Third"),
    ("f09_21_80_cut4_cta",       "21.80s | CUT4 White CTA + Photo Slant"),
    ("f10_24_80_cut4_tvcheer",   "24.80s | CUT4 Phone 0800 + TV Cheer"),
    ("f11_26_80_wipe4",          "26.80s | WIPE 4 -> CUT5"),
    ("f12_28_50_cut5_closing",   "28.50s | CUT5 Pure White Hold (Post-10f)"),
]

tw, th = 640, 360
pad, hdr = 14, 34
cols, rows = 3, 4
board = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + hdr) + (rows + 1) * pad), (18, 22, 32))
draw = ImageDraw.Draw(board)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 18)
except Exception:
    font = ImageFont.load_default()

for idx, (stem, label) in enumerate(SHOTS):
    r, c = idx // cols, idx % cols
    x0 = pad + c * (tw + pad)
    y0 = pad + r * (th + hdr + pad)
    p = os.path.join(IN_DIR, stem + ".png")
    im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    board.paste(im, (x0, y0 + hdr))
    # Draw subtle 90% title-safe dashed-like rectangle (cyan) to verify text margins
    sx0, sy0 = x0 + int(tw * 0.05), y0 + hdr + int(th * 0.05)
    sx1, sy1 = x0 + int(tw * 0.95), y0 + hdr + int(th * 0.95)
    draw.rectangle([sx0, sy0, sx1, sy1], outline=(0, 210, 255), width=1)
    draw.rectangle([x0 - 1, y0 + hdr - 1, x0 + tw, y0 + hdr + th], outline=(80, 92, 115), width=1)
    draw.text((x0 + 4, y0 + 8), label, fill=(240, 246, 255), font=font)

board.save(OUT_PNG)
print("Saved:", OUT_PNG, os.path.getsize(OUT_PNG))

# -*- coding: utf-8 -*-
"""Extract 16 representative body frames directly from rendered Master21s MP4 (offset +90f)
and build 4x4 visual audit contact sheet with 90% title-safe cyan guides."""
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_15s"
DEFAULT_MP4 = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\final_outputs\20261212_cvn_iida_rugby_cm_15s\CVN_Iida_Rugby_CM_15s.mp4"
IN_DIR = os.path.join(BASE, "audit_frames")
OUT_PNG = os.path.join(BASE, "audit_board_15s.png")

FPS_EXACT = 30000.0 / 1001.0
BODY_OFFSET_FRAMES = 90

SHOTS = [
    ("01_c1_portal_000.png",    0.00,  "00.00s | CUT1 Typo-Portal IIDA (Pre-10f)"),
    ("02_c1_slices_045.png",    0.45,  "00.45s | CUT1 5-Slice Assembly Flying"),
    ("03_c1_explode_076.png",   0.76,  "00.76s | CUT1 Lock-In + Color Explode"),
    ("04_c1_sandwich_180.png",  1.80,  "01.80s | CUT1 3-Layer Sandwich + IIDA"),
    ("05_c1_parallax_300.png",  3.00,  "03.00s | CUT1 2.5D Parallax Push-In"),
    ("06_tr1_wipe_330.png",     3.30,  "03.30s | TR1 3D Origami Wipe"),
    ("07_c2_strobe1_358.png",   3.58,  "03.58s | CUT2 Strobe 1 (1回戦)"),
    ("08_c2_strobe2_374.png",   3.74,  "03.74s | CUT2 Strobe 2 (飯田高校/NAGANO)"),
    ("09_c2_strobe3_392.png",   3.92,  "03.92s | CUT2 Strobe 3 (VS/HANAZONO)"),
    ("10_c2_strobe4_412.png",   4.12,  "04.12s | CUT2 Strobe 4 (松山聖陵/EHIME)"),
    ("11_c2_clash_485.png",     4.85,  "04.85s | CUT2 Center Cutout x Matchup"),
    ("12_c2_origami_660.png",   6.60,  "06.60s | CUT2 3D Origami Lower-Third"),
    ("13_tr2_wipe_890.png",     8.90,  "08.90s | TR2 3D Origami Wipe"),
    ("14_c3_cta_985.png",       9.85,  "09.85s | CUT3 Full-Wide Photo + Center CTA"),
    ("15_c3_full_1120.png",    11.20,  "11.20s | CUT3 Full-Wide Photo + 0800 Full"),
    ("16_c4_hold_1400.png",    14.00,  "14.00s | CUT4 Pure White Hold (Post-10f)"),
]


def extract_body_frames(mp4_path):
    os.makedirs(IN_DIR, exist_ok=True)
    for fn in os.listdir(IN_DIR):
        if fn.startswith("_bodysel_") and fn.endswith(".png"):
            os.remove(os.path.join(IN_DIR, fn))
    frame_pairs = []
    for fn, t_sec, label in SHOTS:
        fidx = BODY_OFFSET_FRAMES + int(round(t_sec * FPS_EXACT))
        frame_pairs.append((fidx, fn, label))
    sorted_pairs = sorted(frame_pairs, key=lambda x: x[0])
    expr = "+".join([f"eq(n\\,{fidx})" for fidx, _, _ in sorted_pairs])
    tmp_pat = os.path.join(IN_DIR, "_bodysel_%04d.png")
    cmd = ["ffmpeg", "-y", "-i", mp4_path, "-vf", f"select='{expr}'", "-vsync", "0", tmp_pat]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg select failed: {p.stderr}")
    for i, (fidx, fn, _) in enumerate(sorted_pairs, start=1):
        src = os.path.join(IN_DIR, f"_bodysel_{i:04d}.png")
        dst = os.path.join(IN_DIR, fn)
        if not os.path.exists(src):
            raise RuntimeError(f"Missing extracted frame {src} for frame {fidx} ({fn})")
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(src, dst)


def main():
    mp4 = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MP4
    extract_body_frames(mp4)

    tw, th = 640, 360
    pad, hdr = 14, 34
    cols, rows = 4, 4
    bw = cols * tw + (cols + 1) * pad
    bh = rows * (th + hdr) + (rows + 1) * pad
    board = Image.new("RGB", (bw, bh), (16, 20, 30))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 16)
    except Exception:
        font = ImageFont.load_default()

    for idx, (fn, _, label) in enumerate(SHOTS):
        r, c = idx // cols, idx % cols
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + hdr + pad)
        p = os.path.join(IN_DIR, fn)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        board.paste(im, (x0, y0 + hdr))
        sx0, sy0 = x0 + int(tw * 0.05), y0 + hdr + int(th * 0.05)
        sx1, sy1 = x0 + int(tw * 0.95), y0 + hdr + int(th * 0.95)
        draw.rectangle([sx0, sy0, sx1, sy1], outline=(0, 220, 255), width=1)
        draw.rectangle([x0, y0 + hdr, x0 + tw, y0 + hdr + th], outline=(80, 92, 115), width=1)
        draw.text((x0 + 4, y0 + 6), label, fill=(235, 242, 255), font=font)

    board.save(OUT_PNG)
    print("Saved:", OUT_PNG)


if __name__ == "__main__":
    main()

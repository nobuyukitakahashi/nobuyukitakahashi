# -*- coding: utf-8 -*-
"""Build 12-frame visual audit board (with 90% title-safe guide) and run OpenCV QR decode on CUT3 & CUT4."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261224_cvn_jsports_present_cm_15s")
FRAMES_DIR = BASE / "audit_frames"

STAMPS = [
    ("01_cut1_open",       "00.20s | CUT1 Open Impact"),
    ("02_cut1_settled",    "01.40s | CUT1 Collab Lockup"),
    ("03_cut1_late",       "02.80s | CUT1 Hero Hold"),
    ("04_tr1_wipe",        "03.20s | TR1 3D Origami Wipe"),
    ("05_cut2_arrive",     "03.55s | CUT2 All-5 Pop-In"),
    ("06_cut2_all5_mid",   "05.00s | CUT2 All-5 Grouped Hero"),
    ("07_cut2_all5_late",  "06.80s | CUT2 All-5 Push-In"),
    ("08_tr2_wipe",        "07.30s | TR2 3D Origami Wipe"),
    ("09_cut3_qr_cta",     "09.20s | CUT3 Period + QR CTA"),
    ("10_tr3_wipe",        "12.00s | TR3 3D Origami Wipe"),
    ("11_cut4_end_early",  "12.60s | CUT4 LeftLogo + RightQR"),
    ("12_cut4_hold_14s",   "14.40s | CUT4 Hold (Silent 14-15s)"),
]

COLS, ROWS = 4, 3
TW, TH = 640, 360
PAD = 18
HDR = 30
W_IMG = COLS * TW + (COLS + 1) * PAD
H_IMG = ROWS * (TH + HDR) + (ROWS + 1) * PAD

board = Image.new("RGB", (W_IMG, H_IMG), (16, 22, 38))
draw = ImageDraw.Draw(board)

qr_detector = cv2.QRCodeDetector()
qr_results = {}

for idx, (fname, label) in enumerate(STAMPS):
    p = FRAMES_DIR / f"{fname}.png"
    if not p.exists():
        raise FileNotFoundError(f"Missing frame: {p}")

    # Test QR decoding on CUT 3 and CUT 4 frames directly from rendered 1920x1080 PNG!
    if fname in ("09_cut3_qr_cta", "11_cut4_end_early", "12_cut4_hold_14s"):
        buf = np.fromfile(str(p), dtype=np.uint8)
        cv_img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        data, pts, _ = qr_detector.detectAndDecode(cv_img)
        qr_results[fname] = {"decoded": data, "ok": (data == "https://jsports-present.castvision.net/")}
        print(f"QR CHECK {fname}: {qr_results[fname]}")

    im = Image.open(p).convert("RGB").resize((TW, TH), Image.Resampling.LANCZOS)
    d_im = ImageDraw.Draw(im)
    # 90% title-safe rectangle (5% inset each side)
    mx, my = int(TW * 0.05), int(TH * 0.05)
    d_im.rectangle([mx, my, TW - mx, TH - my], outline=(0, 210, 255), width=1)

    c = idx % COLS
    r = idx // COLS
    x0 = PAD + c * (TW + PAD)
    y0 = PAD + r * (TH + HDR + PAD)
    draw.text((x0 + 4, y0 + 6), label, fill=(225, 238, 255))
    board.paste(im, (x0, y0 + HDR))

out_board = BASE / "audit_board_15s.png"
board.save(out_board, "PNG")

# Compare 11_cut4_end_early vs 12_cut4_hold_14s to confirm rock-solid static hold!
b1 = np.array(Image.open(FRAMES_DIR / "11_cut4_end_early.png").convert("RGB"), dtype=np.float32)
b2 = np.array(Image.open(FRAMES_DIR / "12_cut4_hold_14s.png").convert("RGB"), dtype=np.float32)
hold_mae = float(np.mean(np.abs(b1 - b2)))

summary = {
    "audit_board": str(out_board),
    "qr_decode_checks": qr_results,
    "cut4_static_hold_mae": round(hold_mae, 6),
    "cut4_static_hold_pass": (hold_mae < 0.01),
}
(BASE / "visual_audit_report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))

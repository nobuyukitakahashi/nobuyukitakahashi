import os
import sys
import subprocess
from PIL import Image, ImageDraw, ImageFont

SHOTS = [
    (0.85,  "f01_cut1_intro_0085.png", "01 | CUT1 Intro (0.85s)"),
    (3.20,  "f02_cut1_hero_0320.png",  "02 | CUT1 Hero (3.20s)"),
    (6.95,  "f03_cut2_clash_0695.png", "03 | CUT2 Clash (6.95s)"),
    (10.50, "f04_cut2_full_1050.png",  "04 | CUT2 Full (10.50s)"),
    (14.50, "f05_cut3_flow_1450.png",  "05 | CUT3 Flow (14.50s)"),
    (18.00, "f06_cut3_full_1800.png",  "06 | CUT3 Full (18.00s)"),
    (22.80, "f07_cut4_ui_2280.png",    "07 | CUT4 UI (22.80s)"),
    (25.50, "f08_cut4_full_2550.png",  "08 | CUT4 Full (25.50s)"),
    (28.50, "f09_cut5_logo_2850.png",  "09 | CUT5 Logo Hold (28.50s)"),
]

def draw_dashed_rect(draw, box, color, width=2, dash=12):
    x0, y0, x1, y1 = box
    for x in range(x0, x1, dash * 2):
        draw.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        draw.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
    for y in range(y0, y1, dash * 2):
        draw.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        draw.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)

def main():
    if len(sys.argv) < 4:
        print("Usage: python make_audit_board.py <input_mp4> <out_frames_dir> <out_board_png>")
        sys.exit(1)

    mp4_path = sys.argv[1]
    frames_dir = sys.argv[2]
    board_path = sys.argv[3]
    os.makedirs(frames_dir, exist_ok=True)

    cell_w, cell_h = 960, 540
    header_h = 36
    pad = 12
    board_w = pad + 3 * (cell_w + pad)
    board_h = pad + 3 * (cell_h + header_h + pad)
    board = Image.new("RGB", (board_w, board_h), (18, 22, 30))
    bdraw = ImageDraw.Draw(board)

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    for idx, (t_sec, fname, label) in enumerate(SHOTS):
        out_png = os.path.join(frames_dir, fname)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{t_sec:.3f}",
            "-i", mp4_path,
            "-frames:v", "1",
            "-q:v", "2",
            out_png
        ]
        subprocess.run(cmd, check=True)
        img = Image.open(out_png).convert("RGB")
        # Resize to cell size and overlay 90% title safe guide (5% margin) + center crosshair
        thumb = img.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        tdraw = ImageDraw.Draw(thumb)
        mx = int(cell_w * 0.05)  # 48px -> corresponds to 96px on 1920
        my = int(cell_h * 0.05)  # 27px -> corresponds to 54px on 1080
        draw_dashed_rect(tdraw, (mx, my, cell_w - mx, cell_h - my), (0, 235, 255), width=2, dash=10)
        # Subtle center vertical guide
        tdraw.line([(cell_w // 2, 0), (cell_w // 2, cell_h)], fill=(255, 80, 180), width=1)

        r, c = divmod(idx, 3)
        x = pad + c * (cell_w + pad)
        y = pad + r * (cell_h + header_h + pad)
        bdraw.rectangle([x, y, x + cell_w, y + header_h], fill=(32, 38, 52))
        bdraw.text((x + 12, y + 6), label + "  [Cyan: 90% Title Safe]", fill=(240, 246, 255), font=font)
        board.paste(thumb, (x, y + header_h))

    board.save(board_path, optimize=True)
    print(f"OK: saved {len(SHOTS)} frames and board -> {board_path}")

if __name__ == "__main__":
    main()

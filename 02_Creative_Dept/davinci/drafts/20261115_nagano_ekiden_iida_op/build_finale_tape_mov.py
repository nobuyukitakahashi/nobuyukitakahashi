import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
M2_PATH = r"E:\2026-11-15_第75回長野県縦断駅伝競走\【同録】第75回長野県縦断駅伝競走②.MXF"
OUT_MOV = os.path.join(PROJ_DIR, "graphics_mov", "v1_finale_tape_slowfreeze.mov")
GFX_END_CARD1 = os.path.join(PROJ_DIR, "graphics", "end_card1.png")
PREVIEW_BOARD = os.path.join(PROJ_DIR, "finale_tape_superslow_preview_v5.jpg")

W, H = 1920, 1080
CW, CH = 1372, 772       # 1.40x clean crop (removes broadcast telops & halves optical-flow pixel count!)
FPS_STR = "30000/1001"
TOTAL_FRAMES = 300       # 10.01s @ 29.97fps (exact match to 21a clip)
SLOW_FRAMES = 195        # 0.00s -> 6.51s SUPER SLOW MOTION (~0.11x speed = 9x slower!)
FREEZE_FRAMES = TOTAL_FRAMES - SLOW_FRAMES  # 6.51s -> 10.01s (3.50s) crisp freeze at tape break

# Compute exact crop origin on 1920x1080 for cx=0.495, cy=0.585
CX0 = int(round(1920 * 0.495 - CW / 2))
CY0 = int(round(1080 * 0.585 - CH / 2))
CX0 = max(0, min(1920 - CW, CX0))
CY0 = max(0, min(1080 - CH, CY0))

print(f"Step 1: Extracting 59.94p clean crop ({CW}x{CH} at {CX0},{CY0}) + Optical Flow (MCI+OBMC EPZS) 179.82fps...")
cmd_in = [
    "ffmpeg", "-hide_banner", "-loglevel", "error",
    "-ss", "2524.0", "-i", M2_PATH,
    "-ss", "2.85", "-t", "0.85",
    "-vf", (
        f"bwdif=mode=1,"
        f"scale=1920:1080:flags=lanczos,"
        f"crop={CW}:{CH}:{CX0}:{CY0},"
        f"minterpolate=fps=180000/1001:mi_mode=mci:mc_mode=obmc:me_mode=bidir:me=epzs:vsbmc=0:scd=none"
    ),
    "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"
]
raw = subprocess.check_output(cmd_in)
frame_bytes = CW * CH * 3
n_src = len(raw) // frame_bytes
frames_180p = np.frombuffer(raw[:n_src * frame_bytes], dtype=np.uint8).reshape((n_src, CH, CW, 3))
print(f"Generated {n_src} optical-flow 179.82fps frames ({CW}x{CH}).")

# 2526.85s -> index 0; 2527.60s (verified tape break) -> +0.75s -> index ~135
START_IDX = 3
FREEZE_IDX = min(135, n_src - 1)
SPAN = FREEZE_IDX - START_IDX
print(f"Super slow-motion range: 180p frame #{START_IDX} -> #{FREEZE_IDX} ({SPAN} frames -> {SLOW_FRAMES} out frames, ~{SPAN/179.82/(SLOW_FRAMES/29.97):.3f}x real speed)")

def upscale_zoom(frame_rgb, rel_zoom):
    im = Image.fromarray(frame_rgb)
    if rel_zoom <= 1.0005:
        return np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), dtype=np.uint8)
    nw = CW / rel_zoom
    nh = CH / rel_zoom
    x0 = (CW - nw) / 2.0
    y0 = (CH - nh) / 2.0
    cropped = im.crop((x0, y0, x0 + nw, y0 + nh)).resize((W, H), Image.Resampling.LANCZOS)
    return np.asarray(cropped, dtype=np.uint8)

os.makedirs(os.path.dirname(OUT_MOV), exist_ok=True)
cmd_out = [
    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
    "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", FPS_STR, "-i", "pipe:0",
    "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
    "-r", FPS_STR,
    OUT_MOV
]
proc = subprocess.Popen(cmd_out, stdin=subprocess.PIPE)

REL_ZOOM_END = 1.48 / 1.40  # smooth 1.40x -> 1.48x total zoom
freeze_frame_rgb = upscale_zoom(frames_180p[FREEZE_IDX], REL_ZOOM_END)

sample_frames = {}
sample_indices = [0, 45, 95, 145, 180, 195, 240, 290]

for out_i in range(TOTAL_FRAMES):
    if out_i < SLOW_FRAMES:
        t = out_i / float(SLOW_FRAMES - 1)
        u_time = 1.0 - (1.0 - t) ** 1.35
        f_pos = START_IDX + u_time * SPAN
        i0 = int(np.floor(f_pos))
        i1 = min(FREEZE_IDX, i0 + 1)
        alpha = f_pos - i0
        if alpha < 0.05 or i0 == i1:
            base = frames_180p[i0]
        else:
            base = ((1.0 - alpha) * frames_180p[i0].astype(np.float32) +
                    alpha * frames_180p[i1].astype(np.float32)).astype(np.uint8)
        u_zoom = 1.0 - (1.0 - t) ** 1.8
        rel_zoom = 1.0 + (REL_ZOOM_END - 1.0) * u_zoom
        out_rgb = upscale_zoom(base, rel_zoom)
    else:
        out_rgb = freeze_frame_rgb

    proc.stdin.write(out_rgb.tobytes())
    if out_i in sample_indices:
        sample_frames[out_i] = out_rgb.copy()

proc.stdin.close()
ret = proc.wait()
assert ret == 0, f"ffmpeg ProRes encode failed with code {ret}"
print(f"Successfully created SUPER-SLOW {OUT_MOV} ({os.path.getsize(OUT_MOV)/(1024*1024):.1f} MB)")

# Build 4x2 visual audit preview board WITH end_card1 overlay composited
ov = Image.open(GFX_END_CARD1).convert("RGBA") if os.path.exists(GFX_END_CARD1) else None
cols, rows = 4, 2
tw, th = 400, 225
board = Image.new("RGB", (cols * tw, rows * th), (16, 20, 28))
draw = ImageDraw.Draw(board)
for k, idx in enumerate(sample_indices):
    im = Image.fromarray(sample_frames[idx]).convert("RGBA")
    if ov is not None:
        im = Image.alpha_composite(im, ov)
    im = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    x, y = (k % cols) * tw, (k // cols) * th
    board.paste(im, (x, y))
    sec = idx / (30000.0 / 1001.0)
    tag = "FREEZE!" if idx >= SLOW_FRAMES else "SUPER-SLOW"
    draw.rectangle([x, y, x + 230, y + 22], fill=(0, 0, 0))
    draw.text((x + 5, y + 4), f"F#{idx:03d} ({sec:.2f}s) {tag}", fill=(255, 225, 80))

board.save(PREVIEW_BOARD, quality=90)
print(f"Saved visual preview board: {PREVIEW_BOARD}")

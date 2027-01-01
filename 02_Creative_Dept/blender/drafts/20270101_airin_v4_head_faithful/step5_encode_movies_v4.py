# -*- coding: utf-8 -*-
"""Step 5 (v4): Audit all 464 RGBA PNG frames, encode all 3 delivery video masters
(ProRes 4444 Alpha MOV, WebM VP9 Alpha, H.264 Preview MP4), generate Gate3 12-keyframe sheet,
run verify_render_frame.py --check-halo on 12 keyframes, and write dance_v4_render_audit.json."""
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CLIENT_ANIM = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation"
WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v4_head_faithful"
FRAMES_DIR = os.path.join(CLIENT_ANIM, "frames_rgba_v4")
PATTERN = os.path.join(FRAMES_DIR, "airin_dance_%04d.png")

OUT_PRORES = os.path.join(CLIENT_ANIM, "Airin_Dance_BunBunBun_16x9_Alpha_ProRes4444_v4.mov")
OUT_WEBM   = os.path.join(CLIENT_ANIM, "Airin_Dance_BunBunBun_16x9_Alpha_VP9_v4.webm")
OUT_MP4    = os.path.join(CLIENT_ANIM, "Airin_Dance_BunBunBun_16x9_Preview_v4.mp4")
OUT_SHEET  = os.path.join(CLIENT_ANIM, "Gate3_Airin_Dance_12Keyframes_Sheet_v4.jpg")
OUT_SHEET_WORK = os.path.join(WORK_DIR, "Gate3_Airin_Dance_12Keyframes_Sheet_v4.jpg")
OUT_AUDIT  = os.path.join(CLIENT_ANIM, "dance_v4_render_audit.json")
VERIFY_SCRIPT = r"G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\blender\scripts\verify_render_frame.py"

TOTAL_FRAMES = 464
FPS = 30

# 1. Audit all 464 RGBA PNG frames (alpha border=0, margins, no clipping)
max_border_alpha = 0
min_top, min_bot, min_left, min_right = 9999, 9999, 9999, 9999
missing = []

for f in range(1, TOTAL_FRAMES + 1):
    fp = os.path.join(FRAMES_DIR, f"airin_dance_{f:04d}.png")
    if not os.path.exists(fp):
        missing.append(f)
        continue
    arr = np.array(Image.open(fp))
    assert arr.shape == (1080, 1920, 4), f"Unexpected shape at frame {f}: {arr.shape}"
    a = arr[:, :, 3]
    bmax = int(max(a[0, :].max(), a[-1, :].max(), a[:, 0].max(), a[:, -1].max()))
    if bmax > max_border_alpha:
        max_border_alpha = bmax
    ys, xs = np.where(a > 10)
    if len(xs) > 0:
        min_top = min(min_top, int(ys.min()))
        min_bot = min(min_bot, int(arr.shape[0] - 1 - ys.max()))
        min_left = min(min_left, int(xs.min()))
        min_right = min(min_right, int(arr.shape[1] - 1 - xs.max()))

assert len(missing) == 0, f"Missing frames: {missing[:10]}"
assert max_border_alpha == 0, f"Non-zero border alpha found: {max_border_alpha}"
print(
    f"ALL 464 V4 RGBA FRAMES VERIFIED! border_alpha=0, "
    f"margins=(top:{min_top}, bot:{min_bot}, left:{min_left}, right:{min_right})",
    flush=True,
)

# 2. Encode ProRes 4444 (yuva444p12le Alpha Master)
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS), "-i", PATTERN,
    "-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0",
    "-bits_per_mb", "8000", "-pix_fmt", "yuva444p12le",
    "-movflags", "+faststart", OUT_PRORES
], check=True)
print("ENCODED PRORES 4444 V4:", OUT_PRORES, flush=True)

# 3. Encode WebM VP9 (yuva420p Alpha Master)
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS), "-i", PATTERN,
    "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24",
    "-deadline", "good", "-cpu-used", "3", "-auto-alt-ref", "0",
    "-metadata:s:v:0", "alpha_mode=1", OUT_WEBM
], check=True)
print("ENCODED WEBM VP9 V4:", OUT_WEBM, flush=True)

# 4. Encode Preview MP4 (H.264 on clean neutral studio grey background)
subprocess.run([
    "ffmpeg", "-y",
    "-f", "lavfi", "-i", f"color=c=0xB8B6BE:s=1920x1080:r={FPS}:d={TOTAL_FRAMES/FPS:.4f}",
    "-framerate", str(FPS), "-i", PATTERN,
    "-filter_complex", "[0:v][1:v]overlay=shortest=1:format=auto,format=yuv420p",
    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-movflags", "+faststart", OUT_MP4
], check=True)
print("ENCODED PREVIEW MP4 V4:", OUT_MP4, flush=True)

# 5. Build 12-Keyframe Contact Sheet on checkerboard
BPM = 124.14
FPB = FPS * 60.0 / BPM
key_specs = [
    ("01_B1_IntroWave", 1),
    ("02_B2_WandShine", int(round(5.0 * FPB)) + 1),
    ("03_B2_LeftCheer", int(round(7.0 * FPB)) + 1),
    ("04_B3_Bun1_R", int(round(8.5 * FPB)) + 1),
    ("05_B3_Bun2_L", int(round(9.5 * FPB)) + 1),
    ("06_B3_PreJumpPlie", int(round(11.65 * FPB)) + 1),
    ("07_B4_BloomJumpApex", int(round(12.82 * FPB)) + 1),
    ("08_B5_EyeToEyeSway", int(round(17.5 * FPB)) + 1),
    ("09_B6_Spin360Back", int(round(22.75 * FPB)) + 1),
    ("10_B7_ClimaxHop1", int(round(24.72 * FPB)) + 1),
    ("11_B7_ClimaxHop2", int(round(26.72 * FPB)) + 1),
    ("12_B8_FinaleMagicWink", int(round(29.4 * FPB)) + 1),
]
TW, TH, HDR = 640, 360, 28
sheet = Image.new("RGB", (TW * 4, (TH + HDR) * 3), (30, 32, 38))
draw = ImageDraw.Draw(sheet)
try:
    fnt = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 14)
except Exception:
    fnt = ImageFont.load_default()

cb = np.zeros((TH, TW, 3), dtype=np.uint8)
cell = 16
yy, xx = np.indices((TH, TW))
mask_cb = ((yy // cell) + (xx // cell)) % 2 == 0
cb[mask_cb] = (218, 222, 230)
cb[~mask_cb] = (196, 200, 210)
cb_img = Image.fromarray(cb, mode="RGB")

keyframe_paths = []
for idx, (tag, fr) in enumerate(key_specs):
    fr = max(1, min(TOTAL_FRAMES, fr))
    r, c = idx // 4, idx % 4
    x0, y0 = c * TW, r * (TH + HDR)
    draw.rectangle([x0, y0, x0 + TW, y0 + HDR], fill=(38, 42, 52))
    draw.text((x0 + 8, y0 + 5), f"{tag}_f{fr:04d} (v4)", fill=(240, 244, 255), font=fnt)
    kf_path = os.path.join(FRAMES_DIR, f"airin_dance_{fr:04d}.png")
    keyframe_paths.append(kf_path)
    fg = Image.open(kf_path).convert("RGBA").resize((TW, TH), Image.LANCZOS)
    comp = cb_img.copy()
    comp.paste(fg, (0, 0), fg)
    sheet.paste(comp, (x0, y0 + HDR))

sheet.save(OUT_SHEET, quality=93)
sheet.save(OUT_SHEET_WORK, quality=93)
print("SAVED 12-KEYFRAME SHEET V4:", OUT_SHEET, flush=True)

# 6. Run verify_render_frame.py --check-halo on all 12 keyframes
vf_res = subprocess.run(
    [sys.executable, VERIFY_SCRIPT, *keyframe_paths, "--check-halo"],
    capture_output=True, text=True, check=True
)
print("VERIFY_RENDER_FRAME:", vf_res.stdout.strip(), flush=True)

# 7. Probe all 3 encoded videos with ffprobe
def probe_video(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,profile,pix_fmt,width,height,nb_frames,r_frame_rate,duration:stream_tags=alpha_mode",
        "-of", "json", path
    ], text=True)
    d = json.loads(out)["streams"][0]
    d["size_mb"] = round(os.path.getsize(path) / (1024 * 1024), 2)
    return d

audit = {
    "total_frames": TOTAL_FRAMES,
    "fps": FPS,
    "max_border_alpha": max_border_alpha,
    "min_margins_px": {"top": min_top, "bottom": min_bot, "left": min_left, "right": min_right},
    "verify_render_frame_12kf": vf_res.stdout.strip(),
    "prores_4444_v4": probe_video(OUT_PRORES),
    "webm_vp9_v4": probe_video(OUT_WEBM),
    "preview_mp4_v4": probe_video(OUT_MP4),
    "sheet_v4": OUT_SHEET,
}
with open(OUT_AUDIT, "w", encoding="utf-8") as f:
    json.dump(audit, f, indent=2, ensure_ascii=False)
print("DANCE V4 ENCODE & AUDIT COMPLETE:", json.dumps(audit, ensure_ascii=False), flush=True)

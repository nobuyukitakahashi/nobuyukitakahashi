import os, json, subprocess
from concurrent.futures import ThreadPoolExecutor

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
GFX_DIR  = os.path.join(PROJ_DIR, "graphics")
MOV_DIR  = os.path.join(PROJ_DIR, "graphics_mov")
os.makedirs(MOV_DIR, exist_ok=True)

with open(os.path.join(PROJ_DIR, "master_edl.json"), "r", encoding="utf-8") as f:
    EDL = json.load(f)

FPS = EDL["fps"]

# 1. Encode pure full-frame V1 title movies (title_op.mov & title_end.mov — zero live footage behind!)
title_jobs = []
for c in EDL["clips"]:
    if c["src"] == "title_op":
        title_jobs.append(("title_op", os.path.join(GFX_DIR, "op_title.png"), os.path.join(MOV_DIR, "v1_title_op.mov"), c["dur_frames"], 24, 24))
    elif c["src"] == "title_end":
        title_jobs.append(("title_end", os.path.join(GFX_DIR, "end_next_road.png"), os.path.join(MOV_DIR, "v1_title_end.mov"), c["dur_frames"], 30, 45))

for key, png_path, out_mov, dur_f, fi_f, fo_f in title_jobs:
    fo_start = max(0, dur_f - fo_f)
    vf = f"format=rgb24,fade=t=in:st=0:d={fi_f/FPS:.4f},fade=t=out:st={fo_start/FPS:.4f}:d={fo_f/FPS:.4f},format=yuv420p"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", "30000/1001", "-i", png_path,
        "-frames:v", str(dur_f),
        "-vf", vf,
        "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_mov
    ]
    subprocess.run(cmd, check=True)
    sz = os.path.getsize(out_mov) / (1024 * 1024)
    print(f"  V1 Title {os.path.basename(out_mov)}: {dur_f}f ({sz:.2f} MB)")

# 2. Compute exact V2 overlay runs
v2_runs = []
for c in EDL["clips"]:
    ov = c.get("overlay")
    if not ov:
        continue
    r_start = c["rec_start_frame"]
    r_end = c["rec_end_frame"]
    if ov == "ch_start":
        r_end = min(r_end, r_start + int(round(5.5 * FPS)))
    if ov == "victory_goal":
        r_start = r_start + int(round(18.5 * FPS))
    if ov == "victory_doage":
        r_start = r_start + int(round(2.5 * FPS))
        r_end = r_end - int(round(2.0 * FPS))

    if v2_runs and v2_runs[-1]["overlay"] == ov and v2_runs[-1]["end"] + 2 >= r_start:
        v2_runs[-1]["end"] = r_end
    else:
        v2_runs.append({"overlay": ov, "start": r_start, "end": r_end})

for idx, run in enumerate(v2_runs):
    run["idx"] = idx
    run["dur_frames"] = run["end"] - run["start"] + 1
    run["mov_name"] = f"v2_{idx:02d}_{run['overlay']}.mov"
    run["mov_path"] = os.path.join(MOV_DIR, run["mov_name"])

with open(os.path.join(PROJ_DIR, "v2_runs.json"), "w", encoding="utf-8") as f:
    json.dump(v2_runs, f, ensure_ascii=False, indent=2)

# Clean stale v2_*.mov files so no old index remains
valid_names = {r["mov_name"] for r in v2_runs} | {"v1_title_op.mov", "v1_title_end.mov"}
for fn in os.listdir(MOV_DIR):
    if fn.startswith("v2_") and fn.endswith(".mov") and fn not in valid_names:
        os.remove(os.path.join(MOV_DIR, fn))

def encode_one(run):
    png_path = os.path.join(GFX_DIR, f"{run['overlay']}.png")
    out_mov  = run["mov_path"]
    dur_f    = run["dur_frames"]
    fi_f     = min(12, max(4, dur_f // 8))
    fo_f     = min(12, max(4, dur_f // 8))
    if run["overlay"] == "end_roll":
        fi_f, fo_f = 24, 30
    fo_start = max(0, dur_f - fo_f)

    vf = f"format=rgba,fade=t=in:st=0:d={fi_f/FPS:.4f}:alpha=1,fade=t=out:st={fo_start/FPS:.4f}:d={fo_f/FPS:.4f}:alpha=1,format=argb"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", "30000/1001", "-i", png_path,
        "-frames:v", str(dur_f),
        "-vf", vf,
        "-c:v", "qtrle",
        out_mov
    ]
    subprocess.run(cmd, check=True)
    sz = os.path.getsize(out_mov) / (1024 * 1024)
    return f"{run['mov_name']}: {dur_f}f ({sz:.2f} MB)"

with ThreadPoolExecutor(max_workers=6) as ex:
    for res in ex.map(encode_one, v2_runs):
        print(" ", res)
print(f"Done! Encoded 2 V1 title MOVs + {len(v2_runs)} exact-frame RGBA alpha V2 overlays.")

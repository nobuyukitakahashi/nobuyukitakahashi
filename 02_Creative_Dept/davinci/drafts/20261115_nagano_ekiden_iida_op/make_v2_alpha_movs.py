import os, json, subprocess
from concurrent.futures import ThreadPoolExecutor

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
GFX_DIR  = os.path.join(PROJ_DIR, "graphics")
MOV_DIR  = os.path.join(PROJ_DIR, "graphics_mov")
os.makedirs(MOV_DIR, exist_ok=True)

with open(os.path.join(PROJ_DIR, "master_edl.json"), "r", encoding="utf-8") as f:
    EDL = json.load(f)

FPS = EDL["fps"]

# 1. Encode pure full-frame V1 movies (title_op.mov, v1_end_roll.mov, title_end.mov — zero live footage bleed!)
title_jobs = []
for c in EDL["clips"]:
    if c["src"] == "title_op":
        title_jobs.append(("title_op", os.path.join(GFX_DIR, "op_title.png"), os.path.join(MOV_DIR, "v1_title_op.mov"), c["dur_frames"], 24, 24))
    elif c["src"] == "end_roll":
        title_jobs.append(("end_roll", os.path.join(GFX_DIR, "end_roll.png"), os.path.join(MOV_DIR, "v1_end_roll.mov"), c["dur_frames"], 24, 28))
    elif c["src"] == "title_end":
        title_jobs.append(("title_end", os.path.join(GFX_DIR, "end_next_road.png"), os.path.join(MOV_DIR, "v1_title_end.mov"), c["dur_frames"], 28, 36))
    elif c["src"] == "thanks_cvn":
        title_jobs.append(("thanks_cvn", os.path.join(GFX_DIR, "thanks_cvn.png"), os.path.join(MOV_DIR, "v1_thanks_cvn.mov"), c["dur_frames"], 8, 0))

for key, png_path, out_mov, dur_f, fi_f, fo_f in title_jobs:
    # Add +4 padding frames when fo_f == 0 so DaVinci AppendToTimeline(endFrame=dur_f) never hits source EOF
    enc_f = dur_f + (4 if fo_f == 0 else 0)
    fo_start = max(0, dur_f - fo_f)
    fades = []
    if fi_f > 0:
        fades.append(f"fade=t=in:st=0:d={fi_f/FPS:.4f}")
    if fo_f > 0:
        fades.append(f"fade=t=out:st={fo_start/FPS:.4f}:d={fo_f/FPS:.4f}")
    fade_chain = ("," + ",".join(fades)) if fades else ""
    vf = (
        f"loop=loop={enc_f}:size=1:start=0,fps=30000/1001,"
        f"format=rgb24{fade_chain},"
        f"scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", png_path,
        "-frames:v", str(enc_f),
        "-vf", vf,
        "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-movflags", "+faststart",
        out_mov
    ]
    subprocess.run(cmd, check=True)
    sz = os.path.getsize(out_mov) / (1024 * 1024)
    print(f"  V1 Fullscreen {os.path.basename(out_mov)}: {dur_f}f ({sz:.2f} MB)")

# 2. Compute exact V2 overlay runs synchronized to the EXACT frame of tasuki handoff / cut boundary!
raw_segments = []
for c in EDL["clips"]:
    r_start = c["rec_start_frame"]
    r_end   = c["rec_end_frame"]

    if c.get("overlay_split"):
        ov_before, split_sec, ov_after = c["overlay_split"]
        split_f = r_start + int(round(split_sec * FPS))
        split_f = max(r_start + 4, min(r_end - 4, split_f))
        # Exact frame switch: ov_before ends at split_f - 1, ov_after starts right at split_f!
        if ov_before:
            raw_segments.append({"overlay": ov_before, "start": r_start, "end": split_f - 1})
        if ov_after:
            raw_segments.append({"overlay": ov_after,  "start": split_f, "end": r_end})
        continue

    ov = c.get("overlay")
    if not ov:
        continue

    if ov == "ch_start":
        r_end = min(r_end, r_start + int(round(5.5 * FPS)))
    elif ov == "victory_goal":
        r_start = r_start + int(round(18.5 * FPS))
    elif ov == "victory_doage":
        r_start = r_start + int(round(1.5 * FPS))
        r_end   = r_end - int(round(1.5 * FPS))

    raw_segments.append({"overlay": ov, "start": r_start, "end": r_end})

# Merge contiguous segments that share the exact same overlay key!
v2_runs = []
for seg in raw_segments:
    if v2_runs and v2_runs[-1]["overlay"] == seg["overlay"] and v2_runs[-1]["end"] + 1 >= seg["start"]:
        v2_runs[-1]["end"] = max(v2_runs[-1]["end"], seg["end"])
    else:
        v2_runs.append(dict(seg))

for idx, run in enumerate(v2_runs):
    run["idx"] = idx
    run["dur_frames"] = run["end"] - run["start"] + 1
    run["start_sec"]  = round(run["start"] / FPS, 2)
    run["end_sec"]    = round((run["end"] + 1) / FPS, 2)
    run["mov_name"]   = f"v2_{idx:02d}_{run['overlay']}.mov"
    run["mov_path"]   = os.path.join(MOV_DIR, run["mov_name"])

with open(os.path.join(PROJ_DIR, "v2_runs.json"), "w", encoding="utf-8") as f:
    json.dump(v2_runs, f, ensure_ascii=False, indent=2)

# Clean stale v2_*.mov files while preserving all V1 fullscreen/finale/photo MOVs
valid_names = {r["mov_name"] for r in v2_runs} | {
    "v1_title_op.mov",
    "v1_finale_tape_slowfreeze.mov",
    "v1_team_photo.mov",
    "v1_end_roll.mov",
    "v1_title_end.mov",
    "v1_thanks_cvn.mov",
}
for fn in os.listdir(MOV_DIR):
    if fn.endswith(".mov") and fn not in valid_names:
        os.remove(os.path.join(MOV_DIR, fn))

def encode_one(run):
    png_path = os.path.join(GFX_DIR, f"{run['overlay']}.png")
    out_mov  = run["mov_path"]
    dur_f    = run["dur_frames"]
    # Crisp 5-frame (0.17s) snap fade-in / fade-out so runner nameplate changes feel tight & instantaneous!
    fi_f = min(5, max(2, dur_f // 10))
    fo_f = min(5, max(2, dur_f // 10))
    fo_start = max(0, dur_f - fo_f)

    vf = (
        f"loop=loop={dur_f}:size=1:start=0,fps=30000/1001,"
        f"format=rgba,fade=t=in:st=0:d={fi_f/FPS:.4f}:alpha=1,fade=t=out:st={fo_start/FPS:.4f}:d={fo_f/FPS:.4f}:alpha=1,format=argb"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", png_path,
        "-frames:v", str(dur_f),
        "-vf", vf,
        "-c:v", "qtrle",
        out_mov
    ]
    subprocess.run(cmd, check=True)
    sz = os.path.getsize(out_mov) / (1024 * 1024)
    return f"{run['mov_name']}: {run['start_sec']}s..{run['end_sec']}s ({dur_f}f, {sz:.2f} MB)"

with ThreadPoolExecutor(max_workers=6) as ex:
    for res in ex.map(encode_one, v2_runs):
        print(" ", res)
print(f"Done! Encoded {len(title_jobs)} V1 title/endroll MOVs + {len(v2_runs)} frame-synced RGBA alpha V2 overlays.")

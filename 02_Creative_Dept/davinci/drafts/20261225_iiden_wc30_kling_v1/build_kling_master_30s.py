# -*- coding: utf-8 -*-
"""Assemble the 30.00s Kling AI (v4_5_preview 1080p) watercolor CM master (1920x1080 / 30fps / 900 frames)
with official stacked logo on Cut 6 and existing ElevenLabs Mio master audio (30.000s / -16.5 LUFS).
Also generates 18-frame audit board and Kling vs Dreamina v2 comparison board.
"""
import json
import os
import subprocess
from PIL import Image, ImageDraw

BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_wc30_kling_v1"
CLIP_DIR = os.path.join(BASE, "clips")
CFR_DIR = os.path.join(BASE, "cfr")
os.makedirs(CFR_DIR, exist_ok=True)

DREAMINA_CFR_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\cfr"
LOGO_OVERLAY = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\cut6_official_logo_overlay_1920x1080.png"
AUDIO_MIO = r"G:\マイドライブ\git\nobuyukitakahashi\04_Delivery_Dept\outputs\davinci\20261225_iiden_home_cm30_elevenlabs_mio\飯田まちづくり電力_CM30秒_ElevenLabs_Mio版_完パケ音源_NA音楽入り_48k24b.wav"

OUT_SILENT = os.path.join(BASE, "20261225_iiden_wc30_kling_v1_silent_30s.mp4")
OUT_MASTER = os.path.join(BASE, "20261225_iiden_wc30_kling_v1_master_30s.mp4")
OUT_AUDIT_18 = os.path.join(BASE, "audit_board_kling_v1_6cuts_18frames.png")
OUT_AUDIT_CMP = os.path.join(BASE, "audit_board_kling_v1_vs_dreamina_v2.png")

CUT_PLAN = [
    (1, 5.0, 150, os.path.join(CLIP_DIR, "kling_cut1_raw.mp4")),
    (2, 5.0, 150, os.path.join(CLIP_DIR, "kling_cut2_raw.mp4")),
    (3, 6.0, 180, os.path.join(CLIP_DIR, "kling_cut3_raw.mp4")),
    (4, 5.0, 150, os.path.join(CLIP_DIR, "kling_cut4_raw.mp4")),
    (5, 4.0, 120, os.path.join(CLIP_DIR, "kling_cut5_raw.mp4")),
    (6, 5.0, 150, os.path.join(CLIP_DIR, "kling_cut6_raw.mp4")),
]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def probe_duration(path):
    p = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ])
    return float(p.stdout.strip())


def normalize_cuts():
    cfr_files = []
    for cut, dur, frames, src in CUT_PLAN:
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing clip for cut {cut}: {src}")
        out = os.path.join(CFR_DIR, f"cut{cut}_cfr_30fps.mp4")
        if cut == 6:
            cmd = [
                "ffmpeg", "-y", "-i", src,
                "-loop", "1", "-t", f"{dur:.3f}", "-i", LOGO_OVERLAY,
                "-filter_complex",
                f"[0:v]scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,setpts=PTS-STARTPTS,format=yuv420p[bg];"
                f"[1:v]format=rgba,fade=t=in:st=0.20:d=0.45:alpha=1[lg];"
                f"[bg][lg]overlay=0:0:eof_action=repeat,trim=end_frame={frames},setpts=PTS-STARTPTS[v]",
                "-map", "[v]", "-an",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-r", "30", "-video_track_timescale", "30000", out
            ]
        else:
            cmd = [
                "ffmpeg", "-y", "-i", src,
                "-vf", f"scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p",
                "-an",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-r", "30", "-video_track_timescale", "30000", out
            ]
        run(cmd)
        print(f"Normalized cut {cut}: {out} ({probe_duration(out):.3f}s)")
        cfr_files.append(out)
    return cfr_files


def concat_and_mux(cfr_files):
    list_txt = os.path.join(CFR_DIR, "concat_list.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in cfr_files:
            f.write("file '" + p.replace("'", "'\\''") + "'\n")
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_txt,
        "-c", "copy", "-an", OUT_SILENT
    ])
    run([
        "ffmpeg", "-y", "-i", OUT_SILENT, "-i", AUDIO_MIO,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        OUT_MASTER
    ])
    print("Saved master:", OUT_MASTER)


def extract_frame(video_path, sec, out_png):
    run(["ffmpeg", "-y", "-ss", f"{sec:.3f}", "-i", video_path, "-frames:v", "1", "-q:v", "2", out_png])
    return Image.open(out_png).convert("RGB")


def build_audit_boards(cfr_files):
    tmp_dir = os.path.join(BASE, "_frames_tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    tw, th = 640, 360
    pad, lh = 10, 26

    # 1. 18-frame audit board (6 cuts x 3 frames)
    board = Image.new("RGB", (pad + (tw + pad) * 3, pad + (lh + th + pad) * 6), (242, 240, 236))
    d = ImageDraw.Draw(board)
    for r, ((cut, dur, _, _), cf) in enumerate(zip(CUT_PLAN, cfr_files)):
        times = [0.10, dur * 0.50, max(0.1, dur - 0.12)]
        y0 = pad + r * (lh + th + pad)
        for c, t in enumerate(times):
            x0 = pad + c * (tw + pad)
            fp = os.path.join(tmp_dir, f"c{cut}_{c}.png")
            im = extract_frame(cf, t, fp).resize((tw, th), Image.Resampling.LANCZOS)
            d.text((x0 + 4, y0 + 5), f"Kling Cut {cut} ({dur:.0f}s) - t={t:.2f}s", fill=(25, 25, 25))
            board.paste(im, (x0, y0 + lh))
    board.save(OUT_AUDIT_18)
    print("Saved 18-frame audit board:", OUT_AUDIT_18)

    # 2. Kling v1 vs Dreamina v2 comparison
    cw, ch = 480, 270
    cmp_board = Image.new("RGB", (pad + (cw + pad) * 6, pad + (lh + ch + pad) * 2), (242, 240, 236))
    cd = ImageDraw.Draw(cmp_board)
    for c, ((cut, dur, _, _), cf) in enumerate(zip(CUT_PLAN, cfr_files)):
        t_mid = dur * 0.65 if cut in (1, 3, 4, 5) else dur * 0.50
        x0 = pad + c * (cw + pad)
        fp_k = os.path.join(tmp_dir, f"cmp_k_{cut}.png")
        im_k = extract_frame(cf, t_mid, fp_k).resize((cw, ch), Image.Resampling.LANCZOS)
        cd.text((x0 + 4, pad + 5), f"Kling v4.5 - Cut {cut} ({t_mid:.2f}s)", fill=(120, 40, 20))
        cmp_board.paste(im_k, (x0, pad + lh))

        d_cf = os.path.join(DREAMINA_CFR_DIR, f"cut{cut}_cfr_30fps.mp4")
        if os.path.exists(d_cf):
            fp_d = os.path.join(tmp_dir, f"cmp_d_{cut}.png")
            im_d = extract_frame(d_cf, t_mid, fp_d).resize((cw, ch), Image.Resampling.LANCZOS)
            y1 = pad + (lh + ch + pad)
            cd.text((x0 + 4, y1 + 5), f"Dreamina v2 - Cut {cut} ({t_mid:.2f}s)", fill=(20, 80, 30))
            cmp_board.paste(im_d, (x0, y1 + lh))
    cmp_board.save(OUT_AUDIT_CMP)
    print("Saved comparison board:", OUT_AUDIT_CMP)


def verify_master():
    p = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", OUT_MASTER])
    meta = json.loads(p.stdout)
    eb = run(["ffmpeg", "-i", OUT_MASTER, "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = "\n".join(eb.stderr.splitlines()[-15:])
    print("=== FFPROBE ===")
    print(json.dumps({
        "duration": meta["format"]["duration"],
        "size": meta["format"]["size"],
        "streams": [{k: s.get(k) for k in ("codec_type", "codec_name", "width", "height", "r_frame_rate", "nb_frames", "sample_rate", "channels")} for s in meta["streams"]],
    }, indent=2))
    print("=== EBUR128 ===")
    print(tail)


def main():
    cfr_files = normalize_cuts()
    concat_and_mux(cfr_files)
    build_audit_boards(cfr_files)
    verify_master()


if __name__ == "__main__":
    main()

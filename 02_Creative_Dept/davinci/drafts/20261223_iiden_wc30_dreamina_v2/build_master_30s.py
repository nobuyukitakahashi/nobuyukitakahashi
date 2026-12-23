# -*- coding: utf-8 -*-
"""Assemble the 30.00s Dreamina v2 watercolor CM master (1920x1080 / 30fps / 900 frames)
with official stacked logo on Cut 6 and existing Suno Pro master audio (main 3.0s-33.0s).
Also generates 18-frame audit board and Dreamina v2 vs Flow comparison board.
"""
import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2"
CLIP_DIR = os.path.join(BASE, "clips")
CFR_DIR = os.path.join(BASE, "cfr")
os.makedirs(CFR_DIR, exist_ok=True)

CUT1_V2 = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_cut1_proto\dreamina_cut1_v2_1080p_30fps_silent.mp4"
FLOW_DIR = r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-13_GoogleFlow_CM2案_文字なし動画素材\plan1_watercolor\cuts_exact_30fps"
AUDIO_36S = r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav"
LOGO_MARK = r"G:\マイドライブ\git\antigravity\iiden.co.jp\assets\past_cm_price_b\machiden_logo_1.png"
LOGO_TEXT = r"G:\マイドライブ\git\antigravity\iiden.co.jp\assets\past_cm_price_b\machiden_logo_2.png"

OUT_AUDIO = os.path.join(BASE, "iiden_wc30_suno_main_30s_48k24b.wav")
OUT_LOGO_OVERLAY = os.path.join(BASE, "cut6_official_logo_overlay_1920x1080.png")
OUT_SILENT = os.path.join(BASE, "20261223_iiden_wc30_dreamina_v2_silent_30s.mp4")
OUT_MASTER = os.path.join(BASE, "20261223_iiden_wc30_dreamina_v2_master_30s.mp4")
OUT_AUDIT_18 = os.path.join(BASE, "audit_board_dreamina_v2_6cuts_18frames.png")
OUT_AUDIT_CMP = os.path.join(BASE, "audit_board_dreamina_v2_vs_flow.png")

CUT_PLAN = [
    (1, 5.0, 150, CUT1_V2, "plan1_cut01_clean_5s.mp4"),
    (2, 5.0, 150, os.path.join(CLIP_DIR, "dreamina_cut2_v2_raw.mp4"), "plan1_cut02_clean_5s.mp4"),
    (3, 6.0, 180, os.path.join(CLIP_DIR, "dreamina_cut3_v2_raw.mp4"), "plan1_cut03_clean_6s.mp4"),
    (4, 5.0, 150, os.path.join(CLIP_DIR, "dreamina_cut4_v2_raw.mp4"), "plan1_cut04_clean_5s.mp4"),
    (5, 4.0, 120, os.path.join(CLIP_DIR, "dreamina_cut5_v2_raw.mp4"), "plan1_cut05_clean_4s.mp4"),
    (6, 5.0, 150, os.path.join(CLIP_DIR, "dreamina_cut6_v2_raw.mp4"), "plan1_cut06_clean_5s.mp4"),
]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def build_logo_overlay():
    canvas = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    mark = Image.open(LOGO_MARK).convert("RGBA")
    text = Image.open(LOGO_TEXT).convert("RGBA")

    # Right clean region center approx x=1285 (matching Flow 36s audit board balance)
    cx = 1285
    # Resize mark (roof icon) & text preserving exact aspect ratios
    mw = 360
    mh = int(mark.height * (mw / mark.width))
    mark_r = mark.resize((mw, mh), Image.Resampling.LANCZOS)

    tw = 740
    th = int(text.height * (tw / text.width))
    text_r = text.resize((tw, th), Image.Resampling.LANCZOS)

    total_h = mh + 36 + th
    y0 = (1080 - total_h) // 2 + 10
    canvas.alpha_composite(mark_r, (cx - mw // 2, y0))
    canvas.alpha_composite(text_r, (cx - tw // 2, y0 + mh + 36))
    canvas.save(OUT_LOGO_OVERLAY)
    print("Saved logo overlay:", OUT_LOGO_OVERLAY)


def probe_duration(path):
    p = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ])
    return float(p.stdout.strip())


def normalize_cuts():
    cfr_files = []
    for cut, dur, frames, src, _ in CUT_PLAN:
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing clip for cut {cut}: {src}")
        out = os.path.join(CFR_DIR, f"cut{cut}_cfr_30fps.mp4")
        if cut == 6:
            # Overlay official stacked logo with smooth 0.45s fade-in over Cut 6
            cmd = [
                "ffmpeg", "-y", "-i", src,
                "-loop", "1", "-t", f"{dur:.3f}", "-i", OUT_LOGO_OVERLAY,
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


def extract_audio_30s():
    # Main 30.00s sits at [3.00s, 33.00s] inside the 36s master WAV
    run([
        "ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", AUDIO_36S,
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", OUT_AUDIO
    ])
    print("Extracted 30s master audio:", OUT_AUDIO, f"({probe_duration(OUT_AUDIO):.3f}s)")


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
        "ffmpeg", "-y", "-i", OUT_SILENT, "-i", OUT_AUDIO,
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

    # 1. 18-frame audit board (6 cuts x 3 frames: start, mid, end)
    board = Image.new("RGB", (pad + (tw + pad) * 3, pad + (lh + th + pad) * 6), (242, 240, 236))
    d = ImageDraw.Draw(board)
    for r, ((cut, dur, _, _, _), cf) in enumerate(zip(CUT_PLAN, cfr_files)):
        times = [0.10, dur * 0.50, max(0.1, dur - 0.12)]
        y0 = pad + r * (lh + th + pad)
        for c, t in enumerate(times):
            x0 = pad + c * (tw + pad)
            fp = os.path.join(tmp_dir, f"c{cut}_{c}.png")
            im = extract_frame(cf, t, fp).resize((tw, th), Image.Resampling.LANCZOS)
            d.text((x0 + 4, y0 + 5), f"Cut {cut} ({dur:.0f}s) - t={t:.2f}s", fill=(25, 25, 25))
            board.paste(im, (x0, y0 + lh))
    board.save(OUT_AUDIT_18)
    print("Saved 18-frame audit board:", OUT_AUDIT_18)

    # 2. Dreamina v2 vs Google Flow comparison (6 cuts x 2 rows)
    cw, ch = 480, 270
    cmp_board = Image.new("RGB", (pad + (cw + pad) * 6, pad + (lh + ch + pad) * 2), (242, 240, 236))
    cd = ImageDraw.Draw(cmp_board)
    for c, ((cut, dur, _, _, flow_name), cf) in enumerate(zip(CUT_PLAN, cfr_files)):
        t_mid = dur * 0.65 if cut in (1, 3, 4, 5) else dur * 0.50
        x0 = pad + c * (cw + pad)
        # Row 0: Dreamina v2
        fp_d = os.path.join(tmp_dir, f"cmp_d_{cut}.png")
        im_d = extract_frame(cf, t_mid, fp_d).resize((cw, ch), Image.Resampling.LANCZOS)
        cd.text((x0 + 4, pad + 5), f"Dreamina v2 - Cut {cut} ({t_mid:.2f}s)", fill=(20, 80, 30))
        cmp_board.paste(im_d, (x0, pad + lh))
        # Row 1: Flow
        flow_path = os.path.join(FLOW_DIR, flow_name)
        fp_f = os.path.join(tmp_dir, f"cmp_f_{cut}.png")
        im_f = extract_frame(flow_path, t_mid, fp_f).resize((cw, ch), Image.Resampling.LANCZOS)
        y1 = pad + (lh + ch + pad)
        cd.text((x0 + 4, y1 + 5), f"Google Flow - Cut {cut} ({t_mid:.2f}s)", fill=(40, 40, 120))
        cmp_board.paste(im_f, (x0, y1 + lh))
    cmp_board.save(OUT_AUDIT_CMP)
    print("Saved comparison board:", OUT_AUDIT_CMP)


def verify_master():
    p = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", OUT_MASTER])
    meta = json.loads(p.stdout)
    # Loudness check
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
    build_logo_overlay()
    extract_audio_30s()
    cfr_files = normalize_cuts()
    concat_and_mux(cfr_files)
    build_audit_boards(cfr_files)
    verify_master()


if __name__ == "__main__":
    main()

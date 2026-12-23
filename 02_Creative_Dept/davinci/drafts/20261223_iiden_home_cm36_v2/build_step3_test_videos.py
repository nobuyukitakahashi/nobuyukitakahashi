# -*- coding: utf-8 -*-
"""Build Step 3 test videos for user visual & audio review:
  1. logo_wire_3dcg_transparent.mov (ProRes 4444 RGBA 100% transparent standalone logo animation)
  2. logo_wire_3dcg_preview_checker.mp4 (Checkerboard preview WITH official jingle vocal audio)
  3. test_clay_cut01_02_06_preview.mp4 (15s real Clay BG + high-impact 3DCG + unified 1.00x audio!)
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
SEQ = WORK / "blender_v2" / "seq"
AUDIO = WORK / "audio" / "master_mix_clay_36s_v2.wav"
OUT = WORK / "test_videos"
TMP = WORK / "_tmp_step3"
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

CLAY_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_cut1_proto\clips\dreamina_clay_cut1_v1_raw.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut2_v1_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut6_v1_raw.mp4",
}


def run(cmd: list[str]):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")


def make_checker_png(path: Path):
    im = Image.new("RGB", (1920, 1080), (34, 38, 44))
    d = ImageDraw.Draw(im)
    cell = 32
    for y in range(0, 1080, cell):
        for x in range(0, 1920, cell):
            if ((x // cell) + (y // cell)) % 2 == 0:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(48, 53, 60))
    im.save(path)


def main():
    # 1. Standalone Wire-Growing 3D Logo (ProRes 4444 100% transparent RGBA .mov)
    logo_pat = str(SEQ / "logo_solo" / "f_%04d.png")
    mov_out = OUT / "logo_wire_3dcg_transparent.mov"
    if not (mov_out.exists() and mov_out.stat().st_size > 1_000_000):
        run([
            "ffmpeg", "-y",
            "-framerate", "30", "-start_number", "1", "-i", logo_pat,
            "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
            "-r", "30", str(mov_out),
        ])
    print("Ready transparent ProRes 4444:", mov_out, flush=True)

    # 2. Checkerboard preview MP4 with Cut 06 official jingle vocal (28.0..33.0s)
    chk_png = TMP / "checker_1080p.png"
    make_checker_png(chk_png)
    jingle_wav = TMP / "jingle_5s.wav"
    run(["ffmpeg", "-y", "-ss", "28.0", "-t", "5.0", "-i", str(AUDIO), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(jingle_wav)])
    chk_mp4 = OUT / "logo_wire_3dcg_preview_checker.mp4"
    run([
        "ffmpeg", "-y",
        "-i", str(chk_png),
        "-framerate", "30", "-start_number", "1", "-i", logo_pat,
        "-i", str(jingle_wav),
        "-filter_complex", "[0:v]format=rgba,loop=loop=149:size=1:start=0,setpts=N/30/TB[bg];[1:v]trim=end_frame=150,setpts=PTS-STARTPTS,format=rgba[fg];[bg][fg]overlay=0:0,format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a:0",
        "-t", "5.0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(chk_mp4),
    ])
    print("Saved checkerboard logo preview:", chk_mp4, flush=True)

    # 3. Real Clay BG + 3DCG composite for Cut 01, Cut 02, Cut 06 -> 15s test reel with synced audio!
    cut_clips = []
    cut_auds = []
    aud_windows = {1: (3.0, 5.0), 2: (8.0, 5.0), 6: (28.0, 5.0)}
    for c in (1, 2, 6):
        seq_pat = str(SEQ / f"cut{c:02d}" / "f_%04d.png")
        v_out = TMP / f"comp_cut{c:02d}.mp4"
        run([
            "ffmpeg", "-y",
            "-i", CLAY_RAW[c],
            "-framerate", "30", "-start_number", "1", "-i", seq_pat,
            "-filter_complex",
            "[0:v]scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame=150,setpts=PTS-STARTPTS,format=rgba[bg];"
            "[1:v]trim=end_frame=150,setpts=PTS-STARTPTS,format=rgba[cg];"
            "[bg][cg]overlay=0:0:eof_action=repeat,format=yuv420p[v]",
            "-map", "[v]", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-r", "30", "-video_track_timescale", "30000", str(v_out),
        ])
        cut_clips.append(v_out)
        st, dur = aud_windows[c]
        a_out = TMP / f"aud_cut{c:02d}.wav"
        run(["ffmpeg", "-y", "-ss", str(st), "-t", str(dur), "-i", str(AUDIO), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(a_out)])
        cut_auds.append(a_out)

    # Concat 3 cuts (15s) video & audio
    v_list = TMP / "vlist.txt"
    v_list.write_text("\n".join(f"file '{str(p)}'" for p in cut_clips) + "\n", encoding="utf-8")
    a_list = TMP / "alist.txt"
    a_list.write_text("\n".join(f"file '{str(p)}'" for p in cut_auds) + "\n", encoding="utf-8")

    v_15 = TMP / "v15.mp4"
    a_15 = TMP / "a15.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(v_list), "-c", "copy", str(v_15)])
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(a_list), "-c:a", "pcm_s24le", str(a_15)])

    reel_mp4 = OUT / "test_clay_cut01_02_06_preview.mp4"
    run([
        "ffmpeg", "-y", "-i", str(v_15), "-i", str(a_15),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart", str(reel_mp4),
    ])
    print("Saved 15s real Clay BG test reel:", reel_mp4)


if __name__ == "__main__":
    main()

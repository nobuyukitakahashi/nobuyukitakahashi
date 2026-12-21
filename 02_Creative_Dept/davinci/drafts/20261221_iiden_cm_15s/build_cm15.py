import json
import os
import subprocess
import sys

DRAFT = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261221_iiden_cm_15s"
ASSETS = os.path.join(DRAFT, "assets")
OUT_VIDEO = os.path.join(DRAFT, "20261221_iiden_simpleplan_cm_15s_master.mp4")
OUT_VIDEO_BGM_ONLY = os.path.join(DRAFT, "20261221_iiden_simpleplan_cm_15s_bgm_only.mp4")
OUT_AUDIO = os.path.join(DRAFT, "iiden_cm_15s_master_audio_48k24b.wav")
OUT_AUDIT = os.path.join(DRAFT, "dreamina_audit_board.png")


def run(cmd):
    print("RUN:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print("STDERR:\n", res.stderr[-2000:])
        sys.exit(res.returncode)
    return res


def normalize_cuts():
    # Normalize each Dreamina cut to 1920x1080 24fps CFR yuv420p (video only, crisp)
    specs = [
        ("cut1_raw.mp4", "cut1_cfr.mp4", 5.00),
        ("cut2_raw.mp4", "cut2_cfr.mp4", 5.00),
        ("cut3_raw.mp4", "cut3_cfr.mp4", 3.25),
    ]
    for src, dst, dur in specs:
        run([
            "ffmpeg", "-y",
            "-i", os.path.join(ASSETS, src),
            "-t", f"{dur:.2f}",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=24,format=yuv420p",
            "-an",
            "-c:v", "libx264", "-preset", "slow", "-crf", "14",
            "-r", "24", "-vsync", "cfr",
            os.path.join(ASSETS, dst),
        ])


def build_master_audio():
    # Build 15.00s broadcast audio mix (-16 LUFS, TP <= -1.5 dBTP)
    # 1. Prepare narration tracks (48kHz stereo, subtle EQ & loudness)
    na1 = os.path.join(ASSETS, "na_cut1.wav")
    na2 = os.path.join(ASSETS, "na_cut2.wav")
    na3 = os.path.join(ASSETS, "na_cut3.wav")
    bgm = os.path.join(ASSETS, "bgm_raw.wav")

    na_mix = os.path.join(ASSETS, "na_timeline_15s.wav")
    # Split na3 into part A (0..3.52s) @ 9.60s (with gentle 1.08x -> 3.26s, ends 12.86s)
    # and part B (4.35..5.90s, ~1.55s) @ 13.05s (syncs with endcard logo reveal, ends 14.60s)
    filter_na = (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=85,loudnorm=I=-16:TP=-2:LRA=7,adelay=550|550[a1];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=85,loudnorm=I=-16:TP=-2:LRA=7,adelay=5050|5050[a2];"
        "[2:a]asplit=2[n3a][n3b];"
        "[n3a]atrim=start=0:end=3.55,asetpts=PTS-STARTPTS,atempo=1.08,aresample=48000,aformat=channel_layouts=stereo,highpass=f=85,loudnorm=I=-16:TP=-2:LRA=7,adelay=9600|9600[a3a];"
        "[n3b]atrim=start=4.35:end=5.90,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,highpass=f=85,loudnorm=I=-16:TP=-2:LRA=7,adelay=13050|13050[a3b];"
        "[a1][a2][a3a][a3b]amix=inputs=4:duration=longest:dropout_transition=0:normalize=0,apad=whole_dur=15.0,atrim=0:15.0[na]"
    )
    run([
        "ffmpeg", "-y",
        "-i", na1, "-i", na2, "-i", na3,
        "-filter_complex", filter_na,
        "-map", "[na]",
        "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2",
        na_mix,
    ])

    # 2. Prepare 15s BGM with gentle fade-out & sidechain ducking under narration
    bgm_15 = os.path.join(ASSETS, "bgm_15s_clean.wav")
    run([
        "ffmpeg", "-y",
        "-i", bgm,
        "-t", "15.0",
        "-af", "aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.35,afade=t=out:st=13.5:d=1.5,loudnorm=I=-16:TP=-1.5:LRA=8",
        "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2",
        bgm_15,
    ])

    # 3. Mix ducked BGM (-10dB base + sidechain ducking) with clear Narration, then 2-pass loudnorm to -16 LUFS
    raw_mix = os.path.join(ASSETS, "mix_pre_norm.wav")
    filter_mix = (
        "[0:a]volume=-10dB[bgm_base];"
        "[1:a]asplit=2[na_sc][na_main];"
        "[bgm_base][na_sc]sidechaincompress=threshold=0.03:ratio=4:attack=35:release=320:makeup=1[bgm_duck];"
        "[bgm_duck][na_main]amix=inputs=2:duration=first:normalize=0,atrim=0:15.0[mix]"
    )
    run([
        "ffmpeg", "-y",
        "-i", bgm_15, "-i", na_mix,
        "-filter_complex", filter_mix,
        "-map", "[mix]",
        "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2",
        raw_mix,
    ])

    # Measure loudnorm pass 1
    p1 = subprocess.run(
        ["ffmpeg", "-i", raw_mix, "-af", "loudnorm=I=-16:TP=-1.5:LRA=8:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    stderr = p1.stderr
    jstart = stderr.rfind("{")
    jend = stderr.rfind("}") + 1
    stats = json.loads(stderr[jstart:jend])
    ln_filter = (
        f"loudnorm=I=-16:TP=-1.5:LRA=8:"
        f"measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    run([
        "ffmpeg", "-y",
        "-i", raw_mix,
        "-af", f"{ln_filter},apad=whole_dur=15.0,atrim=0:15.0",
        "-t", "15.0",
        "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2",
        OUT_AUDIO,
    ])


def compose_video():
    c1 = os.path.join(ASSETS, "cut1_cfr.mp4")
    c2 = os.path.join(ASSETS, "cut2_cfr.mp4")
    c3 = os.path.join(ASSETS, "cut3_cfr.mp4")
    ov1 = os.path.join(ASSETS, "overlay_cut1.png")
    ov2 = os.path.join(ASSETS, "overlay_cut2.png")
    ov3 = os.path.join(ASSETS, "overlay_cut3_copy.png")
    endcard = os.path.join(ASSETS, "overlay_endcard.png")
    bgm_15 = os.path.join(ASSETS, "bgm_15s_clean.wav")

    # Timeline:
    # c1 (5.00s) + xfade@4.75 (0.25s) + c2 (5.00s) -> 9.75s
    # + xfade@9.50 (0.25s) + c3 (3.25s) -> 12.75s
    # + xfade@12.35 (0.40s) + endcard (2.65s) -> 15.00s exact!
    # Overlays:
    # ov1: fade in 0.45..0.85, fade out 4.15..4.55
    # ov2: fade in 5.05..5.45, fade out 9.05..9.45
    # ov3: fade in 9.80..10.15, fade out 12.00..12.35
    fc = (
        "[0:v]fps=24,settb=1/24,setpts=PTS-STARTPTS[v0];"
        "[1:v]fps=24,settb=1/24,setpts=PTS-STARTPTS[v1];"
        "[2:v]fps=24,settb=1/24,setpts=PTS-STARTPTS[v2];"
        "[3:v]format=yuv420p,fps=24,settb=1/24,trim=0:2.65,setpts=PTS-STARTPTS[vend];"
        "[v0][v1]xfade=transition=fade:duration=0.25:offset=4.75[v01];"
        "[v01][v2]xfade=transition=fade:duration=0.25:offset=9.50[v012];"
        "[v012][vend]xfade=transition=fade:duration=0.40:offset=12.35[vbase];"
        "[4:v]format=rgba,loop=loop=360:size=1:start=0,fps=24,settb=1/24,trim=0:15.0,setpts=PTS-STARTPTS,"
        "fade=t=in:st=0.45:d=0.40:alpha=1,fade=t=out:st=4.15:d=0.40:alpha=1[o1];"
        "[5:v]format=rgba,loop=loop=360:size=1:start=0,fps=24,settb=1/24,trim=0:15.0,setpts=PTS-STARTPTS,"
        "fade=t=in:st=5.05:d=0.40:alpha=1,fade=t=out:st=9.05:d=0.40:alpha=1[o2];"
        "[6:v]format=rgba,loop=loop=360:size=1:start=0,fps=24,settb=1/24,trim=0:15.0,setpts=PTS-STARTPTS,"
        "fade=t=in:st=9.80:d=0.35:alpha=1,fade=t=out:st=12.00:d=0.35:alpha=1[o3];"
        "[vbase][o1]overlay=0:0:enable='between(t,0.45,4.60)'[vb1];"
        "[vb1][o2]overlay=0:0:enable='between(t,5.05,9.50)'[vb2];"
        "[vb2][o3]overlay=0:0:enable='between(t,9.80,12.40)',format=yuv420p[vout]"
    )

    # Full master (with Narration + BGM)
    run([
        "ffmpeg", "-y",
        "-i", c1, "-i", c2, "-i", c3,
        "-loop", "1", "-t", "2.65", "-i", endcard,
        "-i", ov1, "-i", ov2, "-i", ov3,
        "-i", OUT_AUDIO,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "7:a",
        "-t", "15.0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-preset", "slow", "-crf", "16",
        "-pix_fmt", "yuv420p", "-r", "24", "-vsync", "cfr",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        OUT_VIDEO,
    ])

    # BGM-only version (useful for broadcast/event loop)
    run([
        "ffmpeg", "-y",
        "-i", OUT_VIDEO, "-i", bgm_15,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        OUT_VIDEO_BGM_ONLY,
    ])


def generate_audit_board():
    # Generate 4x3 = 12 frames storyboard audit board across 0..15s (<= 1.5 MiB)
    run([
        "ffmpeg", "-y",
        "-i", OUT_VIDEO,
        "-vf", "fps=12/15,scale=480:270,drawtext=text='%{pts\\:hms}':x=10:y=10:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,tile=4x3",
        "-frames:v", "1",
        OUT_AUDIT,
    ])


if __name__ == "__main__":
    normalize_cuts()
    build_master_audio()
    compose_video()
    generate_audit_board()
    print("Master CM 15s build complete:", OUT_VIDEO)

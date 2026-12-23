# -*- coding: utf-8 -*-
"""Composite animated infographic layers onto raw Paper-Clay and Watercolor
cut clips, assemble exact 30.000s (900f) and 36.000s (1,080f with Head/Tail
3s SMPTE HD colorbar) masters with parent-child narration + ducked BGM,
generate 8-frame & 18-frame visual audit boards, and verify all specs.
"""
from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1")
OVERLAY_DIR = WORK / "overlays"
AUDIO_DIR = WORK / "audio"
CFR_DIR = WORK / "cfr"
OUT_DIR = WORK / "masters"
AUDIT_DIR = WORK / "audit"
TMP_DIR = WORK / "_tmp_build"

for d in (CFR_DIR, OUT_DIR, AUDIT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

CLAY_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_cut1_proto\clips\dreamina_clay_cut1_v1_raw.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut2_v1_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut4_v1_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut5_v1_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut6_v1_raw.mp4",
}

WC_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_cut1_proto\dreamina_cut1_v2_1080p_30fps_silent.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut2_v2_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut4_v2_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut5_v2_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut6_v2_raw.mp4",
}

CUT_DUR_FRAMES = {
    1: (5.0, 150),
    2: (5.0, 150),
    3: (6.0, 180),
    4: (5.0, 150),
    5: (4.0, 120),
    6: (5.0, 150),
}

# Animation schedule per cut: [(layer_id, start_s, fade_dur_s, slide_px)]
ANIM_SCHEDULE = {
    1: [("a", 0.25, 0.38, 18)],
    2: [("a", 0.22, 0.35, 18), ("b", 1.15, 0.38, 18)],
    3: [("a", 0.22, 0.35, 18), ("b", 1.30, 0.38, 18), ("legal", 0.15, 0.25, 0)],
    4: [("head", 0.18, 0.30, 14), ("c1", 0.38, 0.32, 16), ("c2", 1.00, 0.32, 16), ("c3", 1.65, 0.32, 16), ("legal", 0.15, 0.25, 0)],
    5: [("a", 0.20, 0.32, 18), ("b", 1.35, 0.35, 16), ("legal", 0.15, 0.25, 0)],
    6: [("a", 0.20, 0.40, 14), ("b", 0.90, 0.38, 18)],
}

BOARD_POINTS_36S = [
    (1.50, "HEAD COLOR BAR (00.00-03.00 / SILENT)"),
    (5.50, "CUT 01 (03.00-08.00) HOOK"),
    (10.80, "CUT 02 (08.00-13.00) MERIT 1: 0 YEN"),
    (16.20, "CUT 03 (13.00-19.00) MERIT 2: ONE PRICE"),
    (21.80, "CUT 04 (19.00-24.00) MERIT 3: EASY SWITCH"),
    (26.40, "CUT 05 (24.00-28.00) FREE SIMULATION & INQUIRY"),
    (30.80, "CUT 06 (28.00-33.00) OFFICIAL H-LOGO & CTA"),
    (34.50, "TAIL COLOR BAR (33.00-36.00 / SILENT)"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def build_colorbar_3s(out_path: Path) -> None:
    run([
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "smptehdbars=size=1920x1080:rate=30:duration=3.0",
        "-vf", "trim=end_frame=90,setpts=PTS-STARTPTS,format=yuv420p",
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-video_track_timescale", "30000",
        str(out_path),
    ])


def render_cut(style: str, cut: int, src_clip: str) -> Path:
    dur, frames = CUT_DUR_FRAMES[cut]
    layers = ANIM_SCHEDULE[cut]
    out = CFR_DIR / f"{style}_cut{cut:02d}_cfr30.mp4"

    cmd = ["ffmpeg", "-y", "-i", src_clip]
    for lid, _, _, _ in layers:
        ov_path = OVERLAY_DIR / f"{style}_cut{cut:02d}_{lid}.png"
        if not ov_path.exists():
            raise FileNotFoundError(ov_path)
        cmd += ["-i", str(ov_path)]

    f_parts = [
        f"[0:v]scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={frames},setpts=PTS-STARTPTS,format=rgba[v0]"
    ]
    prev_lbl = "v0"
    for idx, (lid, st, fd, dy) in enumerate(layers, start=1):
        in_lbl = f"ov{idx}"
        out_lbl = f"v{idx}"
        f_parts.append(
            f"[{idx}:v]format=rgba,loop=loop={frames-1}:size=1:start=0,setpts=N/30/TB,fade=t=in:st={st:.3f}:d={fd:.3f}:alpha=1[{in_lbl}]"
        )
        if dy > 0:
            y_expr = f"if(lt(t,{st:.3f}),{dy},if(lt(t,{st+fd:.3f}),{dy}*(1-(t-{st:.3f})/{fd:.3f})*(1-(t-{st:.3f})/{fd:.3f}),0))"
            f_parts.append(f"[{prev_lbl}][{in_lbl}]overlay=x=0:y='{y_expr}':eof_action=repeat[{out_lbl}]")
        else:
            f_parts.append(f"[{prev_lbl}][{in_lbl}]overlay=x=0:y=0:eof_action=repeat[{out_lbl}]")
        prev_lbl = out_lbl

    f_parts.append(f"[{prev_lbl}]format=yuv420p[vout]")
    filter_complex = ";".join(f_parts)

    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-video_track_timescale", "30000",
        str(out),
    ]
    run(cmd)
    print(f"Rendered cut: {out.name}", flush=True)
    return out


def measure_audio_segments(mp4_path: Path, tmp_wav: Path) -> dict:
    run([
        "ffmpeg", "-y", "-i", str(mp4_path),
        "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(tmp_wav),
    ])
    with wave.open(str(tmp_wav), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    data = data.reshape(-1, nch)
    dur = len(data) / sr

    def peak_dbfs(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        pk = float(np.max(np.abs(seg))) if len(seg) else 0.0
        return -180.0 if pk <= 1e-9 else round(20.0 * np.log10(pk), 2)

    def rms_dbfs(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        return -180.0 if rms <= 1e-9 else round(20.0 * np.log10(rms), 2)

    return {
        "decoded_audio_duration_sec": round(dur, 4),
        "head_0_to_2_98s_peak_dbfs": peak_dbfs(0.0, 2.98),
        "tail_33_02_to_36s_peak_dbfs": peak_dbfs(33.02, 36.0),
        "main_3_to_33s_rms_dbfs": rms_dbfs(3.0, 33.0),
    }


def parse_ebur128(stderr_text: str) -> dict:
    res = {}
    for line in stderr_text.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                res["integrated_lufs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("LRA:") and "LU" in s:
            try:
                res["lra_lu"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                res["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
    return res


def build_audit_boards(style: str, label: str, mp4_36s: Path, cut_files: list[Path]) -> tuple[Path, Path]:
    # 1. 8-frame 36s broadcast board
    tw, th = 640, 360
    pad, lh, header = 12, 26, 44
    cols, rows = 2, 4
    board = Image.new("RGB", (pad + (tw + pad) * cols, header + pad + (lh + th + pad) * rows), (26, 29, 34))
    d = ImageDraw.Draw(board)
    d.text((pad, 14), f"36.000s Broadcast Master Audit Board - {label} (1920x1080 / 30fps / 1080f)", fill=(242, 242, 242))
    for i, (t, title) in enumerate(BOARD_POINTS_36S):
        r, c = divmod(i, cols)
        x0 = pad + c * (tw + pad)
        y0 = header + pad + r * (lh + th + pad)
        fp = TMP_DIR / f"{style}_36s_f{i}.png"
        run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(mp4_36s), "-frames:v", "1", "-q:v", "2", str(fp)])
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d.text((x0 + 4, y0 + 5), f"t={t:05.2f}s | {title}", fill=(230, 234, 238))
        board.paste(im, (x0, y0 + lh))
    out_8 = AUDIT_DIR / f"audit_board_{style}_36s_8frames.png"
    board.save(out_8)

    # 2. 18-frame motion audit board (6 cuts x start / mid / end)
    tw2, th2 = 640, 360
    pad2, lh2 = 10, 26
    b18 = Image.new("RGB", (pad2 + (tw2 + pad2) * 3, pad2 + (lh2 + th2 + pad2) * 6), (242, 240, 236))
    d2 = ImageDraw.Draw(b18)
    for r, cf in enumerate(cut_files):
        cut = r + 1
        dur, _ = CUT_DUR_FRAMES[cut]
        times = [0.15, dur * 0.55, max(0.2, dur - 0.15)]
        y0 = pad2 + r * (lh2 + th2 + pad2)
        for c, t in enumerate(times):
            x0 = pad2 + c * (tw2 + pad2)
            fp = TMP_DIR / f"{style}_c{cut}_f{c}.png"
            run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(cf), "-frames:v", "1", "-q:v", "2", str(fp)])
            im = Image.open(fp).convert("RGB").resize((tw2, th2), Image.Resampling.LANCZOS)
            d2.text((x0 + 4, y0 + 5), f"{label} Cut {cut:02d} ({dur:.0f}s) - t={t:.2f}s", fill=(25, 25, 25))
            b18.paste(im, (x0, y0 + lh2))
    out_18 = AUDIT_DIR / f"audit_board_{style}_18frames.png"
    b18.save(out_18)
    print(f"Saved audit boards: {out_8.name}, {out_18.name}")
    return out_8, out_18


def build_variant(style: str, label: str, raw_map: dict[int, str], colorbar_3s: Path) -> dict:
    print(f"\n=== Building {label} ({style}) ===")
    cut_files = [render_cut(style, c, raw_map[c]) for c in range(1, 7)]

    # Concat 30s silent
    list_30 = TMP_DIR / f"{style}_concat_30s.txt"
    list_30.write_text("\n".join(f"file '{str(p).replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'" for p in cut_files) + "\n", encoding="utf-8")
    silent_30 = TMP_DIR / f"{style}_silent_30s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_30), "-c", "copy", "-an", str(silent_30)])

    # Concat 36s silent (head bar + 30s + tail bar)
    list_36 = TMP_DIR / f"{style}_concat_36s.txt"
    list_36.write_text("\n".join(f"file '{str(p).replace(chr(39), chr(92)+chr(39))}'" for p in (colorbar_3s, silent_30, colorbar_3s)) + "\n", encoding="utf-8")
    silent_36 = TMP_DIR / f"{style}_silent_36s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_36), "-c", "copy", "-an", str(silent_36)])

    audio_36s = AUDIO_DIR / f"master_mix_{style}_36s.wav"
    audio_30s = TMP_DIR / f"master_mix_{style}_30s.wav"
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(audio_36s), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(audio_30s)])

    # Mux 30s & 36s masters
    mp4_30s = OUT_DIR / f"20261223_iiden_home_{style}_30s_master.mp4"
    mp4_36s = OUT_DIR / f"20261223_iiden_home_{style}_36s_master.mp4"

    for vid, aud, out_mp4 in ((silent_30, audio_30s, mp4_30s), (silent_36, audio_36s, mp4_36s)):
        run([
            "ffmpeg", "-y", "-i", str(vid), "-i", str(aud),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ])
        print(f"Muxed: {out_mp4.name}")

    # Visual audit boards
    b8, b18 = build_audit_boards(style, label, mp4_36s, cut_files)

    # Probe & loudness & head/tail silence verification on 36s master
    ffp = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_36s)])
    meta = json.loads(ffp.stdout)
    eb = run(["ffmpeg", "-i", str(mp4_36s), "-af", "ebur128=peak=true", "-f", "null", "-"])
    eb_info = parse_ebur128(eb.stderr)
    seg_info = measure_audio_segments(mp4_36s, TMP_DIR / f"{style}_decoded_36s.wav")

    # Probe 30s master too
    ffp30 = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_30s)])
    meta30 = json.loads(ffp30.stdout)

    summary = {
        "style": style,
        "label": label,
        "master_36s_mp4": str(mp4_36s),
        "master_30s_mp4": str(mp4_30s),
        "audit_board_8frames": str(b8),
        "audit_board_18frames": str(b18),
        "duration_36s": meta["format"]["duration"],
        "size_bytes_36s": int(meta["format"]["size"]),
        "streams_36s": [
            {k: s.get(k) for k in ("codec_type", "codec_name", "profile", "width", "height", "pix_fmt", "color_space", "color_primaries", "color_transfer", "r_frame_rate", "avg_frame_rate", "nb_frames", "sample_rate", "channels")}
            for s in meta["streams"]
        ],
        "duration_30s": meta30["format"]["duration"],
        "nb_frames_30s": meta30["streams"][0].get("nb_frames"),
        "ebur128_36s": eb_info,
        "audio_segments_36s": seg_info,
    }
    out_json = AUDIT_DIR / f"verify_{style}_36s.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    cb = TMP_DIR / "smptehdbars_3s_1080p30.mp4"
    build_colorbar_3s(cb)
    res_clay = build_variant("clay", "Paper-Clay Residential CM", CLAY_RAW, cb)
    res_wc = build_variant("wc", "Watercolor Residential CM", WC_RAW, cb)
    (AUDIT_DIR / "verify_all_summary.json").write_text(
        json.dumps({"clay": res_clay, "wc": res_wc}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nALL MASTERS & AUDIT BOARDS BUILT SUCCESSFULLY.")


if __name__ == "__main__":
    main()

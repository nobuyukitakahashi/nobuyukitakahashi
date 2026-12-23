# -*- coding: utf-8 -*-
"""v4 Final Muxer & Verifier (Paper-Clay 3DCG CM v4 - Updated S01-S05 Narration)
Reuses the exact verified lossless silent video masters from v3 (zero video re-encoding: -c:v copy)
and muxes the new v4 48kHz broadcast master audio into:
  - 20261223_iiden_home_clay_3dcg_36s_v4_master.mp4 (Broadcast 36.000s / 1080f with SMPTE HD bars & digital silence)
  - 20261223_iiden_home_clay_3dcg_30s_v4_master.mp4 (Web/SNS 30.000s / 900f)
Runs full ffprobe, ebur128 loudness, and head/tail silence verification.
"""
from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
V3_TMP = WORK / "v3_clay_spec" / "_tmp_final_v3"
V4 = WORK / "v4_clay_narration"
AUDIO_DIR = V4 / "audio"
OUT_DIR = V4 / "masters_v4"
AUDIT_DIR = V4 / "audit_v4"
TMP_DIR = V4 / "_tmp_v4"
for d in (OUT_DIR, AUDIT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def measure_audio_segments(mp4_path: Path, tmp_wav: Path) -> dict:
    run(["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav)])
    with wave.open(str(tmp_wav), "rb") as wf:
        sr, nch = wf.getframerate(), wf.getnchannels()
        data = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0).reshape(-1, nch)

    def pk(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        v = float(np.max(np.abs(seg))) if len(seg) else 0.0
        return -180.0 if v <= 1e-9 else round(20.0 * np.log10(v), 2)

    return {
        "decoded_audio_duration_sec": round(len(data) / sr, 4),
        "head_0_to_2_98s_peak_dbfs": pk(0.0, 2.98),
        "tail_33_02_to_36s_peak_dbfs": pk(33.02, 36.0),
        "cut06_logo_27_70_to_33s_peak_dbfs": pk(27.70, 33.0),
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
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                res["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
    return res


def main():
    s30 = V3_TMP / "clay_v3_silent_30s.mp4"
    s36 = V3_TMP / "clay_v3_silent_36s.mp4"
    aud_36 = AUDIO_DIR / "master_mix_clay_36s_v4.wav"
    if not s30.exists() or not s36.exists():
        raise FileNotFoundError(f"Missing v3 silent video masters: {s30}, {s36}")
    if not aud_36.exists():
        raise FileNotFoundError(f"Missing v4 master audio: {aud_36}")

    aud_30 = TMP_DIR / "master_mix_clay_30s_v4.wav"
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(aud_36), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(aud_30)])

    mp4_30 = OUT_DIR / "20261223_iiden_home_clay_3dcg_30s_v4_master.mp4"
    mp4_36 = OUT_DIR / "20261223_iiden_home_clay_3dcg_36s_v4_master.mp4"
    for vid, aud, out_mp4 in ((s30, aud_30, mp4_30), (s36, aud_36, mp4_36)):
        run([
            "ffmpeg", "-y", "-i", str(vid), "-i", str(aud),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart", str(out_mp4),
        ])
        print(f"Muxed FINAL v4: {out_mp4.name}", flush=True)

    ffp36 = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_36)]).stdout)
    ffp30 = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_30)]).stdout)
    eb36 = parse_ebur128(run(["ffmpeg", "-i", str(mp4_36), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr)
    eb30 = parse_ebur128(run(["ffmpeg", "-i", str(mp4_30), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr)
    seg36 = measure_audio_segments(mp4_36, TMP_DIR / "clay_v4_dec36.wav")

    summary = {
        "variant": "clay_3dcg_v4_narration",
        "master_36s_mp4": str(mp4_36),
        "master_30s_mp4": str(mp4_30),
        "duration_36s": ffp36["format"]["duration"],
        "nb_frames_36s": ffp36["streams"][0].get("nb_frames"),
        "video_codec_36s": ffp36["streams"][0].get("codec_name"),
        "audio_codec_36s": ffp36["streams"][1].get("codec_name"),
        "audio_sr_36s": ffp36["streams"][1].get("sample_rate"),
        "duration_30s": ffp30["format"]["duration"],
        "nb_frames_30s": ffp30["streams"][0].get("nb_frames"),
        "ebur128_36s": eb36,
        "ebur128_30s": eb30,
        "audio_segments_36s": seg36,
    }
    sum_p = AUDIT_DIR / "verify_final_v4_summary.json"
    sum_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== FINAL v4 PAPER-CLAY MASTERS COMPLETE ===", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()

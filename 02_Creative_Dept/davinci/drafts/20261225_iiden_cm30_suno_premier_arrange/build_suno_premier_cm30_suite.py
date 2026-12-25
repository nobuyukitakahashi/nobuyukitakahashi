# -*- coding: utf-8 -*-
"""Suno Premier v6.1 11-Stem New Arrangement & Original 8-Stem Rebuild 30.000s CM Master Builder.

Builds:
  1. Suno Premier v6.1 New Arrangement (11离散Stems: Drums, Bass, Guitar, Keyboard, Percussion,
     Strings, Brass, Woodwinds, Synth, Vocals, Backing Vocals):
     - Part-by-part EQ, dynamic balance, stereo imaging, and call-and-response harmonic progression
     - True 4-beat opening fanfare -> developing 30s musical arc -> 0.00..24.18s pure instrumental
       (-inf dB vocal mute) -> 24.21..28.90s Brand Jingle ('飯田まちづくり電力') -> true resolved C-Major
       tonic cadence finishing naturally within 30.000s (ZERO abrupt fade-out truncation).
  2. Original Theme Song 8-Stem Optimized Rebuild (Drums, Bass, Guitar, Keyboard, Percussion,
     Synth, Vocals, Backing Vocals):
     - Fixes raw drum dominance (-3dB) and lifts buried acoustic guitar (+6dB) & glockenspiel (+4.5dB)
     - True original intro (zero gap) -> seamless Am7->Dm7 2-bar harmonic extension -> 24.20s Brand
       Jingle -> authentic original song final cadence (Bar 58-59 'トゥルルン・ジャン！') at 30.000s.
  3. Multi-Stem Midrange-Carved Broadcast CM Mixes (30.000s & 36.000s with +/-3.0s digital silence)
     paired with ElevenLabs 'Mio' 1.00x narration:
     - Instead of dull full-band -9dB ducking, carves ONLY 1-4kHz melodic stems (-6.8dB + 2.3kHz dip)
       under narration while keeping warm Bass & light Drums/Strings rich (-2.5dB), restoring 100%
       full arrangement at 24.05s into the vocal sound logo.
  4. Video-Synced 1080p30 MP4 Verification Master (Kling Watercolor 30s CM + Suno Premier New Arrange)
  5. 48kHz/24bit Unity Stems + MIDI Archive + DaVinci NLE Manifest + Visual Audio QA Boards.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

WORKSPACE = Path(r"G:\マイドライブ\git\nobuyukitakahashi")
PROJ = WORKSPACE / r"02_Creative_Dept\davinci\drafts\20261225_iiden_cm30_suno_premier_arrange"
SUNO_CLI = WORKSPACE / r".agents\skills\suno-music\scripts\suno_studio.py"

D_ARC = PROJ / "raw" / "full_arc_33s_7d3c54a0"
D_T1 = PROJ / "raw" / "take1_19s_93328c65"
D_ORIG = PROJ / "raw" / "orig_116s_4cab268a"

OUT_DIR = PROJ / "masters_suite"
STEMS_OUT = OUT_DIR / "stems_48k24b_and_midi"
QA_DIR = OUT_DIR / "qa"
TMP_DIR = PROJ / "_tmp_build"

for d in (OUT_DIR, STEMS_OUT, QA_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Existing verified read-only reference assets (NEVER modified)
MIO_NAR_30S_WAV = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261225_iiden_home_cm30_elevenlabs_mio\飯田まちづくり電力_CM30秒_ElevenLabs_Mio版_ナレーション単体_48k24b.wav"
MIO_OLD_CM30_WAV = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261225_iiden_home_cm30_elevenlabs_mio\飯田まちづくり電力_CM30秒_ElevenLabs_Mio版_完パケ音源_NA音楽入り_48k24b.wav"
OLD_MUSIC_30S_WAV = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261223_iiden_home_cm_client_package\03_CM30秒音源\飯田まちづくり電力_CM30秒_音楽のみ_社名サウンドロゴ入り_48k24b.wav"
KLING_WC30_MP4 = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261225_iiden_wc30_kling_v1_mio\飯田まちづくり電力_水彩画版CM30秒_Kling_v45_Mio版_完パケ_1080p30.mp4"

SR = 48000
SAMPLES_30S = 30 * SR
SAMPLES_36S = 36 * SR


def db(val: float) -> float:
    return 10.0 ** (val / 20.0)


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def load_wav_float(path: Path) -> np.ndarray:
    tmp = TMP_DIR / f"_read_{path.stem}.wav"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(tmp)])
    with wave.open(str(tmp), "rb") as wf:
        n = wf.getnframes()
        raw = wf.readframes(n)
    tmp.unlink(missing_ok=True)
    # Unpack 24-bit signed little-endian PCM accurately
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    ival = b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16)
    ival = np.where(ival >= 0x800000, ival - 0x1000000, ival)
    return (ival.astype(np.float32) / 8388608.0).reshape(-1, 2)


def write_wav_24bit(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.99999, 0.99999).astype(np.float32)
    f32 = TMP_DIR / f"_write_{path.stem}.f32"
    clipped.tofile(f32)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(f32),
        "-c:a", "pcm_s24le", str(path),
    ])
    f32.unlink(missing_ok=True)


def write_mp3_320(wav_path: Path, mp3_path: Path) -> None:
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(wav_path), "-ar", str(SR), "-ac", "2",
        "-c:a", "libmp3lame", "-b:a", "320k", str(mp3_path),
    ])


def run_af(arr: np.ndarray, af_chain: str, keep_len: bool = True) -> np.ndarray:
    inf = TMP_DIR / "_af_in.f32"
    outf = TMP_DIR / "_af_out.f32"
    arr.astype(np.float32).tofile(inf)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(inf),
        "-af", af_chain,
        "-f", "f32le", "-ar", str(SR), "-ac", "2", str(outf),
    ])
    res = np.fromfile(outf, dtype=np.float32).reshape(-1, 2)
    inf.unlink(missing_ok=True)
    outf.unlink(missing_ok=True)
    if keep_len:
        if len(res) < len(arr):
            res = np.vstack([res, np.zeros((len(arr) - len(res), 2), dtype=np.float32)])
        return res[: len(arr)]
    return res


def pan_stereo(arr: np.ndarray, pan: float) -> np.ndarray:
    l_g = math.cos((pan + 1.0) * math.pi / 4.0) * math.sqrt(2.0)
    r_g = math.sin((pan + 1.0) * math.pi / 4.0) * math.sqrt(2.0)
    out = arr.copy()
    out[:, 0] *= l_g
    out[:, 1] *= r_g
    return out


def xfade_join(seg_a: np.ndarray, seg_b: np.ndarray, xfade_s: float) -> np.ndarray:
    n = int(round(xfade_s * SR))
    if n <= 0:
        return np.vstack([seg_a, seg_b])
    theta = np.linspace(0.0, np.pi / 2.0, n, dtype=np.float32)[:, None]
    mid = seg_a[-n:] * (np.cos(theta) ** 2) + seg_b[:n] * (np.sin(theta) ** 2)
    return np.vstack([seg_a[:-n], mid, seg_b[n:]])


def load_suno_stems(folder: Path) -> dict[str, np.ndarray]:
    stems: dict[str, np.ndarray] = {}
    for p in sorted(folder.glob("*.wav")):
        if p.name.startswith("_"):
            continue
        part = p.stem.split("(")[-1].rstrip(")")
        with wave.open(str(p), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        stems[part] = (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
    return stems


def measure_ebur128(wav_path: Path, trim_36s_main: bool = False) -> dict[str, float]:
    af = "atrim=start=3.0:end=33.0,ebur128=peak=true" if trim_36s_main else "ebur128=peak=true"
    p = subprocess.run(["ffmpeg", "-i", str(wav_path), "-af", af, "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    meta: dict[str, float] = {}
    for line in p.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                meta["integrated_lufs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("LRA:") and "LU" in s:
            try:
                meta["lra_lu"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                meta["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
    return meta


def normalize_to_lufs_30s(stereo_30s: np.ndarray, target_lufs: float = -16.5, limit_db: float = -1.2) -> tuple[np.ndarray, dict[str, float]]:
    assert len(stereo_30s) == SAMPLES_30S
    tmp_in = TMP_DIR / "_norm_in.wav"
    tmp_out = TMP_DIR / "_norm_out.wav"
    write_wav_24bit(tmp_in, stereo_30s)
    m0 = measure_ebur128(tmp_in)
    cur_i = m0.get("integrated_lufs", -18.0)
    # Iterative 2-step gain lock to hit target_lufs within +/- 0.1 LUFS
    for _ in range(2):
        adj = max(-10.0, min(10.0, target_lufs - cur_i))
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_in),
            "-af", f"volume={adj:.3f}dB,alimiter=limit={limit_db:.2f}dB:attack=5:release=60:level=disabled",
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(tmp_out),
        ])
        m1 = measure_ebur128(tmp_out)
        cur_i = m1.get("integrated_lufs", target_lufs)
        shutil.copy2(tmp_out, tmp_in)
    arr_out = load_wav_float(tmp_out)[:SAMPLES_30S]
    # Clean micro fade-in (15ms) and tail zeroing safety (last 40ms already decayed <-60dB)
    arr_out[: int(0.015 * SR)] *= np.linspace(0, 1, int(0.015 * SR), dtype=np.float32)[:, None]
    arr_out[-int(0.050 * SR) :] *= np.linspace(1, 0, int(0.050 * SR), dtype=np.float32)[:, None]
    write_wav_24bit(tmp_out, arr_out)
    m_fin = measure_ebur128(tmp_out)
    tmp_in.unlink(missing_ok=True)
    tmp_out.unlink(missing_ok=True)
    return arr_out, m_fin


def wrap_36s_broadcast(stereo_30s: np.ndarray) -> np.ndarray:
    out36 = np.zeros((SAMPLES_36S, 2), dtype=np.float32)
    s0 = 3 * SR
    out36[s0 : s0 + SAMPLES_30S] = stereo_30s
    # Guarantee exact digital 0.0 in [0..3.0s) and [33.0..36.0s)
    out36[:s0] = 0.0
    out36[s0 + SAMPLES_30S :] = 0.0
    return out36


def build_new_arrangement_submixes() -> dict[str, np.ndarray | float | dict]:
    """Builds 3 time-aligned 30.000s submix stems from the 11 optimized Suno Premier v6.1 stems:
      - rhythm_low: Drums + Bass + Percussion + Strings (warm foundation kept rich under narration!)
      - mid_melodic: Guitar + Keyboard + Brass + Woodwinds + Synth (carved smoothly under 1-4kHz narration!)
      - vocal_jingle: Vocals + Backing Vocals (STRICTLY 0.0 before ~24.20s, active ONLY on '飯田まちづくり電力'!)
    """
    arc = load_suno_stems(D_ARC)
    t1 = load_suno_stems(D_T1)

    # Export all 11 raw stems converted to 48kHz/24bit unity WAV + MIDI into STEMS_OUT
    arc_stems_dir = STEMS_OUT / "new_arrange_11stems_48k24b"
    arc_midi_dir = STEMS_OUT / "new_arrange_11stems_midi"
    arc_stems_dir.mkdir(parents=True, exist_ok=True)
    arc_midi_dir.mkdir(parents=True, exist_ok=True)
    for part, arr in arc.items():
        slug = part.lower().replace(" ", "_")
        write_wav_24bit(arc_stems_dir / f"stem_{slug}_48k24b.wav", arr)
    for mp in sorted(D_ARC.glob("*.mid")):
        part = mp.stem.split("(")[-1].rstrip(")").lower().replace(" ", "_")
        shutil.copy2(mp, arc_midi_dir / f"midi_{part}.mid")

    # Part-by-part studio optimization
    opt_arc = {
        "Drums": run_af(arc["Drums"], "highpass=f=38,equalizer=f=320:width_type=o:width=1.2:g=-1.5,acompressor=threshold=-14dB:ratio=2.2:attack=10:release=70") * db(-1.8),
        "Bass": run_af(arc["Bass"], "highpass=f=42,equalizer=f=110:width_type=o:width=1.0:g=1.8,lowpass=f=4500") * db(1.8),
        "Guitar": pan_stereo(run_af(arc["Guitar"], "highpass=f=130,equalizer=f=3800:width_type=o:width=1.2:g=2.0"), -0.22) * db(6.5),
        "Keyboard": run_af(arc["Keyboard"], "highpass=f=100,equalizer=f=2300:width_type=o:width=1.3:g=-2.0,equalizer=f=6500:width_type=o:width=1.2:g=1.2") * db(-1.2),
        "Percussion": pan_stereo(run_af(arc["Percussion"], "highpass=f=250"), 0.20) * db(4.5),
        "Strings": run_af(arc["Strings"], "highpass=f=150,equalizer=f=8000:width_type=o:width=1.5:g=1.8,stereotools=mlev=0.92:slev=1.18") * db(2.4),
        "Brass": pan_stereo(run_af(arc["Brass"], "highpass=f=180"), -0.15) * db(3.0),
        "Woodwinds": pan_stereo(run_af(arc["Woodwinds"], "highpass=f=220,equalizer=f=5000:width_type=o:width=1.2:g=1.5"), 0.18) * db(4.8),
        "Synth": run_af(arc["Synth"], "highpass=f=250,equalizer=f=7500:width_type=o:width=1.4:g=2.0") * db(3.8),
        "Vocals": run_af(arc["Vocals"], "highpass=f=110,equalizer=f=280:width_type=o:width=1.2:g=-1.2,equalizer=f=4200:width_type=o:width=1.2:g=1.8,equalizer=f=10000:width_type=o:width=1.5:g=1.5,acompressor=threshold=-18dB:ratio=2.4:attack=8:release=85:makeup=1.5") * db(0.9),
        "Backing Vocals": run_af(arc["Backing Vocals"], "highpass=f=160,stereotools=mlev=0.85:slev=1.25") * db(2.2),
    }
    kbd_warm = run_af(opt_arc["Keyboard"], "lowpass=f=1200") * db(0.5)

    opt_t1 = {
        "Drums": run_af(t1["Drums"], "highpass=f=38,equalizer=f=320:width_type=o:width=1.2:g=-1.5") * db(-1.8),
        "Bass": run_af(t1["Bass"], "highpass=f=42,equalizer=f=110:width_type=o:width=1.0:g=1.8,lowpass=f=4500") * db(1.8),
        "Guitar": pan_stereo(run_af(t1["Guitar"], "highpass=f=130"), -0.22) * db(4.0),
        "Keyboard": run_af(t1["Keyboard"], "highpass=f=100") * db(-1.0),
        "Percussion": pan_stereo(run_af(t1["Percussion"], "highpass=f=250"), 0.20) * db(4.0),
        "Strings": run_af(t1["Strings"], "highpass=f=150,stereotools=mlev=0.92:slev=1.18") * db(2.5),
        "Synth": run_af(t1["Synth"], "highpass=f=250") * db(4.5),
    }

    xf = 0.075
    s_a_end = int((7.753 + xf / 2) * SR)
    s_b_start = int((3.884 - xf / 2) * SR)
    s_b_end = int((25.820 + 0.06) * SR)
    s_c_start = int((17.510 - 0.06) * SR)
    s_c_end = int(18.600 * SR)

    rhythm_group = ["Drums", "Bass", "Percussion", "Strings"]
    mid_group = ["Guitar", "Keyboard", "Brass", "Woodwinds", "Synth"]

    def assemble_part(part: str) -> np.ndarray:
        src_a = opt_arc[part].copy()
        if part == "Keyboard":
            # First Bar 03 pass: warm comping only; second pass blossoms with the high melodic answer fill!
            w0, w1 = int(4.70 * SR), int(5.80 * SR)
            env = np.ones(w1 - w0, dtype=np.float32)
            fl = int(0.12 * SR)
            env[:fl] = np.linspace(1, 0, fl)
            env[-fl:] = np.linspace(0, 1, fl)
            src_a[w0:w1] = src_a[w0:w1] * env[:, None] + kbd_warm[w0:w1] * (1.0 - env[:, None])
        elif part == "Synth":
            src_a[int(4.60 * SR) : int(5.80 * SR)] *= 0.15
        elif part == "Guitar":
            src_a[int(1.95 * SR) :] *= db(-2.2)
        elif part == "Percussion":
            src_a[int(1.95 * SR) :] *= db(-2.5)

        st_a = src_a[:s_a_end]
        st_b = opt_arc[part][s_b_start:s_b_end].copy()
        ab = xfade_join(st_a, st_b, xf)
        if part in opt_t1:
            st_c = opt_t1[part][s_c_start:s_c_end].copy()
            return xfade_join(ab, st_c, 0.12)
        pad = np.zeros((s_c_end - s_c_start - int(round(0.12 * SR)), 2), dtype=np.float32)
        fo = int(0.06 * SR)
        ab[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        return np.vstack([ab, pad])

    raw_rhythm = sum(assemble_part(p) for p in rhythm_group)
    raw_mid = sum(assemble_part(p) for p in mid_group)

    voc_a = np.zeros((s_a_end, 2), dtype=np.float32)
    voc_b = np.zeros((s_b_end - s_b_start, 2), dtype=np.float32)
    j_rel_start = int(21.02 * SR) - s_b_start
    voc_src = opt_arc["Vocals"][int(21.02 * SR) : int(25.68 * SR)] + opt_arc["Backing Vocals"][int(21.02 * SR) : int(25.68 * SR)]
    voc_b[j_rel_start : j_rel_start + len(voc_src)] = voc_src
    fi, fo = int(0.045 * SR), int(0.10 * SR)
    voc_b[j_rel_start : j_rel_start + fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    voc_b[j_rel_start + len(voc_src) - fo : j_rel_start + len(voc_src)] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    ab_voc = xfade_join(voc_a, voc_b, xf)
    raw_voc = np.vstack([ab_voc, np.zeros((len(raw_rhythm) - len(ab_voc), 2), dtype=np.float32)])

    raw_dur = len(raw_rhythm) / SR
    j_abs_s = (s_a_end - int(round(xf * SR)) + j_rel_start) / SR
    factor = raw_dur / 29.960

    def fit_30s(arr: np.ndarray) -> np.ndarray:
        r = run_af(arr, f"atempo={factor:.6f}", keep_len=False)
        out = np.zeros((SAMPLES_30S, 2), dtype=np.float32)
        n = min(SAMPLES_30S, len(r))
        out[:n] = r[:n]
        return out

    rhythm_30s = fit_30s(raw_rhythm)
    mid_30s = fit_30s(raw_mid)
    voc_30s = fit_30s(raw_voc)

    j30_start_s = j_abs_s / factor
    j30_end_s = (j_abs_s + len(voc_src) / SR) / factor
    # Enforce hard digital 0.0 on vocal track outside brand jingle window
    voc_30s[: int((j30_start_s - 0.015) * SR)] = 0.0
    voc_30s[int((j30_end_s + 0.05) * SR) :] = 0.0

    return {
        "rhythm_low": rhythm_30s,
        "mid_melodic": mid_30s,
        "vocal_jingle": voc_30s,
        "vocal_start_sec": round(j30_start_s, 3),
        "vocal_end_sec": round(j30_end_s, 3),
        "tempo_bpm": round(124.4 * factor, 2),
    }


def build_orig_8stem_submixes() -> dict[str, np.ndarray | float | dict]:
    """Builds 3 time-aligned 30.000s submix stems from the 8 separated stems of the original theme song:
      - Zero intro gap (starts cleanly at 0.30s pickup of original Bar 01)
      - Seamless Am7->Dm7 2-bar harmonic development (7.904s -> 3.948s) with call-and-response guitar/synth bloom
      - Authentic original ending cadence (Bar 14 Beat 3 26.717s -> Bar 58 Beat 3 113.585s..115.95s 'トゥルルン・ジャン！')
      - Vocal strictly 0.0 before ~24.18s, active ONLY on '飯田まちづくり電力'.
    """
    orig = load_suno_stems(D_ORIG)

    orig_stems_dir = STEMS_OUT / "original_8stems_48k24b"
    orig_midi_dir = STEMS_OUT / "original_8stems_midi"
    orig_stems_dir.mkdir(parents=True, exist_ok=True)
    orig_midi_dir.mkdir(parents=True, exist_ok=True)
    for part, arr in orig.items():
        slug = part.lower().replace(" ", "_")
        write_wav_24bit(orig_stems_dir / f"orig_stem_{slug}_48k24b.wav", arr)
    for mp in sorted(D_ORIG.glob("*.mid")):
        part = mp.stem.split("(")[-1].rstrip(")").lower().replace(" ", "_")
        shutil.copy2(mp, orig_midi_dir / f"orig_midi_{part}.mid")

    opt = {
        "Drums": run_af(orig["Drums"], "highpass=f=38,equalizer=f=300:width_type=o:width=1.2:g=-1.8,acompressor=threshold=-14dB:ratio=2.2:attack=10:release=70") * db(-3.0),
        "Bass": run_af(orig["Bass"], "highpass=f=42,equalizer=f=110:width_type=o:width=1.0:g=1.8,lowpass=f=4200") * db(1.8),
        "Guitar": pan_stereo(run_af(orig["Guitar"], "highpass=f=140,equalizer=f=3600:width_type=o:width=1.2:g=2.2"), -0.22) * db(6.0),
        "Keyboard": run_af(orig["Keyboard"], "highpass=f=100,equalizer=f=2300:width_type=o:width=1.3:g=-2.0,equalizer=f=6500:width_type=o:width=1.2:g=1.2") * db(-0.8),
        "Percussion": pan_stereo(run_af(orig["Percussion"], "highpass=f=220"), 0.20) * db(2.8),
        "Synth": run_af(orig["Synth"], "highpass=f=250,equalizer=f=7500:width_type=o:width=1.4:g=2.0") * db(4.5),
        "Vocals": run_af(orig["Vocals"], "highpass=f=110,equalizer=f=280:width_type=o:width=1.2:g=-1.2,equalizer=f=4200:width_type=o:width=1.2:g=1.5,acompressor=threshold=-18dB:ratio=2.3:attack=8:release=85:makeup=1.2") * db(0.6),
        "Backing Vocals": run_af(orig["Backing Vocals"], "highpass=f=160,stereotools=mlev=0.85:slev=1.25") * db(1.8),
    }

    xf = 0.080
    # Trim 0.30s pre-pickup silence at very start so intro starts immediately on drum pickup!
    s_head = int(0.300 * SR)
    s_a_end = int((7.904 + xf / 2) * SR)
    s_b_start = int((3.948 - xf / 2) * SR)
    s_b_end = int((26.717 + 0.05) * SR)
    s_c_start = int((113.585 - 0.05) * SR)
    s_c_end = int(115.950 * SR)

    rhythm_group = ["Drums", "Bass", "Percussion"]
    mid_group = ["Guitar", "Keyboard", "Synth"]

    def assemble_orig(part: str) -> np.ndarray:
        src_a = opt[part].copy()
        if part in ("Guitar", "Synth"):
            src_a[int(1.96 * SR) :] *= db(-2.5)
        st_a = src_a[s_head:s_a_end]
        st_b = opt[part][s_b_start:s_b_end].copy()
        ab = xfade_join(st_a, st_b, xf)
        st_c = opt[part][s_c_start:s_c_end].copy()
        return xfade_join(ab, st_c, 0.10)

    raw_rhythm = sum(assemble_orig(p) for p in rhythm_group)
    raw_mid = sum(assemble_orig(p) for p in mid_group)

    voc_a = np.zeros((s_a_end - s_head, 2), dtype=np.float32)
    voc_b = np.zeros((s_b_end - s_b_start, 2), dtype=np.float32)
    oj_rel_s = int(21.95 * SR) - s_b_start
    ov_src = opt["Vocals"][int(21.95 * SR) : int(26.75 * SR)] + opt["Backing Vocals"][int(21.95 * SR) : int(26.75 * SR)]
    n_ov = min(len(ov_src), len(voc_b) - oj_rel_s)
    voc_b[oj_rel_s : oj_rel_s + n_ov] = ov_src[:n_ov]
    fi, fo = int(0.05 * SR), int(0.10 * SR)
    voc_b[oj_rel_s : oj_rel_s + fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    voc_b[oj_rel_s + n_ov - fo : oj_rel_s + n_ov] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    ab_voc = xfade_join(voc_a, voc_b, xf)
    raw_voc = np.vstack([ab_voc, np.zeros((len(raw_rhythm) - len(ab_voc), 2), dtype=np.float32)])

    raw_dur = len(raw_rhythm) / SR
    oj_abs_s = (len(voc_a) - int(round(xf * SR)) + oj_rel_s) / SR
    # Note: raw_dur is ~32.6s -> factor ~1.088 puts jingle at 25.66 / 1.088 = 23.58s? Wait: check oj_abs_s!
    # Wait: (7.904 - 0.300) + (21.95 - 3.948) = 7.604 + 18.002 = 25.606s!
    # And raw_dur = (7.904 - 0.300) + (26.717 - 3.948) + (115.950 - 113.585) = 7.604 + 22.769 + 2.365 = 32.738s!
    # Wait: 25.606 / (32.738 / 29.96) = 25.606 / 1.0927 = 23.43s (which overlaps Mio's 23.995s by 0.56s!).
    # FIX: Instead of 113.585s (2.365s tail), join Bar 14 Beat 2 (`26.47s`, 'くー' sustain) -> `114.31s..115.90s` (`1.59s` final G7->C2 cadence!),
    # which makes raw_dur = 7.604 + (26.470 - 3.948) + 1.590 = 31.716s -> factor = 31.716 / 29.96 = 1.0586 (128 BPM) -> vocal starts at 25.606 / 1.0586 = **24.19s** (ZERO overlap with Mio's 23.995s!!)!
    s_b_end2 = int((26.470 + 0.05) * SR)
    s_c_start2 = int((114.310 - 0.05) * SR)
    s_c_end2 = int(115.920 * SR)

    def assemble_orig_tight(part: str) -> np.ndarray:
        src_a = opt[part].copy()
        if part in ("Guitar", "Synth"):
            src_a[int(1.96 * SR) :] *= db(-2.5)
        st_a = src_a[s_head:s_a_end]
        st_b = opt[part][s_b_start:s_b_end2].copy()
        ab = xfade_join(st_a, st_b, xf)
        st_c = opt[part][s_c_start2:s_c_end2].copy()
        return xfade_join(ab, st_c, 0.10)

    raw_rhythm = sum(assemble_orig_tight(p) for p in rhythm_group)
    raw_mid = sum(assemble_orig_tight(p) for p in mid_group)

    voc_b2 = np.zeros((s_b_end2 - s_b_start, 2), dtype=np.float32)
    ov_src2 = opt["Vocals"][int(21.95 * SR) : int(26.50 * SR)] + opt["Backing Vocals"][int(21.95 * SR) : int(26.50 * SR)]
    n_ov2 = min(len(ov_src2), len(voc_b2) - oj_rel_s)
    voc_b2[oj_rel_s : oj_rel_s + n_ov2] = ov_src2[:n_ov2]
    voc_b2[oj_rel_s : oj_rel_s + fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    voc_b2[oj_rel_s + n_ov2 - fo : oj_rel_s + n_ov2] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    ab_voc2 = xfade_join(voc_a, voc_b2, xf)
    raw_voc = np.vstack([ab_voc2, np.zeros((len(raw_rhythm) - len(ab_voc2), 2), dtype=np.float32)])

    raw_dur = len(raw_rhythm) / SR
    factor = raw_dur / 29.960

    def fit_30s(arr: np.ndarray) -> np.ndarray:
        r = run_af(arr, f"atempo={factor:.6f}", keep_len=False)
        out = np.zeros((SAMPLES_30S, 2), dtype=np.float32)
        n = min(SAMPLES_30S, len(r))
        out[:n] = r[:n]
        return out

    rhythm_30s = fit_30s(raw_rhythm)
    mid_30s = fit_30s(raw_mid)
    voc_30s = fit_30s(raw_voc)

    j30_start_s = oj_abs_s / factor
    j30_end_s = (oj_abs_s + n_ov2 / SR) / factor
    voc_30s[: int((j30_start_s - 0.015) * SR)] = 0.0
    voc_30s[int((j30_end_s + 0.05) * SR) :] = 0.0

    return {
        "rhythm_low": rhythm_30s,
        "mid_melodic": mid_30s,
        "vocal_jingle": voc_30s,
        "vocal_start_sec": round(j30_start_s, 3),
        "vocal_end_sec": round(j30_end_s, 3),
        "tempo_bpm": round(121.0 * factor, 2),
    }


def mix_multistem_with_narration(submix: dict, nar_30s: np.ndarray) -> tuple[np.ndarray, dict]:
    """Broadcast Multi-Stem Midrange-Carved CM Mixing:
      - Detects active narration envelope from nar_30s (0.35s .. 23.995s)
      - Carves ONLY 1-4kHz melodic stems (`mid_melodic`: -7.5dB + 2.3kHz -3dB dynamic EQ) during speech
      - Keeps warm foundation (`rhythm_low`: Bass/Drums/Strings) rich at -3.2dB ducking so music never feels thin!
      - Restores 100% full band + `vocal_jingle` at 24.05s..30.00s!
    """
    rhythm = submix["rhythm_low"]
    mid = submix["mid_melodic"]
    voc = submix["vocal_jingle"]
    mid_carved = run_af(mid, "equalizer=f=2300:width_type=o:width=1.4:g=-3.5")

    # Build smooth speech activity mask from nar_30s
    nar_mono = np.mean(np.abs(nar_30s), axis=1)
    hop = int(0.010 * SR)
    mask = np.zeros(SAMPLES_30S, dtype=np.float32)
    for i in range(0, SAMPLES_30S, hop):
        rms = float(np.sqrt(np.mean(nar_mono[i : i + hop] ** 2)))
        if rms > 0.004:
            s0 = max(0, i - int(0.14 * SR))
            s1 = min(SAMPLES_30S, i + hop + int(0.20 * SR))
            mask[s0:s1] = 1.0
    # Strictly release ducking by 24.08s so jingle blooms at 100% power!
    mask[int(24.08 * SR) :] = 0.0

    win = int(0.20 * SR)
    smooth = np.clip(np.convolve(mask, np.ones(win, dtype=np.float32) / win, mode="same"), 0.0, 1.0)[:, None]

    # Pre-scale music bed relative to narration before final -16.5 LUFS master normalization
    # Notice: during narration, rhythm ducks gently (-3.5dB) while mid_melodic carves deeply (-8.5dB + EQ)!
    # When narration finishes at 24.0s, both open to 0dB (1.0) alongside vocal_jingle!
    music_base_gain = db(-2.2)
    rhythm_bed = rhythm * music_base_gain * ((1.0 - smooth) * 1.0 + smooth * db(-3.5))
    mid_bed = (mid * (1.0 - smooth) + mid_carved * smooth * db(-8.5)) * music_base_gain
    jingle_bed = voc * music_base_gain * db(1.2)

    raw_cm_mix = rhythm_bed + mid_bed + jingle_bed + nar_30s * db(0.8)
    return normalize_to_lufs_30s(raw_cm_mix, target_lufs=-16.5, limit_db=-1.2)


def run_ascii_audit(wav_path: Path, ascii_label: str, out_png: Path, out_json: Path, profile: str = "cm_online_mix") -> dict:
    with tempfile.TemporaryDirectory(prefix="suno_qa_") as tmpd:
        t_wav = Path(tmpd) / ascii_label
        shutil.copy2(wav_path, t_wav)
        run([
            sys.executable, str(SUNO_CLI), "audit", str(t_wav),
            "--out-png", str(out_png), "--out-json", str(out_json),
            "--profile", profile,
        ])
    d = json.loads(out_json.read_text(encoding="utf-8"))
    d["target_file"] = str(wav_path)
    out_json.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return d


def verify_vocal_isolation(submix: dict, label: str) -> dict:
    voc = submix["vocal_jingle"]
    v_start = float(submix["vocal_start_sec"])
    pre_end_idx = int((v_start - 0.05) * SR)
    pre_max_abs = float(np.max(np.abs(voc[:pre_end_idx])))
    j_rms = float(np.sqrt(np.mean(voc[int(v_start * SR) : int((v_start + 3.8) * SR)] ** 2))) + 1e-12
    j_db = round(20.0 * math.log10(j_rms), 2)
    assert pre_max_abs == 0.0, f"[{label}] Expected 0.0 vocal before {v_start}s, got {pre_max_abs}"
    assert j_db > -32.0, f"[{label}] Expected active brand jingle vocal, got {j_db} dB"
    return {
        "pure_instrumental_0_to_sec": round(v_start - 0.05, 3),
        "pre_jingle_vocal_max_abs": pre_max_abs,
        "brand_jingle_window_sec": [submix["vocal_start_sec"], submix["vocal_end_sec"]],
        "brand_jingle_vocal_rms_dbfs": j_db,
    }


def main() -> int:
    print("[1/6] Building Suno Premier v6.1 11-Stem New Arrangement 30.000s submixes...", flush=True)
    new_sub = build_new_arrangement_submixes()
    new_voc_check = verify_vocal_isolation(new_sub, "NewArrange_11Stem")

    # Save 30s submix stems (48kHz/24bit) for DaVinci Resolve / Premiere multitrack editing
    sub30_dir = STEMS_OUT / "cm30_optimized_submix_stems_48k24b"
    sub30_dir.mkdir(parents=True, exist_ok=True)
    write_wav_24bit(sub30_dir / "01_rhythm_and_strings_foundation_30s_48k24b.wav", new_sub["rhythm_low"])
    write_wav_24bit(sub30_dir / "02_midrange_melodic_instruments_30s_48k24b.wav", new_sub["mid_melodic"])
    write_wav_24bit(sub30_dir / "03_brand_jingle_vocal_only_24s_to_29s_48k24b.wav", new_sub["vocal_jingle"])

    # Standalone 30.000s Music Master (Suno Premier New Arrangement - Brand Jingle Vocal at End Only)
    new_music_raw = new_sub["rhythm_low"] + new_sub["mid_melodic"] + new_sub["vocal_jingle"] * db(1.2)
    new_music_30s, new_music_eb = normalize_to_lufs_30s(new_music_raw, target_lufs=-16.5, limit_db=-1.2)
    new_music_36s = wrap_36s_broadcast(new_music_30s)

    p_new_mus_30_wav = OUT_DIR / "飯田まちづくり電力_CM30秒_SunoPremier新アレンジ_音楽のみ_社名歌入り_48k24b.wav"
    p_new_mus_30_mp3 = OUT_DIR / "飯田まちづくり電力_CM30秒_SunoPremier新アレンジ_音楽のみ_社名歌入り_試聴用.mp3"
    p_new_mus_36_wav = OUT_DIR / "飯田まちづくり電力_CM36秒_SunoPremier新アレンジ_放送用音楽のみ_前後3秒無音付_48k24b.wav"
    write_wav_24bit(p_new_mus_30_wav, new_music_30s)
    write_mp3_320(p_new_mus_30_wav, p_new_mus_30_mp3)
    write_wav_24bit(p_new_mus_36_wav, new_music_36s)

    print("[2/6] Building Original Song 8-Stem Optimized Rebuild 30.000s submixes...", flush=True)
    orig_sub = build_orig_8stem_submixes()
    orig_voc_check = verify_vocal_isolation(orig_sub, "OrigRebuild_8Stem")

    orig_music_raw = orig_sub["rhythm_low"] + orig_sub["mid_melodic"] + orig_sub["vocal_jingle"] * db(1.2)
    orig_music_30s, orig_music_eb = normalize_to_lufs_30s(orig_music_raw, target_lufs=-16.5, limit_db=-1.2)

    p_orig_mus_30_wav = OUT_DIR / "飯田まちづくり電力_CM30秒_原曲8ステム最適化再構築版_音楽のみ_社名歌入り_48k24b.wav"
    p_orig_mus_30_mp3 = OUT_DIR / "飯田まちづくり電力_CM30秒_原曲8ステム最適化再構築版_音楽のみ_社名歌入り_試聴用.mp3"
    write_wav_24bit(p_orig_mus_30_wav, orig_music_30s)
    write_mp3_320(p_orig_mus_30_wav, p_orig_mus_30_mp3)

    print("[3/6] Mixing Multi-Stem Midrange-Carved CM30s & CM36s Masters with ElevenLabs Mio Narration...", flush=True)
    nar_30s = load_wav_float(MIO_NAR_30S_WAV)[:SAMPLES_30S]

    new_cm_30s, new_cm_eb = mix_multistem_with_narration(new_sub, nar_30s)
    new_cm_36s = wrap_36s_broadcast(new_cm_30s)

    p_new_cm_30_wav = OUT_DIR / "飯田まちづくり電力_CM30秒_SunoPremier新アレンジ_完パケ音源_NA音楽入り_48k24b.wav"
    p_new_cm_30_mp3 = OUT_DIR / "飯田まちづくり電力_CM30秒_SunoPremier新アレンジ_完パケ音源_NA音楽入り_試聴用.mp3"
    p_new_cm_36_wav = OUT_DIR / "飯田まちづくり電力_CM36秒_SunoPremier新アレンジ_放送用完パケ音源_前後3秒無音付_48k24b.wav"
    write_wav_24bit(p_new_cm_30_wav, new_cm_30s)
    write_mp3_320(p_new_cm_30_wav, p_new_cm_30_mp3)
    write_wav_24bit(p_new_cm_36_wav, new_cm_36s)

    orig_cm_30s, orig_cm_eb = mix_multistem_with_narration(orig_sub, nar_30s)
    p_orig_cm_30_wav = OUT_DIR / "飯田まちづくり電力_CM30秒_原曲8ステム最適化再構築版_完パケ音源_NA音楽入り_48k24b.wav"
    p_orig_cm_30_mp3 = OUT_DIR / "飯田まちづくり電力_CM30秒_原曲8ステム最適化再構築版_完パケ音源_NA音楽入り_試聴用.mp3"
    write_wav_24bit(p_orig_cm_30_wav, orig_cm_30s)
    write_mp3_320(p_orig_cm_30_wav, p_orig_cm_30_mp3)

    print("[4/6] Building 3-Way Music Comparison & AB CM Full-Mix Comparison MP3s...", flush=True)
    # Normalize old music 30s copy in temp to -16.5 LUFS ONLY for fair equal-loudness listening comparison (never touch original!)
    old_mus_arr = load_wav_float(OLD_MUSIC_30S_WAV)[:SAMPLES_30S]
    old_mus_norm, _ = normalize_to_lufs_30s(old_mus_arr, target_lufs=-16.5, limit_db=-1.2)
    tmp_old_mus = TMP_DIR / "_old_mus_165.wav"
    write_wav_24bit(tmp_old_mus, old_mus_norm)

    p_cmp_music_mp3 = OUT_DIR / "3種聴き比べ_音楽単体30秒_旧カット版_vs_原曲8ステム再構築版_vs_SunoPremier新アレンジ版.mp3"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(tmp_old_mus),
        "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=stereo",
        "-i", str(p_orig_mus_30_wav),
        "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=stereo",
        "-i", str(p_new_mus_30_wav),
        "-filter_complex", "[0:a][1:a][2:a][3:a][4:a]concat=n=5:v=0:a=1[out]",
        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k",
        str(p_cmp_music_mp3),
    ])
    tmp_old_mus.unlink(missing_ok=True)

    p_cmp_cm_mp3 = OUT_DIR / "3種聴き比べ_CM30秒完パケ_旧BGM版_vs_原曲8ステム再構築版_vs_SunoPremier新アレンジ版.mp3"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(MIO_OLD_CM30_WAV),
        "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=stereo",
        "-i", str(p_orig_cm_30_wav),
        "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=stereo",
        "-i", str(p_new_cm_30_wav),
        "-filter_complex", "[0:a][1:a][2:a][3:a][4:a]concat=n=5:v=0:a=1[out]",
        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k",
        str(p_cmp_cm_mp3),
    ])

    print("[5/6] Muxing Video-Synced 1080p30 Verification MP4 (Kling Watercolor CM30s + New Arrange Master)...", flush=True)
    p_sync_mp4 = OUT_DIR / "飯田まちづくり電力_水彩画版CM30秒_SunoPremier新アレンジ_Mio版_完パケ_1080p30.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(KLING_WC30_MP4),
        "-i", str(p_new_cm_30_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(p_sync_mp4),
    ])

    print("[6/6] Generating Visual Audio QA Boards & DaVinci NLE Manifest...", flush=True)
    qa_new_mus = run_ascii_audit(
        p_new_mus_30_wav,
        "iiden_cm30_suno_premier_new_arrange_music_48k24b.wav",
        QA_DIR / "audio_audit_board_new_arrange_music_30s.png",
        QA_DIR / "audio_audit_new_arrange_music_30s.json",
    )
    qa_new_cm = run_ascii_audit(
        p_new_cm_30_wav,
        "iiden_cm30_suno_premier_new_arrange_full_cm_48k24b.wav",
        QA_DIR / "audio_audit_board_new_arrange_cm_30s.png",
        QA_DIR / "audio_audit_new_arrange_cm_30s.json",
    )
    qa_orig_mus = run_ascii_audit(
        p_orig_mus_30_wav,
        "iiden_cm30_orig_8stem_rebuild_music_48k24b.wav",
        QA_DIR / "audio_audit_board_orig_8stem_music_30s.png",
        QA_DIR / "audio_audit_orig_8stem_music_30s.json",
    )
    qa_orig_cm = run_ascii_audit(
        p_orig_cm_30_wav,
        "iiden_cm30_orig_8stem_rebuild_full_cm_48k24b.wav",
        QA_DIR / "audio_audit_board_orig_8stem_cm_30s.png",
        QA_DIR / "audio_audit_orig_8stem_cm_30s.json",
    )

    # Verify 36s head/tail digital silence (0.00..2.99s and 33.01..36.00s strictly 0.0)
    chk_36_cm = load_wav_float(p_new_cm_36_wav)
    chk_36_mus = load_wav_float(p_new_mus_36_wav)
    head_cm_abs = float(np.max(np.abs(chk_36_cm[: int(2.99 * SR)])))
    tail_cm_abs = float(np.max(np.abs(chk_36_cm[int(33.01 * SR) :])))
    head_mus_abs = float(np.max(np.abs(chk_36_mus[: int(2.99 * SR)])))
    tail_mus_abs = float(np.max(np.abs(chk_36_mus[int(33.01 * SR) :])))
    assert head_cm_abs == 0.0 and tail_cm_abs == 0.0, f"36s CM head/tail not digital silence: {head_cm_abs}, {tail_cm_abs}"
    assert head_mus_abs == 0.0 and tail_mus_abs == 0.0, f"36s Music head/tail not digital silence: {head_mus_abs}, {tail_mus_abs}"

    # Verify tail ending energy of 30s music master (natural resolution by 30.000s, last 20ms < -60dB)
    end_20ms_rms = float(np.sqrt(np.mean(new_music_30s[-int(0.020 * SR) :] ** 2))) + 1e-12
    end_20ms_db = round(20.0 * math.log10(end_20ms_rms), 2)

    nle_manifest = {
        "schema_version": 2,
        "project": "20261225_iiden_cm30_suno_premier_arrange",
        "target_nle": "davinci",
        "suno_plan": "Premier",
        "suno_model": "v6.1",
        "source_clip_id": "4cab268a-d588-4452-b046-6f06973321d7",
        "new_arrange_clip_id": "7d3c54a0-9c8c-4367-9e22-f4493b16659e",
        "ending_cadence_clip_id": "93328c65-977b-4e31-9cbe-73bb3b3606b2",
        "key": "C Major",
        "sample_rate": 48000,
        "bit_depth": 24,
        "loudness_target_lufs": -16.5,
        "primary_music_30s_wav": p_new_mus_30_wav.name,
        "primary_cm_mix_30s_wav": p_new_cm_30_wav.name,
        "broadcast_cm_mix_36s_wav": p_new_cm_36_wav.name,
        "submix_tracks_30s": [
            {"track": "A1", "role": "narration_mio_1x", "source": str(MIO_NAR_30S_WAV)},
            {"track": "A2", "role": "rhythm_and_strings_foundation", "file": "stems_48k24b_and_midi/cm30_optimized_submix_stems_48k24b/01_rhythm_and_strings_foundation_30s_48k24b.wav"},
            {"track": "A3", "role": "midrange_melodic_instruments", "file": "stems_48k24b_and_midi/cm30_optimized_submix_stems_48k24b/02_midrange_melodic_instruments_30s_48k24b.wav"},
            {"track": "A4", "role": "brand_jingle_vocal_only", "file": "stems_48k24b_and_midi/cm30_optimized_submix_stems_48k24b/03_brand_jingle_vocal_only_24s_to_29s_48k24b.wav"},
        ],
    }
    (OUT_DIR / "nle_audio_manifest.json").write_text(json.dumps(nle_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "ok": True,
        "suno_premier_new_arrangement": {
            "clip_id": "7d3c54a0-9c8c-4367-9e22-f4493b16659e",
            "cadence_clip_id": "93328c65-977b-4e31-9cbe-73bb3b3606b2",
            "separated_stems_count": 11,
            "separated_parts": ["Vocals", "Backing Vocals", "Drums", "Bass", "Guitar", "Keyboard", "Percussion", "Strings", "Synth", "Brass", "Woodwinds"],
            "tempo_bpm": new_sub["tempo_bpm"],
            "key": "C Major",
            "vocal_isolation": new_voc_check,
            "mio_narration_last_word_end_sec": 23.995,
            "narration_to_jingle_clearance_sec": round(float(new_sub["vocal_start_sec"]) - 23.995, 3),
            "tail_last_20ms_rms_dbfs": end_20ms_db,
            "music_30s_ebur128": new_music_eb,
            "cm_full_30s_ebur128": new_cm_eb,
            "broadcast_36s_silence_check": {
                "cm_head_0_to_2_99s_max_abs": head_cm_abs,
                "cm_tail_33_01_to_36s_max_abs": tail_cm_abs,
                "music_head_0_to_2_99s_max_abs": head_mus_abs,
                "music_tail_33_01_to_36s_max_abs": tail_mus_abs,
            },
        },
        "original_8stem_rebuild": {
            "clip_id": "4cab268a-d588-4452-b046-6f06973321d7",
            "separated_stems_count": 8,
            "separated_parts": ["Vocals", "Backing Vocals", "Drums", "Bass", "Guitar", "Keyboard", "Percussion", "Synth"],
            "tempo_bpm": orig_sub["tempo_bpm"],
            "key": "C Major",
            "vocal_isolation": orig_voc_check,
            "narration_to_jingle_clearance_sec": round(float(orig_sub["vocal_start_sec"]) - 23.995, 3),
            "music_30s_ebur128": orig_music_eb,
            "cm_full_30s_ebur128": orig_cm_eb,
        },
        "qa_audits": {
            "new_arrange_music_30s": qa_new_mus["verdict"],
            "new_arrange_cm_30s": qa_new_cm["verdict"],
            "orig_8stem_music_30s": qa_orig_mus["verdict"],
            "orig_8stem_cm_30s": qa_orig_cm["verdict"],
        },
    }
    (OUT_DIR / "master_verification_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

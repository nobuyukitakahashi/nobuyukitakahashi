# -*- coding: utf-8 -*-
"""Generate 4-cut subtractive, brisk energetic broadcast MC narration for J SPORTS x cvn Present 15s CM."""
import subprocess
import sys
import wave
from pathlib import Path

BASE = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261224_cvn_jsports_present_cm_15s\audio")
BASE.mkdir(parents=True, exist_ok=True)
GV = r"G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\gemini-video\scripts\gemini_video.py"

CUTS = [
    (
        "na_cut1_v2.wav",
        "ご契約者様限定！ジェイスポーツとシーブイエヌの、グッズプレゼント！",
        "brisk, energetic, upbeat Japanese male sports broadcast MC announcer, punchy 15-second TV spot pace, high speed and excitement, crisp articulation, J SPORTS promo style",
    ),
    (
        "na_cut2_v2.wav",
        "ジェイスポーツ・オンラインショップの人気グッズが当たる！",
        "fast-paced, sharp, upbeat Japanese male sports broadcast MC announcer, brisk 15-second commercial tempo, exciting giveaway tone, crisp articulation",
    ),
    (
        "na_cut3_v2.wav",
        "応募は12月28日から、1月31日まで！詳しくは、応募サイトをチェック！",
        "confident, energetic, brisk Japanese male broadcast commercial announcer, crystal clear dates and punchy call-to-action, 15-second TV spot tempo",
    ),
    (
        "na_cut4_v2.wav",
        "ご応募、お待ちしています！",
        "crisp, bright, energetic Japanese male commercial announcer, tight punchy closing line under 1.4 seconds, clean finish",
    ),
]

for fname, text, style in CUTS:
    out_wav = BASE / fname
    cmd = [
        sys.executable,
        GV,
        "tts",
        text,
        "--voice",
        "Fenrir",
        "--style",
        style,
        "--genre",
        "aftereffects",
        "--project",
        "20261224_cvn_jsports_present_cm_15s",
        "-o",
        str(out_wav),
    ]
    print(f"=== Generating {fname} ===", flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        print(f"ERROR on {fname}:\n{proc.stderr}\n{proc.stdout}", flush=True)
        sys.exit(proc.returncode)
    with wave.open(str(out_wav), "rb") as w:
        dur = w.getnframes() / float(w.getframerate())
    print(f"OK {fname}: {dur:.3f}s | {text}", flush=True)

print("ALL_SUBTRACTIVE_15S_TTS_DONE")

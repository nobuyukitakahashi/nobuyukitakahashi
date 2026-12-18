# -*- coding: utf-8 -*-
"""Generate 4-cut brisk energetic male MC narration for 15s CVN Iida Rugby CM (gemini-3.8-flash-tts / Fenrir)."""
import subprocess
import sys
import wave
from pathlib import Path

BASE = Path("02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_15s/audio").resolve()
BASE.mkdir(parents=True, exist_ok=True)
GV = ".agents/skills/gemini-video/scripts/gemini_video.py"

CUTS = [
    (
        "na_cut1.wav",
        "祝！花園出場！長野県代表、飯田高校！",
        "brisk, energetic, powerful Japanese male sports broadcast MC announcer, punchy 15-second TV spot pace, high excitement, crisp articulation, J SPORTS promo style",
    ),
    (
        "na_cut2.wav",
        "1回戦、松山聖陵戦を、12月28日午前10時55分から、ジェイスポーツ・フォーで生中継！",
        "fast-paced, sharp, energetic Japanese male sports broadcast MC announcer, brisk 15-second commercial tempo, heroic sports channel promo tone, crystal clear numbers and names",
    ),
    (
        "na_cut3.wav",
        "ジェイスポーツ・フォーをご希望のお客様は、今すぐお電話ください！",
        "confident, upbeat, brisk Japanese male broadcast commercial announcer, energetic call-to-action, crisp articulation, 15-second TV spot tempo",
    ),
    (
        "na_cut4.wav",
        "お問い合わせは、シーブイエヌまで！",
        "crisp, confident, bright Japanese male commercial announcer, tight punchy closing tag under 1.8 seconds, clean energetic finish",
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
        "20261212_cvn_iida_rugby_cm_15s",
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

print("ALL_15S_TTS_DONE")

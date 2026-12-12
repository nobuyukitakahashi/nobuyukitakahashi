# -*- coding: utf-8 -*-
"""Generate brisk 5-cut energetic male MC narration for 30s CVN Iida Rugby Photo Hybrid CM (gemini-3.8-flash-tts / Fenrir)."""
import subprocess
import sys
import wave
from pathlib import Path

BASE = Path("02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_30s/audio").resolve()
BASE.mkdir(parents=True, exist_ok=True)
GV = ".agents/skills/gemini-video/scripts/gemini_video.py"

# na_cut5.wav (1.81s) is already crisp and approved; regenerate cuts 1..4 with tight TVCM phrasing.
CUTS = [
    (
        "na_cut1.wav",
        "祝！花園出場！長野県代表、飯田高校が、今年も花園の舞台に挑みます！",
        "brisk, energetic, powerful Japanese male sports broadcast MC announcer, crisp TV commercial pace (around 4.5 seconds), high excitement, J SPORTS promo style",
    ),
    (
        "na_cut2.wav",
        "一丸となって押し込む熱きスクラム！地元から、熱い声援を送りましょう！",
        "passionate, brisk, inspiring Japanese male sports broadcast MC announcer, energetic commercial pace (around 4.5 seconds), stadium excitement, crisp articulation",
    ),
    (
        "na_cut3.wav",
        "1回戦、松山聖陵戦！12月28日月曜、午前10時55分キックオフを、ジェイスポーツ・フォーで生中継！",
        "sharp, fast-paced, authoritative Japanese male sports broadcast MC announcer, brisk TV commercial tempo (around 6.8 seconds), crystal clear numbers and school names",
    ),
    (
        "na_cut4.wav",
        "ジェイスポーツ・フォーをご希望の方は、今すぐお電話ください！ご自宅のテレビで応援しよう！",
        "confident, upbeat, brisk Japanese male broadcast commercial announcer, energetic call-to-action pace (around 5.0 seconds), crisp articulation",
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
        "20261212_cvn_iida_rugby_cm_30s",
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

print("ALL_30S_TTS_REFINED_DONE")

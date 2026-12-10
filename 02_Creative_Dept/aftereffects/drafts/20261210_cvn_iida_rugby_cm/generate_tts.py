# -*- coding: utf-8 -*-
"""Generate 5-cut energetic male MC narration using latest Google TTS (gemini-3.8-flash-tts)."""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path("02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm/audio")
BASE.mkdir(parents=True, exist_ok=True)
GV = ".agents/skills/gemini-video/scripts/gemini_video.py"

CUTS = [
    (
        "na_cut1.wav",
        "長野県代表、飯田高校が、今年も花園の舞台に挑みます！",
        "energetic, powerful Japanese male sports broadcast MC announcer, high excitement and passion, crisp articulation, J SPORTS promo style, dynamic tempo",
    ),
    (
        "na_cut2.wav",
        "初戦は12月28日、午前10時55分キックオフ！ジェイスポーツ・フォーで生中継！",
        "energetic, powerful Japanese male sports broadcast MC announcer, sharp punchy delivery, heroic sports channel promo tone, brisk clear pace",
    ),
    (
        "na_cut3.wav",
        "シーブイエヌのシンプルコースをご契約中の皆さま、サテライトコースへ切り替えるだけで、ご自宅のテレビで応援できます！",
        "confident, energetic yet clear and trustworthy Japanese male sports TV announcer, upbeat informative commercial tone, crisp pronunciation, smooth pace",
    ),
    (
        "na_cut4.wav",
        "コース変更はお早めに！地元から飯田高校へ、熱い声援を送りましょう！",
        "passionate, inspiring Japanese male sports broadcast MC announcer, building climax energy, powerful rallying call, broadcast commercial clarity",
    ),
    (
        "na_cut5.wav",
        "お問い合わせは、シーブイエヌまで！",
        "crisp, confident, energetic Japanese male commercial announcer, clean punchy closing tag, bright assertive finish",
    ),
]

results = []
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
        "20261210_cvn_iida_rugby_cm",
        "-o",
        str(out_wav),
    ]
    print(f"=== Generating {fname} ===", flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        print(f"ERROR on {fname}:\n{proc.stderr}\n{proc.stdout}", flush=True)
        sys.exit(proc.returncode)
    print(proc.stdout.strip(), flush=True)
    results.append({"file": str(out_wav), "text": text})

print("ALL_TTS_DONE")

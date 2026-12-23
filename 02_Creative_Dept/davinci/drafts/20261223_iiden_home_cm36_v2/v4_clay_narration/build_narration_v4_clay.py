# -*- coding: utf-8 -*-
"""v4 Narration Generator (Paper-Clay 3DCG CM - Single Female Narrator Kore)
Updates all 5 scene narrations per client feedback:
  - Scene 01 (03.00-08.00 / 5.00s): 飯田まちづくり電力のシンプルプランは、基本料金ゼロ円！ (おどろき・わくわく)
  - Scene 02 (08.00-14.00 / 6.00s): 金額は使った分だけお支払い！ (おどろき・わくわく)
  - Scene 03 (14.00-19.00 / 5.00s): わかりやすい、ワンプライス、料金設定！ (おどろき・わくわく)
  - Scene 04 (19.00-24.00 / 5.00s): 地域の電力会社で電気代を見直してみませんか！？ (温かく親しみやすい呼びかけ)
  - Scene 05 (24.00-27.58 / 3.58s): まずは、お気軽にごそうだんください！ (温かく親しみやすい呼びかけ)
  - Scene 06 (28.00-33.00 / 5.00s): Official vocal sound logo in unchanged 36s master BGM (starts ~27.70s)

Strict 1.00x natural speed (ZERO atempo), unified single Gemini 3.8 Flash TTS session (Narrator=Kore),
and exports individual cut WAVs (seg_01..seg_05.wav) for direct listening verification.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from google import genai

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
V4 = WORK / "v4_clay_narration"
AUDIO_DIR = V4 / "audio"
SEG_DIR = AUDIO_DIR / "segments"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
SEG_DIR.mkdir(parents=True, exist_ok=True)

BGM_36S_MASTER = Path(
    r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav"
)

SR = 48000
TOTAL_SEC = 36.0
TOTAL_SAMPLES = int(SR * TOTAL_SEC)

STYLE_BASE = (
    "日本の30秒テレビCMの女性ナレーター（温かく親しみやすい声質・澄んだ発声）。"
    "全編を通して同じ話者・同じマイク距離・同じクリアな品質を保ち、滑舌よくハキハキと自然に読むこと。"
    "各ターンの区切りではしっかり1.5秒以上の無音の間をあけ、1つのセリフの途中は長く途切れさせずテンポよく一息の流れで読み切ること。"
)

STYLE_EXCITED = (
    STYLE_BASE
    + "【トーン】「えっ、すごい！」と驚くような明るさと、ワクワク弾むような元気で軽快なトーンで、生き生きと伝えること。"
    "少しテンポよく軽快に、間延びさせないこと。"
)

STYLE_WARM = (
    STYLE_BASE
    + "【トーン】笑顔が浮かぶように温かく親しみやすく、安心感のある丁寧な呼びかけのトーンで語りかけること。"
    "語尾の『みませんか』は一音ずつ明瞭に『み・ま・せ・ん・か』と正確に発音すること。"
)

# (cut_id, speaker, text, style)
CLAY_V4_SCRIPT = [
    (1, "Mom", "飯田まちづくり電力のシンプルプランは、基本料金ゼロ円！", STYLE_EXCITED),
    (2, "Mom", "金額は、使った分だけお支払い！", STYLE_EXCITED),
    (3, "Mom", "わかりやすい、ワンプライス、料金設定！", STYLE_EXCITED),
    (4, "Mom", "地域の電力会社で、電気代をみなおしてみませんか？", STYLE_WARM),
    (5, "Mom", "まずは、お気軽にごそうだんください！", STYLE_WARM),
]

# Swapped order windows (exact match to v3 Paper-Clay visual master):
# S01(5s) + S02(6s) + S03(5s) + S04(5s) + S05(4s, nar ends <=27.58s) + S06(5s) = 30.000s
CUT_WINDOWS = {
    1: (3.00, 8.00),   # 5.00s
    2: (8.00, 14.00),  # 6.00s
    3: (14.00, 19.00), # 5.00s
    4: (19.00, 24.00), # 5.00s
    5: (24.00, 27.58), # 3.58s -> ends cleanly before ~27.70s official vocal sound logo
}


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def read_wav_float(path: Path) -> np.ndarray:
    tmp = path.with_suffix(".tmp48.wav")
    run(["ffmpeg", "-y", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp)])
    with wave.open(str(tmp), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    tmp.unlink(missing_ok=True)
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav_24bit(path: Path, stereo: np.ndarray) -> None:
    clipped = np.clip(stereo, -0.9999, 0.9999).astype(np.float32)
    tmp_raw = path.with_suffix(".f32.raw")
    clipped.tofile(tmp_raw)
    run([
        "ffmpeg", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(tmp_raw),
        "-c:a", "pcm_s24le", str(path),
    ])
    tmp_raw.unlink(missing_ok=True)


def generate_oneshot(script: list[tuple[int, str, str, str]], force: bool = False) -> Path:
    out_raw = AUDIO_DIR / "oneshot_clay_v4_raw.wav"
    if not force and out_raw.exists() and out_raw.stat().st_size > 20000:
        print(f"[SKIP existing] {out_raw.name}")
        return out_raw

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment.")

    client = genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"},
    )
    content = []
    for _, spk, txt, sty in script:
        content.append({
            "type": "text",
            "text": txt,
            "annotations": [
                {
                    "type": "speech_metadata",
                    "speaker": spk,
                    "style": sty,
                }
            ],
        })

    print(f"[TTS ONE-SHOT] Generating clay_v4 ({len(script)} turns, single Kore session)...", flush=True)
    inter = client.interactions.create(
        model="gemini-3.8-flash-tts",
        input=[{"type": "user_input", "content": content}],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [
                {"voice": "Kore", "speaker": "Mom"},
                {"voice": "Leda", "speaker": "Daughter"},
            ]
        },
    )
    aud = getattr(inter, "output_audio", None)
    if not aud or not getattr(aud, "data", None):
        raise RuntimeError("No audio returned from Gemini TTS")
    out_raw.write_bytes(base64.b64decode(aud.data))
    print(f"[TTS ONE-SHOT] Saved {out_raw.name} ({out_raw.stat().st_size} bytes)", flush=True)
    return out_raw


def find_utterance_segments(
    arr: np.ndarray,
    script: list[tuple[int, str, str, str]],
) -> list[tuple[int, int]]:
    """Split oneshot audio into exact len(script) utterances using silence gaps + text-length DP.
    Prevents internal comma pauses (e.g., 0.63s inside a long sentence) from mis-splitting turns.
    """
    expected_n = len(script)
    mono = np.mean(np.abs(arr), axis=1)
    hop = int(0.010 * SR)
    win = int(0.025 * SR)
    n_frames = max(1, (len(mono) - win) // hop)
    rms = np.array([np.sqrt(np.mean(mono[i * hop : i * hop + win] ** 2)) for i in range(n_frames)])
    peak_rms = float(np.max(rms)) if len(rms) else 0.0
    thresh = max(peak_rms * 0.032, 0.0035)
    active = rms > thresh

    runs: list[tuple[int, int]] = []
    in_run = False
    s0 = 0
    for i, a in enumerate(active):
        if a and not in_run:
            in_run = True
            s0 = i
        elif not a and in_run:
            in_run = False
            runs.append((s0, i))
    if in_run:
        runs.append((s0, len(active)))

    # Filter out tiny clicks (< 60ms)
    runs = [(a, b) for a, b in runs if (b - a) >= 6]
    m = len(runs)
    if m < expected_n:
        raise RuntimeError(f"Too few active runs ({m}) for {expected_n} utterances")

    gaps = [((runs[i + 1][0] - runs[i][1]) * hop / SR) for i in range(m - 1)]
    print(f"  Raw active runs before DP split: {m}")
    for idx, (fa, fb) in enumerate(runs):
        g_next = gaps[idx] if idx < m - 1 else 0.0
        print(f"    raw[{idx+1}] {fa*hop/SR:6.3f}s .. {(fb*hop+win)/SR:6.3f}s (dur={(fb-fa)*hop/SR:.3f}s, gap_next={g_next:.3f}s)")

    # Expected text-length proportions (punctuation excluded)
    lens = [len("".join(ch for ch in txt if ch not in "、。！？!? ")) for _, _, txt, _ in script]
    total_chars = float(sum(lens))
    ratios = [c / total_chars for c in lens]
    # Total active speech span excluding inter-turn silence (~sum of top N-1 gaps)
    est_inter_gap = sum(sorted(gaps, reverse=True)[: max(0, expected_n - 1)])
    total_span_s = ((runs[-1][1] - runs[0][0]) * hop + win) / SR
    est_speech_s = max(1.0, total_span_s - est_inter_gap)
    expected_durs = [est_speech_s * r for r in ratios]

    # DP: partition runs[0..m-1] into expected_n contiguous groups maximizing score
    # dp[k][j] = best score to form k groups covering runs[0..j-1]
    NEG_INF = -1e18
    dp = [[NEG_INF] * (m + 1) for _ in range(expected_n + 1)]
    back = [[-1] * (m + 1) for _ in range(expected_n + 1)]
    dp[0][0] = 0.0

    for k in range(1, expected_n + 1):
        exp_d = expected_durs[k - 1]
        for j in range(k, m - (expected_n - k) + 1):
            for i in range(k - 1, j):
                if dp[k - 1][i] <= NEG_INF / 2:
                    continue
                seg_dur = ((runs[j - 1][1] - runs[i][0]) * hop + win) / SR
                # Relative duration penalty
                rel_err = abs(seg_dur - exp_d) / max(0.8, exp_d)
                # Reward large silence gap at the boundary i-1 -> i (when k > 1)
                boundary_bonus = 2.8 * min(gaps[i - 1], 1.2) if k > 1 else 0.0
                # Penalize very small boundary gaps (<0.35s)
                if k > 1 and gaps[i - 1] < 0.35:
                    boundary_bonus -= 5.0 * (0.35 - gaps[i - 1])
                score = dp[k - 1][i] + boundary_bonus - 2.2 * (rel_err ** 2)
                if score > dp[k][j]:
                    dp[k][j] = score
                    back[k][j] = i

    bounds = []
    cur = m
    for k in range(expected_n, 0, -1):
        prev = back[k][cur]
        bounds.append((prev, cur))
        cur = prev
    bounds.reverse()

    print(f"  Final {len(bounds)} utterances via DP (expected {expected_n}):")
    out_segs = []
    pad_pre = int(0.035 * SR)
    pad_post = int(0.065 * SR)
    for idx, (ra, rb) in enumerate(bounds):
        fa = runs[ra][0]
        fb = runs[rb - 1][1]
        sa = max(0, fa * hop - pad_pre)
        sb = min(len(arr), fb * hop + win + pad_post)
        print(f"    [{idx+1}] raw[{ra+1}..{rb}] {sa/SR:6.3f}s .. {sb/SR:6.3f}s (dur={(sb-sa)/SR:.3f}s, exp={expected_durs[idx]:.2f}s)")
        out_segs.append((sa, sb))
    return out_segs


def polish_oneshot(raw_wav: Path) -> np.ndarray:
    clean_wav = AUDIO_DIR / "oneshot_clay_v4_clean.wav"
    af = (
        "highpass=f=95,"
        "equalizer=f=280:width_type=o:width=1.2:g=-1.2,"
        "equalizer=f=3400:width_type=o:width=1.2:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=80:makeup=2"
    )
    run(["ffmpeg", "-y", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(clean_wav)])
    return read_wav_float(clean_wav)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Force regenerate raw TTS wav")
    args = parser.parse_args()

    bgm = read_wav_float(BGM_36S_MASTER)
    raw_wav = generate_oneshot(CLAY_V4_SCRIPT, force=args.force)
    full_arr = polish_oneshot(raw_wav)
    segs = find_utterance_segments(full_arr, CLAY_V4_SCRIPT)
    if len(segs) != len(CLAY_V4_SCRIPT):
        raise RuntimeError(f"Expected {len(CLAY_V4_SCRIPT)} segments, got {len(segs)}")

    by_cut: dict[int, list[tuple[str, str, np.ndarray]]] = {}
    for (cut_id, spk, txt, _), (sa, sb) in zip(CLAY_V4_SCRIPT, segs):
        seg = full_arr[sa:sb].copy()
        fi = min(int(0.008 * SR), len(seg) // 4)
        if fi > 1:
            ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
            seg[:fi] *= ramp
            seg[-fi:] *= ramp[::-1]
        rms = float(np.sqrt(np.mean(seg ** 2))) + 1e-9
        target_rms = 10 ** (-17.5 / 20.0)
        gain = max(0.75, min(1.55, target_rms / rms))
        seg *= gain
        pk = float(np.max(np.abs(seg)))
        if pk > 0.80:
            seg *= (0.80 / pk)
        seg_wav = SEG_DIR / f"seg_s{cut_id:02d}.wav"
        write_wav_24bit(seg_wav, seg)
        by_cut.setdefault(cut_id, []).append((spk, txt, seg))

    nar = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    speech_mask = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    placements = []
    overflows = []

    for cut_id in range(1, 6):
        c_start, c_end = CUT_WINDOWS[cut_id]
        c_dur = c_end - c_start
        items = by_cut.get(cut_id, [])
        if not items:
            placements.append({"cut": cut_id, "window": [c_start, c_end], "lines": []})
            continue
        gap = 0.20 if len(items) > 1 else 0.0
        total_speech = sum(len(a) / SR for _, _, a in items) + gap * max(0, len(items) - 1)
        lead = 0.25 if cut_id != 5 else 0.16
        tail_margin = 0.10 if cut_id != 5 else 0.06
        avail = c_dur - lead - tail_margin
        if total_speech > avail:
            lead = 0.05
            tail_margin = 0.03
            avail = c_dur - lead - tail_margin
            if total_speech > avail:
                overflows.append((cut_id, total_speech, c_dur))
        extra = max(0.0, avail - total_speech)
        cursor = c_start + lead + min(0.28, extra * 0.30)

        cut_log = []
        for idx, (spk, txt, a) in enumerate(items):
            s0 = int(round(cursor * SR))
            s1 = min(TOTAL_SAMPLES, s0 + len(a))
            n = s1 - s0
            nar[s0:s1] += a[:n]
            m0 = max(int(3.0 * SR), s0 - int(0.14 * SR))
            m1 = min(int(27.58 * SR), s1 + int(0.20 * SR))
            if m1 > m0:
                speech_mask[m0:m1] = 1.0
            dur_s = n / SR
            cut_log.append({
                "speaker": spk,
                "text": txt,
                "start_s": round(cursor, 3),
                "end_s": round(cursor + dur_s, 3),
                "dur_s": round(dur_s, 3),
                "window_remaining_s": round(c_end - (cursor + dur_s), 3),
                "tempo_applied": 1.0,
            })
            cursor += dur_s + (gap if idx < len(items) - 1 else 0.0)
        placements.append({"cut": cut_id, "window": [c_start, c_end], "lines": cut_log})

    if overflows:
        msg = "; ".join(f"Cut {cid}: {sp:.3f}s > window {wd:.2f}s" for cid, sp, wd in overflows)
        raise RuntimeError(f"Natural speech exceeds cut window(s) (ZERO atempo policy): {msg}")

    win = int(0.18 * SR)
    smooth_env = np.clip(np.convolve(speech_mask, np.ones(win, dtype=np.float32) / win, mode="same"), 0.0, 1.0)
    bgm_gain_duck = 10 ** (-9.0 / 20.0)
    duck_curve = 1.0 * (1.0 - smooth_env) + bgm_gain_duck * smooth_env

    bgm_aligned = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    m_len = min(len(bgm), TOTAL_SAMPLES)
    bgm_aligned[:m_len] = bgm[:m_len]

    nar_gain = 10 ** (1.5 / 20.0)
    mix = bgm_aligned * duck_curve[:, None] + nar * nar_gain

    s_head, s_tail = int(3.0 * SR), int(33.0 * SR)
    fe = int(0.03 * SR)
    ramp = np.linspace(0.0, 1.0, fe, dtype=np.float32)[:, None]
    mix[:s_head] = 0.0
    mix[s_tail:] = 0.0
    mix[s_head : s_head + fe] *= ramp
    mix[s_tail - fe : s_tail] *= ramp[::-1]

    nar_path = AUDIO_DIR / "narration_clay_36s_v4.wav"
    raw_mix = AUDIO_DIR / "_raw_mix_clay_36s_v4.wav"
    final_mix = AUDIO_DIR / "master_mix_clay_36s_v4.wav"
    write_wav_24bit(nar_path, nar)
    write_wav_24bit(raw_mix, mix)

    p_eb = run(["ffmpeg", "-i", str(raw_mix), "-af", "atrim=start=3.0:end=33.0,ebur128=peak=true", "-f", "null", "-"])
    meas_i = -18.0
    for line in p_eb.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                meas_i = float(s.split()[1])
            except Exception:
                pass
    adj_db = max(-6.0, min(6.0, -16.5 - meas_i))
    run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", f"volume={adj_db:.2f}dB,alimiter=limit=-1.2dB:attack=5:release=60:level=disabled",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_mix),
    ])
    fin_arr = read_wav_float(final_mix)[:TOTAL_SAMPLES]
    fin_arr[:s_head] = 0.0
    fin_arr[s_tail:] = 0.0
    write_wav_24bit(final_mix, fin_arr)
    raw_mix.unlink(missing_ok=True)

    eb_fin = run(["ffmpeg", "-i", str(final_mix), "-af", "ebur128=peak=true", "-f", "null", "-"])
    eb_meta = {}
    for line in eb_fin.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            eb_meta["integrated_lufs_36s"] = float(s.split()[1])
        elif s.startswith("Peak:") and "dBFS" in s:
            eb_meta["true_peak_dbfs"] = float(s.split()[1])

    rep = {
        "variant": "clay_v4",
        "voice": "Kore (single female narrator)",
        "narration_stem": str(nar_path),
        "master_mix_wav": str(final_mix),
        "metrics": eb_meta,
        "placements": placements,
    }
    rep_p = AUDIO_DIR / "audio_mix_report_v4.json"
    rep_p.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[clay_v4] Final 36s mix ready: {final_mix.name} | {eb_meta}", flush=True)
    print(json.dumps(placements, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()

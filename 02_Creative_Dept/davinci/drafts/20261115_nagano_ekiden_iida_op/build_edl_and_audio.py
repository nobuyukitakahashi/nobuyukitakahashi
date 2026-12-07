import os, json, subprocess, wave
import numpy as np
from scipy.signal import butter, filtfilt

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
F1 = r"E:\2026-11-15_第75回長野県縦断駅伝競走\【同録】第75回長野県縦断駅伝競走①.MXF"
F2 = r"E:\2026-11-15_第75回長野県縦断駅伝競走\【同録】第75回長野県縦断駅伝競走②.MXF"
BGM_DIR = os.path.join(PROJ_DIR, "bgm")
AUDIO_DIR = os.path.join(PROJ_DIR, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

FPS_NUM = 30000
FPS_DEN = 1001
FPS = FPS_NUM / FPS_DEN
SR = 48000

def sec_to_frames(s):
    return int(round(s * FPS))

# Master EDL v2 (7m48s — ALL 14 runners evenly expanded, ZERO other-team handoffs,
# Leg 7 real overtake + expert commentary, title-only OP & text-only ending!)
# src:
#   "m1" / "m2"      -> Broadcast MXF live/highlight footage
#   "title_op"       -> Pure title-only OP screen (no live footage behind)
#   "title_end"      -> Pure text-only ending screen "To the Next Road" (no live footage behind)
# audio:
#   "vtr"     -> Intro VTR with its own clean audio (BGM silent during VTR)
#   "voice"   -> Live commentary + expert analyst / interview (5-stage DSP voice polish + BGM ducked)
#   "cheers"  -> Goal / Doage (live commentary + stadium crowd + BGM soaring with gentle duck)
#   "mute"    -> Clean BGM only
CLIPS = [
    # 01: OP Title ONLY (pure cinematic title screen, NO footage behind!)
    {"id": "01_op_title", "src": "title_op", "in": 0.0, "dur": 6.5, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "OPタイトルのみ（第75回長野県縦断駅伝競走大会 / 飯田下伊那チーム / VICTORY ROAD）"},

    # 02: Team Intro VTR (山本主将 -> 寺西 -> 早野 -> 松山監督 -> 円陣「優勝するぞー！おーっ！」)
    {"id": "02_intro_vtr", "src": "m1", "in": 1658.0, "dur": 55.8, "audio": "vtr", "grade": "warm_clean",
     "overlay": None, "desc": "飯田下伊那チーム紹介VTR（決意表明・円陣）"},

    # 03: 1区 Start Gun & Live Commentary
    {"id": "03_start_gun", "src": "m1", "in": 2704.0, "dur": 15.5, "audio": "voice", "grade": "crisp_day",
     "overlay": "ch_start", "desc": "第1区スタート号砲＆飛び出し（ライブ実況）"},

    # 04: Leg 1 砂場りた (pack run + final stretch 2nd-place chase + ultra-tight Iida-only 1->2 handoff!)
    {"id": "04a_leg1_pack", "src": "m2", "in": 4958.0, "dur": 6.0, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区 砂場りた 集団力走"},
    {"id": "04b_leg1_run2", "src": "m1", "in": 3106.0, "dur": 8.5, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区 砂場りた 終盤2位激走"},
    {"id": "04c_leg1_ho",   "src": "m1", "in": 3126.6, "dur": 2.2, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区→第2区 タスキリレー（砂場りた→山内悠良・飯田下伊那のみ）"},

    # 05: Leg 2 山内悠良 (solo bridge lead + front duel + clean 2->3 handoff, zero overlap with 06a!)
    {"id": "05a_leg2_bridge", "src": "m1", "in": 3332.0, "dur": 8.0, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg02", "desc": "第2区 山内悠良 橋上トップ激走"},
    {"id": "05b_leg2_duel",   "src": "m1", "in": 3603.0, "dur": 6.8, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg02", "desc": "第2区 山内悠良 熾烈な先頭争い"},
    {"id": "05c_leg2_ho",     "src": "m1", "in": 4789.8, "dur": 4.2, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg02", "desc": "第2区→第3区 タスキリレー（山内悠良→鳥海宏陽・飯田下伊那のみ）"},

    # 06: Leg 3 鳥海宏陽 (fresh launch after 4794.0 + 3rd-place chase run + clean 3->4 handoff!)
    {"id": "06a_leg3_start", "src": "m1", "in": 4794.2, "dur": 2.4,  "audio": "mute", "grade": "crisp_day",
     "overlay": "leg03", "desc": "第3区 鳥海宏陽 力強い駆け出し"},
    {"id": "06b_leg3_run",   "src": "m1", "in": 5363.5, "dur": 10.8, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg03", "desc": "第3区 鳥海宏陽 終盤3位追走激走"},
    {"id": "06c_leg3_ho",    "src": "m1", "in": 5384.0, "dur": 3.0,  "audio": "mute", "grade": "crisp_day",
     "overlay": "leg03", "desc": "第3区→第4区 タスキリレー（鳥海宏陽→代田真司・飯田下伊那のみ）"},

    # 07: Leg 4 代田真司 (expanded crisp solo closeup run + tight 4->5 handoff cutting before trailing team!)
    {"id": "07a_leg4_run", "src": "m1", "in": 6694.0, "dur": 14.5, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg04", "desc": "第4区 代田真司 雨中の正面激走"},
    {"id": "07b_leg4_ho",  "src": "m1", "in": 6819.5, "dur": 4.1,  "audio": "mute", "grade": "rain_boost",
     "overlay": "leg04", "desc": "第4区→第5区 タスキリレー（代田真司→山本蒼天・飯田下伊那のみ）"},

    # 08: Leg 5 山本蒼天 主将 (15.68km longest stage: official nameplate run + clean 5->6 handoff, zero overlap with 09a!)
    {"id": "08a_leg5_run", "src": "m1", "in": 8080.0, "dur": 13.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg05", "desc": "第5区 山本蒼天（主将）最長区間15.68km激走"},
    {"id": "08b_leg5_ho",  "src": "m1", "in": 9825.8, "dur": 5.8,  "audio": "mute", "grade": "rain_boost",
     "overlay": "leg05", "desc": "第5区→第6区 タスキリレー（山本蒼天→下嶋優菜・飯田下伊那のみ）"},

    # 09: Leg 6 下嶋優菜 (launch stride + final sprint & clean 6->7 handoff to Teranishi!)
    {"id": "09a_leg6_start", "src": "m1", "in": 9831.8,  "dur": 4.4,  "audio": "mute", "grade": "rain_boost",
     "overlay": "leg06", "desc": "第6区 下嶋優菜 雨中力走スタート"},
    {"id": "09b_leg6_ho",    "src": "m1", "in": 10474.0, "dur": 13.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg06", "desc": "第6区 下嶋優菜 終盤激走→第7区 寺西諒祐 逆転へのタスキリレー"},

    # 10: ★ Leg 7 寺西諒祐 (Balanced Hero Highlight ~37s: real overtake WITH expert commentary + solo lead + 7->8 handoff!)
    {"id": "10a_leg7_pass_comm", "src": "m1", "in": 10990.0, "dur": 27.5, "audio": "voice", "grade": "rain_hero",
     "overlay": "leg07_ov", "desc": "★第7区 寺西諒祐 先頭を抜き去り首位奪取！（実況＆解説者・白佐氏コメント入り）"},
    {"id": "10b_leg7_solo",      "src": "m2", "in": 5211.0,  "dur": 4.5,  "audio": "mute",  "grade": "rain_hero",
     "overlay": "leg07",    "desc": "第7区 寺西諒祐 単独首位独走"},
    {"id": "10c_leg7_ho",        "src": "m2", "in": 5220.0,  "dur": 5.5,  "audio": "mute",  "grade": "rain_hero",
     "overlay": "leg07",    "desc": "第7区→第8区 首位タスキリレー（寺西諒祐→城田陸斗・飯田下伊那のみ）"},

    # 11: Leg 8 城田陸斗 (live closeup solo lead + late stage run + clean 8->9 handoff!)
    {"id": "11a_leg8_run1", "src": "m1", "in": 13552.0, "dur": 8.5, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg08", "desc": "第8区 城田陸斗 総合1位正面激走"},
    {"id": "11b_leg8_run2", "src": "m1", "in": 14422.5, "dur": 5.5, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg08", "desc": "第8区 城田陸斗 首位独走の力走"},
    {"id": "11c_leg8_ho",   "src": "m2", "in": 5258.5,  "dur": 5.2, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg08", "desc": "第8区→第9区 タスキリレー（城田陸斗→松島和哉・飯田下伊那のみ）"},

    # 12: Leg 9 松島和哉 (crisp live closeup solo lead + clean 9->10 handoff!)
    {"id": "12a_leg9_run", "src": "m1", "in": 14571.0, "dur": 13.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg09", "desc": "第9区 松島和哉 総合1位クローズアップ激走"},
    {"id": "12b_leg9_ho",  "src": "m1", "in": 15075.0, "dur": 6.0,  "audio": "mute", "grade": "rain_boost",
     "overlay": "leg09", "desc": "第9区→第10区 タスキリレー（松島和哉→筒井崇文・飯田下伊那のみ）"},

    # 13: Leg 10 筒井崇文 (police-escorted solo lead + force run & clean 10->11 handoff!)
    {"id": "13a_leg10_run",    "src": "m1", "in": 15642.0, "dur": 9.5,  "audio": "mute", "grade": "rain_boost",
     "overlay": "leg10", "desc": "第10区 筒井崇文 雨中タフ区間正面激走"},
    {"id": "13b_leg10_run_ho", "src": "m2", "in": 5274.0,  "dur": 10.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg10", "desc": "第10区 筒井崇文 力走→第11区 原謙二郎 タスキリレー"},

    # 14: Leg 11 原謙二郎 (Daimon Pass closeup Bib 6-11 + clean 11->12 handoff!)
    {"id": "14a_leg11_run", "src": "m1", "in": 18200.0, "dur": 12.0, "audio": "mute", "grade": "mist_hero",
     "overlay": "leg11", "desc": "第11区 原謙二郎 大門峠越えクローズアップ激走"},
    {"id": "14b_leg11_ho",  "src": "m2", "in": 5301.0,  "dur": 7.0,  "audio": "mute", "grade": "mist_hero",
     "overlay": "leg11", "desc": "第11区→第12区 タスキリレー（原謙二郎→熊谷駿汰・飯田下伊那のみ）"},

    # 15: Leg 12 熊谷駿汰 (Stage Win & NEW RECORD! — crisp live closeup + clean 12->13 handoff!)
    {"id": "15a_leg12_run1", "src": "m1", "in": 19899.5, "dur": 4.5, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg12", "desc": "第12区 熊谷駿汰 区間賞・区間新の快走"},
    {"id": "15b_leg12_run2", "src": "m1", "in": 20063.0, "dur": 8.0, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg12", "desc": "第12区 熊谷駿汰 渾身の正面クローズアップ激走"},
    {"id": "15c_leg12_ho",   "src": "m1", "in": 20162.5, "dur": 7.5, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg12", "desc": "第12区→第13区 タスキリレー（熊谷駿汰→仁科利弥・飯田下伊那のみ）"},

    # 16: Leg 13 仁科利弥 (NEW RECORD! + LIVE 13->14 final handoff — 100% Iida-Shimoina ONLY, ZERO 2nd-place team!)
    {"id": "16a_leg13_run", "src": "m2", "in": 5338.0, "dur": 12.0, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg13", "desc": "第13区 仁科利弥 区間新の激走"},
    {"id": "16b_leg13_ho",  "src": "m2", "in": 82.0,   "dur": 7.2,  "audio": "mute", "grade": "rain_hero",
     "overlay": "leg13", "desc": "第13区→最終14区 魂のラストタスキリレー（仁科利弥→早野吉信・飯田下伊那のみ）"},

    # 17: Leg 14 Anchor 早野吉信 (crisp live closeup + police-escorted last run!)
    {"id": "17a_leg14_cu",  "src": "m2", "in": 236.0,  "dur": 10.5, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg14", "desc": "最終14区 早野吉信 堂々の正面クローズアップ激走"},
    {"id": "17b_leg14_run", "src": "m2", "in": 5374.0, "dur": 9.0,  "audio": "mute", "grade": "rain_hero",
     "overlay": "leg14", "desc": "最終14区 早野吉信 歓喜のゴールへ向けたラストラン"},

    # 18: ★ Climax — Finish Tape & Victory Embrace
    {"id": "18_goal_tape", "src": "m2", "in": 2507.0, "dur": 28.2, "audio": "cheers", "grade": "victory_glow",
     "overlay": "victory_goal", "desc": "★歓喜のゴールテープ＆仲間との抱擁（ライブ実況・早野コール）"},

    # 19: ★ Climax — Doage
    {"id": "19_doage", "src": "m2", "in": 2571.4, "dur": 33.6, "audio": "cheers", "grade": "victory_glow",
     "overlay": "victory_doage", "desc": "★早野選手＆松山監督の歓喜の胴上げ（ライブ実況・歓声）"},

    # 20: Championship Interviews (Coach Matsuyama -> Captain Yamamoto)
    {"id": "20a_iv_coach",   "src": "m2", "in": 3692.8, "dur": 15.7, "audio": "voice", "grade": "interview_clean",
     "overlay": "iv_coach", "desc": "松山克敏 監督 優勝インタビュー"},
    {"id": "20b_iv_captain", "src": "m2", "in": 3765.0, "dur": 10.2, "audio": "voice", "grade": "interview_clean",
     "overlay": "iv_captain", "desc": "山本蒼天 主将 優勝インタビュー"},

    # 21: Emotional Finale — Team Group Photo & Full 14-Runner End Roll
    {"id": "21a_team_photo", "src": "m2", "in": 5616.0, "dur": 10.0, "audio": "mute", "grade": "victory_glow",
     "overlay": "end_card1", "desc": "飯田下伊那チーム 優勝記念集合カット"},
    {"id": "21b_end_roll",   "src": "m2", "in": 2336.0, "dur": 18.0, "audio": "mute", "grade": "dark_endroll",
     "overlay": "end_roll", "desc": "全14選手エンドロール＆祝賀会開宴メッセージ"},

    # 22: Closing Text-Only Card (pure text screen "To the Next Road", NO footage behind!)
    {"id": "22_next_road", "src": "title_end", "in": 0.0, "dur": 6.5, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "締めテキストのみ（To the Next Road — 栄光のタスキは、次なる道へ —）"},
]

# Convert all clips to exact EVEN integer frames at 30000/1001 fps (0 gaps!)
timeline_frame = 0
for c in CLIPS:
    in_f = sec_to_frames(c["in"])
    in_f = in_f - (in_f % 2)
    dur_f = sec_to_frames(c["dur"])
    dur_f = max(2, dur_f - (dur_f % 2))
    c["in_frame"] = in_f
    c["dur_frames"] = dur_f
    c["out_frame"] = in_f + dur_f - 1
    c["rec_start_frame"] = timeline_frame
    c["rec_end_frame"] = timeline_frame + dur_f - 1
    c["rec_start_sec"] = timeline_frame / FPS
    c["rec_dur_sec"] = dur_f / FPS
    timeline_frame += dur_f

TOTAL_FRAMES = timeline_frame
TOTAL_SEC = TOTAL_FRAMES / FPS
TOTAL_SAMPLES = int(round(TOTAL_SEC * SR))
print(f"Total clips: {len(CLIPS)} | Total frames: {TOTAL_FRAMES} | Total duration: {TOTAL_SEC:.2f}s ({int(TOTAL_SEC//60)}:{TOTAL_SEC%60:05.2f})")

# Verify ZERO adjacent same-source frame overlaps (no time-rewind!)
for prev_c, cur_c in zip(CLIPS, CLIPS[1:]):
    if prev_c["src"] == cur_c["src"] and prev_c["src"] in ("m1", "m2"):
        if cur_c["in_frame"] <= prev_c["out_frame"] and cur_c["out_frame"] >= prev_c["in_frame"]:
            raise AssertionError(
                f"Overlap detected between {prev_c['id']} ({prev_c['in_frame']}..{prev_c['out_frame']}) "
                f"and {cur_c['id']} ({cur_c['in_frame']}..{cur_c['out_frame']})"
            )
print("Adjacent source frame overlap check: 0 overlaps (PASS)")

# Print per-leg summary for balance check
leg_secs = {}
for c in CLIPS:
    ov = c.get("overlay") or c["id"]
    if ov.startswith("leg"):
        k = ov[:5]
        leg_secs[k] = leg_secs.get(k, 0.0) + c["rec_dur_sec"]
for k in sorted(leg_secs):
    print(f"  {k}: {leg_secs[k]:.1f}s")

edl_path = os.path.join(PROJ_DIR, "master_edl.json")
with open(edl_path, "w", encoding="utf-8") as f:
    json.dump({
        "fps_num": FPS_NUM, "fps_den": FPS_DEN, "fps": FPS,
        "total_frames": TOTAL_FRAMES, "total_sec": TOTAL_SEC,
        "f1": F1, "f2": F2, "clips": CLIPS
    }, f, ensure_ascii=False, indent=2)
print("Saved", edl_path)

# ---------------- AUDIO ENGINE ----------------
def read_wav_f32(path):
    with wave.open(path, "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 2:
        arr = arr.reshape(-1, 2)
    else:
        arr = np.stack([arr, arr], axis=1)
    return arr, sr

def write_wav_24bit(path, arr, sr=48000):
    arr = np.clip(arr, -0.9999, 0.9999)
    scaled = (arr * 8388607.0).astype(np.int32)
    b = scaled.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(sr)
        wf.writeframes(b)

def load_bgm_stereo(mp3_path):
    tmp_wav = os.path.join(AUDIO_DIR, "_tmp_bgm.wav")
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", mp3_path, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", tmp_wav
    ], check=True)
    arr, _ = read_wav_f32(tmp_wav)
    os.remove(tmp_wav)
    return arr

def polish_voice(arr, mode="voice"):
    # Broadcast DSP chain: HPF 95Hz + LPF 11.5kHz + vocal presence + soft-knee comp + true-peak ceiling
    b_hp, a_hp = butter(3, 95.0 / (SR / 2), btype="high")
    b_lp, a_lp = butter(3, 11500.0 / (SR / 2), btype="low")
    out = np.zeros_like(arr)
    for ch in range(2):
        x = filtfilt(b_hp, a_hp, arr[:, ch])
        x = filtfilt(b_lp, a_lp, x)
        b_p, a_p = butter(2, [1600.0 / (SR / 2), 4200.0 / (SR / 2)], btype="band")
        band = filtfilt(b_p, a_p, x)
        if mode == "voice":
            x = x + 0.28 * band
        elif mode == "cheers":
            x = x + 0.14 * band
        out[:, ch] = x

    rms = np.sqrt(np.mean(out**2) + 1e-12)
    target_db = -17.5 if mode == "vtr" else (-16.2 if mode == "voice" else -15.5)
    gain = (10 ** (target_db / 20.0)) / rms
    gain = min(gain, 4.5)
    out = out * gain

    peak = np.max(np.abs(out))
    if peak > 0.78:
        out = np.tanh(out / 0.88) * 0.85
    return out

# 1. Build A1_live_voice_master.wav
a1 = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
bgm_duck_env = np.ones(TOTAL_SAMPLES, dtype=np.float32)

for c in CLIPS:
    start_smp = int(round(c["rec_start_sec"] * SR))
    dur_smp = int(round(c["rec_dur_sec"] * SR))
    end_smp = min(start_smp + dur_smp, TOTAL_SAMPLES)
    actual_smp = end_smp - start_smp

    if c["audio"] == "mute":
        continue

    src_path = F1 if c["src"] == "m1" else F2
    tmp_wav = os.path.join(AUDIO_DIR, f"_tmp_{c['id']}.wav")
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{c['in_frame']/FPS:.6f}", "-t", f"{c['dur_frames']/FPS:.6f}",
        "-i", src_path,
        "-filter_complex", "[0:a:0][0:a:1]amerge=inputs=2[a]",
        "-map", "[a]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", tmp_wav
    ], check=True)
    seg, _ = read_wav_f32(tmp_wav)
    os.remove(tmp_wav)

    if len(seg) < actual_smp:
        seg = np.pad(seg, ((0, actual_smp - len(seg)), (0, 0)))
    else:
        seg = seg[:actual_smp]

    seg = polish_voice(seg, mode=c["audio"])

    fade_n = min(int(0.18 * SR), actual_smp // 4)
    if fade_n > 0:
        seg[:fade_n] *= np.linspace(0.0, 1.0, fade_n)[:, None]
        seg[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]

    a1[start_smp:end_smp] += seg

    if c["audio"] == "vtr":
        bgm_duck_env[start_smp:max(start_smp, end_smp - int(1.5 * SR))] = 0.0
    elif c["audio"] == "voice":
        # Commentary / Expert analyst / Interviews -> duck BGM cleanly (-15 dB = 0.18) so voice is crystal clear!
        bgm_duck_env[start_smp:end_smp] = np.minimum(bgm_duck_env[start_smp:end_smp], 0.18)
    elif c["audio"] == "cheers":
        bgm_duck_env[start_smp:end_smp] = np.minimum(bgm_duck_env[start_smp:end_smp], 0.42)

# Smooth ducking envelope (0.8s moving average)
win = int(0.8 * SR)
cs = np.cumsum(np.pad(bgm_duck_env, (win // 2, win - win // 2), mode="edge"))
bgm_duck_smooth = (cs[win:] - cs[:-win]) / win

# 2. Build A2_bgm_3act_master.wav
print("Loading Scott Buckley 3-Act Orchestral BGM tracks...")
bgm1 = load_bgm_stereo(os.path.join(BGM_DIR, "a_kind_of_hope.mp3"))    # 342.6s (Act 0/1: OP & Legs 1-6)
bgm2 = load_bgm_stereo(os.path.join(BGM_DIR, "bring_me_the_sky.mp3"))  # 232.2s (Act 2: Leg 7 Overtake -> Leg 13)
bgm3 = load_bgm_stereo(os.path.join(BGM_DIR, "clear_skies.mp3"))       # 195.0s (Act 3/4: Leg 14 -> Goal -> To the Next Road)

def norm_track(arr, target_db=-16.0):
    rms = np.sqrt(np.mean(arr**2) + 1e-12)
    return arr * ((10 ** (target_db / 20.0)) / rms)

bgm1 = norm_track(bgm1, -16.5)
bgm2 = norm_track(bgm2, -15.5)
bgm3 = norm_track(bgm3, -15.0)

a2 = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)

t_vtr_end = [c for c in CLIPS if c["id"] == "02_intro_vtr"][0]["rec_start_sec"] + [c for c in CLIPS if c["id"] == "02_intro_vtr"][0]["rec_dur_sec"]
t_leg7    = [c for c in CLIPS if c["id"] == "10a_leg7_pass_comm"][0]["rec_start_sec"]
t_leg14   = [c for c in CLIPS if c["id"] == "17a_leg14_cu"][0]["rec_start_sec"]
t_goal    = [c for c in CLIPS if c["id"] == "18_goal_tape"][0]["rec_start_sec"]
print(f"Musical landmarks -> VTR_end: {t_vtr_end:.1f}s | Leg7: {t_leg7:.1f}s | Leg14: {t_leg14:.1f}s | Goal: {t_goal:.1f}s | End: {TOTAL_SEC:.1f}s")

def place_bgm(dst, src, dst_start_s, src_start_s, dur_s, fi_s=2.0, fo_s=3.0):
    ds = int(round(dst_start_s * SR))
    ss = int(round(src_start_s * SR))
    n  = int(round(dur_s * SR))
    n  = min(n, len(dst) - ds, len(src) - ss)
    if n <= 0:
        return
    seg = src[ss:ss+n].copy()
    fi = min(int(fi_s * SR), n // 3)
    fo = min(int(fo_s * SR), n // 3)
    if fi > 0:
        seg[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    if fo > 0:
        seg[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    dst[ds:ds+n] += seg

# OP Title (0..7.5s): noble piano opening of a_kind_of_hope
place_bgm(a2, bgm1, 0.0, 0.0, 7.8, fi_s=0.6, fo_s=1.8)

# Act 1 (VTR_end - 1.5s .. Leg7 + 2.5s): a_kind_of_hope (~130s needed, track is 342s!)
act1_start = t_vtr_end - 1.5
act1_dur = (t_leg7 + 2.5) - act1_start
place_bgm(a2, bgm1, act1_start, 45.0, act1_dur, fi_s=2.0, fo_s=3.5)

# Act 2 (Leg7 - 1.5s .. Leg14 + 2.5s): bring_me_the_sky (~155s needed, track is 232s!)
act2_start = t_leg7 - 1.5
act2_dur = (t_leg14 + 2.5) - act2_start
src2_start = max(0.0, min(42.0, len(bgm2)/SR - act2_dur - 2.0))
place_bgm(a2, bgm2, act2_start, src2_start, act2_dur, fi_s=3.5, fo_s=3.5)

# Act 3 & 4 (Leg14 - 1.5s .. End): clear_skies (~144s needed, track is 195s -> graceful orchestral finish right on "To the Next Road"!)
act3_start = t_leg14 - 1.5
act3_dur = TOTAL_SEC - act3_start
src3_start = max(0.0, len(bgm3)/SR - act3_dur - 0.5)
place_bgm(a2, bgm3, act3_start, src3_start, act3_dur, fi_s=3.5, fo_s=5.0)

# Apply smooth ducking envelope + gentle overall gain & true-peak ceiling
a2 = a2 * bgm_duck_smooth[:, None] * 0.85
a2 = np.tanh(a2 / 0.90) * 0.86

a1_path = os.path.join(AUDIO_DIR, "A1_live_voice_master.wav")
a2_path = os.path.join(AUDIO_DIR, "A2_bgm_3act_master.wav")
write_wav_24bit(a1_path, a1, SR)
write_wav_24bit(a2_path, a2, SR)

mix = np.clip(a1 + a2, -0.99, 0.99)
mix_path = os.path.join(AUDIO_DIR, "_preview_full_mix.wav")
write_wav_24bit(mix_path, mix, SR)
print("Wrote A1, A2, and preview mix!")

res = subprocess.run([
    "ffmpeg", "-hide_banner", "-i", mix_path,
    "-af", "ebur128=peak=true", "-f", "null", "-"
], capture_output=True, text=True)
for line in res.stderr.splitlines()[-12:]:
    if line.strip():
        print("  EBU128:", line.strip())

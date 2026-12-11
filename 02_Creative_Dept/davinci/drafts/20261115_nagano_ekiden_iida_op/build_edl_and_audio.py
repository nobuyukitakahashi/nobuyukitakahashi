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

# Master EDL v3:
# - 100% LIVE broadcast footage (strictly monotonic timestamps: m1 ascending -> m2 ascending, ZERO highlight clips!)
# - 100% verified Bib 6 (飯田下伊那) across all 14 runners & all 13 relay handoffs (ZERO Bib 8 / other team!)
# - Exact frame-accurate `overlay_split: [before_ov, handoff_offset_sec, after_ov]` on every handoff clip so
#   the bottom-right runner nameplate switches at the EXACT instant the tasuki passes from runner N to runner N+1!
CLIPS = [
    # 01: OP Title ONLY
    {"id": "01_op_title", "src": "title_op", "in": 0.0, "dur": 6.5, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "OPタイトルのみ（第75回長野県縦断駅伝競走大会 / 飯田下伊那チーム / VICTORY ROAD）"},

    # 02: Team Intro VTR (m1 @ 1658.0s)
    {"id": "02_intro_vtr", "src": "m1", "in": 1658.0, "dur": 55.8, "audio": "vtr", "grade": "warm_clean",
     "overlay": None, "desc": "飯田下伊那チーム紹介VTR（決意表明・円陣）"},

    # 03: Leg 1 Start Gun & Live Commentary (m1 @ 2704.0s = Race Time 00:00:00)
    {"id": "03_start_gun", "src": "m1", "in": 2704.0, "dur": 15.5, "audio": "voice", "grade": "crisp_day",
     "overlay": "ch_start", "desc": "第1区スタート号砲＆飛び出し（ライブ実況）"},

    # 04: Leg 1 砂場りた (Bib 6-1, 100% monotonic live shots: 00:02:22 -> 00:05:24 -> 00:06:38 -> 00:06:57 handoff!)
    {"id": "04a_leg1_early", "src": "m1", "in": 2850.0, "dur": 6.2, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区 砂場りた 序盤集団力走（00:02:22）"},
    {"id": "04b_leg1_mid",   "src": "m1", "in": 3032.5, "dur": 6.5, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区 砂場りた 白バイ直後で先頭集団牽引（00:05:24）"},
    {"id": "04c_leg1_chase", "src": "m1", "in": 3106.0, "dur": 6.2, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg01", "desc": "第1区 砂場りた 終盤2位猛追（00:06:38）"},
    {"id": "04d_ho_1to2",    "src": "m1", "in": 3123.9, "dur": 3.2, "audio": "mute", "grade": "crisp_day",
     "overlay": None, "overlay_split": ["leg01", 1.4, "leg02"],
     "desc": "第1中継所 タスキ渡し（砂場りた6-1→山内悠良6-2 水色タスキ m1@3125.3s切替・後続8番前カット）"},

    # 05: Leg 2 山内悠良 (Bib 6-2: 00:10:24 bridge lead -> 00:14:55 front duel -> 00:34:44 handoff to Toriumi!)
    {"id": "05a_leg2_bridge", "src": "m1", "in": 3332.0, "dur": 8.0, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg02", "desc": "第2区 山内悠良 橋上単独トップ激走（00:10:24）"},
    {"id": "05b_leg2_duel",   "src": "m1", "in": 3603.0, "dur": 6.8, "audio": "mute", "grade": "crisp_day",
     "overlay": "leg02", "desc": "第2区 山内悠良 先頭デッドヒート（00:14:55）"},
    {"id": "05c_ho_2to3",     "src": "m1", "in": 4788.5, "dur": 8.0, "audio": "mute", "grade": "crisp_day",
     "overlay": None, "overlay_split": ["leg02", 3.7, "leg03"],
     "desc": "第2中継所 タスキ渡し＆3区発走（山内悠良→鳥海宏陽 m1@4792.2s切替）"},

    # 06: Leg 3 鳥海宏陽 (Bib 6-3: 00:44:18 chase run -> GENUINE 6-3->6-4 light-blue tasuki handoff at m1@5383.0s & Shirota 6-4 stride out to 5386.9s!)
    {"id": "06a_leg3_and_ho_3to4", "src": "m1", "in": 5365.5, "dur": 21.4, "audio": "mute", "grade": "crisp_day",
     "overlay": None, "overlay_split": ["leg03", 17.5, "leg04"],
     "desc": "第3区 鳥海宏陽 終盤追走→第3中継所 タスキ渡し＆4区代田発走（鳥海6-3→代田6-4 水色タスキ m1@5383.0s切替）"},

    # 07: Leg 4 代田真司 (GENUINE Bib 6-4 bridge run m1@6231.0s + 4->5 handoff to Captain Yamamoto at m1@6822.2s!)
    {"id": "07a_leg4_run", "src": "m1", "in": 6231.0, "dur": 13.6, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg04", "desc": "第4区 代田真司（ゼッケン6-4）千曲川橋上力走（00:58:43）"},
    {"id": "07b_ho_4to5",  "src": "m1", "in": 6818.5, "dur": 5.2,  "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg04", 3.7, "leg05"],
     "desc": "第4中継所 タスキ渡し（代田真司→山本蒼天 m1@6822.2s切替）"},

    # 08: Leg 5 山本蒼天 主将 (Bib 6-5: 15.68km run m1@8080.0s + 5->6 handoff & Shimojima fist-pump start!)
    {"id": "08a_leg5_run", "src": "m1", "in": 8080.0, "dur": 15.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg05", "desc": "第5区 山本蒼天（主将・ゼッケン6-5）最長区間15.68km力走（01:29:32）"},
    {"id": "08b_ho_5to6",  "src": "m1", "in": 9825.0, "dur": 11.0, "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg05", 2.3, "leg06"],
     "desc": "第5中継所 タスキ渡し＆6区ガッツポーズ発走（山本蒼天→下嶋優菜 m1@9827.3s切替・末尾他チーム切替前カット）"},

    # 09: Leg 6 下嶋優菜 (Bib 6-6: solo final sprint into Station 6 + 6->7 handoff to Teranishi at m1@10480.5s!)
    {"id": "09a_leg6_and_ho_6to7", "src": "m1", "in": 10471.5, "dur": 13.0, "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg06", 9.0, "leg07"],
     "desc": "第6区 下嶋優菜 終盤力走→第6中継所 タスキ渡し（下嶋優菜→寺西諒祐 m1@10480.5s切替）"},

    # 10: ★ Leg 7 寺西諒祐 (Bib 6-7: live overtake with commentary + GENUINE live solo lead + GENUINE live 7->8 handoff!)
    {"id": "10a_leg7_overtake", "src": "m1", "in": 10990.0, "dur": 27.5, "audio": "voice", "grade": "rain_hero",
     "overlay": "leg07_ov", "desc": "★第7区 寺西諒祐 先頭を抜き去り首位奪取！（実況＆白佐氏解説入り・右下枠）"},
    {"id": "10b_leg7_solo",     "src": "m1", "in": 12581.0, "dur": 7.6,  "audio": "mute",  "grade": "rain_hero",
     "overlay": "leg07",    "desc": "第7区 寺西諒祐（ゼッケン6-7）単独首位独走生中継（02:44:33）"},
    {"id": "10c_ho_7to8",       "src": "m1", "in": 12858.8, "dur": 6.4,  "audio": "mute",  "grade": "rain_hero",
     "overlay": None, "overlay_split": ["leg07", 1.5, "leg08"],
     "desc": "第7中継所 首位タスキ渡し生中継（寺西諒祐→城田陸斗 m1@12860.3s切替）"},

    # 11: Leg 8 城田陸斗 (Bib 6-8: live runs + GENUINE live 8->9 handoff at m1@14485.3s!)
    {"id": "11a_leg8_run1", "src": "m1", "in": 13552.0, "dur": 7.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg08", "desc": "第8区 城田陸斗（ゼッケン6-8）総合1位正面激走（03:00:44）"},
    {"id": "11b_leg8_run2", "src": "m1", "in": 14422.5, "dur": 5.0, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg08", "desc": "第8区 城田陸斗 終盤首位独走（03:15:15）"},
    {"id": "11c_ho_8to9",   "src": "m1", "in": 14481.5, "dur": 8.0, "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg08", 3.8, "leg09"],
     "desc": "第8中継所 タスキ渡し生中継（城田陸斗→松島和哉 m1@14485.3s切替）"},

    # 12: Leg 9 松島和哉 (Bib 6-9: live closeup + live 9->10 handoff at m1@15076.8s!)
    {"id": "12a_leg9_run", "src": "m1", "in": 14571.0, "dur": 12.6, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg09", "desc": "第9区 松島和哉（ゼッケン6-9）首位クローズアップ激走（右下枠・頭部隠れゼロ）"},
    {"id": "12b_ho_9to10", "src": "m1", "in": 15074.0, "dur": 6.4,  "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg09", 2.8, "leg10"],
     "desc": "第9中継所 タスキ渡し生中継（松島和哉→筒井崇文 m1@15076.8s切替）"},

    # 13: Leg 10 筒井崇文 (Bib 6-10: mid & late climb runs + GENUINE live 10->11 handoff at m1@16649.0s!)
    {"id": "13a_leg10_run1", "src": "m1", "in": 15642.0, "dur": 7.6, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg10", "desc": "第10区 筒井崇文（ゼッケン6-10）雨中タフ区間正面激走（03:35:34）"},
    {"id": "13b_leg10_run2", "src": "m1", "in": 16600.0, "dur": 4.6, "audio": "mute", "grade": "rain_boost",
     "overlay": "leg10", "desc": "第10区 筒井崇文 終盤霧の上り坂力走（03:51:32）"},
    {"id": "13c_ho_10to11",  "src": "m1", "in": 16643.5, "dur": 9.0, "audio": "mute", "grade": "rain_boost",
     "overlay": None, "overlay_split": ["leg10", 5.5, "leg11"],
     "desc": "第10中継所 タスキ渡し生中継（筒井崇文→原謙二郎 m1@16649.0s切替）"},

    # 14: Leg 11 原謙二郎 (Bib 6-11: Daimon Pass run + GENUINE live 11->12 handoff at m1@18934.3s — ZERO Bib 8!)
    {"id": "14a_leg11_run", "src": "m1", "in": 18200.0, "dur": 12.4, "audio": "mute", "grade": "mist_hero",
     "overlay": "leg11", "desc": "第11区 原謙二郎（ゼッケン6-11）大門峠越えクローズアップ激走（04:18:12）"},
    {"id": "14b_ho_11to12", "src": "m1", "in": 18930.5, "dur": 7.0,  "audio": "mute", "grade": "mist_hero",
     "overlay": None, "overlay_split": ["leg11", 3.8, "leg12"],
     "desc": "第11中継所 本物タスキ渡し生中継（原謙二郎→熊谷駿汰 m1@18934.3s切替）"},

    # 15: Leg 12 熊谷駿汰 (Bib 6-12: Stage Win & Record runs + live 12->13 handoff at m1@20165.3s — ZERO wide-shot bleed!)
    {"id": "15a_leg12_run1", "src": "m1", "in": 19899.9, "dur": 3.95, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg12", "desc": "第12区 熊谷駿汰（ゼッケン6-12）区間賞・区間新の快走（04:46:33・前後遠景切替完全除去）"},
    {"id": "15b_leg12_run2", "src": "m1", "in": 20063.0, "dur": 8.0, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg12", "desc": "第12区 熊谷駿汰 渾身の正面クローズアップ激走（04:49:16）"},
    {"id": "15c_ho_12to13",  "src": "m1", "in": 20162.0, "dur": 8.0, "audio": "mute", "grade": "rain_hero",
     "overlay": None, "overlay_split": ["leg12", 3.3, "leg13"],
     "desc": "第12中継所 タスキ渡し生中継（熊谷駿汰→仁科利弥 m1@20165.3s切替）"},

    # 16: Leg 13 仁科利弥 (Bib 6-13: LIVE closeup & late sprint + LIVE 13->14 final handoff at m2@86.8s!)
    {"id": "16a_leg13_run1", "src": "m1", "in": 21125.0, "dur": 7.6, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg13", "desc": "第13区 仁科利弥（ゼッケン6-13）区間新正面クローズアップ生中継（05:06:58）"},
    {"id": "16b_leg13_run2", "src": "m1", "in": 21574.5, "dur": 4.6, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg13", "desc": "第13区 仁科利弥 終盤ラストスパート生中継（05:14:27）"},
    {"id": "16c_ho_13to14",  "src": "m2", "in": 82.0,    "dur": 7.2, "audio": "mute", "grade": "rain_hero",
     "overlay": None, "overlay_split": ["leg13", 4.8, "leg14"],
     "desc": "第13中継所 ラストタスキ渡し生中継（仁科利弥→早野吉信 m2@86.8s切替）"},

    # 17: Leg 14 Anchor 早野吉信 (Bib 6-14: LIVE early closeup m2@236s + LIVE pre-stadium smiling final run m2@2472s!)
    {"id": "17a_leg14_cu",   "src": "m2", "in": 236.0,  "dur": 9.6, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg14", "desc": "最終14区 早野吉信（ゼッケン6-14）正面クローズアップ激走生中継（05:17:49）"},
    {"id": "17b_leg14_late", "src": "m2", "in": 2472.0, "dur": 9.6, "audio": "mute", "grade": "rain_hero",
     "overlay": "leg14", "desc": "最終14区 早野吉信 スタジアム直前・歓喜のラストラン生中継（05:55:05）"},

    # 18: ★ Climax — Finish Tape & Victory Embrace (m2 @ 2507.0s -> Finish 05:56:05!)
    {"id": "18_goal_tape", "src": "m2", "in": 2507.0, "dur": 28.2, "audio": "cheers", "grade": "victory_glow",
     "overlay": "victory_goal", "desc": "★歓喜のゴールテープ＆仲間との抱擁（ライブ実況・早野コール・右下枠）"},

    # 19: ★ Climax — Doage (m2 @ 2571.4s)
    {"id": "19_doage", "src": "m2", "in": 2571.4, "dur": 33.6, "audio": "cheers", "grade": "victory_glow",
     "overlay": "victory_doage", "desc": "★早野選手＆松山監督の歓喜の胴上げ（ライブ実況・歓声・右下枠）"},

    # 20: Championship Interviews (m2 @ 3692.8s -> 3765.0s)
    {"id": "20a_iv_coach",   "src": "m2", "in": 3692.8, "dur": 15.7, "audio": "voice", "grade": "interview_clean",
     "overlay": "iv_coach", "desc": "松山克敏 監督 優勝インタビュー（右下枠）"},
    {"id": "20b_iv_captain", "src": "m2", "in": 3765.0, "dur": 10.2, "audio": "voice", "grade": "interview_clean",
     "overlay": "iv_captain", "desc": "山本蒼天 主将 優勝インタビュー（右下枠）"},

    # 21: Finale — Hayano Finish Tape Break Slow-Motion & Freeze, Team Group Photo, & Pure Cinema Dark 14-Runner End Roll
    {"id": "21a_finale_tape", "src": "finale_tape", "in": 0.0, "dur": 10.0, "audio": "mute", "grade": "victory_glow",
     "overlay": "end_card1", "desc": "★ラストシーン：最終14区・早野吉信選手 ゴールテープ切断スローモーション＆フリーズ"},
    {"id": "21ab_team_photo", "src": "team_photo", "in": 0.0, "dur": 20.02, "audio": "mute", "grade": "victory_photo",
     "overlay": None, "desc": "★飯田下伊那チーム 総合優勝記念集合写真（フィニッシュゲート前・16:9フルスクリーン20秒DaVinci滑らかズーム）"},
    {"id": "21b_end_roll",   "src": "end_roll", "in": 0.0, "dur": 16.0, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "全14選手エンドロール＆祝賀会記念メッセージ（純粋シネマ背景）"},

    # 22: Closing Text-Only Card ("To the Next Road")
    {"id": "22_next_road", "src": "title_end", "in": 0.0, "dur": 6.5, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "締めテキストのみ（To the Next Road — 栄光のタスキは、次なる道へ —）"},

    # 23: Final 3-Second White Thank-You & Furusato Sponsor CVN Card (Silent)
    {"id": "23_thanks_cvn", "src": "thanks_cvn", "in": 0.0, "dur": 3.0, "audio": "mute", "grade": "neutral",
     "overlay": None, "desc": "最終白背景エンドカード（感動をありがとう ／ ふるさとスポンサー cvn・3.00秒無音）"},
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
TOTAL_SAMPLES = int(TOTAL_SEC * SR)
print(f"Total clips: {len(CLIPS)} | Total frames: {TOTAL_FRAMES} | Total duration: {TOTAL_SEC:.2f}s ({int(TOTAL_SEC//60)}:{TOTAL_SEC%60:05.2f})")

# STRICT CHRONOLOGICAL MONOTONICITY ASSERTION:
# Every live clip MUST move strictly forward in time (m1 -> m2, and strictly increasing frame number within m1 and within m2!)
seen_m2 = False
last_out = {"m1": -1, "m2": -1}
for c in CLIPS:
    s = c["src"]
    if s not in ("m1", "m2"):
        continue
    if s == "m2":
        seen_m2 = True
    if s == "m1" and seen_m2:
        raise AssertionError(f"Chronological violation: {c['id']} reverted from m2 back to m1!")
    if c["in_frame"] <= last_out[s]:
        raise AssertionError(
            f"Chronological violation on {s} at {c['id']}: in_frame={c['in_frame']} <= previous out_frame={last_out[s]}"
        )
    last_out[s] = c["out_frame"]
print("STRICT CHRONOLOGICAL MONOTONICITY CHECK: 100% PASS (0 time-rewinds, 0 overlaps, 0 highlight inserts!)")

# Compute per-leg active screen time (based on exact handoff switches!)
leg_secs = {}
for c in CLIPS:
    if c.get("overlay_split"):
        ov_b, split_s, ov_a = c["overlay_split"]
        b_s = min(c["rec_dur_sec"], max(0.0, split_s))
        a_s = max(0.0, c["rec_dur_sec"] - b_s)
        if ov_b.startswith("leg"):
            leg_secs[ov_b[:5]] = leg_secs.get(ov_b[:5], 0.0) + b_s
        if ov_a.startswith("leg"):
            leg_secs[ov_a[:5]] = leg_secs.get(ov_a[:5], 0.0) + a_s
    else:
        ov = c.get("overlay") or ""
        if ov.startswith("leg"):
            leg_secs[ov[:5]] = leg_secs.get(ov[:5], 0.0) + c["rec_dur_sec"]

print("Exact runner active screen & nameplate durations:")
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
    gain = min((10 ** (target_db / 20.0)) / rms, 4.5)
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
        bgm_duck_env[start_smp:end_smp] = np.minimum(bgm_duck_env[start_smp:end_smp], 0.18)
    elif c["audio"] == "cheers":
        bgm_duck_env[start_smp:end_smp] = np.minimum(bgm_duck_env[start_smp:end_smp], 0.42)

win = int(0.8 * SR)
cs = np.cumsum(np.pad(bgm_duck_env, (win // 2, win - win // 2), mode="edge"))
bgm_duck_smooth = (cs[win:] - cs[:-win]) / win

# 2. Build A2_bgm_3act_master.wav
print("Loading Scott Buckley 3-Act Orchestral BGM tracks...")
bgm1 = load_bgm_stereo(os.path.join(BGM_DIR, "a_kind_of_hope.mp3"))    # 342.6s
bgm2 = load_bgm_stereo(os.path.join(BGM_DIR, "bring_me_the_sky.mp3"))  # 232.2s
bgm3 = load_bgm_stereo(os.path.join(BGM_DIR, "clear_skies.mp3"))       # 195.0s

def norm_track(arr, target_db=-16.0):
    rms = np.sqrt(np.mean(arr**2) + 1e-12)
    return arr * ((10 ** (target_db / 20.0)) / rms)

bgm1 = norm_track(bgm1, -16.5)
bgm2 = norm_track(bgm2, -15.5)
bgm3 = norm_track(bgm3, -15.0)

a2 = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)

t_vtr_end = [c for c in CLIPS if c["id"] == "02_intro_vtr"][0]["rec_start_sec"] + [c for c in CLIPS if c["id"] == "02_intro_vtr"][0]["rec_dur_sec"]
t_leg7    = [c for c in CLIPS if c["id"] == "10a_leg7_overtake"][0]["rec_start_sec"]
t_leg14   = [c for c in CLIPS if c["id"] == "17a_leg14_cu"][0]["rec_start_sec"]
t_goal    = [c for c in CLIPS if c["id"] == "18_goal_tape"][0]["rec_start_sec"]
c_next_rd = [c for c in CLIPS if c["id"] == "22_next_road"][0]
t_bgm_end = c_next_rd["rec_start_sec"] + c_next_rd["rec_dur_sec"]
bgm_end_smp = min(TOTAL_SAMPLES, int(round(t_bgm_end * SR)))
print(f"Musical landmarks -> VTR_end: {t_vtr_end:.1f}s | Leg7: {t_leg7:.1f}s | Leg14: {t_leg14:.1f}s | Goal: {t_goal:.1f}s | BGM_end: {t_bgm_end:.2f}s | End: {TOTAL_SEC:.2f}s")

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

place_bgm(a2, bgm1, 0.0, 0.0, 7.8, fi_s=0.6, fo_s=1.8)

act1_start = t_vtr_end - 1.5
act1_dur = (t_leg7 + 2.5) - act1_start
place_bgm(a2, bgm1, act1_start, 45.0, act1_dur, fi_s=2.0, fo_s=3.5)

act2_start = t_leg7 - 1.5
act2_dur = (t_leg14 + 2.5) - act2_start
src2_start = max(0.0, min(42.0, len(bgm2)/SR - act2_dur - 2.0))
place_bgm(a2, bgm2, act2_start, src2_start, act2_dur, fi_s=3.5, fo_s=3.5)

act3_start = t_leg14 - 1.5
act3_span_for_sync = t_bgm_end - act3_start
act3_dur = (t_bgm_end - 0.12) - act3_start
src3_start = max(0.0, len(bgm3)/SR - act3_span_for_sync - 0.5)
place_bgm(a2, bgm3, act3_start, src3_start, act3_dur, fi_s=3.5, fo_s=5.0)

a2 = a2 * bgm_duck_smooth[:, None] * 0.85
a2 = np.tanh(a2 / 0.90) * 0.86

# Enforce 100% pure digital silence during final 3.0s white card (23_thanks_cvn)
a1[bgm_end_smp:] = 0.0
a2[bgm_end_smp:] = 0.0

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

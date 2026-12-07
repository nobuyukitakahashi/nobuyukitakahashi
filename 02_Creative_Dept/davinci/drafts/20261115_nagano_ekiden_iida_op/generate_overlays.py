import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PROJ_DIR = r"h:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op"
GFX_DIR = os.path.join(PROJ_DIR, "graphics")
os.makedirs(GFX_DIR, exist_ok=True)

W, H = 1920, 1080
FONT_SERIF_B = r"C:\Windows\Fonts\yumindb.ttf"
FONT_SERIF_R = r"C:\Windows\Fonts\yumin.ttf"
FONT_SANS_B  = r"C:\Windows\Fonts\YuGothB.ttc"
FONT_SANS_M  = r"C:\Windows\Fonts\YuGothM.ttc"
FONT_UD_B    = r"C:\Windows\Fonts\BIZ-UDGothicB.ttc"

CRIMSON = (165, 24, 46, 242)
CRIMSON_DARK = (112, 14, 30, 245)
NAVY_GLASS = (11, 18, 34, 224)
GOLD = (242, 206, 122, 255)
GOLD_SOFT = (232, 192, 108, 185)
WHITE = (248, 249, 252, 255)
MUTED = (202, 210, 224, 245)
GOLD_BADGE_BG = (212, 162, 62, 245)
GOLD_BADGE_TXT = (18, 16, 12, 255)

def fnt(path, size):
    return ImageFont.truetype(path, size)

def draw_shadow_text(img, pos, text, font, fill=WHITE, shadow=(0, 0, 0, 180), offset=(2, 2), anchor="la"):
    d = ImageDraw.Draw(img)
    d.text((pos[0] + offset[0], pos[1] + offset[1]), text, font=font, fill=shadow, anchor=anchor)
    d.text(pos, text, font=font, fill=fill, anchor=anchor)

def draw_rounded_box(draw, xy, radius, fill, outline=None, width=2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

# 1. OP Title Card (op_title.png)
def make_op_title():
    img = Image.new("RGBA", (W, H), (8, 12, 22, 185))
    d = ImageDraw.Draw(img)
    # Subtle crimson radial glow bar behind center
    d.rectangle([0, 310, W, 770], fill=(22, 12, 22, 115))
    # Top & bottom gold rules
    d.rectangle([280, 315, W - 280, 318], fill=GOLD)
    d.rectangle([280, 762, W - 280, 765], fill=GOLD)
    # Corner ticks
    d.rectangle([280, 315, 360, 322], fill=CRIMSON)
    d.rectangle([W - 360, 758, W - 280, 765], fill=CRIMSON)

    draw_shadow_text(img, (W//2, 378), "2026.11.15   第75回 長野県縦断駅伝競走大会", fnt(FONT_SANS_M, 34), fill=GOLD, anchor="mm")
    draw_shadow_text(img, (W//2, 488), "飯田下伊那  総合優勝", fnt(FONT_SERIF_B, 108), fill=WHITE, offset=(4, 4), anchor="mm")

    # Crimson pill ribbon
    draw_rounded_box(d, [410, 566, W - 410, 634], 8, fill=CRIMSON, outline=GOLD, width=2)
    draw_shadow_text(img, (W//2, 600), "18年ぶり6度目の栄冠  ─  伝統コース最終回 109.82km 制覇", fnt(FONT_SANS_B, 34), fill=WHITE, anchor="mm")

    draw_shadow_text(img, (W//2, 706), "飯田下伊那チーム 優勝祝賀会   オープニングムービー", fnt(FONT_SERIF_B, 38), fill=MUTED, anchor="mm")
    img.save(os.path.join(GFX_DIR, "op_title.png"))

# 2. Start Chapter Card (ch_start.png)
def make_ch_start():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 420, 912, 1500, 1018
    draw_rounded_box(d, [x0, y0, x1, y1], 10, fill=NAVY_GLASS, outline=GOLD_SOFT, width=2)
    d.rounded_rectangle([x0, y0, x0 + 16, y1], radius=6, fill=CRIMSON)
    draw_shadow_text(img, (x0 + 48, y0 + 34), "START  ｜  信濃毎日新聞社前 → しんきん諏訪湖スタジアム", fnt(FONT_SANS_B, 30), fill=GOLD, anchor="lm")
    draw_shadow_text(img, (x0 + 48, y0 + 76), "全14区間 109.82km  ─  14人の想いを1本のタスキに込めて", fnt(FONT_SANS_M, 25), fill=WHITE, anchor="lm")
    img.save(os.path.join(GFX_DIR, "ch_start.png"))

# 3. 14 Stage & Runner Nameplates (Bottom-Right: x=1160..1872, y=892..1030 — zero clash!)
LEGS = [
    ("leg01", "第1区", "2.13km",  "砂場 りた",     "7:00",  "区間2位", False),
    ("leg02", "第2区", "9.26km",  "山内 悠良",     "27:46", "区間3位", False),
    ("leg03", "第3区", "3.09km",  "鳥海 宏陽",     "9:53",  "総合3位", False),
    ("leg04", "第4区", "7.80km",  "代田 真司",     "23:58", "区間2位", False),
    ("leg05", "第5区", "15.68km", "山本 蒼天（主将）", "50:05", "最長区間・区間4位", False),
    ("leg06", "第6区", "3.07km",  "下嶋 優菜",     "10:54", "女子区間力走", False),
    ("leg07", "第7区", "12.56km", "寺西 諒祐",     "39:39", "★ 区間賞・MVP", True),
    ("leg08", "第8区", "8.09km",  "城田 陸斗",     "27:05", "総合1位堅持", False),
    ("leg09", "第9区", "2.90km",  "松島 和哉",     "9:51",  "総合1位堅持", False),
    ("leg10", "第10区","7.34km",  "筒井 崇文",     "26:10", "区間2位・1位堅持", False),
    ("leg11", "第11区","9.35km",  "原 謙二郎",     "38:08", "大門峠越え・1位堅持", False),
    ("leg12", "第12区","7.48km",  "熊谷 駿汰",     "20:31", "★ 区間賞・区間新", True),
    ("leg13", "第13区","7.88km",  "仁科 利弥",     "24:20", "★ 区間新記録", True),
    ("leg14", "第14区","13.19km", "早野 吉信",     "40:45", "★ 区間賞・区間新", True),
]

def make_leg_card(key, stage, dist, runner, time_str, badge, is_gold):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Leg 6 live shot has a bottom-right broadcast PiP box -> place leg06 cleanly at Top-Center (between TL clock & TR title)!
    if key == "leg06":
        x0, y0, x1, y1 = 440, 32, 1152, 170
    else:
        x0, y0, x1, y1 = 1160, 892, 1872, 1030
    draw_rounded_box(d, [x0, y0, x1, y1], 12, fill=NAVY_GLASS, outline=GOLD if is_gold else GOLD_SOFT, width=3 if is_gold else 2)
    # Left crimson stage block
    bx1 = x0 + 168
    d.rounded_rectangle([x0, y0, bx1, y1], radius=12, fill=CRIMSON)
    d.rectangle([bx1 - 14, y0, bx1, y1], fill=CRIMSON)
    d.rectangle([bx1, y0, bx1 + 3, y1], fill=GOLD)

    draw_shadow_text(img, ((x0 + bx1)//2, y0 + 50), stage, fnt(FONT_UD_B, 40), fill=WHITE, anchor="mm")
    draw_shadow_text(img, ((x0 + bx1)//2, y0 + 102), dist, fnt(FONT_SANS_M, 24), fill=GOLD, anchor="mm")

    # Runner name & stats
    tx = bx1 + 26
    draw_shadow_text(img, (tx, y0 + 48), runner, fnt(FONT_SANS_B, 42 if len(runner) <= 6 else 34), fill=WHITE, anchor="lm")
    draw_shadow_text(img, (tx, y0 + 104), f"区間記録  {time_str}", fnt(FONT_SANS_M, 25), fill=MUTED, anchor="lm")

    # Right pill badge
    bf = fnt(FONT_SANS_B, 22)
    bbox = d.textbbox((0, 0), badge, font=bf)
    bw = (bbox[2] - bbox[0]) + 28
    px1 = x1 - 18
    px0 = px1 - bw
    py0, py1 = y0 + 84, y0 + 122
    draw_rounded_box(d, [px0, py0, px1, py1], 6, fill=GOLD_BADGE_BG if is_gold else (44, 62, 92, 230))
    d.text(((px0 + px1)//2, (py0 + py1)//2), badge, font=bf, fill=GOLD_BADGE_TXT if is_gold else WHITE, anchor="mm")

    img.save(os.path.join(GFX_DIR, f"{key}.png"))

for leg in LEGS:
    make_leg_card(*leg)

# 4. Special Leg 7 Overtake Dramatic Banner (Bottom-Left: x=56..1160, y=900..1034 -> >160px clear of bottom-right announcer face x>=1320!)
def make_leg7_overtake():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 56, 900, 1160, 1034
    cx = (x0 + x1) // 2
    draw_rounded_box(d, [x0, y0, x1, y1], 12, fill=(14, 18, 32, 234), outline=GOLD, width=3)
    # Top crimson accent strip
    d.rounded_rectangle([x0, y0, x1, y0 + 44], radius=10, fill=CRIMSON)
    d.rectangle([x0, y0 + 30, x1, y0 + 44], fill=CRIMSON)
    draw_shadow_text(img, (cx, y0 + 22), "★ 勝負を分けた第7区  ─  40秒差を逆転し首位奪取！", fnt(FONT_SANS_B, 26), fill=GOLD, anchor="mm")
    draw_shadow_text(img, (cx, y0 + 90), "第7区（12.56km） 寺西 諒祐   区間賞 39:39 ／ 最優秀選手賞", fnt(FONT_SANS_B, 33), fill=WHITE, anchor="mm")
    img.save(os.path.join(GFX_DIR, "leg07_ov.png"))

# 5. Victory Goal Top-Center Ribbon (clean gap between TL clock x=340 and TR broadcast title x=1360!)
def make_victory_goal():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 410, 32, 1310, 142
    cx = (x0 + x1) // 2
    draw_rounded_box(d, [x0, y0, x1, y1], 10, fill=(18, 12, 20, 228), outline=GOLD, width=3)
    d.rectangle([x0 + 3, y0 + 3, x0 + 16, y1 - 3], fill=CRIMSON)
    d.rectangle([x1 - 16, y0 + 3, x1 - 3, y1 - 3], fill=CRIMSON)
    draw_shadow_text(img, (cx, y0 + 42), "総合優勝  飯田下伊那  5時間56分05秒", fnt(FONT_SERIF_B, 40), fill=GOLD, anchor="mm")
    draw_shadow_text(img, (cx, y0 + 90), "18年ぶり6度目の栄冠  ─  第75回 長野県縦断駅伝競走", fnt(FONT_SANS_B, 22), fill=WHITE, anchor="mm")
    img.save(os.path.join(GFX_DIR, "victory_goal.png"))

# 6. Doage Top-Center Ribbon
def make_victory_doage():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 560, 36, 1360, 124
    draw_rounded_box(d, [x0, y0, x1, y1], 10, fill=NAVY_GLASS, outline=GOLD, width=2)
    draw_shadow_text(img, (W//2, y0 + 44), "歓喜の胴上げ  ─  早野吉信選手 ＆ 松山克敏監督", fnt(FONT_SERIF_B, 34), fill=GOLD, anchor="mm")
    img.save(os.path.join(GFX_DIR, "victory_doage.png"))

# 7. Interview Titles (Bottom-Right, clear of broadcast bottom-left nameplate)
def make_iv_card(filename, role, name, sub):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 1230, 896, 1872, 1026
    draw_rounded_box(d, [x0, y0, x1, y1], 10, fill=NAVY_GLASS, outline=GOLD, width=2)
    d.rounded_rectangle([x0, y0, x0 + 14, y1], radius=6, fill=CRIMSON)
    draw_shadow_text(img, (x0 + 36, y0 + 32), role, fnt(FONT_SANS_B, 22), fill=GOLD, anchor="lm")
    draw_shadow_text(img, (x0 + 36, y0 + 72), name, fnt(FONT_SERIF_B, 38), fill=WHITE, anchor="lm")
    draw_shadow_text(img, (x0 + 36, y0 + 108), sub, fnt(FONT_SANS_M, 20), fill=MUTED, anchor="lm")
    img.save(os.path.join(GFX_DIR, filename))

# 8. Team Group Photo End Card 1
def make_end_card1():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 280, 884, 1640, 1030
    draw_rounded_box(d, [x0, y0, x1, y1], 12, fill=(10, 15, 28, 228), outline=GOLD, width=2)
    draw_shadow_text(img, (W//2, y0 + 46), "「1人も欠けることなく走り切る」 ─ 14人で繋いだ歓喜のタスキ", fnt(FONT_SERIF_B, 38), fill=GOLD, anchor="mm")
    draw_shadow_text(img, (W//2, y0 + 102), "第75回長野県縦断駅伝競走  総合優勝  飯田下伊那チーム（5時間56分05秒）", fnt(FONT_SANS_B, 28), fill=WHITE, anchor="mm")
    img.save(os.path.join(GFX_DIR, "end_card1.png"))

# 9. Full 14-Runner Championship End Roll (end_roll.png)
def make_end_roll():
    img = Image.new("RGBA", (W, H), (8, 12, 22, 204))
    d = ImageDraw.Draw(img)
    # Outer luxury gold frame
    draw_rounded_box(d, [76, 48, W - 76, H - 48], 16, fill=(10, 16, 30, 195), outline=GOLD, width=2)
    d.rectangle([120, 168, W - 120, 171], fill=GOLD_SOFT)
    d.rectangle([120, 842, W - 120, 845], fill=GOLD_SOFT)

    draw_shadow_text(img, (W//2, 96), "第75回 長野県縦断駅伝競走  総合優勝  飯田下伊那チーム", fnt(FONT_SERIF_B, 48), fill=GOLD, anchor="mm")
    draw_shadow_text(img, (W//2, 144), "総合記録  5時間56分05秒   ｜   18年ぶり6度目の総合優勝   ｜   監督：松山 克敏   主将：山本 蒼天", fnt(FONT_SANS_B, 26), fill=WHITE, anchor="mm")

    # 2 columns x 7 rows for all 14 runners
    col_x = [148, 1000]
    row_y0 = 204
    row_h = 88
    for idx, (key, stage, dist, runner, time_str, badge, is_gold) in enumerate(LEGS):
        col = 0 if idx < 7 else 1
        row = idx if idx < 7 else idx - 7
        rx = col_x[col]
        ry = row_y0 + row * row_h

        # Row subtle card
        draw_rounded_box(d, [rx, ry, rx + 772, ry + 72], 8, fill=(22, 30, 50, 210), outline=GOLD if is_gold else (70, 84, 112, 140), width=2 if is_gold else 1)
        # Stage tag
        d.rounded_rectangle([rx, ry, rx + 112, ry + 72], radius=8, fill=CRIMSON)
        d.rectangle([rx + 100, ry, rx + 112, ry + 72], fill=CRIMSON)
        draw_shadow_text(img, (rx + 56, ry + 26), stage, fnt(FONT_UD_B, 26), fill=WHITE, anchor="mm")
        draw_shadow_text(img, (rx + 56, ry + 54), dist, fnt(FONT_SANS_M, 17), fill=GOLD, anchor="mm")

        # Runner name & time
        r_clean = runner.replace("（主将）", " (主将)")
        draw_shadow_text(img, (rx + 132, ry + 36), r_clean, fnt(FONT_SANS_B, 30 if len(r_clean) <= 6 else 25), fill=WHITE, anchor="lm")
        draw_shadow_text(img, (rx + 448, ry + 36), time_str, fnt(FONT_SANS_B, 28), fill=GOLD if is_gold else MUTED, anchor="lm")

        # Badge
        bf = fnt(FONT_SANS_B, 19)
        bbox = d.textbbox((0, 0), badge, font=bf)
        bw = (bbox[2] - bbox[0]) + 20
        px1 = rx + 756
        px0 = px1 - bw
        draw_rounded_box(d, [px0, ry + 18, px1, ry + 54], 6, fill=GOLD_BADGE_BG if is_gold else (42, 56, 84, 220))
        d.text(((px0 + px1)//2, ry + 36), badge, font=bf, fill=GOLD_BADGE_TXT if is_gold else WHITE, anchor="mm")

    # Closing celebration message
    draw_shadow_text(img, (W//2, 906), "感動をありがとう  ─  飯田下伊那チーム 優勝祝賀会", fnt(FONT_SERIF_B, 46), fill=WHITE, offset=(3, 3), anchor="mm")
    draw_shadow_text(img, (W//2, 964), "2026年  第75回長野県縦断駅伝競走 総合優勝記念オープニングムービー", fnt(FONT_SANS_M, 24), fill=GOLD, anchor="mm")
    d.text((W - 105, H - 64), "Music: Scott Buckley (www.scottbuckley.com.au) - CC BY 4.0", font=fnt(FONT_SANS_M, 16), fill=(150, 160, 180, 190), anchor="rm")
    img.save(os.path.join(GFX_DIR, "end_roll.png"))

make_op_title()
make_ch_start()
make_leg7_overtake()
make_victory_goal()
make_victory_doage()
make_iv_card("iv_coach.png", "優勝監督インタビュー", "松山 克敏 監督", "就任6年目・18年ぶりの悲願達成")
make_iv_card("iv_captain.png", "優勝主将インタビュー", "山本 蒼天 主将", "第5区（15.68km）力走・チームを牽引")
make_end_card1()
make_end_roll()

# Build visual audit board (3x3 key overlays composited on dark sample bg)
samples = [
    "op_title.png", "ch_start.png", "leg01.png",
    "leg07_ov.png", "leg12.png", "victory_goal.png",
    "iv_coach.png", "end_card1.png", "end_roll.png"
]
board = Image.new("RGB", (3 * 640, 3 * 360), (28, 34, 46))
for i, fn in enumerate(samples):
    bg = Image.new("RGBA", (W, H), (45, 58, 72, 255))
    ov = Image.open(os.path.join(GFX_DIR, fn)).convert("RGBA")
    comp = Image.alpha_composite(bg, ov).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
    r, c = divmod(i, 3)
    board.paste(comp, (c * 640, r * 360))
audit_path = os.path.join(GFX_DIR, "overlays_audit_board.jpg")
board.save(audit_path, quality=88)
print(f"Generated {len(os.listdir(GFX_DIR))} files in {GFX_DIR}")
print("Saved", audit_path)

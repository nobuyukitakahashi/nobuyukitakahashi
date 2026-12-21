import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261221_iiden_cm_15s\assets"
W, H = 1920, 1080


def load_font(path: str, size: int, weight: int | None = None):
    font = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    return font


SANS_VF = r"C:\Windows\Fonts\NotoSansJP-VF.ttf"
SERIF_VF = r"C:\Windows\Fonts\NotoSerifJP-VF.ttf"
BIZ_BOLD = r"C:\Windows\Fonts\BIZ-UDGothicB.ttc"


def draw_text_tracked(draw: ImageDraw.ImageDraw, xy, text: str, font, fill, tracking: float = 0.0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking


def measure_tracked(draw: ImageDraw.ImageDraw, text: str, font, tracking: float = 0.0):
    if not text:
        return 0.0
    total = sum(draw.textlength(ch, font=font) for ch in text)
    return total + tracking * (len(text) - 1)


def draw_shadow_text(img: Image.Image, xy, text: str, font, fill, tracking: float = 0.0, shadow_alpha: int = 165, blur: int = 10):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x, y = xy
    draw_text_tracked(sd, (x, y + 3), text, font, (10, 22, 20, shadow_alpha), tracking)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    draw_text_tracked(d, (x, y), text, font, fill, tracking)


def add_bottom_gradient(img: Image.Image, height: int = 310, max_alpha: int = 165):
    grad = Image.new("RGBA", (W, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for i in range(height):
        t = i / max(height - 1, 1)
        a = int(max_alpha * (t ** 1.6))
        gd.line([(0, i), (W, i)], fill=(12, 24, 22, a))
    img.alpha_composite(grad, (0, H - height))


def draw_top_right_tag(img: Image.Image):
    d = ImageDraw.Draw(img)
    f = load_font(SANS_VF, 24, 600)
    label = "飯田まちづくり電力"
    tw = measure_tracked(d, label, f, 2.0)
    pad_x, pad_y = 24, 12
    bw = int(tw + pad_x * 2)
    bh = 48
    x0 = W - 72 - bw
    y0 = 48
    pill = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    pd.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=24, fill=(16, 36, 32, 130), outline=(255, 255, 255, 110), width=1)
    img.alpha_composite(pill)
    d = ImageDraw.Draw(img)
    # Small brand green dot
    d.ellipse([x0 + 16, y0 + 18, x0 + 28, y0 + 30], fill=(118, 192, 67, 255))
    draw_text_tracked(d, (x0 + 36, y0 + 10), label, f, (255, 255, 255, 240), 1.5)


def make_cut1():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    add_bottom_gradient(img, height=320, max_alpha=170)
    draw_top_right_tag(img)

    d = ImageDraw.Draw(img)
    f_sub = load_font(SANS_VF, 28, 600)
    f_main = load_font(SERIF_VF, 62, 700)

    sub = "飯田・下伊那の自然エネルギー"
    main = "この街の光が、暮らしのチカラになる。"

    sub_w = measure_tracked(d, sub, f_sub, 4.0)
    main_w = measure_tracked(d, main, f_main, 3.0)

    # Subtle accent bar above sub
    cx = W // 2
    d.rounded_rectangle([cx - 32, H - 246, cx + 32, H - 242], radius=2, fill=(120, 212, 180, 235))

    draw_shadow_text(img, (cx - sub_w / 2, H - 224), sub, f_sub, (232, 252, 245, 245), tracking=4.0, shadow_alpha=180, blur=8)
    draw_shadow_text(img, (cx - main_w / 2, H - 168), main, f_main, (255, 255, 255, 255), tracking=3.0, shadow_alpha=200, blur=12)

    img.save(os.path.join(BASE, "overlay_cut1.png"))


def make_cut2():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    add_bottom_gradient(img, height=280, max_alpha=150)
    draw_top_right_tag(img)

    # Clean floating dark-emerald glass card at lower center (does not block family faces)
    card_w, card_h = 1040, 176
    x0 = (W - card_w) // 2
    y0 = H - 226

    card = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=24, fill=(14, 34, 32, 188), outline=(255, 255, 255, 90), width=2)
    # Left turquoise accent strip inside card
    cd.rounded_rectangle([x0 + 24, y0 + 26, x0 + 32, y0 + card_h - 26], radius=4, fill=(36, 182, 178, 255))
    img.alpha_composite(card)

    d = ImageDraw.Draw(img)
    f_badge = load_font(SANS_VF, 26, 700)
    f_k = load_font(SANS_VF, 48, 700)
    f_zero = load_font(SANS_VF, 82, 800)
    f_yen = load_font(SANS_VF, 46, 700)
    f_desc = load_font(SANS_VF, 38, 600)

    # Badge pill
    bx0, by0 = x0 + 58, y0 + 26
    badge_txt = "シンプルプラン"
    btw = measure_tracked(d, badge_txt, f_badge, 2.0)
    d.rounded_rectangle([bx0, by0, bx0 + btw + 36, by0 + 42], radius=21, fill=(28, 168, 164, 255))
    draw_text_tracked(d, (bx0 + 18, by0 + 6), badge_txt, f_badge, (255, 255, 255, 255), 2.0)

    # Subtitle next to badge
    f_sub2 = load_font(SANS_VF, 24, 500)
    draw_text_tracked(d, (bx0 + btw + 56, by0 + 8), "飯田まちづくり電力のわかりやすい電気料金", f_sub2, (215, 242, 238, 235), 1.5)

    # Main line: 基本料金 0円   |   使った分だけ、わかりやすい。
    base_y = y0 + 90
    cur_x = x0 + 58
    t1 = "基本料金"
    draw_text_tracked(d, (cur_x, base_y + 12), t1, f_k, (255, 255, 255, 255), 2.0)
    cur_x += measure_tracked(d, t1, f_k, 2.0) + 18

    t0 = "0"
    draw_text_tracked(d, (cur_x, base_y - 20), t0, f_zero, (255, 214, 72, 255), 0.0)
    cur_x += measure_tracked(d, t0, f_zero, 0.0) + 6

    tyen = "円"
    draw_text_tracked(d, (cur_x, base_y + 14), tyen, f_yen, (255, 214, 72, 255), 0.0)
    cur_x += measure_tracked(d, tyen, f_yen, 0.0) + 34

    # Vertical divider
    d.line([(cur_x, base_y + 8), (cur_x, base_y + 62)], fill=(255, 255, 255, 110), width=2)
    cur_x += 34

    tdesc = "使った分だけ、わかりやすい。"
    draw_text_tracked(d, (cur_x, base_y + 18), tdesc, f_desc, (255, 255, 255, 250), 1.5)

    img.save(os.path.join(BASE, "overlay_cut2.png"))


def make_cut3_copy():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    add_bottom_gradient(img, height=300, max_alpha=175)
    draw_top_right_tag(img)

    d = ImageDraw.Draw(img)
    f_main = load_font(SERIF_VF, 58, 700)
    main = "エネルギーの地産・地消で、地域を豊かに。"
    mw = measure_tracked(d, main, f_main, 3.0)
    cx = W // 2
    draw_shadow_text(img, (cx - mw / 2, H - 178), main, f_main, (255, 255, 255, 255), tracking=3.0, shadow_alpha=210, blur=12)

    img.save(os.path.join(BASE, "overlay_cut3_copy.png"))


def make_endcard():
    # Clean crisp off-white -> soft mint-white gradient endcard
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        r = int(255 - 10 * t)
        g = int(255 - 3 * t)
        b = int(253 - 6 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Subtle top & bottom brand color accent bars (turquoise -> green -> amber)
    seg = W // 3
    d.rectangle([0, 0, seg, 10], fill=(38, 168, 166, 255))
    d.rectangle([seg, 0, seg * 2, 10], fill=(104, 180, 68, 255))
    d.rectangle([seg * 2, 0, W, 10], fill=(228, 164, 24, 255))

    d.rectangle([0, H - 10, seg, H], fill=(38, 168, 166, 255))
    d.rectangle([seg, H - 10, seg * 2, H], fill=(104, 180, 68, 255))
    d.rectangle([seg * 2, H - 10, W, H], fill=(228, 164, 24, 255))

    # Top tagline
    f_tag = load_font(SERIF_VF, 40, 600)
    tag = "エネルギーの地産・地消で、地域を豊かに。"
    tw = measure_tracked(d, tag, f_tag, 3.0)
    draw_text_tracked(d, ((W - tw) / 2, 232), tag, f_tag, (32, 74, 62, 255), 3.0)

    # Thin divider
    d.rounded_rectangle([(W - 120) // 2, 310, (W + 120) // 2, 314], radius=2, fill=(38, 168, 166, 200))

    # Official transparent logo (unmodified aspect ratio)
    logo = Image.open(os.path.join(BASE, "official_logo_transparent.png")).convert("RGBA")
    target_w = 1040
    scale = target_w / logo.width
    target_h = int(round(logo.height * scale))
    logo_resized = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
    lx = (W - target_w) // 2
    ly = 376
    img.alpha_composite(logo_resized, (lx, ly))

    # Phone number & URL cleanly below logo
    f_tel_lbl = load_font(SANS_VF, 32, 600)
    f_tel = load_font(SANS_VF, 56, 700)
    tel_lbl = "お問い合わせ  TEL  "
    tel_num = "0265-53-0130"
    w_lbl = measure_tracked(d, tel_lbl, f_tel_lbl, 2.0)
    w_num = measure_tracked(d, tel_num, f_tel, 3.0)
    tx = (W - (w_lbl + w_num)) / 2
    ty = ly + target_h + 74
    draw_text_tracked(d, (tx, ty + 24), tel_lbl, f_tel_lbl, (68, 98, 86, 255), 2.0)
    draw_text_tracked(d, (tx + w_lbl, ty), tel_num, f_tel, (96, 168, 62, 255), 3.0)

    # Bottom footer
    f_foot = load_font(SANS_VF, 24, 500)
    foot = "飯田まちづくり電力株式会社   |   http://iiden.co.jp"
    fw = measure_tracked(d, foot, f_foot, 2.0)
    draw_text_tracked(d, ((W - fw) / 2, H - 134), foot, f_foot, (100, 122, 114, 255), 2.0)

    img.save(os.path.join(BASE, "overlay_endcard.png"))


if __name__ == "__main__":
    make_cut1()
    make_cut2()
    make_cut3_copy()
    make_endcard()
    print("All 4 overlays rendered successfully.")

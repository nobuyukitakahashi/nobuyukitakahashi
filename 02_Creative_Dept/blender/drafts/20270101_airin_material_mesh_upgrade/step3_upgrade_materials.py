import bpy
import bmesh
import json
import math
import os
import numpy as np
from mathutils import Vector

WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade"
BLEND_STEP2 = os.path.join(WORK_DIR, "airin_step2_smoothed.blend")
OUT_BLEND = os.path.join(WORK_DIR, "airin_step3_upgraded.blend")
TEX_DIR = os.path.join(WORK_DIR, "textures_v2")
DIAG_DIR = os.path.join(WORK_DIR, "diag_after")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(DIAG_DIR, exist_ok=True)

MAT_SPECS = [
    ("Airin_Face_Skin",    0),  # Renamed from Material_0 to keep all 10 expression drivers 100% intact!
    ("Airin_Body_Skin",    1),
    ("Airin_Hair_Pink",    2),
    ("Airin_Gold_Metal",   3),
    ("Airin_Pink_Gem",     4),
    ("Airin_Dress_Satin",  5),
    ("Airin_Ribbon_Pink",  6),
    ("Airin_White_Fabric", 7),
    ("Airin_Wing_Feather", 8),
    ("Airin_Shoes_Enamel", 9),
]


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(1e-8, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def box_blur_2d(arr, radius=2):
    if radius <= 0:
        return arr
    k = 2 * radius + 1
    p = np.pad(arr, ((0, 0), (radius, radius)), mode="edge")
    cs = np.cumsum(p, axis=1, dtype=np.float64)
    cs = np.pad(cs, ((0, 0), (1, 0)), mode="constant")
    h_blur = (cs[:, k:] - cs[:, :-k]) / k
    p2 = np.pad(h_blur, ((radius, radius), (0, 0)), mode="edge")
    cs2 = np.cumsum(p2, axis=0, dtype=np.float64)
    cs2 = np.pad(cs2, ((1, 0), (0, 0)), mode="constant")
    v_blur = (cs2[k:, :] - cs2[:-k, :]) / k
    return v_blur.astype(np.float32)


def rgb_to_hsv_np(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    h = np.zeros_like(cmax)
    nz = delta > 1e-6
    mr = nz & (cmax == r)
    mg = nz & (cmax == g) & (~mr)
    mb = nz & (~mr) & (~mg)
    h[mr] = ((g[mr] - b[mr]) / delta[mr]) % 6.0
    h[mg] = ((b[mg] - r[mg]) / delta[mg]) + 2.0
    h[mb] = ((r[mb] - g[mb]) / delta[mb]) + 4.0
    h = (h / 6.0) % 1.0
    s = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    v = cmax
    return h, s, v


def hsv_to_rgb_np(h, s, v):
    h6 = (h % 1.0) * 6.0
    i = np.floor(h6).astype(np.int32)
    f = h6 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    r = np.choose(i % 6, [v, q, p, p, t, v])
    g = np.choose(i % 6, [t, v, v, q, p, p])
    b = np.choose(i % 6, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


def lerp_hue_circular(h_src, h_tgt, factor):
    """Shortest-arc circular hue interpolation (NEVER passes through green between pink and gold!)."""
    dh = ((h_tgt - h_src + 0.5) % 1.0) - 0.5
    return (h_src + dh * factor) % 1.0


def rasterize_3d_uv_maps(obj, W=2048, H=2048):
    """Rasterize 3D coordinates (x, y, z) and dominant bone category onto 2048x2048 UV space."""
    mesh = obj.data
    uv_layer = mesh.uv_layers.active.data
    verts = mesh.vertices
    n_verts = len(verts)

    vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
    v_cat = np.zeros(n_verts, dtype=np.int32)
    for vi, v in enumerate(verts):
        best_w = 0.0
        best_c = 0
        for g in v.groups:
            nm = vg_names.get(g.group, "")
            w = g.weight
            if w <= best_w:
                continue
            if nm.startswith("Hair_Twin"):
                c = 2
            elif nm.startswith("Wing_Ear"):
                c = 3
            elif nm.startswith("Head"):
                c = 1
            elif nm.startswith("Neck"):
                c = 9
            elif nm.startswith(("UpperArm", "ForeArm", "Shoulder")):
                c = 4
            elif nm.startswith("Hand"):
                c = 5
            elif nm.startswith(("Thigh", "Shin")):
                c = 6
            elif nm.startswith(("Foot", "Toe")):
                c = 7
            elif nm.startswith(("Skirt_", "Back_Ribbon")):
                c = 8
            else:
                c = 0
            best_w = w
            best_c = c
        v_cat[vi] = best_c

    x_map = np.zeros((H, W), dtype=np.float32)
    y_map = np.zeros((H, W), dtype=np.float32)
    z_map = np.zeros((H, W), dtype=np.float32)
    cat_map = np.full((H, W), -1, dtype=np.int16)
    valid = np.zeros((H, W), dtype=bool)

    for poly in mesh.polygons:
        lis = poly.loop_indices
        vis = [mesh.loops[li].vertex_index for li in lis]
        vs = [verts[vi].co for vi in vis]
        uvs = [(uv_layer[li].uv.x * W, uv_layer[li].uv.y * H) for li in lis]
        cats = [v_cat[vi] for vi in vis]
        p_cat = max(set(cats), key=cats.count)

        for k in range(1, len(vs) - 1):
            p0, p1, p2 = uvs[0], uvs[k], uvs[k + 1]
            v0, v1, v2 = vs[0], vs[k], vs[k + 1]
            x0 = max(0, int(math.floor(min(p0[0], p1[0], p2[0]))))
            x1 = min(W - 1, int(math.ceil(max(p0[0], p1[0], p2[0]))))
            y0 = max(0, int(math.floor(min(p0[1], p1[1], p2[1]))))
            y1 = min(H - 1, int(math.ceil(max(p0[1], p1[1], p2[1]))))
            if x1 < x0 or y1 < y0:
                continue
            xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
            ys = np.arange(y0, y1 + 1, dtype=np.float32) + 0.5
            gx, gy = np.meshgrid(xs, ys)
            denom = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
            if abs(denom) < 1e-6:
                continue
            w0 = ((p1[1] - p2[1]) * (gx - p2[0]) + (p2[0] - p1[0]) * (gy - p2[1])) / denom
            w1 = ((p2[1] - p0[1]) * (gx - p2[0]) + (p0[0] - p2[0]) * (gy - p2[1])) / denom
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not inside.any():
                continue
            x_map[y0:y1 + 1, x0:x1 + 1][inside] = (w0 * v0.x + w1 * v1.x + w2 * v2.x)[inside]
            y_map[y0:y1 + 1, x0:x1 + 1][inside] = (w0 * v0.y + w1 * v1.y + w2 * v2.y)[inside]
            z_map[y0:y1 + 1, x0:x1 + 1][inside] = (w0 * v0.z + w1 * v1.z + w2 * v2.z)[inside]
            cat_map[y0:y1 + 1, x0:x1 + 1][inside] = p_cat
            valid[y0:y1 + 1, x0:x1 + 1][inside] = True

    for _ in range(6):
        v_pad = np.pad(valid, 1, mode="edge")
        x_pad = np.pad(x_map, 1, mode="edge")
        y_pad = np.pad(y_map, 1, mode="edge")
        z_pad = np.pad(z_map, 1, mode="edge")
        c_pad = np.pad(cat_map, 1, mode="edge")
        nv = valid.copy()
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nb = v_pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
            fill = (~nv) & nb
            if fill.any():
                x_map[fill] = x_pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx][fill]
                y_map[fill] = y_pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx][fill]
                z_map[fill] = z_pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx][fill]
                cat_map[fill] = c_pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx][fill]
                nv[fill] = True
        valid = nv

    return x_map, y_map, z_map, cat_map, valid


def save_image_and_load(name, rgba_bu, filepath, colorspace="sRGB"):
    h, w, _ = rgba_bu.shape
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(rgba_bu, 0.0, 1.0).astype(np.float32).ravel())
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def build_textures_and_classify(obj):
    img_bc = bpy.data.images["Airin_BaseColor_Refined"]
    img_orm = bpy.data.images["Image_1"]
    W, H = img_bc.size

    bc = np.empty(W * H * 4, dtype=np.float32)
    img_bc.pixels.foreach_get(bc)
    bc = bc.reshape((H, W, 4))
    rgb = bc[:, :, :3].copy()

    orm = np.empty(W * H * 4, dtype=np.float32)
    img_orm.pixels.foreach_get(orm)
    orm = orm.reshape((H, W, 4))
    orig_met = orm[:, :, 2]

    print("Rasterizing 3D->UV spatial maps (2048x2048)...")
    xm, ym, zm, cm, valid = rasterize_3d_uv_maps(obj, W, H)

    h, s, v = rgb_to_hsv_np(rgb)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    ax = np.abs(xm)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # ---- Strict Color Detectors (zero pink/gold overlap!) ----
    # True yellow-gold strictly requires hue in [0.055, 0.175], r > g > b, and strong warmth (g - b > 0.11)
    # Pink always has b >= g (or hue > 0.80 / < 0.045), so requiring g > b + 0.08 GUARANTEES zero pink contamination!
    is_yellow_gold_col = (
        (h >= 0.055) & (h <= 0.175) &
        (s >= 0.20) & (v >= 0.42) &
        (r > g) & (g > b + 0.07) & ((r - b) > 0.18)
    )
    is_pink_col = ((h >= 0.80) | (h <= 0.045)) & (s >= 0.14) & ((r - g) > 0.07)
    is_deep_pink = ((h >= 0.83) | (h <= 0.03)) & (s >= 0.30) & ((r - g) > 0.18)
    is_white_col = (s < 0.14) & (v >= 0.62)

    # 1. FACE & EYES (Class 0) — extend Y to 0.035 so cheek side under ear-wings has ZERO vertical seam!
    face_box = (zm >= 0.584) & (zm <= 0.752) & (ym < 0.035) & (ax <= 0.148) & (cm == 1)
    cheek_heart = face_box & (xm > 0.068) & (xm < 0.120) & (zm > 0.618) & (zm < 0.655) & is_pink_col
    # Exclude ear wings explicitly from face_mask before defining face_mask
    ear_wing_zone = ((cm == 3) | ((ax >= 0.132) & (ax <= 0.245) & (zm >= 0.600) & (zm <= 0.745) & (ym >= -0.09) & (ym <= 0.10))) & (~is_pink_col) & (~is_yellow_gold_col)
    face_mask = face_box & (~ear_wing_zone) & ((~is_pink_col) | cheek_heart) & (~is_yellow_gold_col)

    eye_region = face_mask & (ax >= 0.022) & (ax <= 0.115) & (zm >= 0.654) & (zm <= 0.722)
    eye_iris = eye_region & (((b >= r - 0.02) & (lum < 0.94)) | (lum < 0.76))
    eye_gloss = eye_iris & (lum > 0.28)
    face_skin_px = face_mask & (~eye_iris) & (~cheek_heart) & (lum > 0.72) & (r > 0.75) & ((r - g) < 0.14) & ((b - r) < 0.03)

    # 2. WING FEATHER (Class 8)
    wing_mask = ear_wing_zone & (~face_mask)

    # 3. GOLD METAL (Class 3) — strict yellow-gold guard prevents ANY green fringe on pink edges!
    crown_gold = (zm >= 0.865) & (is_yellow_gold_col | ((orig_met > 0.30) & (g > b + 0.05)))
    wrist_gold = (ax >= 0.195) & (ax <= 0.255) & (zm >= 0.390) & (zm <= 0.465) & (is_yellow_gold_col | ((orig_met > 0.35) & (g > b + 0.07)))
    general_gold = (
        (is_yellow_gold_col & (zm < 0.865) & (~face_mask)) |
        ((orig_met > 0.38) & (g > b + 0.08) & (r > g) & (~face_mask))
    )
    gold_mask = crown_gold | wrist_gold | general_gold

    # 4. BODY SKIN (Class 1) — PURE 3D GEOMETRY (NO single-bone cm==6/4 dependency -> ZERO white patch holes!)
    # A) Neck
    neck_skin = (
        (zm >= 0.548) & (zm <= 0.602) & (ax <= 0.056) & (ym >= -0.115) & (ym <= 0.015) &
        (~gold_mask) & (~is_pink_col) & (lum > 0.66) & (~face_mask)
    )
    neck_skin &= ~((zm < 0.568) & (s < 0.035))  # protect crisp white collar triangles

    # B) Both Arms & Hands — exact arm-axis projection s_arm aligns 100% parallel to the 45-deg puff sleeve cuff!
    # Shoulder anchor (0.122, -0.035, 0.524) -> Elbow (0.181, -0.044, 0.460) -> Wrist (0.226, -0.054, 0.423)
    # Unit direction along arm outward-downward: (0.71, -0.70) in (ax, z)
    s_arm = (ax - 0.122) * 0.71 + (0.524 - zm) * 0.70
    # Exact arm axis from measured anchors: shoulder(0.122,-0.035,0.524) -> elbow(0.181,-0.044,0.460) -> slope dz/dx = -1.085
    z_arm_c = 0.524 - (ax - 0.122) * 1.085
    y_arm_c = -0.035 - (ax - 0.122) * 0.16
    r_arm_tube = np.sqrt((zm - z_arm_c) ** 2 + (ym - y_arm_c) ** 2)
    # Include upper-arm root right up to puff-sleeve cuff (|x|>=0.112, z in [0.475..0.525]) where original warm skin (r-b>=0.025) or underarm (z<=0.496) sits!
    # Pure neutral-white puff sleeve fabric (r-b < 0.024 & s_arm < 0.010 & zm > 0.496) stays 100% protected!
    arm_root_skin = (
        (ax >= 0.100) & (ax <= 0.155) & (ym >= -0.068) & (ym <= 0.018) &
        (zm >= 0.455) & (zm <= 0.525) & (s_arm >= -0.014) &
        (((r - b) >= 0.022) | (zm <= 0.496))
    )
    arm_main_skin = (s_arm >= 0.010) & ((r_arm_tube <= 0.040) | (s_arm >= 0.032))
    arm_skin = (
        ((cm == 4) | (cm == 5)) &
        (arm_main_skin | arm_root_skin) &
        (zm >= 0.355) & (zm <= 0.526) &
        (~gold_mask) & (~is_pink_col)
    )

    # C) Both Thighs & Knees — pure 3D bounds (NO cm restriction); clean up tiny pink bleed at sock top on front/side (ym < -0.015)!
    d_leg_L = np.sqrt((xm - 0.050) ** 2 + (ym - (-0.065)) ** 2)
    d_leg_R = np.sqrt((xm - (-0.050)) ** 2 + (ym - (-0.065)) ** 2)
    sock_cuff_guard = (zm < 0.224) & ((b > r - 0.018) | (s < 0.032))
    is_dress_pink = ((h >= 0.80) | (h <= 0.045)) & (s >= 0.18) & ((r - g) > 0.10)
    # On front/side thigh surface (ym < -0.015, z in [0.222, 0.345]), there is NO pink dress (back skirt lining is ym > 0.01) -> clean any pink bleed!
    front_thigh_no_pink_guard = (ym < -0.015) & (zm >= 0.222) & (zm <= 0.345) & (np.minimum(d_leg_L, d_leg_R) <= 0.052)
    thigh_skin = (
        (ax <= 0.095) & (ym >= -0.130) & (ym <= 0.025) &
        (zm >= 0.218) & (zm <= 0.365) &
        (~sock_cuff_guard) & (~gold_mask) & ((~is_dress_pink) | front_thigh_no_pink_guard)
    )

    body_skin_mask = (neck_skin | arm_skin | thigh_skin) & (~face_mask) & (~gold_mask) & (~wing_mask)

    # 5. PINK GEM (Class 4)
    waist_heart = (ax <= 0.048) & (ym < -0.105) & (zm >= 0.402) & (zm <= 0.462) & is_pink_col & (~gold_mask)
    chest_heart = (ax <= 0.026) & (ym < -0.100) & (zm >= 0.520) & (zm <= 0.556) & is_pink_col & (~gold_mask)
    back_heart  = (ax <= 0.028) & (ym > 0.055)  & (zm >= 0.402) & (zm <= 0.452) & is_pink_col & (~gold_mask)
    sock_heart  = (ax >= 0.022) & (ax <= 0.078) & (ym < -0.068) & (zm >= 0.175) & (zm <= 0.218) & is_deep_pink & (~gold_mask)
    shoe_heart  = (ax >= 0.018) & (ax <= 0.078) & (ym < -0.068) & (zm >= 0.042) & (zm <= 0.095) & is_pink_col & (~gold_mask) & (s > 0.24)
    gem_mask = (waist_heart | chest_heart | back_heart | sock_heart | shoe_heart) & (~gold_mask)

    # 6. HAIR PINK (Class 2)
    hair_mask = (
        ((cm == 2) | ((cm == 1) & (~face_mask) & (~gold_mask) & (~wing_mask))) &
        (~body_skin_mask) & (~gold_mask) & (~wing_mask) & (~face_mask)
    )
    hair_mask |= (zm >= 0.585) & is_pink_col & (~face_mask) & (~gold_mask) & (~wing_mask)

    # 7. SHOES ENAMEL (Class 9)
    shoe_enamel_mask = (
        ((cm == 7) | (zm <= 0.135)) &
        (zm <= 0.142) & (ax <= 0.105) & (ym >= -0.125) & (ym <= 0.025) &
        is_pink_col & (~gold_mask) & (~gem_mask)
    )

    # 8. WHITE FABRIC (Class 7)
    socks_white = (np.minimum(d_leg_L, d_leg_R) <= 0.058) & (zm >= 0.060) & (zm <= 0.228) & (~body_skin_mask) & (~gold_mask) & (~gem_mask) & (~shoe_enamel_mask) & (~is_pink_col)
    general_white = (
        is_white_col &
        (~face_mask) & (~body_skin_mask) & (~hair_mask) & (~gold_mask) & (~wing_mask) & (~gem_mask) & (~shoe_enamel_mask)
    )
    white_fabric_mask = socks_white | general_white

    # 9. RIBBON PINK (Class 6)
    ribbon_mask = (
        is_deep_pink &
        (~face_mask) & (~body_skin_mask) & (~hair_mask) & (~gold_mask) & (~wing_mask) & (~gem_mask) & (~shoe_enamel_mask) & (~white_fabric_mask)
    )

    # 10. DRESS SATIN (Class 5)
    assigned = (
        face_mask | body_skin_mask | hair_mask | gold_mask | gem_mask |
        ribbon_mask | white_fabric_mask | wing_mask | shoe_enamel_mask
    )
    dress_satin_mask = ~assigned

    # ---- Build BaseColor v2 (Zero Green Fringe + Radiant Champagne Gold + Seamless Peach Skin!) ----
    bc_new = rgb.copy()

    ORIG_SKIN = np.array([0.9882, 0.9333, 0.8980], dtype=np.float32)
    TARG_SKIN = np.array([0.9920, 0.8780, 0.8160], dtype=np.float32)  # Healthy soft peach idol skin!
    SKIN_RATIO = TARG_SKIN / ORIG_SKIN

    # A. Face skin blood-tone correction
    face_skin_soft = box_blur_2d(face_skin_px.astype(np.float32), radius=2)
    face_skin_soft *= (~eye_iris).astype(np.float32) * (~cheek_heart).astype(np.float32)
    face_tinted = np.clip(rgb * SKIN_RATIO[None, None, :], 0.0, 0.995)
    blush_d = np.sqrt(((ax - 0.078) / 0.036) ** 2 + ((zm - 0.646) / 0.020) ** 2)
    blush_w = (1.0 - smoothstep(0.0, 1.0, blush_d)) * 0.14 * face_skin_soft
    blush_col = np.array([1.0, 0.62, 0.68], dtype=np.float32)
    face_tinted = face_tinted * (1.0 - blush_w[:, :, None]) + blush_col[None, None, :] * blush_w[:, :, None]
    bc_new = bc_new * (1.0 - face_skin_soft[:, :, None]) + face_tinted * face_skin_soft[:, :, None]

    # B. Body skin: 100% seamless peach skin on ALL of thighs, arms, neck, hands + upper thigh shadow band ERASED!
    body_skin_soft = box_blur_2d(body_skin_mask.astype(np.float32), radius=2)
    shade_factor = np.clip(lum / 0.945, 0.89, 1.03)
    # Remove upper thigh dark pink-grey shadow band (z in 0.255..0.368) cleanly!
    upper_thigh_band = thigh_skin & (zm >= 0.255) & (zm <= 0.368)
    shade_factor = np.where(upper_thigh_band, 0.95 + 0.05 * np.clip(lum / 0.93, 0.86, 1.02), 0.82 + 0.18 * shade_factor)
    # Subtle soft rosy blush at knees & elbows for authentic premium anime-figure beauty
    knee_blush = np.exp(-(((zm - 0.242) / 0.022) ** 2)) * thigh_skin.astype(np.float32) * 0.075
    body_clean = np.clip(TARG_SKIN[None, None, :] * shade_factor[:, :, None], 0.0, 0.995)
    body_clean = body_clean * (1.0 - knee_blush[:, :, None]) + np.array([1.0, 0.65, 0.67], dtype=np.float32)[None, None, :] * knee_blush[:, :, None]
    bc_new = bc_new * (1.0 - body_skin_soft[:, :, None]) + body_clean * body_skin_soft[:, :, None]

    # C. Gold Metal: Radiant Champagne Gold matching airin.png (CIRCULAR hue lerp -> ZERO green fringe!)
    gold_soft = box_blur_2d(gold_mask.astype(np.float32), radius=1)
    # Only color-grade pixels that are genuinely warm-gold (never tint blurred pink edge pixels!)
    gold_grade_w = gold_soft * smoothstep(0.03, 0.09, g - b)
    gh, gs, gv = rgb_to_hsv_np(rgb)
    gh_new = lerp_hue_circular(gh, 0.120, 0.60)  # Elegant champagne yellow-gold (NOT orange!)
    gs_new = np.clip(gs * 0.96 + 0.05, 0.32, 0.50)
    gv_new = np.clip(gv * 1.12 + 0.06, 0.72, 0.99)
    gold_rgb = hsv_to_rgb_np(gh_new, gs_new, gv_new)
    bc_new = bc_new * (1.0 - gold_grade_w[:, :, None]) + gold_rgb * gold_grade_w[:, :, None]

    # D. Hair Pink: clean luminous pastel strawberry pink
    hair_soft = box_blur_2d(hair_mask.astype(np.float32), radius=1)
    hh, hs, hv = rgb_to_hsv_np(rgb)
    hs_new = np.clip(hs * 1.09 + 0.012, 0.0, 0.76)
    hv_new = np.clip(hv * 1.03 + 0.01, 0.42, 0.98)
    hair_rgb = hsv_to_rgb_np(hh, hs_new, hv_new)
    bc_new = bc_new * (1.0 - hair_soft[:, :, None]) + hair_rgb * hair_soft[:, :, None]

    # E. Pink Gem: vivid juicy crystal rose-pink
    gem_soft = box_blur_2d(gem_mask.astype(np.float32), radius=1)
    em_h, em_s, em_v = rgb_to_hsv_np(rgb)
    gem_rgb = hsv_to_rgb_np(em_h, np.clip(em_s * 1.24 + 0.07, 0.44, 0.90), np.clip(em_v * 1.06 + 0.03, 0.56, 0.99))
    bc_new = bc_new * (1.0 - gem_soft[:, :, None]) + gem_rgb * gem_soft[:, :, None]

    # F. Ribbon Pink & Shoes Enamel
    rib_shoe_soft = box_blur_2d((ribbon_mask | shoe_enamel_mask).astype(np.float32), radius=1)
    rh, rs, rv = rgb_to_hsv_np(rgb)
    rib_rgb = hsv_to_rgb_np(rh, np.clip(rs * 1.14 + 0.025, 0.0, 0.86), np.clip(rv * 1.04 + 0.01, 0.44, 0.98))
    bc_new = bc_new * (1.0 - rib_shoe_soft[:, :, None]) + rib_rgb * rib_shoe_soft[:, :, None]

    # G. Dress Satin
    dress_soft = box_blur_2d(dress_satin_mask.astype(np.float32), radius=1)
    dh, ds, dv = rgb_to_hsv_np(rgb)
    dress_rgb = hsv_to_rgb_np(dh, np.clip(ds * 1.09 + 0.01, 0.0, 0.78), np.clip(dv * 1.03 + 0.015, 0.45, 0.98))
    bc_new = bc_new * (1.0 - dress_soft[:, :, None]) + dress_rgb * dress_soft[:, :, None]

    # H. White Fabric & Wing Feather
    white_soft = box_blur_2d((white_fabric_mask | wing_mask).astype(np.float32), radius=1)
    wh, ws, wv = rgb_to_hsv_np(rgb)
    lift_w = smoothstep(0.68, 0.82, wv)
    ws_new = ws * (1.0 - 0.35 * lift_w)
    wv_new = np.clip(wv + 0.045 * lift_w, 0.0, 0.98)
    white_rgb = hsv_to_rgb_np(wh, ws_new, wv_new)
    bc_new = bc_new * (1.0 - white_soft[:, :, None]) + white_rgb * white_soft[:, :, None]

    # ---- Build Pixel-Accurate PBR Maps (2048x2048 Non-Color) ----
    # Refined values: silky hair & soft satin dress (ZERO vinyl/plastic glare on back view!), radiant champagne gold & crystal gems!
    coat  = np.full((H, W), 0.03, dtype=np.float32)  # Dress Satin default (refined soft silk, zero vinyl glare)
    rough = np.full((H, W), 0.60, dtype=np.float32)
    metal = np.zeros((H, W), dtype=np.float32)
    sss   = np.zeros((H, W), dtype=np.float32)
    sheen = np.full((H, W), 0.40, dtype=np.float32)
    nstr  = np.full((H, W), 0.36, dtype=np.float32)
    emis  = np.zeros((H, W), dtype=np.float32)

    # White Fabric (soft clean cotton/tulle/socks)
    coat[white_fabric_mask]  = 0.00
    rough[white_fabric_mask] = 0.78
    metal[white_fabric_mask] = 0.00
    sss[white_fabric_mask]   = 0.08
    sheen[white_fabric_mask] = 0.40
    nstr[white_fabric_mask]  = 0.32

    # Ribbon Pink (elegant grosgrain-satin bow)
    coat[ribbon_mask]  = 0.08
    rough[ribbon_mask] = 0.46
    metal[ribbon_mask] = 0.00
    sss[ribbon_mask]   = 0.04
    sheen[ribbon_mask] = 0.55
    nstr[ribbon_mask]  = 0.38

    # Hair Pink (soft silky pastel hair — gentle angel-ring sheen, ZERO vinyl specular!)
    coat[hair_mask]  = 0.10
    rough[hair_mask] = 0.52
    metal[hair_mask] = 0.00
    sss[hair_mask]   = 0.16
    sheen[hair_mask] = 0.34
    nstr[hair_mask]  = 0.28

    # Wing Feather (pearlescent soft angel wings)
    coat[wing_mask]  = 0.24
    rough[wing_mask] = 0.45
    metal[wing_mask] = 0.00
    sss[wing_mask]   = 0.18
    sheen[wing_mask] = 0.60
    nstr[wing_mask]  = 0.40

    # Shoes Enamel (glossy patent pink shoes!)
    coat[shoe_enamel_mask]  = 0.85
    rough[shoe_enamel_mask] = 0.22
    metal[shoe_enamel_mask] = 0.00
    sss[shoe_enamel_mask]   = 0.00
    sheen[shoe_enamel_mask] = 0.00
    nstr[shoe_enamel_mask]  = 0.18

    # Body Skin (silky warm skin, ZERO metallic, soft SSS, super smooth normals!)
    coat[body_skin_mask]  = 0.00
    rough[body_skin_mask] = 0.68
    metal[body_skin_mask] = 0.00
    sss[body_skin_mask]   = 0.24
    sheen[body_skin_mask] = 0.05
    nstr[body_skin_mask]  = 0.08

    # Face Skin
    coat[face_mask]  = 0.00
    rough[face_mask] = 0.68
    metal[face_mask] = 0.00
    sss[face_mask]   = 0.22
    sheen[face_mask] = 0.05
    nstr[face_mask]  = 0.08

    # Eye Gloss (watery lively iris — dynamically suppressed to matte skin when Blink/Smile closes eyes!)
    coat[eye_gloss]  = 0.95
    rough[eye_gloss] = 0.07
    metal[eye_gloss] = 0.00
    sss[eye_gloss]   = 0.00
    sheen[eye_gloss] = 0.00
    nstr[eye_gloss]  = 0.00
    emis[eye_gloss]  = 0.09

    # Gold Metal (radiant champagne gold jewelry!)
    coat[gold_mask]  = 0.42
    rough[gold_mask] = 0.18
    metal[gold_mask] = 0.92
    sss[gold_mask]   = 0.00
    sheen[gold_mask] = 0.00
    nstr[gold_mask]  = 0.22

    # Pink Gem (sparkling crystal heart jewels!)
    coat[gem_mask]  = 1.00
    rough[gem_mask] = 0.05
    metal[gem_mask] = 0.04
    sss[gem_mask]   = 0.00
    sheen[gem_mask] = 0.00
    nstr[gem_mask]  = 0.14
    emis[gem_mask]  = 0.15

    # Anti-alias 1px
    coat  = box_blur_2d(coat, 1)
    rough = box_blur_2d(rough, 1)
    metal = box_blur_2d(metal, 1)
    sss   = box_blur_2d(sss, 1)
    sheen = box_blur_2d(sheen, 1)
    nstr  = box_blur_2d(nstr, 1)
    emis  = box_blur_2d(emis, 1)

    metal[body_skin_mask] = 0.0
    metal[face_mask] = 0.0

    bc_rgba = np.concatenate([bc_new, np.ones((H, W, 1), dtype=np.float32)], axis=-1)
    orm_rgba = np.stack([coat, rough, metal, np.ones_like(coat)], axis=-1)
    ext_rgba = np.stack([sss, sheen, nstr, emis], axis=-1)

    img_bc_v2  = save_image_and_load("Airin_BaseColor_v2", bc_rgba, os.path.join(TEX_DIR, "Airin_BaseColor_v2.png"), "sRGB")
    img_orm_v2 = save_image_and_load("Airin_PBR_ORM_v2", orm_rgba, os.path.join(TEX_DIR, "Airin_PBR_ORM_v2.png"), "Non-Color")
    img_ext_v2 = save_image_and_load("Airin_PBR_Extra_v2", ext_rgba, os.path.join(TEX_DIR, "Airin_PBR_Extra_v2.png"), "Non-Color")

    # ---- Synchronize All 10 Facial Expression Textures (NEW Image Datablocks -> 100% Packed, ZERO Stale Cache!) ----
    # Downsample bc_new (2048->1024) so each expression pixel matches the EXACT local face skin + blush gradient!
    bc_1024 = bc_new.reshape(1024, 2, 1024, 2, 3).mean(axis=(1, 3))
    # Also compute pure target face skin reference (with gentle blush at cheek zone)
    xm_1024 = xm.reshape(1024, 2, 1024, 2).mean(axis=(1, 3))
    zm_1024 = zm.reshape(1024, 2, 1024, 2).mean(axis=(1, 3))
    ax_1024 = np.abs(xm_1024)
    blush_d_1024 = np.sqrt(((ax_1024 - 0.078) / 0.036) ** 2 + ((zm_1024 - 0.646) / 0.020) ** 2)
    blush_w_1024 = (1.0 - smoothstep(0.0, 1.0, blush_d_1024)) * 0.14
    local_face_skin_1024 = (
        TARG_SKIN[None, None, :] * (1.0 - blush_w_1024[:, :, None]) +
        np.array([1.0, 0.62, 0.68], dtype=np.float32)[None, None, :] * blush_w_1024[:, :, None]
    )

    expr_replacement_map = {}
    orig_expr_names = [img.name for img in bpy.data.images if img.name.startswith("Expr_") and not img.name.endswith("_v2")]
    for enm in orig_expr_names:
        img = bpy.data.images.get(enm)
        if not img:
            continue
        ew, eh = img.size
        epx = np.empty(ew * eh * 4, dtype=np.float32)
        img.pixels.foreach_get(epx)
        epx = epx.reshape((eh, ew, 4))
        ergb = epx[:, :, :3].copy()
        ea = epx[:, :, 3].copy()

        er, eg, eb = ergb[:, :, 0], ergb[:, :, 1], ergb[:, :, 2]
        elum = 0.299 * er + 0.587 * eg + 0.114 * eb
        # Pure skin pixels in Expr_* have original flat skin ~ (0.988, 0.933, 0.898), while smile blush has slight pink tint (r-g in 0.08..0.24)
        # Preserve dark lashes/mouth outlines (elum < 0.65) and vivid red/pink inner mouth (er - eg > 0.26)
        # Compute how close each pixel is to the original neutral patch skin color (0.9882, 0.9333, 0.8980):
        # For pure skin: replace directly with local_face_skin_1024 (EXACT delta=0.000 match to Airin_BaseColor_v2!)
        # For smile blush (slightly rosy): scale by SKIN_RATIO so rosy blush stays warm & seamless!
        dist_from_orig_skin = np.linalg.norm(ergb - ORIG_SKIN[None, None, :], axis=-1)
        is_pure_skin = (1.0 - smoothstep(0.04, 0.14, dist_from_orig_skin)) * (ea > 0.005).astype(np.float32)
        is_rosy_blush = (
            smoothstep(0.72, 0.85, elum) *
            (1.0 - smoothstep(0.18, 0.30, er - eg)) *
            (1.0 - is_pure_skin) *
            (ea > 0.005).astype(np.float32)
        )
        # Blend: pure skin -> exact local_face_skin_1024; blush -> tinted blush; dark lines/mouth -> untouched!
        blush_tinted = np.clip(ergb * SKIN_RATIO[None, None, :], 0.0, 0.995)
        ergb_new = (
            ergb * (1.0 - is_pure_skin[:, :, None] - is_rosy_blush[:, :, None]) +
            local_face_skin_1024 * is_pure_skin[:, :, None] +
            blush_tinted * is_rosy_blush[:, :, None]
        )
        # Extra soft alpha feathering (2px blur on outer edge) so patch boundary is 100% invisible
        ea_blur = box_blur_2d(ea, radius=1)
        ea_out = np.where(ea > 0.95, ea, ea_blur)
        epx_new = np.concatenate([np.clip(ergb_new, 0.0, 1.0), np.clip(ea_out, 0.0, 1.0)[:, :, None]], axis=-1)

        new_name = f"{enm}_v2"
        out_expr_path = os.path.join(TEX_DIR, f"{new_name}.png")
        new_img = save_image_and_load(new_name, epx_new, out_expr_path, "sRGB")
        expr_replacement_map[enm] = new_img
        print(f"Created & packed synced expression texture: {new_name}")

    # ---- Polygon Material Index Assignment (0..9) ----
    class_px = np.full((H, W), 5, dtype=np.int32)
    class_px[white_fabric_mask] = 7
    class_px[ribbon_mask] = 6
    class_px[hair_mask] = 2
    class_px[wing_mask] = 8
    class_px[shoe_enamel_mask] = 9
    class_px[body_skin_mask] = 1
    class_px[face_mask] = 0
    class_px[gold_mask] = 3
    class_px[gem_mask] = 4

    mesh = obj.data
    uv_layer = mesh.uv_layers.active.data
    poly_counts = {i: 0 for i in range(10)}
    poly_classes = np.zeros(len(mesh.polygons), dtype=np.int32)

    for pi, poly in enumerate(mesh.polygons):
        uvs = [uv_layer[li].uv for li in poly.loop_indices]
        cu = sum(u.x for u in uvs) / len(uvs)
        cv = sum(u.y for u in uvs) / len(uvs)
        samples = [(cu, cv)] + [(0.5 * (cu + u.x), 0.5 * (cv + u.y)) for u in uvs]
        votes = []
        for su, sv in samples:
            ux = int(np.clip(su * W, 0, W - 1))
            uy = int(np.clip(sv * H, 0, H - 1))
            votes.append(int(class_px[uy, ux]))
        votes.append(votes[0])
        dom = max(set(votes), key=votes.count)
        poly_classes[pi] = dom
        poly_counts[dom] += 1

    print("Polygon material slot distribution:", {MAT_SPECS[k][0]: v for k, v in poly_counts.items()})
    return img_bc_v2, img_orm_v2, img_ext_v2, poly_classes, expr_replacement_map


def wire_body_material_nodes(mat, slot_idx, img_bc, img_orm, img_ext, img_nrm, preserve_face_expr=False, expr_map=None):
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    if preserve_face_expr:
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        tex_base = nodes.get("Image Texture")
        if tex_base:
            tex_base.image = img_bc
        # Swap all 10 Tex_Blink/Smile/Mouth nodes to the newly packed *_v2 expression images!
        if expr_map:
            for n in nodes:
                if n.type == "TEX_IMAGE" and n.image and n.image.name in expr_map:
                    n.image = expr_map[n.image.name]
        # Remap eye expression drivers (Drv_Blink_L/R, Drv_Smile_L/R) via MapRange(0..0.85 -> 0..1 clamped)
        # so Smile_L=0.949 at f073 reaches 100% full opacity with ZERO open-eye bleed-through!
        for drv_nm in ("Drv_Blink_L", "Drv_Blink_R", "Drv_Smile_L", "Drv_Smile_R"):
            dn = nodes.get(drv_nm)
            if not dn:
                continue
            out_links = list(dn.outputs[0].links)
            if not out_links:
                continue
            mr = nodes.new("ShaderNodeMapRange")
            mr.name = f"Remap_{drv_nm}"
            mr.clamp = True
            mr.inputs["From Min"].default_value = 0.0
            mr.inputs["From Max"].default_value = 0.85
            mr.inputs["To Min"].default_value = 0.0
            mr.inputs["To Max"].default_value = 1.0
            mr.location = (dn.location.x + 120, dn.location.y)
            links.new(dn.outputs[0], mr.inputs["Value"])
            for lk in out_links:
                to_sock = lk.to_socket
                links.remove(lk)
                links.new(mr.outputs["Result"], to_sock)

        for old_nm in ("Image Texture.001", "Separate Color"):
            old_n = nodes.get(old_nm)
            if old_n:
                nodes.remove(old_n)
        nrm_node = nodes.get("Normal Map")
    else:
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (600, 0)
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (220, 0)
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tex_base = nodes.new("ShaderNodeTexImage")
        tex_base.name = "Tex_BaseColor_v2"
        tex_base.image = img_bc
        tex_base.location = (-450, 260)
        links.new(tex_base.outputs["Color"], bsdf.inputs["Base Color"])

        tex_nrm = nodes.new("ShaderNodeTexImage")
        tex_nrm.name = "Tex_Normal"
        tex_nrm.image = img_nrm
        tex_nrm.location = (-450, -340)

        nrm_node = nodes.new("ShaderNodeNormalMap")
        nrm_node.name = "Normal Map"
        nrm_node.location = (-100, -340)
        links.new(tex_nrm.outputs["Color"], nrm_node.inputs["Color"])
        links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    tex_orm = nodes.new("ShaderNodeTexImage")
    tex_orm.name = "Tex_PBR_ORM_v2"
    tex_orm.image = img_orm
    tex_orm.location = (-450, -20)

    sep_orm = nodes.new("ShaderNodeSeparateColor")
    sep_orm.name = "Sep_PBR_ORM"
    sep_orm.location = (-180, -20)
    links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])

    tex_ext = nodes.new("ShaderNodeTexImage")
    tex_ext.name = "Tex_PBR_Extra_v2"
    tex_ext.image = img_ext
    tex_ext.location = (-450, -180)

    sep_ext = nodes.new("ShaderNodeSeparateColor")
    sep_ext.name = "Sep_PBR_Extra"
    sep_ext.location = (-180, -180)
    links.new(tex_ext.outputs["Color"], sep_ext.inputs["Color"])

    if preserve_face_expr:
        # DYNAMIC EYELID GLOSS SUPPRESSION!
        # Find the 4 eye expression alpha*driver multiply nodes (connected to Mix_Blink_L/R, Mix_Smile_L/R Factor)
        eye_fac_sockets = []
        for mix_nm in ("Mix_Blink_L", "Mix_Blink_R", "Mix_Smile_L", "Mix_Smile_R"):
            mn = nodes.get(mix_nm)
            if mn and mn.inputs["Factor"].is_linked:
                eye_fac_sockets.append(mn.inputs["Factor"].links[0].from_socket)

        if eye_fac_sockets:
            # Chain MAXIMUM of the 4 eye-closed factors -> eye_closed in [0..1]
            cur_sock = eye_fac_sockets[0]
            for idx_s, s_next in enumerate(eye_fac_sockets[1:]):
                m_max = nodes.new("ShaderNodeMath")
                m_max.name = f"EyeClosed_Max_{idx_s}"
                m_max.operation = 'MAXIMUM'
                m_max.use_clamp = True
                m_max.location = (-200 + idx_s * 140, -520)
                links.new(cur_sock, m_max.inputs[0])
                links.new(s_next, m_max.inputs[1])
                cur_sock = m_max.outputs["Value"]

            # 1 - eye_closed (eye_open_factor)
            inv_open = nodes.new("ShaderNodeMath")
            inv_open.name = "EyeOpen_Factor"
            inv_open.operation = 'SUBTRACT'
            inv_open.use_clamp = True
            inv_open.inputs[0].default_value = 1.0
            inv_open.location = (220, -520)
            links.new(cur_sock, inv_open.inputs[1])

            # Coat = sep_orm.Red * eye_open_factor (0.0 when closed!)
            coat_mul = nodes.new("ShaderNodeMath")
            coat_mul.name = "EyeCoat_Gate"
            coat_mul.operation = 'MULTIPLY'
            coat_mul.location = (40, -40)
            links.new(sep_orm.outputs["Red"], coat_mul.inputs[0])
            links.new(inv_open.outputs["Value"], coat_mul.inputs[1])
            links.new(coat_mul.outputs["Value"], bsdf.inputs["Coat Weight"])

            # Roughness = mix(sep_orm.Green, 0.68, eye_closed)
            rough_mix = nodes.new("ShaderNodeMix")
            rough_mix.name = "EyeRough_Gate"
            rough_mix.data_type = 'FLOAT'
            rough_mix.inputs["B"].default_value = 0.68
            rough_mix.location = (40, -180)
            links.new(cur_sock, rough_mix.inputs["Factor"])
            links.new(sep_orm.outputs["Green"], rough_mix.inputs["A"])
            links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

            # SSS = mix(sep_ext.Red, 0.22, eye_closed)
            sss_mix = nodes.new("ShaderNodeMix")
            sss_mix.name = "EyeSSS_Gate"
            sss_mix.data_type = 'FLOAT'
            sss_mix.inputs["B"].default_value = 0.22
            sss_mix.location = (40, -320)
            links.new(cur_sock, sss_mix.inputs["Factor"])
            links.new(sep_ext.outputs["Red"], sss_mix.inputs["A"])
            links.new(sss_mix.outputs["Result"], bsdf.inputs["Subsurface Weight"])

            # Emission = tex_ext.Alpha * eye_open_factor (0.0 when closed!)
            emis_mul = nodes.new("ShaderNodeMath")
            emis_mul.name = "EyeEmis_Gate"
            emis_mul.operation = 'MULTIPLY'
            emis_mul.location = (40, -460)
            links.new(tex_ext.outputs["Alpha"], emis_mul.inputs[0])
            links.new(inv_open.outputs["Value"], emis_mul.inputs[1])
            links.new(emis_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

            bc_src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
            if bc_src:
                links.new(bc_src, bsdf.inputs["Emission Color"])
        else:
            links.new(sep_orm.outputs["Red"], bsdf.inputs["Coat Weight"])
            links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
            links.new(sep_ext.outputs["Red"], bsdf.inputs["Subsurface Weight"])

        bsdf.inputs["Metallic"].default_value = 0.0
        links.new(sep_ext.outputs["Green"], bsdf.inputs["Sheen Weight"])
        if nrm_node:
            links.new(sep_ext.outputs["Blue"], nrm_node.inputs["Strength"])
    else:
        links.new(sep_orm.outputs["Red"], bsdf.inputs["Coat Weight"])
        links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
        links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])
        links.new(sep_ext.outputs["Red"], bsdf.inputs["Subsurface Weight"])
        links.new(sep_ext.outputs["Green"], bsdf.inputs["Sheen Weight"])
        if nrm_node:
            links.new(sep_ext.outputs["Blue"], nrm_node.inputs["Strength"])

        if slot_idx in (4, 7, 9):
            links.new(tex_base.outputs["Color"], bsdf.inputs["Emission Color"])
            links.new(tex_ext.outputs["Alpha"], bsdf.inputs["Emission Strength"])

    # Slot-specific bespoke Principled BSDF properties
    bsdf.inputs["IOR"].default_value = 1.46
    bsdf.inputs["Specular IOR Level"].default_value = 0.44
    bsdf.inputs["Coat IOR"].default_value = 1.50
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    bsdf.inputs["Sheen Roughness"].default_value = 0.45

    if slot_idx == 0:  # Airin_Face_Skin
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.24)
        bsdf.inputs["Subsurface Scale"].default_value = 0.008
        bsdf.inputs["Coat Roughness"].default_value = 0.03
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.88, 0.84, 1.0)
    elif slot_idx == 1:  # Airin_Body_Skin
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.24)
        bsdf.inputs["Subsurface Scale"].default_value = 0.009
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.88, 0.84, 1.0)
        for lk in list(bsdf.inputs["Metallic"].links):
            links.remove(lk)
        bsdf.inputs["Metallic"].default_value = 0.0
    elif slot_idx == 2:  # Airin_Hair_Pink
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
        bsdf.inputs["Specular Tint"].default_value = (1.0, 0.88, 0.94, 1.0)
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.34, 0.52)
        bsdf.inputs["Subsurface Scale"].default_value = 0.008
        bsdf.inputs["Coat Roughness"].default_value = 0.30
        bsdf.inputs["Coat Tint"].default_value = (1.0, 0.95, 0.98, 1.0)
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.86, 0.94, 1.0)
        bsdf.inputs["Sheen Roughness"].default_value = 0.42
    elif slot_idx == 3:  # Airin_Gold_Metal
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
        bsdf.inputs["Specular Tint"].default_value = (1.0, 0.96, 0.82, 1.0)
        bsdf.inputs["Coat Roughness"].default_value = 0.06
        bsdf.inputs["Coat Tint"].default_value = (1.0, 0.98, 0.90, 1.0)
    elif slot_idx == 4:  # Airin_Pink_Gem
        bsdf.inputs["IOR"].default_value = 1.58
        bsdf.inputs["Specular IOR Level"].default_value = 0.70
        bsdf.inputs["Coat Roughness"].default_value = 0.02
        bsdf.inputs["Coat IOR"].default_value = 1.60
    elif slot_idx == 5:  # Airin_Dress_Satin
        bsdf.inputs["Specular IOR Level"].default_value = 0.36
        bsdf.inputs["Coat Roughness"].default_value = 0.32
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.93, 0.97, 1.0)
        bsdf.inputs["Sheen Roughness"].default_value = 0.45
    elif slot_idx == 6:  # Airin_Ribbon_Pink
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
        bsdf.inputs["Coat Roughness"].default_value = 0.28
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.80, 0.90, 1.0)
        bsdf.inputs["Sheen Roughness"].default_value = 0.38
    elif slot_idx == 7:  # Airin_White_Fabric
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
        bsdf.inputs["Subsurface Radius"].default_value = (0.95, 0.93, 1.0)
        bsdf.inputs["Subsurface Scale"].default_value = 0.005
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.98, 1.0, 1.0)
        bsdf.inputs["Sheen Roughness"].default_value = 0.52
    elif slot_idx == 8:  # Airin_Wing_Feather
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
        bsdf.inputs["Subsurface Radius"].default_value = (0.96, 0.94, 1.0)
        bsdf.inputs["Subsurface Scale"].default_value = 0.009
        bsdf.inputs["Coat Roughness"].default_value = 0.18
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.96, 1.0, 1.0)
        bsdf.inputs["Sheen Roughness"].default_value = 0.35
    elif slot_idx == 9:  # Airin_Shoes_Enamel
        bsdf.inputs["Specular IOR Level"].default_value = 0.58
        bsdf.inputs["Coat Roughness"].default_value = 0.07
        bsdf.inputs["Coat IOR"].default_value = 1.54


def upgrade_wand_materials():
    updates = {
        "Airin_Wand_Gold": {
            "Base Color": (0.99, 0.83, 0.44, 1.0),  # Unified champagne gold!
            "Metallic": 0.92,
            "Roughness": 0.17,
            "Coat Weight": 0.42,
            "Coat Roughness": 0.05,
        },
        "Airin_Wand_Gold_Star": {
            "Base Color": (1.00, 0.88, 0.50, 1.0),
            "Metallic": 0.84,
            "Roughness": 0.17,
            "Coat Weight": 0.50,
            "Coat Roughness": 0.05,
            "Emission Strength": 0.16,
        },
        "Airin_Wand_Pink_Gem": {
            "Base Color": (0.98, 0.25, 0.49, 1.0),
            "Metallic": 0.04,
            "Roughness": 0.05,
            "Coat Weight": 1.0,
            "Coat Roughness": 0.02,
            "Emission Strength": 0.18,
        },
        "Airin_Wand_Pink_PVC": {
            "Base Color": (0.96, 0.54, 0.70, 1.0),
            "Metallic": 0.0,
            "Roughness": 0.28,
            "Coat Weight": 0.35,
            "Coat Roughness": 0.08,
        },
        "Airin_Wand_White_Pearl": {
            "Base Color": (0.97, 0.96, 0.99, 1.0),
            "Metallic": 0.0,
            "Roughness": 0.28,
            "Coat Weight": 0.38,
            "Coat Roughness": 0.10,
            "Sheen Weight": 0.35,
        },
    }
    for m_name, vals in updates.items():
        mat = bpy.data.materials.get(m_name)
        if not mat or not mat.node_tree:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        for k, v in vals.items():
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = v


def build_studio_reflection_world(scene):
    w = scene.world
    if not w:
        w = bpy.data.worlds.new("AirinBroadcastWorld")
        scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (820, 0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (380, 320)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (620, 0)
    nt.links.new(lp.outputs["Is Glossy Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-720, 0)
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-520, 0)
    nt.links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])

    # Soft warm diffuse tent
    ramp_diff = nt.nodes.new("ShaderNodeValToRGB")
    ramp_diff.location = (-260, 180)
    ramp_diff.color_ramp.elements[0].position = 0.15
    ramp_diff.color_ramp.elements[0].color = (0.98, 0.91, 0.89, 1.0)
    ramp_diff.color_ramp.elements[1].position = 0.75
    ramp_diff.color_ramp.elements[1].color = (1.00, 0.985, 1.00, 1.0)
    nt.links.new(sep_xyz.outputs["Z"], ramp_diff.inputs["Fac"])

    bg_diff = nt.nodes.new("ShaderNodeBackground")
    bg_diff.location = (360, 140)
    bg_diff.inputs["Strength"].default_value = 0.56
    nt.links.new(ramp_diff.outputs["Color"], bg_diff.inputs["Color"])
    nt.links.new(bg_diff.outputs["Background"], mix_sh.inputs[1])

    # Elegant bright champagne studio softbox reflection (NOT dark/orange bronze, NOT harsh vinyl glare!)
    wave_v = nt.nodes.new("ShaderNodeTexWave")
    wave_v.location = (-260, -140)
    wave_v.wave_type = 'BANDS'
    wave_v.bands_direction = 'Z'
    wave_v.inputs["Scale"].default_value = 1.6
    wave_v.inputs["Distortion"].default_value = 0.0
    nt.links.new(tex_coord.outputs["Generated"], wave_v.inputs["Vector"])

    wave_h = nt.nodes.new("ShaderNodeTexWave")
    wave_h.location = (-260, -340)
    wave_h.wave_type = 'BANDS'
    wave_h.bands_direction = 'X'
    wave_h.inputs["Scale"].default_value = 2.2
    wave_h.inputs["Distortion"].default_value = 0.0
    nt.links.new(tex_coord.outputs["Generated"], wave_h.inputs["Vector"])

    mul_box = nt.nodes.new("ShaderNodeMath")
    mul_box.operation = 'MULTIPLY'
    mul_box.location = (-40, -220)
    nt.links.new(wave_v.outputs["Fac"], mul_box.inputs[0])
    nt.links.new(wave_h.outputs["Fac"], mul_box.inputs[1])

    ramp_gloss = nt.nodes.new("ShaderNodeValToRGB")
    ramp_gloss.location = (130, -220)
    el0 = ramp_gloss.color_ramp.elements[0]
    el0.position = 0.14
    el0.color = (0.54, 0.50, 0.46, 1.0)   # luminous warm silver-champagne shadow (never turns gold orange/brown!)
    el1 = ramp_gloss.color_ramp.elements[1]
    el1.position = 0.62
    el1.color = (0.98, 0.96, 0.94, 1.0)   # soft white studio wall
    el2 = ramp_gloss.color_ramp.elements.new(0.84)
    el2.color = (2.10, 2.08, 2.04, 1.0)   # refined studio softbox highlight
    nt.links.new(mul_box.outputs["Value"], ramp_gloss.inputs["Fac"])

    bg_gloss = nt.nodes.new("ShaderNodeBackground")
    bg_gloss.location = (380, -140)
    bg_gloss.inputs["Strength"].default_value = 1.08
    nt.links.new(ramp_gloss.outputs["Color"], bg_gloss.inputs["Color"])
    nt.links.new(bg_gloss.outputs["Background"], mix_sh.inputs[2])


def optimize_lighting_and_eevee(scene):
    lights = {o.name: o for o in bpy.data.objects if o.type == "LIGHT"}
    if "Key_Warm" in lights:
        lt = lights["Key_Warm"].data
        lt.energy = 26.0
        lt.color = (1.0, 0.985, 0.965)
        lt.size = 1.9
    if "Fill_Soft" in lights:
        lt = lights["Fill_Soft"].data
        lt.energy = 16.5
        lt.color = (1.0, 0.975, 0.99)
        lt.size = 2.2
    if "Bounce_Low" in lights:
        lt = lights["Bounce_Low"].data
        lt.energy = 11.0
        lt.color = (1.0, 0.945, 0.92)
        lt.size = 2.4
        lt.use_shadow = False
    if "Rim_Pastel" in lights:
        lt = lights["Rim_Pastel"].data
        lt.energy = 17.5
        lt.color = (1.0, 0.96, 0.99)
        lt.size = 2.4

    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


# ================= MAIN PIPELINE =================
bpy.ops.wm.open_mainfile(filepath=BLEND_STEP2)
scene = bpy.context.scene
body = bpy.data.objects["Airin_Body_Quad"]
mesh = body.data

arm = bpy.data.objects.get("Airin_Rig")
orig_pose_mode = arm.data.pose_position if arm else 'POSE'
if arm:
    arm.data.pose_position = 'REST'
bpy.context.view_layer.update()

img_bc_v2, img_orm_v2, img_ext_v2, poly_classes, expr_map = build_textures_and_classify(body)
img_nrm = bpy.data.images["normal"]

mat0 = mesh.materials[0]
mat0.name = MAT_SPECS[0][0]
wire_body_material_nodes(mat0, 0, img_bc_v2, img_orm_v2, img_ext_v2, img_nrm, preserve_face_expr=True, expr_map=expr_map)

# Remove stale unreferenced old Expr_* images so only synced *_v2 images remain packed!
for old_nm in list(expr_map.keys()):
    old_im = bpy.data.images.get(old_nm)
    if old_im and old_im.users == 0:
        bpy.data.images.remove(old_im)

for m_name, idx in MAT_SPECS[1:]:
    old_m = bpy.data.materials.get(m_name)
    if old_m:
        bpy.data.materials.remove(old_m)
    m = bpy.data.materials.new(m_name)
    m.use_nodes = True
    wire_body_material_nodes(m, idx, img_bc_v2, img_orm_v2, img_ext_v2, img_nrm, preserve_face_expr=False)
    mesh.materials.append(m)

for pi, poly in enumerate(mesh.polygons):
    poly.material_index = int(poly_classes[pi])

upgrade_wand_materials()
build_studio_reflection_world(scene)
optimize_lighting_and_eevee(scene)

if arm:
    arm.data.pose_position = orig_pose_mode
scene.render.film_transparent = True
bpy.context.view_layer.update()

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED UPGRADED BLEND v2:", OUT_BLEND)

# ================= DIAGNOSTIC MULTI-ANGLE + EXPRESSION RENDERS =================
if arm:
    arm.data.pose_position = 'REST'
bpy.context.view_layer.update()

cam_data = bpy.data.cameras.new("DiagAfterCam")
cam_obj = bpy.data.objects.new("DiagAfterCam", cam_data)
scene.collection.objects.link(cam_obj)
orig_cam = scene.camera
scene.camera = cam_obj
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'

w_nt = scene.world.node_tree
w_out = next(n for n in w_nt.nodes if n.type == "OUTPUT_WORLD")
prev_surf = w_out.inputs["Surface"].links[0].from_socket
lp_cam = w_nt.nodes.new("ShaderNodeLightPath")
bg_cam = w_nt.nodes.new("ShaderNodeBackground")
bg_cam.inputs["Color"].default_value = (0.50, 0.49, 0.51, 1.0)
bg_cam.inputs["Strength"].default_value = 1.0
mix_cam = w_nt.nodes.new("ShaderNodeMixShader")
w_nt.links.new(lp_cam.outputs["Is Camera Ray"], mix_cam.inputs["Fac"])
w_nt.links.new(prev_surf, mix_cam.inputs[1])
w_nt.links.new(bg_cam.outputs["Background"], mix_cam.inputs[2])
w_nt.links.new(mix_cam.outputs["Shader"], w_out.inputs["Surface"])

def aim(loc, tgt, lens=65):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

cx, cy, cz, h = -0.0492, 0.0, 0.5, 1.0
views = [
    ("01_full_front", (cx, cy - h * 2.1, cz), (cx, cy, cz), 55),
    ("02_full_back", (cx, cy + h * 2.1, cz), (cx, cy, cz), 55),
    ("03_full_right", (cx - h * 2.1, cy, cz), (cx, cy, cz), 55),
    ("04_full_left", (cx + h * 2.1, cy, cz), (cx, cy, cz), 55),
    ("05_face_crown", (cx, cy - h * 0.95, 0.72), (cx, cy, 0.72), 65),
    ("06_torso_arms", (cx, cy - h * 0.95, 0.42), (cx, cy, 0.42), 65),
    ("07_legs_shoes", (cx, cy - h * 0.95, 0.17), (cx, cy, 0.17), 65),
    ("08_back_hair_dress", (cx, cy + h * 1.15, 0.48), (cx, cy, 0.48), 60),
    ("09_wand_hand", (cx - h * 0.35, cy - h * 0.85, 0.50), (cx - h * 0.30, cy, 0.50), 70),
]
for nm, loc, tgt, lens in views:
    aim(loc, tgt, lens)
    scene.render.filepath = os.path.join(DIAG_DIR, f"{nm}_after.png")
    bpy.ops.render.render(write_still=True)

if arm:
    arm.data.pose_position = 'POSE'
scene.camera = orig_cam
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
for fnum, tag in [(1, "dance_f001_front"), (73, "dance_f073_wink"), (187, "dance_f187_smile"), (331, "dance_f331_back")]:
    scene.frame_set(fnum)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(DIAG_DIR, f"{tag}.png")
    bpy.ops.render.render(write_still=True)

scene.camera = cam_obj
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
for fnum, tag in [(73, "expr_close_f073_wink"), (187, "expr_close_f187_smile")]:
    scene.frame_set(fnum)
    bpy.context.view_layer.update()
    head_bone = arm.pose.bones.get("Head") if arm else None
    if head_bone:
        hp = arm.matrix_world @ head_bone.head
        aim((hp.x, hp.y - 0.85, hp.z + 0.10), (hp.x, hp.y, hp.z + 0.10), 65)
    scene.render.filepath = os.path.join(DIAG_DIR, f"{tag}.png")
    bpy.ops.render.render(write_still=True)

print("STEP 3 v2 COMPLETE!")

# -*- coding: utf-8 -*-
"""Blender 5.3 Headless 3DCG Paper-Clay Typography, Infographics & Official
Horizontal SVG Logo Builder for all 6 cuts of the Paper-Clay Residential CM.

Usage:
  blender --background --python build_blender_clay_3dcg.py -- --mode preview
  blender --background --python build_blender_clay_3dcg.py -- --mode anim --cut 1
  blender --background --python build_blender_clay_3dcg.py -- --mode anim --cut all

Renders 1920x1080 transparent RGBA PNG frames (30fps, Standard color transform
preserving exact brand colors #00B3BD / #85C561 / #EEBD07) with tactile
hand-sculpted paper-clay materials, bevelled 3D Japanese text, 3D comparison
bars / flat graph, and full 3D extruded official horizontal SVG logo.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

# Parse CLI args after "--"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = "preview"
TARGET_CUT = "all"
i = 0
while i < len(argv):
    if argv[i] == "--mode" and i + 1 < len(argv):
        MODE = argv[i + 1]
        i += 2
    elif argv[i] == "--cut" and i + 1 < len(argv):
        TARGET_CUT = argv[i + 1]
        i += 2
    else:
        i += 1

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1")
B3D = WORK / "blender_3dcg"
FLAT_SVG = B3D / "logo_flat_for_blender.svg"
PREV_OUT = B3D / "preview_frames"
SEQ_OUT = B3D / "seq"
BLEND_OUT = B3D / "blend_files"
for d in (PREV_OUT, SEQ_OUT, BLEND_OUT):
    d.mkdir(parents=True, exist_ok=True)

FONT_BOLD_PATH = r"C:\Windows\Fonts\meiryob.ttc"
FONT_HEAVY_PATH = r"C:\Windows\Fonts\DFGothic-EB.ttf"
FONT_UD_PATH = r"C:\Windows\Fonts\BIZ-UDGothicB.ttc"

# Coordinate conversion: CSS top-left px (1920x1080) -> Blender world (19.2 x 10.8, z=0 plane)
W_U = 19.2
H_U = 10.8
LENS_MM = 95.0
SENSOR_MM = 36.0
# Exact pinhole math: visible width at z=0 is CAM_Z * sensor / lens.
# Adding +1.15u (~2.2% margin) compensates perspective expansion of raised z>0 3D clay plaques
# so every cut stays strictly inside 90% title-safe (L>=96, R>=96, T>=54, B>=54).
CAM_Z = W_U * (LENS_MM / SENSOR_MM) + 1.15


def px_to_bl(x_px: float, y_top_px: float) -> tuple[float, float]:
    return (x_px / 100.0, H_U - y_top_px / 100.0)


def rect_to_bl(left_px: float, top_px: float, w_px: float, h_px: float) -> tuple[float, float, float, float]:
    cx = (left_px + w_px * 0.5) / 100.0
    cy = H_U - (top_px + h_px * 0.5) / 100.0
    return (cx, cy, w_px / 100.0, h_px / 100.0)


def srgb_to_linear(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0

    def c(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


# Global caches reset per scene
_MATS: dict[str, bpy.types.Material] = {}
_FONTS: dict[str, bpy.types.VectorFont] = {}


def get_font(kind: str = "bold") -> bpy.types.VectorFont:
    if kind not in _FONTS:
        path = {
            "bold": FONT_BOLD_PATH,
            "heavy": FONT_HEAVY_PATH,
            "ud": FONT_UD_PATH,
        }[kind]
        _FONTS[kind] = bpy.data.fonts.load(path)
    return _FONTS[kind]


def get_clay_mat(name: str, hex_col: str, rough: float = 0.80, bump_str: float = 0.06, emission_str: float = 0.0) -> bpy.types.Material:
    if name in _MATS:
        return _MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lin = srgb_to_linear(hex_col)
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.07
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if emission_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = lin
        bsdf.inputs["Emission Strength"].default_value = emission_str

    if bump_str > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 36.0
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MATS[name] = mat
    return mat


def init_scene(total_frames: int) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    _FONTS.clear()

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.frame_start = 1
    sc.frame_end = total_frames

    # EEVEE samples & crisp quality
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 24
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True

    # Standard color transform so brand hex colors stay faithful!
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    sc.view_settings.exposure = -0.02

    # Warm clay ambient world (transparent film keeps background alpha=0)
    world = bpy.data.worlds.new("ClayWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 0.99, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.68

    # Camera: 95mm mild perspective centered on (9.6, 5.4, 0)
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.type = "PERSP"
    cam_data.lens = LENS_MM
    cam_data.sensor_width = SENSOR_MM
    cam_data.clip_start = 0.1
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = (W_U * 0.5, H_U * 0.5, CAM_Z)
    cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    sc.camera = cam_obj

    # 3-Point Warm Clay Studio Lighting (sculpted bevel highlights + crisp soft shadows!)
    def add_area(name: str, loc, rot_deg, energy: float, size: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    add_area("KeyLight", (18.5, 13.5, 14.5), (32, 34, 0), energy=1750.0, size=8.0, color=(1.0, 0.98, 0.94))
    add_area("FillLight", (1.0, 3.0, 14.5), (-12, -28, 0), energy=620.0, size=10.0, color=(0.94, 0.97, 1.0))
    add_area("RimLight", (9.6, 15.0, 5.0), (65, 0, 0), energy=580.0, size=12.0, color=(1.0, 0.99, 0.95))

    return sc


def make_rounded_rect_curve(name: str, w: float, h: float, r: float, depth: float, bevel: float,
                            mat: bpy.types.Material, loc=(0, 0, 0), parent=None) -> bpy.types.Object:
    """Create a mathematically spike-free plump 3D rounded-rectangle clay plaque via high-res circular arcs."""
    r = min(r, w * 0.48, h * 0.48)
    hw, hh = w * 0.5, h * 0.5
    cd = bpy.data.curves.new(name=name, type="CURVE")
    cd.dimensions = "2D"
    cd.fill_mode = "BOTH"
    cd.extrude = depth * 0.5
    cd.bevel_depth = bevel
    cd.bevel_resolution = 4

    # 4 corner quarter-circles (10 segments each -> 40 smooth CCW points, zero bezier spikes!)
    segs = 10
    corners = [
        (hw - r, -hh + r, -math.pi * 0.5, 0.0),          # bottom-right
        (hw - r, hh - r, 0.0, math.pi * 0.5),            # top-right
        (-hw + r, hh - r, math.pi * 0.5, math.pi),       # top-left
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),      # bottom-left
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for k in range(segs + 1):
            ang = a0 + (a1 - a0) * (k / segs)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang), 0.0, 1.0))

    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for idx, pt in enumerate(pts):
        sp.points[idx].co = pt
    sp.use_cyclic_u = True

    obj = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj


def make_3d_text(name: str, body: str, size: float, mat: bpy.types.Material,
                 loc=(0, 0, 0), align_x="LEFT", align_y="CENTER",
                 font_kind="bold", extrude=0.045, bevel=0.010,
                 space_char=1.04, space_line=1.22, parent=None) -> bpy.types.Object:
    """Create crisp spike-free 3D clay extruded Japanese text."""
    fd = bpy.data.curves.new(name=name, type="FONT")
    fd.body = body
    fd.font = get_font(font_kind)
    fd.size = size
    fd.align_x = align_x
    fd.align_y = align_y
    fd.extrude = extrude * 0.5
    # Zero curve bevel prevents 100% of acute-angle miter spikes on Japanese kanji/kana strokes;
    # plump 3D clay depth is delivered cleanly via extrusion + tactile clay shader + 3-point shadows!
    fd.bevel_depth = 0.0
    fd.bevel_resolution = 0
    fd.space_character = space_char
    fd.space_line = space_line

    obj = bpy.data.objects.new(name, fd)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj


def make_3d_check_badge(name: str, radius: float, loc=(0, 0, 0), parent=None) -> bpy.types.Object:
    """3D green clay circle button + white extruded checkmark."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    if parent:
        root.parent = parent
    root.location = loc

    m_green = get_clay_mat("ClayGreen", "#68A842", rough=0.76, bump_str=0.07)
    m_white = get_clay_mat("ClayWhitePure", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Disc via rounded rect with r=radius
    make_rounded_rect_curve(f"{name}_disc", radius * 2.0, radius * 2.0, radius * 0.99,
                            depth=0.08, bevel=0.035, mat=m_green, loc=(0, 0, 0.04), parent=root)

    # Checkmark stroke curve
    cd = bpy.data.curves.new(f"{name}_chk", type="CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius * 0.14
    cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(2)
    s = radius
    sp.points[0].co = (-s * 0.42, 0.02 * s, 0.10, 1.0)
    sp.points[1].co = (-s * 0.10, -s * 0.30, 0.10, 1.0)
    sp.points[2].co = (s * 0.44, s * 0.30, 0.10, 1.0)
    chk = bpy.data.objects.new(f"{name}_chk", cd)
    bpy.context.scene.collection.objects.link(chk)
    chk.data.materials.append(m_white)
    chk.parent = root
    return root


def import_official_logo_3d(name: str, target_width_u: float, loc=(0, 0, 0),
                            parent=None, animate_wave_start: int | None = None) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Import official flattened SVG logo, convert every single curve (including
    teal roof stroke + 35 green/yellow fills + 株式会社 4 chars) into tactile
    3D extruded paper-clay geometry preserving exact aspect ratio & brand colors."""
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(FLAT_SVG))
    imported = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]

    # Brand paper-clay materials (faithful to official SVG hex!)
    m_teal = get_clay_mat("LogoTeal", "#00B3BD", rough=0.76, bump_str=0.07, emission_str=0.04)
    m_green = get_clay_mat("LogoGreen", "#85C561", rough=0.78, bump_str=0.07, emission_str=0.04)
    m_yellow = get_clay_mat("LogoYellow", "#EEBD07", rough=0.76, bump_str=0.07, emission_str=0.04)

    # Determine original colors from SVG IDs (exact mapping from 飯田まちづくり電力_logo.svg)
    yellow_ids = {
        "path3713-6", "path3715-8", "path3717-0", "path3719-8", "path3721-9",
        "path3725-5", "path3727-1",
        "path3861-0", "path3863-7", "path3865-6", "path3867-9", "path3869-9",
        "path3871-5", "path3873-5",
    }
    teal_ids = {"path3703-7"}

    # Compute raw bounding box across all 36 imported curves
    bpy.context.view_layer.update()
    min_x, max_x = 1e9, -1e9
    min_y, max_y = 1e9, -1e9
    for o in imported:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_x = min(min_x, wc.x)
            max_x = max(max_x, wc.x)
            min_y = min(min_y, wc.y)
            max_y = max(max_y, wc.y)

    raw_w = max(1e-6, max_x - min_x)
    raw_cx = (min_x + max_x) * 0.5
    raw_cy = (min_y + max_y) * 0.5
    scale_factor = target_width_u / raw_w

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    if parent:
        root.parent = parent
    root.location = loc

    # Create a centered holder so scale_factor is uniform
    holder = bpy.data.objects.new(f"{name}_holder", None)
    bpy.context.scene.collection.objects.link(holder)
    holder.parent = root
    holder.scale = (scale_factor, scale_factor, scale_factor)

    # Sort left-to-right for wave pop animation
    part_entries = []
    for o in imported:
        # Clean curve ID base (strip .001 suffix if any)
        base_id = o.name.split(".")[0]
        # Compute world center for sorting & local origin centering
        pts_w = [o.matrix_world @ Vector(b) for b in o.bound_box]
        ox = sum(v.x for v in pts_w) / 8.0
        oy = sum(v.y for v in pts_w) / 8.0

        # Reparent cleanly under holder with shifted offset (force Z=0 cleanly in front of plaque!)
        mat_w = o.matrix_world.copy()
        o.parent = holder
        # Translate in holder space so (raw_cx, raw_cy) -> (0, 0) and Z=0 strictly!
        mat_w.translation.x -= raw_cx
        mat_w.translation.y -= raw_cy
        mat_w.translation.z = 0.0
        o.matrix_basis = mat_w

        cd = o.data
        cd.materials.clear()
        if base_id in teal_ids:
            # Roof stroke path: flatten all control points to Z=0 and render as plump round clay rope!
            for sp in cd.splines:
                for bp in sp.bezier_points:
                    bp.co.z = 0.0
                    bp.handle_left.z = 0.0
                    bp.handle_right.z = 0.0
            cd.dimensions = "3D"
            cd.fill_mode = "FULL"
            cd.extrude = 0.0
            cd.bevel_depth = 0.00105
            cd.bevel_resolution = 5
            cd.use_fill_caps = True
            cd.materials.append(m_teal)
            # Lift slightly proud of fills so the continuous teal roof + bottom cable never clip into battery!
            o.location.z = 0.0022
        else:
            cd.dimensions = "2D"
            cd.fill_mode = "BOTH"
            is_small_co = base_id in {"path3502", "path3505", "path3508", "path3511"}
            cd.extrude = 0.0016 if is_small_co else 0.0023
            # Zero bevel on all SVG fill paths eliminates 100% of acute miter spikes (including 電/力/にんじん/株式会社)
            # while keeping full tactile 3D clay thickness and exact official silhouette!
            cd.bevel_depth = 0.0
            cd.bevel_resolution = 0
            cd.materials.append(m_yellow if base_id in yellow_ids else m_green)
            o.location.z = 0.0008

        norm_x = (ox - min_x) / raw_w
        part_entries.append((norm_x, o))

    part_entries.sort(key=lambda t: t[0])

    # Optional wave pop animation across the 36 logo parts (left mark -> name -> 株式会社)
    if animate_wave_start is not None:
        for norm_x, o in part_entries:
            f0 = animate_wave_start + int(round(norm_x * 18.0))
            orig_scale = tuple(o.scale)
            orig_z = o.location.z
            # Hidden before f0
            o.scale = (0.001, 0.001, 0.001)
            o.location.z = orig_z - 0.003
            o.keyframe_insert("scale", frame=max(1, f0 - 1))
            o.keyframe_insert("location", index=2, frame=max(1, f0 - 1))
            # Overshoot clay pop
            o.scale = tuple(s * 1.14 for s in orig_scale)
            o.location.z = orig_z + 0.0025
            o.keyframe_insert("scale", frame=f0 + 7)
            o.keyframe_insert("location", index=2, frame=f0 + 7)
            # Settle
            o.scale = orig_scale
            o.location.z = orig_z
            o.keyframe_insert("scale", frame=f0 + 13)
            o.keyframe_insert("location", index=2, frame=f0 + 13)

    return root, [o for _, o in part_entries]


def animate_pop(obj: bpy.types.Object, start_frame: int, dur: int = 16,
                overshoot: float = 1.055, tilt_deg: float = 14.0, drop_y: float = 0.24) -> None:
    """Animate a 3D clay plaque or hero number popping in with tactile clay bounce."""
    orig_loc = tuple(obj.location)
    orig_rot = tuple(obj.rotation_euler)
    orig_scl = tuple(obj.scale)

    f0 = max(1, start_frame)
    f_peak = f0 + int(dur * 0.58)
    f_end = f0 + dur

    # Frame 1..f0-1: parked tiny (invisible)
    if f0 > 1:
        obj.scale = (0.0001, 0.0001, 0.0001)
        obj.location = (orig_loc[0], orig_loc[1] - drop_y, orig_loc[2] - 0.3)
        obj.rotation_euler = (orig_rot[0] - math.radians(tilt_deg), orig_rot[1], orig_rot[2])
        obj.keyframe_insert("scale", frame=1)
        obj.keyframe_insert("scale", frame=f0 - 1)
        obj.keyframe_insert("location", frame=f0 - 1)
        obj.keyframe_insert("rotation_euler", frame=f0 - 1)

    # Start frame: tiny
    obj.scale = (0.05, 0.05, 0.05)
    obj.location = (orig_loc[0], orig_loc[1] - drop_y, orig_loc[2] - 0.25)
    obj.rotation_euler = (orig_rot[0] - math.radians(tilt_deg), orig_rot[1], orig_rot[2])
    obj.keyframe_insert("scale", frame=f0)
    obj.keyframe_insert("location", frame=f0)
    obj.keyframe_insert("rotation_euler", frame=f0)

    # Overshoot peak
    obj.scale = tuple(s * overshoot for s in orig_scl)
    obj.location = (orig_loc[0], orig_loc[1] + drop_y * 0.14, orig_loc[2] + 0.06)
    obj.rotation_euler = (orig_rot[0] + math.radians(tilt_deg * 0.16), orig_rot[1], orig_rot[2])
    obj.keyframe_insert("scale", frame=f_peak)
    obj.keyframe_insert("location", frame=f_peak)
    obj.keyframe_insert("rotation_euler", frame=f_peak)

    # Settle cleanly
    obj.scale = orig_scl
    obj.location = orig_loc
    obj.rotation_euler = orig_rot
    obj.keyframe_insert("scale", frame=f_end)
    obj.keyframe_insert("location", frame=f_end)
    obj.keyframe_insert("rotation_euler", frame=f_end)


def animate_bar_grow_x(obj: bpy.types.Object, start_frame: int, dur: int = 16, width_u: float = 4.0) -> None:
    """Grow a 3D bar smoothly from its left edge."""
    orig_x = obj.location.x
    orig_sx = obj.scale.x
    left_x = orig_x - width_u * 0.5

    f0 = max(1, start_frame)
    f1 = f0 + dur

    obj.scale.x = 0.001
    obj.location.x = left_x
    obj.keyframe_insert("scale", index=0, frame=1)
    obj.keyframe_insert("location", index=0, frame=1)
    obj.keyframe_insert("scale", index=0, frame=f0)
    obj.keyframe_insert("location", index=0, frame=f0)

    obj.scale.x = orig_sx
    obj.location.x = orig_x
    obj.keyframe_insert("scale", index=0, frame=f1)
    obj.keyframe_insert("location", index=0, frame=f1)


def make_group(name: str, loc=(0, 0, 0), rot_deg=(0, 0, 0)) -> bpy.types.Object:
    g = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(g)
    g.location = loc
    g.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return g


def add_legal_plaque(text: str, start_frame: int = 6) -> bpy.types.Object:
    """90% title-safe bottom legal disclaimer: centered at y_top=998px (bottom edge ~1018px <= 1026px!)."""
    cx, cy, w, h = rect_to_bl(260, 976, 1400, 44)
    g = make_group("LegalGroup", (cx, cy, 0.02))
    m_bg = get_clay_mat("ClayLegalBg", "#FFFDF8", rough=0.86, bump_str=0.03, emission_str=0.06)
    m_txt = get_clay_mat("ClayLegalTxt", "#34302C", rough=0.72, bump_str=0.02)
    make_rounded_rect_curve("LegalPlaque", w, h, 0.21, depth=0.04, bevel=0.015, mat=m_bg, loc=(0, 0, 0), parent=g)
    make_3d_text("LegalText", text, size=0.195, mat=m_txt, loc=(0, -0.01, 0.052),
                 align_x="CENTER", align_y="CENTER", font_kind="ud", extrude=0.014, bevel=0.002,
                 space_char=1.02, parent=g)
    animate_pop(g, start_frame, dur=10, overshoot=1.02, tilt_deg=4.0, drop_y=0.10)
    return g


# =====================================================================
# CUT BUILDERS (All 6 Paper-Clay Cuts — 100% Blender 5.3 3DCG!)
# =====================================================================
def build_cut01() -> tuple[int, int]:
    """Cut 01 (5s / 150f): Top-left 3D mini logo + Top-right 3D hook plaque (safe above mom's raised hands!)."""
    init_scene(150)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5A9E39", rough=0.76, bump_str=0.07)
    m_gold = get_clay_mat("ClayGold", "#E5A800", rough=0.74, bump_str=0.08)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top-left subtle 3D mini official logo badge (x=96..366, y=56..132)
    cx_l, cy_l, wl, hl = rect_to_bl(96, 56, 270, 78)
    g_logo = make_group("C1_MiniLogo", (cx_l, cy_l, 0.04), rot_deg=(0, 2, 0))
    make_rounded_rect_curve("C1_LogoPlate", wl, hl, 0.18, depth=0.07, bevel=0.03, mat=m_cream, loc=(0, 0, 0), parent=g_logo)
    import_official_logo_3d("C1_SVGLogo", target_width_u=2.24, loc=(0, 0, 0.09), parent=g_logo)
    animate_pop(g_logo, 8, dur=14, overshoot=1.06, tilt_deg=12.0)

    # Top-right hook 3D clay card (x=1080..1824, y=54..286 -> bottom 286px, safely above mom's hands y~340!)
    cx, cy, w, h = rect_to_bl(1080, 54, 744, 232)
    g_card = make_group("C1_HookCard", (cx, cy, 0.06), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C1_Plaque", w, h, 0.28, depth=0.11, bevel=0.045, mat=m_cream, loc=(0, 0, 0), parent=g_card)

    # Pill: 戸建て住宅のみなさまへ (plaque front = 0.10, pill center 0.12 -> pill front 0.19 -> text at 0.22!)
    make_rounded_rect_curve("C1_Pill", 3.15, 0.44, 0.21, depth=0.08, bevel=0.03, mat=m_teal, loc=(-1.78, 0.66, 0.12), parent=g_card)
    make_3d_text("C1_PillTxt", "戸建て住宅のみなさまへ", 0.23, m_white, loc=(-1.78, 0.65, 0.215),
                 align_x="CENTER", font_kind="bold", extrude=0.025, bevel=0.004, parent=g_card)

    # Main 3D Headline (proud of plaque front 0.10 -> z=0.145)
    make_3d_text("C1_Line1", "おうちの電気代、", 0.47, m_ink, loc=(-3.32, 0.04, 0.145),
                 align_x="LEFT", font_kind="heavy", extrude=0.055, bevel=0.008, parent=g_card)
    make_3d_text("C1_Line2a", "基本料金が", 0.48, m_green, loc=(-3.32, -0.58, 0.145),
                 align_x="LEFT", font_kind="heavy", extrude=0.055, bevel=0.008, parent=g_card)
    t_zero = make_3d_text("C1_Hero0", "0", 0.72, m_gold, loc=(-0.50, -0.55, 0.19),
                          align_x="CENTER", font_kind="heavy", extrude=0.095, bevel=0.016, parent=g_card)
    make_3d_text("C1_Line2b", "円！？", 0.48, m_green, loc=(-0.05, -0.58, 0.145),
                 align_x="LEFT", font_kind="heavy", extrude=0.055, bevel=0.008, parent=g_card)

    animate_pop(g_card, 10, dur=16, overshoot=1.06, tilt_deg=14.0)
    animate_pop(t_zero, 20, dur=14, overshoot=1.22, tilt_deg=18.0, drop_y=0.08)
    return 150, 50  # (total_frames, settle_frame)


def build_cut02() -> tuple[int, int]:
    """Cut 02 (5s / 150f): Merit 1 '基本料金 0円!' + 3D extruded comparison bar animation."""
    init_scene(150)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5B9F3A", rough=0.76, bump_str=0.07)
    m_gold = get_clay_mat("ClayGold", "#E5A800", rough=0.74, bump_str=0.08)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_muted = get_clay_mat("ClayMuted", "#525F68", rough=0.76, bump_str=0.04)
    m_gray1 = get_clay_mat("ClayGray1", "#9FA9B1", rough=0.82, bump_str=0.06)
    m_gray2 = get_clay_mat("ClayGray2", "#D5DCE2", rough=0.84, bump_str=0.05)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top card: Merit 1 (x=960..1824, y=106..442) -> plaque front = 0.105
    cx1, cy1, w1, h1 = rect_to_bl(960, 106, 864, 336)
    g1 = make_group("C2_MeritCard", (cx1, cy1, 0.06), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C2_P1", w1, h1, 0.28, depth=0.12, bevel=0.045, mat=m_cream, loc=(0, 0, 0), parent=g1)

    make_rounded_rect_curve("C2_Pill", 2.05, 0.48, 0.23, depth=0.08, bevel=0.03, mat=m_green, loc=(-2.82, 1.02, 0.13), parent=g1)
    make_3d_text("C2_PillT", "メリット ①", 0.25, m_white, loc=(-2.82, 1.01, 0.225), align_x="CENTER", font_kind="bold", extrude=0.025, bevel=0.004, parent=g1)
    make_3d_text("C2_SubPlan", "シンプルプラン", 0.29, m_muted, loc=(-1.52, 1.01, 0.145), align_x="LEFT", font_kind="bold", extrude=0.032, bevel=0.005, parent=g1)

    make_3d_text("C2_HeroL", "基本料金", 0.68, m_ink, loc=(-3.82, -0.02, 0.155), align_x="LEFT", font_kind="heavy", extrude=0.07, bevel=0.012, parent=g1)
    t_zero = make_3d_text("C2_Hero0", "0", 1.32, m_green, loc=(-0.18, 0.06, 0.22), align_x="CENTER", font_kind="heavy", extrude=0.13, bevel=0.025, parent=g1)
    make_3d_text("C2_HeroR", "円！", 0.68, m_green, loc=(0.54, -0.02, 0.155), align_x="LEFT", font_kind="heavy", extrude=0.07, bevel=0.012, parent=g1)
    make_3d_text("C2_Foot", "毎月の固定費がかからないから、ずっとおトク。", 0.27, m_muted, loc=(-3.82, -1.04, 0.145), align_x="LEFT", font_kind="bold", extrude=0.026, bevel=0.004, parent=g1)

    animate_pop(g1, 6, dur=16, overshoot=1.06, tilt_deg=14.0)
    animate_pop(t_zero, 16, dur=16, overshoot=1.24, tilt_deg=20.0, drop_y=0.10)

    # Bottom card: 3D Bar Comparison (x=960..1824, y=482..872) -> plaque front = 0.095
    cx2, cy2, w2, h2 = rect_to_bl(960, 482, 864, 390)
    g2 = make_group("C2_CompCard", (cx2, cy2, 0.05), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C2_P2", w2, h2, 0.26, depth=0.11, bevel=0.04, mat=m_cream, loc=(0, 0, 0), parent=g2)

    make_3d_text("C2_CTitle", "毎月の電気料金のしくみ", 0.25, m_ink, loc=(-3.82, 1.44, 0.135), align_x="LEFT", font_kind="bold", extrude=0.026, bevel=0.004, parent=g2)

    # Row 1: Conventional (bars at z=0.125, front=0.198 -> text at 0.225!)
    make_3d_text("C2_R1Lbl", "一般的な電気料金", 0.22, m_muted, loc=(-3.82, 0.96, 0.135), align_x="LEFT", font_kind="bold", extrude=0.022, bevel=0.004, parent=g2)
    b1a = make_rounded_rect_curve("C2_B1a", 2.40, 0.62, 0.12, depth=0.09, bevel=0.028, mat=m_gray1, loc=(-2.62, 0.42, 0.125), parent=g2)
    make_3d_text("C2_B1aT", "基本料金", 0.24, m_white, loc=(-2.62, 0.41, 0.225), align_x="CENTER", font_kind="bold", extrude=0.022, bevel=0.004, parent=g2)
    b1b = make_rounded_rect_curve("C2_B1b", 5.14, 0.62, 0.12, depth=0.09, bevel=0.028, mat=m_gray2, loc=(1.25, 0.42, 0.125), parent=g2)
    make_3d_text("C2_B1bT", "使った分（段階単価）", 0.24, m_ink, loc=(1.25, 0.41, 0.225), align_x="CENTER", font_kind="bold", extrude=0.022, bevel=0.004, parent=g2)

    # Row 2: Iiden Simple Plan (bars at z=0.135, front=0.230 -> text at 0.260!)
    make_3d_text("C2_R2Lbl", "飯田まちづくり電力（シンプルプラン）", 0.24, m_teal, loc=(-3.82, -0.34, 0.135), align_x="LEFT", font_kind="bold", extrude=0.026, bevel=0.004, parent=g2)
    b2a = make_rounded_rect_curve("C2_B2a", 2.08, 0.72, 0.14, depth=0.12, bevel=0.035, mat=m_gold, loc=(-2.78, -0.96, 0.135), parent=g2)
    make_3d_text("C2_B2aT", "基本料金 0円", 0.235, m_white, loc=(-2.78, -0.97, 0.260), align_x="CENTER", font_kind="heavy", extrude=0.028, bevel=0.004, parent=g2)
    b2b = make_rounded_rect_curve("C2_B2b", 5.46, 0.72, 0.14, depth=0.12, bevel=0.035, mat=m_teal, loc=(1.09, -0.96, 0.135), parent=g2)
    make_3d_text("C2_B2bT", "使った分だけお支払い！", 0.28, m_white, loc=(1.09, -0.97, 0.260), align_x="CENTER", font_kind="heavy", extrude=0.03, bevel=0.005, parent=g2)

    animate_pop(g2, 30, dur=16, overshoot=1.05, tilt_deg=12.0)
    animate_bar_grow_x(b1a, 42, dur=12, width_u=2.40)
    animate_bar_grow_x(b1b, 46, dur=14, width_u=5.14)
    animate_bar_grow_x(b2a, 50, dur=12, width_u=2.08)
    animate_bar_grow_x(b2b, 54, dur=16, width_u=5.46)
    return 150, 76


def build_cut03() -> tuple[int, int]:
    """Cut 03 (6s / 180f): Merit 2 'ワンプライス' + 3D stairs-vs-flat bar graph.
    Starts at frame 32 (t=1.07s) AFTER the left standing clay blocks finish toppling (QA fix #3!)."""
    init_scene(180)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5D9F3C", rough=0.76, bump_str=0.07)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_muted = get_clay_mat("ClayMuted", "#525F68", rough=0.76, bump_str=0.04)
    m_g1 = get_clay_mat("ClayStair1", "#C5CDD2", rough=0.82, bump_str=0.06)
    m_g2 = get_clay_mat("ClayStair2", "#B0BBC2", rough=0.82, bump_str=0.06)
    m_g3 = get_clay_mat("ClayStair3", "#98A6AF", rough=0.82, bump_str=0.06)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top-left Merit 2 card (x=96..776, y=84..364) — appears at frame 32 after blocks collapse!
    cx1, cy1, w1, h1 = rect_to_bl(96, 84, 680, 280)
    g1 = make_group("C3_Merit2", (cx1, cy1, 0.06), rot_deg=(0, 2.5, 0))
    make_rounded_rect_curve("C3_P1", w1, h1, 0.28, depth=0.12, bevel=0.045, mat=m_cream, loc=(0, 0, 0), parent=g1)
    make_rounded_rect_curve("C3_Pill", 2.05, 0.46, 0.22, depth=0.08, bevel=0.03, mat=m_teal, loc=(-1.95, 0.78, 0.13), parent=g1)
    make_3d_text("C3_PillT", "メリット ②", 0.24, m_white, loc=(-1.95, 0.77, 0.225), align_x="CENTER", font_kind="bold", extrude=0.025, bevel=0.004, parent=g1)
    make_3d_text("C3_Title", "ワンプライス", 0.64, m_teal, loc=(-2.98, -0.02, 0.155), align_x="LEFT", font_kind="heavy", extrude=0.075, bevel=0.012, parent=g1)
    make_3d_text("C3_Sub", "使った分だけお支払い", 0.34, m_ink, loc=(-2.98, -0.78, 0.145), align_x="LEFT", font_kind="bold", extrude=0.04, bevel=0.006, parent=g1)
    # Start at frame 42 (t=1.40s) so the left standing clay blocks are 100% toppled with zero touch!
    animate_pop(g1, 42, dur=16, overshoot=1.06, tilt_deg=14.0)

    # Top-right 3D Stairs vs Flat graph card (x=1304..1824, y=84..372)
    cx2, cy2, w2, h2 = rect_to_bl(1304, 84, 520, 288)
    g2 = make_group("C3_Graph", (cx2, cy2, 0.06), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C3_P2", w2, h2, 0.26, depth=0.11, bevel=0.04, mat=m_cream, loc=(0, 0, 0), parent=g2)
    make_3d_text("C3_GTitle", "たくさん使っても単価がずっと一定", 0.21, m_ink, loc=(-2.26, 1.06, 0.135), align_x="LEFT", font_kind="bold", extrude=0.022, bevel=0.004, parent=g2)
    make_3d_text("C3_GSub", "一般的：3段階で単価アップ", 0.175, m_muted, loc=(-2.26, 0.68, 0.135), align_x="LEFT", font_kind="bold", extrude=0.018, bevel=0.003, parent=g2)

    # 3D Stair blocks (rising left to right)
    make_rounded_rect_curve("C3_St1", 1.32, 0.30, 0.06, depth=0.10, bevel=0.022, mat=m_g1, loc=(-1.42, -0.74, 0.115), parent=g2)
    make_rounded_rect_curve("C3_St2", 1.32, 0.58, 0.06, depth=0.10, bevel=0.022, mat=m_g2, loc=(0.0, -0.60, 0.115), parent=g2)
    make_rounded_rect_curve("C3_St3", 1.32, 0.90, 0.06, depth=0.10, bevel=0.022, mat=m_g3, loc=(1.42, -0.44, 0.115), parent=g2)

    # Bold 3D Green Flat Beam cutting cleanly across in front!
    flat_bar = make_rounded_rect_curve("C3_FlatBar", 4.24, 0.16, 0.075, depth=0.12, bevel=0.03, mat=m_green, loc=(0.0, -0.34, 0.22), parent=g2)
    # Green pill badge above flat bar
    g_badge = make_group("C3_FlatBadge", (0.86, 0.34, 0.16), (0, 0, 0))
    g_badge.parent = g2
    make_rounded_rect_curve("C3_FB_Bg", 2.34, 0.40, 0.19, depth=0.08, bevel=0.028, mat=m_green, loc=(0, 0, 0), parent=g_badge)
    make_3d_text("C3_FB_Txt", "一律フラット単価！", 0.195, m_white, loc=(0, -0.01, 0.095), align_x="CENTER", font_kind="heavy", extrude=0.022, bevel=0.004, parent=g_badge)
    make_3d_text("C3_Axis", "使用量（kWh）→", 0.165, m_muted, loc=(2.18, -1.16, 0.135), align_x="RIGHT", font_kind="bold", extrude=0.016, bevel=0.003, parent=g2)

    animate_pop(g2, 46, dur=16, overshoot=1.06, tilt_deg=12.0)
    animate_bar_grow_x(flat_bar, 58, dur=18, width_u=4.24)
    animate_pop(g_badge, 66, dur=14, overshoot=1.16, tilt_deg=14.0, drop_y=0.08)

    add_legal_plaque("※契約容量により1kWh単価が異なります。燃料費調整額・電源調達調整費・再エネ賦課金が別途かかります。", start_frame=6)
    return 180, 88


def build_cut04() -> tuple[int, int]:
    """Cut 04 (5s / 150f): Merit 3 + 3 strictly equal-height 3D clay check plaques across top sky."""
    init_scene(150)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5B9F3A", rough=0.76, bump_str=0.07)
    m_gold = get_clay_mat("ClayGold", "#D99600", rough=0.74, bump_str=0.08)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_muted = get_clay_mat("ClayMuted", "#525F68", rough=0.76, bump_str=0.04)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top title banner (centered, y=64..144)
    cx_h, cy_h, wh, hh = rect_to_bl(410, 64, 1100, 80)
    g_head = make_group("C4_Header", (cx_h, cy_h, 0.06))
    make_rounded_rect_curve("C4_HPill", 2.00, 0.56, 0.27, depth=0.10, bevel=0.035, mat=m_green, loc=(-4.35, 0.0, 0.04), parent=g_head)
    make_3d_text("C4_HPillT", "メリット ③", 0.25, m_white, loc=(-4.35, -0.01, 0.145), align_x="CENTER", font_kind="bold", extrude=0.025, bevel=0.004, parent=g_head)
    make_rounded_rect_curve("C4_HPlaque", 8.65, 0.74, 0.36, depth=0.10, bevel=0.038, mat=m_cream, loc=(1.15, 0.0, 0.0), parent=g_head)
    make_3d_text("C4_HTxt", "戸建ての切り替えも、かんたん・安心", 0.41, m_ink, loc=(1.15, -0.01, 0.13), align_x="CENTER", font_kind="heavy", extrude=0.045, bevel=0.008, parent=g_head)
    animate_pop(g_head, 6, dur=14, overshoot=1.05, tilt_deg=10.0)

    # 3 strictly EQUAL-SIZE 3D cards (x=96..1824, each w=554px, h=164px, gap=33px -> exact 90% title-safe!)
    cards_cfg = [
        (96, 14, "切替費用 ", "0円", m_green, "お申し込み手続きもカンタン"),
        (683, 30, "原則 工事不要", "", m_teal, "そのまま切り替え完了"),
        (1270, 46, "品質は", "そのまま", m_gold, "これまで通り安心して使える"),
    ]
    for idx, (left_px, st_f, t1, t2, accent_mat, sub) in enumerate(cards_cfg, start=1):
        cx, cy, w, h = rect_to_bl(left_px, 168, 554, 164)
        rot_y = 2.0 if idx == 1 else (-2.0 if idx == 3 else 0.0)
        gc = make_group(f"C4_Card{idx}", (cx, cy, 0.06), rot_deg=(0, rot_y, 0))
        make_rounded_rect_curve(f"C4_P{idx}", w, h, 0.26, depth=0.12, bevel=0.042, mat=m_cream, loc=(0, 0, 0), parent=gc)
        make_3d_check_badge(f"C4_Chk{idx}", 0.30, loc=(-2.12, 0.0, 0.09), parent=gc)

        if idx == 1:
            make_3d_text(f"C4_T1a_{idx}", "切替費用", 0.38, m_ink, loc=(-1.58, 0.22, 0.145), align_x="LEFT", font_kind="heavy", extrude=0.045, bevel=0.008, parent=gc)
            make_3d_text(f"C4_T1b_{idx}", "0", 0.50, m_green, loc=(0.30, 0.24, 0.165), align_x="LEFT", font_kind="heavy", extrude=0.065, bevel=0.012, parent=gc)
            make_3d_text(f"C4_T1c_{idx}", "円", 0.38, m_green, loc=(0.74, 0.22, 0.145), align_x="LEFT", font_kind="heavy", extrude=0.045, bevel=0.008, parent=gc)
        elif idx == 2:
            make_3d_text(f"C4_T1_{idx}", "原則 工事不要", 0.39, m_teal, loc=(-1.58, 0.22, 0.145), align_x="LEFT", font_kind="heavy", extrude=0.048, bevel=0.008, parent=gc)
        else:
            make_3d_text(f"C4_T1a_{idx}", "品質は", 0.38, m_ink, loc=(-1.58, 0.22, 0.145), align_x="LEFT", font_kind="heavy", extrude=0.045, bevel=0.008, parent=gc)
            make_3d_text(f"C4_T1b_{idx}", "そのまま", 0.39, m_gold, loc=(-0.22, 0.22, 0.15), align_x="LEFT", font_kind="heavy", extrude=0.05, bevel=0.009, parent=gc)

        make_3d_text(f"C4_Sub{idx}", sub, 0.215, m_muted, loc=(-1.58, -0.34, 0.135), align_x="LEFT", font_kind="bold", extrude=0.022, bevel=0.004, parent=gc)
        animate_pop(gc, st_f, dur=15, overshoot=1.08, tilt_deg=15.0)

    add_legal_plaque("※スマートメーター未設置時は一般送配電事業者による交換工事（原則無料）が必要です。", start_frame=6)
    return 150, 68


def build_cut05() -> tuple[int, int]:
    """Cut 05 (4s / 120f): Free Simulation 2-step 3D clay card + Golden 3D Inquiry CTA plaque."""
    init_scene(120)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_tint_t = get_clay_mat("ClayTintTeal", "#E5F4F5", rough=0.84, bump_str=0.04)
    m_tint_g = get_clay_mat("ClayTintGreen", "#ECF5E6", rough=0.84, bump_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5B9F3A", rough=0.76, bump_str=0.07)
    m_gold = get_clay_mat("ClayGold", "#E3A400", rough=0.74, bump_str=0.07)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top card: Simulation steps (x=1054..1824, y=108..658) -> plaque front 0.105
    cx1, cy1, w1, h1 = rect_to_bl(1054, 108, 770, 550)
    g1 = make_group("C5_SimCard", (cx1, cy1, 0.06), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C5_P1", w1, h1, 0.28, depth=0.12, bevel=0.045, mat=m_cream, loc=(0, 0, 0), parent=g1)

    make_rounded_rect_curve("C5_Pill", 2.40, 0.46, 0.22, depth=0.08, bevel=0.03, mat=m_teal, loc=(-2.18, 2.02, 0.13), parent=g1)
    make_3d_text("C5_PillT", "まずはチェック！", 0.23, m_white, loc=(-2.18, 2.01, 0.225), align_x="CENTER", font_kind="bold", extrude=0.025, bevel=0.004, parent=g1)

    make_3d_text("C5_T1", "検針票で", 0.48, m_ink, loc=(-3.36, 1.24, 0.15), align_x="LEFT", font_kind="heavy", extrude=0.055, bevel=0.009, parent=g1)
    make_3d_text("C5_T2", "無料料金シミュレーション", 0.465, m_teal, loc=(-3.36, 0.54, 0.155), align_x="LEFT", font_kind="heavy", extrude=0.06, bevel=0.009, parent=g1)

    # STEP 1 row (bg front = 0.175, tag front = 0.225 -> text at 0.255!)
    make_rounded_rect_curve("C5_S1Bg", 6.72, 0.80, 0.18, depth=0.07, bevel=0.025, mat=m_tint_t, loc=(0.0, -0.48, 0.115), parent=g1)
    make_rounded_rect_curve("C5_S1Tag", 1.38, 0.46, 0.12, depth=0.08, bevel=0.024, mat=m_teal, loc=(-2.42, -0.48, 0.165), parent=g1)
    make_3d_text("C5_S1TagT", "STEP 1", 0.21, m_white, loc=(-2.42, -0.49, 0.255), align_x="CENTER", font_kind="heavy", extrude=0.022, bevel=0.003, parent=g1)
    make_3d_text("C5_S1Txt", "お手元に検針票を準備", 0.28, m_ink, loc=(-1.52, -0.49, 0.205), align_x="LEFT", font_kind="bold", extrude=0.028, bevel=0.004, parent=g1)

    # STEP 2 row
    make_rounded_rect_curve("C5_S2Bg", 6.72, 0.80, 0.18, depth=0.07, bevel=0.025, mat=m_tint_g, loc=(0.0, -1.48, 0.115), parent=g1)
    make_rounded_rect_curve("C5_S2Tag", 1.38, 0.46, 0.12, depth=0.08, bevel=0.024, mat=m_green, loc=(-2.42, -1.48, 0.165), parent=g1)
    make_3d_text("C5_S2TagT", "STEP 2", 0.21, m_white, loc=(-2.42, -1.49, 0.255), align_x="CENTER", font_kind="heavy", extrude=0.022, bevel=0.003, parent=g1)
    make_3d_text("C5_S2Txt", "いくらおトクか無料で確認！", 0.28, m_ink, loc=(-1.52, -1.49, 0.205), align_x="LEFT", font_kind="bold", extrude=0.028, bevel=0.004, parent=g1)

    animate_pop(g1, 6, dur=16, overshoot=1.06, tilt_deg=14.0)

    # Bottom golden CTA plaque (x=1054..1824, y=694..848 -> plaque front = 0.118 -> text at 0.165!)
    cx2, cy2, w2, h2 = rect_to_bl(1054, 694, 770, 154)
    g2 = make_group("C5_CTA", (cx2, cy2, 0.08), rot_deg=(0, -2.5, 0))
    make_rounded_rect_curve("C5_P2", w2, h2, 0.24, depth=0.14, bevel=0.048, mat=m_gold, loc=(0, 0, 0), parent=g2)
    make_3d_text("C5_CTA1", "まずはお気軽にお問い合わせください", 0.35, m_white, loc=(0, 0.20, 0.165), align_x="CENTER", font_kind="heavy", extrude=0.042, bevel=0.006, parent=g2)
    make_3d_text("C5_CTA2", "お電話・Webからカンタンにご相談いただけます", 0.215, m_white, loc=(0, -0.34, 0.155), align_x="CENTER", font_kind="bold", extrude=0.024, bevel=0.004, parent=g2)
    animate_pop(g2, 38, dur=16, overshoot=1.09, tilt_deg=16.0)

    add_legal_plaque("※ご契約内容・ご使用量により、従来の電気料金と異なる場合があります。", start_frame=6)
    return 120, 62


def build_cut06() -> tuple[int, int]:
    """Cut 06 (5s / 150f): Official Horizontal SVG Logo in full 3DCG Paper-Clay
    + 3D pill + 3D Phone & 3D Search Bar plaques (all aligned to 980px width!)."""
    init_scene(150)
    m_cream = get_clay_mat("ClayCream", "#FFFDF8", rough=0.84, bump_str=0.06, emission_str=0.04)
    m_teal = get_clay_mat("ClayTeal", "#0098A2", rough=0.76, bump_str=0.07)
    m_green = get_clay_mat("ClayGreen", "#5B9F3A", rough=0.76, bump_str=0.07)
    m_ink = get_clay_mat("ClayInk", "#283238", rough=0.74, bump_str=0.05)
    m_muted = get_clay_mat("ClayMuted", "#525F68", rough=0.76, bump_str=0.04)
    m_white = get_clay_mat("ClayWhite", "#FFFFFF", rough=0.72, bump_str=0.04, emission_str=0.10)

    # Top green 3D pill (centered over right pane x=810..1790 -> cx=1300px, pill front = 0.085 -> text at 0.125!)
    cx_p, cy_p, wp, hp = rect_to_bl(960, 206, 680, 64)
    g_pill = make_group("C6_TopPill", (cx_p, cy_p, 0.07), rot_deg=(0, -2.0, 0))
    make_rounded_rect_curve("C6_PillBg", wp, hp, 0.31, depth=0.10, bevel=0.035, mat=m_green, loc=(0, 0, 0), parent=g_pill)
    make_3d_text("C6_PillT", "基本料金0円・ワンプライス・使った分だけ", 0.255, m_white, loc=(0, -0.01, 0.125), align_x="CENTER", font_kind="heavy", extrude=0.028, bevel=0.004, parent=g_pill)
    animate_pop(g_pill, 6, dur=14, overshoot=1.07, tilt_deg=12.0)

    # Main Official Horizontal 3DCG Paper-Clay Logo Plaque (x=810..1790, y=300..572) -> plaque front 0.115
    cx_l, cy_l, wl, hl = rect_to_bl(810, 300, 980, 272)
    g_logo = make_group("C6_LogoStage", (cx_l, cy_l, 0.07), rot_deg=(0, -2.2, 0))
    make_rounded_rect_curve("C6_LogoPlaque", wl, hl, 0.32, depth=0.13, bevel=0.05, mat=m_cream, loc=(0, 0, 0), parent=g_logo)
    logo_root, _ = import_official_logo_3d("C6_OfficialLogo3D", target_width_u=8.70, loc=(0, 0.0, 0.165),
                                           parent=g_logo, animate_wave_start=12)
    animate_pop(g_logo, 6, dur=16, overshoot=1.05, tilt_deg=12.0)

    # Gentle alive 3D clay breathing float on the logo from frame 50..150
    logo_root.rotation_euler = (0.0, 0.0, 0.0)
    logo_root.keyframe_insert("rotation_euler", frame=46)
    logo_root.rotation_euler = (math.radians(1.6), math.radians(-1.8), 0.0)
    logo_root.keyframe_insert("rotation_euler", frame=96)
    logo_root.rotation_euler = (math.radians(-0.8), math.radians(1.0), 0.0)
    logo_root.keyframe_insert("rotation_euler", frame=150)

    # Bottom CTA Row: 2 strictly equal 3D plaques (x=810..1288 & x=1312..1790, w=478px, h=164px) -> plaque front 0.097
    cx_ph, cy_ph, w_cta, h_cta = rect_to_bl(810, 608, 478, 164)
    g_ph = make_group("C6_PhoneCard", (cx_ph, cy_ph, 0.06), rot_deg=(0, -2.0, 0))
    make_rounded_rect_curve("C6_PhPlaque", w_cta, h_cta, 0.26, depth=0.11, bevel=0.042, mat=m_cream, loc=(0, 0, 0), parent=g_ph)
    make_3d_text("C6_PhLbl", "まずはお気軽にお電話ください", 0.215, m_muted, loc=(0, 0.36, 0.135), align_x="CENTER", font_kind="bold", extrude=0.022, bevel=0.004, parent=g_ph)
    make_3d_text("C6_PhNum", "0265-53-0130", 0.49, m_teal, loc=(0, -0.24, 0.155), align_x="CENTER", font_kind="heavy", extrude=0.058, bevel=0.008, space_char=1.03, parent=g_ph)
    animate_pop(g_ph, 28, dur=15, overshoot=1.07, tilt_deg=14.0)

    cx_sr, cy_sr, _, _ = rect_to_bl(1312, 608, 478, 164)
    g_sr = make_group("C6_SearchCard", (cx_sr, cy_sr, 0.06), rot_deg=(0, -2.2, 0))
    make_rounded_rect_curve("C6_SrPlaque", w_cta, h_cta, 0.26, depth=0.11, bevel=0.042, mat=m_cream, loc=(0, 0, 0), parent=g_sr)
    make_3d_text("C6_SrLbl", "Webで無料料金シミュレーション", 0.21, m_muted, loc=(0, 0.38, 0.135), align_x="CENTER", font_kind="bold", extrude=0.022, bevel=0.004, parent=g_sr)
    # 3D Search Pill Frame (inner front = 0.185, btn front = 0.21 -> texts cleanly proud!)
    make_rounded_rect_curve("C6_SrOuter", 4.18, 0.64, 0.31, depth=0.08, bevel=0.026, mat=m_teal, loc=(0, -0.22, 0.11), parent=g_sr)
    make_rounded_rect_curve("C6_SrInner", 4.08, 0.54, 0.26, depth=0.07, bevel=0.02, mat=m_white, loc=(0, -0.22, 0.135), parent=g_sr)
    make_3d_text("C6_SrQ", "飯田まちづくり電力", 0.24, m_ink, loc=(-0.54, -0.23, 0.215), align_x="CENTER", font_kind="bold", extrude=0.024, bevel=0.002, parent=g_sr)
    make_rounded_rect_curve("C6_SrBtn", 1.12, 0.46, 0.22, depth=0.08, bevel=0.022, mat=m_teal, loc=(1.42, -0.22, 0.155), parent=g_sr)
    make_3d_text("C6_SrBtnT", "検索", 0.22, m_white, loc=(1.42, -0.23, 0.245), align_x="CENTER", font_kind="bold", extrude=0.022, bevel=0.002, parent=g_sr)
    animate_pop(g_sr, 34, dur=15, overshoot=1.07, tilt_deg=14.0)

    return 150, 96


BUILDERS = {
    1: build_cut01,
    2: build_cut02,
    3: build_cut03,
    4: build_cut04,
    5: build_cut05,
    6: build_cut06,
}


def run_cut(cut_num: int) -> None:
    total_f, settle_f = BUILDERS[cut_num]()
    sc = bpy.context.scene
    blend_path = BLEND_OUT / f"clay_cut{cut_num:02d}_3dcg.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    if MODE == "preview":
        sc.frame_set(settle_f)
        out_png = PREV_OUT / f"clay_cut{cut_num:02d}_3dcg_preview.png"
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[PREVIEW DONE] Cut {cut_num:02d} (f={settle_f}) -> {out_png.name}", flush=True)
    elif MODE == "anim":
        out_dir = SEQ_OUT / f"cut{cut_num:02d}"
        out_dir.mkdir(parents=True, exist_ok=True)
        # Render animated frames; after settle_f (except Cut 06 which gently breathes through frame 150),
        # clone the settled PNG to save massive render time while maintaining exact 30fps sequence!
        render_end = total_f if cut_num == 6 else min(total_f, settle_f)
        for f in range(1, render_end + 1):
            sc.frame_set(f)
            fp = out_dir / f"f_{f:04d}.png"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
        # Hardlink/copy settled frame for remaining hold frames
        if render_end < total_f:
            import shutil
            last_fp = out_dir / f"f_{render_end:04d}.png"
            for f in range(render_end + 1, total_f + 1):
                shutil.copy2(last_fp, out_dir / f"f_{f:04d}.png")
        print(f"[ANIM DONE] Cut {cut_num:02d}: rendered 1..{render_end}, held to {total_f}", flush=True)


def main() -> None:
    cuts = list(range(1, 7)) if TARGET_CUT == "all" else [int(TARGET_CUT)]
    for c in cuts:
        run_cut(c)


if __name__ == "__main__":
    main()

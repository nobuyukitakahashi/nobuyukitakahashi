# -*- coding: utf-8 -*-
"""Blender 5.3 Headless 3DCG Builder (v3 Clay Spec - Storyboard Exact Match):
  Implements 100% of the handwritten storyboard (`2026-12-23_指示書.pdf`) for Paper-Clay 3DCG CM:
    - MATTE NON-REFLECTIVE CLAY TEXTURE ("粘土テイスト 無反射で") across ALL logos & texts:
        Roughness=0.92, Specular=0.0, Coat=0.0, ZERO glint sweeps, ZERO specular glare,
        tactile hand-sculpted micro-bump + soft dual-tone matte side depth for crisp 3D volume.
    - SWAPPED CUT ORDER ("CUT02 と CUT03 の順番を入替え"):
        Scene 01 (Raw Cut 01, 5s/150f): A03 Top-Left + A04 (シンプル1/基本料金0円) Top-Right drop
        Scene 02 (Raw Cut 03, 6s/180f): A05 (シンプル2/使った分だけ) Top-Left + (お支払い) Top-Right drop + A03 Bottom-Left
        Scene 03 (Raw Cut 02, 5s/150f): A06 (シンプル3/ワンプライス料金設定！) Right drop + A03 Bottom-Right
        Scene 04 (Raw Cut 04, 5s/150f): A03 Top-Left + A01 Upper-Center drop + A02 Wide-Center drop (exact storyboard balance)
        Scene 05 (Raw Cut 05, 4s/120f): New A03-style 3D text ('検針票を/おてもとに/ご相談下さい') Right drop + A03 Bottom-Right
        Scene 06 (Raw Cut 06, 5s/150f): A03 Top-Left + A01 Top-Right drop + A02 2-line Mid-Right drop + A10 Matte Clay Main Logo Bottom-Right
"""
from __future__ import annotations

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from mathutils import Vector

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

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
V3_DIR = WORK / "v3_clay_spec"
SVG_DIR = WORK / "assets_svg"
SVG_SPLIT_DIR = V3_DIR / "svg_parts"
OFFICIAL_SVG = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1\assets\logo\飯田まちづくり電力_logo.svg")

B3D = V3_DIR / "blender_v3"
PREV_OUT = B3D / "previews"
SEQ_OUT = B3D / "seq"
BLEND_OUT = B3D / "blend"
for d in (B3D, PREV_OUT, SEQ_OUT, BLEND_OUT):
    d.mkdir(parents=True, exist_ok=True)

W_U = 19.2
H_U = 10.8
LENS_MM = 50.0
SENSOR_MM = 36.0
CAM_Z = W_U * (LENS_MM / SENSOR_MM)  # 26.667u

_MATS: dict[str, bpy.types.Material] = {}


def srgb_to_linear(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0

    def c(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def darken_hex(hex_str: str, factor: float = 0.68) -> str:
    h = hex_str.lstrip("#")
    r = max(0, min(255, int(int(h[0:2], 16) * factor)))
    g = max(0, min(255, int(int(h[2:4], 16) * factor)))
    b = max(0, min(255, int(int(h[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def get_matte_clay_mat(
    name: str,
    hex_col: str,
    rough: float = 0.94,
    bump_str: float = 0.11,
) -> bpy.types.Material:
    """100% NON-REFLECTIVE, hand-sculpted paper-clay material ('粘土テイスト 無反射で').
    Zero specular highlight, zero coat, zero glint sweep -> pure soft tactile matte clay."""
    if name in _MATS:
        return _MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = srgb_to_linear(hex_col)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0  # STRICT ZERO specular reflection!
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0         # STRICT ZERO clearcoat!
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.02
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    # Subtle hand-sculpted matte paper-clay micro-texture (two-scale noise)
    if bump_str > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_coarse = nt.nodes.new("ShaderNodeTexNoise")
        n_coarse.inputs["Scale"].default_value = 18.0
        n_coarse.inputs["Detail"].default_value = 5.0
        n_coarse.inputs["Roughness"].default_value = 0.65

        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.inputs["Scale"].default_value = 72.0
        n_fine.inputs["Detail"].default_value = 4.0
        n_fine.inputs["Roughness"].default_value = 0.70

        mix_n = nt.nodes.new("ShaderNodeMath")
        mix_n.operation = "MULTIPLY_ADD"
        mix_n.inputs[1].default_value = 0.65

        mul_f = nt.nodes.new("ShaderNodeMath")
        mul_f.operation = "MULTIPLY"
        mul_f.inputs[1].default_value = 0.35

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.016

        nt.links.new(tc.outputs["Object"], n_coarse.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])
        nt.links.new(n_fine.outputs["Fac"], mul_f.inputs[0])
        nt.links.new(n_coarse.outputs["Fac"], mix_n.inputs[0])
        nt.links.new(mul_f.outputs["Value"], mix_n.inputs[2])
        nt.links.new(mix_n.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MATS[name] = mat
    return mat


def init_scene(total_frames: int) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32
    if hasattr(sc.eevee, "use_shadows"):
        sc.eevee.use_shadows = True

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

    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    # Soft diffused daylight world matching warm paper-clay photography (ZERO harsh glare!)
    world = bpy.data.worlds.new("MatteClayWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 0.99, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.74

    cam_d = bpy.data.cameras.new("MainCam")
    cam_d.type = "PERSP"
    cam_d.lens = LENS_MM
    cam_d.sensor_width = SENSOR_MM
    cam_d.clip_start = 0.1
    cam_d.clip_end = 200.0
    cam = bpy.data.objects.new("MainCam", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (W_U * 0.5, H_U * 0.5, CAM_Z)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    sc.camera = cam

    def add_soft_area(name: str, loc, rot_deg, energy: float, size: float, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    # Wide softbox key light from upper-left: gentle sculpting shadows without any hot spot!
    add_soft_area("SoftClayKey", (3.5, 13.5, 18.0), (26, -24, 0), 1850.0, 14.0, (1.0, 0.985, 0.96))
    # Gentle fill from lower-right so dark clay tones stay warm & legible
    add_soft_area("SoftClayFill", (17.5, 3.0, 16.0), (-18, 22, 0), 750.0, 16.0, (0.98, 0.99, 1.0))

    return sc


# ==============================================================================
# SPIKE-PROOF 3D MATTE PAPER-CLAY CONVERSION & EXACT WORLD PLACEMENT
# ==============================================================================

def convert_curve_to_matte_3d_clay(
    curve_obj: bpy.types.Object,
    extrude_world: float,
    bevel_world: float,
    front_mat: bpy.types.Material,
    side_mat: bpy.types.Material,
) -> bpy.types.Object:
    curve_obj.data.dimensions = "2D"
    curve_obj.data.fill_mode = "BOTH"
    curve_obj.data.resolution_u = 16
    curve_obj.data.extrude = 0.0
    curve_obj.data.bevel_depth = 0.0

    bpy.ops.object.select_all(action="DESELECT")
    curve_obj.select_set(True)
    bpy.context.view_layer.objects.active = curve_obj
    bpy.ops.object.convert(target="MESH")
    m_obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0022)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    m_obj.data.materials.clear()
    m_obj.data.materials.append(front_mat)
    m_obj.data.materials.append(side_mat)

    sol = m_obj.modifiers.new("ThickClay", "SOLIDIFY")
    sol.thickness = extrude_world
    sol.offset = 0.0
    sol.use_even_offset = True
    sol.material_offset_rim = 1
    bpy.ops.object.modifier_apply(modifier=sol.name)

    if bevel_world > 0.001:
        bev = m_obj.modifiers.new("RoundClayBevel", "BEVEL")
        bev.width = bevel_world
        bev.segments = 4
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(30.0)
        bev.use_clamp_overlap = True
        bpy.ops.object.modifier_apply(modifier=bev.name)

    for poly in m_obj.data.polygons:
        poly.use_smooth = True

    return m_obj


def import_svg_as_matte_clay(
    svg_path: Path,
    target_cx: float,
    target_cy: float,
    target_width_u: float,
    z_base: float = 0.45,
    extrude_u: float = 0.46,
    bevel_u: float = 0.036,
    override_hex: str | None = None,
    side_darken: float = 0.68,
    bump_str: float = 0.11,
    tag: str = "clay",
) -> tuple[list[bpy.types.Object], tuple[float, float, float, float]]:
    sc = bpy.context.scene
    tree = ET.parse(str(svg_path))
    root = tree.getroot()
    id_to_hex: dict[str, str] = {}
    default_hex = override_hex or "#37b0b0"
    for el in root.iter():
        if el.tag.endswith("path"):
            pid = el.attrib.get("id", "")
            fill = el.attrib.get("fill", "")
            if fill.startswith("#"):
                id_to_hex[pid] = fill
                default_hex = fill

    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(svg_path))
    imported = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]
    if not imported:
        raise RuntimeError(f"No curves imported from {svg_path}")
    for o in imported:
        if o.name not in sc.collection.objects:
            sc.collection.objects.link(o)

    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in imported:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            xs.append(w.x)
            ys.append(w.y)
    rmin_x, rmax_x = min(xs), max(xs)
    rmin_y, rmax_y = min(ys), max(ys)
    raw_w = max(1e-6, rmax_x - rmin_x)
    raw_cx = (rmin_x + rmax_x) * 0.5
    raw_cy = (rmin_y + rmax_y) * 0.5
    scale_f = target_width_u / raw_w

    final_objs: list[bpy.types.Object] = []
    for idx, o in enumerate(imported):
        hx = override_hex or default_hex
        if not override_hex:
            for pid, c_hex in id_to_hex.items():
                if pid and (o.name == pid or o.name.startswith(pid + ".")):
                    hx = c_hex
                    break

        o.location = (
            target_cx + (o.location.x - raw_cx) * scale_f,
            target_cy + (o.location.y - raw_cy) * scale_f,
            z_base,
        )
        o.scale = (o.scale.x * scale_f, o.scale.y * scale_f, 1.0)
        bpy.context.view_layer.update()

        f_mat = get_matte_clay_mat(f"{tag}_f_{hx.lstrip('#')}", hx, rough=0.94, bump_str=bump_str)
        s_mat = get_matte_clay_mat(f"{tag}_s_{hx.lstrip('#')}", darken_hex(hx, side_darken), rough=0.96, bump_str=bump_str * 1.15)
        m_obj = convert_curve_to_matte_3d_clay(o, extrude_u, bevel_u, f_mat, s_mat)
        m_obj.name = f"{tag}_{idx:02d}"
        final_objs.append(m_obj)

    bpy.context.view_layer.update()
    all_pts = [o.matrix_world @ Vector(v) for o in final_objs for v in o.bound_box]
    cur_min_x = min(p.x for p in all_pts)
    cur_max_x = max(p.x for p in all_pts)
    cur_min_y = min(p.y for p in all_pts)
    cur_max_y = max(p.y for p in all_pts)
    dx = target_cx - (cur_min_x + cur_max_x) * 0.5
    dy = target_cy - (cur_min_y + cur_max_y) * 0.5
    for m_obj in final_objs:
        m_obj.location.x += dx
        m_obj.location.y += dy
    bpy.context.view_layer.update()

    for m_obj in final_objs:
        wpts = [m_obj.matrix_world @ Vector(v) for v in m_obj.bound_box]
        pcx = (min(p.x for p in wpts) + max(p.x for p in wpts)) * 0.5
        pcy = min(p.y for p in wpts)
        pcz = (min(p.z for p in wpts) + max(p.z for p in wpts)) * 0.5
        lp = m_obj.matrix_world.inverted() @ Vector((pcx, pcy, pcz))
        for v in m_obj.data.vertices:
            v.co -= lp
        m_obj.data.update()
        m_obj.location = (pcx, pcy, pcz)

    final_objs.sort(key=lambda o: o.location.x)
    bpy.context.view_layer.update()
    fpts = [o.matrix_world @ Vector(v) for o in final_objs for v in o.bound_box]
    wbbox = (
        min(p.x for p in fpts),
        min(p.y for p in fpts),
        max(p.x for p in fpts),
        max(p.y for p in fpts),
    )
    print(f"  [{tag}] {len(final_objs)} objs | X=[{wbbox[0]:.2f}, {wbbox[2]:.2f}] Y=[{wbbox[1]:.2f}, {wbbox[3]:.2f}]", flush=True)
    return final_objs, wbbox


def create_matte_clay_jp_text(
    text: str,
    target_cx: float,
    target_cy: float,
    font_size: float,
    hex_col: str = "#37b0b0",
    z_base: float = 0.50,
    extrude_u: float = 0.46,
    bevel_u: float = 0.038,
    tag: str = "jptxt",
) -> tuple[bpy.types.Object, tuple[float, float, float, float]]:
    """Create A03 ('シンプルプラン') matching 3D matte paper-clay Japanese text."""
    sc = bpy.context.scene
    font = bpy.data.fonts.load(r"C:\Windows\Fonts\DFPOP1-W9.ttf")
    td = bpy.data.curves.new(f"{tag}_txt", type="FONT")
    td.body = text
    td.font = font
    td.size = font_size
    td.align_x = "CENTER"
    td.align_y = "CENTER"
    td.space_character = 1.04
    tobj = bpy.data.objects.new(f"{tag}_obj", td)
    sc.collection.objects.link(tobj)
    tobj.location = (target_cx, target_cy, z_base)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    tobj.select_set(True)
    bpy.context.view_layer.objects.active = tobj
    bpy.ops.object.convert(target="CURVE")
    cobj = bpy.context.active_object

    f_mat = get_matte_clay_mat(f"{tag}_f_{hex_col.lstrip('#')}", hex_col, rough=0.94, bump_str=0.11)
    s_mat = get_matte_clay_mat(f"{tag}_s_{hex_col.lstrip('#')}", darken_hex(hex_col, 0.68), rough=0.96, bump_str=0.13)
    m_obj = convert_curve_to_matte_3d_clay(cobj, extrude_u, bevel_u, f_mat, s_mat)

    bpy.context.view_layer.update()
    wpts = [m_obj.matrix_world @ Vector(v) for v in m_obj.bound_box]
    pcx = (min(p.x for p in wpts) + max(p.x for p in wpts)) * 0.5
    pcy = min(p.y for p in wpts)
    pcz = (min(p.z for p in wpts) + max(p.z for p in wpts)) * 0.5
    lp = m_obj.matrix_world.inverted() @ Vector((pcx, pcy, pcz))
    for v in m_obj.data.vertices:
        v.co -= lp
    m_obj.data.update()
    m_obj.location = (pcx, pcy, pcz)
    bpy.context.view_layer.update()
    fpts = [m_obj.matrix_world @ Vector(v) for v in m_obj.bound_box]
    bb = (min(p.x for p in fpts), min(p.y for p in fpts), max(p.x for p in fpts), max(p.y for p in fpts))
    print(f"  [{tag}] X=[{bb[0]:.2f}, {bb[2]:.2f}] Y=[{bb[1]:.2f}, {bb[3]:.2f}]", flush=True)
    return m_obj, bb


def group_into_parent(
    sc: bpy.types.Scene,
    objs: list[bpy.types.Object],
    name: str,
    z_base: float = 0.50,
) -> tuple[bpy.types.Object, tuple[float, float, float, float]]:
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(v) for o in objs for v in o.bound_box]
    bb = (
        min(p.x for p in pts),
        min(p.y for p in pts),
        max(p.x for p in pts),
        max(p.y for p in pts),
    )
    parent = bpy.data.objects.new(name, None)
    sc.collection.objects.link(parent)
    parent.location = ((bb[0] + bb[2]) * 0.5, bb[1], z_base)
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return parent, bb


# ==============================================================================
# TACTILE PAPER-CLAY ANIMATION PRIMITIVES (Soft Drop, Gentle Pop, Matte Wire)
# ==============================================================================

def animate_clay_drop(
    obj: bpy.types.Object,
    f_start: int,
    drop_h: float = 7.2,
    drop_frames: int = 12,
    spin_y_deg: float = 0.0,
    final_rot_deg: tuple[float, float, float] = (5.0, -7.0, 0.0),
    squash_amt: float = 0.22,
    z_arc: float = 1.6,
):
    """Tactile paper-clay drop from above ('おちてくる') with soft clay squash & bounce."""
    base_loc = obj.location.copy()
    base_scl = obj.scale.copy()
    frx, fry, frz = final_rot_deg

    for target in [obj] + list(obj.children_recursive):
        target.hide_viewport = True
        target.hide_render = True
        target.keyframe_insert("hide_viewport", frame=1)
        target.keyframe_insert("hide_render", frame=1)
        target.keyframe_insert("hide_viewport", frame=max(1, f_start - 1))
        target.keyframe_insert("hide_render", frame=max(1, f_start - 1))
        target.hide_viewport = False
        target.hide_render = False
        target.keyframe_insert("hide_viewport", frame=f_start)
        target.keyframe_insert("hide_render", frame=f_start)

    def kf(fr: int, dy: float, dz: float, sx: float, sy: float, sz: float, rx: float, ry: float, rz: float):
        obj.location = (base_loc.x, base_loc.y + dy, base_loc.z + dz)
        obj.scale = (base_scl.x * sx, base_scl.y * sy, base_scl.z * sz)
        obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        obj.keyframe_insert("location", frame=fr)
        obj.keyframe_insert("scale", frame=fr)
        obj.keyframe_insert("rotation_euler", frame=fr)

    f_hit = f_start + drop_frames
    kf(f_start, drop_h, z_arc, 0.90, 1.12, 1.0, frx - 18.0, fry + spin_y_deg, frz + 4.0)
    f_mid = f_start + int(drop_frames * 0.55)
    kf(f_mid, drop_h * 0.38, z_arc * 0.45, 0.92, 1.15, 1.0, frx - 8.0, fry + spin_y_deg * 0.35, frz + 2.0)
    # Soft clay landing squash
    kf(f_hit, 0.0, 0.0, 1.0 + squash_amt, 1.0 - squash_amt, 1.0 + squash_amt * 0.35, frx + 8.0, fry - 3.0, frz - 2.0)
    # Gentle bounce up
    kf(f_hit + 4, 0.48, 0.30, 1.0 - squash_amt * 0.35, 1.0 + squash_amt * 0.42, 0.98, frx - 5.0, fry + 2.5, frz + 1.5)
    # Secondary settle squash
    kf(f_hit + 8, 0.0, 0.0, 1.0 + squash_amt * 0.22, 1.0 - squash_amt * 0.20, 1.0 + squash_amt * 0.10, frx + 2.5, fry - 1.0, frz - 0.8)
    # Clean settled clay pose
    kf(f_hit + 13, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)
    # Subtle alive breathing
    kf(f_hit + 58, 0.05, 0.08, 1.012, 1.012, 1.0, frx - 1.5, fry + 2.2, frz + 0.4)
    kf(f_hit + 108, 0.0, 0.0, 1.0, 1.0, 1.0, frx + 1.0, fry - 1.5, frz - 0.3)


def animate_gentle_badge_pop(
    obj: bpy.types.Object,
    f_start: int = 2,
    dur: int = 12,
    final_rot_deg: tuple[float, float, float] = (4.0, -5.0, 0.0),
):
    """Clean, gentle clay pop-in for corner A03 ('シンプルプラン') logo badge."""
    base_loc = obj.location.copy()
    base_scl = obj.scale.copy()
    frx, fry, frz = final_rot_deg

    for target in [obj] + list(obj.children_recursive):
        target.hide_viewport = True
        target.hide_render = True
        target.keyframe_insert("hide_viewport", frame=1)
        target.keyframe_insert("hide_render", frame=1)
        target.keyframe_insert("hide_viewport", frame=max(1, f_start - 1))
        target.keyframe_insert("hide_render", frame=max(1, f_start - 1))
        target.hide_viewport = False
        target.hide_render = False
        target.keyframe_insert("hide_viewport", frame=f_start)
        target.keyframe_insert("hide_render", frame=f_start)

    def kf(fr: int, dy: float, sx: float, sy: float, sz: float, rx: float, ry: float, rz: float):
        obj.location = (base_loc.x, base_loc.y + dy, base_loc.z)
        obj.scale = (base_scl.x * sx, base_scl.y * sy, base_scl.z * sz)
        obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        obj.keyframe_insert("location", frame=fr)
        obj.keyframe_insert("scale", frame=fr)
        obj.keyframe_insert("rotation_euler", frame=fr)

    kf(f_start, 0.25, 0.05, 0.05, 0.05, frx - 10.0, fry + 12.0, frz)
    kf(f_start + int(dur * 0.65), -0.04, 1.08, 1.08, 1.08, frx + 3.0, fry - 3.0, frz)
    kf(f_start + dur, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)


def animate_energetic_pop(
    obj: bpy.types.Object,
    f_start: int,
    pop_frames: int = 9,
    overshoot: float = 1.20,
    final_rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    z_pop: float = 0.40,
):
    base_loc = obj.location.copy()
    base_scl = obj.scale.copy()
    frx, fry, frz = final_rot_deg

    obj.hide_viewport = True
    obj.hide_render = True
    obj.keyframe_insert("hide_viewport", frame=1)
    obj.keyframe_insert("hide_render", frame=1)
    obj.keyframe_insert("hide_viewport", frame=max(1, f_start - 1))
    obj.keyframe_insert("hide_render", frame=max(1, f_start - 1))
    obj.hide_viewport = False
    obj.hide_render = False
    obj.keyframe_insert("hide_viewport", frame=f_start)
    obj.keyframe_insert("hide_render", frame=f_start)

    def kf(fr: int, dy: float, dz: float, sx: float, sy: float, sz: float, rx: float, ry: float, rz: float):
        obj.location = (base_loc.x, base_loc.y + dy, base_loc.z + dz)
        obj.scale = (base_scl.x * sx, base_scl.y * sy, base_scl.z * sz)
        obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        obj.keyframe_insert("location", frame=fr)
        obj.keyframe_insert("scale", frame=fr)
        obj.keyframe_insert("rotation_euler", frame=fr)

    kf(f_start, -0.20, -0.35, 0.02, 0.02, 0.02, frx - 16.0, fry + 20.0, frz)
    kf(f_start + int(pop_frames * 0.55), 0.14, z_pop, overshoot * 0.96, overshoot * 1.06, overshoot, frx + 5.0, fry - 6.0, frz)
    kf(f_start + pop_frames, -0.03, 0.0, 1.05, 0.95, 1.02, frx - 2.0, fry + 2.0, frz)
    kf(f_start + pop_frames + 5, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)


def animate_smooth_block_enter(
    parent_obj: bpy.types.Object,
    f_start: int,
    dur_frames: int = 16,
    dx_in: float = -1.2,
    dy_in: float = 0.0,
    dz_in: float = -1.4,
    final_rot_deg: tuple[float, float, float] = (4.0, -6.0, 0.0),
):
    base_loc = parent_obj.location.copy()
    frx, fry, frz = final_rot_deg

    for ch in parent_obj.children_recursive:
        ch.hide_viewport = True
        ch.hide_render = True
        ch.keyframe_insert("hide_viewport", frame=1)
        ch.keyframe_insert("hide_render", frame=1)
        ch.keyframe_insert("hide_viewport", frame=max(1, f_start - 1))
        ch.keyframe_insert("hide_render", frame=max(1, f_start - 1))
        ch.hide_viewport = False
        ch.hide_render = False
        ch.keyframe_insert("hide_viewport", frame=f_start)
        ch.keyframe_insert("hide_render", frame=f_start)

    def kf(fr: int, dx: float, dy: float, dz: float, sx: float, sy: float, sz: float, rx: float, ry: float, rz: float):
        parent_obj.location = (base_loc.x + dx, base_loc.y + dy, base_loc.z + dz)
        parent_obj.scale = (sx, sy, sz)
        parent_obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        parent_obj.keyframe_insert("location", frame=fr)
        parent_obj.keyframe_insert("scale", frame=fr)
        parent_obj.keyframe_insert("rotation_euler", frame=fr)

    kf(f_start, dx_in, dy_in, dz_in, 0.76, 0.76, 0.76, frx + 6.0, fry + 12.0, frz)
    kf(f_start + int(dur_frames * 0.62), dx_in * 0.08, dy_in * 0.08, 0.18, 1.03, 1.03, 1.03, frx - 1.2, fry - 1.8, frz)
    kf(f_start + dur_frames, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)


def add_corner_a03(
    sc: bpy.types.Scene,
    cx: float,
    cy: float,
    width_u: float = 5.3,
    f_start: int = 2,
    tag: str = "a03_badge",
):
    objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple_plan.svg",
        target_cx=cx,
        target_cy=cy,
        target_width_u=width_u,
        z_base=0.45,
        extrude_u=0.30,
        bevel_u=0.026,
        tag=tag,
    )
    parent, bb = group_into_parent(sc, objs, f"{tag}_Parent", z_base=0.45)
    rot_y = 5.0 if cx < 9.6 else -5.0
    animate_gentle_badge_pop(parent, f_start=f_start, dur=12, final_rot_deg=(4.0, rot_y, 0.0))
    return parent, bb


def build_matte_clay_official_logo(
    target_cx: float,
    target_cy: float,
    logo_width_u: float,
    z_base: float = 0.48,
    start_frame: int = 12,
    tilt_deg: tuple[float, float, float] = (4.0, -6.0, 0.0),
):
    """Matte Non-Reflective Paper-Clay 3DCG Official Logo (A10) with growing clay wire & icons."""
    sc = bpy.context.scene
    tree = ET.parse(str(OFFICIAL_SVG))
    root = tree.getroot()
    vb = [float(x) for x in root.attrib["viewBox"].split()]
    vb_w, vb_h = vb[2], vb[3]
    scale_f = logo_width_u / vb_w
    ox = target_cx - logo_width_u * 0.5
    oy = target_cy + (vb_h * scale_f) * 0.5

    def svg_to_world(sx: float, sy: float, z: float = z_base) -> Vector:
        return Vector((ox + sx * scale_f, oy - sy * scale_f, z))

    d_str = ""
    for el in root.iter():
        if el.attrib.get("id") == "path3703-7":
            d_str = el.attrib["d"]
            break
    tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", d_str)
    idx, cx, cy, prev_c2, cmd = 0, 0.0, 0.0, (0.0, 0.0), ""
    segments = []
    while idx < len(tokens):
        if tokens[idx].isalpha():
            cmd = tokens[idx]
            idx += 1
        if cmd == "M":
            cx, cy = float(tokens[idx]), float(tokens[idx + 1])
            idx += 2
            prev_c2 = (cx, cy)
            cmd = "L"
        elif cmd == "v":
            dy = float(tokens[idx])
            idx += 1
            nx, ny = cx, cy + dy
            segments.append(((cx, cy), (cx, cy + dy / 3.0), (cx, ny - dy / 3.0), (nx, ny)))
            cx, cy = nx, ny
            prev_c2 = (cx, cy)
        elif cmd == "h":
            dx = float(tokens[idx])
            idx += 1
            nx, ny = cx + dx, cy
            segments.append(((cx, cy), (cx + dx / 3.0, cy), (nx - dx / 3.0, cy), (nx, ny)))
            cx, cy = nx, ny
            prev_c2 = (cx, cy)
        elif cmd == "c":
            dx1, dy1, dx2, dy2, dx, dy = [float(tokens[idx + k]) for k in range(6)]
            idx += 6
            c1, c2, p1 = (cx + dx1, cy + dy1), (cx + dx2, cy + dy2), (cx + dx, cy + dy)
            segments.append(((cx, cy), c1, c2, p1))
            prev_c2 = c2
            cx, cy = p1
        elif cmd == "C":
            x1, y1, x2, y2, x3, y3 = [float(tokens[idx + k]) for k in range(6)]
            idx += 6
            segments.append(((cx, cy), (x1, y1), (x2, y2), (x3, y3)))
            prev_c2 = (x2, y2)
            cx, cy = x3, y3
        elif cmd == "s":
            dx2, dy2, dx, dy = [float(tokens[idx + k]) for k in range(4)]
            idx += 4
            c1 = (2 * cx - prev_c2[0], 2 * cy - prev_c2[1])
            c2, p1 = (cx + dx2, cy + dy2), (cx + dx, cy + dy)
            segments.append(((cx, cy), c1, c2, p1))
            prev_c2 = c2
            cx, cy = p1
        elif cmd == "S":
            x2, y2, x3, y3 = [float(tokens[idx + k]) for k in range(4)]
            idx += 4
            c1 = (2 * cx - prev_c2[0], 2 * cy - prev_c2[1])
            segments.append(((cx, cy), c1, (x2, y2), (x3, y3)))
            prev_c2 = (x2, y2)
            cx, cy = x3, y3

    cdata = bpy.data.curves.new("MatteClayWireCurve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.resolution_u = 36
    cdata.bevel_depth = 3.70 * scale_f
    cdata.bevel_resolution = 8
    cdata.use_fill_caps = True
    cdata.bevel_mode = "ROUND"

    spline = cdata.splines.new("BEZIER")
    spline.bezier_points.add(len(segments))
    for k, (p0, c1, c2, p1) in enumerate(segments):
        bp0, bp1 = spline.bezier_points[k], spline.bezier_points[k + 1]
        if k == 0:
            bp0.co = svg_to_world(*p0, z=z_base + 0.08)
            bp0.handle_left = bp0.co.copy()
        bp0.handle_right = svg_to_world(*c1, z=z_base + 0.08)
        bp1.co = svg_to_world(*p1, z=z_base + 0.08)
        bp1.handle_left = svg_to_world(*c2, z=z_base + 0.08)
        if k == len(segments) - 1:
            bp1.handle_right = bp1.co.copy()
        bp0.handle_left_type = bp0.handle_right_type = "FREE"
        bp1.handle_left_type = bp1.handle_right_type = "FREE"

    f_w0 = start_frame
    f_w1 = start_frame + 22

    wire_obj = bpy.data.objects.new("Logo_Wire_Clay", cdata)
    sc.collection.objects.link(wire_obj)
    wire_obj.data.materials.append(get_matte_clay_mat("logo_wire_clay_teal", "#00b3bd", rough=0.93, bump_str=0.10))

    cdata.bevel_factor_mapping_start = "SPLINE"
    cdata.bevel_factor_mapping_end = "SPLINE"
    cdata.bevel_factor_start = 0.0
    for fr, val in [(1, 0.0), (f_w0, 0.0), (f_w0 + 6, 0.30), (f_w0 + 14, 0.72), (f_w1, 1.0)]:
        cdata.bevel_factor_end = val
        cdata.keyframe_insert("bevel_factor_end", frame=fr)

    # Calibrated parts SVG
    clean_parts_svg = B3D / "_official_logo_parts_locked_v3.svg"
    sym_d: dict[str, str] = {}
    for el in root.iter():
        if el.tag.endswith("symbol"):
            sid = el.attrib.get("id", "")
            for ch in el:
                if ch.tag.endswith("path"):
                    sym_d[sid] = ch.attrib["d"]

    svg_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 805.4 173.41" width="805.4" height="173.41">',
        '  <path id="CALIB_FRAME" fill="#000000" d="M0,0 L805.4,0 L805.4,173.41 L0,173.41 Z" />',
    ]
    cls_hex = {"cls-2": "#85c561", "cls-3": "#eebd07"}
    part_colors: dict[str, str] = {}
    for el in root:
        tag_n = el.tag.split("}")[-1]
        eid = el.attrib.get("id", "")
        if tag_n == "path" and eid != "path3703-7":
            hx = cls_hex.get(el.attrib.get("class", ""), "#85c561")
            part_colors[eid] = hx
            svg_lines.append(f'  <path id="{eid}" fill="{hx}" d="{el.attrib["d"]}" />')
        elif tag_n == "use":
            href = el.attrib.get("{http://www.w3.org/1999/xlink}href", "").lstrip("#")
            tr = el.attrib.get("transform", "")
            if href in sym_d:
                part_colors[eid] = "#85c561"
                svg_lines.append(f'  <g transform="{tr}"><path id="{eid}" fill="#85c561" d="{sym_d[href]}" /></g>')
    svg_lines.append("</svg>")
    clean_parts_svg.write_text("\n".join(svg_lines) + "\n", encoding="utf-8")

    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(clean_parts_svg))
    imported = [o for o in bpy.data.objects if o not in before and o.type == "CURVE"]
    for o in imported:
        if o.name not in sc.collection.objects:
            sc.collection.objects.link(o)

    cal = next((o for o in imported if "CALIB_FRAME" in o.name), None)
    bpy.context.view_layer.update()
    cpts = [cal.matrix_world @ Vector(v) for v in cal.bound_box]
    cal_min_x = min(p.x for p in cpts)
    cal_max_x = max(p.x for p in cpts)
    cal_max_y = max(p.y for p in cpts)
    k_scale = logo_width_u / max(1e-6, cal_max_x - cal_min_x)

    imported.remove(cal)
    bpy.data.objects.remove(cal, do_unlink=True)

    for o in imported:
        o.location = (
            ox + (o.location.x - cal_min_x) * k_scale,
            oy + (o.location.y - cal_max_y) * k_scale,
            z_base,
        )
        o.scale = (o.scale.x * k_scale, o.scale.y * k_scale, 1.0)
    bpy.context.view_layer.update()

    groups: dict[str, list[bpy.types.Object]] = {
        "battery": [], "sparks": [], "carrot": [], "turnip": [], "brand_text": [],
    }
    spark_ids = {"path3713-6", "path3715-8", "path3717-0"}
    bat_ids = {"path3705-4", "path3707-7", "path3709-0", "path3711-8"}
    car_ids = {"path3719-8", "path3721-9", "path3723-8"}
    tur_ids = {"path3725-5", "path3727-1", "path3729-9"}
    den_ids = {"path3861-0", "path3863-7", "path3867-9", "path3869-9", "path3871-5", "path3873-5", "path3865-6"}
    corp_ids = {"use3881-2", "use3883-6", "use3887-0", "use3889-5"}

    for o in imported:
        base_id = o.name.split(".")[0]
        hx = part_colors.get(base_id, "#85c561")
        is_corp = base_id in corp_ids
        is_den = base_id in den_ids

        ext_u = 0.14 if is_corp else (0.34 if is_den else 0.28)
        bev_u = 0.012 if is_corp else 0.024

        # STRICT MATTE NON-REFLECTIVE CLAY on ALL logo pieces!
        f_mat = get_matte_clay_mat(f"lg_clay_f_{hx.lstrip('#')}", hx, rough=0.94, bump_str=0.09)
        s_mat = get_matte_clay_mat(f"lg_clay_s_{hx.lstrip('#')}", darken_hex(hx, 0.68), rough=0.96, bump_str=0.11)
        m_obj = convert_curve_to_matte_3d_clay(o, ext_u, bev_u, f_mat, s_mat)

        bpy.context.view_layer.update()
        wpts = [m_obj.matrix_world @ Vector(v) for v in m_obj.bound_box]
        pcx = (min(p.x for p in wpts) + max(p.x for p in wpts)) * 0.5
        pcy = min(p.y for p in wpts)
        pcz = (min(p.z for p in wpts) + max(p.z for p in wpts)) * 0.5
        lp = m_obj.matrix_world.inverted() @ Vector((pcx, pcy, pcz))
        for v in m_obj.data.vertices:
            v.co -= lp
        m_obj.data.update()
        m_obj.location = (pcx, pcy, pcz)

        if base_id in bat_ids:
            groups["battery"].append(m_obj)
        elif base_id in spark_ids:
            groups["sparks"].append(m_obj)
        elif base_id in car_ids:
            groups["carrot"].append(m_obj)
        elif base_id in tur_ids:
            groups["turnip"].append(m_obj)
        else:
            groups["brand_text"].append(m_obj)

    for o in groups["battery"]:
        animate_energetic_pop(o, f_w0 + 5, pop_frames=8)
    for k, o in enumerate(sorted(groups["sparks"], key=lambda x: x.location.x)):
        animate_energetic_pop(o, f_w0 + 9 + k, pop_frames=7)
    for o in groups["carrot"]:
        animate_energetic_pop(o, f_w0 + 11, pop_frames=8)
    for o in groups["turnip"]:
        animate_energetic_pop(o, f_w0 + 15, pop_frames=8)

    bt_pts = [o.matrix_world @ Vector(v) for o in groups["brand_text"] for v in o.bound_box]
    bt_cx = (min(p.x for p in bt_pts) + max(p.x for p in bt_pts)) * 0.5
    bt_cy = (min(p.y for p in bt_pts) + max(p.y for p in bt_pts)) * 0.5
    bt_parent = bpy.data.objects.new("BrandText_MatteBlock", None)
    sc.collection.objects.link(bt_parent)
    bt_parent.location = (bt_cx, bt_cy, z_base)
    bpy.context.view_layer.update()
    for o in groups["brand_text"]:
        o.parent = bt_parent
        o.matrix_parent_inverse = bt_parent.matrix_world.inverted()

    animate_smooth_block_enter(
        bt_parent,
        f_start=f_w1,
        dur_frames=16,
        dx_in=-1.2,
        dy_in=0.0,
        dz_in=-1.3,
        final_rot_deg=tilt_deg,
    )
    return wire_obj


# ==============================================================================
# 6 STORYBOARD-EXACT SCENE BUILDERS (SWAPPED ORDER: 01 -> 03 -> 02 -> 04 -> 05 -> 06)
# ==============================================================================

def build_scene_s01() -> bpy.types.Scene:
    """Scene 01 (Raw Cut 01: Green '0' + Mom & Daughter, 5s / 150f)
      - Top-Left:  A03 'シンプルプラン'
      - Top-Right: A04 'シンプル1' + '基本料金 0円' (drops from above!)"""
    sc = init_scene(150)
    add_corner_a03(sc, cx=3.70, cy=9.60, width_u=5.5, f_start=2, tag="s01_a03")

    lbl_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple1_label.svg",
        target_cx=13.45,
        target_cy=9.35,
        target_width_u=2.75,
        z_base=0.52,
        extrude_u=0.34,
        bevel_u=0.022,
        tag="s01_a04_lbl",
    )
    main_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple1_main.svg",
        target_cx=13.45,
        target_cy=7.75,
        target_width_u=8.9,
        z_base=0.55,
        extrude_u=0.52,
        bevel_u=0.040,
        tag="s01_a04_main",
    )
    p_a04, _ = group_into_parent(sc, lbl_objs + main_objs, "S01_A04_Block", z_base=0.55)
    animate_clay_drop(p_a04, f_start=10, drop_h=6.8, drop_frames=12, final_rot_deg=(6.0, -8.0, 0.0))
    return sc


def build_scene_s02() -> bpy.types.Scene:
    """Scene 02 (SWAPPED -> Raw Cut 03: Mom & Daughter walking blocks, 6s / 180f)
      - Top-Left:  A05 'シンプル2' + '使った分だけ' (drops from above)
      - Top-Right: A05 'お支払い' (drops from above, clear of Mom/Daughter heads!)
      - Bot-Left:  A03 'シンプルプラン'"""
    sc = init_scene(180)
    add_corner_a03(sc, cx=3.70, cy=1.15, width_u=5.5, f_start=2, tag="s02_a03")

    lbl_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple2_label.svg",
        target_cx=4.20,
        target_cy=9.55,
        target_width_u=2.65,
        z_base=0.52,
        extrude_u=0.34,
        bevel_u=0.022,
        tag="s02_a05_lbl",
    )
    top_objs, _ = import_svg_as_matte_clay(
        SVG_SPLIT_DIR / "simple2_tsukatta.svg",
        target_cx=4.20,
        target_cy=8.15,
        target_width_u=6.4,
        z_base=0.55,
        extrude_u=0.48,
        bevel_u=0.032,
        tag="s02_a05_top",
    )
    p_left, _ = group_into_parent(sc, lbl_objs + top_objs, "S02_A05_Left", z_base=0.55)
    animate_clay_drop(p_left, f_start=8, drop_h=6.8, drop_frames=12, final_rot_deg=(5.0, 7.0, 0.0))

    bot_objs, _ = import_svg_as_matte_clay(
        SVG_SPLIT_DIR / "simple2_oshiharai.svg",
        target_cx=15.05,
        target_cy=8.15,
        target_width_u=5.3,
        z_base=0.55,
        extrude_u=0.48,
        bevel_u=0.032,
        tag="s02_a05_right",
    )
    p_right, _ = group_into_parent(sc, bot_objs, "S02_A05_Right", z_base=0.55)
    animate_clay_drop(p_right, f_start=20, drop_h=6.8, drop_frames=12, final_rot_deg=(5.0, -7.0, 0.0))
    return sc


def build_scene_s03() -> bpy.types.Scene:
    """Scene 03 (SWAPPED -> Raw Cut 02: House + Yellow Balloon, 5s / 150f)
      - Right:     A06 'シンプル3' + 'ワンプライス / 料金設定！' (drops from above)
      - Bot-Right: A03 'シンプルプラン'"""
    sc = init_scene(150)
    add_corner_a03(sc, cx=15.35, cy=1.15, width_u=5.5, f_start=2, tag="s03_a03")

    lbl_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple3_label.svg",
        target_cx=13.55,
        target_cy=9.25,
        target_width_u=2.85,
        z_base=0.52,
        extrude_u=0.34,
        bevel_u=0.022,
        tag="s03_a06_lbl",
    )
    main_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "simple3_main.svg",
        target_cx=13.55,
        target_cy=6.55,
        target_width_u=7.7,
        z_base=0.55,
        extrude_u=0.50,
        bevel_u=0.034,
        tag="s03_a06_main",
    )
    p_a06, _ = group_into_parent(sc, lbl_objs + main_objs, "S03_A06_Block", z_base=0.55)
    animate_clay_drop(p_a06, f_start=10, drop_h=7.2, drop_frames=12, final_rot_deg=(6.0, -8.0, 0.0))
    return sc


def build_scene_s04() -> bpy.types.Scene:
    """Scene 04 (Raw Cut 04: Residential Town Aerial, 5s / 150f)
      - Top-Left:     A03 'シンプルプラン'
      - Top-MidRight: A01 'おうちの電気代' (drops from above!)
      - Mid-Wide:     A02 '地域の電力会社で賢くお得に' (drops from above, exact storyboard size ratio!)"""
    sc = init_scene(150)
    add_corner_a03(sc, cx=3.20, cy=9.70, width_u=4.6, f_start=2, tag="s04_a03")

    a01_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "ouchi_no_denkidai.svg",
        target_cx=11.75,
        target_cy=9.68,
        target_width_u=6.9,
        z_base=0.52,
        extrude_u=0.38,
        bevel_u=0.022,
        override_hex="#2c201b",
        side_darken=0.55,
        tag="s04_a01",
    )
    p_a01, _ = group_into_parent(sc, a01_objs, "S04_A01_Block", z_base=0.52)
    animate_clay_drop(p_a01, f_start=8, drop_h=6.2, drop_frames=12, final_rot_deg=(5.0, -5.0, 0.0), squash_amt=0.18)

    a02_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "chiiki_de_kashikoku.svg",
        target_cx=10.30,
        target_cy=8.12,
        target_width_u=14.6,
        z_base=0.55,
        extrude_u=0.40,
        bevel_u=0.020,
        override_hex="#2c201b",
        side_darken=0.55,
        tag="s04_a02",
    )
    p_a02, _ = group_into_parent(sc, a02_objs, "S04_A02_Block", z_base=0.55)
    animate_clay_drop(p_a02, f_start=18, drop_h=6.4, drop_frames=12, final_rot_deg=(5.0, -5.0, 0.0), squash_amt=0.18)
    return sc


def build_scene_s05() -> bpy.types.Scene:
    """Scene 05 (Raw Cut 05: Phone + Meter Slip + Mom & Daughter, 4s / 120f)
      - Right:     NEW A03-style 3D Matte Clay Text '検針票を / おてもとに / ご相談下さい' (drops from above!)
      - Bot-Right: A03 'シンプルプラン'"""
    sc = init_scene(120)
    add_corner_a03(sc, cx=15.35, cy=1.15, width_u=5.5, f_start=2, tag="s05_a03")

    l1, _ = create_matte_clay_jp_text("検針票を", target_cx=14.30, target_cy=8.35, font_size=1.26, hex_col="#37b0b0", tag="s05_l1")
    l2, _ = create_matte_clay_jp_text("おてもとに", target_cx=14.30, target_cy=6.60, font_size=1.16, hex_col="#37b0b0", tag="s05_l2")
    l3, _ = create_matte_clay_jp_text("ご相談下さい", target_cx=14.30, target_cy=4.85, font_size=1.20, hex_col="#37b0b0", tag="s05_l3")

    p_cta, _ = group_into_parent(sc, [l1, l2, l3], "S05_NewLogo_Block", z_base=0.55)
    animate_clay_drop(p_cta, f_start=8, drop_h=7.2, drop_frames=12, final_rot_deg=(6.0, -8.0, 0.0))
    return sc


def build_scene_s06() -> bpy.types.Scene:
    """Scene 06 (Raw Cut 06: Smiling Mom & Daughter on left, 5s / 150f)
      - Top-Left:  A03 'シンプルプラン'
      - Top-Right: A01 'おうちの電気代' (drops from above!)
      - Mid-Right: A02 '地域の電力会社で' / '賢くお得に' (2-line staggered layout, drops from above!)
      - Bot-Right: A10 Main Official Logo ('飯田まちづくり電力株式会社', MATTE NON-REFLECTIVE CLAY!)"""
    sc = init_scene(150)
    add_corner_a03(sc, cx=3.70, cy=9.60, width_u=5.5, f_start=2, tag="s06_a03")

    a01_objs, _ = import_svg_as_matte_clay(
        SVG_DIR / "ouchi_no_denkidai.svg",
        target_cx=13.35,
        target_cy=9.18,
        target_width_u=7.2,
        z_base=0.52,
        extrude_u=0.36,
        bevel_u=0.022,
        override_hex="#2c201b",
        side_darken=0.55,
        tag="s06_a01",
    )
    p_a01, _ = group_into_parent(sc, a01_objs, "S06_A01_Block", z_base=0.52)
    animate_clay_drop(p_a01, f_start=6, drop_h=5.8, drop_frames=11, final_rot_deg=(5.0, -6.0, 0.0), squash_amt=0.16)

    a02_l1, _ = import_svg_as_matte_clay(
        SVG_SPLIT_DIR / "chiiki_line1_denryokugaisha.svg",
        target_cx=12.45,
        target_cy=7.42,
        target_width_u=7.8,
        z_base=0.52,
        extrude_u=0.34,
        bevel_u=0.018,
        override_hex="#2c201b",
        side_darken=0.55,
        tag="s06_a02_l1",
    )
    a02_l2, _ = import_svg_as_matte_clay(
        SVG_SPLIT_DIR / "chiiki_line2_kashikoku.svg",
        target_cx=14.65,
        target_cy=5.98,
        target_width_u=5.5,
        z_base=0.52,
        extrude_u=0.34,
        bevel_u=0.018,
        override_hex="#2c201b",
        side_darken=0.55,
        tag="s06_a02_l2",
    )
    p_a02, _ = group_into_parent(sc, a02_l1 + a02_l2, "S06_A02_2LineBlock", z_base=0.52)
    animate_clay_drop(p_a02, f_start=16, drop_h=6.2, drop_frames=12, final_rot_deg=(5.0, -6.0, 0.0), squash_amt=0.16)

    build_matte_clay_official_logo(
        target_cx=13.25,
        target_cy=2.95,
        logo_width_u=9.8,
        z_base=0.50,
        start_frame=10,
        tilt_deg=(4.0, -6.0, 0.0),
    )
    return sc


def render_preview(name: str, sc: bpy.types.Scene, frames: list[int]):
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT / f"{name}.blend"))
    for fr in frames:
        sc.frame_set(fr)
        out_p = PREV_OUT / f"{name}_f{fr:03d}.png"
        sc.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"[PREVIEW] {out_p.name}", flush=True)


def render_sequence(name: str, sc: bpy.types.Scene):
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT / f"{name}.blend"))
    out_dir = SEQ_OUT / name
    out_dir.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out_dir / "f_")
    bpy.ops.render.render(animation=True)
    print(f"[SEQ DONE] {name} -> {out_dir}", flush=True)


def main():
    builders = {
        "s01": (build_scene_s01, [55]),
        "s02": (build_scene_s02, [60]),
        "s03": (build_scene_s03, [55]),
        "s04": (build_scene_s04, [55]),
        "s05": (build_scene_s05, [55]),
        "s06": (build_scene_s06, [75]),
    }
    targets = list(builders.keys()) if TARGET_CUT == "all" else [t.strip() for t in TARGET_CUT.split(",")]
    if MODE == "preview":
        for t in targets:
            fn, pframes = builders[t]
            sc = fn()
            render_preview(t, sc, pframes)
    elif MODE == "anim":
        for t in targets:
            fn, _ = builders[t]
            sc = fn()
            render_sequence(t, sc)


if __name__ == "__main__":
    main()

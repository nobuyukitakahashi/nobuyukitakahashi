#!/usr/bin/env python3
"""
CVN 4-Second Broadcast CM 3D Logo Reveal — Blender 5.3 Procedural Node Builder (v4.0 Wide-Frame Overshoot Master)
=================================================================================================================
High-precision procedural VFX architecture (120 frames @ 29.97fps = 4.004s):
  - ~4,800 ultra-fine C1-smooth Catmull-Rom 3D optical silk fibers (0.55mm..1.75mm tapered radius,
    80 smooth segments/fiber, zero polyline kinks, zero flat caps) bursting explosively beyond all 4 borders
    of the 16:9 camera frustum before whipping rapidly inward to converge onto 'cvn cast vision network'.
  - Two-stage whip kinematics (explosive outward burst -> wide off-frame helical apex -> accelerating inward
    snap convergence) synchronized with a high-transient 48kHz/24bit crystal-snap broadcast sound logo.
  - Smooth Crystalline Materialization: each glyph crystallizes directly out of the converging off-frame light
    streams (F21..F37) with an aqua-emerald flash that cools into exact #00AC7C solid beveled 3D geometry,
    followed by a crisp diagonal light sweep (F32..F66) and clean corporate hold through F120 (4.004s).
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

# Shared Named Attribute Constants (SSOT across Geometry & Shader trees)
ATTR_SNAP_PULSE = "jin_snap_pulse"
ATTR_TARGET_POS = "jin_target_pos"
ATTR_FIBER_SEED = "jin_fiber_seed"
ATTR_FIBER_ARCH = "jin_fiber_arch"
ATTR_FIBER_SWIRL = "jin_fiber_swirl"
ATTR_HEAD_GLOW = "jin_head_glow"
ATTR_FIBER_ALPHA = "jin_fiber_alpha"
ATTR_SPARK_SEED = "jin_spark_seed"
ATTR_SPARK_ALPHA = "jin_spark_alpha"

# Exact CVN Brand Colors measured from uploaded cvn_logo_詰め合わせ.ai (#00AC7C)
BRAND_SRGB = (0.0 / 255.0, 172.0 / 255.0, 124.0 / 255.0)
BRAND_SIDE_DARK_SRGB = (0.0 / 255.0, 82.0 / 255.0, 58.0 / 255.0)
BRAND_SIDE_MID_SRGB = (0.0 / 255.0, 128.0 / 255.0, 92.0 / 255.0)
SWEEP_SPEC_SRGB = (242.0 / 255.0, 255.0 / 255.0, 250.0 / 255.0)

PROJECT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PROJECT_DIR / "assets"
SVG_PATH = ASSETS_DIR / "cvn_logo_main_horizontal.svg"


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgba_lin(rgb: tuple[float, float, float], a: float = 1.0) -> tuple[float, float, float, float]:
    return (srgb_to_linear(rgb[0]), srgb_to_linear(rgb[1]), srgb_to_linear(rgb[2]), a)


def in_sock(node: bpy.types.Node, name: str | None = None, sock_type: str | None = None, index: int = 0) -> bpy.types.NodeSocket:
    cands = [
        s for s in node.inputs
        if getattr(s, "enabled", True)
        and (name is None or s.name == name or s.identifier == name)
        and (sock_type is None or s.type == sock_type)
    ]
    if not cands:
        avail = [(s.name, s.identifier, s.type, getattr(s, "enabled", True)) for s in node.inputs]
        raise KeyError(f"Input socket not found on {node.bl_idname}: name={name}, type={sock_type}, avail={avail}")
    return cands[index]


def out_sock(node: bpy.types.Node, name: str | None = None, sock_type: str | None = None, index: int = 0) -> bpy.types.NodeSocket:
    cands = [
        s for s in node.outputs
        if getattr(s, "enabled", True)
        and (name is None or s.name == name or s.identifier == name)
        and (sock_type is None or s.type == sock_type)
    ]
    if not cands:
        avail = [(s.name, s.identifier, s.type, getattr(s, "enabled", True)) for s in node.outputs]
        raise KeyError(f"Output socket not found on {node.bl_idname}: name={name}, type={sock_type}, avail={avail}")
    return cands[index]


def add_node(tree: bpy.types.NodeTree, bl_idname: str, col: float, row: float, label: str = "", frame: bpy.types.Node | None = None) -> bpy.types.Node:
    n = tree.nodes.new(bl_idname)
    n.location = (col * 240.0, -row * 180.0)
    if label:
        n.label = label
    if frame is not None:
        n.parent = frame
    return n


def add_frame(tree: bpy.types.NodeTree, label: str) -> bpy.types.Node:
    f = tree.nodes.new("NodeFrame")
    f.label = label
    return f


def math_node(
    tree: bpy.types.NodeTree,
    op: str,
    col: float,
    row: float,
    a=None,
    b=None,
    clamp: bool = False,
    label: str = "",
    frame: bpy.types.Node | None = None,
) -> bpy.types.Node:
    n = add_node(tree, "ShaderNodeMath", col, row, label=label or op, frame=frame)
    n.operation = op
    n.use_clamp = clamp
    s0 = in_sock(n, sock_type="VALUE", index=0)
    if isinstance(a, bpy.types.NodeSocket):
        tree.links.new(a, s0)
    elif a is not None:
        s0.default_value = float(a)

    val_inputs = [s for s in n.inputs if getattr(s, "enabled", True) and s.type == "VALUE"]
    if len(val_inputs) >= 2 and b is not None:
        s1 = val_inputs[1]
        if isinstance(b, bpy.types.NodeSocket):
            tree.links.new(b, s1)
        else:
            s1.default_value = float(b)
    return n


def vmath_node(
    tree: bpy.types.NodeTree,
    op: str,
    col: float,
    row: float,
    a=None,
    b=None,
    scale=None,
    label: str = "",
    frame: bpy.types.Node | None = None,
) -> bpy.types.Node:
    n = add_node(tree, "ShaderNodeVectorMath", col, row, label=label or op, frame=frame)
    n.operation = op
    vec_ins = [s for s in n.inputs if getattr(s, "enabled", True) and s.type == "VECTOR"]
    if vec_ins and a is not None:
        if isinstance(a, bpy.types.NodeSocket):
            tree.links.new(a, vec_ins[0])
        else:
            vec_ins[0].default_value = a
    if len(vec_ins) >= 2 and b is not None:
        if isinstance(b, bpy.types.NodeSocket):
            tree.links.new(b, vec_ins[1])
        else:
            vec_ins[1].default_value = b
    if scale is not None:
        sc_sock = in_sock(n, name="Scale", sock_type="VALUE")
        if isinstance(scale, bpy.types.NodeSocket):
            tree.links.new(scale, sc_sock)
        else:
            sc_sock.default_value = float(scale)
    return n


# ==============================================================================
# 1. Clean Seamless 3D Logo Mesh Builder (Pure Beveled Glyph Solids)
# ==============================================================================

def build_logo_meshes() -> tuple[bpy.types.Object, bpy.types.Object]:
    if not SVG_PATH.is_file():
        raise FileNotFoundError(f"Extracted CVN logo SVG not found: {SVG_PATH}")

    before_objs = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(SVG_PATH))
    curves = [o for o in bpy.data.objects if o not in before_objs and o.type == "CURVE"]
    if not curves:
        raise RuntimeError("SVG import produced 0 curve objects")

    bpy.context.view_layer.update()
    all_pts: list[Vector] = []
    for o in curves:
        for corner in o.bound_box:
            all_pts.append(o.matrix_world @ Vector(corner))

    min_x = min(p.x for p in all_pts)
    max_x = max(p.x for p in all_pts)
    raw_w = max(1e-6, max_x - min_x)
    target_w = 4.20
    scale_f = target_w / raw_w

    glyph_flags: list[tuple[bpy.types.Object, bool]] = []
    for o in curves:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        glyph_h_norm = (max(p.y for p in pts) - min(p.y for p in pts)) * scale_f
        is_major = glyph_h_norm > 0.45
        cd = o.data
        cd.dimensions = "2D"
        cd.fill_mode = "BOTH"
        cd.resolution_u = 28
        cd.extrude = (0.088 / scale_f) if is_major else (0.036 / scale_f)
        cd.bevel_depth = 0.0
        cd.offset = 0.0
        glyph_flags.append((o, is_major))

    piv = bpy.data.objects.new("__LogoNormPivot__", None)
    bpy.context.scene.collection.objects.link(piv)
    for o, _ in glyph_flags:
        o.parent = piv
    piv.scale = Vector((scale_f, scale_f, scale_f))
    piv.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.context.view_layer.update()

    pts_after: list[Vector] = []
    for o, _ in glyph_flags:
        for c in o.bound_box:
            pts_after.append(o.matrix_world @ Vector(c))
    acx = 0.5 * (min(p.x for p in pts_after) + max(p.x for p in pts_after))
    acy = 0.5 * (min(p.y for p in pts_after) + max(p.y for p in pts_after))
    acz = 0.5 * (min(p.z for p in pts_after) + max(p.z for p in pts_after))
    piv.location = Vector((-acx, -acy, -acz))
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    for o, _ in glyph_flags:
        o.select_set(True)
    bpy.context.view_layer.objects.active = glyph_flags[0][0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.data.objects.remove(piv, do_unlink=True)

    raw_converted: list[tuple[bpy.types.Object, bool, str]] = []
    for o, is_major in glyph_flags:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        raw_converted.append((o, is_major, o.name))

    a_parts = [
        item for item in raw_converted
        if not item[1]
        and 1.00 < (0.5 * (min((item[0].matrix_world @ Vector(c)).x for c in item[0].bound_box) + max((item[0].matrix_world @ Vector(c)).x for c in item[0].bound_box))) < 1.26
        and (0.5 * (min((item[0].matrix_world @ Vector(c)).z for c in item[0].bound_box) + max((item[0].matrix_world @ Vector(c)).z for c in item[0].bound_box))) > 0.20
    ]
    skip_names: set[str] = set()
    if len(a_parts) == 2:
        base_a, stem_a = a_parts[0][0], a_parts[1][0]
        skip_names.add(a_parts[1][2])
        bool_mod = base_a.modifiers.new(name="UnionStemA", type="BOOLEAN")
        bool_mod.operation = "UNION"
        bool_mod.solver = "EXACT"
        bool_mod.object = stem_a
        bpy.ops.object.select_all(action="DESELECT")
        base_a.select_set(True)
        bpy.context.view_layer.objects.active = base_a
        bpy.ops.object.modifier_apply(modifier=bool_mod.name)
        bpy.data.objects.remove(stem_a, do_unlink=True)

        bm = bmesh.new()
        bm.from_mesh(base_a.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(base_a.data)
        bm.free()

    mesh_objs_seamless: list[bpy.types.Object] = []
    for o, is_major, orig_name in raw_converted:
        if orig_name in skip_names:
            continue
        bev_mod = o.modifiers.new(name="CleanBevel", type="BEVEL")
        bev_mod.width = 0.015 if is_major else 0.0018
        bev_mod.segments = 3 if is_major else 2
        bev_mod.limit_method = "ANGLE"
        bev_mod.angle_limit = math.radians(62.0)
        bev_mod.use_clamp_overlap = True
        bev_mod.loop_slide = True

        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=bev_mod.name)
        mesh_objs_seamless.append(o)

    glyph_copies: list[bpy.types.Object] = []
    for src in mesh_objs_seamless:
        dup = src.copy()
        dup.data = src.data.copy()
        bpy.context.scene.collection.objects.link(dup)
        glyph_copies.append(dup)

    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs_seamless:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs_seamless[0]
    bpy.ops.object.join()
    seamless_obj = bpy.context.view_layer.objects.active
    seamless_obj.name = "CVN_Logo_Seamless_Target"
    seamless_obj.data.name = "CVN_Logo_Seamless_Mesh"
    for poly in seamless_obj.data.polygons:
        poly.use_smooth = True
    seamless_obj.hide_render = True
    seamless_obj.hide_viewport = True

    bpy.ops.object.select_all(action="DESELECT")
    for o in glyph_copies:
        o.select_set(True)
    bpy.context.view_layer.objects.active = glyph_copies[0]
    bpy.ops.object.join()
    hero_obj = bpy.context.view_layer.objects.active
    hero_obj.name = "CVN_Logo_3D_Hero"
    hero_obj.data.name = "CVN_Logo_3D_Glyphs_Mesh"
    for poly in hero_obj.data.polygons:
        poly.use_smooth = True

    return hero_obj, seamless_obj


# ==============================================================================
# 2. Procedural Geometry Node-Trees (C1 Catmull-Rom S-Curve Silk Ribbon Streams)
# ==============================================================================

def build_gn_sub_expo_easing() -> bpy.types.NodeTree:
    """Sub-NodeGroup: Smooth Expo-Out Crystallization Easing + Energy Flash Pulse."""
    ng = bpy.data.node_groups.new("GN_Sub_ExpoSnapEasing", "GeometryNodeTree")
    ng.interface.new_socket(name="Frame", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="StartFrame", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Duration", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Progress", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Remaining", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="SnapPulse", in_out="OUTPUT", socket_type="NodeSocketFloat")

    f_time = add_frame(ng, "1. Normalized Stagger Time")
    f_expo = add_frame(ng, "2. Smooth Expo-Out Crystallization & Energy Flash")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_time)
    gout = add_node(ng, "NodeGroupOutput", 8, 0)

    n_sub = math_node(ng, "SUBTRACT", 1, 0, out_sock(gin, "Frame"), out_sock(gin, "StartFrame"), frame=f_time)
    n_dur = math_node(ng, "MAXIMUM", 1, 1, out_sock(gin, "Duration"), 1.0, frame=f_time)
    n_t = math_node(ng, "DIVIDE", 2, 0, out_sock(n_sub), out_sock(n_dur), clamp=True, label="Norm_t", frame=f_time)

    k_exp = -10.5
    tail = 2.0 ** k_exp
    n_neg = math_node(ng, "MULTIPLY", 3, 0, out_sock(n_t), k_exp, frame=f_expo)
    n_pow = math_node(ng, "POWER", 4, 0, 2.0, out_sock(n_neg), frame=f_expo)
    n_shf = math_node(ng, "SUBTRACT", 5, 0, out_sock(n_pow), tail, frame=f_expo)
    n_rem = math_node(ng, "DIVIDE", 6, 0, out_sock(n_shf), 1.0 - tail, clamp=True, label="ExpoRemaining", frame=f_expo)
    n_prg = math_node(ng, "SUBTRACT", 7, -0.6, 1.0, out_sock(n_rem), clamp=True, label="ExpoProgress", frame=f_expo)

    # Crystal flash starts at 1.0 (pure white-emerald light matching the fiber core at birth!) and cools smoothly to 0.0 (#00AC7C solid)
    inv_t = math_node(ng, "SUBTRACT", 3.5, 2.2, 1.0, out_sock(n_t), clamp=True, frame=f_expo)
    n_raw_p = math_node(ng, "POWER", 4.8, 2.2, out_sock(inv_t), 1.85, clamp=True, frame=f_expo)
    n_act = math_node(ng, "GREATER_THAN", 4.8, 3.2, out_sock(n_t), 0.002, frame=f_expo)
    n_pul = math_node(ng, "MULTIPLY", 6.2, 2.2, out_sock(n_raw_p), out_sock(n_act), clamp=True, label="CrystalPulse", frame=f_expo)

    ng.links.new(out_sock(n_prg), in_sock(gout, "Progress"))
    ng.links.new(out_sock(n_rem), in_sock(gout, "Remaining"))
    ng.links.new(out_sock(n_pul), in_sock(gout, "SnapPulse"))
    return ng


def build_gn_sub_floor_reflection(mat_hero: bpy.types.Material, mat_refl: bpy.types.Material) -> bpy.types.NodeTree:
    """Sub-NodeGroup: Assigns solid Hero material + Z-mirrored Blended Floor Reflection."""
    ng = bpy.data.node_groups.new("GN_Sub_FloorReflection", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_fz = ng.interface.new_socket(name="FloorZ", in_out="INPUT", socket_type="NodeSocketFloat")
    s_fz.default_value = -0.50
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_main = add_frame(ng, "Solid Hero + Z-Mirrored Blended Floor Reflection")
    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_main)
    gout = add_node(ng, "NodeGroupOutput", 6, 0)

    sm_hero = add_node(ng, "GeometryNodeSetMaterial", 2.0, -0.5, label="SetSolidHeroMat", frame=f_main)
    ng.links.new(out_sock(gin, "Geometry"), in_sock(sm_hero, "Geometry"))
    in_sock(sm_hero, "Material").default_value = mat_hero

    n_2z = math_node(ng, "MULTIPLY", 1.2, 1.4, out_sock(gin, "FloorZ"), 2.0, frame=f_main)
    comb_t = add_node(ng, "ShaderNodeCombineXYZ", 2.1, 1.4, frame=f_main)
    ng.links.new(out_sock(n_2z), in_sock(comb_t, "Z"))

    xf = add_node(ng, "GeometryNodeTransform", 3.1, 1.2, label="MirrorZ", frame=f_main)
    ng.links.new(out_sock(gin, "Geometry"), in_sock(xf, "Geometry"))
    ng.links.new(out_sock(comb_t), in_sock(xf, "Translation"))
    in_sock(xf, "Scale").default_value = (1.0, 1.0, -1.0)

    flip = add_node(ng, "GeometryNodeFlipFaces", 4.0, 1.2, frame=f_main)
    ng.links.new(out_sock(xf, "Geometry"), in_sock(flip, "Mesh"))

    sm_refl = add_node(ng, "GeometryNodeSetMaterial", 4.8, 1.2, label="SetBlendedReflMat", frame=f_main)
    ng.links.new(out_sock(flip, "Mesh"), in_sock(sm_refl, "Geometry"))
    in_sock(sm_refl, "Material").default_value = mat_refl

    join = add_node(ng, "GeometryNodeJoinGeometry", 5.5, 0.2, frame=f_main)
    ng.links.new(out_sock(sm_hero, "Geometry"), in_sock(join, "Geometry"))
    ng.links.new(out_sock(sm_refl, "Geometry"), in_sock(join, "Geometry"))
    ng.links.new(out_sock(join, "Geometry"), in_sock(gout, "Geometry"))
    return ng


def build_gn_sub_silk_spline_field() -> bpy.types.NodeTree:
    """
    Sub-NodeGroup: Deforms control splines into ultra-smooth C1 Catmull-Rom S-curve silk ribbons.
    Combines primary sin(pi*u) petal bloom + secondary sin(2*pi*u) helical whip S-curve + zero-roughness
    (Detail=0) laminar flow wave, then promotes curves to CATMULL_ROM (Resolution=4 -> 64 smooth segs/fiber).
    """
    ng = bpy.data.node_groups.new("GN_Sub_SilkSplineField", "GeometryNodeTree")
    ng.interface.new_socket(name="Curves", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="OriginPos", in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket(name="TargetPos", in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket(name="ArchVec", in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket(name="WhipVec", in_out="INPUT", socket_type="NodeSocketVector")
    s_ns = ng.interface.new_socket(name="NoiseScale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_ns.default_value = 0.38
    s_na = ng.interface.new_socket(name="NoiseAmp", in_out="INPUT", socket_type="NodeSocketFloat")
    s_na.default_value = 0.95
    ng.interface.new_socket(name="TimeDrift", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Curves", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_lerp = add_frame(ng, "1. Base Trajectory & Dual-Harmonic S-Curve Envelopes")
    f_flow = add_frame(ng, "2. Laminar Flow Wave & C1 Catmull-Rom Promotion")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_lerp)
    gout = add_node(ng, "NodeGroupOutput", 13.0, 0)

    sp = add_node(ng, "GeometryNodeSplineParameter", 0, 2.0, frame=f_lerp)
    u = out_sock(sp, "Factor")

    diff = vmath_node(ng, "SUBTRACT", 1.5, 0.6, out_sock(gin, "TargetPos"), out_sock(gin, "OriginPos"), frame=f_lerp)
    u_diff = vmath_node(ng, "SCALE", 2.5, 0.6, out_sock(diff, sock_type="VECTOR"), scale=u, frame=f_lerp)
    base_p = vmath_node(ng, "ADD", 3.5, 0.6, out_sock(gin, "OriginPos"), out_sock(u_diff, sock_type="VECTOR"), label="BaseLerpPos", frame=f_lerp)

    # 1st harmonic: sin(pi * u^0.78) * (1.52 - 0.52 * u) -> explosive wide outward overshoot past camera frustum, exact 0 at u=0 & u=1
    u_sh1 = math_node(ng, "POWER", 1.1, 2.2, u, 0.78, clamp=True, label="FrontLoadedApexU", frame=f_lerp)
    u_pi = math_node(ng, "MULTIPLY", 1.8, 2.2, out_sock(u_sh1), math.pi, frame=f_lerp)
    sin_1 = math_node(ng, "SINE", 2.6, 2.2, out_sock(u_pi), frame=f_lerp)
    u_k = math_node(ng, "MULTIPLY", 2.6, 3.2, u, -0.52, frame=f_lerp)
    bias = math_node(ng, "ADD", 3.4, 3.2, 1.52, out_sock(u_k), frame=f_lerp)
    env_1 = math_node(ng, "MULTIPLY", 4.3, 2.4, out_sock(sin_1), out_sock(bias), label="WideOvershootEnv", frame=f_lerp)

    # 2nd harmonic: sin(2 * pi * u^0.86) -> wide boomerang S-curve helical whip inflection, exact 0 at u=0 & u=1!
    u_sh2 = math_node(ng, "POWER", 1.8, 4.3, u, 0.86, clamp=True, frame=f_lerp)
    u_2pi = math_node(ng, "MULTIPLY", 2.6, 4.3, out_sock(u_sh2), 2.0 * math.pi, frame=f_lerp)
    sin_2 = math_node(ng, "SINE", 3.5, 4.3, out_sock(u_2pi), label="SCurveWhipEnv", frame=f_lerp)

    arch_off = vmath_node(ng, "SCALE", 5.5, 1.4, out_sock(gin, "ArchVec"), scale=out_sock(env_1), frame=f_flow)
    whip_off = vmath_node(ng, "SCALE", 5.5, 2.6, out_sock(gin, "WhipVec"), scale=out_sock(sin_2), frame=f_flow)

    # Detail=0.0 ultra-smooth laminar Perlin flow wave (zero high-frequency jitter or hair-frizz!)
    drift_vec = add_node(ng, "ShaderNodeCombineXYZ", 4.3, 5.2, frame=f_flow)
    ng.links.new(out_sock(gin, "TimeDrift"), in_sock(drift_vec, "Y"))
    ng.links.new(out_sock(gin, "TimeDrift"), in_sock(drift_vec, "Z"))
    noise_p = vmath_node(ng, "ADD", 5.5, 4.6, out_sock(base_p, sock_type="VECTOR"), out_sock(drift_vec), frame=f_flow)

    tex_n = add_node(ng, "ShaderNodeTexNoise", 6.6, 4.6, label="LaminarSilkWave_Detail0", frame=f_flow)
    ng.links.new(out_sock(noise_p, sock_type="VECTOR"), in_sock(tex_n, "Vector"))
    ng.links.new(out_sock(gin, "NoiseScale"), in_sock(tex_n, "Scale"))
    in_sock(tex_n, "Detail").default_value = 0.0
    in_sock(tex_n, "Roughness").default_value = 0.0
    in_sock(tex_n, "Distortion").default_value = 0.0

    n_cent = vmath_node(ng, "SUBTRACT", 7.7, 4.6, out_sock(tex_n, "Color"), (0.5, 0.5, 0.5), frame=f_flow)
    n_amp = math_node(ng, "MULTIPLY", 7.7, 3.5, out_sock(sin_1), out_sock(gin, "NoiseAmp"), frame=f_flow)
    turb_off = vmath_node(ng, "SCALE", 8.7, 4.2, out_sock(n_cent, sock_type="VECTOR"), scale=out_sock(n_amp), frame=f_flow)

    tot_1 = vmath_node(ng, "ADD", 8.2, 1.2, out_sock(base_p, sock_type="VECTOR"), out_sock(arch_off, sock_type="VECTOR"), frame=f_flow)
    tot_2 = vmath_node(ng, "ADD", 9.0, 1.8, out_sock(tot_1, sock_type="VECTOR"), out_sock(whip_off, sock_type="VECTOR"), frame=f_flow)
    final_p = vmath_node(ng, "ADD", 9.8, 2.4, out_sock(tot_2, sock_type="VECTOR"), out_sock(turb_off, sock_type="VECTOR"), frame=f_flow)

    set_p = add_node(ng, "GeometryNodeSetPosition", 10.6, 0.2, frame=f_flow)
    ng.links.new(out_sock(gin, "Curves"), in_sock(set_p, "Geometry"))
    ng.links.new(out_sock(final_p, sock_type="VECTOR"), in_sock(set_p, "Position"))

    # Promote polyline control cage to true C1-continuous Catmull-Rom spline with Resolution=4 (zero angular kinks!)
    catmull = add_node(ng, "GeometryNodeCurveSplineType", 11.4, 0.2, label="SmoothCatmullRom", frame=f_flow)
    catmull.spline_type = "CATMULL_ROM"
    ng.links.new(out_sock(set_p, "Geometry"), in_sock(catmull, "Curve"))

    set_res = add_node(ng, "GeometryNodeSetSplineResolution", 12.2, 0.2, label="SubdivRes4", frame=f_flow)
    ng.links.new(out_sock(catmull, "Curve"), in_sock(set_res, "Curve"))
    in_sock(set_res, "Resolution").default_value = 4

    ng.links.new(out_sock(set_res, "Curve"), in_sock(gout, "Curves"))
    return ng


def build_gn_sub_optical_fiber_profile() -> bpy.types.NodeTree:
    """
    Sub-NodeGroup: Animated curve trimming, ultra-fine needle-tapered profile Scale (0.60mm..1.85mm),
    leading-edge laser pulse attribute, and zero-cap 4-sided Curve-to-Mesh with clean cutoff switch.
    """
    ng = bpy.data.node_groups.new("GN_Sub_OpticalFiberProfile", "GeometryNodeTree")
    ng.interface.new_socket(name="Curves", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Frame", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="StartFrame", in_out="INPUT", socket_type="NodeSocketFloat")
    s_hd = ng.interface.new_socket(name="HeadDuration", in_out="INPUT", socket_type="NodeSocketFloat")
    s_hd.default_value = 15.0
    s_tl = ng.interface.new_socket(name="TailLag", in_out="INPUT", socket_type="NodeSocketFloat")
    s_tl.default_value = 1.8
    s_td = ng.interface.new_socket(name="TailDuration", in_out="INPUT", socket_type="NodeSocketFloat")
    s_td.default_value = 13.8
    s_br = ng.interface.new_socket(name="BaseRadius", in_out="INPUT", socket_type="NodeSocketFloat")
    s_br.default_value = 0.0011
    s_cf = ng.interface.new_socket(name="CutoffFrame", in_out="INPUT", socket_type="NodeSocketFloat")
    s_cf.default_value = 35.0
    ng.interface.new_socket(name="Mesh", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_trm = add_frame(ng, "1. High-Speed Optical Head & Silky Long Tail Trim")
    f_rad = add_frame(ng, "2. Curve-Domain Comet Attributes, Needle Taper & Cutoff")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_trm)
    gout = add_node(ng, "NodeGroupOutput", 12.6, 0)

    # Two-stage whip kinematics for TrimEnd: explosive outward burst + high-velocity terminal snap into logo (zero sluggish deceleration!)
    dt_h = math_node(ng, "SUBTRACT", 1.0, 0.8, out_sock(gin, "Frame"), out_sock(gin, "StartFrame"), frame=f_trm)
    t_h = math_node(ng, "DIVIDE", 1.8, 0.8, out_sock(dt_h), out_sock(gin, "HeadDuration"), clamp=True, frame=f_trm)
    inv_h = math_node(ng, "SUBTRACT", 2.6, 0.4, 1.0, out_sock(t_h), clamp=True, frame=f_trm)
    pw_h = math_node(ng, "POWER", 3.3, 0.4, out_sock(inv_h), 2.45, clamp=True, frame=f_trm)
    burst_h = math_node(ng, "SUBTRACT", 4.0, 0.4, 1.0, out_sock(pw_h), clamp=True, frame=f_trm)
    w_burst = math_node(ng, "MULTIPLY", 4.6, 0.4, out_sock(burst_h), 0.64, frame=f_trm)
    snap_h = math_node(ng, "POWER", 3.3, 1.3, out_sock(t_h), 2.85, clamp=True, label="WhipSnapAccel", frame=f_trm)
    w_snap = math_node(ng, "MULTIPLY", 4.6, 1.3, out_sock(snap_h), 0.36, frame=f_trm)
    end_u = math_node(ng, "ADD", 5.1, 0.8, out_sock(w_burst), out_sock(w_snap), clamp=True, label="TrimEnd", frame=f_trm)

    st_tail = math_node(ng, "ADD", 1.2, 2.4, out_sock(gin, "StartFrame"), out_sock(gin, "TailLag"), frame=f_trm)
    dt_t = math_node(ng, "SUBTRACT", 2.1, 2.4, out_sock(gin, "Frame"), out_sock(st_tail), frame=f_trm)
    t_t = math_node(ng, "DIVIDE", 3.0, 2.4, out_sock(dt_t), out_sock(gin, "TailDuration"), clamp=True, frame=f_trm)
    start_u = math_node(ng, "POWER", 4.0, 2.4, out_sock(t_t), 2.35, clamp=True, label="TrimStart", frame=f_trm)

    trim = add_node(ng, "GeometryNodeTrimCurve", 5.5, 0.4, frame=f_trm)
    ng.links.new(out_sock(gin, "Curves"), in_sock(trim, "Curve"))
    ng.links.new(out_sock(start_u), in_sock(trim, "Start"))
    ng.links.new(out_sock(end_u), in_sock(trim, "End"))

    span = math_node(ng, "SUBTRACT", 5.5, 2.2, out_sock(end_u), out_sock(start_u), clamp=True, frame=f_rad)
    vis = math_node(ng, "MULTIPLY", 6.4, 2.2, out_sock(span), 6.5, clamp=True, label="ActiveSpanMask", frame=f_rad)

    sp_post = add_node(ng, "GeometryNodeSplineParameter", 5.5, 3.6, frame=f_rad)
    v_shaped = math_node(ng, "POWER", 6.5, 3.6, out_sock(sp_post, "Factor"), 0.68, clamp=True, frame=f_rad)
    v_pi = math_node(ng, "MULTIPLY", 7.3, 3.6, out_sock(v_shaped), math.pi, frame=f_rad)
    taper = math_node(ng, "SINE", 8.1, 3.6, out_sock(v_pi), clamp=True, label="NeedleTaper", frame=f_rad)

    # Comet tail fade & leading laser comet head MUST be stored on CURVE points BEFORE CurveToMesh!
    comet_v = math_node(ng, "POWER", 6.5, 4.6, out_sock(sp_post, "Factor"), 1.35, clamp=True, label="CometTailFade", frame=f_rad)
    comet_al = math_node(ng, "MULTIPLY", 7.4, 2.8, out_sock(vis), out_sock(comet_v), clamp=True, label="CometFiberAlpha", frame=f_rad)
    h_glow = math_node(ng, "POWER", 7.4, 4.6, out_sock(sp_post, "Factor"), 3.6, clamp=True, label="LaserCometHead", frame=f_rad)

    r_1 = math_node(ng, "MULTIPLY", 8.1, 2.0, out_sock(gin, "BaseRadius"), out_sock(vis), frame=f_rad)
    r_fin = math_node(ng, "MULTIPLY", 9.0, 2.4, out_sock(r_1), out_sock(taper), frame=f_rad)

    st_hg = add_node(ng, "GeometryNodeStoreNamedAttribute", 8.3, 0.4, label="StoreCurveHeadGlow", frame=f_rad)
    st_hg.data_type = "FLOAT"
    st_hg.domain = "POINT"
    ng.links.new(out_sock(trim, "Curve"), in_sock(st_hg, "Geometry"))
    in_sock(st_hg, "Name").default_value = ATTR_HEAD_GLOW
    ng.links.new(out_sock(h_glow), in_sock(st_hg, "Value", "VALUE"))

    st_fa = add_node(ng, "GeometryNodeStoreNamedAttribute", 9.1, 0.4, label="StoreCurveFiberAlpha", frame=f_rad)
    st_fa.data_type = "FLOAT"
    st_fa.domain = "POINT"
    ng.links.new(out_sock(st_hg, "Geometry"), in_sock(st_fa, "Geometry"))
    in_sock(st_fa, "Name").default_value = ATTR_FIBER_ALPHA
    ng.links.new(out_sock(comet_al), in_sock(st_fa, "Value", "VALUE"))

    prof = add_node(ng, "GeometryNodeCurvePrimitiveCircle", 9.1, 1.4, frame=f_rad)
    in_sock(prof, "Resolution").default_value = 4
    in_sock(prof, "Radius").default_value = 1.0

    c2m = add_node(ng, "GeometryNodeCurveToMesh", 10.2, 0.4, frame=f_rad)
    ng.links.new(out_sock(st_fa, "Geometry"), in_sock(c2m, "Curve"))
    ng.links.new(out_sock(prof, "Curve"), in_sock(c2m, "Profile Curve"))
    ng.links.new(out_sock(r_fin), in_sock(c2m, "Scale"))
    in_sock(c2m, "Fill Caps").default_value = False

    is_done = add_node(ng, "FunctionNodeCompare", 10.2, -1.0, label="PastCutoff", frame=f_rad)
    is_done.data_type = "FLOAT"
    is_done.operation = "GREATER_EQUAL"
    ng.links.new(out_sock(gin, "Frame"), in_sock(is_done, "A", "VALUE"))
    ng.links.new(out_sock(gin, "CutoffFrame"), in_sock(is_done, "B", "VALUE"))

    sw = add_node(ng, "GeometryNodeSwitch", 11.4, 0.2, label="CleanCutoffSwitch", frame=f_rad)
    sw.input_type = "GEOMETRY"
    ng.links.new(out_sock(is_done, "Result"), in_sock(sw, "Switch"))
    ng.links.new(out_sock(c2m, "Mesh"), in_sock(sw, "False", "GEOMETRY"))

    ng.links.new(out_sock(sw, "Output", "GEOMETRY"), in_sock(gout, "Mesh"))
    return ng


def build_gn_logo_weaving_fibers(
    seamless_obj: bpy.types.Object,
    sub_silk: bpy.types.NodeTree,
    sub_prof: bpy.types.NodeTree,
    mat_fibers: bpy.types.Material,
) -> bpy.types.NodeTree:
    """
    Main Geometry NodeTree #1 (~3,000 Ultra-Fine Optical Silk Fibers in 18 Balanced 360-Deg Ribbon Streams):
    Bursts symmetrically in 18 graceful S-curve helical silk ribbons from the luminous center core,
    then curves fluidly inward to weave every glyph of 'cvn cast vision network'.
    """
    ng = bpy.data.node_groups.new("GN_CVN_Logo_Weaving_Fibers", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_seed = add_frame(ng, "1. ~3,000 Logo Anchors & 18 Symmetrical 360-Deg Silk Ribbon Streams")
    f_field = add_frame(ng, "2. S-Curve Helical Ribbon Release & Convergence")
    f_mesh = add_frame(ng, "3. Ultra-Fine Tapered Optical Mesh & Laser Attributes")

    gout = add_node(ng, "NodeGroupOutput", 15.2, 0)

    obj_info = add_node(ng, "GeometryNodeObjectInfo", 0, 0, label="LogoSurfaceSource", frame=f_seed)
    in_sock(obj_info, "Object").default_value = seamless_obj

    dist = add_node(ng, "GeometryNodeDistributePointsOnFaces", 1.1, 0, label="Distribute3200Anchors", frame=f_seed)
    ng.links.new(out_sock(obj_info, "Geometry"), in_sock(dist, "Mesh"))
    in_sock(dist, "Density").default_value = 900.0
    in_sock(dist, "Seed").default_value = 2026

    # 20 control vertices -> promoted to 80 C1-smooth Catmull-Rom segments inside sub_silk for huge off-frame arcs!
    u_line = add_node(ng, "GeometryNodeCurvePrimitiveLine", 0, 1.8, frame=f_seed)
    in_sock(u_line, "Start").default_value = (0.0, 0.0, 0.0)
    in_sock(u_line, "End").default_value = (0.0, 0.0, 1.0)
    resamp = add_node(ng, "GeometryNodeResampleCurve", 1.1, 1.8, label="20ControlCage", frame=f_seed)
    ng.links.new(out_sock(u_line, "Curve"), in_sock(resamp, "Curve"))
    in_sock(resamp, "Count").default_value = 20

    iop = add_node(ng, "GeometryNodeInstanceOnPoints", 2.2, 0.4, frame=f_seed)
    ng.links.new(out_sock(dist, "Points"), in_sock(iop, "Points"))
    ng.links.new(out_sock(resamp, "Curve"), in_sock(iop, "Instance"))

    pos_inst = add_node(ng, "GeometryNodeInputPosition", 2.2, 2.0, frame=f_seed)
    st_tp = add_node(ng, "GeometryNodeStoreNamedAttribute", 3.3, 0.4, label="StoreLogoTargetPos", frame=f_seed)
    st_tp.data_type = "FLOAT_VECTOR"
    st_tp.domain = "INSTANCE"
    ng.links.new(out_sock(iop, "Instances"), in_sock(st_tp, "Geometry"))
    in_sock(st_tp, "Name").default_value = ATTR_TARGET_POS
    ng.links.new(out_sock(pos_inst, "Position"), in_sock(st_tp, "Value", "VECTOR"))

    rnd_sd = add_node(ng, "FunctionNodeRandomValue", 3.3, 2.2, label="FiberSeedRand", frame=f_seed)
    rnd_sd.data_type = "FLOAT"
    in_sock(rnd_sd, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_sd, "Max", "VALUE").default_value = 1.0
    in_sock(rnd_sd, "Seed", "INT").default_value = 314

    st_sd = add_node(ng, "GeometryNodeStoreNamedAttribute", 4.3, 0.4, label="StoreFiberSeed", frame=f_seed)
    st_sd.data_type = "FLOAT"
    st_sd.domain = "INSTANCE"
    ng.links.new(out_sock(st_tp, "Geometry"), in_sock(st_sd, "Geometry"))
    in_sock(st_sd, "Name").default_value = ATTR_FIBER_SEED
    ng.links.new(out_sock(rnd_sd, "Value", "VALUE"), in_sock(st_sd, "Value", "VALUE"))

    # Non-crossing Laminar Helical Silk Flow: outward 48-deg spiral aligns with each glyph's spatial azimuth (zero crossing web!)
    sep_p = add_node(ng, "ShaderNodeSeparateXYZ", 3.3, 3.6, frame=f_seed)
    ng.links.new(out_sock(pos_inst, "Position"), in_sock(sep_p, "Vector"))
    z_boost = math_node(ng, "MULTIPLY", 4.1, 4.0, out_sock(sep_p, "Z"), 3.10, frame=f_seed)
    comb_az = add_node(ng, "ShaderNodeCombineXYZ", 4.9, 3.6, frame=f_seed)
    ng.links.new(out_sock(sep_p, "X"), in_sock(comb_az, "X"))
    ng.links.new(out_sock(z_boost), in_sock(comb_az, "Z"))
    az_norm = vmath_node(ng, "NORMALIZE", 5.6, 3.6, out_sock(comb_az), label="AzimuthUnitVec", frame=f_seed)
    sep_az = add_node(ng, "ShaderNodeSeparateXYZ", 6.3, 3.6, frame=f_seed)
    ng.links.new(out_sock(az_norm, sock_type="VECTOR"), in_sock(sep_az, "Vector"))
    nx = out_sock(sep_az, "X")
    nz = out_sock(sep_az, "Z")

    # 48-degree coherent helical rotation (cos48=0.6691, sin48=0.7431) for immediate supple spiral curvature from frame 1!
    nx_c = math_node(ng, "MULTIPLY", 7.0, 3.0, nx, 0.6691, frame=f_seed)
    nz_s = math_node(ng, "MULTIPLY", 7.0, 3.6, nz, 0.7431, frame=f_seed)
    rot_x = math_node(ng, "SUBTRACT", 7.7, 3.2, out_sock(nx_c), out_sock(nz_s), frame=f_seed)

    nx_s = math_node(ng, "MULTIPLY", 7.0, 4.2, nx, 0.7431, frame=f_seed)
    nz_c = math_node(ng, "MULTIPLY", 7.0, 4.8, nz, 0.6691, frame=f_seed)
    rot_z = math_node(ng, "ADD", 7.7, 4.5, out_sock(nx_s), out_sock(nz_c), frame=f_seed)

    # Continuous multi-tier radial layering (0.48..1.42): fills inner/mid vortex AND overshoots all 4 camera borders (zero hollow hole!)
    rnd_tier_raw = add_node(ng, "FunctionNodeRandomValue", 7.3, 2.3, label="MultiTierSeed", frame=f_seed)
    rnd_tier_raw.data_type = "FLOAT"
    in_sock(rnd_tier_raw, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_tier_raw, "Max", "VALUE").default_value = 1.0
    in_sock(rnd_tier_raw, "Seed", "INT").default_value = 707
    tier_pw = math_node(ng, "POWER", 7.8, 2.3, out_sock(rnd_tier_raw, "Value", "VALUE"), 1.25, frame=f_seed)
    rnd_asc = add_node(ng, "ShaderNodeMapRange", 8.2, 2.3, label="ContinuousRadialTiers", frame=f_seed)
    ng.links.new(out_sock(tier_pw), in_sock(rnd_asc, "Value"))
    in_sock(rnd_asc, "To Min").default_value = 0.48
    in_sock(rnd_asc, "To Max").default_value = 1.42

    ar_x_raw = math_node(ng, "MULTIPLY", 8.5, 3.0, out_sock(rot_x), 4.15, frame=f_seed)
    ar_x = math_node(ng, "MULTIPLY", 8.9, 3.0, out_sock(ar_x_raw), out_sock(rnd_asc, "Result"), frame=f_seed)
    ar_z_raw = math_node(ng, "MULTIPLY", 8.5, 4.2, out_sock(rot_z), 2.65, frame=f_seed)
    ar_z = math_node(ng, "MULTIPLY", 8.9, 4.2, out_sock(ar_z_raw), out_sock(rnd_asc, "Result"), frame=f_seed)
    rnd_ay = add_node(ng, "FunctionNodeRandomValue", 7.7, 5.4, frame=f_seed)
    rnd_ay.data_type = "FLOAT"
    in_sock(rnd_ay, "Min", "VALUE").default_value = -3.40
    in_sock(rnd_ay, "Max", "VALUE").default_value = -1.10
    in_sock(rnd_ay, "Seed", "INT").default_value = 606

    rnd_sp = add_node(ng, "FunctionNodeRandomValue", 8.4, 5.4, label="FineSilkSpread", frame=f_seed)
    rnd_sp.data_type = "FLOAT_VECTOR"
    in_sock(rnd_sp, "Min", "VECTOR").default_value = (-0.34, -0.22, -0.28)
    in_sock(rnd_sp, "Max", "VECTOR").default_value = (0.34, 0.22, 0.28)
    in_sock(rnd_sp, "Seed", "INT").default_value = 505

    comb_arch_raw = add_node(ng, "ShaderNodeCombineXYZ", 9.1, 3.6, frame=f_seed)
    ng.links.new(out_sock(ar_x), in_sock(comb_arch_raw, "X"))
    ng.links.new(out_sock(rnd_ay, "Value", "VALUE"), in_sock(comb_arch_raw, "Y"))
    ng.links.new(out_sock(ar_z), in_sock(comb_arch_raw, "Z"))
    comb_arch = vmath_node(ng, "ADD", 9.7, 3.6, out_sock(comb_arch_raw), out_sock(rnd_sp, "Value", "VECTOR"), frame=f_seed)

    st_ar = add_node(ng, "GeometryNodeStoreNamedAttribute", 5.4, 0.4, label="StoreRibbonArch", frame=f_seed)
    st_ar.data_type = "FLOAT_VECTOR"
    st_ar.domain = "INSTANCE"
    ng.links.new(out_sock(st_sd, "Geometry"), in_sock(st_ar, "Geometry"))
    in_sock(st_ar, "Name").default_value = ATTR_FIBER_ARCH
    ng.links.new(out_sock(comb_arch, sock_type="VECTOR"), in_sock(st_ar, "Value", "VECTOR"))

    # Strong orthogonal S-curve whip tangent vector (-nz*2.85, 0.45, nx*1.95) for pronounced graceful silk curvature!
    wh_x_raw = math_node(ng, "MULTIPLY", 8.4, 6.2, nz, -2.85, frame=f_seed)
    wh_x = math_node(ng, "MULTIPLY", 8.8, 6.2, out_sock(wh_x_raw), out_sock(rnd_asc, "Result"), frame=f_seed)
    wh_z_raw = math_node(ng, "MULTIPLY", 8.4, 6.9, nx, 1.95, frame=f_seed)
    wh_z = math_node(ng, "MULTIPLY", 8.8, 6.9, out_sock(wh_z_raw), out_sock(rnd_asc, "Result"), frame=f_seed)
    comb_whip = add_node(ng, "ShaderNodeCombineXYZ", 9.3, 6.4, frame=f_seed)
    ng.links.new(out_sock(wh_x), in_sock(comb_whip, "X"))
    in_sock(comb_whip, "Y").default_value = 0.45
    ng.links.new(out_sock(wh_z), in_sock(comb_whip, "Z"))

    st_sw = add_node(ng, "GeometryNodeStoreNamedAttribute", 6.4, 0.4, label="StoreRibbonWhip", frame=f_seed)
    st_sw.data_type = "FLOAT_VECTOR"
    st_sw.domain = "INSTANCE"
    ng.links.new(out_sock(st_ar, "Geometry"), in_sock(st_sw, "Geometry"))
    in_sock(st_sw, "Name").default_value = ATTR_FIBER_SWIRL
    ng.links.new(out_sock(comb_whip), in_sock(st_sw, "Value", "VECTOR"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 7.4, 0.4, frame=f_seed)
    ng.links.new(out_sock(st_sw, "Geometry"), in_sock(real, "Geometry"))

    rd_tp = add_node(ng, "GeometryNodeInputNamedAttribute", 8.6, 1.8, frame=f_field)
    rd_tp.data_type = "FLOAT_VECTOR"
    in_sock(rd_tp, "Name").default_value = ATTR_TARGET_POS
    tp_vec = out_sock(rd_tp, "Attribute", "VECTOR")

    rd_sd = add_node(ng, "GeometryNodeInputNamedAttribute", 8.6, 2.9, frame=f_field)
    rd_sd.data_type = "FLOAT"
    in_sock(rd_sd, "Name").default_value = ATTR_FIBER_SEED
    sd_val = out_sock(rd_sd, "Attribute", "VALUE")

    rd_ar = add_node(ng, "GeometryNodeInputNamedAttribute", 8.6, 4.0, frame=f_field)
    rd_ar.data_type = "FLOAT_VECTOR"
    in_sock(rd_ar, "Name").default_value = ATTR_FIBER_ARCH
    ar_vec = out_sock(rd_ar, "Attribute", "VECTOR")

    rd_sw = add_node(ng, "GeometryNodeInputNamedAttribute", 8.6, 5.1, frame=f_field)
    rd_sw.data_type = "FLOAT_VECTOR"
    in_sock(rd_sw, "Name").default_value = ATTR_FIBER_SWIRL
    sw_vec = out_sock(rd_sw, "Attribute", "VECTOR")

    # Tight centered radiant star-core origin (0.0, 1.35, 0.0) with slight ring radius
    orig_ring = vmath_node(ng, "SCALE", 9.6, 1.6, ar_vec, scale=0.008, frame=f_field)
    orig_fin = vmath_node(ng, "ADD", 10.3, 1.6, out_sock(orig_ring, sock_type="VECTOR"), (0.0, 1.35, 0.0), frame=f_field)

    stime = add_node(ng, "GeometryNodeInputSceneTime", 9.6, 0.0, frame=f_field)
    t_drift = math_node(ng, "MULTIPLY", 10.3, -0.6, out_sock(stime, "Frame"), -0.028, frame=f_field)

    silk_grp = add_node(ng, "GeometryNodeGroup", 11.2, 0.6, label="SilkSplineField", frame=f_field)
    silk_grp.node_tree = sub_silk
    ng.links.new(out_sock(real, "Geometry"), in_sock(silk_grp, "Curves"))
    ng.links.new(out_sock(orig_fin, sock_type="VECTOR"), in_sock(silk_grp, "OriginPos"))
    ng.links.new(tp_vec, in_sock(silk_grp, "TargetPos"))
    ng.links.new(ar_vec, in_sock(silk_grp, "ArchVec"))
    ng.links.new(sw_vec, in_sock(silk_grp, "WhipVec"))
    in_sock(silk_grp, "NoiseScale").default_value = 0.26
    in_sock(silk_grp, "NoiseAmp").default_value = 0.85
    ng.links.new(out_sock(t_drift), in_sock(silk_grp, "TimeDrift"))

    sep_t = add_node(ng, "ShaderNodeSeparateXYZ", 10.4, 2.8, frame=f_mesh)
    ng.links.new(tp_vec, in_sock(sep_t, "Vector"))
    map_st = add_node(ng, "ShaderNodeMapRange", 11.2, 2.8, label="LeftToRightWave", frame=f_mesh)
    map_st.clamp = True
    ng.links.new(out_sock(sep_t, "X"), in_sock(map_st, "Value"))
    in_sock(map_st, "From Min").default_value = -2.15
    in_sock(map_st, "From Max").default_value = 2.15
    in_sock(map_st, "To Min").default_value = 0.0
    in_sock(map_st, "To Max").default_value = 5.0

    jit_st = math_node(ng, "MULTIPLY", 11.2, 4.4, sd_val, 1.5, frame=f_mesh)
    start_f = math_node(ng, "ADD", 12.0, 2.8, out_sock(map_st, "Result"), out_sock(jit_st), frame=f_mesh)

    map_rad = add_node(ng, "ShaderNodeMapRange", 12.0, 4.2, label="MicroFiberRadius", frame=f_mesh)
    map_rad.clamp = True
    ng.links.new(sd_val, in_sock(map_rad, "Value"))
    in_sock(map_rad, "From Min").default_value = 0.0
    in_sock(map_rad, "From Max").default_value = 1.0
    in_sock(map_rad, "To Min").default_value = 0.00072
    in_sock(map_rad, "To Max").default_value = 0.00182

    prof_grp = add_node(ng, "GeometryNodeGroup", 12.8, 0.6, label="OpticalFiberProfile", frame=f_mesh)
    prof_grp.node_tree = sub_prof
    ng.links.new(out_sock(silk_grp, "Curves"), in_sock(prof_grp, "Curves"))
    ng.links.new(out_sock(stime, "Frame"), in_sock(prof_grp, "Frame"))
    ng.links.new(out_sock(start_f), in_sock(prof_grp, "StartFrame"))
    in_sock(prof_grp, "HeadDuration").default_value = 19.5
    in_sock(prof_grp, "TailLag").default_value = 4.2
    in_sock(prof_grp, "TailDuration").default_value = 16.8
    ng.links.new(out_sock(map_rad, "Result"), in_sock(prof_grp, "BaseRadius"))
    in_sock(prof_grp, "CutoffFrame").default_value = 34.0

    smat = add_node(ng, "GeometryNodeSetMaterial", 13.8, 0.4, frame=f_mesh)
    ng.links.new(out_sock(prof_grp, "Mesh"), in_sock(smat, "Geometry"))
    in_sock(smat, "Material").default_value = mat_fibers
    ng.links.new(out_sock(smat, "Geometry"), in_sock(gout, "Geometry"))
    return ng


def build_gn_radial_gossamer_burst(
    seamless_obj: bpy.types.Object,
    sub_silk: bpy.types.NodeTree,
    sub_prof: bpy.types.NodeTree,
    mat_fibers: bpy.types.Material,
) -> bpy.types.NodeTree:
    """
    Main Geometry NodeTree #2 (~1,600 Ultra-Wide Frustum-Breaking Boomerang Silk Filaments):
    Sweeps across 24 uniform 360-degree streams far beyond all 4 edges of the camera frustum (X up to +-8.6m,
    Z up to +-5.6m, foreground Y down to -4.6m) and whips back inward from off-screen to converge onto the CVN logo!
    """
    ng = bpy.data.node_groups.new("GN_CVN_Radial_Gossamer_Burst", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_seed = add_frame(ng, "1. ~1,600 Full-360 Frustum-Overshoot Anchors")
    f_kin = add_frame(ng, "2. Off-Screen Boomerang Sweep & Inward Logo Convergence")

    gout = add_node(ng, "NodeGroupOutput", 14.4, 0)

    obj_info = add_node(ng, "GeometryNodeObjectInfo", 0, 0, label="LogoConvergenceTarget", frame=f_seed)
    in_sock(obj_info, "Object").default_value = seamless_obj

    dist = add_node(ng, "GeometryNodeDistributePointsOnFaces", 1.0, 0, label="1600OvershootAnchors", frame=f_seed)
    ng.links.new(out_sock(obj_info, "Geometry"), in_sock(dist, "Mesh"))
    in_sock(dist, "Density").default_value = 450.0
    in_sock(dist, "Seed").default_value = 4099

    u_line = add_node(ng, "GeometryNodeCurvePrimitiveLine", 0, 1.6, frame=f_seed)
    in_sock(u_line, "Start").default_value = (0.0, 0.0, 0.0)
    in_sock(u_line, "End").default_value = (0.0, 0.0, 1.0)
    resamp = add_node(ng, "GeometryNodeResampleCurve", 1.0, 1.6, frame=f_seed)
    ng.links.new(out_sock(u_line, "Curve"), in_sock(resamp, "Curve"))
    in_sock(resamp, "Count").default_value = 20

    iop = add_node(ng, "GeometryNodeInstanceOnPoints", 2.1, 0.4, frame=f_seed)
    ng.links.new(out_sock(dist, "Points"), in_sock(iop, "Points"))
    ng.links.new(out_sock(resamp, "Curve"), in_sock(iop, "Instance"))

    pos_inst = add_node(ng, "GeometryNodeInputPosition", 2.1, 1.5, frame=f_seed)
    st_tp = add_node(ng, "GeometryNodeStoreNamedAttribute", 3.1, 0.4, label="StoreLogoTargetPos", frame=f_seed)
    st_tp.data_type = "FLOAT_VECTOR"
    st_tp.domain = "INSTANCE"
    ng.links.new(out_sock(iop, "Instances"), in_sock(st_tp, "Geometry"))
    in_sock(st_tp, "Name").default_value = ATTR_TARGET_POS
    ng.links.new(out_sock(pos_inst, "Position"), in_sock(st_tp, "Value", "VECTOR"))

    # Azimuth-coherent 58-degree wide overshoot spiral (Z boosted 4.2x for rich top/bottom frustum breakout, ZERO cross-glyph web!)
    sep_gp = add_node(ng, "ShaderNodeSeparateXYZ", 2.1, 2.6, frame=f_seed)
    ng.links.new(out_sock(pos_inst, "Position"), in_sock(sep_gp, "Vector"))
    gz_boost = math_node(ng, "MULTIPLY", 2.9, 3.0, out_sock(sep_gp, "Z"), 4.20, frame=f_seed)
    comb_gaz = add_node(ng, "ShaderNodeCombineXYZ", 3.6, 2.6, frame=f_seed)
    ng.links.new(out_sock(sep_gp, "X"), in_sock(comb_gaz, "X"))
    ng.links.new(out_sock(gz_boost), in_sock(comb_gaz, "Z"))
    gaz_norm = vmath_node(ng, "NORMALIZE", 4.3, 2.6, out_sock(comb_gaz), label="WideAzimuthUnit", frame=f_seed)
    sep_gaz = add_node(ng, "ShaderNodeSeparateXYZ", 5.0, 2.6, frame=f_seed)
    ng.links.new(out_sock(gaz_norm, sock_type="VECTOR"), in_sock(sep_gaz, "Vector"))
    gnx = out_sock(sep_gaz, "X")
    gnz = out_sock(sep_gaz, "Z")

    # 58-degree spiral rotation (cos58=0.5299, sin58=0.8480) -> sweeps deep beyond top/bottom/left/right camera borders!
    gnx_c = math_node(ng, "MULTIPLY", 5.6, 2.0, gnx, 0.5299, frame=f_seed)
    gnz_s = math_node(ng, "MULTIPLY", 5.6, 2.6, gnz, 0.8480, frame=f_seed)
    ca = math_node(ng, "SUBTRACT", 6.2, 2.2, out_sock(gnx_c), out_sock(gnz_s), frame=f_seed)

    gnx_s = math_node(ng, "MULTIPLY", 5.6, 3.2, gnx, 0.8480, frame=f_seed)
    gnz_c = math_node(ng, "MULTIPLY", 5.6, 3.8, gnz, 0.5299, frame=f_seed)
    sa = math_node(ng, "ADD", 6.2, 3.5, out_sock(gnx_s), out_sock(gnz_c), frame=f_seed)

    rnd_r = add_node(ng, "FunctionNodeRandomValue", 5.6, 4.5, label="ExtremeOvershootRadius", frame=f_seed)
    rnd_r.data_type = "FLOAT"
    in_sock(rnd_r, "Min", "VALUE").default_value = 3.80
    in_sock(rnd_r, "Max", "VALUE").default_value = 6.85
    in_sock(rnd_r, "Seed", "INT").default_value = 515

    ax_x = math_node(ng, "MULTIPLY", 6.8, 2.2, out_sock(ca), out_sock(rnd_r, "Value", "VALUE"), frame=f_seed)
    ax_xw = math_node(ng, "MULTIPLY", 7.3, 2.2, out_sock(ax_x), 1.15, frame=f_seed)
    ax_z_raw = math_node(ng, "MULTIPLY", 6.8, 3.3, out_sock(sa), out_sock(rnd_r, "Value", "VALUE"), frame=f_seed)
    ax_z = math_node(ng, "MULTIPLY", 7.3, 3.3, out_sock(ax_z_raw), 0.76, frame=f_seed)

    rnd_y = add_node(ng, "FunctionNodeRandomValue", 6.5, 4.5, frame=f_seed)
    rnd_y.data_type = "FLOAT"
    in_sock(rnd_y, "Min", "VALUE").default_value = -4.40
    in_sock(rnd_y, "Max", "VALUE").default_value = -1.65
    in_sock(rnd_y, "Seed", "INT").default_value = 818

    rnd_gsp = add_node(ng, "FunctionNodeRandomValue", 7.2, 4.5, frame=f_seed)
    rnd_gsp.data_type = "FLOAT_VECTOR"
    in_sock(rnd_gsp, "Min", "VECTOR").default_value = (-0.55, -0.30, -0.45)
    in_sock(rnd_gsp, "Max", "VECTOR").default_value = (0.55, 0.30, 0.45)
    in_sock(rnd_gsp, "Seed", "INT").default_value = 829

    comb_ar_raw = add_node(ng, "ShaderNodeCombineXYZ", 7.8, 2.8, frame=f_seed)
    ng.links.new(out_sock(ax_xw), in_sock(comb_ar_raw, "X"))
    ng.links.new(out_sock(rnd_y, "Value", "VALUE"), in_sock(comb_ar_raw, "Y"))
    ng.links.new(out_sock(ax_z), in_sock(comb_ar_raw, "Z"))
    comb_ar = vmath_node(ng, "ADD", 8.3, 2.8, out_sock(comb_ar_raw), out_sock(rnd_gsp, "Value", "VECTOR"), frame=f_seed)

    st_ar = add_node(ng, "GeometryNodeStoreNamedAttribute", 4.4, 0.4, label="StoreWideOvershootArch", frame=f_seed)
    st_ar.data_type = "FLOAT_VECTOR"
    st_ar.domain = "INSTANCE"
    ng.links.new(out_sock(st_tp, "Geometry"), in_sock(st_ar, "Geometry"))
    in_sock(st_ar, "Name").default_value = ATTR_FIBER_ARCH
    ng.links.new(out_sock(comb_ar, sock_type="VECTOR"), in_sock(st_ar, "Value", "VECTOR"))

    wh_x = math_node(ng, "MULTIPLY", 6.8, 5.4, out_sock(sa), -3.20, frame=f_seed)
    wh_z = math_node(ng, "MULTIPLY", 6.8, 6.1, out_sock(ca), 2.15, frame=f_seed)
    comb_wh = add_node(ng, "ShaderNodeCombineXYZ", 7.6, 5.7, frame=f_seed)
    ng.links.new(out_sock(wh_x), in_sock(comb_wh, "X"))
    in_sock(comb_wh, "Y").default_value = 0.65
    ng.links.new(out_sock(wh_z), in_sock(comb_wh, "Z"))

    st_sw = add_node(ng, "GeometryNodeStoreNamedAttribute", 5.8, 0.4, label="StoreWideWhipVec", frame=f_seed)
    st_sw.data_type = "FLOAT_VECTOR"
    st_sw.domain = "INSTANCE"
    ng.links.new(out_sock(st_ar, "Geometry"), in_sock(st_sw, "Geometry"))
    in_sock(st_sw, "Name").default_value = ATTR_FIBER_SWIRL
    ng.links.new(out_sock(comb_wh), in_sock(st_sw, "Value", "VECTOR"))

    rnd_sd = add_node(ng, "FunctionNodeRandomValue", 7.6, 1.6, frame=f_seed)
    rnd_sd.data_type = "FLOAT"
    in_sock(rnd_sd, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_sd, "Max", "VALUE").default_value = 1.0
    in_sock(rnd_sd, "Seed", "INT").default_value = 991

    st_sd = add_node(ng, "GeometryNodeStoreNamedAttribute", 7.4, 0.4, frame=f_seed)
    st_sd.data_type = "FLOAT"
    st_sd.domain = "INSTANCE"
    ng.links.new(out_sock(st_sw, "Geometry"), in_sock(st_sd, "Geometry"))
    in_sock(st_sd, "Name").default_value = ATTR_FIBER_SEED
    ng.links.new(out_sock(rnd_sd, "Value", "VALUE"), in_sock(st_sd, "Value", "VALUE"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 8.6, 0.4, frame=f_seed)
    ng.links.new(out_sock(st_sd, "Geometry"), in_sock(real, "Geometry"))

    rd_tp = add_node(ng, "GeometryNodeInputNamedAttribute", 8.8, 1.8, frame=f_kin)
    rd_tp.data_type = "FLOAT_VECTOR"
    in_sock(rd_tp, "Name").default_value = ATTR_TARGET_POS
    tp_vec = out_sock(rd_tp, "Attribute", "VECTOR")

    rd_ar = add_node(ng, "GeometryNodeInputNamedAttribute", 8.8, 2.9, frame=f_kin)
    rd_ar.data_type = "FLOAT_VECTOR"
    in_sock(rd_ar, "Name").default_value = ATTR_FIBER_ARCH
    ar_vec = out_sock(rd_ar, "Attribute", "VECTOR")

    rd_sw = add_node(ng, "GeometryNodeInputNamedAttribute", 8.8, 4.0, frame=f_kin)
    rd_sw.data_type = "FLOAT_VECTOR"
    in_sock(rd_sw, "Name").default_value = ATTR_FIBER_SWIRL
    sw_vec = out_sock(rd_sw, "Attribute", "VECTOR")

    rd_sd = add_node(ng, "GeometryNodeInputNamedAttribute", 8.8, 5.1, frame=f_kin)
    rd_sd.data_type = "FLOAT"
    in_sock(rd_sd, "Name").default_value = ATTR_FIBER_SEED
    sd_val = out_sock(rd_sd, "Attribute", "VALUE")

    orig_v = vmath_node(ng, "ADD", 9.8, 0.8, (0.0, 1.35, 0.0), (0.0, 0.0, 0.0), frame=f_kin)

    stime = add_node(ng, "GeometryNodeInputSceneTime", 9.8, -0.6, frame=f_kin)
    t_dr = math_node(ng, "MULTIPLY", 10.4, -0.6, out_sock(stime, "Frame"), -0.030, frame=f_kin)

    silk_grp = add_node(ng, "GeometryNodeGroup", 10.8, 0.4, label="GossamerSilkField", frame=f_kin)
    silk_grp.node_tree = sub_silk
    ng.links.new(out_sock(real, "Geometry"), in_sock(silk_grp, "Curves"))
    ng.links.new(out_sock(orig_v, sock_type="VECTOR"), in_sock(silk_grp, "OriginPos"))
    ng.links.new(tp_vec, in_sock(silk_grp, "TargetPos"))
    ng.links.new(ar_vec, in_sock(silk_grp, "ArchVec"))
    ng.links.new(sw_vec, in_sock(silk_grp, "WhipVec"))
    in_sock(silk_grp, "NoiseScale").default_value = 0.24
    in_sock(silk_grp, "NoiseAmp").default_value = 0.92
    ng.links.new(out_sock(t_dr), in_sock(silk_grp, "TimeDrift"))

    sep_gt = add_node(ng, "ShaderNodeSeparateXYZ", 10.0, 2.6, frame=f_kin)
    ng.links.new(tp_vec, in_sock(sep_gt, "Vector"))
    map_gst = add_node(ng, "ShaderNodeMapRange", 10.6, 2.6, label="SyncedLeftToRightWave", frame=f_kin)
    map_gst.clamp = True
    ng.links.new(out_sock(sep_gt, "X"), in_sock(map_gst, "Value"))
    in_sock(map_gst, "From Min").default_value = -2.15
    in_sock(map_gst, "From Max").default_value = 2.15
    in_sock(map_gst, "To Min").default_value = 0.0
    in_sock(map_gst, "To Max").default_value = 5.0

    jit_gst = math_node(ng, "MULTIPLY", 10.6, 4.0, sd_val, 1.6, frame=f_kin)
    st_f = math_node(ng, "ADD", 11.2, 2.6, out_sock(map_gst, "Result"), out_sock(jit_gst), frame=f_kin)

    map_r = add_node(ng, "ShaderNodeMapRange", 11.2, 3.8, frame=f_kin)
    map_r.clamp = True
    ng.links.new(sd_val, in_sock(map_r, "Value"))
    in_sock(map_r, "From Min").default_value = 0.0
    in_sock(map_r, "From Max").default_value = 1.0
    in_sock(map_r, "To Min").default_value = 0.00060
    in_sock(map_r, "To Max").default_value = 0.00160

    prof_grp = add_node(ng, "GeometryNodeGroup", 12.0, 0.4, label="GossamerProfile", frame=f_kin)
    prof_grp.node_tree = sub_prof
    ng.links.new(out_sock(silk_grp, "Curves"), in_sock(prof_grp, "Curves"))
    ng.links.new(out_sock(stime, "Frame"), in_sock(prof_grp, "Frame"))
    ng.links.new(out_sock(st_f), in_sock(prof_grp, "StartFrame"))
    in_sock(prof_grp, "HeadDuration").default_value = 20.0
    in_sock(prof_grp, "TailLag").default_value = 4.2
    in_sock(prof_grp, "TailDuration").default_value = 17.2
    ng.links.new(out_sock(map_r, "Result"), in_sock(prof_grp, "BaseRadius"))
    in_sock(prof_grp, "CutoffFrame").default_value = 34.0

    smat = add_node(ng, "GeometryNodeSetMaterial", 13.2, 0.4, frame=f_kin)
    ng.links.new(out_sock(prof_grp, "Mesh"), in_sock(smat, "Geometry"))
    in_sock(smat, "Material").default_value = mat_fibers
    ng.links.new(out_sock(smat, "Geometry"), in_sock(gout, "Geometry"))
    return ng


def build_gn_crystalline_sparkles(mat_sparkles: bpy.types.Material) -> bpy.types.NodeTree:
    """Main Geometry NodeTree #3: 750 Background-Layered Crystalline Micro-Sparkle Light Particles (behind logo Y>=0.24 so 0 specks ever occlude #00AC7C letter faces!)."""
    ng = bpy.data.node_groups.new("GN_CVN_Crystalline_Sparkles", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_sp = add_frame(ng, "750 Background-Layered Crystalline Micro-Sparkle Particles")
    gout = add_node(ng, "NodeGroupOutput", 11.5, 0)

    line = add_node(ng, "GeometryNodeCurvePrimitiveLine", 0, 0, frame=f_sp)
    pts = add_node(ng, "GeometryNodeCurveToPoints", 1.0, 0, frame=f_sp)
    ng.links.new(out_sock(line, "Curve"), in_sock(pts, "Curve"))
    in_sock(pts, "Count").default_value = 900

    stime = add_node(ng, "GeometryNodeInputSceneTime", 1.0, 1.5, frame=f_sp)
    rnd_st = add_node(ng, "FunctionNodeRandomValue", 1.0, 2.6, frame=f_sp)
    rnd_st.data_type = "FLOAT"
    in_sock(rnd_st, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_st, "Max", "VALUE").default_value = 5.5
    in_sock(rnd_st, "Seed", "INT").default_value = 1204

    age = math_node(ng, "SUBTRACT", 2.1, 1.8, out_sock(stime, "Frame"), out_sock(rnd_st, "Value", "VALUE"), frame=f_sp)
    life = math_node(ng, "DIVIDE", 3.0, 1.8, out_sock(age), 26.5, clamp=True, label="ParticleLife", frame=f_sp)
    l_sh = math_node(ng, "POWER", 3.9, 1.8, out_sock(life), 0.76, clamp=True, frame=f_sp)
    l_arch_pi = math_node(ng, "MULTIPLY", 4.7, 1.8, out_sock(l_sh), math.pi, frame=f_sp)
    exp_r = math_node(ng, "SINE", 5.5, 1.8, out_sock(l_arch_pi), clamp=True, label="ExpandThenConverge", frame=f_sp)

    # Wide frustum-spanning sparkle field behind 3D Hero Logo plane (Y >= +0.28m) expanding out and converging back inward!
    rnd_dir = add_node(ng, "FunctionNodeRandomValue", 3.0, 3.2, frame=f_sp)
    rnd_dir.data_type = "FLOAT_VECTOR"
    in_sock(rnd_dir, "Min", "VECTOR").default_value = (-5.60, 0.28, -3.30)
    in_sock(rnd_dir, "Max", "VECTOR").default_value = (5.60, 1.65, 3.30)
    in_sock(rnd_dir, "Seed", "INT").default_value = 2048

    base_v = vmath_node(ng, "SCALE", 6.3, 2.6, out_sock(rnd_dir, "Value", "VECTOR"), scale=out_sock(exp_r), frame=f_sp)
    p_fin = vmath_node(ng, "ADD", 8.0, 2.2, out_sock(base_v, sock_type="VECTOR"), (0.0, 0.26, 0.0), frame=f_sp)

    set_p = add_node(ng, "GeometryNodeSetPosition", 5.5, 0.2, frame=f_sp)
    ng.links.new(out_sock(pts, "Points"), in_sock(set_p, "Geometry"))
    ng.links.new(out_sock(p_fin, sock_type="VECTOR"), in_sock(set_p, "Position"))

    l_pi = math_node(ng, "MULTIPLY", 6.5, 1.0, out_sock(life), math.pi, frame=f_sp)
    twk = math_node(ng, "SINE", 7.3, 1.0, out_sock(l_pi), clamp=True, frame=f_sp)

    rnd_sz = add_node(ng, "FunctionNodeRandomValue", 6.5, -0.8, frame=f_sp)
    rnd_sz.data_type = "FLOAT"
    in_sock(rnd_sz, "Min", "VALUE").default_value = 0.0014
    in_sock(rnd_sz, "Max", "VALUE").default_value = 0.0040
    in_sock(rnd_sz, "Seed", "INT").default_value = 4096

    sc_f = math_node(ng, "MULTIPLY", 8.1, 0.8, out_sock(twk), out_sock(rnd_sz, "Value", "VALUE"), frame=f_sp)
    comb_sc = add_node(ng, "ShaderNodeCombineXYZ", 8.8, 0.8, frame=f_sp)
    for ax in ("X", "Y", "Z"):
        ng.links.new(out_sock(sc_f), in_sock(comb_sc, ax))

    ico = add_node(ng, "GeometryNodeMeshIcoSphere", 7.6, -1.0, frame=f_sp)
    in_sock(ico, "Radius").default_value = 1.0
    in_sock(ico, "Subdivisions").default_value = 1

    iop = add_node(ng, "GeometryNodeInstanceOnPoints", 8.8, -0.2, frame=f_sp)
    ng.links.new(out_sock(set_p, "Geometry"), in_sock(iop, "Points"))
    ng.links.new(out_sock(ico, "Mesh"), in_sock(iop, "Instance"))

    sci = add_node(ng, "GeometryNodeScaleInstances", 9.5, -0.2, frame=f_sp)
    ng.links.new(out_sock(iop, "Instances"), in_sock(sci, "Instances"))
    ng.links.new(out_sock(comb_sc), in_sock(sci, "Scale"))

    rnd_col = add_node(ng, "FunctionNodeRandomValue", 8.8, 2.0, frame=f_sp)
    rnd_col.data_type = "FLOAT"
    in_sock(rnd_col, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_col, "Max", "VALUE").default_value = 1.0
    in_sock(rnd_col, "Seed", "INT").default_value = 7717

    st_sd = add_node(ng, "GeometryNodeStoreNamedAttribute", 10.1, -0.2, frame=f_sp)
    st_sd.data_type = "FLOAT"
    st_sd.domain = "INSTANCE"
    ng.links.new(out_sock(sci, "Instances"), in_sock(st_sd, "Geometry"))
    in_sock(st_sd, "Name").default_value = ATTR_SPARK_SEED
    ng.links.new(out_sock(rnd_col, "Value", "VALUE"), in_sock(st_sd, "Value", "VALUE"))

    st_al = add_node(ng, "GeometryNodeStoreNamedAttribute", 10.6, -0.2, frame=f_sp)
    st_al.data_type = "FLOAT"
    st_al.domain = "INSTANCE"
    ng.links.new(out_sock(st_sd, "Geometry"), in_sock(st_al, "Geometry"))
    in_sock(st_al, "Name").default_value = ATTR_SPARK_ALPHA
    ng.links.new(out_sock(twk), in_sock(st_al, "Value", "VALUE"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 10.9, 1.0, frame=f_sp)
    ng.links.new(out_sock(st_al, "Geometry"), in_sock(real, "Geometry"))

    smat = add_node(ng, "GeometryNodeSetMaterial", 11.1, 2.0, frame=f_sp)
    ng.links.new(out_sock(real, "Geometry"), in_sock(smat, "Geometry"))
    in_sock(smat, "Material").default_value = mat_sparkles

    is_done = add_node(ng, "FunctionNodeCompare", 10.1, -1.6, frame=f_sp)
    is_done.data_type = "FLOAT"
    is_done.operation = "GREATER_EQUAL"
    ng.links.new(out_sock(stime, "Frame"), in_sock(is_done, "A", "VALUE"))
    in_sock(is_done, "B", "VALUE").default_value = 34.0

    sw = add_node(ng, "GeometryNodeSwitch", 11.2, -0.2, frame=f_sp)
    sw.input_type = "GEOMETRY"
    ng.links.new(out_sock(is_done, "Result"), in_sock(sw, "Switch"))
    ng.links.new(out_sock(smat, "Geometry"), in_sock(sw, "False", "GEOMETRY"))
    ng.links.new(out_sock(sw, "Output", "GEOMETRY"), in_sock(gout, "Geometry"))
    return ng


def build_gn_crystalline_materialization(
    sub_ease: bpy.types.NodeTree,
    sub_refl: bpy.types.NodeTree,
) -> bpy.types.NodeTree:
    """
    Main Geometry NodeTree #4: Smooth Crystalline Materialization of 3D CVN Glyphs.
    Zero topology switch -> 100% invariant vertex indices across F01..F90 (eliminates F32 motion-blur glitch!).
    Glyphs remain invisible (Scale=0) until fibers converge, then emerge at 82%->100% full scale bathed in
    pure white-emerald radiance (zero miniature dark-green specks!).
    """
    ng = bpy.data.node_groups.new("GN_CVN_3D_Crystalline_Materialize", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_split = add_frame(ng, "1. Intact Glyph Islands & Centroids")
    f_kin = add_frame(ng, "2. Full-Proportion Radiant Materialization (Zero Miniature Specks)")
    f_lock = add_frame(ng, "3. Invariant-Topology Realization & Floor Reflection")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_split)
    gout = add_node(ng, "NodeGroupOutput", 13.0, 0)

    isl = add_node(ng, "GeometryNodeInputMeshIsland", 0, 1.2, frame=f_split)
    spl = add_node(ng, "GeometryNodeSplitToInstances", 1, 0.2, frame=f_split)
    ng.links.new(out_sock(gin, "Geometry"), in_sock(spl, "Geometry"))
    ng.links.new(out_sock(isl, "Island Index"), in_sock(spl, "Group ID"))

    bnd = add_node(ng, "GeometryNodeInputInstanceBounds", 1, 1.8, frame=f_split)
    c_add = vmath_node(ng, "ADD", 2, 1.8, out_sock(bnd, "Min"), out_sock(bnd, "Max"), frame=f_split)
    cent = vmath_node(ng, "SCALE", 3, 1.8, out_sock(c_add, sock_type="VECTOR"), scale=0.5, label="GlyphCentroid", frame=f_split)

    sep_c = add_node(ng, "ShaderNodeSeparateXYZ", 4, 2.2, frame=f_kin)
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(sep_c, "Vector"))
    map_x = add_node(ng, "ShaderNodeMapRange", 5, 2.2, label="ConvergenceWaveStart", frame=f_kin)
    map_x.clamp = True
    ng.links.new(out_sock(sep_c, "X"), in_sock(map_x, "Value"))
    in_sock(map_x, "From Min").default_value = -2.15
    in_sock(map_x, "From Max").default_value = 2.15
    in_sock(map_x, "To Min").default_value = 19.8
    in_sock(map_x, "To Max").default_value = 24.8

    stime = add_node(ng, "GeometryNodeInputSceneTime", 5, 1.0, frame=f_kin)
    ease_grp = add_node(ng, "GeometryNodeGroup", 6.5, 1.6, label="CrystalMaterializeEase", frame=f_kin)
    ease_grp.node_tree = sub_ease
    ng.links.new(out_sock(stime, "Frame"), in_sock(ease_grp, "Frame"))
    ng.links.new(out_sock(map_x, "Result"), in_sock(ease_grp, "StartFrame"))
    in_sock(ease_grp, "Duration").default_value = 8.5

    tr_vec = vmath_node(ng, "SCALE", 7.8, 2.8, (0.0, 0.32, 0.015), scale=out_sock(ease_grp, "Remaining"), frame=f_kin)

    rnd_rot = add_node(ng, "FunctionNodeRandomValue", 6.5, 4.0, label="SubtleCrystalTilt", frame=f_kin)
    rnd_rot.data_type = "FLOAT_VECTOR"
    in_sock(rnd_rot, "Min", "VECTOR").default_value = (-0.12, -0.18, -0.08)
    in_sock(rnd_rot, "Max", "VECTOR").default_value = (0.12, 0.18, 0.08)
    in_sock(rnd_rot, "Seed", "INT").default_value = 256
    rot_vec = vmath_node(ng, "SCALE", 7.8, 4.0, out_sock(rnd_rot, "Value", "VECTOR"), scale=out_sock(ease_grp, "Remaining"), frame=f_kin)
    eul2rot = add_node(ng, "FunctionNodeEulerToRotation", 8.5, 4.0, frame=f_kin)
    ng.links.new(out_sock(rot_vec, sock_type="VECTOR"), in_sock(eul2rot, "Euler"))

    # Active gate: 0.0 before StartFrame; jumps directly to graceful 0.80 -> 1.00 crystal expansion once active!
    vis_gate = math_node(ng, "GREATER_THAN", 7.2, 0.6, out_sock(ease_grp, "Progress"), 0.005, frame=f_kin)
    sc_18 = math_node(ng, "MULTIPLY", 7.2, 1.4, out_sock(ease_grp, "Progress"), 0.20, frame=f_kin)
    sc_base = math_node(ng, "ADD", 7.9, 1.4, 0.80, out_sock(sc_18), frame=f_kin)
    sc_fin = math_node(ng, "MULTIPLY", 8.5, 0.8, out_sock(vis_gate), out_sock(sc_base), frame=f_kin)

    comb_sc = add_node(ng, "ShaderNodeCombineXYZ", 9.0, 0.8, frame=f_kin)
    for ax in ("X", "Y", "Z"):
        ng.links.new(out_sock(sc_fin), in_sock(comb_sc, ax))

    n_sci = add_node(ng, "GeometryNodeScaleInstances", 9.5, 0.0, frame=f_kin)
    ng.links.new(out_sock(spl, "Instances"), in_sock(n_sci, "Instances"))
    ng.links.new(out_sock(comb_sc), in_sock(n_sci, "Scale"))
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(n_sci, "Center"))

    n_roti = add_node(ng, "GeometryNodeRotateInstances", 10.2, 0.0, frame=f_kin)
    ng.links.new(out_sock(n_sci, "Instances"), in_sock(n_roti, "Instances"))
    ng.links.new(out_sock(eul2rot, "Rotation"), in_sock(n_roti, "Rotation"))
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(n_roti, "Pivot Point"))

    n_tri = add_node(ng, "GeometryNodeTranslateInstances", 10.9, 0.0, frame=f_kin)
    ng.links.new(out_sock(n_roti, "Instances"), in_sock(n_tri, "Instances"))
    ng.links.new(out_sock(tr_vec, sock_type="VECTOR"), in_sock(n_tri, "Translation"))
    in_sock(n_tri, "Local Space").default_value = False

    st_p_fly = add_node(ng, "GeometryNodeStoreNamedAttribute", 11.5, 0.0, label="StoreCrystalFlash", frame=f_lock)
    st_p_fly.data_type = "FLOAT"
    st_p_fly.domain = "INSTANCE"
    ng.links.new(out_sock(n_tri, "Instances"), in_sock(st_p_fly, "Geometry"))
    in_sock(st_p_fly, "Name").default_value = ATTR_SNAP_PULSE
    ng.links.new(out_sock(ease_grp, "SnapPulse"), in_sock(st_p_fly, "Value", "VALUE"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 12.0, 0.0, frame=f_lock)
    ng.links.new(out_sock(st_p_fly, "Geometry"), in_sock(real, "Geometry"))

    refl_grp = add_node(ng, "GeometryNodeGroup", 12.5, 0.0, label="FloorReflection", frame=f_lock)
    refl_grp.node_tree = sub_refl
    ng.links.new(out_sock(real, "Geometry"), in_sock(refl_grp, "Geometry"))
    in_sock(refl_grp, "FloorZ").default_value = -0.50

    ng.links.new(out_sock(refl_grp, "Geometry"), in_sock(gout, "Geometry"))
    return ng


# ==============================================================================
# 3. Procedural Shader Node-Trees (Tint-Absorbing + HDR Additive Laser Shader)
# ==============================================================================

def build_sh_sub_diagonal_sweep() -> bpy.types.NodeTree:
    """Shader Sub-NodeGroup: Crisp diagonal glossy light-sweep band."""
    ng = bpy.data.node_groups.new("SH_Sub_DiagonalLightSweep", "ShaderNodeTree")
    ng.interface.new_socket(name="WorldPos", in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket(name="SweepCenter", in_out="INPUT", socket_type="NodeSocketFloat")
    s_w = ng.interface.new_socket(name="BandWidth", in_out="INPUT", socket_type="NodeSocketFloat")
    s_w.default_value = 0.28
    ng.interface.new_socket(name="SweepMask", in_out="OUTPUT", socket_type="NodeSocketFloat")

    f_sw = add_frame(ng, "Diagonal Light Sweep Projector")
    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_sw)
    gout = add_node(ng, "NodeGroupOutput", 6, 0)

    dot = vmath_node(ng, "DOT_PRODUCT", 1, 0, out_sock(gin, "WorldPos"), (0.84, 0.0, -0.54), frame=f_sw)
    diff = math_node(ng, "SUBTRACT", 2, 0, out_sock(dot, "Value"), out_sock(gin, "SweepCenter"), frame=f_sw)
    adiff = math_node(ng, "ABSOLUTE", 3, 0, out_sock(diff), frame=f_sw)
    w_safe = math_node(ng, "MAXIMUM", 2, 1, out_sock(gin, "BandWidth"), 0.02, frame=f_sw)
    norm = math_node(ng, "DIVIDE", 4, 0, out_sock(adiff), out_sock(w_safe), clamp=True, frame=f_sw)
    inv = math_node(ng, "SUBTRACT", 4.8, 0, 1.0, out_sock(norm), clamp=True, frame=f_sw)
    shp = math_node(ng, "POWER", 5.4, 0, out_sock(inv), 3.0, clamp=True, label="CrispSweepPeak", frame=f_sw)

    ng.links.new(out_sock(shp), in_sock(gout, "SweepMask"))
    return ng


def _populate_emerald_logo_shader(
    nt: bpy.types.NodeTree,
    sh_sweep_sub: bpy.types.NodeTree,
    is_reflection: bool,
) -> None:
    """Deterministic color-accurate CVN #00AC7C 3D shader with luminous crystallization flash & glossy sweep."""
    nt.nodes.clear()
    f_geo = add_frame(nt, "1. Normal Bevel Separation & Light Sweep")
    f_shd = add_frame(nt, "2. Exact #00AC7C Brand Color, Crystal Flash & Specular Rim")

    geom = add_node(nt, "ShaderNodeNewGeometry", 0, 0, frame=f_geo)
    sep_n = add_node(nt, "ShaderNodeSeparateXYZ", 1, 0, frame=f_geo)
    nt.links.new(out_sock(geom, "Normal"), in_sock(sep_n, "Vector"))

    neg_ny = math_node(nt, "MULTIPLY", 2, 0, out_sock(sep_n, "Y"), -1.0, clamp=True, label="FrontFaceMask", frame=f_geo)
    bevel_zone = math_node(nt, "SUBTRACT", 3, 0, 1.0, out_sock(neg_ny), clamp=True, frame=f_geo)

    key_dot = vmath_node(nt, "DOT_PRODUCT", 2, 1.4, out_sock(geom, "Normal"), (-0.52, -0.50, 0.69), label="TopLeftKeyDot", frame=f_geo)
    side_shade = add_node(nt, "ShaderNodeMapRange", 3, 1.4, frame=f_geo)
    side_shade.clamp = True
    nt.links.new(out_sock(key_dot, "Value"), in_sock(side_shade, "Value"))
    in_sock(side_shade, "From Min").default_value = -0.6
    in_sock(side_shade, "From Max").default_value = 0.7
    in_sock(side_shade, "To Min").default_value = 0.0
    in_sock(side_shade, "To Max").default_value = 1.0

    mix_side = add_node(nt, "ShaderNodeMix", 4.0, 1.0, label="SideDepthGradient", frame=f_shd)
    mix_side.data_type = "RGBA"
    nt.links.new(out_sock(side_shade, "Result"), in_sock(mix_side, "Factor"))
    in_sock(mix_side, "A", "RGBA").default_value = rgba_lin(BRAND_SIDE_DARK_SRGB)
    in_sock(mix_side, "B", "RGBA").default_value = rgba_lin(BRAND_SIDE_MID_SRGB)

    front_map = add_node(nt, "ShaderNodeMapRange", 4.0, -0.2, frame=f_shd)
    front_map.clamp = True
    nt.links.new(out_sock(neg_ny), in_sock(front_map, "Value"))
    in_sock(front_map, "From Min").default_value = 0.15
    in_sock(front_map, "From Max").default_value = 0.86
    in_sock(front_map, "To Min").default_value = 0.0
    in_sock(front_map, "To Max").default_value = 1.0

    mix_base = add_node(nt, "ShaderNodeMix", 5.2, 0.2, label="ExactBrandEmerald", frame=f_shd)
    mix_base.data_type = "RGBA"
    nt.links.new(out_sock(front_map, "Result"), in_sock(mix_base, "Factor"))
    nt.links.new(out_sock(mix_side, "Result", "RGBA"), in_sock(mix_base, "A", "RGBA"))
    in_sock(mix_base, "B", "RGBA").default_value = rgba_lin(BRAND_SRGB)

    rim_raw = math_node(nt, "MULTIPLY", 4.0, 2.3, out_sock(bevel_zone), out_sock(key_dot, "Value"), clamp=True, frame=f_geo)
    rim_shp = math_node(nt, "POWER", 4.8, 2.3, out_sock(rim_raw), 3.2, clamp=True, frame=f_geo)
    rim_gain = math_node(nt, "MULTIPLY", 5.5, 2.3, out_sock(rim_shp), 0.72, clamp=True, frame=f_geo)

    val_sw = add_node(nt, "ShaderNodeValue", 1.5, 3.2, label="AnimSweepCenter", frame=f_geo)
    for fr, v in [(1, -3.5), (29, -3.2), (62, 3.35), (120, 3.6)]:
        val_sw.outputs[0].default_value = v
        val_sw.outputs[0].keyframe_insert(data_path="default_value", frame=fr)

    sw_grp = add_node(nt, "ShaderNodeGroup", 3.0, 3.2, label="LightSweepBand", frame=f_geo)
    sw_grp.node_tree = sh_sweep_sub
    nt.links.new(out_sock(geom, "Position"), in_sock(sw_grp, "WorldPos"))
    nt.links.new(out_sock(val_sw), in_sock(sw_grp, "SweepCenter"))
    in_sock(sw_grp, "BandWidth").default_value = 0.28

    attr_pulse = add_node(nt, "ShaderNodeAttribute", 3.0, 4.4, label="ReadCrystalPulse", frame=f_geo)
    attr_pulse.attribute_name = ATTR_SNAP_PULSE

    sw_gain = math_node(nt, "MULTIPLY", 4.5, 3.2, out_sock(sw_grp, "SweepMask"), 0.75, frame=f_geo)
    pl_gain = math_node(nt, "MULTIPLY", 4.5, 4.4, out_sock(attr_pulse, "Fac"), 0.68, frame=f_geo)
    hi_1 = math_node(nt, "ADD", 5.5, 3.5, out_sock(sw_gain), out_sock(pl_gain), frame=f_geo)
    hi_tot = math_node(nt, "ADD", 6.3, 2.6, out_sock(hi_1), out_sock(rim_gain), clamp=True, frame=f_geo)
    hi_cap = math_node(nt, "MINIMUM", 7.0, 2.6, out_sock(hi_tot), 0.86, frame=f_geo)

    # Crystal birth tint is luminous aqua-emerald (#ACFFE0, R=172 < 252 -> zero white-saturation blowout!) while sweep is crisp #F2FFFA
    mix_hi_col = add_node(nt, "ShaderNodeMix", 7.0, 3.8, label="SweepWhiteVsCrystalAqua", frame=f_shd)
    mix_hi_col.data_type = "RGBA"
    nt.links.new(out_sock(attr_pulse, "Fac"), in_sock(mix_hi_col, "Factor"))
    in_sock(mix_hi_col, "A", "RGBA").default_value = rgba_lin(SWEEP_SPEC_SRGB)
    in_sock(mix_hi_col, "B", "RGBA").default_value = rgba_lin((156 / 255, 255 / 255, 218 / 255))

    mix_final = add_node(nt, "ShaderNodeMix", 7.8, 0.4, label="SpecularAndCrystalOverlay", frame=f_shd)
    mix_final.data_type = "RGBA"
    nt.links.new(out_sock(hi_cap), in_sock(mix_final, "Factor"))
    nt.links.new(out_sock(mix_base, "Result", "RGBA"), in_sock(mix_final, "A", "RGBA"))
    nt.links.new(out_sock(mix_hi_col, "Result", "RGBA"), in_sock(mix_final, "B", "RGBA"))

    em = add_node(nt, "ShaderNodeEmission", 9.4, 0.4, label="ColorAccurateSurface", frame=f_shd)
    nt.links.new(out_sock(mix_final, "Result", "RGBA"), in_sock(em, "Color"))
    sw_boost = math_node(nt, "MULTIPLY", 7.8, 1.8, out_sock(sw_grp, "SweepMask"), 0.26, frame=f_shd)
    pl_boost = math_node(nt, "MULTIPLY", 7.8, 3.2, out_sock(attr_pulse, "Fac"), 0.48, frame=f_shd)
    tot_boost = math_node(nt, "ADD", 8.5, 2.2, out_sock(sw_boost), out_sock(pl_boost), frame=f_shd)
    em_str = math_node(nt, "ADD", 9.0, 2.2, 1.0, out_sock(tot_boost), frame=f_shd)
    nt.links.new(out_sock(em_str), in_sock(em, "Strength"))

    mout = add_node(nt, "ShaderNodeOutputMaterial", 11.6, 0.4)
    if not is_reflection:
        nt.links.new(out_sock(em, "Emission"), in_sock(mout, "Surface"))
    else:
        sep_p = add_node(nt, "ShaderNodeSeparateXYZ", 8.2, 4.2, frame=f_shd)
        nt.links.new(out_sock(geom, "Position"), in_sock(sep_p, "Vector"))
        ref_fade = add_node(nt, "ShaderNodeMapRange", 9.2, 4.2, label="ReflectionDepthFade", frame=f_shd)
        ref_fade.clamp = True
        nt.links.new(out_sock(sep_p, "Z"), in_sock(ref_fade, "Value"))
        in_sock(ref_fade, "From Min").default_value = -0.80
        in_sock(ref_fade, "From Max").default_value = -0.50
        in_sock(ref_fade, "To Min").default_value = 0.0
        in_sock(ref_fade, "To Max").default_value = 0.16

        tr = add_node(nt, "ShaderNodeBsdfTransparent", 9.2, 3.0, frame=f_shd)
        mx = add_node(nt, "ShaderNodeMixShader", 10.5, 1.2, frame=f_shd)
        nt.links.new(out_sock(ref_fade, "Result"), in_sock(mx, "Factor"))
        nt.links.new(out_sock(tr, "BSDF"), mx.inputs[1])
        nt.links.new(out_sock(em, "Emission"), mx.inputs[2])
        nt.links.new(out_sock(mx, "Shader"), in_sock(mout, "Surface"))


def build_materials(
    sh_sweep_sub: bpy.types.NodeTree,
) -> tuple[
    bpy.types.Material,
    bpy.types.Material,
    bpy.types.Material,
    bpy.types.Material,
    bpy.types.Material,
    bpy.types.Material,
]:
    # 1. Opaque Solid Hero Logo Material
    mat_hero = bpy.data.materials.new("Mat_CVN_Emerald_3D_Hero")
    mat_hero.use_nodes = True
    mat_hero.surface_render_method = "DITHERED"
    _populate_emerald_logo_shader(mat_hero.node_tree, sh_sweep_sub, is_reflection=False)

    # 2. Blended Floor Reflection Material
    mat_refl = bpy.data.materials.new("Mat_CVN_Emerald_3D_FloorRefl")
    mat_refl.use_nodes = True
    mat_refl.surface_render_method = "BLENDED"
    _populate_emerald_logo_shader(mat_refl.node_tree, sh_sweep_sub, is_reflection=True)

    # 3. Alpha-Accurate Luminous Optical Silk Fiber Shader (MixShader guarantees 100% continuous straight/premult Alpha with zero core holes!):
    mat_fibers = bpy.data.materials.new("Mat_CVN_Luminous_Silk_Fibers")
    mat_fibers.use_nodes = True
    mat_fibers.surface_render_method = "BLENDED"
    ft = mat_fibers.node_tree
    ft.nodes.clear()
    f_fb = add_frame(ft, "Alpha-Accurate Multi-Tone Optical Silk & Laser Comet Shader")

    at_sd = add_node(ft, "ShaderNodeAttribute", 0, 0, label="FiberSeed", frame=f_fb)
    at_sd.attribute_name = ATTR_FIBER_SEED
    at_hg = add_node(ft, "ShaderNodeAttribute", 0, 1.4, label="LaserHeadGlow", frame=f_fb)
    at_hg.attribute_name = ATTR_HEAD_GLOW
    at_fa = add_node(ft, "ShaderNodeAttribute", 0, 2.8, label="FiberAlpha", frame=f_fb)
    at_fa.attribute_name = ATTR_FIBER_ALPHA
    lw = add_node(ft, "ShaderNodeLayerWeight", 0, 4.0, frame=f_fb)
    in_sock(lw, "Blend").default_value = 0.42

    # Rich jewel-emerald strand hierarchy: Deep Rich Jade (#005A3E) -> Brand Emerald (#00AC7C) -> Vivid Cyber Emerald (#00E29D)
    mx_body = add_node(ft, "ShaderNodeMix", 1.5, 0.2, label="DeepJadeToVividEmerald", frame=f_fb)
    mx_body.data_type = "RGBA"
    ft.links.new(out_sock(at_sd, "Fac"), in_sock(mx_body, "Factor"))
    in_sock(mx_body, "A", "RGBA").default_value = rgba_lin((0 / 255, 92 / 255, 63 / 255))
    in_sock(mx_body, "B", "RGBA").default_value = rgba_lin((0 / 255, 226 / 255, 158 / 255))

    core_f = math_node(ft, "POWER", 1.5, 3.8, out_sock(lw, "Facing"), 2.4, clamp=True, frame=f_fb)
    core_g = math_node(ft, "MULTIPLY", 2.3, 3.8, out_sock(core_f), 0.28, frame=f_fb)
    laser_m = math_node(ft, "MAXIMUM", 2.5, 1.4, out_sock(at_hg, "Fac"), out_sock(core_g), clamp=True, frame=f_fb)

    mx_laser = add_node(ft, "ShaderNodeMix", 3.4, 0.6, label="BodyToLaserWhiteHead", frame=f_fb)
    mx_laser.data_type = "RGBA"
    ft.links.new(out_sock(laser_m), in_sock(mx_laser, "Factor"))
    ft.links.new(out_sock(mx_body, "Result", "RGBA"), in_sock(mx_laser, "A", "RGBA"))
    in_sock(mx_laser, "B", "RGBA").default_value = rgba_lin((190 / 255, 255 / 255, 232 / 255))

    hg_pwr = math_node(ft, "MULTIPLY", 3.4, 2.0, out_sock(at_hg, "Fac"), 2.25, frame=f_fb)
    em_pwr = math_node(ft, "ADD", 4.3, 2.0, 1.16, out_sock(hg_pwr), frame=f_fb)

    em_f = add_node(ft, "ShaderNodeEmission", 5.2, 0.8, frame=f_fb)
    ft.links.new(out_sock(mx_laser, "Result", "RGBA"), in_sock(em_f, "Color"))
    ft.links.new(out_sock(em_pwr), in_sock(em_f, "Strength"))

    tr_f = add_node(ft, "ShaderNodeBsdfTransparent", 5.2, 2.4, frame=f_fb)
    al_boost = math_node(ft, "MULTIPLY", 3.4, 3.1, out_sock(at_hg, "Fac"), 0.16, frame=f_fb)
    al_w = math_node(ft, "ADD", 4.2, 3.1, 0.84, out_sock(al_boost), frame=f_fb)
    al_fin = math_node(ft, "MULTIPLY", 5.0, 3.3, out_sock(at_fa, "Fac"), out_sock(al_w), clamp=True, frame=f_fb)

    mx_sh = add_node(ft, "ShaderNodeMixShader", 6.5, 1.4, label="AlphaContinuousMix", frame=f_fb)
    ft.links.new(out_sock(al_fin), in_sock(mx_sh, "Factor"))
    ft.links.new(out_sock(tr_f, "BSDF"), mx_sh.inputs[1])
    ft.links.new(out_sock(em_f, "Emission"), mx_sh.inputs[2])

    so_f = add_node(ft, "ShaderNodeOutputMaterial", 7.8, 1.4)
    ft.links.new(out_sock(mx_sh, "Shader"), in_sock(so_f, "Surface"))

    # 4. Crystalline Micro-Sparkle Dust Shader (Alpha-Accurate MixShader)
    mat_sparkles = bpy.data.materials.new("Mat_CVN_Crystalline_Sparkles")
    mat_sparkles.use_nodes = True
    mat_sparkles.surface_render_method = "BLENDED"
    sp_t = mat_sparkles.node_tree
    sp_t.nodes.clear()
    f_sp = add_frame(sp_t, "Alpha-Accurate Crystalline Micro-Sparkle Shader")
    sp_sd = add_node(sp_t, "ShaderNodeAttribute", 0, 0, frame=f_sp)
    sp_sd.attribute_name = ATTR_SPARK_SEED
    sp_al = add_node(sp_t, "ShaderNodeAttribute", 0, 1.4, frame=f_sp)
    sp_al.attribute_name = ATTR_SPARK_ALPHA

    mx_sp = add_node(sp_t, "ShaderNodeMix", 1.5, 0.2, frame=f_sp)
    mx_sp.data_type = "RGBA"
    sp_t.links.new(out_sock(sp_sd, "Fac"), in_sock(mx_sp, "Factor"))
    in_sock(mx_sp, "A", "RGBA").default_value = rgba_lin((0 / 255, 224 / 255, 162 / 255))
    in_sock(mx_sp, "B", "RGBA").default_value = rgba_lin((242 / 255, 255 / 255, 250 / 255))

    em_sp = add_node(sp_t, "ShaderNodeEmission", 3.0, 0.4, frame=f_sp)
    sp_t.links.new(out_sock(mx_sp, "Result", "RGBA"), in_sock(em_sp, "Color"))
    in_sock(em_sp, "Strength").default_value = 3.1

    tr_sp = add_node(sp_t, "ShaderNodeBsdfTransparent", 3.0, 1.8, frame=f_sp)
    sp_fac = math_node(sp_t, "MULTIPLY", 2.0, 1.6, out_sock(sp_al, "Fac"), 0.88, clamp=True, frame=f_sp)
    mx_sps = add_node(sp_t, "ShaderNodeMixShader", 4.4, 1.0, frame=f_sp)
    sp_t.links.new(out_sock(sp_fac), in_sock(mx_sps, "Factor"))
    sp_t.links.new(out_sock(tr_sp, "BSDF"), mx_sps.inputs[1])
    sp_t.links.new(out_sock(em_sp, "Emission"), mx_sps.inputs[2])
    so_sp = add_node(sp_t, "ShaderNodeOutputMaterial", 5.8, 1.0)
    sp_t.links.new(out_sock(mx_sps, "Shader"), in_sock(so_sp, "Surface"))

    # 5. Contact Shadow Band
    mat_shadow = bpy.data.materials.new("Mat_Studio_Contact_Shadow")
    mat_shadow.use_nodes = True
    mat_shadow.surface_render_method = "BLENDED"
    sh = mat_shadow.node_tree
    sh.nodes.clear()
    f_cs = add_frame(sh, "Procedural Soft Contact Shadow")
    tc = add_node(sh, "ShaderNodeTexCoord", 0, 0, frame=f_cs)
    sub_uv = vmath_node(sh, "ADD", 1, 0, out_sock(tc, "UV"), (-0.5, -0.5, 0.0), frame=f_cs)
    scl_uv = vmath_node(sh, "SCALE", 2, 0, out_sock(sub_uv, sock_type="VECTOR"), scale=2.0, frame=f_cs)
    r2 = vmath_node(sh, "DOT_PRODUCT", 3, 0, out_sock(scl_uv, sock_type="VECTOR"), out_sock(scl_uv, sock_type="VECTOR"), frame=f_cs)
    fall = math_node(sh, "SUBTRACT", 4, 0, 1.0, out_sock(r2, "Value"), clamp=True, frame=f_cs)
    soft = math_node(sh, "POWER", 5, 0, out_sock(fall), 2.4, clamp=True, frame=f_cs)

    val_sh = add_node(sh, "ShaderNodeValue", 4, 1.4, label="ShadowMaterializeAnim", frame=f_cs)
    for fr, v in [(1, 0.0), (19, 0.02), (34, 0.24), (120, 0.24)]:
        val_sh.outputs[0].default_value = v
        val_sh.outputs[0].keyframe_insert(data_path="default_value", frame=fr)

    sh_fac = math_node(sh, "MULTIPLY", 6, 0.4, out_sock(soft), out_sock(val_sh), clamp=True, frame=f_cs)
    tr_c = add_node(sh, "ShaderNodeBsdfTransparent", 6, 1.6, frame=f_cs)
    df_c = add_node(sh, "ShaderNodeEmission", 6, 2.6, frame=f_cs)
    in_sock(df_c, "Color").default_value = rgba_lin((110 / 255, 124 / 255, 144 / 255))
    in_sock(df_c, "Strength").default_value = 1.0
    mx_c = add_node(sh, "ShaderNodeMixShader", 7.2, 1.0, frame=f_cs)
    sh.links.new(out_sock(sh_fac), in_sock(mx_c, "Factor"))
    sh.links.new(out_sock(tr_c, "BSDF"), mx_c.inputs[1])
    sh.links.new(out_sock(df_c, "Emission"), mx_c.inputs[2])
    so_c = add_node(sh, "ShaderNodeOutputMaterial", 8.4, 1.0)
    sh.links.new(out_sock(mx_c, "Shader"), in_sock(so_c, "Surface"))

    # 6. Dynamic Clean White Studio Backdrop:
    # Cool silver-white studio stage (#DCE7EE -> #AEBFD0) in F01..F16 so white-hot additive laser cores &
    # emerald Bloom shine brilliantly, opening seamlessly into pure #FFFFFF corporate white studio by F32!
    mat_bg = bpy.data.materials.new("Mat_Studio_White_Backdrop")
    mat_bg.use_nodes = True
    bt = mat_bg.node_tree
    bt.nodes.clear()
    f_bg = add_frame(bt, "Dynamic Silver-White to Pure-White Clean Studio Backdrop")
    tc_b = add_node(bt, "ShaderNodeTexCoord", 0, 0, frame=f_bg)
    off_b = vmath_node(bt, "ADD", 1, 0, out_sock(tc_b, "UV"), (-0.5, -0.515, 0.0), frame=f_bg)
    sc_b = vmath_node(bt, "MULTIPLY", 2, 0, out_sock(off_b, sock_type="VECTOR"), (3.30, 2.70, 0.0), frame=f_bg)
    len_b = vmath_node(bt, "LENGTH", 3, 0, out_sock(sc_b, sock_type="VECTOR"), frame=f_bg)
    vig = math_node(bt, "POWER", 4, 0, out_sock(len_b, "Value"), 1.55, clamp=True, frame=f_bg)

    val_open = add_node(bt, "ShaderNodeValue", 3, 1.8, label="StudioIrisOpenAnim", frame=f_bg)
    for fr, v in [(1, 0.0), (16, 0.10), (35, 1.0), (120, 1.0)]:
        val_open.outputs[0].default_value = v
        val_open.outputs[0].keyframe_insert(data_path="default_value", frame=fr)

    mix_burst = add_node(bt, "ShaderNodeMix", 5.2, -0.6, label="SilverWhiteBurstStage", frame=f_bg)
    mix_burst.data_type = "RGBA"
    bt.links.new(out_sock(vig), in_sock(mix_burst, "Factor"))
    in_sock(mix_burst, "A", "RGBA").default_value = rgba_lin((218 / 255, 232 / 255, 240 / 255))
    in_sock(mix_burst, "B", "RGBA").default_value = rgba_lin((160 / 255, 182 / 255, 202 / 255))

    mix_clean = add_node(bt, "ShaderNodeMix", 5.2, 1.0, label="PureWhiteFinalStage", frame=f_bg)
    mix_clean.data_type = "RGBA"
    bt.links.new(out_sock(vig), in_sock(mix_clean, "Factor"))
    in_sock(mix_clean, "A", "RGBA").default_value = rgba_lin((1.0, 1.0, 1.0))
    in_sock(mix_clean, "B", "RGBA").default_value = rgba_lin((226 / 255, 232 / 255, 240 / 255))

    mix_stage = add_node(bt, "ShaderNodeMix", 6.6, 0.2, label="IrisStageTransition", frame=f_bg)
    mix_stage.data_type = "RGBA"
    bt.links.new(out_sock(val_open), in_sock(mix_stage, "Factor"))
    bt.links.new(out_sock(mix_burst, "Result", "RGBA"), in_sock(mix_stage, "A", "RGBA"))
    bt.links.new(out_sock(mix_clean, "Result", "RGBA"), in_sock(mix_stage, "B", "RGBA"))

    em_bg = add_node(bt, "ShaderNodeEmission", 7.8, 0.2, frame=f_bg)
    bt.links.new(out_sock(mix_stage, "Result", "RGBA"), in_sock(em_bg, "Color"))
    in_sock(em_bg, "Strength").default_value = 1.0
    so_bg = add_node(bt, "ShaderNodeOutputMaterial", 9.0, 0.2)
    bt.links.new(out_sock(em_bg, "Emission"), in_sock(so_bg, "Surface"))

    return mat_hero, mat_refl, mat_fibers, mat_sparkles, mat_shadow, mat_bg


# ==============================================================================
# 4. Dual-Stage Optical Glare Compositor, Camera Rig & Output Pipeline
# ==============================================================================

def build_compositor(scene: bpy.types.Scene) -> bpy.types.NodeTree:
    """
    Dual-stage broadcast optical glare + Porter-Duff Associated Alpha Normalization:
    Guarantees 0<=R,G,B<=A<=1 across all pixels (0 core holes, 0 RGB>40_with_A==0, 0 RGB==255_with_A<10
    in Straight PNG & ProRes 4444 MOV) while acting as a strict identity on the opaque white pass (A_orig=1).
    """
    comp = bpy.data.node_groups.new("Comp_CVN_Broadcast_Polish", "CompositorNodeTree")
    comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = comp

    f_cp = add_frame(comp, "Dual-Stage Optical Glare & Porter-Duff Alpha Normalization")
    rl = add_node(comp, "CompositorNodeRLayers", 0, 0, frame=f_cp)

    gl_bloom = add_node(comp, "CompositorNodeGlare", 1.5, 0, label="EmeraldOpticalBloom", frame=f_cp)
    in_sock(gl_bloom, "Type").default_value = "Bloom"
    in_sock(gl_bloom, "Quality").default_value = "High"
    in_sock(gl_bloom, "Threshold").default_value = 1.08
    in_sock(gl_bloom, "Smoothness").default_value = 0.24
    in_sock(gl_bloom, "Strength").default_value = 0.42
    in_sock(gl_bloom, "Size").default_value = 0.52
    in_sock(gl_bloom, "Tint").default_value = rgba_lin((64 / 255, 255 / 255, 196 / 255))
    comp.links.new(out_sock(rl, "Image"), in_sock(gl_bloom, "Image"))

    gl_star = add_node(comp, "CompositorNodeGlare", 3.0, 0, label="WideEmeraldHalo", frame=f_cp)
    in_sock(gl_star, "Type").default_value = "Bloom"
    in_sock(gl_star, "Quality").default_value = "High"
    in_sock(gl_star, "Threshold").default_value = 1.75
    in_sock(gl_star, "Smoothness").default_value = 0.30
    in_sock(gl_star, "Strength").default_value = 0.24
    in_sock(gl_star, "Size").default_value = 0.72
    in_sock(gl_star, "Tint").default_value = rgba_lin((40 / 255, 255 / 255, 185 / 255))
    comp.links.new(out_sock(gl_bloom, "Image"), in_sock(gl_star, "Image"))

    sep = add_node(comp, "CompositorNodeSeparateColor", 4.5, 0, frame=f_cp)
    comp.links.new(out_sock(gl_star, "Image"), in_sock(sep, "Image"))

    r_cl = math_node(comp, "MINIMUM", 5.6, -0.6, out_sock(sep, "Red"), 1.0, clamp=True, frame=f_cp)
    g_cl = math_node(comp, "MINIMUM", 5.6, 0.2, out_sock(sep, "Green"), 1.0, clamp=True, frame=f_cp)
    b_cl = math_node(comp, "MINIMUM", 5.6, 1.0, out_sock(sep, "Blue"), 1.0, clamp=True, frame=f_cp)

    rg_mx = math_node(comp, "MAXIMUM", 6.5, 0.0, out_sock(r_cl), out_sock(g_cl), clamp=True, frame=f_cp)
    rgb_mx = math_node(comp, "MAXIMUM", 7.3, 0.4, out_sock(rg_mx), out_sock(b_cl), clamp=True, frame=f_cp)
    raw_a = math_node(comp, "MAXIMUM", 8.1, 1.2, out_sock(rl, "Alpha"), out_sock(rgb_mx), clamp=True, label="RequiredAlpha", frame=f_cp)

    # Smooth low-alpha fringe gate: zeroes ultra-faint <4% glare noise so Straight division RGB/A never saturates at low A
    gate = add_node(comp, "ShaderNodeMapRange", 9.0, 2.0, label="CleanAlphaGate", frame=f_cp)
    gate.clamp = True
    comp.links.new(out_sock(raw_a), in_sock(gate, "Value"))
    in_sock(gate, "From Min").default_value = 0.042
    in_sock(gate, "From Max").default_value = 0.095
    in_sock(gate, "To Min").default_value = 0.0
    in_sock(gate, "To Max").default_value = 1.0

    gate2 = math_node(comp, "MULTIPLY", 9.9, 2.0, out_sock(gate, "Result"), out_sock(gate, "Result"), clamp=True, frame=f_cp)
    r_out = math_node(comp, "MULTIPLY", 10.8, -0.6, out_sock(r_cl), out_sock(gate2), clamp=True, frame=f_cp)
    g_out = math_node(comp, "MULTIPLY", 10.8, 0.2, out_sock(g_cl), out_sock(gate2), clamp=True, frame=f_cp)
    b_out = math_node(comp, "MULTIPLY", 10.8, 1.0, out_sock(b_cl), out_sock(gate2), clamp=True, frame=f_cp)
    a_out = math_node(comp, "MULTIPLY", 10.8, 1.8, out_sock(raw_a), out_sock(gate, "Result"), clamp=True, frame=f_cp)

    comb = add_node(comp, "CompositorNodeCombineColor", 11.9, 0.4, label="PorterDuffValidRGBA", frame=f_cp)
    comp.links.new(out_sock(r_out), in_sock(comb, "Red"))
    comp.links.new(out_sock(g_out), in_sock(comb, "Green"))
    comp.links.new(out_sock(b_out), in_sock(comb, "Blue"))
    comp.links.new(out_sock(a_out), in_sock(comb, "Alpha"))

    gout = add_node(comp, "NodeGroupOutput", 13.0, 0.4)
    comp.links.new(out_sock(comb, "Image"), in_sock(gout, "Image"))
    return comp


def setup_world_and_lights(scene: bpy.types.Scene) -> None:
    world = bpy.data.worlds.new("World_CVN_CleanStudio")
    world.use_nodes = True
    scene.world = world
    wt = world.node_tree
    wt.nodes.clear()
    bg = add_node(wt, "ShaderNodeBackground", 0, 0)
    in_sock(bg, "Color").default_value = rgba_lin((0.97, 0.98, 0.99))
    in_sock(bg, "Strength").default_value = 0.9
    wout = add_node(wt, "ShaderNodeOutputWorld", 1.5, 0)
    wt.links.new(out_sock(bg, "Background"), in_sock(wout, "Surface"))

    key_data = bpy.data.lights.new("KeyLight_TopLeft", type="AREA")
    key_data.energy = 280.0
    key_data.size = 4.5
    key_obj = bpy.data.objects.new("KeyLight_TopLeft", key_data)
    scene.collection.objects.link(key_obj)
    key_obj.location = (-3.8, -5.2, 4.6)
    key_obj.rotation_euler = (math.radians(48.0), math.radians(-18.0), math.radians(-28.0))


def setup_camera_and_stage(
    scene: bpy.types.Scene,
    mat_shadow: bpy.types.Material,
    mat_bg: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.12, -0.53), rotation=(math.radians(90.0), 0.0, 0.0))
    sh_plane = bpy.context.active_object
    sh_plane.name = "Studio_Contact_Shadow_Band"
    sh_plane.scale = (4.55, 0.34, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sh_plane.data.materials.append(mat_shadow)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 3.4, 0.0), rotation=(math.radians(90.0), 0.0, 0.0))
    bg_plane = bpy.context.active_object
    bg_plane.name = "Studio_White_Backdrop"
    bg_plane.scale = (52.0, 30.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bg_plane.data.materials.append(mat_bg)

    cam_data = bpy.data.cameras.new("Cam_CVN_Broadcast")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("Cam_CVN_Broadcast", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cam_keyframes = [
        (1, (-0.10, -8.75, -0.05), (math.radians(90.35), math.radians(-0.75), math.radians(-0.5)), 36.5),
        (14, (-0.04, -9.45, -0.042), (math.radians(90.12), math.radians(-0.25), math.radians(-0.18)), 39.2),
        (26, (-0.008, -10.24, -0.036), (math.radians(90.02), math.radians(-0.04), math.radians(-0.02)), 41.7),
        (35, (0.0, -10.38, -0.035), (math.radians(90.0), 0.0, 0.0), 42.0),
        (120, (0.0, -10.48, -0.035), (math.radians(90.0), 0.0, 0.0), 42.0),
    ]
    for fr, loc, rot, lens_v in cam_keyframes:
        cam_obj.location = loc
        cam_obj.rotation_euler = rot
        cam_obj.keyframe_insert(data_path="location", frame=fr)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        cam_data.lens = lens_v
        cam_data.keyframe_insert(data_path="lens", frame=fr)

    return cam_obj, bg_plane


def configure_broadcast_render(scene: bpy.types.Scene) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.001
    scene.frame_start = 1
    scene.frame_end = 120

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # TrimCurve procedural splines carry built-in optical comet tails; disabling shutter sub-frame blur prevents vertical trim-jump streaks!
    scene.render.use_motion_blur = False

    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32

    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"


def build_full_scene() -> tuple[bpy.types.Scene, bpy.types.Object, bpy.types.Object]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "CVN_CM_3s_LogoReveal"

    hero_obj, seamless_obj = build_logo_meshes()
    sh_sweep_sub = build_sh_sub_diagonal_sweep()
    mat_hero, mat_refl, mat_fibers, mat_sparkles, mat_shadow, mat_bg = build_materials(sh_sweep_sub)

    sub_ease = build_gn_sub_expo_easing()
    sub_refl = build_gn_sub_floor_reflection(mat_hero, mat_refl)
    sub_silk = build_gn_sub_silk_spline_field()
    sub_prof = build_gn_sub_optical_fiber_profile()

    gn_materialize = build_gn_crystalline_materialization(sub_ease, sub_refl)
    gn_weaving = build_gn_logo_weaving_fibers(seamless_obj, sub_silk, sub_prof, mat_fibers)
    gn_gossamer = build_gn_radial_gossamer_burst(seamless_obj, sub_silk, sub_prof, mat_fibers)
    gn_sparkles = build_gn_crystalline_sparkles(mat_sparkles)

    mod_mat = hero_obj.modifiers.new(name="GN_3D_Crystalline_Materialize", type="NODES")
    mod_mat.node_group = gn_materialize

    weave_obj = bpy.data.objects.new("CVN_Logo_Weaving_Fibers", bpy.data.meshes.new("CVN_Weaving_Base"))
    scene.collection.objects.link(weave_obj)
    mod_wv = weave_obj.modifiers.new(name="GN_Logo_Weaving_Fibers", type="NODES")
    mod_wv.node_group = gn_weaving

    goss_obj = bpy.data.objects.new("CVN_Radial_Gossamer_Burst", bpy.data.meshes.new("CVN_Gossamer_Base"))
    scene.collection.objects.link(goss_obj)
    mod_gs = goss_obj.modifiers.new(name="GN_Radial_Gossamer_Burst", type="NODES")
    mod_gs.node_group = gn_gossamer

    spark_obj = bpy.data.objects.new("CVN_Crystalline_Sparkles", bpy.data.meshes.new("CVN_Sparkles_Base"))
    scene.collection.objects.link(spark_obj)
    mod_sp = spark_obj.modifiers.new(name="GN_Crystalline_Sparkles", type="NODES")
    mod_sp.node_group = gn_sparkles

    setup_world_and_lights(scene)
    cam_obj, bg_plane = setup_camera_and_stage(scene, mat_shadow, mat_bg)
    build_compositor(scene)
    configure_broadcast_render(scene)

    scene.frame_set(85)
    bpy.context.view_layer.update()
    return scene, cam_obj, bg_plane


def run_test_frames(scene: bpy.types.Scene, bg_plane: bpy.types.Object) -> None:
    test_dir = PROJECT_DIR / "audit_stills" / "test_v40"
    test_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    bg_plane.hide_render = False
    scene.render.image_settings.color_mode = "RGB"

    for fr in (6, 10, 14, 18, 22, 26, 35, 85):
        scene.frame_set(fr)
        scene.render.filepath = str(test_dir / f"test_f{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered test frame {fr:04d}")


def run_exports_and_renders(scene: bpy.types.Scene, cam_obj: bpy.types.Object, bg_plane: bpy.types.Object) -> None:
    out_blend = PROJECT_DIR / "cvn_cm_4s_logo_reveal.blend"
    out_glb = PROJECT_DIR / "cvn_cm_4s_logo_3d.glb"
    audit_dir = PROJECT_DIR / "audit_stills"
    frames_white_dir = PROJECT_DIR / "frames_white"
    frames_alpha_dir = PROJECT_DIR / "frames_alpha"
    for d in (audit_dir, frames_white_dir, frames_alpha_dir):
        d.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print("Saved .blend:", out_blend)

    scene.frame_set(85)
    seamless_src = bpy.data.objects.get("CVN_Logo_Seamless_Target")
    glb_temp = None
    mat_gltf = None
    try:
        if seamless_src is not None:
            # Build standard glTF 2.0 PBR Principled BSDF material so .glb preserves exact #00AC7C & 3D shading in any 3D viewer!
            mat_gltf = bpy.data.materials.new("Mat_CVN_Emerald_3D_PBR")
            mat_gltf.use_nodes = True
            gt = mat_gltf.node_tree
            gt.nodes.clear()
            bsdf = add_node(gt, "ShaderNodeBsdfPrincipled", 0, 0)
            in_sock(bsdf, "Base Color").default_value = rgba_lin(BRAND_SRGB)
            in_sock(bsdf, "Roughness").default_value = 0.26
            in_sock(bsdf, "Metallic").default_value = 0.06
            go_m = add_node(gt, "ShaderNodeOutputMaterial", 2, 0)
            gt.links.new(out_sock(bsdf, "BSDF"), in_sock(go_m, "Surface"))

            glb_temp = seamless_src.copy()
            glb_temp.data = seamless_src.data.copy()
            glb_temp.name = "CVN_Logo_3D"
            glb_temp.data.name = "CVN_Logo_3D_Mesh"
            glb_temp.data.materials.clear()
            glb_temp.data.materials.append(mat_gltf)
            glb_temp.hide_viewport = False
            glb_temp.hide_render = False
            scene.collection.objects.link(glb_temp)
            bpy.ops.object.select_all(action="DESELECT")
            glb_temp.select_set(True)
            bpy.context.view_layer.objects.active = glb_temp
            bpy.ops.export_scene.gltf(
                filepath=str(out_glb),
                export_format="GLB",
                use_selection=True,
                export_apply=True,
            )
            print("Exported standalone 3D logo .glb with #00AC7C PBR material:", out_glb)
    except Exception as exc:
        print("GLB export note:", exc)
    finally:
        if glb_temp is not None:
            m_tmp = glb_temp.data
            bpy.data.objects.remove(glb_temp, do_unlink=True)
            bpy.data.meshes.remove(m_tmp, do_unlink=True)
        if mat_gltf is not None:
            bpy.data.materials.remove(mat_gltf, do_unlink=True)

    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"

    # 1. Render White Studio 120 frames (1920x1080 RGB)
    scene.render.film_transparent = False
    bg_plane.hide_render = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(frames_white_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print("Rendered 120 white-studio frames.")

    # 2. Render Transparent Alpha Overlay 120 frames (1920x1080 RGBA)
    scene.render.film_transparent = True
    bg_plane.hide_render = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(frames_alpha_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print("Rendered 120 alpha-transparent frames.")

    # 3. Render Multi-Angle 3D QA Audit Views (Front, 3/4 Angle, Side, Back) at Frame 85
    bg_plane.hide_render = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_motion_blur = False
    scene.frame_set(85)

    audit_cam_data = bpy.data.cameras.new("Cam_QA_Audit")
    audit_cam_data.lens = 42.0
    audit_cam_data.sensor_fit = "HORIZONTAL"
    audit_cam_data.sensor_width = 36.0
    audit_cam = bpy.data.objects.new("Cam_QA_Audit", audit_cam_data)
    scene.collection.objects.link(audit_cam)
    scene.camera = audit_cam

    angles = [
        ("audit_front.png", (0.0, -10.42, -0.035), (math.radians(90.0), 0.0, 0.0), False),
        ("audit_3quarter.png", (-4.4, -9.2, 1.4), (math.radians(81.0), 0.0, math.radians(-25.5)), False),
        ("audit_side.png", (-9.5, -2.2, 0.4), (math.radians(87.5), 0.0, math.radians(-77.0)), False),
        ("audit_back.png", (0.0, 10.42, -0.035), (math.radians(90.0), 0.0, math.radians(180.0)), True),
    ]
    for fname, loc, rot, hide_bg in angles:
        bg_plane.hide_render = hide_bg
        audit_cam.location = loc
        audit_cam.rotation_euler = rot
        scene.render.filepath = str(audit_dir / fname)
        bpy.ops.render.render(write_still=True)

    scene.camera = cam_obj
    bg_plane.hide_render = False
    scene.render.use_motion_blur = False
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = str(PROJECT_DIR / "cvn_cm_4s_logo_reveal_preview.mp4")
    bpy.data.objects.remove(audit_cam, do_unlink=True)
    bpy.data.cameras.remove(audit_cam_data, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print("All Blender 5.3 renders & master .blend completed.")


def main() -> None:
    scene, cam_obj, bg_plane = build_full_scene()
    if "--test-frames" in sys.argv:
        run_test_frames(scene, bg_plane)
    elif "--render" in sys.argv:
        run_exports_and_renders(scene, cam_obj, bg_plane)


if __name__ == "__main__":
    main()

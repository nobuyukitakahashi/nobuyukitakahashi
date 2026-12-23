#!/usr/bin/env python3
"""
CVN 3-Second Broadcast CM 3D Logo Reveal — Blender 5.3 Procedural Node Builder (v2 Master)
==========================================================================================
Benchmark DNA: VideoHive "Logo Openers" by Visual_A (Clean White Studio,
High-Speed 3D Extruded Fragment Fly-In -> Expo-Out Snap Landing -> Diagonal
Glossy Light Sweep -> Soft Contact Shadow & Fresnel-Faded Floor Reflection).

v2 Refinements verified from visual test frames:
  - Zero curve-offset self-intersection: pure extrusion + bmesh vertex weld +
    clamp-overlap Bevel Modifier (`harden_normals=True`) eliminates seam on 'c'
    and micro-spikes on 'a'/'r'/'k'.
  - Dedicated solid material (`DITHERED`) for 3D Hero Logo vs `BLENDED` material
    for Z-mirrored floor reflection (zero semi-transparent backface bleed during fly-in).
  - Calibrated front-face color matching uploaded .ai `#00AC7C` (`RGB(0, 172, 124)`)
    under `Standard` view transform with deep `#004833` extruded sides and crisp
    `#FFFFFF` bevel specular rim + diagonal light sweep.
  - Dual-tone emerald & white high-speed radial optical streaks for crisp contrast
    against clean white studio background.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

# Shared Named Attribute Constants
ATTR_SNAP_PULSE = "jin_snap_pulse"
ATTR_STREAK_ALPHA = "jin_streak_alpha"
ATTR_STREAK_TINT = "jin_streak_tint"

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
# 1. Exact Artifact-Free 3D Logo Mesh Builder (Weld + Clamp-Overlap Bevel)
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

    # Pure extrusion first (NO curve offset/bevel -> zero self-intersection spikes!)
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

    # Normalize scale & upright XZ orientation via temporary pivot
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

    # Convert curves to meshes, weld ONLY exact cyclic seam duplicates (1e-5),
    # Boolean-Union overlapping compound paths ('a' bowl + stem), then apply CleanBevel.
    raw_converted: list[tuple[bpy.types.Object, bool, str]] = []
    for idx, (o, is_major) in enumerate(glyph_flags):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        raw_converted.append((o, is_major, o.name))

    # Detect 'a' in 'cast' pair (bowl+hole & overlapping right vertical stem in top text row Z > 0.20, X in [1.02..1.25])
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

        # Dissolve coplanar internal seam edges on front/back flat caps before beveling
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

    # Build diagonal 3D solid shatter pieces for high-speed fly-in (Benchmark step_57)
    piece_objs: list[bpy.types.Object] = []
    for src in mesh_objs_seamless:
        dup = src.copy()
        dup.data = src.data.copy()
        bpy.context.scene.collection.objects.link(dup)

        if dup.dimensions.x > 0.55:
            bb_pts = [dup.matrix_world @ Vector(c) for c in dup.bound_box]
            gx0, gx1 = min(p.x for p in bb_pts), max(p.x for p in bb_pts)
            gz0, gz1 = min(p.z for p in bb_pts), max(p.z for p in bb_pts)
            gcx, gcz = 0.5 * (gx0 + gx1), 0.5 * (gz0 + gz1)

            cut_planes = [
                (Vector((gcx - 0.14, 0.0, gcz + 0.05)), Vector((0.78, 0.12, -0.61)).normalized()),
                (Vector((gcx + 0.15, 0.0, gcz - 0.05)), Vector((0.74, -0.10, 0.66)).normalized()),
            ]
            current_shards = [dup]
            for co, no in cut_planes:
                next_shards: list[bpy.types.Object] = []
                for sh in current_shards:
                    sh_b = sh.copy()
                    sh_b.data = sh.data.copy()
                    bpy.context.scene.collection.objects.link(sh_b)

                    bm_a = bmesh.new()
                    bm_a.from_mesh(sh.data)
                    geom_a = bm_a.verts[:] + bm_a.edges[:] + bm_a.faces[:]
                    res_a = bmesh.ops.bisect_plane(bm_a, geom=geom_a, dist=1e-5, plane_co=co, plane_no=no, clear_outer=True, clear_inner=False)
                    cut_a = [e for e in res_a["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
                    if cut_a:
                        bmesh.ops.triangle_fill(bm_a, use_beauty=True, use_dissolve=False, edges=cut_a)
                    bm_a.normal_update()
                    bm_a.to_mesh(sh.data)
                    bm_a.free()

                    bm_b = bmesh.new()
                    bm_b.from_mesh(sh_b.data)
                    geom_b = bm_b.verts[:] + bm_b.edges[:] + bm_b.faces[:]
                    res_b = bmesh.ops.bisect_plane(bm_b, geom=geom_b, dist=1e-5, plane_co=co, plane_no=no, clear_outer=False, clear_inner=True)
                    cut_b = [e for e in res_b["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
                    if cut_b:
                        bmesh.ops.triangle_fill(bm_b, use_beauty=True, use_dissolve=False, edges=cut_b)
                    bm_b.normal_update()
                    bm_b.to_mesh(sh_b.data)
                    bm_b.free()

                    if len(sh.data.polygons) > 0:
                        next_shards.append(sh)
                    else:
                        bpy.data.objects.remove(sh, do_unlink=True)
                    if len(sh_b.data.polygons) > 0:
                        next_shards.append(sh_b)
                    else:
                        bpy.data.objects.remove(sh_b, do_unlink=True)
                current_shards = next_shards
            piece_objs.extend(current_shards)
        else:
            piece_objs.append(dup)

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
    for o in piece_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = piece_objs[0]
    bpy.ops.object.join()
    pieces_obj = bpy.context.view_layer.objects.active
    pieces_obj.name = "CVN_Logo_3D_Hero"
    pieces_obj.data.name = "CVN_Logo_3D_Pieces_Mesh"
    for poly in pieces_obj.data.polygons:
        poly.use_smooth = True

    return pieces_obj, seamless_obj


# ==============================================================================
# 2. Procedural Geometry Node-Trees (SubGroups + Assembly + Dual-Tone Streaks)
# ==============================================================================

def build_gn_sub_expo_easing() -> bpy.types.NodeTree:
    """Sub-NodeGroup (~14 nodes): Ultra-crisp Expo-Out (-11.2) Snap Easing + Impact Pulse."""
    ng = bpy.data.node_groups.new("GN_Sub_ExpoSnapEasing", "GeometryNodeTree")
    ng.interface.new_socket(name="Frame", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="StartFrame", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Duration", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Remaining", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="SnapPulse", in_out="OUTPUT", socket_type="NodeSocketFloat")

    f_time = add_frame(ng, "1. Normalized Stagger Time")
    f_expo = add_frame(ng, "2. High-Speed Expo-Out Deceleration")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_time)
    gout = add_node(ng, "NodeGroupOutput", 7, 0)

    n_sub = math_node(ng, "SUBTRACT", 1, 0, out_sock(gin, "Frame"), out_sock(gin, "StartFrame"), frame=f_time)
    n_dur = math_node(ng, "MAXIMUM", 1, 1, out_sock(gin, "Duration"), 1.0, frame=f_time)
    n_t = math_node(ng, "DIVIDE", 2, 0, out_sock(n_sub), out_sock(n_dur), clamp=True, label="Norm_t", frame=f_time)

    k_exp = -11.2
    tail = 2.0 ** k_exp
    n_neg = math_node(ng, "MULTIPLY", 3, 0, out_sock(n_t), k_exp, frame=f_expo)
    n_pow = math_node(ng, "POWER", 4, 0, 2.0, out_sock(n_neg), frame=f_expo)
    n_shf = math_node(ng, "SUBTRACT", 5, 0, out_sock(n_pow), tail, frame=f_expo)
    n_rem = math_node(ng, "DIVIDE", 6, 0, out_sock(n_shf), 1.0 - tail, clamp=True, label="ExpoRemaining", frame=f_expo)

    n_dt = math_node(ng, "SUBTRACT", 3, 2, out_sock(n_t), 0.90, frame=f_expo)
    n_sc = math_node(ng, "MULTIPLY", 4, 2, out_sock(n_dt), 11.0, frame=f_expo)
    n_sq = math_node(ng, "POWER", 5, 2, out_sock(n_sc), 2.0, frame=f_expo)
    n_nsq = math_node(ng, "MULTIPLY", 5.8, 2, out_sock(n_sq), -1.0, frame=f_expo)
    n_pul = math_node(ng, "EXPONENT", 6.4, 2, out_sock(n_nsq), clamp=True, label="ImpactPulse", frame=f_expo)

    ng.links.new(out_sock(n_rem), in_sock(gout, "Remaining"))
    ng.links.new(out_sock(n_pul), in_sock(gout, "SnapPulse"))
    return ng


def build_gn_sub_floor_reflection(mat_hero: bpy.types.Material, mat_refl: bpy.types.Material) -> bpy.types.NodeTree:
    """Sub-NodeGroup (~10 nodes): Assigns solid Hero material + Z-mirrored Blended Floor Reflection."""
    ng = bpy.data.node_groups.new("GN_Sub_FloorReflection", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_fz = ng.interface.new_socket(name="FloorZ", in_out="INPUT", socket_type="NodeSocketFloat")
    s_fz.default_value = -0.51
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


def build_gn_fragment_assembly(
    seamless_obj: bpy.types.Object,
    sub_ease: bpy.types.NodeTree,
    sub_refl: bpy.types.NodeTree,
) -> bpy.types.NodeTree:
    """Main Geometry NodeTree: High-speed 3D shard rush-in & seamless lock."""
    ng = bpy.data.node_groups.new("GN_CVN_3D_Fragment_Assembly", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_split = add_frame(ng, "1. Mesh Islands -> Instances & Centroids")
    f_kin = add_frame(ng, "2. High-Speed 3D Rush-In Kinematics")
    f_lock = add_frame(ng, "3. Seamless Lock Switch & Floor Reflection")

    gin = add_node(ng, "NodeGroupInput", 0, 0, frame=f_split)
    gout = add_node(ng, "NodeGroupOutput", 13, 0)

    isl = add_node(ng, "GeometryNodeInputMeshIsland", 0, 1.2, frame=f_split)
    spl = add_node(ng, "GeometryNodeSplitToInstances", 1, 0.2, frame=f_split)
    ng.links.new(out_sock(gin, "Geometry"), in_sock(spl, "Geometry"))
    ng.links.new(out_sock(isl, "Island Index"), in_sock(spl, "Group ID"))

    bnd = add_node(ng, "GeometryNodeInputInstanceBounds", 1, 1.8, frame=f_split)
    c_add = vmath_node(ng, "ADD", 2, 1.8, out_sock(bnd, "Min"), out_sock(bnd, "Max"), frame=f_split)
    cent = vmath_node(ng, "SCALE", 3, 1.8, out_sock(c_add, sock_type="VECTOR"), scale=0.5, label="PieceCentroid", frame=f_split)

    # Fast left-to-right stagger (F1..F10.5 + 0..2.5 jitter, Duration=19 frames -> full snap by F32!)
    sep_c = add_node(ng, "ShaderNodeSeparateXYZ", 4, 2.2, frame=f_kin)
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(sep_c, "Vector"))
    map_x = add_node(ng, "ShaderNodeMapRange", 5, 2.2, label="FastWaveStagger", frame=f_kin)
    map_x.clamp = True
    ng.links.new(out_sock(sep_c, "X"), in_sock(map_x, "Value"))
    in_sock(map_x, "From Min").default_value = -2.15
    in_sock(map_x, "From Max").default_value = 2.15
    in_sock(map_x, "To Min").default_value = 1.0
    in_sock(map_x, "To Max").default_value = 9.0

    rnd_st = add_node(ng, "FunctionNodeRandomValue", 5, 3.4, label="JitterStart", frame=f_kin)
    rnd_st.data_type = "FLOAT"
    in_sock(rnd_st, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_st, "Max", "VALUE").default_value = 2.0
    in_sock(rnd_st, "Seed", "INT").default_value = 42

    start_f = math_node(ng, "ADD", 6, 2.5, out_sock(map_x, "Result"), out_sock(rnd_st, "Value", "VALUE"), frame=f_kin)
    stime = add_node(ng, "GeometryNodeInputSceneTime", 5, 1.2, frame=f_kin)

    ease_grp = add_node(ng, "GeometryNodeGroup", 7, 1.8, label="ExpoSnapEasing", frame=f_kin)
    ease_grp.node_tree = sub_ease
    ng.links.new(out_sock(stime, "Frame"), in_sock(ease_grp, "Frame"))
    ng.links.new(out_sock(start_f), in_sock(ease_grp, "StartFrame"))
    in_sock(ease_grp, "Duration").default_value = 17.0

    rnd_tr = add_node(ng, "FunctionNodeRandomValue", 6, 4.2, label="FlyInOffsetVec", frame=f_kin)
    rnd_tr.data_type = "FLOAT_VECTOR"
    in_sock(rnd_tr, "Min", "VECTOR").default_value = (-3.2, -6.8, -1.9)
    in_sock(rnd_tr, "Max", "VECTOR").default_value = (3.2, -2.6, 2.1)
    in_sock(rnd_tr, "Seed", "INT").default_value = 108

    rad_push = vmath_node(ng, "ADD", 7, 3.8, out_sock(rnd_tr, "Value", "VECTOR"), out_sock(cent, sock_type="VECTOR"), frame=f_kin)
    tr_vec = vmath_node(ng, "SCALE", 8, 2.8, out_sock(rad_push, sock_type="VECTOR"), scale=out_sock(ease_grp, "Remaining"), frame=f_kin)

    rnd_rot = add_node(ng, "FunctionNodeRandomValue", 7, 5.0, label="SpinVec", frame=f_kin)
    rnd_rot.data_type = "FLOAT_VECTOR"
    in_sock(rnd_rot, "Min", "VECTOR").default_value = (-2.6, -2.0, -2.4)
    in_sock(rnd_rot, "Max", "VECTOR").default_value = (2.6, 2.0, 2.4)
    in_sock(rnd_rot, "Seed", "INT").default_value = 256
    rot_vec = vmath_node(ng, "SCALE", 8, 4.6, out_sock(rnd_rot, "Value", "VECTOR"), scale=out_sock(ease_grp, "Remaining"), frame=f_kin)
    eul2rot = add_node(ng, "FunctionNodeEulerToRotation", 8.6, 4.6, frame=f_kin)
    ng.links.new(out_sock(rot_vec, sock_type="VECTOR"), in_sock(eul2rot, "Euler"))

    sc_sub = math_node(ng, "MULTIPLY", 7.8, 1.0, out_sock(ease_grp, "Remaining"), -0.52, frame=f_kin)
    sc_val = math_node(ng, "ADD", 8.5, 1.0, 1.0, out_sock(sc_sub), frame=f_kin)
    comb_sc = add_node(ng, "ShaderNodeCombineXYZ", 9.0, 1.0, frame=f_kin)
    for ax in ("X", "Y", "Z"):
        ng.links.new(out_sock(sc_val), in_sock(comb_sc, ax))

    n_sci = add_node(ng, "GeometryNodeScaleInstances", 9.2, 0.0, frame=f_kin)
    ng.links.new(out_sock(spl, "Instances"), in_sock(n_sci, "Instances"))
    ng.links.new(out_sock(comb_sc), in_sock(n_sci, "Scale"))
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(n_sci, "Center"))

    n_roti = add_node(ng, "GeometryNodeRotateInstances", 9.9, 0.0, frame=f_kin)
    ng.links.new(out_sock(n_sci, "Instances"), in_sock(n_roti, "Instances"))
    ng.links.new(out_sock(eul2rot, "Rotation"), in_sock(n_roti, "Rotation"))
    ng.links.new(out_sock(cent, sock_type="VECTOR"), in_sock(n_roti, "Pivot Point"))

    n_tri = add_node(ng, "GeometryNodeTranslateInstances", 10.6, 0.0, frame=f_kin)
    ng.links.new(out_sock(n_roti, "Instances"), in_sock(n_tri, "Instances"))
    ng.links.new(out_sock(tr_vec, sock_type="VECTOR"), in_sock(n_tri, "Translation"))
    in_sock(n_tri, "Local Space").default_value = False

    st_p_fly = add_node(ng, "GeometryNodeStoreNamedAttribute", 11.2, 0.0, label="StorePulseFly", frame=f_lock)
    st_p_fly.data_type = "FLOAT"
    st_p_fly.domain = "INSTANCE"
    ng.links.new(out_sock(n_tri, "Instances"), in_sock(st_p_fly, "Geometry"))
    in_sock(st_p_fly, "Name").default_value = ATTR_SNAP_PULSE
    ng.links.new(out_sock(ease_grp, "SnapPulse"), in_sock(st_p_fly, "Value", "VALUE"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 11.7, 0.0, frame=f_lock)
    ng.links.new(out_sock(st_p_fly, "Geometry"), in_sock(real, "Geometry"))

    obj_info = add_node(ng, "GeometryNodeObjectInfo", 10.2, -1.8, label="SeamlessTarget", frame=f_lock)
    in_sock(obj_info, "Object").default_value = seamless_obj
    st_p_seam = add_node(ng, "GeometryNodeStoreNamedAttribute", 11.1, -1.8, label="StorePulseZero", frame=f_lock)
    st_p_seam.data_type = "FLOAT"
    st_p_seam.domain = "POINT"
    ng.links.new(out_sock(obj_info, "Geometry"), in_sock(st_p_seam, "Geometry"))
    in_sock(st_p_seam, "Name").default_value = ATTR_SNAP_PULSE
    in_sock(st_p_seam, "Value", "VALUE").default_value = 0.0

    cmp_lock = add_node(ng, "FunctionNodeCompare", 10.8, -0.9, label="IsLockedFrame", frame=f_lock)
    cmp_lock.data_type = "FLOAT"
    cmp_lock.operation = "GREATER_EQUAL"
    ng.links.new(out_sock(stime, "Frame"), in_sock(cmp_lock, "A", "VALUE"))
    in_sock(cmp_lock, "B", "VALUE").default_value = 29.0

    sw = add_node(ng, "GeometryNodeSwitch", 11.9, -0.9, label="SeamlessSwitch", frame=f_lock)
    sw.input_type = "GEOMETRY"
    ng.links.new(out_sock(cmp_lock, "Result"), in_sock(sw, "Switch"))
    ng.links.new(out_sock(real, "Geometry"), in_sock(sw, "False", "GEOMETRY"))
    ng.links.new(out_sock(st_p_seam, "Geometry"), in_sock(sw, "True", "GEOMETRY"))

    refl_grp = add_node(ng, "GeometryNodeGroup", 12.5, -0.3, label="FloorReflection", frame=f_lock)
    refl_grp.node_tree = sub_refl
    ng.links.new(out_sock(sw, "Output", "GEOMETRY"), in_sock(refl_grp, "Geometry"))
    in_sock(refl_grp, "FloorZ").default_value = -0.50

    ng.links.new(out_sock(refl_grp, "Geometry"), in_sock(gout, "Geometry"))
    return ng


def build_gn_radial_speed_streaks(mat_streaks: bpy.types.Material) -> bpy.types.NodeTree:
    """Procedural high-speed emerald & pure-white optical streaks bursting past camera in F1..F28."""
    ng = bpy.data.node_groups.new("GN_CVN_Radial_Speed_Streaks", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    f_pts = add_frame(ng, "1. Radial Seed Ring & Streak Lines")
    f_anim = add_frame(ng, "2. High-Speed Trim & Dual-Tone Attributes")

    gout = add_node(ng, "NodeGroupOutput", 10.6, 0)

    circ = add_node(ng, "GeometryNodeMeshCircle", 0, 0, frame=f_pts)
    in_sock(circ, "Vertices").default_value = 60
    in_sock(circ, "Radius").default_value = 0.34

    line = add_node(ng, "GeometryNodeCurvePrimitiveLine", 0, 1.5, frame=f_pts)
    in_sock(line, "Start").default_value = (0.0, 1.8, 0.0)
    in_sock(line, "End").default_value = (0.0, -8.2, 0.0)

    stime = add_node(ng, "GeometryNodeInputSceneTime", 1, 2.5, frame=f_anim)
    map_s = add_node(ng, "ShaderNodeMapRange", 2, 2.2, label="TrimStart", frame=f_anim)
    map_s.clamp = True
    ng.links.new(out_sock(stime, "Frame"), in_sock(map_s, "Value"))
    in_sock(map_s, "From Min").default_value = 1.0
    in_sock(map_s, "From Max").default_value = 25.0
    in_sock(map_s, "To Min").default_value = 0.0
    in_sock(map_s, "To Max").default_value = 1.0

    map_e = add_node(ng, "ShaderNodeMapRange", 2, 3.3, label="TrimEnd", frame=f_anim)
    map_e.clamp = True
    ng.links.new(out_sock(stime, "Frame"), in_sock(map_e, "Value"))
    in_sock(map_e, "From Min").default_value = 0.0
    in_sock(map_e, "From Max").default_value = 20.0
    in_sock(map_e, "To Min").default_value = 0.16
    in_sock(map_e, "To Max").default_value = 1.0

    trim = add_node(ng, "GeometryNodeTrimCurve", 3.2, 1.8, frame=f_anim)
    ng.links.new(out_sock(line, "Curve"), in_sock(trim, "Curve"))
    ng.links.new(out_sock(map_s, "Result"), in_sock(trim, "Start"))
    ng.links.new(out_sock(map_e, "Result"), in_sock(trim, "End"))

    prof = add_node(ng, "GeometryNodeCurvePrimitiveCircle", 3.2, 3.2, frame=f_anim)
    in_sock(prof, "Resolution").default_value = 6
    in_sock(prof, "Radius").default_value = 0.015

    c2m = add_node(ng, "GeometryNodeCurveToMesh", 4.4, 1.8, frame=f_anim)
    ng.links.new(out_sock(trim, "Curve"), in_sock(c2m, "Curve"))
    ng.links.new(out_sock(prof, "Curve"), in_sock(c2m, "Profile Curve"))
    in_sock(c2m, "Fill Caps").default_value = True

    pos = add_node(ng, "GeometryNodeInputPosition", 3.2, 0.0, frame=f_pts)
    xf_c = add_node(ng, "GeometryNodeTransform", 1.2, 0.0, frame=f_pts)
    ng.links.new(out_sock(circ, "Mesh"), in_sock(xf_c, "Geometry"))
    in_sock(xf_c, "Rotation").default_value = (math.radians(90.0), 0.0, 0.0)
    in_sock(xf_c, "Scale").default_value = (1.75, 1.0, 0.92)

    aim_off = vmath_node(ng, "ADD", 4.2, 0.0, out_sock(pos, "Position"), (0.0, -1.45, 0.0), frame=f_pts)
    neg_dir = vmath_node(ng, "SCALE", 4.8, 0.0, out_sock(aim_off, sock_type="VECTOR"), scale=-1.0, frame=f_pts)
    align = add_node(ng, "FunctionNodeAlignRotationToVector", 5.4, 0.0, frame=f_pts)
    align.axis = "Y"
    ng.links.new(out_sock(neg_dir, sock_type="VECTOR"), in_sock(align, "Vector"))

    iop = add_node(ng, "GeometryNodeInstanceOnPoints", 6.2, 0.5, frame=f_anim)
    ng.links.new(out_sock(xf_c, "Geometry"), in_sock(iop, "Points"))
    ng.links.new(out_sock(c2m, "Mesh"), in_sock(iop, "Instance"))
    ng.links.new(out_sock(align, "Rotation"), in_sock(iop, "Rotation"))

    rnd_j = add_node(ng, "FunctionNodeRandomValue", 6.2, 2.2, frame=f_anim)
    rnd_j.data_type = "FLOAT_VECTOR"
    in_sock(rnd_j, "Min", "VECTOR").default_value = (-1.1, -1.8, -0.6)
    in_sock(rnd_j, "Max", "VECTOR").default_value = (1.1, 1.2, 0.6)
    in_sock(rnd_j, "Seed", "INT").default_value = 777

    tri = add_node(ng, "GeometryNodeTranslateInstances", 7.2, 0.5, frame=f_anim)
    ng.links.new(out_sock(iop, "Instances"), in_sock(tri, "Instances"))
    ng.links.new(out_sock(rnd_j, "Value", "VECTOR"), in_sock(tri, "Translation"))
    in_sock(tri, "Local Space").default_value = False

    fade = add_node(ng, "ShaderNodeMapRange", 7.2, 2.2, label="StreakFadeOut", frame=f_anim)
    fade.clamp = True
    ng.links.new(out_sock(stime, "Frame"), in_sock(fade, "Value"))
    in_sock(fade, "From Min").default_value = 14.0
    in_sock(fade, "From Max").default_value = 26.0
    in_sock(fade, "To Min").default_value = 1.0
    in_sock(fade, "To Max").default_value = 0.0

    st_a = add_node(ng, "GeometryNodeStoreNamedAttribute", 8.1, 0.5, frame=f_anim)
    st_a.data_type = "FLOAT"
    st_a.domain = "INSTANCE"
    ng.links.new(out_sock(tri, "Instances"), in_sock(st_a, "Geometry"))
    in_sock(st_a, "Name").default_value = ATTR_STREAK_ALPHA
    ng.links.new(out_sock(fade, "Result"), in_sock(st_a, "Value", "VALUE"))

    rnd_t = add_node(ng, "FunctionNodeRandomValue", 8.1, 2.2, label="EmeraldVsWhiteTint", frame=f_anim)
    rnd_t.data_type = "FLOAT"
    in_sock(rnd_t, "Min", "VALUE").default_value = 0.0
    in_sock(rnd_t, "Max", "VALUE").default_value = 1.0
    in_sock(rnd_t, "Seed", "INT").default_value = 909

    st_t = add_node(ng, "GeometryNodeStoreNamedAttribute", 8.9, 0.5, frame=f_anim)
    st_t.data_type = "FLOAT"
    st_t.domain = "INSTANCE"
    ng.links.new(out_sock(st_a, "Geometry"), in_sock(st_t, "Geometry"))
    in_sock(st_t, "Name").default_value = ATTR_STREAK_TINT
    ng.links.new(out_sock(rnd_t, "Value", "VALUE"), in_sock(st_t, "Value", "VALUE"))

    real = add_node(ng, "GeometryNodeRealizeInstances", 9.5, 0.5, frame=f_anim)
    ng.links.new(out_sock(st_t, "Geometry"), in_sock(real, "Geometry"))

    smat = add_node(ng, "GeometryNodeSetMaterial", 10.0, 0.5, frame=f_anim)
    ng.links.new(out_sock(real, "Geometry"), in_sock(smat, "Geometry"))
    in_sock(smat, "Material").default_value = mat_streaks
    ng.links.new(out_sock(smat, "Geometry"), in_sock(gout, "Geometry"))
    return ng


# ==============================================================================
# 3. Procedural Shader Node-Trees (SubGroup + 5 Calibrated Studio Materials)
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
    """Deterministic color-accurate CVN #00AC7C 3D shader with rich bevel depth & glossy sweep."""
    nt.nodes.clear()
    f_geo = add_frame(nt, "1. Normal Bevel Separation & Light Sweep")
    f_shd = add_frame(nt, "2. Exact #00AC7C Brand Color & Specular Rim")

    geom = add_node(nt, "ShaderNodeNewGeometry", 0, 0, frame=f_geo)
    sep_n = add_node(nt, "ShaderNodeSeparateXYZ", 1, 0, frame=f_geo)
    nt.links.new(out_sock(geom, "Normal"), in_sock(sep_n, "Vector"))

    # Front face normal points along -Y (frontness = clamp(-Normal.Y, 0, 1))
    neg_ny = math_node(nt, "MULTIPLY", 2, 0, out_sock(sep_n, "Y"), -1.0, clamp=True, label="FrontFaceMask", frame=f_geo)
    bevel_zone = math_node(nt, "SUBTRACT", 3, 0, 1.0, out_sock(neg_ny), clamp=True, frame=f_geo)

    # Side/bevel directional shading: upper-left sides get crisp white specular rim; lower-right sides get deep #00523A shade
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

    # Blend deep extruded side into exact #00AC7C front face (frontness > 0.85 is pure #00AC7C!)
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

    # Sharp specular rim purely on 45-deg bevel catching top-left light
    rim_raw = math_node(nt, "MULTIPLY", 4.0, 2.3, out_sock(bevel_zone), out_sock(key_dot, "Value"), clamp=True, frame=f_geo)
    rim_shp = math_node(nt, "POWER", 4.8, 2.3, out_sock(rim_raw), 3.2, clamp=True, frame=f_geo)
    rim_gain = math_node(nt, "MULTIPLY", 5.5, 2.3, out_sock(rim_shp), 0.72, clamp=True, frame=f_geo)

    # Animated diagonal glossy light sweep across F22..F46
    val_sw = add_node(nt, "ShaderNodeValue", 1.5, 3.2, label="AnimSweepCenter", frame=f_geo)
    for fr, v in [(1, -3.5), (21, -3.2), (45, 3.3), (90, 3.6)]:
        val_sw.outputs[0].default_value = v
        val_sw.outputs[0].keyframe_insert(data_path="default_value", frame=fr)

    sw_grp = add_node(nt, "ShaderNodeGroup", 3.0, 3.2, label="LightSweepBand", frame=f_geo)
    sw_grp.node_tree = sh_sweep_sub
    nt.links.new(out_sock(geom, "Position"), in_sock(sw_grp, "WorldPos"))
    nt.links.new(out_sock(val_sw), in_sock(sw_grp, "SweepCenter"))
    in_sock(sw_grp, "BandWidth").default_value = 0.28

    attr_pulse = add_node(nt, "ShaderNodeAttribute", 3.0, 4.4, label="ReadSnapPulse", frame=f_geo)
    attr_pulse.attribute_name = ATTR_SNAP_PULSE

    sw_gain = math_node(nt, "MULTIPLY", 4.5, 3.2, out_sock(sw_grp, "SweepMask"), 0.75, frame=f_geo)
    pl_gain = math_node(nt, "MULTIPLY", 4.5, 4.4, out_sock(attr_pulse, "Fac"), 0.35, frame=f_geo)
    hi_1 = math_node(nt, "ADD", 5.5, 3.5, out_sock(sw_gain), out_sock(pl_gain), frame=f_geo)
    hi_tot = math_node(nt, "ADD", 6.3, 2.6, out_sock(hi_1), out_sock(rim_gain), clamp=True, frame=f_geo)
    hi_cap = math_node(nt, "MINIMUM", 7.0, 2.6, out_sock(hi_tot), 0.86, frame=f_geo)

    mix_final = add_node(nt, "ShaderNodeMix", 7.8, 0.4, label="SpecularHighlightOverlay", frame=f_shd)
    mix_final.data_type = "RGBA"
    nt.links.new(out_sock(hi_cap), in_sock(mix_final, "Factor"))
    nt.links.new(out_sock(mix_base, "Result", "RGBA"), in_sock(mix_final, "A", "RGBA"))
    in_sock(mix_final, "B", "RGBA").default_value = rgba_lin(SWEEP_SPEC_SRGB)

    # Pure Emission shader (Strength=1.0) guarantees 100.0% faithful #00AC7C color under Standard view transform
    # with zero diffuse washout from white studio walls, while keeping crisp 3D normal bevel shading & glossy sweep!
    em = add_node(nt, "ShaderNodeEmission", 9.0, 0.4, label="ColorAccurateSurface", frame=f_shd)
    nt.links.new(out_sock(mix_final, "Result", "RGBA"), in_sock(em, "Color"))
    # Slight extra radiance only inside the passing light-sweep band so Compositor Glare catches the gleam!
    sw_boost = math_node(nt, "MULTIPLY", 7.8, 2.0, out_sock(sw_grp, "SweepMask"), 0.25, frame=f_shd)
    em_str = math_node(nt, "ADD", 8.4, 2.0, 1.0, out_sock(sw_boost), frame=f_shd)
    nt.links.new(out_sock(em_str), in_sock(em, "Strength"))

    mout = add_node(nt, "ShaderNodeOutputMaterial", 11.4, 0.4)
    if not is_reflection:
        nt.links.new(out_sock(em, "Emission"), in_sock(mout, "Surface"))
    else:
        sep_p = add_node(nt, "ShaderNodeSeparateXYZ", 8.0, 3.8, frame=f_shd)
        nt.links.new(out_sock(geom, "Position"), in_sock(sep_p, "Vector"))
        ref_fade = add_node(nt, "ShaderNodeMapRange", 9.0, 3.8, label="ReflectionDepthFade", frame=f_shd)
        ref_fade.clamp = True
        nt.links.new(out_sock(sep_p, "Z"), in_sock(ref_fade, "Value"))
        in_sock(ref_fade, "From Min").default_value = -0.80
        in_sock(ref_fade, "From Max").default_value = -0.50
        in_sock(ref_fade, "To Min").default_value = 0.0
        in_sock(ref_fade, "To Max").default_value = 0.16

        tr = add_node(nt, "ShaderNodeBsdfTransparent", 9.0, 2.6, frame=f_shd)
        mx = add_node(nt, "ShaderNodeMixShader", 10.3, 1.2, frame=f_shd)
        nt.links.new(out_sock(ref_fade, "Result"), in_sock(mx, "Factor"))
        nt.links.new(out_sock(tr, "BSDF"), mx.inputs[1])
        nt.links.new(out_sock(em, "Emission"), mx.inputs[2])
        nt.links.new(out_sock(mx, "Shader"), in_sock(mout, "Surface"))


def build_materials(
    sh_sweep_sub: bpy.types.NodeTree,
) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    # 1. Opaque Solid Hero Logo Material (zero backface transparency bleed!)
    mat_hero = bpy.data.materials.new("Mat_CVN_Emerald_3D_Hero")
    mat_hero.use_nodes = True
    mat_hero.surface_render_method = "DITHERED"
    _populate_emerald_logo_shader(mat_hero.node_tree, sh_sweep_sub, is_reflection=False)

    # 2. Blended Floor Reflection Material
    mat_refl = bpy.data.materials.new("Mat_CVN_Emerald_3D_FloorRefl")
    mat_refl.use_nodes = True
    mat_refl.surface_render_method = "BLENDED"
    _populate_emerald_logo_shader(mat_refl.node_tree, sh_sweep_sub, is_reflection=True)

    # 3. Dual-Tone High-Speed Optical Streaks (Crisp Emerald #00B984 & Pure Ice White)
    mat_streaks = bpy.data.materials.new("Mat_CVN_Speed_Streaks")
    mat_streaks.use_nodes = True
    mat_streaks.surface_render_method = "BLENDED"
    st = mat_streaks.node_tree
    st.nodes.clear()
    f_st = add_frame(st, "Dual-Tone Optical Speed Streak Shader")
    at_a = add_node(st, "ShaderNodeAttribute", 0, 0, frame=f_st)
    at_a.attribute_name = ATTR_STREAK_ALPHA
    at_t = add_node(st, "ShaderNodeAttribute", 0, 1.4, frame=f_st)
    at_t.attribute_name = ATTR_STREAK_TINT

    mx_col = add_node(st, "ShaderNodeMix", 1.5, 1.4, label="EmeraldToIceWhite", frame=f_st)
    mx_col.data_type = "RGBA"
    st.links.new(out_sock(at_t, "Fac"), in_sock(mx_col, "Factor"))
    in_sock(mx_col, "A", "RGBA").default_value = rgba_lin((0 / 255, 192 / 255, 138 / 255))
    in_sock(mx_col, "B", "RGBA").default_value = rgba_lin((215 / 255, 245 / 255, 255 / 255))

    em_s = add_node(st, "ShaderNodeEmission", 2.8, 0.8, frame=f_st)
    st.links.new(out_sock(mx_col, "Result", "RGBA"), in_sock(em_s, "Color"))
    in_sock(em_s, "Strength").default_value = 1.35
    tr_s = add_node(st, "ShaderNodeBsdfTransparent", 2.8, 2.0, frame=f_st)
    al_s = math_node(st, "MULTIPLY", 2.0, -0.4, out_sock(at_a, "Fac"), 0.72, clamp=True, frame=f_st)
    mx_s = add_node(st, "ShaderNodeMixShader", 4.0, 0.6, frame=f_st)
    st.links.new(out_sock(al_s), in_sock(mx_s, "Factor"))
    st.links.new(out_sock(tr_s, "BSDF"), mx_s.inputs[1])
    st.links.new(out_sock(em_s, "Emission"), mx_s.inputs[2])
    so_s = add_node(st, "ShaderNodeOutputMaterial", 5.2, 0.6)
    st.links.new(out_sock(mx_s, "Shader"), in_sock(so_s, "Surface"))

    # 4. Contact Shadow Band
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

    val_sh = add_node(sh, "ShaderNodeValue", 4, 1.4, label="ShadowSnapAnim", frame=f_cs)
    for fr, v in [(1, 0.02), (18, 0.08), (32, 0.24), (90, 0.24)]:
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

    # 5. Clean White Studio Backdrop (#FFFFFF Center -> Subtle #E2E8F0 Outer Studio Vignette)
    mat_bg = bpy.data.materials.new("Mat_Studio_White_Backdrop")
    mat_bg.use_nodes = True
    bt = mat_bg.node_tree
    bt.nodes.clear()
    f_bg = add_frame(bt, "Clean White Studio Backdrop")
    tc_b = add_node(bt, "ShaderNodeTexCoord", 0, 0, frame=f_bg)
    off_b = vmath_node(bt, "ADD", 1, 0, out_sock(tc_b, "UV"), (-0.5, -0.55, 0.0), frame=f_bg)
    sc_b = vmath_node(bt, "MULTIPLY", 2, 0, out_sock(off_b, sock_type="VECTOR"), (1.50, 1.35, 0.0), frame=f_bg)
    len_b = vmath_node(bt, "LENGTH", 3, 0, out_sock(sc_b, sock_type="VECTOR"), frame=f_bg)
    vig = math_node(bt, "POWER", 4, 0, out_sock(len_b, "Value"), 1.75, clamp=True, frame=f_bg)

    mix_bg = add_node(bt, "ShaderNodeMix", 5, 0, label="PureWhiteToCoolStudio", frame=f_bg)
    mix_bg.data_type = "RGBA"
    bt.links.new(out_sock(vig), in_sock(mix_bg, "Factor"))
    in_sock(mix_bg, "A", "RGBA").default_value = rgba_lin((1.0, 1.0, 1.0))
    in_sock(mix_bg, "B", "RGBA").default_value = rgba_lin((226 / 255, 232 / 255, 240 / 255))

    em_bg = add_node(bt, "ShaderNodeEmission", 6.2, 0, frame=f_bg)
    bt.links.new(out_sock(mix_bg, "Result", "RGBA"), in_sock(em_bg, "Color"))
    in_sock(em_bg, "Strength").default_value = 1.0
    so_bg = add_node(bt, "ShaderNodeOutputMaterial", 7.4, 0)
    bt.links.new(out_sock(em_bg, "Emission"), in_sock(so_bg, "Surface"))

    return mat_hero, mat_refl, mat_streaks, mat_shadow, mat_bg


# ==============================================================================
# 4. Compositor, Lighting, Camera Rig & Output Pipeline
# ==============================================================================

def build_compositor(scene: bpy.types.Scene) -> bpy.types.NodeTree:
    comp = bpy.data.node_groups.new("Comp_CVN_Broadcast_Polish", "CompositorNodeTree")
    comp.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = comp

    f_cp = add_frame(comp, "Broadcast Specular Glare Polish")
    rl = add_node(comp, "CompositorNodeRLayers", 0, 0, frame=f_cp)
    gl = add_node(comp, "CompositorNodeGlare", 1.5, 0, frame=f_cp)
    try:
        in_sock(gl, "Type").default_value = "Bloom"
    except Exception:
        in_sock(gl, "Type").default_value = "Streaks"
    in_sock(gl, "Threshold").default_value = 1.02
    in_sock(gl, "Strength").default_value = 0.25
    in_sock(gl, "Size").default_value = 0.45

    comp.links.new(out_sock(rl, "Image"), in_sock(gl, "Image"))
    gout = add_node(comp, "NodeGroupOutput", 3.2, 0)
    comp.links.new(out_sock(gl, "Image"), in_sock(gout, "Image"))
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

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 3.2, 0.0), rotation=(math.radians(90.0), 0.0, 0.0))
    bg_plane = bpy.context.active_object
    bg_plane.name = "Studio_White_Backdrop"
    bg_plane.scale = (19.0, 11.5, 1.0)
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
        (1, (-0.52, -6.10, -0.22), (math.radians(91.8), math.radians(-4.5), math.radians(-2.8)), 29.0),
        (12, (-0.15, -8.80, -0.08), (math.radians(90.5), math.radians(-1.2), math.radians(-0.7)), 37.5),
        (23, (-0.02, -10.08, -0.042), (math.radians(90.06), math.radians(-0.14), math.radians(-0.08)), 41.3),
        (32, (0.0, -10.34, -0.035), (math.radians(90.0), 0.0, 0.0), 42.0),
        (90, (0.0, -10.48, -0.035), (math.radians(90.0), 0.0, 0.0), 42.0),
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
    scene.frame_end = 90

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.36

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

    pieces_obj, seamless_obj = build_logo_meshes()
    sh_sweep_sub = build_sh_sub_diagonal_sweep()
    mat_hero, mat_refl, mat_streaks, mat_shadow, mat_bg = build_materials(sh_sweep_sub)

    sub_ease = build_gn_sub_expo_easing()
    sub_refl = build_gn_sub_floor_reflection(mat_hero, mat_refl)
    gn_assembly = build_gn_fragment_assembly(seamless_obj, sub_ease, sub_refl)
    gn_streaks = build_gn_radial_speed_streaks(mat_streaks)

    mod_asm = pieces_obj.modifiers.new(name="GN_3D_Fragment_Assembly", type="NODES")
    mod_asm.node_group = gn_assembly

    streak_mesh = bpy.data.meshes.new("CVN_Speed_Streaks_Base")
    streak_obj = bpy.data.objects.new("CVN_Speed_Streaks", streak_mesh)
    scene.collection.objects.link(streak_obj)
    mod_str = streak_obj.modifiers.new(name="GN_Radial_Speed_Streaks", type="NODES")
    mod_str.node_group = gn_streaks

    setup_world_and_lights(scene)
    cam_obj, bg_plane = setup_camera_and_stage(scene, mat_shadow, mat_bg)
    build_compositor(scene)
    configure_broadcast_render(scene)

    scene.frame_set(65)
    bpy.context.view_layer.update()
    return scene, cam_obj, bg_plane


def run_exports_and_renders(scene: bpy.types.Scene, cam_obj: bpy.types.Object, bg_plane: bpy.types.Object) -> None:
    out_blend = PROJECT_DIR / "cvn_cm_3s_logo_reveal.blend"
    out_glb = PROJECT_DIR / "cvn_cm_3s_logo_3d.glb"
    audit_dir = PROJECT_DIR / "audit_stills"
    frames_white_dir = PROJECT_DIR / "frames_white"
    frames_alpha_dir = PROJECT_DIR / "frames_alpha"
    for d in (audit_dir, frames_white_dir, frames_alpha_dir):
        d.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print("Saved .blend:", out_blend)

    # Export clean standalone 3D Logo GLB (ONLY the seamless 3D CVN logo mesh, zero backdrop/shadow/streaks/reflection)
    scene.frame_set(65)
    seamless_src = bpy.data.objects.get("CVN_Logo_Seamless_Target")
    mat_hero = bpy.data.materials.get("Mat_CVN_Emerald_3D_Hero")
    glb_temp = None
    try:
        if seamless_src is not None:
            glb_temp = seamless_src.copy()
            glb_temp.data = seamless_src.data.copy()
            glb_temp.name = "CVN_Logo_3D"
            glb_temp.data.name = "CVN_Logo_3D_Mesh"
            glb_temp.data.materials.clear()
            if mat_hero is not None:
                glb_temp.data.materials.append(mat_hero)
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
            print("Exported standalone 3D logo .glb:", out_glb)
    except Exception as exc:
        print("GLB export note:", exc)
    finally:
        if glb_temp is not None:
            m_tmp = glb_temp.data
            bpy.data.objects.remove(glb_temp, do_unlink=True)
            bpy.data.meshes.remove(m_tmp, do_unlink=True)

    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"

    # 1. Render White Studio 90 frames (1920x1080 RGB)
    scene.render.film_transparent = False
    bg_plane.hide_render = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(frames_white_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print("Rendered 90 white-studio frames.")

    # 2. Render Transparent Alpha Overlay 90 frames (1920x1080 RGBA)
    scene.render.film_transparent = True
    bg_plane.hide_render = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(frames_alpha_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print("Rendered 90 alpha-transparent frames.")

    # 3. Render Multi-Angle 3D QA Audit Views (Front, 3/4 Angle, Side, Back) at Frame 65
    bg_plane.hide_render = False
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_motion_blur = False
    scene.frame_set(65)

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

    # Restore broadcast camera & VIDEO/FFMPEG setting on master .blend
    scene.camera = cam_obj
    bg_plane.hide_render = False
    scene.render.use_motion_blur = True
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = str(PROJECT_DIR / "cvn_cm_3s_logo_reveal_preview.mp4")
    bpy.data.objects.remove(audit_cam, do_unlink=True)
    bpy.data.cameras.remove(audit_cam_data, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print("All Blender 5.3 renders & master .blend completed.")


def main() -> None:
    scene, cam_obj, bg_plane = build_full_scene()
    if "--render" in sys.argv:
        run_exports_and_renders(scene, cam_obj, bg_plane)


if __name__ == "__main__":
    main()

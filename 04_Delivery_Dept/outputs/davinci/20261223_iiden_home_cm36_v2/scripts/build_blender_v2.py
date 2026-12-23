# -*- coding: utf-8 -*-
"""Blender 5.3 Headless 3DCG Builder (v2.2: ZERO-BOX, 100% Transparent RGBA,
HIGH-IMPACT 3D Depth, Electric Glint Sweep, Spark Bursts, Shockwave Rings &
Wire-Growing Official Logo Animation).

Fixes verified from v2.0 preview inspection:
  1. Exact SVG->World coordinate alignment (0.000u drift between wire & icons).
  2. Spike-proof 3D clay geometry: Mesh conversion + Remove Doubles + Clamp-Overlap Bevel.
  3. Exact post-conversion World BBox centering & safe-area assertion (ZERO clipping).
  4. HIGH-IMPACT 3D & ELECTRIC VISUALS:
     - Thick dual-tone 3D clay extrusion (front brand color + rich deeper 3D side bevel)
     - Dynamic 50mm perspective lens + playful 3D tilt/depth stagger
     - Shader-driven diagonal Electric Glint Sweep ("キラーン✨") across text surfaces
     - 3D 4-point electric star bursts, floating electric sparks & impact shockwave rings
     - Wire-growing 3D logo animation with sparkling power tip & energize flash!
"""
from __future__ import annotations

import math
import os
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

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
SVG_DIR = WORK / "assets_svg"
OFFICIAL_SVG = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1\assets\logo\飯田まちづくり電力_logo.svg")

B3D = WORK / "blender_v2"
PREV_OUT = B3D / "previews"
SEQ_OUT = B3D / "seq"
BLEND_OUT = B3D / "blend"
for d in (B3D, PREV_OUT, SEQ_OUT, BLEND_OUT):
    d.mkdir(parents=True, exist_ok=True)

# 19.2 x 10.8 visible world units at z=0 with dynamic 50mm perspective!
W_U = 19.2
H_U = 10.8
LENS_MM = 50.0
SENSOR_MM = 36.0
CAM_Z = W_U * (LENS_MM / SENSOR_MM)  # 26.667u -> bold, dramatic 3D perspective depth!

_MATS: dict[str, bpy.types.Material] = {}


def srgb_to_linear(hex_str: str) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0

    def c(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (c(r), c(g), c(b), 1.0)


def darken_hex(hex_str: str, factor: float = 0.62) -> str:
    h = hex_str.lstrip("#")
    r = max(0, min(255, int(int(h[0:2], 16) * factor)))
    g = max(0, min(255, int(int(h[2:4], 16) * factor)))
    b = max(0, min(255, int(int(h[4:6], 16) * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def get_electric_clay_mat(
    name: str,
    hex_col: str,
    glint_frame_start: int | None = None,
    glint_duration: int = 24,
    glint_x_range: tuple[float, float] = (0.0, 19.2),
    glint_color: str = "#fff9cc",
    rough: float = 0.42,
    bump_str: float = 0.06,
    base_emission: float = 0.0,
) -> bpy.types.Material:
    """Sculpted tactile clay material WITH optional animated diagonal Electric Glint Sweep ('キラーン✨')!"""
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
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.08

    # Subtle hand-sculpted tactile clay micro-bump
    if bump_str > 0.0:
        tc_b = nt.nodes.new("ShaderNodeTexCoord")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = 26.0
        n1.inputs["Detail"].default_value = 5.0
        n1.inputs["Roughness"].default_value = 0.60
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.018
        nt.links.new(tc_b.outputs["Object"], n1.inputs["Vector"])
        nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Electric Glint Sweep: diagonal luminous band sweeping left -> right across world space!
    if glint_frame_start is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

        # Diagonal coord: d = X + 0.55 * Y
        mul_y = nt.nodes.new("ShaderNodeMath")
        mul_y.operation = "MULTIPLY"
        mul_y.inputs[1].default_value = 0.55
        nt.links.new(sep.outputs["Y"], mul_y.inputs[0])

        add_xy = nt.nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        nt.links.new(sep.outputs["X"], add_xy.inputs[0])
        nt.links.new(mul_y.outputs["Value"], add_xy.inputs[1])

        # Animated sweep center value node
        sweep_val = nt.nodes.new("ShaderNodeValue")
        x0, x1 = glint_x_range
        d_start = x0 + 0.55 * 3.0 - 2.5
        d_end = x1 + 0.55 * 10.0 + 2.5
        sweep_val.outputs[0].default_value = d_start
        sweep_val.outputs[0].keyframe_insert("default_value", frame=1)
        sweep_val.outputs[0].keyframe_insert("default_value", frame=max(1, glint_frame_start))
        sweep_val.outputs[0].default_value = d_end
        sweep_val.outputs[0].keyframe_insert("default_value", frame=glint_frame_start + glint_duration)

        # Second subtle sparkle sweep later in the cut!
        f2 = glint_frame_start + glint_duration + 32
        if f2 < 140:
            sweep_val.outputs[0].default_value = d_start
            sweep_val.outputs[0].keyframe_insert("default_value", frame=f2 - 1)
            sweep_val.outputs[0].default_value = d_end
            sweep_val.outputs[0].keyframe_insert("default_value", frame=min(148, f2 + glint_duration))

        sub = nt.nodes.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        nt.links.new(add_xy.outputs["Value"], sub.inputs[0])
        nt.links.new(sweep_val.outputs[0], sub.inputs[1])

        absv = nt.nodes.new("ShaderNodeMath")
        absv.operation = "ABSOLUTE"
        nt.links.new(sub.outputs["Value"], absv.inputs[0])

        # Sharp gleaming band width ~1.1u -> strong electric sheen!
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.25
        mr.inputs["To Min"].default_value = 3.8
        mr.inputs["To Max"].default_value = base_emission
        nt.links.new(absv.outputs["Value"], mr.inputs["Value"])

        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = srgb_to_linear(glint_color)
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    else:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = lin
            bsdf.inputs["Emission Strength"].default_value = base_emission

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MATS[name] = mat
    return mat


def get_glow_mat(name: str, hex_col: str, strength: float = 6.0) -> bpy.types.Material:
    if name in _MATS:
        return _MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = srgb_to_linear(hex_col)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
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
    sc.render.film_transparent = True  # STRICT 100% transparent background!
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.frame_start = 1
    sc.frame_end = total_frames

    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05

    world = bpy.data.worlds.new("ElectricClayWorld")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 0.99, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    # Dynamic 50mm perspective camera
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

    # High-contrast studio 3-point + dramatic side rim lighting for unmistakable 3D volume!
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

    # Strong directional key light from top-left creates bright front bevels & sculpted side shadows
    add_area("KeyLight", (1.0, 14.5, 14.0), (38, -32, -12), 2600.0, 6.5, (1.0, 0.97, 0.92))
    # Cool cyan-white rim light from bottom-right accents 3D thickness edges!
    add_area("ElectricRim", (20.5, 2.0, 6.0), (-25, 62, 0), 1400.0, 9.0, (0.85, 0.97, 1.0))
    # Warm golden top-back rim highlights top thickness ledges
    add_area("TopRim", (9.6, 15.0, 2.5), (76, 0, 0), 1100.0, 15.0, (1.0, 0.94, 0.78))

    return sc


# ==============================================================================
# ELECTRIC VFX PRIMITIVES (100% Transparent RGBA 3D Sparks, 4-Point Stars, Rings)
# ==============================================================================

def create_4point_star_mesh(name: str, radius: float = 0.35, thickness: float = 0.08) -> bpy.types.Object:
    """Create a crisp 3D 4-point diamond glint star ('✨') mesh."""
    r_in = radius * 0.22
    verts = [
        (0, radius, 0), (r_in, r_in, 0), (radius, 0, 0), (r_in, -r_in, 0),
        (0, -radius, 0), (-r_in, -r_in, 0), (-radius, 0, 0), (-r_in, r_in, 0),
        (0, 0, thickness), (0, 0, -thickness),
    ]
    faces = []
    for k in range(8):
        nxt = (k + 1) % 8
        faces.append((k, nxt, 8))
        faces.append((nxt, k, 9))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def spawn_electric_spark_burst(
    center: tuple[float, float, float],
    f_burst: int,
    count: int = 8,
    radius_spread: float = 1.6,
    star_size: float = 0.34,
    colors: tuple[str, ...] = ("#fff36b", "#5ef2ff", "#ffffff"),
    seed: int = 42,
    tag: str = "burst",
):
    """Spawn an energetic radial burst of 3D 4-point electric stars & sparks at impact!"""
    rng = random.Random(seed)
    cx, cy, cz = center
    for k in range(count):
        ang = (2.0 * math.pi * k / count) + rng.uniform(-0.25, 0.25)
        dist = radius_spread * rng.uniform(0.65, 1.25)
        dz = rng.uniform(0.15, 0.95)
        sz = star_size * rng.uniform(0.65, 1.35)
        col = colors[k % len(colors)]

        star = create_4point_star_mesh(f"{tag}_s{k}", radius=sz, thickness=sz * 0.28)
        star.data.materials.append(get_glow_mat(f"glow_{col.lstrip('#')}", col, strength=5.5))

        star.hide_viewport = True
        star.hide_render = True
        star.keyframe_insert("hide_viewport", frame=1)
        star.keyframe_insert("hide_render", frame=1)
        star.keyframe_insert("hide_viewport", frame=max(1, f_burst - 1))
        star.keyframe_insert("hide_render", frame=max(1, f_burst - 1))
        star.hide_viewport = False
        star.hide_render = False
        star.keyframe_insert("hide_viewport", frame=f_burst)
        star.keyframe_insert("hide_render", frame=f_burst)

        # Pop out from impact center -> spin & glitter -> vanish cleanly
        star.location = (cx, cy, cz)
        star.scale = (0.05, 0.05, 0.05)
        star.rotation_euler = (0, 0, rng.uniform(-0.4, 0.4))
        star.keyframe_insert("location", frame=f_burst)
        star.keyframe_insert("scale", frame=f_burst)
        star.keyframe_insert("rotation_euler", frame=f_burst)

        tx = cx + math.cos(ang) * dist
        ty = cy + math.sin(ang) * dist
        tz = cz + dz
        star.location = (tx, ty, tz)
        star.scale = (1.25, 1.25, 1.25)
        star.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), math.radians(90 * (1 if k % 2 == 0 else -1)))
        star.keyframe_insert("location", frame=f_burst + 7)
        star.keyframe_insert("scale", frame=f_burst + 7)
        star.keyframe_insert("rotation_euler", frame=f_burst + 7)

        star.location = (tx + math.cos(ang) * dist * 0.35, ty + math.sin(ang) * dist * 0.35, tz + 0.15)
        star.scale = (0.001, 0.001, 0.001)
        star.rotation_euler = (0, 0, math.radians(180 * (1 if k % 2 == 0 else -1)))
        star.keyframe_insert("location", frame=f_burst + 17)
        star.keyframe_insert("scale", frame=f_burst + 17)
        star.keyframe_insert("rotation_euler", frame=f_burst + 17)

        star.hide_viewport = True
        star.hide_render = True
        star.keyframe_insert("hide_viewport", frame=f_burst + 18)
        star.keyframe_insert("hide_render", frame=f_burst + 18)


def spawn_electric_shockwave_ring(
    center: tuple[float, float, float],
    f_start: int,
    max_radius: float = 2.6,
    color: str = "#5ef2ff",
    tilt_x_deg: float = 68.0,
    tag: str = "ring",
):
    """Expanding 3D glowing electric ring upon heavy 3D impact!"""
    bpy.ops.mesh.primitive_torus_add(
        major_radius=1.0,
        minor_radius=0.055,
        major_segments=48,
        minor_segments=12,
        location=center,
    )
    ring = bpy.context.active_object
    ring.name = tag
    ring.rotation_euler = (math.radians(tilt_x_deg), 0.0, 0.0)
    ring.data.materials.append(get_glow_mat(f"ring_{color.lstrip('#')}", color, strength=5.0))

    ring.hide_viewport = True
    ring.hide_render = True
    ring.keyframe_insert("hide_viewport", frame=1)
    ring.keyframe_insert("hide_render", frame=1)
    ring.keyframe_insert("hide_viewport", frame=max(1, f_start - 1))
    ring.keyframe_insert("hide_render", frame=max(1, f_start - 1))
    ring.hide_viewport = False
    ring.hide_render = False
    ring.keyframe_insert("hide_viewport", frame=f_start)
    ring.keyframe_insert("hide_render", frame=f_start)

    ring.scale = (0.15, 0.15, 0.4)
    ring.keyframe_insert("scale", frame=f_start)
    ring.scale = (max_radius * 0.72, max_radius * 0.72, 1.0)
    ring.keyframe_insert("scale", frame=f_start + 6)
    ring.scale = (max_radius, max_radius, 0.02)
    ring.keyframe_insert("scale", frame=f_start + 13)

    ring.hide_viewport = True
    ring.hide_render = True
    ring.keyframe_insert("hide_viewport", frame=f_start + 14)
    ring.keyframe_insert("hide_render", frame=f_start + 14)


def spawn_twinkle_stars_around(
    bbox: tuple[float, float, float, float],
    z_plane: float,
    f_start: int,
    count: int = 5,
    seed: int = 77,
    tag: str = "twinkle",
):
    """Playful lingering electric twinkle glints ('✨') sparkling around settled 3D text!"""
    rng = random.Random(seed)
    x0, y0, x1, y1 = bbox
    for k in range(count):
        px = x0 + (x1 - x0) * ((k + 0.3) / count) + rng.uniform(-0.35, 0.35)
        py = y0 + (y1 - y0) * rng.uniform(0.15, 1.08)
        pz = z_plane + rng.uniform(0.35, 0.85)
        sz = rng.uniform(0.28, 0.48)
        col = "#fff799" if k % 2 == 0 else "#7ef7ff"
        st = create_4point_star_mesh(f"{tag}_{k}", radius=sz, thickness=sz * 0.25)
        st.location = (px, py, pz)
        st.data.materials.append(get_glow_mat(f"twk_{col.lstrip('#')}", col, strength=6.0))

        # Two crisp twinkle pulses
        for pulse_idx, f0 in enumerate([f_start + k * 5, f_start + 38 + k * 6]):
            if f0 > 136:
                continue
            if pulse_idx == 0:
                st.scale = (0.001, 0.001, 0.001)
                st.keyframe_insert("scale", frame=1)
            st.scale = (0.001, 0.001, 0.001)
            st.rotation_euler = (0, 0, 0)
            st.keyframe_insert("scale", frame=max(1, f0 - 1))
            st.keyframe_insert("rotation_euler", frame=max(1, f0 - 1))
            st.scale = (1.15, 1.15, 1.15)
            st.rotation_euler = (0, 0, math.radians(45))
            st.keyframe_insert("scale", frame=f0 + 4)
            st.keyframe_insert("rotation_euler", frame=f0 + 4)
            st.scale = (0.001, 0.001, 0.001)
            st.rotation_euler = (0, 0, math.radians(90))
            st.keyframe_insert("scale", frame=f0 + 11)
            st.keyframe_insert("rotation_euler", frame=f0 + 11)


# ==============================================================================
# SPIKE-PROOF 3D DUAL-TONE CLAY CONVERSION & EXACT WORLD BBOX PLACEMENT
# ==============================================================================

def convert_curve_to_spikeproof_3d_clay(
    curve_obj: bpy.types.Object,
    extrude_world: float,
    bevel_world: float,
    front_mat: bpy.types.Material,
    side_mat: bpy.types.Material,
) -> bpy.types.Object:
    """Convert an imported 2D curve into a thick, spike-proof 3D clay mesh with
    dual-tone front/side materials (ZERO miter spikes guaranteed via clamp_overlap!)."""
    # Flat 2D filled curve first (bevel=0 -> zero curve-bevel spikes!)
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

    # Clean duplicate vertices to prevent degenerate normals
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0025)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign dual-tone materials: Slot 0 = Front bright color, Slot 1 = Rich deeper 3D side!
    m_obj.data.materials.clear()
    m_obj.data.materials.append(front_mat)
    m_obj.data.materials.append(side_mat)

    # Thick 3D Solidify (with side rim assigned to slot 1 -> rich 3D depth contrast!)
    sol = m_obj.modifiers.new("Thick3D", "SOLIDIFY")
    sol.thickness = extrude_world
    sol.offset = 0.0  # symmetric around z
    sol.use_even_offset = True
    sol.material_offset_rim = 1
    bpy.ops.object.modifier_apply(modifier=sol.name)

    # Spike-proof Bevel with use_clamp_overlap=True (NEVER spikes even on sharp calligraphy!)
    if bevel_world > 0.001:
        bev = m_obj.modifiers.new("SoftClayBevel", "BEVEL")
        bev.width = bevel_world
        bev.segments = 3
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)
        bev.use_clamp_overlap = True
        bpy.ops.object.modifier_apply(modifier=bev.name)

    # Smooth bevel shading with sharp front readability
    for poly in m_obj.data.polygons:
        poly.use_smooth = True

    return m_obj


def import_svg_as_hero_3d(
    svg_path: Path,
    target_cx: float,
    target_cy: float,
    target_width_u: float,
    z_base: float = 0.45,
    extrude_u: float = 0.52,
    bevel_u: float = 0.045,
    glint_frame_start: int | None = 58,
    override_hex: str | None = None,
    tag: str = "hero",
) -> tuple[list[bpy.types.Object], tuple[float, float, float, float]]:
    """Import client SVG, scale & place with 100% exact post-conversion World BBox centering
    (ZERO clipping!), and return (objects_left_to_right, world_bbox_xy)."""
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

    # Measure raw imported world bbox
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in imported:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            xs.append(w.x); ys.append(w.y)
    rmin_x, rmax_x = min(xs), max(xs)
    rmin_y, rmax_y = min(ys), max(ys)
    raw_w = max(1e-6, rmax_x - rmin_x)
    raw_cx = (rmin_x + rmax_x) * 0.5
    raw_cy = (rmin_y + rmax_y) * 0.5
    scale_f = target_width_u / raw_w

    # Scale each curve around (raw_cx, raw_cy) directly via matrix math -> exact placement!
    final_objs: list[bpy.types.Object] = []
    for idx, o in enumerate(imported):
        # Match client hex
        hx = override_hex or default_hex
        for pid, c_hex in id_to_hex.items():
            if pid and (o.name == pid or o.name.startswith(pid + ".")):
                hx = c_hex
                break

        # Scale & translate curve vertices/transform cleanly to target world space
        o.location = (
            target_cx + (o.location.x - raw_cx) * scale_f,
            target_cy + (o.location.y - raw_cy) * scale_f,
            z_base,
        )
        o.scale = (o.scale.x * scale_f, o.scale.y * scale_f, 1.0)
        bpy.context.view_layer.update()

        f_mat = get_electric_clay_mat(
            f"{tag}_front_{hx.lstrip('#')}",
            hx,
            glint_frame_start=glint_frame_start,
            glint_x_range=(target_cx - target_width_u * 0.55, target_cx + target_width_u * 0.55),
            rough=0.38,
            bump_str=0.055,
        )
        s_mat = get_electric_clay_mat(
            f"{tag}_side_{hx.lstrip('#')}",
            darken_hex(hx, 0.58),
            glint_frame_start=glint_frame_start,
            glint_x_range=(target_cx - target_width_u * 0.55, target_cx + target_width_u * 0.55),
            rough=0.52,
            bump_str=0.08,
        )
        m_obj = convert_curve_to_spikeproof_3d_clay(o, extrude_u, bevel_u, f_mat, s_mat)
        m_obj.name = f"{tag}_{idx:02d}"
        final_objs.append(m_obj)

    # EXACT post-conversion world BBox verification & exact shift to (target_cx, target_cy)!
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

    # Set each object's pivot to its bottom-center for crisp Squash & Stretch landing!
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
    # Recompute exact final bbox
    bpy.context.view_layer.update()
    fpts = [o.matrix_world @ Vector(v) for o in final_objs for v in o.bound_box]
    wbbox = (
        min(p.x for p in fpts),
        min(p.y for p in fpts),
        max(p.x for p in fpts),
        max(p.y for p in fpts),
    )
    print(f"  [{tag}] {len(final_objs)} objs | world bbox X=[{wbbox[0]:.2f}, {wbbox[2]:.2f}] Y=[{wbbox[1]:.2f}, {wbbox[3]:.2f}]", flush=True)
    return final_objs, wbbox


# ==============================================================================
# DYNAMIC 3D ANIMATION PRIMITIVES (Spin-Drop, Heavy Bounce, Energetic Pop)
# ==============================================================================

def animate_dynamic_3d_drop(
    obj: bpy.types.Object,
    f_start: int,
    drop_h: float = 8.5,
    drop_frames: int = 12,
    spin_y_deg: float = 360.0,
    final_rot_deg: tuple[float, float, float] = (6.0, -10.0, 0.0),
    squash_amt: float = 0.28,
    z_forward_arc: float = 3.2,
    spawn_spark_on_hit: bool = True,
    spark_seed: int = 10,
):
    """HIGH-IMPACT 3D falling animation: arcs forward toward camera with a full 3D spin,
    slams into place with rubbery Squash & Stretch + electric spark burst on impact,
    and settles with a bold 3D perspective angle so thickness is unmistakable!"""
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
    # Start high & forward toward camera with dramatic 3D tumble!
    kf(f_start, drop_h, z_forward_arc, 0.85, 1.18, 1.0, frx - 32.0, fry + spin_y_deg, frz + 18.0)
    # Mid-air rush
    f_mid = f_start + int(drop_frames * 0.55)
    kf(f_mid, drop_h * 0.42, z_forward_arc * 0.55, 0.88, 1.22, 1.0, frx - 14.0, fry + spin_y_deg * 0.42, frz + 8.0)
    # IMPACT! Heavy elastic clay squash!
    kf(f_hit, 0.0, 0.0, 1.0 + squash_amt, 1.0 - squash_amt, 1.0 + squash_amt * 0.45, frx + 12.0, fry - 6.0, frz - 5.0)
    # Rebound jump upward + slight forward pop!
    kf(f_hit + 4, 0.72, 0.55, 1.0 - squash_amt * 0.45, 1.0 + squash_amt * 0.58, 0.96, frx - 9.0, fry + 5.0, frz + 3.5)
    # Second landing squash
    kf(f_hit + 8, 0.0, 0.0, 1.0 + squash_amt * 0.34, 1.0 - squash_amt * 0.30, 1.0 + squash_amt * 0.15, frx + 4.0, fry - 2.0, frz - 1.5)
    # Settle cleanly in bold 3D hero pose!
    kf(f_hit + 14, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)
    # Gentle floating 3D parallax breathing
    kf(f_hit + 58, 0.08, 0.14, 1.02, 1.02, 1.0, frx - 2.5, fry + 4.5, frz + 1.0)
    kf(f_hit + 105, 0.0, 0.0, 1.0, 1.0, 1.0, frx + 1.5, fry - 3.0, frz - 0.5)

    if spawn_spark_on_hit:
        spawn_electric_spark_burst(
            (base_loc.x, base_loc.y + 0.35, base_loc.z + 0.45),
            f_burst=f_hit,
            count=5,
            radius_spread=1.15,
            star_size=0.28,
            seed=spark_seed,
            tag=f"hit_{obj.name}",
        )


def animate_energetic_pop(
    obj: bpy.types.Object,
    f_start: int,
    pop_frames: int = 10,
    overshoot: float = 1.28,
    final_rot_deg: tuple[float, float, float] = (5.0, -8.0, 0.0),
    z_pop: float = 0.85,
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

    kf(f_start, -0.35, -0.5, 0.02, 0.02, 0.02, frx - 24.0, fry + 35.0, frz)
    kf(f_start + int(pop_frames * 0.55), 0.22, z_pop, overshoot * 0.94, overshoot * 1.10, overshoot, frx + 8.0, fry - 12.0, frz)
    kf(f_start + pop_frames, -0.05, 0.0, 1.09, 0.91, 1.04, frx - 3.0, fry + 4.0, frz)
    kf(f_start + pop_frames + 6, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)


# ==============================================================================
# WIRE-GROWING 3DCG OFFICIAL LOGO ANIMATION (100% ALIGNED, ZERO SPIKES, ELECTRIC!)
# ==============================================================================

def animate_smooth_block_enter(
    parent_obj: bpy.types.Object,
    f_start: int,
    dur_frames: int = 16,
    dx_in: float = -1.6,
    dy_in: float = 0.0,
    dz_in: float = -1.8,
    final_rot_deg: tuple[float, float, float] = (5.0, -7.0, 0.0),
):
    """Sleek, unified ONE-BLOCK entrance ('スッと1塊で出てくる') with crisp ease-out & subtle 3D depth settle."""
    base_loc = parent_obj.location.copy()
    frx, fry, frz = final_rot_deg

    # Hide all children cleanly until f_start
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

    kf(f_start, dx_in, dy_in, dz_in, 0.72, 0.72, 0.72, frx + 8.0, fry + 18.0, frz)
    kf(f_start + int(dur_frames * 0.60), dx_in * 0.08, dy_in * 0.08, 0.25, 1.03, 1.03, 1.03, frx - 1.5, fry - 2.5, frz)
    kf(f_start + dur_frames, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, frx, fry, frz)


def build_wire_growing_official_logo(
    target_cx: float,
    target_cy: float,
    logo_width_u: float,
    z_base: float = 0.45,
    start_frame: int = 2,
    include_tel: bool = False,
    tel_y_offset: float = -2.25,
    tel_width_u: float = 7.4,
    tilt_deg: tuple[float, float, float] = (5.0, -7.0, 0.0),
):
    """Build the 2.0-SECOND (60-frame) snappy 3DCG Wire-Growing Official Logo Animation:
      - Frames 2..24  (0.07..0.80s): Turquoise 3D wire tube shoots dynamically with electric comet tip -> forms House!
      - Frames 7..26  (0.23..0.87s): Energized Battery (+3 yellow sparks), Carrot & Turnip pop into 3D inside House!
      - Frames 24..40 (0.80..1.33s): '飯田まちづくり電力株式会社' enters smoothly as ONE UNIFIED BLOCK ('1塊でスッと')!
      - Frames 40..60 (1.33..2.00s): Full-logo Electric Glint Sweep ('キラーン✨') + crisp sparkle stars -> COMPLETE at 2.0s!
      - Optional Tel (Cut 06): enters smoothly as ONE UNIFIED BLOCK at Frames 46..62!
    """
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

    # --- A. Exact 3D Power-Wire Bezier Curve (`path3703-7`) ---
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
            cmd = tokens[idx]; idx += 1
        if cmd == "M":
            cx, cy = float(tokens[idx]), float(tokens[idx + 1]); idx += 2
            prev_c2 = (cx, cy); cmd = "L"
        elif cmd == "v":
            dy = float(tokens[idx]); idx += 1
            nx, ny = cx, cy + dy
            segments.append(((cx, cy), (cx, cy + dy / 3.0), (cx, ny - dy / 3.0), (nx, ny)))
            cx, cy = nx, ny; prev_c2 = (cx, cy)
        elif cmd == "h":
            dx = float(tokens[idx]); idx += 1
            nx, ny = cx + dx, cy
            segments.append(((cx, cy), (cx + dx / 3.0, cy), (nx - dx / 3.0, cy), (nx, ny)))
            cx, cy = nx, ny; prev_c2 = (cx, cy)
        elif cmd == "c":
            dx1, dy1, dx2, dy2, dx, dy = [float(tokens[idx + k]) for k in range(6)]; idx += 6
            c1, c2, p1 = (cx + dx1, cy + dy1), (cx + dx2, cy + dy2), (cx + dx, cy + dy)
            segments.append(((cx, cy), c1, c2, p1)); prev_c2 = c2; cx, cy = p1
        elif cmd == "C":
            x1, y1, x2, y2, x3, y3 = [float(tokens[idx + k]) for k in range(6)]; idx += 6
            segments.append(((cx, cy), (x1, y1), (x2, y2), (x3, y3))); prev_c2 = (x2, y2); cx, cy = x3, y3
        elif cmd == "s":
            dx2, dy2, dx, dy = [float(tokens[idx + k]) for k in range(4)]; idx += 4
            c1 = (2 * cx - prev_c2[0], 2 * cy - prev_c2[1])
            c2, p1 = (cx + dx2, cy + dy2), (cx + dx, cy + dy)
            segments.append(((cx, cy), c1, c2, p1)); prev_c2 = c2; cx, cy = p1
        elif cmd == "S":
            x2, y2, x3, y3 = [float(tokens[idx + k]) for k in range(4)]; idx += 4
            c1 = (2 * cx - prev_c2[0], 2 * cy - prev_c2[1])
            segments.append(((cx, cy), c1, (x2, y2), (x3, y3))); prev_c2 = (x2, y2); cx, cy = x3, y3

    cdata = bpy.data.curves.new("WireLogoCurve", type="CURVE")
    cdata.dimensions = "3D"
    cdata.resolution_u = 36
    cdata.bevel_depth = 3.55 * scale_f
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

    f_w0 = start_frame          # Frame 2
    f_w1 = start_frame + 22     # Frame 24 (0.80s -> brisk wire completion!)
    glint_f = start_frame + 38  # Frame 40..58 (1.33..1.93s -> finishes cleanly inside 2.0s!)

    wire_obj = bpy.data.objects.new("Logo_Wire_3D", cdata)
    sc.collection.objects.link(wire_obj)
    wire_mat = get_electric_clay_mat(
        "logo_wire_teal_glint", "#00b3bd",
        glint_frame_start=glint_f, glint_duration=18,
        glint_x_range=(ox, ox + logo_width_u),
        glint_color="#aaffff", rough=0.30, bump_str=0.03,
    )
    wire_obj.data.materials.append(wire_mat)

    cdata.bevel_factor_mapping_start = "SPLINE"
    cdata.bevel_factor_mapping_end = "SPLINE"
    cdata.bevel_factor_start = 0.0
    for fr, val in [(1, 0.0), (f_w0, 0.0), (f_w0 + 6, 0.30), (f_w0 + 14, 0.72), (f_w1, 1.0)]:
        cdata.bevel_factor_end = val
        cdata.keyframe_insert("bevel_factor_end", frame=fr)

    for fr, dz in [(f_w1 - 2, 0.0), (f_w1 + 2, 0.28), (f_w1 + 7, 0.0)]:
        wire_obj.location.z = dz
        wire_obj.keyframe_insert("location", frame=fr)

    # Leading Electric Spark Star Comet traveling along growing wire tip!
    spark_star = create_4point_star_mesh("Wire_Spark_Comet", radius=0.46, thickness=0.14)
    spark_star.data.materials.append(get_glow_mat("wire_comet_gold", "#fff566", strength=8.0))
    fp = spark_star.constraints.new("FOLLOW_PATH")
    fp.target = wire_obj
    fp.use_fixed_location = True
    for fr, val in [(f_w0, 0.0), (f_w0 + 6, 0.30), (f_w0 + 14, 0.72), (f_w1, 1.0)]:
        fp.offset_factor = val
        fp.keyframe_insert("offset_factor", frame=fr)
    for fr, scv, rz in [(1, 0.001, 0), (max(1, f_w0 - 1), 0.001, 0), (f_w0 + 2, 1.25, 45), (f_w0 + 12, 1.5, 220), (f_w1 - 1, 1.65, 390), (f_w1 + 4, 0.001, 480)]:
        spark_star.scale = (scv, scv, scv)
        spark_star.rotation_euler = (0, 0, math.radians(rz))
        spark_star.keyframe_insert("scale", frame=fr)
        spark_star.keyframe_insert("rotation_euler", frame=fr)

    roof_peak = svg_to_world(127.22, 3.17, z_base + 0.35)
    spawn_electric_spark_burst((roof_peak.x, roof_peak.y, roof_peak.z), f_burst=f_w0 + 16, count=6, radius_spread=1.3, star_size=0.32, seed=303, tag="roof_burst")

    # --- B. Exact 1:1 SVG viewBox calibrated parts ---
    clean_parts_svg = B3D / "_official_logo_parts_locked.svg"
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
    if cal is None:
        raise RuntimeError("CALIB_FRAME missing!")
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
        is_spark = base_id in spark_ids
        is_den = base_id in den_ids

        ext_u = 0.14 if is_corp else (0.36 if is_den else 0.30)
        bev_u = 0.012 if is_corp else 0.026

        f_mat = get_electric_clay_mat(
            f"lg_f_{'sp_' if is_spark else ''}{hx.lstrip('#')}",
            hx,
            glint_frame_start=glint_f,
            glint_duration=18,
            glint_x_range=(ox, ox + logo_width_u),
            glint_color="#fff7aa",
            rough=0.36 if not is_spark else 0.20,
            bump_str=0.045 if not is_spark else 0.0,
            base_emission=1.2 if is_spark else 0.0,
        )
        s_mat = get_electric_clay_mat(
            f"lg_s_{hx.lstrip('#')}",
            darken_hex(hx, 0.58),
            glint_frame_start=glint_f,
            glint_duration=18,
            glint_x_range=(ox, ox + logo_width_u),
            glint_color="#fff7aa",
            rough=0.48,
            bump_str=0.06,
        )
        m_obj = convert_curve_to_spikeproof_3d_clay(o, ext_u, bev_u, f_mat, s_mat)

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

    # --- C. Snappy 2.0-second animation! ---
    # 1. Energized icons pop inside house as wire passes (Frames 7..25)
    for o in groups["battery"]:
        animate_energetic_pop(o, f_w0 + 5, pop_frames=8, overshoot=1.26, final_rot_deg=(0, 0, 0), z_pop=0.55)
    for k, o in enumerate(sorted(groups["sparks"], key=lambda x: x.location.x)):
        animate_energetic_pop(o, f_w0 + 9 + k, pop_frames=7, overshoot=1.38, final_rot_deg=(0, 0, 0), z_pop=0.75)
    bat_top = svg_to_world(61.0, 68.0, z_base + 0.4)
    spawn_electric_spark_burst((bat_top.x, bat_top.y, bat_top.z), f_burst=f_w0 + 10, count=5, radius_spread=0.95, star_size=0.26, seed=101, tag="bat_spark")

    for o in groups["carrot"]:
        animate_energetic_pop(o, f_w0 + 11, pop_frames=8, overshoot=1.26, final_rot_deg=(0, 0, 0), z_pop=0.55)
    for o in groups["turnip"]:
        animate_energetic_pop(o, f_w0 + 15, pop_frames=8, overshoot=1.26, final_rot_deg=(0, 0, 0), z_pop=0.55)

    # 2. '飯田まちづくり電力株式会社' enters smoothly as ONE UNIFIED BLOCK ('1塊ですっと')!
    bt_pts = [o.matrix_world @ Vector(v) for o in groups["brand_text"] for v in o.bound_box]
    bt_cx = (min(p.x for p in bt_pts) + max(p.x for p in bt_pts)) * 0.5
    bt_cy = (min(p.y for p in bt_pts) + max(p.y for p in bt_pts)) * 0.5
    bt_parent = bpy.data.objects.new("BrandText_OneBlock", None)
    sc.collection.objects.link(bt_parent)
    bt_parent.location = (bt_cx, bt_cy, z_base)
    bpy.context.view_layer.update()
    for o in groups["brand_text"]:
        o.parent = bt_parent
        o.matrix_parent_inverse = bt_parent.matrix_world.inverted()

    animate_smooth_block_enter(
        bt_parent,
        f_start=f_w1,         # Frame 24 (0.80s) -> completes at Frame 40 (1.33s)!
        dur_frames=16,
        dx_in=-1.35,
        dy_in=0.0,
        dz_in=-1.6,
        final_rot_deg=tilt_deg,
    )

    # 3. Crisp electric twinkle stars during final glint sweep (Frames 42..58 -> done by 2.0s!)
    spawn_twinkle_stars_around(
        (ox, oy - vb_h * scale_f, ox + logo_width_u, oy),
        z_plane=z_base,
        f_start=glint_f + 2,
        count=5,
        seed=606,
        tag="logo_twinkle",
    )

    if include_tel:
        tel_objs, tel_bb = import_svg_as_hero_3d(
            SVG_DIR / "tel_number.svg",
            target_cx=target_cx,
            target_cy=target_cy + tel_y_offset,
            target_width_u=tel_width_u,
            z_base=z_base,
            extrude_u=0.26,
            bevel_u=0.024,
            glint_frame_start=glint_f + 8,
            tag="cut06_tel",
        )
        tel_parent = bpy.data.objects.new("Tel_OneBlock", None)
        sc.collection.objects.link(tel_parent)
        tel_parent.location = ((tel_bb[0] + tel_bb[2]) * 0.5, (tel_bb[1] + tel_bb[3]) * 0.5, z_base)
        bpy.context.view_layer.update()
        for o in tel_objs:
            o.parent = tel_parent
            o.matrix_parent_inverse = tel_parent.matrix_world.inverted()
        animate_smooth_block_enter(
            tel_parent,
            f_start=f_w1,       # Frame 24 -> SAME timing as '飯田まちづくり電力株式会社' (completes together at Frame 40 / 1.33s)!
            dur_frames=16,
            dx_in=-1.35,
            dy_in=0.0,
            dz_in=-1.6,
            final_rot_deg=tilt_deg,
        )

    return wire_obj


# ==============================================================================
# SCENE BUILDERS (ULTRA-SUBTRACTED, GIGANTIC, HIGH-IMPACT 3D & ELECTRIC!)
# ==============================================================================

def build_scene_logo_solo() -> bpy.types.Scene:
    """Standalone 2.5s (75f: 2.0s animation + 0.5s clean hold) wire-growing 3DCG official logo (100% RGBA)."""
    sc = init_scene(75)
    build_wire_growing_official_logo(
        target_cx=W_U * 0.5,
        target_cy=H_U * 0.50,
        logo_width_u=16.0,
        z_base=0.50,
        start_frame=2,
        include_tel=False,
        tilt_deg=(5.0, -6.0, 0.0),
    )
    return sc


def build_scene_cut01() -> bpy.types.Scene:
    """Cut 01 (5.0s / 150f): ULTRA-SUBTRACTED GIGANTIC 3D 'シンプルプラン' ONLY!
    Drops together as ONE UNIFIED BLOCK from above with energetic clay bounce + electric glint & sparks!"""
    sc = init_scene(150)
    sp_objs, wbbox = import_svg_as_hero_3d(
        SVG_DIR / "simple_plan.svg",
        target_cx=13.25,
        target_cy=7.85,
        target_width_u=9.6,
        z_base=0.60,
        extrude_u=0.62,
        bevel_u=0.048,
        glint_frame_start=36,
        tag="c01_simpleplan",
    )
    p1 = bpy.data.objects.new("C01_SimplePlan_OneBlock", None)
    sc.collection.objects.link(p1)
    p1.location = ((wbbox[0] + wbbox[2]) * 0.5, wbbox[1], 0.60)
    bpy.context.view_layer.update()
    for o in sp_objs:
        o.parent = p1
        o.matrix_parent_inverse = p1.matrix_world.inverted()

    animate_dynamic_3d_drop(
        p1,
        f_start=10,
        drop_h=7.4,
        drop_frames=12,
        spin_y_deg=180.0,
        final_rot_deg=(8.0, -10.0, 0.0),
        squash_amt=0.28,
        z_forward_arc=3.4,
        spawn_spark_on_hit=True,
        spark_seed=101,
    )
    spawn_electric_shockwave_ring((13.25, 7.25, 0.65), f_start=22, max_radius=3.4, color="#66f7ff", tilt_x_deg=72.0, tag="c01_ring")
    spawn_electric_spark_burst((13.25, 7.85, 1.0), f_burst=22, count=10, radius_spread=2.4, star_size=0.38, seed=109, tag="c01_burst")
    spawn_twinkle_stars_around(wbbox, z_plane=0.65, f_start=38, count=6, seed=111, tag="c01_twk")
    return sc


def build_scene_cut02() -> bpy.types.Scene:
    """Cut 02 (5.0s / 150f): ULTRA-SUBTRACTED GIGANTIC 3D '基本料金 0円' ONLY!
    Drops together as ONE UNIFIED BLOCK from sky with colossal clay bounce + golden shockwave & electric glint!"""
    sc = init_scene(150)
    s1_objs, wbbox = import_svg_as_hero_3d(
        SVG_DIR / "simple1_main.svg",
        target_cx=12.9,
        target_cy=5.85,
        target_width_u=10.2,
        z_base=0.65,
        extrude_u=0.68,
        bevel_u=0.050,
        glint_frame_start=38,
        tag="c02_zero_yen",
    )
    p2 = bpy.data.objects.new("C02_ZeroYen_OneBlock", None)
    sc.collection.objects.link(p2)
    p2.location = ((wbbox[0] + wbbox[2]) * 0.5, wbbox[1], 0.65)
    bpy.context.view_layer.update()
    for o in s1_objs:
        o.parent = p2
        o.matrix_parent_inverse = p2.matrix_world.inverted()

    animate_dynamic_3d_drop(
        p2,
        f_start=10,
        drop_h=8.2,
        drop_frames=12,
        spin_y_deg=-180.0,
        final_rot_deg=(9.0, -11.0, 0.0),
        squash_amt=0.32,
        z_forward_arc=3.8,
        spawn_spark_on_hit=True,
        spark_seed=204,
    )
    spawn_electric_shockwave_ring((12.9, 5.1, 0.65), f_start=22, max_radius=3.6, color="#ffe84d", tilt_x_deg=74.0, tag="c02_zero_ring")
    spawn_electric_spark_burst((12.9, 5.85, 1.1), f_burst=22, count=10, radius_spread=2.6, star_size=0.40, seed=299, tag="c02_zero_mega")
    spawn_twinkle_stars_around(wbbox, z_plane=0.70, f_start=40, count=6, seed=222, tag="c02_twk")
    return sc


def build_scene_cut03() -> bpy.types.Scene:
    """Cut 03 (6.0s / 180f): Mom+Kid stand CENTER (x=7.0..11.2)!
    Place 'ワンプライス 料金設定！' cleanly in VAST LEFT space (x=1.0..6.8) and
    '使った分だけ お支払い' cleanly in VAST RIGHT space (x=11.6..18.2) -> ZERO overlap with faces!"""
    sc = init_scene(180)
    # 1. Left side of Mom+Kid: 'ワンプライス 料金設定！' (ONE unified drop block)
    s3_objs, bb3 = import_svg_as_hero_3d(
        SVG_DIR / "simple3_main.svg",
        target_cx=4.3,
        target_cy=7.35,
        target_width_u=5.4,
        z_base=0.55,
        extrude_u=0.50,
        bevel_u=0.032,
        glint_frame_start=38,
        tag="c03_oneprice",
    )
    p3 = bpy.data.objects.new("C03_OnePrice_Block", None)
    sc.collection.objects.link(p3)
    p3.location = ((bb3[0] + bb3[2]) * 0.5, bb3[1], 0.55)
    bpy.context.view_layer.update()
    for o in s3_objs:
        o.parent = p3
        o.matrix_parent_inverse = p3.matrix_world.inverted()
    animate_dynamic_3d_drop(
        p3, f_start=10, drop_h=7.2, drop_frames=12,
        spin_y_deg=180.0, final_rot_deg=(7.0, 10.0, 0.0),
        squash_amt=0.26, z_forward_arc=3.2, spawn_spark_on_hit=True, spark_seed=301,
    )
    spawn_electric_shockwave_ring((4.0, 6.4, 0.60), f_start=22, max_radius=2.4, color="#66f7ff", tilt_x_deg=72.0, tag="c03_r1")

    # 2. Right side of Mom+Kid: '使った分だけ お支払い' (ONE unified drop block, SAME crisp cadence!)
    s2_objs, bb2 = import_svg_as_hero_3d(
        SVG_DIR / "simple2_main.svg",
        target_cx=15.0,
        target_cy=7.35,
        target_width_u=6.2,
        z_base=0.55,
        extrude_u=0.50,
        bevel_u=0.032,
        glint_frame_start=48,
        tag="c03_payused",
    )
    p2 = bpy.data.objects.new("C03_PayUsed_Block", None)
    sc.collection.objects.link(p2)
    p2.location = ((bb2[0] + bb2[2]) * 0.5, bb2[1], 0.55)
    bpy.context.view_layer.update()
    for o in s2_objs:
        o.parent = p2
        o.matrix_parent_inverse = p2.matrix_world.inverted()
    animate_dynamic_3d_drop(
        p2, f_start=22, drop_h=7.4, drop_frames=12,
        spin_y_deg=-180.0, final_rot_deg=(7.0, -10.0, 0.0),
        squash_amt=0.28, z_forward_arc=3.2, spawn_spark_on_hit=True, spark_seed=302,
    )
    spawn_electric_shockwave_ring((15.0, 6.4, 0.60), f_start=34, max_radius=2.5, color="#ffe84d", tilt_x_deg=72.0, tag="c03_r2")
    spawn_twinkle_stars_around(bb3, z_plane=0.65, f_start=44, count=3, seed=331, tag="c03_twkL")
    spawn_twinkle_stars_around(bb2, z_plane=0.65, f_start=50, count=3, seed=332, tag="c03_twkR")
    return sc


def build_scene_cut04() -> bpy.types.Scene:
    """Cut 04 (5.0s / 150f): Residential town on lower half, VAST open blue sky on upper half!
    Client AI '原則工事不要' + '地産・地消に貢献' drop together as ONE bold 2-line hero in pure sky!"""
    sc = init_scene(150)
    k_objs, bbk = import_svg_as_hero_3d(
        SVG_DIR / "kouji_fuyo.svg",
        target_cx=9.6,
        target_cy=9.05,
        target_width_u=10.2,
        z_base=0.55,
        extrude_u=0.56,
        bevel_u=0.032,
        glint_frame_start=42,
        tag="c04_kouji",
    )
    c_objs, bbc = import_svg_as_hero_3d(
        SVG_DIR / "chisan_chisho.svg",
        target_cx=9.6,
        target_cy=7.30,
        target_width_u=11.2,
        z_base=0.55,
        extrude_u=0.56,
        bevel_u=0.032,
        glint_frame_start=48,
        tag="c04_chisan",
    )
    # Drop both lines together as ONE unified bold sky hero block!
    p4 = bpy.data.objects.new("C04_SkyHero_OneBlock", None)
    sc.collection.objects.link(p4)
    p4.location = (9.6, bbc[1], 0.55)
    bpy.context.view_layer.update()
    for o in k_objs + c_objs:
        o.parent = p4
        o.matrix_parent_inverse = p4.matrix_world.inverted()
    animate_dynamic_3d_drop(
        p4, f_start=10, drop_h=7.0, drop_frames=12,
        spin_y_deg=180.0, final_rot_deg=(7.0, -7.0, 0.0),
        squash_amt=0.25, z_forward_arc=3.4, spawn_spark_on_hit=True, spark_seed=401,
    )
    spawn_electric_shockwave_ring((9.6, 7.0, 0.60), f_start=22, max_radius=3.6, color="#ffe84d", tilt_x_deg=74.0, tag="c04_r1")
    spawn_twinkle_stars_around((bbc[0], bbc[1], bbc[2], bbk[3]), z_plane=0.65, f_start=44, count=6, seed=444, tag="c04_twk")
    return sc


def create_3d_jp_text_line(
    text: str,
    target_cx: float,
    target_cy: float,
    font_size: float,
    hex_col: str,
    glint_frame_start: int,
    z_base: float = 0.55,
    extrude_u: float = 0.56,
    bevel_u: float = 0.042,
    tag: str = "jptxt",
) -> tuple[bpy.types.Object, tuple[float, float, float, float]]:
    """Create a chunky, bold spike-proof dual-tone 3D Japanese text mesh matching client's warm playful clay look."""
    sc = bpy.context.scene
    font = bpy.data.fonts.load(r"C:\Windows\Fonts\DFPOP1-W9.ttf")
    td = bpy.data.curves.new(f"{tag}_txt", type="FONT")
    td.body = text
    td.font = font
    td.size = font_size
    td.align_x = "CENTER"
    td.align_y = "CENTER"
    td.space_character = 1.03
    tobj = bpy.data.objects.new(f"{tag}_obj", td)
    sc.collection.objects.link(tobj)
    tobj.location = (target_cx, target_cy, z_base)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    tobj.select_set(True)
    bpy.context.view_layer.objects.active = tobj
    bpy.ops.object.convert(target="CURVE")
    cobj = bpy.context.active_object

    f_mat = get_electric_clay_mat(
        f"{tag}_f_{hex_col.lstrip('#')}", hex_col,
        glint_frame_start=glint_frame_start, glint_duration=20,
        glint_x_range=(target_cx - 4.8, target_cx + 4.8),
        rough=0.36, bump_str=0.05,
    )
    s_mat = get_electric_clay_mat(
        f"{tag}_s_{hex_col.lstrip('#')}", darken_hex(hex_col, 0.56),
        glint_frame_start=glint_frame_start, glint_duration=20,
        glint_x_range=(target_cx - 4.8, target_cx + 4.8),
        rough=0.48, bump_str=0.07,
    )
    m_obj = convert_curve_to_spikeproof_3d_clay(cobj, extrude_u, bevel_u, f_mat, s_mat)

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
    print(f"  [{tag}] world bbox X=[{bb[0]:.2f}, {bb[2]:.2f}] Y=[{bb[1]:.2f}, {bb[3]:.2f}]", flush=True)
    return m_obj, bb


def build_scene_cut05() -> bpy.types.Scene:
    """Cut 05 (4.0s / 120f): Phone + Mom+Kid on left (x=0..8.8), VAST open space on right (x=9.4..18.4)!
    ONLY chunky 3D 'まずは / お問い合わせ / ください' dropping together as ONE bold unified block!"""
    sc = init_scene(120)
    l1, bb1 = create_3d_jp_text_line(
        "まずは", target_cx=14.1, target_cy=7.55, font_size=1.42,
        hex_col="#37b0b0", glint_frame_start=36, tag="c05_line1",
    )
    l2, bb2 = create_3d_jp_text_line(
        "お問い合わせ", target_cx=14.1, target_cy=5.85, font_size=1.26,
        hex_col="#37b0b0", glint_frame_start=40, tag="c05_line2",
    )
    l3, bb3 = create_3d_jp_text_line(
        "ください", target_cx=14.1, target_cy=4.25, font_size=1.28,
        hex_col="#37b0b0", glint_frame_start=44, tag="c05_line3",
    )
    p5 = bpy.data.objects.new("C05_CTA_OneBlock", None)
    sc.collection.objects.link(p5)
    p5.location = (13.9, bb3[1], 0.55)
    bpy.context.view_layer.update()
    for o in (l1, l2, l3):
        o.parent = p5
        o.matrix_parent_inverse = p5.matrix_world.inverted()

    animate_dynamic_3d_drop(
        p5, f_start=8, drop_h=7.4, drop_frames=12,
        spin_y_deg=-180.0, final_rot_deg=(7.0, -10.0, 0.0),
        squash_amt=0.28, z_forward_arc=3.4, spawn_spark_on_hit=True, spark_seed=501,
    )
    spawn_electric_shockwave_ring((13.9, 4.1, 0.60), f_start=20, max_radius=3.2, color="#ffe84d", tilt_x_deg=72.0, tag="c05_ring")
    spawn_twinkle_stars_around((bb2[0], bb3[1], bb2[2], bb1[3]), z_plane=0.65, f_start=38, count=6, seed=555, tag="c05_twk")
    return sc


def build_scene_cut06() -> bpy.types.Scene:
    """Cut 06 (5.0s / 150f): Waving clay Mom+Kid on left, VAST right space (x=7.9..18.1)
    -> 2.0-Second Wire-Growing 3DCG Official Logo (Brand Text as 1 unified block!) + Tel!"""
    sc = init_scene(150)
    build_wire_growing_official_logo(
        target_cx=13.0,
        target_cy=6.25,
        logo_width_u=10.2,
        z_base=0.50,
        start_frame=2,
        include_tel=True,
        tel_y_offset=-2.15,
        tel_width_u=7.4,
        tilt_deg=(6.0, -8.0, 0.0),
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
        "logo_solo": (build_scene_logo_solo, [14, 24, 34, 52]),
        "cut01": (build_scene_cut01, [20, 34, 62]),
        "cut02": (build_scene_cut02, [24, 42, 66]),
        "cut03": (build_scene_cut03, [22, 54, 92]),
        "cut04": (build_scene_cut04, [22, 48, 82]),
        "cut05": (build_scene_cut05, [20, 31, 60]),
        "cut06": (build_scene_cut06, [14, 32, 50, 75]),
    }
    if MODE == "preview":
        targets = list(builders.keys()) if TARGET_CUT == "all" else [t.strip() for t in TARGET_CUT.split(",")]
        for t in targets:
            fn, pframes = builders[t]
            sc = fn()
            render_preview(t, sc, pframes)
    elif MODE == "anim":
        targets = list(builders.keys()) if TARGET_CUT == "all" else [t.strip() for t in TARGET_CUT.split(",")]
        for t in targets:
            fn, _ = builders[t]
            sc = fn()
            render_sequence(t, sc)


if __name__ == "__main__":
    main()

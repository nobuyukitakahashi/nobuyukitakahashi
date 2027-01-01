# -*- coding: utf-8 -*-
"""Step 6 (v4): Render strict orthographic 3-view turnaround PNGs (Front / Side-Left / Back)
from production `airin_rig_v4.blend` and compose crisp 4K 3-view character reference sheets (PNG).

Outputs (Single Source of Truth in client `03_rig/three_view_v4/`):
  1. Airin_v4_3View_Sheet.png              (3840x2160 4K studio sheet w/ alignment guides & labels)
  2. Airin_v4_3View_Sheet_Transparent.png  (Clean transparent 3-view strip PNG for compositing)
  3. Airin_v4_3View_01_Front.png           (1600x2000 RGBA transparent ortho Front)
  4. Airin_v4_3View_02_Side.png            (1600x2000 RGBA transparent ortho Side-Left)
  5. Airin_v4_3View_03_Back.png            (1600x2000 RGBA transparent ortho Back)
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

RIG_V4 = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig\airin_rig_v4.blend"
OUT_DIR = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig\three_view_v4"
os.makedirs(OUT_DIR, exist_ok=True)

RES_X = 1600
RES_Y = 2000
SAMPLES = 96


def compute_scene_bounds():
    """Compute world-space AABB across all visible mesh objects (body, costume parts, shoes, wand)."""
    deps = bpy.context.evaluated_depsgraph_get()
    xs, ys, zs = [], [], []
    body_xs, body_ys, body_zs = [], [], []
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        mw = ev.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
            if obj.name != "Airin_Magic_Wand":
                body_xs.append(p.x)
                body_ys.append(p.y)
                body_zs.append(p.z)
        ev.to_mesh_clear()

    return {
        "all": {
            "x_min": min(xs), "x_max": max(xs),
            "y_min": min(ys), "y_max": max(ys),
            "z_min": min(zs), "z_max": max(zs),
        },
        "body_only": {
            "x_min": min(body_xs), "x_max": max(body_xs),
            "y_min": min(body_ys), "y_max": max(body_ys),
            "z_min": min(body_zs), "z_max": max(body_zs),
        },
    }


def setup_render_engine():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = 'GPU'
    except Exception:
        scene.cycles.device = 'CPU'

    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15

    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = -0.32
    scene.view_settings.gamma = 1.0

    # Neutral studio ambient world (matches v4 showcase color fidelity)
    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None)
    if not bg:
        nt.nodes.clear()
        bg = nt.nodes.new("ShaderNodeBackground")
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs[0].default_value = (0.40, 0.40, 0.43, 1.0)
    bg.inputs[1].default_value = 0.65


def build_rotatable_studio_lights():
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)

    rig_empty = bpy.data.objects.new("ThreeView_LightRig", None)
    scene.collection.objects.link(rig_empty)
    rig_empty.location = Vector((0.0, 0.0, 0.0))

    light_specs = [
        ("Key",     ( 1.25, -1.75, 1.55), (0.0,  0.00, 0.48), 36.0, 1.2),
        ("Fill",    (-1.45, -1.55, 1.05), (0.0,  0.00, 0.48), 18.0, 1.7),
        ("Rim",     ( 0.00,  1.85, 1.45), (0.0,  0.00, 0.50), 26.0, 1.4),
        ("SpecTop", ( 0.20, -0.90, 2.20), (0.0, -0.05, 0.48), 20.0, 0.7),
    ]
    for nm, loc, tgt, en, sz in light_specs:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = en
        ld.size = sz
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat('-Z', 'Y').to_euler()
        lo.parent = rig_empty
    return rig_empty


def render_three_views():
    bpy.ops.wm.open_mainfile(filepath=RIG_V4)
    scene = bpy.context.scene

    # Ensure REST pose for strict symmetric reference turnaround
    rig_obj = bpy.data.objects.get("Airin_Rig")
    if rig_obj and rig_obj.type == 'ARMATURE':
        rig_obj.data.pose_position = 'REST'
    bpy.context.view_layer.update()

    bounds = compute_scene_bounds()
    b_all = bounds["all"]
    b_body = bounds["body_only"]
    print("BOUNDS_ALL:", json.dumps(b_all))
    print("BOUNDS_BODY:", json.dumps(b_body))

    z_min = b_all["z_min"]
    z_max = b_all["z_max"]
    z_h = z_max - z_min
    cz = 0.5 * (z_min + z_max)

    # Center X=0 for Front/Back so the character spine stays centered even with wand in right hand.
    # For Side view, center on body Y midpoint so the side silhouette sits cleanly centered.
    cy_side = 0.5 * (b_body["y_min"] + b_body["y_max"])

    # Compute uniform ortho_scale (VERTICAL fit) so ALL 3 views share exact identical pixel-per-meter scale
    aspect = RES_X / RES_Y
    max_half_x = max(abs(b_all["x_min"]), abs(b_all["x_max"]))
    max_half_y = max(abs(b_all["y_min"] - cy_side), abs(b_all["y_max"] - cy_side))
    req_h_from_z = z_h / 0.84
    req_w = 2.0 * max(max_half_x, max_half_y) / 0.86
    req_h_from_w = req_w / aspect
    ortho_scale = max(req_h_from_z, req_h_from_w)

    setup_render_engine()
    light_rig = build_rotatable_studio_lights()

    cam_data = bpy.data.cameras.new("ThreeView_OrthoCam")
    cam_data.type = 'ORTHO'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.1
    cam_data.clip_end = 20.0
    cam = bpy.data.objects.new("ThreeView_OrthoCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Strict orthographic 3 views:
    # 1. Front (-Y looking toward +Y)
    # 2. Side-Left (+X looking toward -X -> shows left-cheek pink heart cleanly, wand behind body!)
    # 3. Back (+Y looking toward -Y)
    dist = 3.5
    views = [
        ("01_Front", Vector((0.0, -dist, cz)), Vector((0.0, 0.0, cz)),      0.0),
        ("02_Side",  Vector((dist, cy_side, cz)), Vector((0.0, cy_side, cz)), math.radians(90.0)),
        ("03_Back",  Vector((0.0,  dist, cz)), Vector((0.0, 0.0, cz)),      math.radians(180.0)),
    ]

    rendered = {}
    for tag, loc, tgt, light_rot_z in views:
        cam.location = loc
        cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
        light_rig.rotation_euler = Euler((0.0, 0.0, light_rot_z), 'XYZ')
        bpy.context.view_layer.update()

        fname = f"Airin_v4_3View_{tag}.png"
        fpath = os.path.join(OUT_DIR, fname)
        scene.render.filepath = fpath
        bpy.ops.render.render(write_still=True)
        rendered[tag] = fpath
        print(f"RENDERED {tag}: {fpath}")

    meta = {
        "rig_source": RIG_V4,
        "res_x": RES_X,
        "res_y": RES_Y,
        "ortho_scale": ortho_scale,
        "cz": cz,
        "cy_side": cy_side,
        "bounds": bounds,
        "rendered": rendered,
        "guide_heights_m": {
            "tiara_top": round(z_max, 5),
            "eye_line": 0.725,
            "neck_collar": 0.545,
            "waist": 0.415,
            "spats_hem": 0.280,
            "ground": round(z_min, 5),
        },
    }
    work_dir = os.path.dirname(os.path.abspath(__file__))
    meta_path = os.path.join(work_dir, "three_view_v4_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("WROTE_META:", meta_path)
    return meta


if __name__ == "__main__":
    render_three_views()

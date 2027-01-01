import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

BLEND_PATH = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation\airin_dance_bunbunbun_v1.blend"
OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade\diag_before"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
scene = bpy.context.scene
scene.frame_set(1)

# --- 1. Metadata & Scene Audit ---
report = {
    "blender_version": list(bpy.app.version),
    "render_engine": scene.render.engine,
    "view_transform": scene.view_settings.view_transform,
    "look": scene.view_settings.look,
    "exposure": scene.view_settings.exposure,
    "gamma": scene.view_settings.gamma,
    "film_transparent": scene.render.film_transparent,
    "world": {},
    "lights": [],
    "objects": [],
    "materials": [],
    "images": [],
}

if scene.world:
    w = scene.world
    w_info = {"name": w.name, "use_nodes": w.use_nodes}
    if w.use_nodes and w.node_tree:
        w_info["nodes"] = [
            {
                "name": n.name,
                "type": n.type,
                "bl_idname": n.bl_idname,
                "inputs": {
                    inp.name: (
                        list(inp.default_value)
                        if hasattr(inp, "default_value") and hasattr(inp.default_value, "__len__")
                        else (inp.default_value if hasattr(inp, "default_value") else None)
                    )
                    for inp in n.inputs
                    if not isinstance(getattr(inp, "default_value", None), (bpy.types.Object, bpy.types.Collection, bpy.types.Image))
                },
            }
            for n in w.node_tree.nodes
        ]
    report["world"] = w_info

for obj in bpy.data.objects:
    o_info = {
        "name": obj.name,
        "type": obj.type,
        "hide_viewport": obj.hide_viewport,
        "hide_render": obj.hide_render,
        "location": [round(v, 4) for v in obj.location],
        "rotation_euler": [round(v, 4) for v in obj.rotation_euler],
        "scale": [round(v, 4) for v in obj.scale],
        "parent": obj.parent.name if obj.parent else None,
        "modifiers": [{"name": m.name, "type": m.type} for m in obj.modifiers],
    }
    if obj.type == "MESH":
        me = obj.data
        bbox = [obj.matrix_world @ Vector(b) for b in obj.bound_box]
        xs = [v.x for v in bbox]
        ys = [v.y for v in bbox]
        zs = [v.z for v in bbox]
        o_info.update({
            "verts": len(me.vertices),
            "edges": len(me.edges),
            "polys": len(me.polygons),
            "materials": [m.name if m else None for m in me.materials],
            "uv_layers": [u.name for u in me.uv_layers],
            "vertex_groups_count": len(obj.vertex_groups),
            "vertex_groups": [vg.name for vg in obj.vertex_groups][:60],
            "shape_keys": [sk.name for sk in me.shape_keys.key_blocks] if me.shape_keys else [],
            "world_bbox_min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "world_bbox_max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
            "has_custom_normals": me.has_custom_normals,
        })
        # Check non-manifold / loose / sharp roughness of mesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
        boundary_edges = sum(1 for e in bm.edges if e.is_boundary)
        tris = sum(1 for f in bm.faces if len(f.verts) == 3)
        quads = sum(1 for f in bm.faces if len(f.verts) == 4)
        ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
        # Curvature / spiky vertex check
        spiky_verts = 0
        for v in bm.verts:
            if len(v.link_edges) >= 3:
                avg = Vector((0, 0, 0))
                for e in v.link_edges:
                    avg += e.other_vert(v).co
                avg /= len(v.link_edges)
                disp = (v.co - avg).length
                avg_edge = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
                if avg_edge > 1e-6 and disp / avg_edge > 0.45:
                    spiky_verts += 1
        o_info["topology"] = {
            "tris": tris,
            "quads": quads,
            "ngons": ngons,
            "non_manifold_edges": non_manifold_edges,
            "boundary_edges": boundary_edges,
            "spiky_verts": spiky_verts,
        }
        bm.free()
    elif obj.type == "LIGHT":
        lt = obj.data
        report["lights"].append({
            "name": obj.name,
            "light_type": lt.type,
            "energy": lt.energy,
            "color": [round(c, 3) for c in lt.color],
            "location": [round(v, 3) for v in obj.location],
            "rotation_deg": [round(math.degrees(v), 1) for v in obj.rotation_euler],
            "size": getattr(lt, "size", None),
            "shadow_soft_size": getattr(lt, "shadow_soft_size", None),
            "use_shadow": lt.use_shadow,
        })
    report["objects"].append(o_info)

for mat in bpy.data.materials:
    m_info = {"name": mat.name, "use_nodes": mat.use_nodes, "users": mat.users, "nodes": [], "links": []}
    if mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            n_data = {"name": n.name, "type": n.type, "bl_idname": n.bl_idname}
            if n.type == "TEX_IMAGE" and n.image:
                n_data["image"] = n.image.name
                n_data["colorspace"] = n.image.colorspace_settings.name
            if n.type == "BSDF_PRINCIPLED":
                n_data["inputs"] = {}
                for inp in n.inputs:
                    if not inp.is_linked:
                        val = getattr(inp, "default_value", None)
                        if hasattr(val, "__len__"):
                            n_data["inputs"][inp.name] = [round(x, 4) for x in val]
                        elif isinstance(val, (int, float, bool, str)):
                            n_data["inputs"][inp.name] = round(val, 4) if isinstance(val, float) else val
            if n.type == "NORMAL_MAP":
                n_data["strength"] = round(n.inputs["Strength"].default_value, 4)
            m_info["nodes"].append(n_data)
        for lk in mat.node_tree.links:
            m_info["links"].append(f"{lk.from_node.name}.{lk.from_socket.name} -> {lk.to_node.name}.{lk.to_socket.name}")
    report["materials"].append(m_info)

for img in bpy.data.images:
    report["images"].append({
        "name": img.name,
        "size": list(img.size),
        "packed": img.packed_file is not None,
        "colorspace": img.colorspace_settings.name,
        "filepath": img.filepath,
    })

with open(os.path.join(OUT_DIR, "scene_audit.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

# --- 2. Multi-Angle Diagnostic Renders (Original / Flat BaseColor / Clay Geometry) ---
# Put rig in REST pose for clean full-body diagnosis AND check frame 1
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if arm:
    arm.data.pose_position = 'REST'
bpy.context.view_layer.update()

# Find main character mesh bbox in REST pose
char_meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
depsgraph = bpy.context.evaluated_depsgraph_get()
all_min = Vector((1e9, 1e9, 1e9))
all_max = Vector((-1e9, -1e9, -1e9))
for o in char_meshes:
    eo = o.evaluated_get(depsgraph)
    for b in eo.bound_box:
        wb = eo.matrix_world @ Vector(b)
        for i in range(3):
            all_min[i] = min(all_min[i], wb[i])
            all_max[i] = max(all_max[i], wb[i])

cx = 0.5 * (all_min.x + all_max.x)
cy = 0.5 * (all_min.y + all_max.y)
h = all_max.z - all_min.z
cz = all_min.z + 0.5 * h
print(f"CHAR REST BBOX: min={all_min}, max={all_max}, h={h:.4f}")

# Setup diagnostic camera
cam_data = bpy.data.cameras.new("DiagCam")
cam_obj = bpy.data.objects.new("DiagCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_data.lens = 65

scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
if scene.render.engine == 'BLENDER_EEVEE_NEXT' or 'EEVEE' in scene.render.engine:
    pass
# Ensure clean neutral light gray background for contrast inspection
if scene.world and scene.world.use_nodes:
    bg = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg:
        orig_bg_col = tuple(bg.inputs[0].default_value)
        orig_bg_str = bg.inputs[1].default_value

def aim_cam(loc, target, lens=65):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

views = [
    ("01_full_front", (cx, cy - h * 2.1, cz), (cx, cy, cz), 55),
    ("02_full_back", (cx, cy + h * 2.1, cz), (cx, cy, cz), 55),
    ("03_full_right", (cx - h * 2.1, cy, cz), (cx, cy, cz), 55),
    ("04_full_left", (cx + h * 2.1, cy, cz), (cx, cy, cz), 55),
    ("05_face_crown", (cx, cy - h * 0.95, all_min.z + h * 0.72), (cx, cy, all_min.z + h * 0.72), 65),
    ("06_torso_arms", (cx, cy - h * 0.95, all_min.z + h * 0.42), (cx, cy, all_min.z + h * 0.42), 65),
    ("07_legs_shoes", (cx, cy - h * 0.95, all_min.z + h * 0.17), (cx, cy, all_min.z + h * 0.17), 65),
    ("08_back_hair_dress", (cx, cy + h * 1.15, all_min.z + h * 0.48), (cx, cy, all_min.z + h * 0.48), 60),
    ("09_wand_hand", (cx - h * 0.35, cy - h * 0.85, all_min.z + h * 0.50), (cx - h * 0.30, cy, all_min.z + h * 0.50), 70),
]

# Render Mode 1: Original
for name, loc, tgt, lens in views:
    aim_cam(loc, tgt, lens)
    scene.render.filepath = os.path.join(OUT_DIR, f"{name}_orig.png")
    bpy.ops.render.render(write_still=True)

# Render Mode 2: Clay geometry (shows pure mesh bumps/lumps)
clay_mat = bpy.data.materials.new("DiagClay")
clay_mat.use_nodes = True
bsdf = next(n for n in clay_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs["Base Color"].default_value = (0.72, 0.72, 0.74, 1.0)
bsdf.inputs["Roughness"].default_value = 0.35
bsdf.inputs["Metallic"].default_value = 0.0

orig_mats = {}
for o in char_meshes:
    orig_mats[o.name] = list(o.data.materials)
    o.data.materials.clear()
    o.data.materials.append(clay_mat)

clay_views = [
    ("01_full_front", (cx, cy - h * 2.1, cz), (cx, cy, cz), 55),
    ("02_full_back", (cx, cy + h * 2.1, cz), (cx, cy, cz), 55),
    ("05_face_crown", (cx, cy - h * 0.95, all_min.z + h * 0.72), (cx, cy, all_min.z + h * 0.72), 65),
    ("06_torso_arms", (cx, cy - h * 0.95, all_min.z + h * 0.42), (cx, cy, all_min.z + h * 0.42), 65),
    ("07_legs_shoes", (cx, cy - h * 0.95, all_min.z + h * 0.17), (cx, cy, all_min.z + h * 0.17), 65),
    ("08_back_hair_dress", (cx, cy + h * 1.15, all_min.z + h * 0.48), (cx, cy, all_min.z + h * 0.48), 60),
]
for name, loc, tgt, lens in clay_views:
    aim_cam(loc, tgt, lens)
    scene.render.filepath = os.path.join(OUT_DIR, f"{name}_clay.png")
    bpy.ops.render.render(write_still=True)

print("DIAGNOSTIC COMPLETE:", OUT_DIR)

# -*- coding: utf-8 -*-
"""Measure exact 3D geometry, cross-sections, anchors, expression drivers, and textures of Airin v2."""
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v3_remodel"
os.makedirs(OUT_DIR, exist_ok=True)

obj = bpy.data.objects["Airin_Body_Quad"]
mesh = obj.data

report = {}

# 1. Material polygon counts & bboxes
mat_stats = {}
for mi, mat in enumerate(mesh.materials):
    pts = []
    pcount = 0
    for poly in mesh.polygons:
        if poly.material_index == mi:
            pcount += 1
            for vi in poly.vertices:
                pts.append(mesh.vertices[vi].co)
    if pts:
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        mat_stats[mat.name] = {
            "polys": pcount,
            "min": [round(v, 4) for v in mn],
            "max": [round(v, 4) for v in mx],
        }
report["materials"] = mat_stats

# 2. Expression drivers on Airin_Face_Skin
face_mat = bpy.data.materials.get("Airin_Face_Skin")
drivers_info = []
if face_mat and face_mat.node_tree and face_mat.node_tree.animation_data:
    for fc in face_mat.node_tree.animation_data.drivers:
        drv = fc.driver
        vars_info = []
        for var in drv.variables:
            t = var.targets[0]
            vars_info.append({"name": var.name, "id_type": t.id_type, "id": t.id.name if t.id else None, "data_path": t.data_path})
        drivers_info.append({
            "data_path": fc.data_path,
            "expr": drv.expression,
            "vars": vars_info,
        })
report["face_drivers"] = drivers_info

# 3. Shape keys affected vertex counts & bboxes
sk_info = {}
if mesh.shape_keys:
    basis = mesh.shape_keys.key_blocks["Basis"]
    for kb in mesh.shape_keys.key_blocks:
        if kb.name == "Basis":
            continue
        moved = []
        for i in range(len(basis.data)):
            d = (kb.data[i].co - basis.data[i].co).length
            if d > 1e-5:
                moved.append((i, basis.data[i].co, d))
        if moved:
            mn = [min(p[1][k] for p in moved) for k in range(3)]
            mx = [max(p[1][k] for p in moved) for k in range(3)]
            sk_info[kb.name] = {
                "moved_verts": len(moved),
                "max_disp": round(max(p[2] for p in moved), 5),
                "min": [round(v, 4) for v in mn],
                "max": [round(v, 4) for v in mx],
            }
        else:
            sk_info[kb.name] = {"moved_verts": 0}
report["shape_keys"] = sk_info

# 4. Cross-section measurements of limbs & head & torso (using positive X side + mirrored average)
verts = [v.co for v in mesh.vertices]

def measure_slice(fn):
    pts = [p for p in verts if fn(p)]
    if not pts:
        return None
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ctr = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    return {
        "n": len(pts),
        "min": [round(v, 4) for v in mn],
        "max": [round(v, 4) for v in mx],
        "center": [round(v, 4) for v in ctr],
        "size": [round(mx[i] - mn[i], 4) for i in range(3)],
    }

# Head sphere (excluding twintails |x|<0.145, excluding crown z<0.895, z>0.605)
report["head_core"] = measure_slice(lambda p: abs(p.x) < 0.142 and 0.605 < p.z < 0.895)
# Crown region (z > 0.865 and y < -0.02)
report["crown_region"] = measure_slice(lambda p: p.z > 0.875 and abs(p.x) < 0.14 and p.y < 0.0)
# Face front surface (|x|<0.11, 0.61<z<0.76, y<-0.10)
report["face_front"] = measure_slice(lambda p: abs(p.x) < 0.11 and 0.61 < p.z < 0.76 and p.y < -0.10)
# Neck
report["neck"] = measure_slice(lambda p: abs(p.x) < 0.05 and 0.565 < p.z < 0.595)
# Torso chest (0.49 < z < 0.56, |x| < 0.07)
report["torso_chest"] = measure_slice(lambda p: abs(p.x) < 0.065 and 0.49 < p.z < 0.56)
# Torso waist (0.41 < z < 0.47, |x| < 0.08)
report["torso_waist"] = measure_slice(lambda p: abs(p.x) < 0.08 and 0.41 < p.z < 0.47)

# Left Arm slices along ForeArm/Hand (L = +X)
# ForeArm.L: (0.18, -0.044, 0.46) -> Hand.L: (0.226, -0.054, 0.423)
# Measure wrist ring around x in [0.195, 0.225]
report["wrist_L"] = measure_slice(lambda p: 0.195 < p.x < 0.225 and 0.39 < p.z < 0.48 and p.y < 0.01)
report["wrist_R"] = measure_slice(lambda p: -0.225 < p.x < -0.195 and 0.39 < p.z < 0.48 and p.y < 0.01)
report["sleeve_L"] = measure_slice(lambda p: 0.10 < p.x < 0.16 and 0.46 < p.z < 0.56 and p.y < 0.015)

# Left Leg slices (L = +X, thigh/shin/ankle/shoe)
report["leg_L_sock_top"] = measure_slice(lambda p: 0.005 < p.x < 0.10 and 0.165 < p.z < 0.205 and p.y < 0.01)
report["leg_L_ankle"] = measure_slice(lambda p: 0.005 < p.x < 0.10 and 0.080 < p.z < 0.115 and p.y < 0.01)
report["leg_L_shoe_vamp"] = measure_slice(lambda p: 0.005 < p.x < 0.10 and 0.025 < p.z < 0.085 and p.y < -0.05)
report["leg_L_shoe_full"] = measure_slice(lambda p: 0.005 < p.x < 0.11 and 0.0 <= p.z < 0.115 and p.y < 0.02)

# Waist ribbons & back ribbon
report["chest_ribbon"] = measure_slice(lambda p: abs(p.x) < 0.06 and 0.495 < p.z < 0.565 and p.y < -0.085)
report["waist_heart"] = measure_slice(lambda p: abs(p.x) < 0.045 and 0.385 < p.z < 0.455 and p.y < -0.115)
report["waist_side_ribbon_L"] = measure_slice(lambda p: 0.065 < p.x < 0.185 and 0.34 < p.z < 0.44 and p.y < -0.055)
report["back_ribbon"] = measure_slice(lambda p: abs(p.x) < 0.115 and 0.34 < p.z < 0.495 and p.y > 0.065)

# Ear wings & twintails
report["ear_wing_L"] = measure_slice(lambda p: p.x > 0.145 and 0.61 < p.z < 0.725 and -0.06 < p.y < 0.05)
report["twintail_L"] = measure_slice(lambda p: p.x > 0.135 and ((p.z > 0.72) or (p.y > 0.03 and p.z > 0.33)))

# 5. Detailed radial cross-sections along ForeArm.L, Shin.L, Head Z slices
arm_axis_0 = Vector((0.180, -0.044, 0.460))
arm_axis_1 = Vector((0.226, -0.054, 0.423))
arm_dir = (arm_axis_1 - arm_axis_0).normalized()
arm_len = (arm_axis_1 - arm_axis_0).length
arm_samples = []
for frac in [0.0, 0.25, 0.5, 0.75, 0.9, 1.0]:
    c = arm_axis_0 + arm_dir * (arm_len * frac)
    rads = []
    for p in verts:
        if p.x > 0.14 and p.y < 0.015 and p.z > 0.38 and p.z < 0.52:
            dv = p - c
            along = dv.dot(arm_dir)
            if abs(along) < 0.008:
                perp = (dv - arm_dir * along).length
                if perp < 0.055:
                    rads.append(perp)
    if rads:
        arm_samples.append({
            "frac": frac,
            "center": [round(x, 4) for x in c],
            "r_min": round(min(rads), 4),
            "r_med": round(sorted(rads)[len(rads)//2], 4),
            "r_max": round(max(rads), 4),
        })
report["forearm_L_profile"] = arm_samples

leg_samples = []
for z in [0.04, 0.06, 0.08, 0.095, 0.11, 0.14, 0.175, 0.19, 0.21, 0.25, 0.30]:
    pts = [p for p in verts if 0.005 < p.x < 0.105 and abs(p.z - z) < 0.006 and p.y < 0.025]
    if pts:
        cx = sum(p.x for p in pts) / len(pts)
        cy = sum(p.y for p in pts) / len(pts)
        rx = (max(p.x for p in pts) - min(p.x for p in pts)) / 2
        ry = (max(p.y for p in pts) - min(p.y for p in pts)) / 2
        leg_samples.append({
            "z": z, "cx": round(cx, 4), "cy": round(cy, 4),
            "rx": round(rx, 4), "ry": round(ry, 4),
            "y_front": round(min(p.y for p in pts), 4),
            "y_back": round(max(p.y for p in pts), 4),
        })
report["leg_L_profile"] = leg_samples

# Head profile (excluding twintails/wings)
head_samples = []
for z in [0.61, 0.65, 0.70, 0.75, 0.80, 0.85, 0.88, 0.90]:
    pts = [p for p in verts if abs(p.x) < 0.142 and abs(p.z - z) < 0.008]
    if pts:
        head_samples.append({
            "z": z,
            "x_max": round(max(p.x for p in pts), 4),
            "y_front": round(min(p.y for p in pts), 4),
            "y_back": round(max(p.y for p in pts), 4),
        })
report["head_profile"] = head_samples

# Images packed in blend
report["images"] = [{"name": img.name, "size": list(img.size), "packed": img.packed_file is not None} for img in bpy.data.images]

out_json = os.path.join(OUT_DIR, "airin_v2_measurements.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
print("WROTE:", out_json)

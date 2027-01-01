# -*- coding: utf-8 -*-
"""Step 6 (v3): Render all 464 lossless RGBA PNG frames (1920x1080, 30fps, film_transparent=True)
from airin_dance_bunbunbun_v3.blend using EEVEE with raytracing."""
import bpy
import os
import time

CLIENT_ANIM = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation"
ANIM_V3 = os.path.join(CLIENT_ANIM, "airin_dance_bunbunbun_v3.blend")
FRAMES_DIR = os.path.join(CLIENT_ANIM, "frames_rgba_v3")
os.makedirs(FRAMES_DIR, exist_ok=True)

TOTAL_FRAMES = 464

bpy.ops.wm.open_mainfile(filepath=ANIM_V3)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
scene.render.image_settings.compression = 15  # fast lossless PNG write
if hasattr(scene.eevee, "use_raytracing"):
    scene.eevee.use_raytracing = True

t0 = time.time()
for f in range(1, TOTAL_FRAMES + 1):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(FRAMES_DIR, f"airin_dance_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    if f % 50 == 0 or f == TOTAL_FRAMES:
        el = time.time() - t0
        rate = f / max(1e-3, el)
        eta = (TOTAL_FRAMES - f) / max(1e-3, rate)
        print(f"V3_RENDER_PROGRESS: {f}/{TOTAL_FRAMES} ({rate:.2f} fr/s, elapsed {el:.1f}s, ETA {eta:.0f}s)", flush=True)

print(f"V3_RENDER_ALL_464_DONE in {time.time() - t0:.1f}s", flush=True)

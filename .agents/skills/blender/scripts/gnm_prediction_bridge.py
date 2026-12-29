#!/usr/bin/env python3
"""
Google GNM Ecosystem Prediction & Full-Body Blender 5.3 Pipeline (gnm_prediction_bridge.py)
===========================================================================================
Integrates Google GNM Head Prediction (GLR 729-landmark detector/tracker + GMR 3D mesh
regressor + JAX FirstOrderFitter), LiteRT PCA<->OpenXR ExpressionMapper + EyeLookConverter +
AnimationSignalPostprocessor, Semantic CVAE Sampler, and sub-millimeter Head->Body Identity
Fusion with Blender 5.3 (`gnm_blender_bridge.py`).

Host Python automatically dispatches neural/JAX subcommands into `~/.cache/gnm/prediction_venv`
(isolated Python 3.12 runtime built via `uv`, skipping 1.2GB TensorFlow and Mitsuba).
"""
from __future__ import annotations

import argparse
from collections import deque
from collections.abc import Mapping, Sequence
import dataclasses
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
BLENDER_BRIDGE_PY = SCRIPT_DIR / "gnm_blender_bridge.py"
GNM_REPO_URL = "https://github.com/google/GNM.git"
BIJECTION_CACHE_NAME = "head_to_body_bijection_v4_r2.npz"

PREDICTION_VENV_PACKAGES: tuple[str, ...] = (
    "ai-edge-litert",
    "jax",
    "optax>=0.2.4",
    "chex",
    "einops",
    "absl-py",
    "etils",
    "imageio",
    "immutabledict",
    "importlib_resources",
    "jaxtyping",
    "matplotlib",
    "mediapy",
    "numpy",
    "opencv-python",
    "opt-einsum",
    "pillow",
    "pygltflib",
    "scipy",
    "tqdm",
    "trimesh",
    "typeguard==2.13.3",
    "typing_extensions",
)


def get_gnm_cache_root() -> Path:
    env = os.environ.get("GNM_CACHE_DIR", "").strip()
    return Path(env).expanduser().resolve() if env else (Path.home() / ".cache" / "gnm")


def get_prediction_venv_python() -> Path:
    venv_dir = get_gnm_cache_root() / "prediction_venv"
    if sys.platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _has_prediction_runtime() -> bool:
    try:
        import ai_edge_litert  # noqa: F401
        import cv2  # noqa: F401
        import gnm.prediction  # noqa: F401
        import jax  # noqa: F401
        import optax  # noqa: F401

        return True
    except Exception:
        return False


def _ensure_prediction_env(*, force_reinstall: bool = False) -> tuple[Path, Path]:
    cache_root = get_gnm_cache_root()
    repo_dir = cache_root / "repo"
    venv_dir = cache_root / "prediction_venv"
    venv_py = get_prediction_venv_python()
    cache_root.mkdir(parents=True, exist_ok=True)

    if not (repo_dir / ".git").exists():
        git_bin = shutil.which("git") or "git"
        proc = subprocess.run(
            [git_bin, "clone", "--depth", "1", GNM_REPO_URL, str(repo_dir)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"git clone failed: {proc.stderr.strip()}")

    uv_bin = shutil.which("uv") or "uv"
    if force_reinstall or not venv_py.is_file():
        proc_v = subprocess.run(
            [uv_bin, "venv", "--python", "3.12", str(venv_dir)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc_v.returncode != 0:
            raise RuntimeError(f"uv venv --python 3.12 failed: {proc_v.stderr.strip()}")

    probe = subprocess.run(
        [str(venv_py), "-c", "import jax, optax, cv2, ai_edge_litert, gnm.prediction"],
        capture_output=True,
        text=True,
    )
    if force_reinstall or probe.returncode != 0:
        proc_p = subprocess.run(
            [uv_bin, "pip", "install", "--python", str(venv_py), *PREDICTION_VENV_PACKAGES],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc_p.returncode != 0:
            raise RuntimeError(f"uv pip install packages failed: {proc_p.stderr.strip()}")
        proc_e = subprocess.run(
            [uv_bin, "pip", "install", "--python", str(venv_py), "--no-deps", "-e", str(repo_dir)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc_e.returncode != 0:
            raise RuntimeError(f"uv pip install -e repo failed: {proc_e.stderr.strip()}")

    return repo_dir, venv_py


def _redispatch_to_prediction_venv(raw_argv: Sequence[str]) -> int:
    _repo_dir, venv_py = _ensure_prediction_env(force_reinstall=False)
    env = os.environ.copy()
    env.setdefault("GNM_PREDICTION_CACHE_DIR", str(get_gnm_cache_root() / "prediction"))
    cmd = [str(venv_py), str(Path(__file__).resolve()), "--_inside-pred-venv", *raw_argv]
    proc = subprocess.run(cmd, env=env)
    return proc.returncode


# ============================================================================
# Exact 17,821-Vertex Head <-> Body Graph Isomorphism & Sub-Millimeter Fusion
# ============================================================================


def _smootherstep(t: np.ndarray) -> np.ndarray:
    tc = np.clip(t, 0.0, 1.0)
    return tc * tc * tc * (10.0 + tc * (-15.0 + 6.0 * tc))


def regularize_gmr_head_identity(identity_head: np.ndarray) -> np.ndarray:
    """Applies Tikhonov/Wiener prior shrinkage matching IdentityPriorLoss({'teeth': 100.0}) for feed-forward GMR."""
    out = np.asarray(identity_head, dtype=np.float64).copy()
    if out.shape != (253,):
        return np.asarray(identity_head, dtype=np.float32)
    # head [0:170]: preserve macro facial likeness while damping noisy high-order tail modes
    i_h = np.arange(170, dtype=np.float64)
    s_h = 1.0 / (1.0 + (i_h / 28.0) ** 2)
    out[:170] = 3.5 * np.tanh((s_h * out[:170]) / 3.5)
    # eyes [170:173]: keep inter-pupillary geometry within anatomical +-3.5 sigma
    out[170:173] = 3.5 * np.tanh(out[170:173] / 3.5)
    # teeth [173:253]: 100x stronger prior matching official IdentityPriorLoss(region_weights={'teeth': 100.0})
    i_t = np.arange(80, dtype=np.float64)
    s_t = 0.08 / (1.0 + (i_t / 4.0) ** 2)
    out[173:253] = 1.0 * np.tanh((s_t * out[173:253]) / 1.0)
    return out.astype(np.float32)


def get_head_to_body_bijection(*, force: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Computes/caches exact 17,821-vertex Quad-BFS bijection & broadband harmonic C2 neck-clavicle fade."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import gnm_blender_bridge as br

    v4_dir = br.get_cache_v4_dir()
    legacy_cache = v4_dir / "head_to_body_bijection_v4.npz"
    if legacy_cache.exists():
        legacy_cache.unlink(missing_ok=True)
    cache_path = v4_dir / BIJECTION_CACHE_NAME
    if cache_path.is_file() and not force:
        with np.load(cache_path, allow_pickle=False) as d:
            if {"h_to_b", "neck_fade", "ring_dist_head"}.issubset(set(d.keys())):
                return d["h_to_b"].astype(np.int32), d["neck_fade"].astype(np.float32)

    mh = br.GNMModelNumPy(br.ensure_model_npz("head"))
    mb = br.GNMModelNumPy(br.ensure_model_npz("body"))

    body_head_mask = mb.vertex_groups[mb.vg_lookup["head"]] > 0.5
    body_head_idx = np.where(body_head_mask)[0]
    if len(body_head_idx) != mh.num_vertices:
        raise RuntimeError(
            f"Head vertex count mismatch: head={mh.num_vertices} vs body['head']={len(body_head_idx)}"
        )

    eye_shift = 0.5 * (
        (mb.template_joint_positions[mb.joint_lookup["left_eye"]] + mb.template_joint_positions[mb.joint_lookup["right_eye"]])
        - (mh.template_joint_positions[mh.joint_lookup["left_eye"]] + mh.template_joint_positions[mh.joint_lookup["right_eye"]])
    )
    vh_shifted = mh.template_vertex_positions + eye_shift
    vb_cands = mb.template_vertex_positions[body_head_idx]

    try:
        from scipy.spatial import cKDTree

        dists, loc_nn = cKDTree(vb_cands).query(vh_shifted)
    except ImportError:
        dists = np.empty((mh.num_vertices,), dtype=np.float64)
        loc_nn = np.empty((mh.num_vertices,), dtype=np.int32)
        for s0 in range(0, mh.num_vertices, 512):
            s1 = min(mh.num_vertices, s0 + 512)
            d2 = np.sum((vh_shifted[s0:s1, None, :] - vb_cands[None, :, :]) ** 2, axis=-1)
            nn_blk = np.argmin(d2, axis=1)
            loc_nn[s0:s1] = nn_blk
            dists[s0:s1] = np.sqrt(d2[np.arange(s1 - s0), nn_blk])

    h_to_b = np.full(mh.num_vertices, -1, dtype=np.int32)
    b_used: set[int] = set()
    for hi in range(mh.num_vertices):
        if dists[hi] < 1e-5:
            bi = int(body_head_idx[loc_nn[hi]])
            if bi not in b_used:
                h_to_b[hi] = bi
                b_used.add(bi)

    qb_head = mb.quads[np.all(body_head_mask[mb.quads], axis=-1)]
    edge_to_quads_b: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for q in qb_head:
        for k in range(4):
            u, v = int(q[k]), int(q[(k + 1) % 4])
            edge_to_quads_b.setdefault((u, v), []).append((int(q[(k + 2) % 4]), int(q[(k + 3) % 4])))

    vert_to_quads_h: list[list[int]] = [[] for _ in range(mh.num_vertices)]
    for qi, q in enumerate(mh.quads):
        for k in range(4):
            vert_to_quads_h[int(q[k])].append(qi)

    queue = deque(int(i) for i in np.where(h_to_b >= 0)[0])
    while queue:
        hi = queue.popleft()
        for qi in vert_to_quads_h[hi]:
            q = mh.quads[qi]
            for e in range(4):
                h0, h1, h2, h3 = int(q[e]), int(q[(e + 1) % 4]), int(q[(e + 2) % 4]), int(q[(e + 3) % 4])
                if h_to_b[h0] >= 0 and h_to_b[h1] >= 0:
                    cands = edge_to_quads_b.get((int(h_to_b[h0]), int(h_to_b[h1])), [])
                    if len(cands) == 1:
                        b2, b3 = cands[0]
                        if h_to_b[h2] == -1 and b2 not in b_used:
                            h_to_b[h2] = b2
                            b_used.add(b2)
                            queue.append(h2)
                        if h_to_b[h3] == -1 and b3 not in b_used:
                            h_to_b[h3] = b3
                            b_used.add(b3)
                            queue.append(h3)

    if np.any(h_to_b < 0) or len(b_used) != mh.num_vertices:
        raise RuntimeError("Failed to establish complete 17,821-vertex Head-to-Body bijection")

    eb_diff = float(np.max(np.abs(mh.expression_basis - mb.expression_basis[:, h_to_b, :])))
    if eb_diff > 1e-6:
        raise RuntimeError(f"Expression basis parity check failed on bijection: max_diff={eb_diff}")

    # Compute topological quad-ring distance from non-head body torso vertices
    adj_b: list[set[int]] = [set() for _ in range(mb.num_vertices)]
    for q in mb.quads:
        for k in range(4):
            u, v = int(q[k]), int(q[(k + 1) % 4])
            adj_b[u].add(v)
            adj_b[v].add(u)

    ring_dist_b = np.full(mb.num_vertices, 999, dtype=np.int32)
    weld_seeds: list[int] = []
    for bi in body_head_idx.tolist():
        if any(not body_head_mask[nb] for nb in adj_b[bi]):
            ring_dist_b[bi] = 0
            weld_seeds.append(bi)

    q_ring = deque(weld_seeds)
    while q_ring:
        u = q_ring.popleft()
        nd = ring_dist_b[u] + 1
        for nb in adj_b[u]:
            if body_head_mask[nb] and ring_dist_b[nb] > nd:
                ring_dist_b[nb] = nd
                q_ring.append(nb)

    # Broadband 20-ring Discrete Harmonic + C2 Smootherstep anatomical fade:
    # - Pins unobserved chest/clavicle bib (rings 0..10) to 0.0 (eliminates clavicle donut bulge)
    # - Pins visible face (hockey_mask & ring>=29), ears, cranium (Y>=1.545), eyes, teeth, tongue to 1.0
    # - Solves graph Laplace equation L*w = 0 across the 18-ring cylindrical neck column
    adj_h: list[set[int]] = [set() for _ in range(mh.num_vertices)]
    for q in mh.quads:
        for k in range(4):
            u, v = int(q[k]), int(q[(k + 1) % 4])
            adj_h[u].add(v)
            adj_h[v].add(u)

    d_head_i = ring_dist_b[h_to_b]
    y_body_head = mb.template_vertex_positions[h_to_b, 1].astype(np.float64)
    hm_w = mh.vertex_groups[mh.vg_lookup["hockey_mask"]]
    ears_m = mh.vertex_groups[mh.vg_lookup["ears"]] > 0.1
    non_skin_m = d_head_i >= 900

    pin_zero = d_head_i <= 10
    pin_one = ((hm_w > 0.5) & (d_head_i >= 29)) | ears_m | non_skin_m | (y_body_head >= 1.545)
    pin_zero = pin_zero & (~pin_one)

    w_harm = np.clip((d_head_i.astype(np.float64) - 10.0) / 20.0, 0.0, 1.0)
    w_harm[pin_zero] = 0.0
    w_harm[pin_one] = 1.0
    free_idx = np.where(~(pin_zero | pin_one))[0]
    nbr_lists = [np.array(sorted(adj_h[i]), dtype=np.int32) for i in range(mh.num_vertices)]
    deg = np.array([max(1, len(adj_h[i])) for i in range(mh.num_vertices)], dtype=np.float64)
    edges_u = np.concatenate([np.full(len(nbr_lists[i]), i, dtype=np.int32) for i in free_idx])
    edges_v = np.concatenate([nbr_lists[i] for i in free_idx])
    for _ in range(600):
        acc = np.bincount(edges_u, weights=w_harm[edges_v], minlength=mh.num_vertices)
        w_harm[free_idx] = acc[free_idx] / deg[free_idx]

    neck_fade = _smootherstep(w_harm).astype(np.float32)

    tmp = v4_dir / f"{BIJECTION_CACHE_NAME}.tmp.{os.getpid()}"
    try:
        np.savez(tmp, h_to_b=h_to_b, neck_fade=neck_fade, ring_dist_head=d_head_i.astype(np.int32))
        actual = tmp if tmp.exists() else Path(f"{tmp}.npz")
        os.replace(actual, cache_path)
    finally:
        for c in (tmp, Path(f"{tmp}.npz")):
            if c.exists():
                c.unlink(missing_ok=True)
    return h_to_b, neck_fade


def project_head_identity_to_body(
    head_identity: np.ndarray,
    *,
    lambda_reg: float = 1e-2,
) -> dict[str, Any]:
    """Projects 253D GNM Head identity onto GNM Body (face+teeth+eyes PCA + seamless C2 residual)."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import gnm_blender_bridge as br

    mh = br.GNMModelNumPy(br.ensure_model_npz("head"))
    mb = br.GNMModelNumPy(br.ensure_model_npz("body"))
    h_to_b, neck_fade = get_head_to_body_bijection()
    with np.load(br.get_cache_v4_dir() / BIJECTION_CACHE_NAME, allow_pickle=False) as bd:
        ring_dist_head = bd["ring_dist_head"].astype(np.int32)

    c_head = np.asarray(head_identity, dtype=np.float64).reshape((mh.identity_dim,))
    delta_head = np.einsum("i,ivc->vc", c_head, mh.vertex_identity_basis.astype(np.float64), optimize=True)
    faded_delta = delta_head * neck_fade[:, None].astype(np.float64)

    slices_b = mb.identity_slices()
    proj_indices: list[int] = []
    for sl_name in ("face", "teeth", "eyes"):
        if sl_name in slices_b:
            s0, s1 = slices_b[sl_name]
            proj_indices.extend(range(s0, s1))
    proj_idx_arr = np.array(proj_indices, dtype=np.int32)

    # Basis matrix B_sub of shape (183, 17821, 3) -> weighted least squares emphasizing eye spheres (15x)
    b_sub = mb.vertex_identity_basis[proj_idx_arr][:, h_to_b, :].astype(np.float64)
    v_weights = np.ones((mh.num_vertices,), dtype=np.float64)
    eye_mask_h = mh.vertex_group_mask("left_eye", "right_eye")
    v_weights[eye_mask_h] = 15.0
    sqrt_w = np.sqrt(v_weights)[:, None]

    t_mat = (b_sub * sqrt_w[None, :, :]).reshape(len(proj_indices), -1).T
    y_vec = (faded_delta * sqrt_w).reshape(-1)
    reg = lambda_reg * np.eye(len(proj_indices), dtype=np.float64)
    c_proj = np.linalg.solve(t_mat.T @ t_mat + reg, t_mat.T @ y_vec)

    pca_recon_on_head = np.einsum("k,kvc->vc", c_proj, b_sub, optimize=True)
    # Exact residual preserves cornea-to-eyelid contact to 0.000 mm while fading smoothly across 20 neck rings
    res_on_head = faded_delta - pca_recon_on_head

    residual_body = np.zeros((mb.num_vertices, 3), dtype=np.float32)
    residual_body[h_to_b] = res_on_head.astype(np.float32)

    body_id_dict = {mb.identity_names[int(idx)]: float(val) for idx, val in zip(proj_idx_arr, c_proj)}
    face_interior = neck_fade > 0.999
    pca_only_err = np.linalg.norm(faded_delta[face_interior] - pca_recon_on_head[face_interior], axis=-1)
    fused_err = np.linalg.norm(
        faded_delta[face_interior] - (pca_recon_on_head[face_interior] + res_on_head[face_interior]),
        axis=-1,
    )
    weld_ring = ring_dist_head == 0
    total_disp_on_head = pca_recon_on_head + res_on_head
    disp_norms_mm = np.linalg.norm(total_disp_on_head, axis=-1) * 1000.0
    neck_seam_step = float(disp_norms_mm[weld_ring].max()) if np.any(weld_ring) else 0.0
    y_bh = mb.template_vertex_positions[h_to_b, 1]
    clavicle_bib_max_mm = float(disp_norms_mm[y_bh < 1.45].max()) if np.any(y_bh < 1.45) else 0.0
    ring_steps: list[float] = []
    for r_i in range(0, 29):
        m0, m1 = (ring_dist_head == r_i), (ring_dist_head == (r_i + 1))
        if np.any(m0) and np.any(m1):
            ring_steps.append(abs(float(disp_norms_mm[m1].mean() - disp_norms_mm[m0].mean())))
    neck_max_ring_step_mm = max(ring_steps) if ring_steps else 0.0

    return {
        "body_identity_dict": body_id_dict,
        "residual_vertices_gnm": residual_body,
        "pca_only_max_err_mm": round(float(pca_only_err.max()) * 1000.0, 4),
        "pca_only_mean_err_mm": round(float(pca_only_err.mean()) * 1000.0, 4),
        "fused_face_max_err_mm": round(float(fused_err.max()) * 1000.0, 6),
        "neck_seam_step_mm": round(neck_seam_step, 6),
        "clavicle_bib_max_mm": round(clavicle_bib_max_mm, 4),
        "neck_max_ring_step_mm": round(neck_max_ring_step_mm, 4),
    }


# ============================================================================
# LiteRT OpenXR Conversion + Postprocessing & Upright Pose Extraction
# ============================================================================


def convert_pca_sequence_to_openxr(
    expression_pca: np.ndarray,
    rotations_head: np.ndarray,
    *,
    apply_postprocessing: bool = True,
) -> tuple[np.ndarray, np.ndarray, tuple[str, ...]]:
    """Runs official LiteRT ExpressionMapper + EyeLookConverter + stateful postprocessors."""
    from ai_edge_litert import interpreter as litert_interp
    from gnm import gnm_specs
    from gnm.shape.conversion.openxr.pca_to_openxr import (
        expression_mapper_metadata,
        eye_look_converter,
        model_loader as oxr_model_loader,
    )
    from gnm.shape.conversion.openxr.pca_to_openxr.postprocessing import animation_signal_postprocessor as post_mod

    expr_arr = np.asarray(expression_pca, dtype=np.float32)
    rot_arr = np.asarray(rotations_head, dtype=np.float32)
    if expr_arr.ndim == 1:
        expr_arr = expr_arr[None, :]
    if rot_arr.ndim == 2:
        rot_arr = rot_arr[None, :, :]
    num_f = expr_arr.shape[0]

    mapper_dir = oxr_model_loader.resolve_openxr_mapper_dir_from_remote(gnm_specs.GNMMajorVersion.V4)
    meta = expression_mapper_metadata.ExpressionMapperMetadata.from_json_file(mapper_dir / "metadata.json")
    oxr_names = tuple(meta.output_expression_names)

    interp = litert_interp.Interpreter(model_path=str(mapper_dir / "model.tflite"), num_threads=2)
    interp.allocate_tensors()
    in_det = interp.get_input_details()[0]
    out_det = interp.get_output_details()[0]
    sig = tuple(int(x) for x in in_det.get("shape_signature", in_det["shape"]))

    if sig[0] == -1 and num_f > 1:
        interp.resize_tensor_input(in_det["index"], [num_f, expr_arr.shape[1]])
        interp.allocate_tensors()
        interp.set_tensor(in_det["index"], np.ascontiguousarray(expr_arr))
        interp.invoke()
        mapped = interp.get_tensor(out_det["index"]).copy()
    else:
        rows = []
        for i in range(num_f):
            interp.set_tensor(in_det["index"], np.ascontiguousarray(expr_arr[i : i + 1]))
            interp.invoke()
            rows.append(interp.get_tensor(out_det["index"])[0].copy())
        mapped = np.stack(rows, axis=0)

    eye_conv = eye_look_converter.EyeLookConverter(oxr_names)
    # GNM Head joint order: 0=neck, 1=head, 2=left_eye, 3=right_eye
    raw_oxr = eye_conv(mapped, rot_arr[:, 2, :], rot_arr[:, 3, :]).astype(np.float32)

    if not apply_postprocessing:
        return raw_oxr, raw_oxr.copy(), oxr_names

    p_tongue = post_mod.TonguePostprocessor()
    p_smooth = post_mod.SelectiveSmoothingPostprocessor()
    p_wink = post_mod.EyeWinkPostprocessor()
    post_rows = []
    for i in range(num_f):
        v = raw_oxr[i].astype(np.float64)
        v = p_tongue.postprocess(v)
        v = p_smooth.postprocess(v)
        v = p_wink.postprocess(v)
        post_rows.append(np.clip(v, 0.0, 1.0).astype(np.float32))
    return raw_oxr, np.stack(post_rows, axis=0), oxr_names


def extract_upright_head_rotations(
    rotations_head_world: np.ndarray,
    world_to_camera: np.ndarray,
) -> np.ndarray:
    """Unwraps OpenCV camera-space root flip diag(1,-1,-1) so neck is upright in GNM/Blender world."""
    sys.path.insert(0, str(SCRIPT_DIR))
    import gnm_blender_bridge as br

    rots = np.asarray(rotations_head_world, dtype=np.float64)
    w2c = np.asarray(world_to_camera, dtype=np.float64)
    single = rots.ndim == 2
    if single:
        rots = rots[None, :, :]
    if w2c.ndim == 2:
        w2c = np.broadcast_to(w2c[None, :, :], (rots.shape[0], 4, 4))

    out = rots.copy()
    d_flip = np.diag([1.0, -1.0, -1.0])
    r_neck_mats = br.axis_angle_to_rotation_matrix(rots[:, 0, :])
    r_neck_upright = np.einsum("ab,fbc,fcd->fad", d_flip, w2c[:, :3, :3], r_neck_mats)
    out[:, 0, :] = br.rotation_matrix_to_axis_angles(r_neck_upright)
    return (out[0] if single else out).astype(np.float32)


# ============================================================================
# 729-Point Landmarks & 3D Quad Wireframe Reprojection Audit Renderer
# ============================================================================


def _project_opencv(points_3d: np.ndarray, w2c: np.ndarray, k_mat: np.ndarray) -> np.ndarray:
    pts = np.asarray(points_3d, dtype=np.float64)
    cam_pts = (w2c[:3, :3] @ pts.T).T + w2c[:3, 3][None, :]
    z = np.maximum(cam_pts[:, 2:3], 1e-4)
    norm_xy = cam_pts[:, :2] / z
    u = k_mat[0, 0] * norm_xy[:, 0] + k_mat[0, 1] * norm_xy[:, 1] + k_mat[0, 2]
    v = k_mat[1, 1] * norm_xy[:, 1] + k_mat[1, 2]
    return np.stack([u, v], axis=-1)


def render_reprojection_audit_png(
    *,
    images_rgb: Sequence[np.ndarray],
    gnm_head: Any,
    vertices_seq: np.ndarray,
    w2c_seq: np.ndarray,
    k_seq: np.ndarray,
    obs_landmarks_seq: np.ndarray | None,
    proj_landmarks_seq: np.ndarray | None,
    title_label: str,
    out_png: Path,
) -> dict[str, float | None]:
    import cv2

    quads = np.asarray(gnm_head.quads, dtype=np.int32)
    # Subsample every 2nd quad edge for crisp translucent facial wireframe without cluttering landmarks
    e0 = quads[::2, [0, 1, 2, 3]].reshape(-1)
    e1 = quads[::2, [1, 2, 3, 0]].reshape(-1)

    panels: list[np.ndarray] = []
    mean_errs: list[float] = []
    med_errs: list[float] = []

    max_panels = min(len(images_rgb), 4)
    for idx in range(max_panels):
        rgb = np.asarray(images_rgb[idx], dtype=np.uint8).copy()
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        wire = bgr.copy()
        h, w = bgr.shape[:2]

        pts2d = _project_opencv(vertices_seq[idx], w2c_seq[idx], k_seq[idx])
        pts_i = np.round(pts2d).astype(np.int32)
        in_bounds = (
            (pts_i[:, 0] >= -w)
            & (pts_i[:, 0] < 2 * w)
            & (pts_i[:, 1] >= -h)
            & (pts_i[:, 1] < 2 * h)
        )
        valid_e = in_bounds[e0] & in_bounds[e1]
        segs = np.stack([pts_i[e0[valid_e]], pts_i[e1[valid_e]]], axis=1)
        if len(segs) > 0:
            cv2.polylines(wire, list(segs), isClosed=False, color=(215, 225, 65), thickness=1, lineType=cv2.LINE_AA)
        canvas = cv2.addWeighted(wire, 0.34, bgr, 0.66, 0.0)

        err_txt = "GMR Feed-Forward"
        if obs_landmarks_seq is not None:
            obs_xy = obs_landmarks_seq[idx]
            for px, py in np.round(obs_xy).astype(np.int32):
                if 0 <= px < w and 0 <= py < h:
                    cv2.circle(canvas, (int(px), int(py)), 1, (40, 175, 255), -1, lineType=cv2.LINE_AA)
        if proj_landmarks_seq is not None and obs_landmarks_seq is not None:
            pr_xy = proj_landmarks_seq[idx]
            errs = np.linalg.norm(obs_landmarks_seq[idx] - pr_xy, axis=-1)
            m_e, md_e = float(errs.mean()), float(np.median(errs))
            mean_errs.append(m_e)
            med_errs.append(md_e)
            err_txt = f"729-LM err: mean={m_e:.2f}px med={md_e:.2f}px"
            for px, py in np.round(pr_xy).astype(np.int32):
                if 0 <= px < w and 0 <= py < h:
                    cv2.circle(canvas, (int(px), int(py)), 1, (80, 245, 110), -1, lineType=cv2.LINE_AA)

        line1 = f"{title_label} [{idx + 1}/{len(images_rgb)}]"
        line2 = err_txt
        font_face = cv2.FONT_HERSHEY_SIMPLEX
        margin_x = 14
        avail_w = max(60, w - 2 * margin_x)
        tw1_unit = max(1, cv2.getTextSize(line1, font_face, 1.0, 1)[0][0])
        tw2_unit = max(1, cv2.getTextSize(line2, font_face, 1.0, 1)[0][0])
        font_sc = min(0.56, float(avail_w) / float(max(tw1_unit, tw2_unit)))
        while font_sc > 0.22:
            w1 = cv2.getTextSize(line1, font_face, font_sc, 1)[0][0]
            w2 = cv2.getTextSize(line2, font_face, font_sc, 1)[0][0]
            if max(w1, w2) <= avail_w:
                break
            font_sc *= 0.95
        th1 = cv2.getTextSize(line1, font_face, font_sc, 1)[0][1]
        th2 = cv2.getTextSize(line2, font_face, font_sc, 1)[0][1]
        bar_h = min(h, max(44, th1 + th2 + 22))
        header = canvas[:bar_h].copy()
        cv2.rectangle(header, (0, 0), (w, bar_h), (20, 23, 30), -1)
        canvas[:bar_h] = cv2.addWeighted(header, 0.84, canvas[:bar_h], 0.16, 0.0)
        y1 = 8 + th1
        y2 = y1 + 8 + th2
        cv2.putText(canvas, line1, (margin_x, y1), font_face, font_sc, (244, 247, 252), 1, cv2.LINE_AA)
        cv2.putText(canvas, line2, (margin_x, y2), font_face, font_sc, (182, 240, 212), 1, cv2.LINE_AA)
        panels.append(canvas)

    if len(panels) == 1:
        final_bgr = panels[0]
    else:
        ph, pw = panels[0].shape[:2]
        resized = [cv2.resize(p, (pw, ph), interpolation=cv2.INTER_AREA) for p in panels]
        while len(resized) < 4 and len(resized) > 2:
            resized.append(np.zeros_like(resized[0]))
        if len(resized) == 2:
            final_bgr = np.hstack(resized)
        else:
            final_bgr = np.vstack([np.hstack(resized[:2]), np.hstack(resized[2:4])])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    ok, enc = cv2.imencode(".png", final_bgr)
    if not ok:
        raise RuntimeError(f"Failed to encode audit PNG: {out_png}")
    out_png.write_bytes(enc.tobytes())
    return {
        "mean_reproj_px": round(float(np.mean(mean_errs)), 3) if mean_errs else None,
        "median_reproj_px": round(float(np.mean(med_errs)), 3) if med_errs else None,
    }


# ============================================================================
# Core Prediction Runners: Image(s), Video, Capture Saving & Blender Handoff
# ============================================================================


def _resolve_landmark_preset(requested: str | None) -> str:
    if requested:
        return requested
    high_dir = get_gnm_cache_root() / "prediction" / "v4_0" / "landmarks" / "head" / "vit_large"
    default_high = Path.home() / ".cache" / "gnm" / "prediction" / "v4_0" / "landmarks" / "head" / "vit_large"
    if (high_dir / "model.tflite").is_file() or (default_high / "model.tflite").is_file():
        return "vit_large"
    return "edge_xxs"


def _scale_stage_steps(stages: Sequence[Any], fit_steps: int | None) -> tuple[Any, ...]:
    if fit_steps is None:
        return tuple(stages)
    from gnm.prediction.fitter import sampling as sampling_module
    from gnm.prediction.fitter.scenarios import presets

    steps = max(10, int(fit_steps))
    out = []
    for st in stages:
        new_lr = st.learning_rate if isinstance(st.learning_rate, float) else presets.warmup_cosine_schedule(steps)
        new_sampler = st.sampler
        if isinstance(new_sampler, sampling_module.ChunkSampler):
            new_sampler = dataclasses.replace(new_sampler, steps_per_chunk=steps)
        step_count = min(st.num_steps, max(20, steps // 4)) if st.name == "rigid_alignment" else steps
        if not isinstance(st.learning_rate, float):
            new_lr = presets.warmup_cosine_schedule(step_count)
        out.append(dataclasses.replace(st, num_steps=step_count, learning_rate=new_lr, sampler=new_sampler))
    return tuple(out)


def _save_capture_bundle(
    *,
    capture_path: Path,
    identity_head: np.ndarray,
    expression_pca: np.ndarray,
    rotations_head_world: np.ndarray,
    translation_head: np.ndarray,
    world_to_camera: np.ndarray,
    intrinsic_matrix: np.ndarray,
    image_size_wh: tuple[int, int],
    fps: float,
    apply_postprocessing: bool = True,
    extra_meta: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    oxr_raw, oxr_post, oxr_names = convert_pca_sequence_to_openxr(
        expression_pca,
        rotations_head_world,
        apply_postprocessing=apply_postprocessing,
    )
    rots_upright = extract_upright_head_rotations(rotations_head_world, world_to_camera)
    fusion = project_head_identity_to_body(identity_head)

    capture_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = capture_path.parent / f".{capture_path.name}.tmp.{os.getpid()}"
    try:
        np.savez(
            tmp,
            identity_head=identity_head.astype(np.float32),
            expression_pca=expression_pca.astype(np.float32),
            expression_openxr_raw=oxr_raw.astype(np.float32),
            expression_openxr_post=oxr_post.astype(np.float32),
            openxr_names=np.array(oxr_names, dtype=np.str_),
            rotations_head_world=rotations_head_world.astype(np.float32),
            rotations_head_upright=rots_upright.astype(np.float32),
            translation_head=translation_head.astype(np.float32),
            world_to_camera=world_to_camera.astype(np.float32),
            intrinsic_matrix=intrinsic_matrix.astype(np.float32),
            image_size=np.array(image_size_wh, dtype=np.int32),
            fps=np.array(float(fps), dtype=np.float32),
            residual_vertices_gnm=fusion["residual_vertices_gnm"].astype(np.float32),
        )
        actual = tmp if tmp.exists() else Path(f"{tmp}.npz")
        os.replace(actual, capture_path)
    finally:
        for c in (tmp, Path(f"{tmp}.npz")):
            if c.exists():
                c.unlink(missing_ok=True)

    summary = {
        "capture_npz": str(capture_path),
        "num_frames": int(expression_pca.shape[0]),
        "fps": float(fps),
        "image_size_wh": list(image_size_wh),
        "pca_only_mean_err_mm": fusion["pca_only_mean_err_mm"],
        "pca_only_max_err_mm": fusion["pca_only_max_err_mm"],
        "fused_face_max_err_mm": fusion["fused_face_max_err_mm"],
        "neck_seam_step_mm": fusion["neck_seam_step_mm"],
        "body_identity_projected": fusion["body_identity_dict"],
        **(dict(extra_meta) if extra_meta else {}),
    }
    summary_path = capture_path.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"fusion": fusion, "summary": summary, "summary_path": str(summary_path)}


def _handoff_to_blender(
    *,
    capture_path: Path,
    fusion: Mapping[str, Any],
    target: str,
    body_spec_path: str | None,
    target_height_m: float | None,
    pose_preset: str | None,
    material_style: str | None,
    anim_driver: str,
    neck_retarget_mode: str | None,
    match_camera: bool,
    w2c_first: np.ndarray | None,
    k_first: np.ndarray | None,
    image_size_wh: tuple[int, int] | None,
    out_blend: str | None,
    out_glb: str | None,
    render_preview: str | None,
    render_mp4: str | None,
    render_view: str | None,
    fps: float | None,
    source_audio_media: str | None,
    strict: bool,
) -> dict[str, Any] | None:
    if not any([out_blend, out_glb, render_preview, render_mp4]):
        return None

    spec: dict[str, Any] = {}
    if body_spec_path:
        bp = Path(body_spec_path).expanduser().resolve()
        spec.update(json.loads(bp.read_text(encoding="utf-8")))

    spec["variant"] = target
    spec["capture_npz"] = str(capture_path)
    spec["anim_driver"] = anim_driver
    if neck_retarget_mode:
        spec["neck_retarget_mode"] = neck_retarget_mode
    if material_style:
        spec["material_style"] = material_style

    if target == "body":
        id_merged = dict(spec.get("identity") or {})
        id_merged.update(fusion["body_identity_dict"])
        spec["identity"] = id_merged
        spec["head_residual_npz"] = str(capture_path)
        if target_height_m is not None:
            spec["target_height_m"] = float(target_height_m)
        if pose_preset is not None:
            spec["pose_preset"] = pose_preset
        spec.setdefault("ground_plant", True)
    else:
        with np.load(capture_path, allow_pickle=False) as cap:
            spec["identity"] = cap["identity_head"].astype(float).tolist()
        spec["ground_plant"] = not match_camera

    if match_camera and w2c_first is not None and k_first is not None and image_size_wh is not None:
        spec["matched_camera"] = {
            "width": int(image_size_wh[0]),
            "height": int(image_size_wh[1]),
            "intrinsic_matrix": np.asarray(k_first, dtype=float).tolist(),
            "world_to_camera": np.asarray(w2c_first, dtype=float).tolist(),
        }
        if target == "head" and not neck_retarget_mode:
            spec["neck_retarget_mode"] = "camera_raw"
            spec["ground_plant"] = False

    if out_blend:
        spec["out_blend"] = str(Path(out_blend).expanduser().resolve())
    if out_glb:
        spec["out_glb"] = str(Path(out_glb).expanduser().resolve())
    if render_preview:
        spec["render_preview"] = str(Path(render_preview).expanduser().resolve())
    if render_mp4:
        spec["render_mp4"] = str(Path(render_mp4).expanduser().resolve())
    if render_view:
        spec["render_view"] = render_view
    if fps is not None:
        spec["render_fps"] = float(fps)
    if source_audio_media:
        spec["source_audio_media"] = source_audio_media

    with tempfile.NamedTemporaryFile("w", suffix=".gnm_spec.json", delete=False, encoding="utf-8") as tf:
        json.dump(spec, tf, ensure_ascii=False, indent=2)
        spec_tmp = Path(tf.name)
    try:
        cmd = [sys.executable, str(BLENDER_BRIDGE_PY), "build", "--spec", str(spec_tmp), "--json"]
        if strict:
            cmd.append("--strict")
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError(f"Blender bridge build failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
        return json.loads(proc.stdout)
    finally:
        spec_tmp.unlink(missing_ok=True)


# ============================================================================
# CLI Subcommand Implementations (Inside prediction_venv)
# ============================================================================


def cmd_setup_prediction(args: argparse.Namespace) -> dict[str, Any]:
    repo_dir, venv_py = _ensure_prediction_env(force_reinstall=args.force)
    # Pre-cache GNM V4 shape models via blender bridge
    subprocess.run(
        [str(venv_py), str(BLENDER_BRIDGE_PY), "fetch", "--variant", "all", "--json"],
        check=True,
        capture_output=True,
    )
    presets_to_load = ("edge_xxs", "vit_large") if args.preset == "all" else (
        ("edge_xxs",) if args.preset == "fast" else ("vit_large",)
    )
    code = (
        "import json\n"
        "from gnm import gnm_specs\n"
        "from gnm.prediction.models import catalog\n"
        "from gnm.prediction.predictors import gmr, landmarks\n"
        "from gnm.shape import gnm_numpy\n"
        "from gnm.shape.conversion.openxr.pca_to_openxr import model_loader as oxr_loader\n"
        f"for pr in {presets_to_load!r}:\n"
        "    landmarks.LandmarkModel.from_remote(version=gnm_numpy.GNMMajorVersion.V4, variant=gnm_numpy.GNMVariant.HEAD, preset=catalog.LandmarkModelPreset(pr))\n"
        "gmr.GMRModel.from_remote(version=gnm_numpy.GNMMajorVersion.V4, variant=gnm_numpy.GNMVariant.HEAD, preset=catalog.GMRModelPreset.VIT_LARGE, signature='inference_with_camera_to_image')\n"
        "mdir = oxr_loader.resolve_openxr_mapper_dir_from_remote(gnm_specs.GNMMajorVersion.V4)\n"
        "print('WEIGHTS_OK:' + str(mdir))\n"
    )
    proc = subprocess.run(
        [str(venv_py), "-c", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Model weight download failed:\n{proc.stderr}\n{proc.stdout}")

    # Also build/verify 17,821-vertex Head->Body bijection cache
    proc_b = subprocess.run(
        [
            str(venv_py),
            "-c",
            f"import sys; sys.path.insert(0, {str(SCRIPT_DIR)!r}); import gnm_prediction_bridge as p; h2b, nf = p.get_head_to_body_bijection(); print(len(h2b), float(nf.min()), float(nf.max()))",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc_b.returncode != 0:
        raise RuntimeError(f"Bijection cache failed: {proc_b.stderr}")

    return {
        "status": "PASS",
        "repo_dir": str(repo_dir),
        "prediction_venv_python": str(venv_py),
        "preset_cached": args.preset,
        "bijection_vertices": 17821,
    }


def cmd_predict_image(args: argparse.Namespace) -> dict[str, Any]:
    from gnm.prediction import gnm_loader
    from gnm.prediction.fitter import (
        collection as collection_module,
        first_order_fitter,
        forward,
        parameters as parameters_module,
        sample_data_loader,
    )
    from gnm.prediction.fitter.losses import face_losses
    from gnm.prediction.fitter.processors import (
        box as box_processor,
        gmr as gmr_processor,
        image_io,
        intrinsics,
        landmark_weights,
        landmarks as landmarks_processor,
        pipeline as pipeline_module,
        pnp_initializer,
    )
    from gnm.prediction.fitter.scenarios import collection_builder, presets, scenario as scenario_mod
    from gnm.prediction.models import catalog
    from gnm.prediction.predictors import gmr, landmarks
    from gnm.prediction.predictors.core import camera as core_camera
    from gnm.prediction.predictors.detectors import iterative_detector
    from gnm.shape import gnm_jax, gnm_numpy

    raw_inputs: list[str] = []
    if args.inputs:
        raw_inputs.extend(args.inputs)
    if args.input:
        raw_inputs.append(args.input)
    if not raw_inputs:
        raise ValueError("Specify --input <path_or_sample> or --inputs <img1> <img2> ...")

    loaded_imgs: list[np.ndarray] = []
    resolved_paths: list[str] = []
    for item in raw_inputs:
        smp = sample_data_loader.load_sample(item)
        if smp.images.ndim == 3:
            loaded_imgs.append(np.asarray(smp.images, dtype=np.uint8))
        else:
            for fr in smp.images:
                loaded_imgs.append(np.asarray(fr, dtype=np.uint8))
        resolved_paths.extend(str(p) for p in smp.media_paths)

    shapes = {(im.shape[1], im.shape[0]) for im in loaded_imgs}
    if len(shapes) > 1:
        # Standardize multi-image set to first image dimensions preserving center crop/resize if mixed
        import PIL.Image

        w0, h0 = loaded_imgs[0].shape[1], loaded_imgs[0].shape[0]
        loaded_imgs = [
            np.asarray(PIL.Image.fromarray(im).resize((w0, h0), PIL.Image.Resampling.LANCZOS), dtype=np.uint8)
            if (im.shape[1], im.shape[0]) != (w0, h0)
            else im
            for im in loaded_imgs
        ]
    width, height = loaded_imgs[0].shape[1], loaded_imgs[0].shape[0]

    sc_arg = args.scenario
    if sc_arg == "auto":
        scen = (
            scenario_mod.Scenario.SINGLE_PERSON_IMAGE
            if len(loaded_imgs) == 1
            else scenario_mod.Scenario.SINGLE_PERSON_IMAGES
        )
    elif sc_arg == "single":
        scen = scenario_mod.Scenario.SINGLE_PERSON_IMAGE
    elif sc_arg == "same_person":
        scen = scenario_mod.Scenario.SINGLE_PERSON_IMAGES
    else:
        scen = scenario_mod.Scenario.INDEPENDENT_IMAGES

    lm_preset = _resolve_landmark_preset(args.landmark_preset)
    landmark_model = landmarks.LandmarkModel.from_remote(
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
        preset=catalog.LandmarkModelPreset(lm_preset),
    )
    gmr_model = gmr.GMRModel.from_remote(
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
        preset=catalog.GMRModelPreset.VIT_LARGE,
        signature="inference_with_camera_to_image",
    )
    gnm_np = gnm_loader.load_gnm_from_remote(
        gnm_numpy.GNM,
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
    )
    detector = iterative_detector.IterativeDetector(model=landmark_model)

    t0 = time.perf_counter()
    obs_lms: np.ndarray | None = None
    proj_lms: np.ndarray | None = None

    if args.mode == "gmr":
        rois = []
        for idx, im in enumerate(loaded_imgs):
            boxes = detector.predict_from_image(im)
            if not boxes:
                raise ValueError(f"No face detected in image[{idx}] ({resolved_paths[min(idx, len(resolved_paths)-1)]})")
            rois.append(gmr_model.roi_from_box(boxes[0]))
        intr = core_camera.PinholeIntrinsics.from_image_sizes([(width, height)] * len(loaded_imgs))
        pred = gmr_model.predict_from_rois(loaded_imgs, rois, camera_to_image=intr.crop(rois))
        if scen == scenario_mod.Scenario.SINGLE_PERSON_IMAGES:
            id_head = pred.identity.mean(axis=0).astype(np.float32)
        else:
            id_head = pred.identity[0].astype(np.float32)
        id_head = regularize_gmr_head_identity(id_head)
        expr_pca = pred.expression.astype(np.float32)
        rots_w = pred.rotations.astype(np.float32)
        trans_w = pred.translation.astype(np.float32)
        w2c_seq = np.broadcast_to(np.eye(4, dtype=np.float32)[None, :, :], (len(loaded_imgs), 4, 4)).copy()
        k_seq = intr.camera_to_image.astype(np.float32)
        verts_seq = gnm_np(
            identity=np.broadcast_to(id_head[None, :], (len(loaded_imgs), id_head.shape[0])),
            expression=expr_pca,
            rotations=rots_w,
            translation=trans_w,
        )
    else:
        gnm_jnp = gnm_jax.GNM.from_gnm(gnm_np)
        img_proc = image_io.ImageProcessor(
            views=(image_io.ImageListSource.create(loaded_imgs),),
            stack_axis=scen.stack_axis,
        )
        builder = collection_builder.CollectionBuilder.from_scenario(
            scen,
            gnm_np=gnm_np,
            image_processor=img_proc,
        )
        stages = _scale_stage_steps(presets.presets_for_scenario(scen), args.fit_steps)
        fitter = first_order_fitter.FirstOrderFitter(
            stages=stages,
            forward_fn=lambda p, c: forward.landmark_fitting_forward(gnm_jnp=gnm_jnp, parameters=p, collection=c),
            losses=face_losses.build_face_loss(gnm_np=gnm_np),
            verbose=False,
        )
        pipe = pipeline_module.ProcessorPipeline(
            processors=(
                builder.processors[0],
                box_processor.IndependentImageBoxProcessor(detector=detector),
                landmarks_processor.DenseLandmarksProcessor(model=landmark_model, refinement_steps=0),
                *builder.processors[1:],
                landmark_weights.OutOfFrameWeightsProcessor(),
                intrinsics.IntrinsicsFromImageSizeProcessor(),
                gmr_processor.GMRProcessor(model=gmr_model, gnm_np=gnm_np),
                pnp_initializer.GNMPnPInitializer(gnm_np=gnm_np),
                fitter,
            )
        )
        obs, fitted = pipe.process(collection_module.Collection(), parameters_module.FittingParameters())
        fwd_out = forward.landmark_fitting_forward(gnm_jnp=gnm_jnp, parameters=fitted, collection=obs)

        n_items = len(loaded_imgs)
        b_gnm = fitted.gnm.broadcast_to(obs.batch_shape)
        id_all = np.asarray(b_gnm.identity.value, dtype=np.float32).reshape(n_items, -1)
        id_head = id_all[0]
        expr_pca = np.asarray(b_gnm.expression.value, dtype=np.float32).reshape(n_items, -1)
        rots_w = np.asarray(b_gnm.rotations.value, dtype=np.float32).reshape(n_items, 4, 3)
        trans_w = np.asarray(b_gnm.translation.value, dtype=np.float32).reshape(n_items, 3)

        eff_cam = fitted.camera.broadcast_to(obs.batch_shape)
        w2c_raw, k_raw = eff_cam.get_opencv_matrices()
        w2c_seq = np.asarray(w2c_raw, dtype=np.float32).reshape(n_items, 4, 4)
        k_seq = np.asarray(k_raw, dtype=np.float32).reshape(n_items, 3, 3)
        verts_seq = np.asarray(fwd_out.vertices, dtype=np.float32).reshape(n_items, gnm_np.num_vertices, 3)
        obs_lms = np.asarray(obs.points, dtype=np.float32).reshape(n_items, -1, 2)
        proj_lms = np.asarray(fwd_out.landmarks_2d, dtype=np.float32).reshape(n_items, -1, 2)

    elapsed_s = round(time.perf_counter() - t0, 3)

    audit_metrics: dict[str, float | None] = {"mean_reproj_px": None, "median_reproj_px": None}
    if args.out_audit_png:
        audit_p = Path(args.out_audit_png).expanduser().resolve()
        audit_metrics = render_reprojection_audit_png(
            images_rgb=loaded_imgs,
            gnm_head=gnm_np,
            vertices_seq=verts_seq,
            w2c_seq=w2c_seq,
            k_seq=k_seq,
            obs_landmarks_seq=obs_lms,
            proj_landmarks_seq=proj_lms,
            title_label=f"GNM {scen.value} ({args.mode.upper()}, {lm_preset})",
            out_png=audit_p,
        )

    temp_cap_dir: Path | None = None
    if args.out_capture_npz:
        cap_path = Path(args.out_capture_npz).expanduser().resolve()
    else:
        temp_cap_dir = Path(tempfile.mkdtemp(prefix="gnm_img_cap_"))
        cap_path = temp_cap_dir / "image_capture.npz"

    try:
        # For single or same-person multi-image, use primary view [0] pose/expression for static character build
        cap_bundle = _save_capture_bundle(
            capture_path=cap_path,
            identity_head=id_head,
            expression_pca=expr_pca[:1],
            rotations_head_world=rots_w[:1],
            translation_head=trans_w[:1],
            world_to_camera=w2c_seq[:1],
            intrinsic_matrix=k_seq[:1],
            image_size_wh=(width, height),
            fps=25.0,
            apply_postprocessing=False,
            extra_meta={
                "scenario": scen.value,
                "mode": args.mode,
                "landmark_preset": lm_preset,
                "num_input_images": len(loaded_imgs),
                "inference_sec": elapsed_s,
                **audit_metrics,
            },
        )
        bl_rep = _handoff_to_blender(
            capture_path=cap_path,
            fusion=cap_bundle["fusion"],
            target=args.target,
            body_spec_path=args.body_spec,
            target_height_m=args.target_height_m,
            pose_preset=args.pose_preset,
            material_style=args.material_style,
            anim_driver=args.anim_driver,
            neck_retarget_mode=args.neck_retarget_mode,
            match_camera=args.match_camera,
            w2c_first=w2c_seq[0],
            k_first=k_seq[0],
            image_size_wh=(width, height),
            out_blend=args.out_blend,
            out_glb=args.out_glb,
            render_preview=args.render_preview,
            render_mp4=None,
            render_view=None,
            fps=None,
            source_audio_media=None,
            strict=args.strict,
        )
    finally:
        if temp_cap_dir is not None:
            shutil.rmtree(temp_cap_dir, ignore_errors=True)

    return {
        "status": "PASS",
        "scenario": scen.value,
        "mode": args.mode,
        "landmark_preset": lm_preset,
        "num_images": len(loaded_imgs),
        "inference_sec": elapsed_s,
        "reprojection_metrics": audit_metrics,
        "audit_png": str(Path(args.out_audit_png).expanduser().resolve()) if args.out_audit_png else None,
        "capture_npz": str(cap_path) if args.out_capture_npz else None,
        "head_to_body_fusion": {
            "pca_only_mean_err_mm": cap_bundle["fusion"]["pca_only_mean_err_mm"],
            "pca_only_max_err_mm": cap_bundle["fusion"]["pca_only_max_err_mm"],
            "fused_face_max_err_mm": cap_bundle["fusion"]["fused_face_max_err_mm"],
            "neck_seam_step_mm": cap_bundle["fusion"]["neck_seam_step_mm"],
        },
        "blender": bl_rep,
    }


def cmd_predict_video(args: argparse.Namespace) -> dict[str, Any]:
    import cv2
    from gnm.prediction import gnm_loader
    from gnm.prediction.fitter import (
        collection as collection_module,
        first_order_fitter,
        forward,
        parameters as parameters_module,
        sample_data_loader,
    )
    from gnm.prediction.fitter.losses import face_losses
    from gnm.prediction.fitter.processors import (
        box as box_processor,
        gmr as gmr_processor,
        intrinsics,
        landmark_weights,
        landmarks as landmarks_processor,
        pipeline as pipeline_module,
        pnp_initializer,
    )
    from gnm.prediction.fitter.scenarios import collection_builder, presets, scenario as scenario_mod
    from gnm.prediction.models import catalog
    from gnm.prediction.predictors import gmr, landmarks
    from gnm.prediction.predictors.core import camera as core_camera
    from gnm.prediction.predictors.detectors import sliding_window_detector
    from gnm.prediction.predictors.trackers import landmark_tracker
    from gnm.shape import gnm_jax, gnm_numpy

    sample = sample_data_loader.load_sample(args.input, max_frames=args.max_frames)
    if sample.scenario != scenario_mod.Scenario.SINGLE_PERSON_VIDEO:
        raise ValueError(f"Expected video input, got {sample.scenario.value}")
    video_file = Path(str(sample.media_paths[0]))
    frames = np.asarray(sample.images, dtype=np.uint8)
    num_frames, height, width = frames.shape[:3]

    fps = args.fps
    if fps is None:
        cap_cv = cv2.VideoCapture(str(video_file))
        det_fps = float(cap_cv.get(cv2.CAP_PROP_FPS) or 0.0)
        cap_cv.release()
        fps = det_fps if (math.isfinite(det_fps) and det_fps > 1.0) else 25.0

    # Two-stage video architecture:
    # - Fast EDGE_XXS (~33MB) always drives multi-scale SlidingWindowDetector & LandmarkTracker ROI box tracking (~30x faster)
    # - High-capacity lm_preset (e.g. vit_large) is loaded only in mode == 'fit' for single-ROI DenseLandmarksProcessor
    tracker_lm_model = landmarks.LandmarkModel.from_remote(
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
        preset=catalog.LandmarkModelPreset.EDGE_XXS,
    )
    if args.mode == "fit":
        lm_preset = _resolve_landmark_preset(args.landmark_preset)
        landmark_model = (
            tracker_lm_model
            if lm_preset == "edge_xxs"
            else landmarks.LandmarkModel.from_remote(
                version=gnm_numpy.GNMMajorVersion.V4,
                variant=gnm_numpy.GNMVariant.HEAD,
                preset=catalog.LandmarkModelPreset(lm_preset),
            )
        )
    else:
        lm_preset = "edge_xxs"
        landmark_model = tracker_lm_model

    gmr_model = gmr.GMRModel.from_remote(
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
        preset=catalog.GMRModelPreset.VIT_LARGE,
        signature="inference_with_camera_to_image",
    )
    gnm_np = gnm_loader.load_gnm_from_remote(
        gnm_numpy.GNM,
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant.HEAD,
    )
    detector = sliding_window_detector.SlidingWindowDetector(model=tracker_lm_model)
    tracker = landmark_tracker.LandmarkTracker(model=tracker_lm_model, detector=detector, verbose=False)

    t0 = time.perf_counter()
    obs_lms: np.ndarray | None = None
    proj_lms: np.ndarray | None = None

    if args.mode == "gmr":
        tubes = tracker.track_in_video(frames)
        if not tubes:
            raise ValueError("No face tracked in video")
        tracked = [(fi, bx) for fi, bx in enumerate(tubes[0].boxes) if bx is not None]
        if not tracked:
            raise ValueError("No valid face boxes tracked in primary tube")
        tr_idx = [fi for fi, _ in tracked]
        tr_frames = [frames[fi] for fi in tr_idx]
        rois = [gmr_model.roi_from_box(bx) for _, bx in tracked]
        intr = core_camera.PinholeIntrinsics.from_image_sizes([(width, height)] * len(tr_frames))
        pred = gmr_model.predict_from_rois(tr_frames, rois, camera_to_image=intr.crop(rois))

        id_head = regularize_gmr_head_identity(pred.identity.mean(axis=0).astype(np.float32))
        expr_pca = np.zeros((num_frames, gnm_np.expression_dim), dtype=np.float32)
        rots_w = np.zeros((num_frames, 4, 3), dtype=np.float32)
        trans_w = np.zeros((num_frames, 3), dtype=np.float32)

        # Fill tracked frames and hold nearest valid neighbor for any untracked edge frames
        for pi, fi in enumerate(tr_idx):
            expr_pca[fi] = pred.expression[pi]
            rots_w[fi] = pred.rotations[pi]
            trans_w[fi] = pred.translation[pi]
        tr_set = set(tr_idx)
        for fi in range(num_frames):
            if fi not in tr_set:
                nearest = min(tr_idx, key=lambda x: abs(x - fi))
                expr_pca[fi] = expr_pca[nearest]
                rots_w[fi] = rots_w[nearest]
                trans_w[fi] = trans_w[nearest]

        w2c_seq = np.broadcast_to(np.eye(4, dtype=np.float32)[None, :, :], (num_frames, 4, 4)).copy()
        k_one = core_camera.PinholeIntrinsics.from_image_sizes([(width, height)]).camera_to_image[0]
        k_seq = np.broadcast_to(k_one[None, :, :], (num_frames, 3, 3)).copy()
        verts_seq = gnm_np(
            identity=np.broadcast_to(id_head[None, :], (num_frames, id_head.shape[0])),
            expression=expr_pca,
            rotations=rots_w,
            translation=trans_w,
        )
    else:
        gnm_jnp = gnm_jax.GNM.from_gnm(gnm_np)
        builder = collection_builder.CollectionBuilder.from_scenario(
            scenario_mod.Scenario.SINGLE_PERSON_VIDEO,
            gnm_np=gnm_np,
            image_processor=sample.image_processor,
        )
        stages = _scale_stage_steps(presets.video_preset(), args.fit_steps or 300)
        fitter = first_order_fitter.FirstOrderFitter(
            stages=stages,
            forward_fn=lambda p, c: forward.landmark_fitting_forward(gnm_jnp=gnm_jnp, parameters=p, collection=c),
            losses=face_losses.build_face_loss(gnm_np=gnm_np),
            verbose=False,
        )
        pipe = pipeline_module.ProcessorPipeline(
            processors=(
                builder.processors[0],
                box_processor.DetectorTrackerBoxProcessor(tracker=tracker),
                landmarks_processor.DenseLandmarksProcessor(model=landmark_model, refinement_steps=1),
                *builder.processors[1:],
                landmark_weights.OutOfFrameWeightsProcessor(),
                intrinsics.IntrinsicsFromImageSizeProcessor(),
                gmr_processor.GMRProcessor(model=gmr_model, gnm_np=gnm_np),
                pnp_initializer.GNMPnPInitializer(gnm_np=gnm_np),
                fitter,
            )
        )
        obs, fitted = pipe.process(collection_module.Collection(), parameters_module.FittingParameters())
        fwd_out = forward.landmark_fitting_forward(gnm_jnp=gnm_jnp, parameters=fitted, collection=obs)

        b_gnm = fitted.gnm.broadcast_to(obs.batch_shape)
        id_head = np.asarray(b_gnm.identity.value, dtype=np.float32).reshape(num_frames, -1)[0]
        expr_pca = np.asarray(b_gnm.expression.value, dtype=np.float32).reshape(num_frames, -1)
        rots_w = np.asarray(b_gnm.rotations.value, dtype=np.float32).reshape(num_frames, 4, 3)
        trans_w = np.asarray(b_gnm.translation.value, dtype=np.float32).reshape(num_frames, 3)

        eff_cam = fitted.camera.broadcast_to(obs.batch_shape)
        w2c_raw, k_raw = eff_cam.get_opencv_matrices()
        w2c_seq = np.asarray(w2c_raw, dtype=np.float32).reshape(num_frames, 4, 4)
        k_seq = np.asarray(k_raw, dtype=np.float32).reshape(num_frames, 3, 3)
        verts_seq = np.asarray(fwd_out.vertices, dtype=np.float32).reshape(num_frames, gnm_np.num_vertices, 3)
        obs_lms = np.asarray(obs.points, dtype=np.float32).reshape(num_frames, -1, 2)
        proj_lms = np.asarray(fwd_out.landmarks_2d, dtype=np.float32).reshape(num_frames, -1, 2)

    elapsed_s = round(time.perf_counter() - t0, 3)

    audit_metrics: dict[str, float | None] = {"mean_reproj_px": None, "median_reproj_px": None}
    if args.out_audit_png:
        audit_p = Path(args.out_audit_png).expanduser().resolve()
        sample_idx = sorted({0, num_frames // 3, (2 * num_frames) // 3, num_frames - 1})
        audit_metrics = render_reprojection_audit_png(
            images_rgb=[frames[i] for i in sample_idx],
            gnm_head=gnm_np,
            vertices_seq=verts_seq[sample_idx],
            w2c_seq=w2c_seq[sample_idx],
            k_seq=k_seq[sample_idx],
            obs_landmarks_seq=obs_lms[sample_idx] if obs_lms is not None else None,
            proj_landmarks_seq=proj_lms[sample_idx] if proj_lms is not None else None,
            title_label=f"GNM Video ({args.mode.upper()}, {num_frames}f)",
            out_png=audit_p,
        )

    temp_cap_dir: Path | None = None
    if args.out_capture_npz:
        cap_path = Path(args.out_capture_npz).expanduser().resolve()
    else:
        temp_cap_dir = Path(tempfile.mkdtemp(prefix="gnm_vid_cap_"))
        cap_path = temp_cap_dir / "video_capture.npz"

    try:
        cap_bundle = _save_capture_bundle(
            capture_path=cap_path,
            identity_head=id_head,
            expression_pca=expr_pca,
            rotations_head_world=rots_w,
            translation_head=trans_w,
            world_to_camera=w2c_seq,
            intrinsic_matrix=k_seq,
            image_size_wh=(width, height),
            fps=float(fps),
            apply_postprocessing=args.postprocess_openxr,
            extra_meta={
                "source_video": str(video_file),
                "mode": args.mode,
                "landmark_preset": lm_preset,
                "inference_sec": elapsed_s,
                **audit_metrics,
            },
        )
        bl_rep = _handoff_to_blender(
            capture_path=cap_path,
            fusion=cap_bundle["fusion"],
            target=args.target,
            body_spec_path=args.body_spec,
            target_height_m=args.target_height_m,
            pose_preset=args.pose_preset,
            material_style=args.material_style,
            anim_driver=args.anim_driver,
            neck_retarget_mode=args.neck_retarget_mode,
            match_camera=args.match_camera,
            w2c_first=w2c_seq[0],
            k_first=k_seq[0],
            image_size_wh=(width, height),
            out_blend=args.out_blend,
            out_glb=args.out_glb,
            render_preview=args.render_preview,
            render_mp4=args.render_mp4,
            render_view=args.render_view,
            fps=float(fps),
            source_audio_media=str(video_file),
            strict=args.strict,
        )
    finally:
        if temp_cap_dir is not None:
            shutil.rmtree(temp_cap_dir, ignore_errors=True)

    return {
        "status": "PASS",
        "source_video": str(video_file),
        "num_frames": num_frames,
        "fps": float(fps),
        "mode": args.mode,
        "landmark_preset": lm_preset,
        "inference_sec": elapsed_s,
        "reprojection_metrics": audit_metrics,
        "capture_npz": str(cap_path) if args.out_capture_npz else None,
        "audit_png": str(Path(args.out_audit_png).expanduser().resolve()) if args.out_audit_png else None,
        "head_to_body_fusion": {
            "pca_only_mean_err_mm": cap_bundle["fusion"]["pca_only_mean_err_mm"],
            "pca_only_max_err_mm": cap_bundle["fusion"]["pca_only_max_err_mm"],
            "fused_face_max_err_mm": cap_bundle["fusion"]["fused_face_max_err_mm"],
            "neck_seam_step_mm": cap_bundle["fusion"]["neck_seam_step_mm"],
        },
        "blender": bl_rep,
    }


def cmd_apply_capture(args: argparse.Namespace) -> dict[str, Any]:
    cap_path = Path(args.capture).expanduser().resolve()
    if not cap_path.is_file():
        raise FileNotFoundError(f"Capture NPZ not found: {cap_path}")
    with np.load(cap_path, allow_pickle=False) as cap:
        id_head = cap["identity_head"].astype(np.float32)
        fps = float(np.asarray(cap["fps"]).item()) if "fps" in cap else 25.0
        w2c0 = cap["world_to_camera"][0] if "world_to_camera" in cap else None
        k0 = cap["intrinsic_matrix"][0] if "intrinsic_matrix" in cap else None
        im_wh = tuple(int(x) for x in cap["image_size"].tolist()) if "image_size" in cap else None
        n_frames = int(cap["expression_pca"].shape[0])

    fusion = project_head_identity_to_body(id_head)
    bl_rep = _handoff_to_blender(
        capture_path=cap_path,
        fusion=fusion,
        target=args.target,
        body_spec_path=args.body_spec,
        target_height_m=args.target_height_m,
        pose_preset=args.pose_preset,
        material_style=args.material_style,
        anim_driver=args.anim_driver,
        neck_retarget_mode=args.neck_retarget_mode,
        match_camera=args.match_camera,
        w2c_first=w2c0,
        k_first=k0,
        image_size_wh=(im_wh[0], im_wh[1]) if im_wh and len(im_wh) == 2 else None,
        out_blend=args.out_blend,
        out_glb=args.out_glb,
        render_preview=args.render_preview,
        render_mp4=args.render_mp4,
        render_view=args.render_view,
        fps=args.fps or fps,
        source_audio_media=args.source_audio,
        strict=args.strict,
    )
    return {
        "status": "PASS",
        "capture_npz": str(cap_path),
        "num_frames": n_frames,
        "target": args.target,
        "anim_driver": args.anim_driver,
        "blender": bl_rep,
    }


def _parse_weights_spec(raw: str) -> dict[str, float]:
    s = raw.strip()
    if s.startswith("{") and ":" in s:
        try:
            return {str(k): float(v) for k, v in json.loads(s).items()}
        except json.JSONDecodeError:
            # Handle PowerShell 5.1 quote-stripped "{happy: 0.65, surprise: 0.35}"
            inner = s.strip("{}").strip()
            out: dict[str, float] = {}
            for part in inner.split(","):
                if ":" in part:
                    k, v = part.split(":", 1)
                    out[k.strip().strip("'\"")] = float(v.strip())
            if out:
                return out
            raise
    out_kv: dict[str, float] = {}
    for item in s.split(","):
        item = item.strip()
        if not item:
            continue
        sep = "=" if "=" in item else ":"
        if sep in item:
            k, v = item.split(sep, 1)
            out_kv[k.strip().strip("'\"")] = float(v.strip())
        else:
            out_kv[item.strip("'\"")] = 1.0
    if not out_kv:
        raise ValueError(f"Could not parse weights specification: {raw!r}")
    return out_kv


def cmd_sample_semantic(args: argparse.Namespace) -> dict[str, Any]:
    from gnm.shape import semantic_sampler

    rng = np.random.default_rng(int(args.seed))
    ex_sampler = semantic_sampler.ExpressionSampler()
    id_sampler = semantic_sampler.IdentitySampler()

    expr_vec = np.zeros((383,), dtype=np.float32)
    if args.expressions:
        raw_map = _parse_weights_spec(args.expressions)
        enum_weights = {}
        for k, w in raw_map.items():
            key_up = k.strip().upper()
            if not hasattr(semantic_sampler.Expression, key_up):
                valid = [e.name.lower() for e in semantic_sampler.Expression]
                raise ValueError(f"Unknown semantic expression '{k}'. Valid: {valid}")
            enum_weights[semantic_sampler.Expression[key_up]] = float(w)
        expr_vec = ex_sampler.blend_expressions(enum_weights, rng=rng).astype(np.float32)

    id_head = np.zeros((253,), dtype=np.float32)
    if args.gender or args.ethnicity or args.gender_weights or args.ethnicity_weights:
        g_map = _parse_weights_spec(args.gender_weights) if args.gender_weights else {args.gender or "female": 1.0}
        e_map = _parse_weights_spec(args.ethnicity_weights) if args.ethnicity_weights else {args.ethnicity or "asian": 1.0}
        g_enum = {semantic_sampler.Gender[k.strip().upper()]: float(v) for k, v in g_map.items()}
        e_enum = {semantic_sampler.Ethnicity[k.strip().upper()]: float(v) for k, v in e_map.items()}
        id_head = id_sampler.blend_identities(g_enum, e_enum, num_samples=1, rng=rng)[0].astype(np.float32)

    td = Path(tempfile.mkdtemp(prefix="gnm_sem_"))
    try:
        cap_p = Path(args.out_capture_npz).expanduser().resolve() if args.out_capture_npz else (td / "semantic.npz")
        cap_bundle = _save_capture_bundle(
            capture_path=cap_p,
            identity_head=id_head,
            expression_pca=expr_vec[None, :],
            rotations_head_world=np.array([[[math.pi, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]], dtype=np.float32),
            translation_head=np.zeros((1, 3), dtype=np.float32),
            world_to_camera=np.eye(4, dtype=np.float32)[None, :, :],
            intrinsic_matrix=np.array([[[500.0, 0.0, 256.0], [0.0, 500.0, 256.0], [0.0, 0.0, 1.0]]], dtype=np.float32),
            image_size_wh=(512, 512),
            fps=25.0,
            apply_postprocessing=False,
        )
        bl_rep = _handoff_to_blender(
            capture_path=cap_p,
            fusion=cap_bundle["fusion"],
            target=args.target,
            body_spec_path=args.body_spec,
            target_height_m=args.target_height_m,
            pose_preset=args.pose_preset,
            material_style=args.material_style,
            anim_driver="pca_exact",
            neck_retarget_mode="upright",
            match_camera=False,
            w2c_first=None,
            k_first=None,
            image_size_wh=None,
            out_blend=args.out_blend,
            out_glb=args.out_glb,
            render_preview=args.render_preview,
            render_mp4=None,
            render_view=None,
            fps=None,
            source_audio_media=None,
            strict=args.strict,
        )
    finally:
        shutil.rmtree(td, ignore_errors=True)

    return {
        "status": "PASS",
        "seed": args.seed,
        "target": args.target,
        "expression_norm": round(float(np.linalg.norm(expr_vec)), 4),
        "head_identity_norm": round(float(np.linalg.norm(id_head)), 4),
        "head_to_body_fusion": {
            "fused_face_max_err_mm": cap_bundle["fusion"]["fused_face_max_err_mm"],
            "neck_seam_step_mm": cap_bundle["fusion"]["neck_seam_step_mm"],
        },
        "blender": bl_rep,
    }


def cmd_selftest(args: argparse.Namespace) -> dict[str, Any]:
    sys.path.insert(0, str(SCRIPT_DIR))
    import gnm_blender_bridge as br

    # 1) Verify exact 17,821-vertex Head->Body bijection & broadband C2 anti-donut fusion (including ||id||~70 stress test)
    h_to_b, neck_fade = get_head_to_body_bijection()
    if len(h_to_b) != 17821 or len(np.unique(h_to_b)) != 17821:
        raise RuntimeError("Bijection failed uniqueness test")

    rng = np.random.default_rng(20261229)
    rand_head_id = rng.normal(0.0, 0.75, size=(253,)).astype(np.float32)
    fusion = project_head_identity_to_body(rand_head_id)
    if (
        fusion["fused_face_max_err_mm"] > 1e-3
        or fusion["neck_seam_step_mm"] > 1e-5
        or fusion["clavicle_bib_max_mm"] > 1.5
        or fusion["neck_max_ring_step_mm"] > 3.0
    ):
        raise RuntimeError(f"Head->Body fusion accuracy check failed: {fusion}")

    # Extreme unregularized large-norm tail-explosion stress test (matching raw GMR tail modes ||id|| ~ 70)
    extreme_id = np.concatenate([
        rng.normal(0.0, 0.8, size=(10,)),
        rng.normal(0.0, 3.8, size=(160,)),
        rng.normal(0.0, 1.5, size=(3,)),
        rng.normal(0.0, 5.6, size=(80,)),
    ]).astype(np.float32)
    fusion_stress = project_head_identity_to_body(extreme_id)
    if (
        fusion_stress["clavicle_bib_max_mm"] > 3.0
        or fusion_stress["neck_max_ring_step_mm"] > 4.0
        or fusion_stress["neck_seam_step_mm"] > 1e-5
    ):
        raise RuntimeError(f"Large-norm clavicle/neck anti-donut stress test failed: {fusion_stress}")

    reg_extreme = regularize_gmr_head_identity(extreme_id)
    fusion_reg_stress = project_head_identity_to_body(reg_extreme)
    if (
        float(np.linalg.norm(reg_extreme[173:])) > 1.5
        or fusion_reg_stress["clavicle_bib_max_mm"] > 1.5
        or fusion_reg_stress["neck_max_ring_step_mm"] > 3.0
    ):
        raise RuntimeError(f"GMR identity regularization check failed: {fusion_reg_stress}")

    # 2) Verify upright R_X(pi) --match-camera OpenCV reprojection invariance (< 0.01 px) & upright Blender orientation
    mh = br.GNMModelNumPy(br.ensure_model_npz("head"))
    d_rx180 = np.diag([1.0, -1.0, -1.0])
    r_cam_test = np.array([[-3.12, 0.07, -0.15], [0.12, 0.0, 0.0], [0.02, -0.04, 0.0], [0.02, -0.04, 0.0]], dtype=np.float32)
    t_cam_test = np.array([0.015, 0.01, 0.40], dtype=np.float32)
    w2c_test = np.eye(4, dtype=np.float64)
    k_test = np.array([[480.0, 0.0, 192.0], [0.0, 480.0, 240.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    v_raw_cam, _ = mh.evaluate_world(
        identity=reg_extreme,
        expression=np.zeros((383,), dtype=np.float32),
        rotations=r_cam_test,
        translation=t_cam_test,
    )
    px_raw = _project_opencv(v_raw_cam, w2c_test, k_test)
    j0_b = mh.bind_joints(reg_extreme)[0].astype(np.float64)
    r_up_test = r_cam_test.copy()
    r_up_test[0] = br.rotation_matrix_to_axis_angles((d_rx180 @ br.axis_angle_to_rotation_matrix(r_cam_test[0]))[None])[0].astype(np.float32)
    t_up_test = (d_rx180 @ (j0_b + t_cam_test.astype(np.float64)) - j0_b).astype(np.float32)
    w2c_up_test = w2c_test.copy()
    w2c_up_test[:3, :3] = w2c_test[:3, :3] @ d_rx180
    v_up_cam, _ = mh.evaluate_world(
        identity=reg_extreme,
        expression=np.zeros((383,), dtype=np.float32),
        rotations=r_up_test,
        translation=t_up_test,
    )
    px_up = _project_opencv(v_up_cam, w2c_up_test, k_test)
    reproj_diff_px = float(np.max(np.linalg.norm(px_up - px_raw, axis=-1)))
    v_up_bl = (br.C_GNM_TO_BL @ v_up_cam.astype(np.float64).T).T
    top_i = int(np.argmax(mh.template_vertex_positions[:, 1]))
    bot_i = int(np.argmin(mh.template_vertex_positions[:, 1]))
    nose_i = int(np.argmax(mh.template_vertex_positions[:, 2]))
    r_cam_bl = br.C_GNM_TO_BL @ w2c_up_test[:3, :3].T @ d_rx180
    if (
        reproj_diff_px >= 0.01
        or v_up_bl[top_i, 2] <= v_up_bl[bot_i, 2]
        or v_up_bl[nose_i, 1] >= float(v_up_bl[:, 1].mean())
        or r_cam_bl[2, 1] <= 0.9
    ):
        raise RuntimeError(
            f"Upright matched camera check failed: reproj_diff_px={reproj_diff_px}, cam_up_z={r_cam_bl[2, 1]}"
        )

    # 3) Verify LiteRT ExpressionMapper + EyeLookConverter + Postprocessors
    rand_pca = rng.normal(0.0, 0.4, size=(5, 383)).astype(np.float32)
    rand_rots = rng.normal(0.0, 0.1, size=(5, 4, 3)).astype(np.float32)
    oxr_raw, oxr_post, oxr_names = convert_pca_sequence_to_openxr(rand_pca, rand_rots, apply_postprocessing=True)
    if oxr_post.shape != (5, 68) or len(oxr_names) != 68:
        raise RuntimeError(f"OpenXR sequence mapper shape mismatch: {oxr_post.shape}")

    # 4) Verify GMR image prediction -> Full-Body Blender 5.3 .blend build (<1e-4m LBS parity)
    td = Path(tempfile.mkdtemp(prefix="gnm_pred_selftest_"))
    try:
        test_blend = td / "pred_body_selftest.blend"
        test_audit = td / "pred_audit.png"
        test_cap = td / "pred_cap.npz"
        sub_ns = argparse.Namespace(
            input="single_image/image_01.jpg",
            inputs=None,
            scenario="single",
            mode="gmr",
            landmark_preset="edge_xxs",
            fit_steps=50,
            target="body",
            body_spec=None,
            target_height_m=1.74,
            pose_preset="contrapposto",
            material_style="studio_skin",
            anim_driver="pca_exact",
            neck_retarget_mode="upright",
            match_camera=False,
            out_audit_png=str(test_audit),
            out_capture_npz=str(test_cap),
            out_blend=str(test_blend),
            out_glb=None,
            render_preview=None,
            strict=True,
        )
        rep = cmd_predict_image(sub_ns)
        if not test_blend.is_file() or not test_audit.is_file() or not test_cap.is_file():
            raise RuntimeError("Selftest expected artifacts missing")
        bl_err = float(rep["blender"]["max_vertex_error_m"])
        if bl_err >= 1e-4:
            raise RuntimeError(f"Blender LBS parity exceeded 1e-4 m: {bl_err}")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    residue = int(td.exists()) + len(list(get_gnm_cache_root().rglob("*.tmp.*")))
    if args.strict and residue != 0:
        raise RuntimeError(f"Leftover temporary files detected: {residue}")

    return {
        "status": "PASS",
        "bijection_vertices": 17821,
        "fused_face_max_err_mm": fusion["fused_face_max_err_mm"],
        "neck_seam_step_mm": fusion["neck_seam_step_mm"],
        "stress_clavicle_bib_max_mm": fusion_stress["clavicle_bib_max_mm"],
        "stress_neck_ring_step_mm": fusion_stress["neck_max_ring_step_mm"],
        "cam_match_reproj_diff_px": round(reproj_diff_px, 6),
        "blender_max_vertex_error_m": bl_err,
        "openxr_channels": len(oxr_names),
        "residue_files": residue,
    }


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Google GNM Prediction & Full-Body Blender 5.3 Pipeline")
    p.add_argument("--_inside-pred-venv", action="store_true", help=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="subcmd", required=True)

    p_set = sub.add_parser("setup-prediction", help="Setup isolated Python 3.12 prediction venv and model weights")
    p_set.add_argument("--preset", choices=("fast", "high", "all"), default="fast")
    p_set.add_argument("--force", action="store_true")
    p_set.add_argument("--json", action="store_true")

    def _add_common_blender_args(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--target", choices=("body", "head"), default="body")
        sp.add_argument("--body-spec", default=None, help="Optional JSON spec for full-body proportions/pose")
        sp.add_argument("--target-height-m", type=float, default=None)
        sp.add_argument("--pose-preset", default=None)
        sp.add_argument("--material-style", choices=("studio_skin", "clay"), default=None)
        sp.add_argument("--anim-driver", choices=("openxr", "pca_exact"), default="openxr")
        sp.add_argument("--neck-retarget-mode", choices=("upright", "camera_raw", "head_only"), default=None)
        sp.add_argument("--match-camera", action="store_true")
        sp.add_argument("--out-blend", default=None)
        sp.add_argument("--out-glb", default=None)
        sp.add_argument("--render-preview", default=None)
        sp.add_argument("--strict", action="store_true")
        sp.add_argument("--json", action="store_true")

    p_img = sub.add_parser("predict-image", help="Reconstruct 3D head/body from single or multi-view images")
    p_img.add_argument("--input", default=None, help="Single image path, directory, or sample name")
    p_img.add_argument("--inputs", nargs="+", default=None, help="Multiple image paths/samples")
    p_img.add_argument("--scenario", choices=("auto", "single", "same_person", "independent"), default="auto")
    p_img.add_argument("--mode", choices=("gmr", "fit"), default="fit")
    p_img.add_argument("--landmark-preset", choices=("edge_xxs", "vit_large"), default=None)
    p_img.add_argument("--fit-steps", type=int, default=300)
    p_img.add_argument("--out-audit-png", default=None)
    p_img.add_argument("--out-capture-npz", default=None)
    _add_common_blender_args(p_img)

    p_vid = sub.add_parser("predict-video", help="3D facial capture from monocular video -> capture.npz & Blender MP4")
    p_vid.add_argument("--input", required=True, help="Video path or bundled sample name")
    p_vid.add_argument("--max-frames", type=int, default=None)
    p_vid.add_argument("--fps", type=float, default=None)
    p_vid.add_argument("--mode", choices=("gmr", "fit"), default="gmr")
    p_vid.add_argument("--landmark-preset", choices=("edge_xxs", "vit_large"), default=None)
    p_vid.add_argument("--fit-steps", type=int, default=250)
    p_vid.add_argument("--postprocess-openxr", dest="postprocess_openxr", action="store_true", default=True)
    p_vid.add_argument("--no-postprocess-openxr", dest="postprocess_openxr", action="store_false")
    p_vid.add_argument("--out-audit-png", default=None)
    p_vid.add_argument("--out-capture-npz", default=None)
    p_vid.add_argument("--render-mp4", default=None)
    p_vid.add_argument("--render-view", choices=("closeup", "front", "three_quarter", "matched_camera"), default="closeup")
    _add_common_blender_args(p_vid)

    p_app = sub.add_parser("apply-capture", help="Retarget saved capture.npz onto any GNM Body/Head without re-inference")
    p_app.add_argument("--capture", required=True, help="Path to saved capture.npz")
    p_app.add_argument("--fps", type=float, default=None)
    p_app.add_argument("--source-audio", default=None)
    p_app.add_argument("--render-mp4", default=None)
    p_app.add_argument("--render-view", choices=("closeup", "front", "three_quarter", "matched_camera"), default="closeup")
    _add_common_blender_args(p_app)

    p_sem = sub.add_parser("sample-semantic", help="Sample 20 semantic emotion classes & identities via official CVAE")
    p_sem.add_argument("--expressions", default=None, help='JSON dict e.g. \'{"happy": 0.7, "surprise": 0.3}\'')
    p_sem.add_argument("--gender", choices=("female", "male"), default=None)
    p_sem.add_argument("--ethnicity", choices=("middle_eastern", "asian", "white", "black"), default=None)
    p_sem.add_argument("--gender-weights", default=None)
    p_sem.add_argument("--ethnicity-weights", default=None)
    p_sem.add_argument("--seed", type=int, default=42)
    p_sem.add_argument("--out-capture-npz", default=None)
    _add_common_blender_args(p_sem)

    p_st = sub.add_parser("selftest", help="Strict end-to-end verification of GNM Prediction -> Body Blender bridge")
    p_st.add_argument("--strict", action="store_true")
    p_st.add_argument("--json", action="store_true")
    return p


def _print_result(rep: Mapping[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return
    st = rep.get("status", "PASS")
    if "blender_max_vertex_error_m" in rep:
        print(
            f"STATUS: {st} | bijection={rep['bijection_vertices']} "
            f"| fused_face_err={rep['fused_face_max_err_mm']}mm "
            f"| neck_seam={rep['neck_seam_step_mm']}mm "
            f"| blender_err={rep['blender_max_vertex_error_m']:.3e}m "
            f"| residue={rep['residue_files']}"
        )
    else:
        print(json.dumps(rep, ensure_ascii=False, indent=2))


def main(raw_argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if raw_argv is None else raw_argv)
    args = _build_parser().parse_args(argv)

    if args.subcmd == "setup-prediction":
        rep = cmd_setup_prediction(args)
        _print_result(rep, as_json=args.json)
        return 0

    if not args._inside_pred_venv and not _has_prediction_runtime():
        return _redispatch_to_prediction_venv(argv)

    os.environ.setdefault("GNM_PREDICTION_CACHE_DIR", str(get_gnm_cache_root() / "prediction"))

    if args.subcmd == "predict-image":
        rep = cmd_predict_image(args)
    elif args.subcmd == "predict-video":
        rep = cmd_predict_video(args)
    elif args.subcmd == "apply-capture":
        rep = cmd_apply_capture(args)
    elif args.subcmd == "sample-semantic":
        rep = cmd_sample_semantic(args)
    elif args.subcmd == "selftest":
        rep = cmd_selftest(args)
    else:
        raise ValueError(f"Unknown subcmd: {args.subcmd}")

    _print_result(rep, as_json=getattr(args, "json", False))
    return 0 if rep.get("status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

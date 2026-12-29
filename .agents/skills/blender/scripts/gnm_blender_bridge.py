#!/usr/bin/env python3
"""
Google GNM V4 x Blender 5.3 Native Control Bridge (gnm_blender_bridge.py)
=========================================================================
Zero-pip dual-runtime CLI (runs under host Python and Blender 5.3 Python using
only numpy + Python stdlib + bpy/mathutils inside Blender):
- `fetch`: Atomic Hugging Face CDN cache (~/.cache/gnm/models/v4_0/) + OpenXR->PCA matrix
- `catalog`: Self-describing JSON/table catalog of joints, 88-bone swing-twist rig,
  61 skeletal scales, identity/expression slices, 68 OpenXR expressions, 53 masks, 7 UDIMs
- `build`: Full parametric evaluation (61D skel + target_height_m + 291D identity +
  383D PCA & 68D OpenXR expressions + 64-joint pose/keyframes) -> native Blender 5.3
  all-quad UDIM mesh, 88-deform-bone C++ SWING_TWIST_Y armature (<1e-4m LBS parity),
  Shape Keys, .blend / .glb / .obj export, and 4-view studio preview renders
- `selftest`: Strict end-to-end mathematical & Blender 5.3 depsgraph parity verification
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import difflib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from typing import Any

import numpy as np

try:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]

    IN_BLENDER = True
except ImportError:
    bpy = None  # type: ignore[assignment]
    Matrix = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]
    IN_BLENDER = False

BRIDGE_MARKER = "__GNM_BLENDER_BRIDGE_JSON__:"
VARIANTS = ("body", "head", "openxr_head")
CDN_BASE_URL = "https://huggingface.co/google/gnm-v4/resolve/main/v4_0"
OPENXR_CACHE_FILENAME = "openxr_to_pca_v4.npz"
OPENXR_LAMBDA = 1e-4
NONZERO_THRESHOLD = 1e-4
EPSILON = 1e-8
SMALL_HALF_ANGLE_SQ = 1e-5
MIN_BONE_SCALE = -0.95

# Pure SO(3) rotation (+90 deg about +X, det = +1):
# GNM (+X=Left, +Y=Up, +Z=Forward) -> Blender (+X=Left, -Y=Forward, +Z=Up)
C_GNM_TO_BL = np.array(
    [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]],
    dtype=np.float64,
)

REQUIRED_NPZ_KEYS = (
    "template_vertex_positions",
    "template_joint_positions",
    "vertex_identity_basis",
    "joint_identity_basis",
    "expression_basis",
    "identity_names",
    "joint_names",
    "expression_names",
    "joint_parent_indices",
    "skinning_weights",
    "quads",
    "quad_uvs",
    "vertex_groups",
    "vertex_group_names",
)

UDIM_SPECS: tuple[tuple[int, str, str, tuple[str, ...]], ...] = (
    (1001, "SKIN", "GNM_1001_Skin", ("skin",)),
    (1002, "LEFT_EYE_INTERIOR", "GNM_1002_LeftEyeInterior", ("left_eye", "&eye_interiors")),
    (1003, "LEFT_EYE_EXTERIOR", "GNM_1003_LeftEyeCornea", ("left_eye", "&eye_exteriors")),
    (1004, "RIGHT_EYE_INTERIOR", "GNM_1004_RightEyeInterior", ("right_eye", "&eye_interiors")),
    (1005, "RIGHT_EYE_EXTERIOR", "GNM_1005_RightEyeCornea", ("right_eye", "&eye_exteriors")),
    (1006, "TEETH_AND_GUMS", "GNM_1006_TeethGums", ("upper_teeth_and_gums", "lower_teeth_and_gums")),
    (1007, "TONGUE", "GNM_1007_Tongue", ("tongue",)),
)

FINGER_NAMES = ("thumb", "index", "middle", "ring", "pinky")

LIMB_SCALE_GROUPS: dict[str, tuple[str, ...]] = {
    "legs": ("skel_right_knee", "skel_right_foot", "skel_left_knee", "skel_left_foot"),
    "thighs": ("skel_right_knee", "skel_left_knee"),
    "shins": ("skel_right_foot", "skel_left_foot"),
    "hips_width": ("skel_right_leg", "skel_left_leg"),
    "feet": ("skel_right_toe_base", "skel_left_toe_base"),
    "shoulders": ("skel_right_shoulder", "skel_right_arm", "skel_left_shoulder", "skel_left_arm"),
    "arms": ("skel_right_elbow", "skel_right_hand", "skel_left_elbow", "skel_left_hand"),
    "upper_arms": ("skel_right_elbow", "skel_left_elbow"),
    "forearms": ("skel_right_hand", "skel_left_hand"),
    "hands": tuple(
        f"skel_{side}_hand_{fg}_{seg}"
        for side in ("right", "left")
        for fg in FINGER_NAMES
        for seg in (1, 2, 3, 4)
    ),
    "fingers": tuple(
        f"skel_{side}_hand_{fg}_{seg}"
        for side in ("right", "left")
        for fg in FINGER_NAMES
        for seg in (2, 3, 4)
    ),
    "spine": ("skel_spine_1", "skel_spine_2", "skel_spine_3"),
    "neck": ("skel_neck", "skel_head"),
}

POSE_PRESETS_BODY: dict[str, dict[str, Any]] = {
    "bind": {"pose_euler_deg": {}, "finger_curl_deg": {}},
    "a_pose": {"pose_euler_deg": {}, "finger_curl_deg": {"left": 10.0, "right": 10.0}},
    "t_pose": {
        "pose_euler_deg": {"right_arm": [-45.0, 0.0, 0.0], "left_arm": [-45.0, 0.0, 0.0]},
        "finger_curl_deg": {"left": 6.0, "right": 6.0},
    },
    "contrapposto": {
        "pose_euler_deg": {
            "hips": [3.0, 0.0, -4.0],
            "spine_1": [-2.0, 2.0, 3.0],
            "spine_2": [-2.0, 1.0, 3.0],
            "neck": [1.5, -2.0, -3.0],
            "head": [1.5, -2.0, -4.0],
            "right_arm": [6.0, 8.0, -5.0],
            "right_elbow": [0.0, 16.0, 0.0],
            "left_arm": [5.0, -4.0, 6.0],
            "left_elbow": [0.0, 12.0, 0.0],
            "right_leg": [0.0, -3.0, 0.0],
            "right_knee": [0.0, 5.0, 0.0],
            "left_leg": [-4.0, 8.0, 6.0],
            "left_knee": [0.0, 18.0, 0.0],
            "left_foot": [0.0, -8.0, 0.0],
        },
        "finger_curl_deg": {"left": 18.0, "right": 16.0},
    },
    "greeting": {
        "pose_euler_deg": {
            "hips": [2.0, 0.0, -3.0],
            "spine_1": [-1.5, 1.0, 2.5],
            "spine_2": [-2.0, -1.5, 3.0],
            "neck": [-1.5, -1.5, -2.5],
            "head": [-2.0, -2.0, -4.0],
            "right_shoulder": [-8.0, 4.0, 0.0],
            "right_arm": [-34.0, 22.0, 64.0],
            "right_elbow": [0.0, 86.0, 0.0],
            "right_hand": [4.0, -8.0, 28.0],
            "left_arm": [12.0, 6.0, 4.0],
            "left_elbow": [0.0, 14.0, 0.0],
            "left_hand": [0.0, 4.0, 10.0],
            "right_leg": [-2.0, -2.0, 0.0],
            "right_knee": [0.0, 4.0, 0.0],
            "left_leg": [-3.0, 6.0, 4.0],
            "left_knee": [0.0, 12.0, 0.0],
            "left_foot": [0.0, -5.0, 0.0],
        },
        "finger_curl_deg": {
            "right": {"thumb": 12.0, "index": 5.0, "middle": 7.0, "ring": 10.0, "pinky": 13.0},
            "left": 20.0,
        },
    },
    "walk_stride": {
        "pose_euler_deg": {
            "hips": [0.0, 4.0, -5.0],
            "spine_1": [0.0, 2.0, 4.0],
            "spine_2": [0.0, 2.0, 5.0],
            "head": [0.0, -3.0, -3.0],
            "right_arm": [8.0, -18.0, 0.0],
            "right_elbow": [0.0, 20.0, 0.0],
            "left_arm": [8.0, 24.0, 0.0],
            "left_elbow": [0.0, 32.0, 0.0],
            "right_leg": [0.0, 24.0, 0.0],
            "right_knee": [0.0, 14.0, 0.0],
            "right_foot": [0.0, -10.0, 0.0],
            "left_leg": [0.0, -18.0, 0.0],
            "left_knee": [0.0, 28.0, 0.0],
            "left_foot": [0.0, 12.0, 0.0],
        },
        "finger_curl_deg": {"left": 22.0, "right": 22.0},
    },
}

ALLOWED_SPEC_KEYS = frozenset({
    "variant",
    "object_name",
    "material_style",
    "rotation_frame",
    "collapse_helpers",
    "skeletal_pca_seed",
    "skeletal_pca_sigma",
    "skeletal_pca_z",
    "bone_scales",
    "limb_scales",
    "target_height_m",
    "identity",
    "identity_seed",
    "identity_sigma",
    "body_pca",
    "face_pca",
    "head_pca",
    "teeth_pca",
    "hand_pca",
    "eyes_pca",
    "expression",
    "openxr_expressions",
    "pose_preset",
    "pose_euler_deg",
    "pose_axis_angle_rad",
    "finger_curl_deg",
    "translation",
    "ground_plant",
    "bake_openxr_shapekeys",
    "bake_identity_shapekeys",
    "keyframes",
    "head_residual_npz",
    "capture_npz",
    "capture_frame_index",
    "anim_driver",
    "neck_retarget_mode",
    "matched_camera",
    "semantic_expression",
    "semantic_seed",
    "out_blend",
    "out_glb",
    "out_obj",
    "render_preview",
    "preview_resolution",
    "render_mp4",
    "render_view",
    "render_fps",
    "source_audio_media",
})


def _fail_unknown_name(kind: str, bad: str, valid: Sequence[str]) -> ValueError:
    matches = difflib.get_close_matches(bad, list(valid), n=4, cutoff=0.45)
    hint = f" Did you mean: {', '.join(matches)}?" if matches else ""
    return ValueError(f"Unknown {kind} '{bad}'.{hint}")


def get_cache_v4_dir() -> Path:
    root = os.environ.get("GNM_CACHE_DIR", "").strip()
    base = Path(root).expanduser().resolve() if root else (Path.home() / ".cache" / "gnm")
    return base / "models" / "v4_0"


def find_blender_exe() -> str | None:
    for env_key in ("BLENDER_EXE", "BLENDER_BIN"):
        val = os.environ.get(env_key, "").strip()
        if val and os.path.isfile(val):
            return val
    candidates = (
        r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    )
    for c in candidates:
        if os.path.isfile(c):
            return c
    return shutil.which("blender")


def _validate_npz_file(path: Path) -> None:
    if not path.is_file() or not zipfile.is_zipfile(path):
        raise RuntimeError(f"Invalid or corrupted NPZ archive: {path}")
    with np.load(path, allow_pickle=False) as data:
        keys = set(data.keys())
        missing = [k for k in REQUIRED_NPZ_KEYS if k not in keys]
        if missing:
            raise RuntimeError(f"NPZ {path.name} missing required keys: {missing}")


def ensure_model_npz(variant: str, *, force: bool = False) -> Path:
    if variant not in VARIANTS:
        raise _fail_unknown_name("GNM variant", variant, VARIANTS)
    v4_dir = get_cache_v4_dir()
    v4_dir.mkdir(parents=True, exist_ok=True)
    fname = f"gnm_{variant}.npz"
    dst = v4_dir / fname
    if dst.is_file() and not force:
        _validate_npz_file(dst)
        return dst

    url = f"{CDN_BASE_URL}/{fname}"
    tmp = v4_dir / f"{fname}.tmp.{os.getpid()}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "gnm-blender-bridge/1.0"})
        with urllib.request.urlopen(req, timeout=240) as resp, open(tmp, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
        _validate_npz_file(tmp)
        os.replace(tmp, dst)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise
    return dst


# ============================================================================
# Pure-NumPy Exact Port of Official Google GNM V4 Math
# ============================================================================


def axis_angle_to_rotation_matrix(axis_angle: np.ndarray, epsilon: float = EPSILON) -> np.ndarray:
    aa = np.asarray(axis_angle, dtype=np.float64)
    norm_sq = np.sum(np.square(aa), axis=-1, keepdims=True)
    angle = np.sqrt(np.maximum(norm_sq, epsilon))
    axis = aa / angle
    sin_a = np.sin(angle)[..., None]
    cos_a = np.cos(angle)[..., None]
    eye_m = np.broadcast_to(np.eye(3, dtype=np.float64), (*aa.shape[:-1], 3, 3))
    z = np.zeros_like(axis[..., 0])
    skew = np.stack(
        [
            np.stack([z, -axis[..., 2], axis[..., 1]], axis=-1),
            np.stack([axis[..., 2], z, -axis[..., 0]], axis=-1),
            np.stack([-axis[..., 1], axis[..., 0], z], axis=-1),
        ],
        axis=-2,
    )
    out = eye_m + sin_a * skew + (1.0 - cos_a) * (skew @ skew)
    return out.astype(axis_angle.dtype if axis_angle.dtype in (np.float32, np.float64) else np.float64)


def rotation_matrix_to_axis_angles(rot_mat: np.ndarray, epsilon: float = EPSILON) -> np.ndarray:
    m = np.asarray(rot_mat, dtype=np.float64)
    m00, m11, m22 = m[..., 0, 0], m[..., 1, 1], m[..., 2, 2]
    t1 = m00 + m11 + m22
    s1 = np.sqrt(np.maximum(t1 + 1.0, epsilon)) * 2.0
    w1 = 0.25 * s1
    x1 = (m[..., 2, 1] - m[..., 1, 2]) / s1
    y1 = (m[..., 0, 2] - m[..., 2, 0]) / s1
    z1 = (m[..., 1, 0] - m[..., 0, 1]) / s1

    s2 = np.sqrt(np.maximum(1.0 + m00 - m11 - m22, epsilon)) * 2.0
    w2 = (m[..., 2, 1] - m[..., 1, 2]) / s2
    x2 = 0.25 * s2
    y2 = (m[..., 0, 1] + m[..., 1, 0]) / s2
    z2 = (m[..., 0, 2] + m[..., 2, 0]) / s2

    s3 = np.sqrt(np.maximum(1.0 + m11 - m00 - m22, epsilon)) * 2.0
    w3 = (m[..., 0, 2] - m[..., 2, 0]) / s3
    x3 = (m[..., 0, 1] + m[..., 1, 0]) / s3
    y3 = 0.25 * s3
    z3 = (m[..., 1, 2] + m[..., 2, 1]) / s3

    s4 = np.sqrt(np.maximum(1.0 + m22 - m00 - m11, epsilon)) * 2.0
    w4 = (m[..., 1, 0] - m[..., 0, 1]) / s4
    x4 = (m[..., 0, 2] + m[..., 2, 0]) / s4
    y4 = (m[..., 1, 2] + m[..., 2, 1]) / s4
    z4 = 0.25 * s4

    c1 = t1 > 0.0
    c2 = (m00 > m11) & (m00 > m22)
    c3 = m11 > m22
    w = np.where(c1, w1, np.where(c2, w2, np.where(c3, w3, w4)))[..., None]
    q_xyz = np.stack(
        [
            np.where(c1, x1, np.where(c2, x2, np.where(c3, x3, x4))),
            np.where(c1, y1, np.where(c2, y2, np.where(c3, y3, y4))),
            np.where(c1, z1, np.where(c2, z2, np.where(c3, z3, z4))),
        ],
        axis=-1,
    )
    flip = w < 0.0
    w = np.where(flip, -w, w)
    q_xyz = np.where(flip, -q_xyz, q_xyz)
    d = np.sqrt(np.maximum(np.sum(np.square(q_xyz), axis=-1, keepdims=True), 0.0))
    alpha = np.arctan2(d, w)
    safe_d = np.where(d > 0.0, d, 1.0)
    scale = np.where(d > 0.0, alpha / safe_d, 1.0)
    return 2.0 * scale * q_xyz


def euler_xyz_deg_to_axis_angle(euler_deg: Sequence[float]) -> np.ndarray:
    if len(euler_deg) != 3:
        raise ValueError(f"Expected 3 Euler angles [rx, ry, rz], got {euler_deg}")
    rx, ry, rz = (math.radians(float(v)) for v in euler_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    rx_m = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    ry_m = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    rz_m = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    return rotation_matrix_to_axis_angles(rz_m @ ry_m @ rx_m)


def twist_angles(rotations: np.ndarray, axes: np.ndarray) -> np.ndarray:
    r = np.asarray(rotations, dtype=np.float64)
    a = np.asarray(axes, dtype=np.float64)
    h2 = 0.25 * np.sum(np.square(r), axis=-1)
    is_small = h2 <= SMALL_HALF_ANGLE_SQ
    safe_h2 = np.where(is_small, 1.0, h2)
    h = np.sqrt(safe_h2)
    real = np.where(is_small, 1.0 - h2 * (0.5 - h2 / 24.0), np.cos(h))
    imag_scale = np.where(
        is_small,
        0.5 * (1.0 - h2 * (1.0 / 6.0 - h2 / 120.0)),
        0.5 * np.sin(h) / h,
    )
    along = imag_scale * np.sum(r * a, axis=-1)
    return 2.0 * np.arctan2(along, real)


class GNMModelNumPy:
    """Lightweight pure-NumPy loader & evaluator matching Google GNM V4 (`gnm_xnp.py`)."""

    def __init__(self, npz_path: Path):
        self.npz_path = npz_path
        with np.load(npz_path, allow_pickle=False) as d:
            self.version = str(d["version"].item()) if "version" in d else "4.0"
            self.variant = str(d["variant"].item()) if "variant" in d else npz_path.stem.replace("gnm_", "")
            self.rotation_frame_default = (
                str(d["rotation_frame"].item()) if "rotation_frame" in d else "world_aligned"
            )
            self.template_vertex_positions = d["template_vertex_positions"].astype(np.float32)
            self.template_joint_positions = d["template_joint_positions"].astype(np.float32)
            self.vertex_identity_basis = d["vertex_identity_basis"].astype(np.float32)
            self.joint_identity_basis = d["joint_identity_basis"].astype(np.float32)
            self.expression_basis = d["expression_basis"].astype(np.float32)
            self.identity_names = tuple(str(x) for x in d["identity_names"].tolist())
            self.joint_names = tuple(str(x) for x in d["joint_names"].tolist())
            self.expression_names = tuple(str(x) for x in d["expression_names"].tolist())
            self.joint_parent_indices = tuple(int(x) for x in d["joint_parent_indices"].tolist())
            self.skinning_weights = d["skinning_weights"].astype(np.float32)
            self.quads = d["quads"].astype(np.int32)
            self.triangles = d["triangles"].astype(np.int32) if "triangles" in d else np.zeros((0, 3), dtype=np.int32)
            self.quad_uvs = d["quad_uvs"].astype(np.float32)
            self.vertex_groups = d["vertex_groups"].astype(np.float32)
            self.vertex_group_names = tuple(str(x) for x in d["vertex_group_names"].tolist())
            self.pose_correctives_regressor = (
                d["pose_correctives_regressor"].astype(np.float32)
                if "pose_correctives_regressor" in d
                else None
            )
            self.bone_aligned_orientations = (
                d["bone_aligned_template_joint_orientations"].astype(np.float32)
                if "bone_aligned_template_joint_orientations" in d
                else np.broadcast_to(np.eye(3, dtype=np.float32), (len(self.joint_names), 3, 3)).copy()
            )
            self.skeletal_pca_mapping = (
                d["skeletal_pca_mapping"].astype(np.float32) if "skeletal_pca_mapping" in d else None
            )
            if "deformation_rig/joint_names" in d:
                self.has_deformation_rig = True
                self.def_joint_names = tuple(str(x) for x in d["deformation_rig/joint_names"].tolist())
                self.def_weights = d["deformation_rig/skinning_weights"].astype(np.float32)
                self.def_ctrl_indices = d["deformation_rig/control_joint_indices"].astype(np.int32)
                self.def_twist_drivers = d["deformation_rig/twist_driver_indices"].astype(np.int32)
                self.def_twist_fractions = d["deformation_rig/twist_fractions"].astype(np.float32)
            else:
                self.has_deformation_rig = False
                self.def_joint_names = self.joint_names
                self.def_weights = self.skinning_weights
                self.def_ctrl_indices = np.arange(len(self.joint_names), dtype=np.int32)
                self.def_twist_drivers = np.full(len(self.joint_names), -1, dtype=np.int32)
                self.def_twist_fractions = np.zeros(len(self.joint_names), dtype=np.float32)

        self.vg_lookup = {nm: i for i, nm in enumerate(self.vertex_group_names)}
        self.joint_lookup = {nm: i for i, nm in enumerate(self.joint_names)}
        self.identity_lookup = {nm: i for i, nm in enumerate(self.identity_names)}
        self.expression_lookup = {nm: i for i, nm in enumerate(self.expression_names)}

    @property
    def num_vertices(self) -> int:
        return int(self.template_vertex_positions.shape[0])

    @property
    def num_joints(self) -> int:
        return len(self.joint_names)

    @property
    def identity_dim(self) -> int:
        return int(self.vertex_identity_basis.shape[0])

    @property
    def expression_dim(self) -> int:
        return int(self.expression_basis.shape[0])

    @property
    def skel_dim(self) -> int:
        if self.skeletal_pca_mapping is not None:
            return int(self.skeletal_pca_mapping.shape[0])
        return sum(1 for nm in self.identity_names if nm.startswith("skel_"))

    def identity_slices(self) -> dict[str, tuple[int, int]]:
        slices: dict[str, list[int]] = {}
        for idx, nm in enumerate(self.identity_names):
            if nm.startswith("skel_"):
                key = "skel"
            elif "_" in nm and nm.rsplit("_", 1)[1].isdigit():
                key = nm.rsplit("_", 1)[0]
            else:
                key = nm
            if key not in slices:
                slices[key] = [idx, idx + 1]
            else:
                slices[key][1] = idx + 1
        return {k: (v[0], v[1]) for k, v in slices.items()}

    def expression_slices(self) -> dict[str, tuple[int, int]]:
        slices: dict[str, list[int]] = {}
        for idx, nm in enumerate(self.expression_names):
            key = nm.rsplit("_", 1)[0] if ("_" in nm and nm.rsplit("_", 1)[1].isdigit()) else nm
            if key not in slices:
                slices[key] = [idx, idx + 1]
            else:
                slices[key][1] = idx + 1
        return {k: (v[0], v[1]) for k, v in slices.items()}

    def vertex_group_mask(self, *names: str, threshold: float = NONZERO_THRESHOLD) -> np.ndarray:
        res = np.zeros(self.num_vertices, dtype=bool)
        for raw in names:
            op, inv, nm = "|", False, raw
            if nm[0] in "|&-":
                op, nm = nm[0], nm[1:]
            if nm[0] == "~":
                inv, nm = True, nm[1:]
            if nm not in self.vg_lookup:
                raise _fail_unknown_name("vertex group", nm, self.vertex_group_names)
            m = self.vertex_groups[self.vg_lookup[nm]] > threshold
            if inv:
                m = ~m
            if op == "|":
                res |= m
            elif op == "&":
                res &= m
            elif op == "-":
                res &= ~m
        return res

    def quad_udim_tiles_and_uvs(self) -> tuple[np.ndarray, np.ndarray]:
        tiles = np.zeros(self.quads.shape[0], dtype=np.int32)
        defined = set(self.vertex_group_names)
        for tile_num, _enum_nm, _mat_nm, exprs in UDIM_SPECS:
            if not all(g.lstrip("|&-~") in defined for g in exprs):
                continue
            mask = self.vertex_group_mask(*exprs)
            idx = np.where(np.all(mask[self.quads], axis=-1))[0]
            if np.any(tiles[idx] != 0):
                raise ValueError(f"UDIM overlap detected on tile {tile_num}")
            tiles[idx] = tile_num
        if np.any(tiles == 0):
            raise ValueError(f"{int(np.count_nonzero(tiles == 0))} quads unassigned to any UDIM tile")
        t_idx = tiles - 1001
        offsets = np.stack([t_idx % 10, t_idx // 10], axis=-1).astype(np.float32)
        uvs_udim = self.quad_uvs + offsets[:, None, :]
        return tiles, uvs_udim

    def bind_vertices(
        self,
        identity: np.ndarray,
        expression: np.ndarray | None = None,
        residual_vertices: np.ndarray | None = None,
    ) -> np.ndarray:
        v = self.template_vertex_positions.astype(np.float64) + np.einsum(
            "i,ivk->vk", identity.astype(np.float64), self.vertex_identity_basis, optimize=True
        )
        if residual_vertices is not None:
            v = v + residual_vertices.astype(np.float64)
        if expression is not None and np.any(expression != 0.0):
            v = v + np.einsum(
                "e,evk->vk", expression.astype(np.float64), self.expression_basis, optimize=True
            )
        return v.astype(np.float32)

    def bind_joints(self, identity: np.ndarray) -> np.ndarray:
        j = self.template_joint_positions.astype(np.float64) + np.einsum(
            "i,ijk->jk", identity.astype(np.float64), self.joint_identity_basis, optimize=True
        )
        return j.astype(np.float32)

    def compute_pose_correctives(self, rotations_world: np.ndarray) -> np.ndarray:
        if self.pose_correctives_regressor is None:
            return np.zeros((self.num_vertices, 3), dtype=np.float32)
        r_mats = axis_angle_to_rotation_matrix(rotations_world.astype(np.float64))
        feats = (r_mats - np.eye(3, dtype=np.float64)).reshape((self.num_joints * 9,))
        deltas = feats @ self.pose_correctives_regressor.astype(np.float64)
        return deltas.reshape((self.num_vertices, 3)).astype(np.float32)

    def evaluate_world(
        self,
        *,
        identity: np.ndarray,
        expression: np.ndarray,
        rotations: np.ndarray,
        translation: np.ndarray,
        rotation_frame: str | None = None,
        collapse_helpers: bool = False,
        residual_vertices: np.ndarray | None = None,
    ) -> tuple[np.ndarray, np.ndarray]:
        rf = rotation_frame or self.rotation_frame_default
        if rf not in ("bone_aligned", "world_aligned"):
            raise ValueError(f"rotation_frame must be 'bone_aligned' or 'world_aligned', got '{rf}'")
        rot_world = (
            np.einsum("jmn,jn->jm", self.bone_aligned_orientations.astype(np.float64), rotations.astype(np.float64))
            if rf == "bone_aligned"
            else rotations.astype(np.float64)
        )
        v_bind = self.bind_vertices(identity, expression, residual_vertices=residual_vertices)
        j_bind = self.bind_joints(identity)
        if self.pose_correctives_regressor is not None:
            v_bind = v_bind + self.compute_pose_correctives(rot_world)

        r_local = axis_angle_to_rotation_matrix(rot_world)
        t_ctrl: list[np.ndarray] = []
        for j in range(self.num_joints):
            t_m = np.eye(4, dtype=np.float64)
            t_m[:3, :3] = r_local[j]
            if j == 0:
                t_m[:3, 3] = j_bind[0].astype(np.float64) + translation.astype(np.float64)
            else:
                p = self.joint_parent_indices[j]
                t_m[:3, 3] = (j_bind[j] - j_bind[p]).astype(np.float64)
                t_m = t_ctrl[p] @ t_m
            t_ctrl.append(t_m)
        ctrl_world = np.stack(t_ctrl, axis=0)

        if collapse_helpers or not self.has_deformation_rig:
            weights = self.skinning_weights.astype(np.float64)
            def_transforms = ctrl_world
            def_joints = j_bind.astype(np.float64)
        else:
            weights = self.def_weights.astype(np.float64)
            has_drv = self.def_twist_drivers != -1
            def_transforms = ctrl_world[self.def_ctrl_indices].copy()
            if np.any(has_drv):
                followed = self.def_ctrl_indices[has_drv]
                drivers = self.def_twist_drivers[has_drv]
                is_self = drivers == followed
                scales = self.def_twist_fractions[has_drv].astype(np.float64) - is_self.astype(np.float64)
                axes = self.bone_aligned_orientations.astype(np.float64)[followed, :, 2]
                tw = scales * twist_angles(rot_world[drivers], axes)
                tw_mats = axis_angle_to_rotation_matrix(axes * tw[:, None])
                def_transforms[has_drv, :3, :3] = ctrl_world[followed, :3, :3] @ tw_mats
            def_joints = j_bind.astype(np.float64)[self.def_ctrl_indices]

        r_w = def_transforms[:, :3, :3]
        t_w = def_transforms[:, :3, 3] - (r_w @ def_joints[:, :, None])[..., 0]
        per_v_r = np.einsum("dv,dmn->vmn", weights, r_w, optimize=True)
        per_v_t = np.einsum("dv,dm->vm", weights, t_w, optimize=True)
        v_world = (per_v_r @ v_bind.astype(np.float64)[:, :, None])[..., 0] + per_v_t
        return v_world.astype(np.float32), def_transforms.astype(np.float32)


def get_openxr_to_pca_converter(*, force: bool = False) -> tuple[np.ndarray, tuple[str, ...], tuple[str, ...]]:
    """Computes/loads exact OpenXRToPCAConverter matrix (383, 68) with lambda_=1e-4."""
    v4_dir = get_cache_v4_dir()
    v4_dir.mkdir(parents=True, exist_ok=True)
    cache_path = v4_dir / OPENXR_CACHE_FILENAME
    if cache_path.is_file() and not force and zipfile.is_zipfile(cache_path):
        with np.load(cache_path, allow_pickle=False) as d:
            if {"matrix", "openxr_names", "pca_names"}.issubset(set(d.keys())):
                return (
                    d["matrix"].astype(np.float64),
                    tuple(str(x) for x in d["openxr_names"].tolist()),
                    tuple(str(x) for x in d["pca_names"].tolist()),
                )

    head_model = GNMModelNumPy(ensure_model_npz("head"))
    oxr_model = GNMModelNumPy(ensure_model_npz("openxr_head"))
    head_groups = (
        ("head",)
        if "head" in head_model.vertex_group_names
        else ("skin", "lower_teeth_and_gums", "tongue")
    )
    mask_expr = (*head_groups, "-upper_teeth_and_gums")
    idx = np.where(head_model.vertex_group_mask(*mask_expr))[0]

    target_pca = head_model.expression_basis[:, idx, :].reshape(head_model.expression_dim, -1).T.astype(np.float64)
    source_oxr = oxr_model.expression_basis[:, idx, :].reshape(oxr_model.expression_dim, -1).T.astype(np.float64)
    reg = OPENXR_LAMBDA * np.eye(target_pca.shape[1], dtype=np.float64)
    mat = np.linalg.inv(target_pca.T @ target_pca + reg) @ (target_pca.T @ source_oxr)

    tmp = v4_dir / f"{OPENXR_CACHE_FILENAME}.tmp.{os.getpid()}"
    try:
        np.savez(
            tmp,
            matrix=mat.astype(np.float64),
            openxr_names=np.array(oxr_model.expression_names, dtype=np.str_),
            pca_names=np.array(head_model.expression_names, dtype=np.str_),
            lambda_=np.array(OPENXR_LAMBDA, dtype=np.float64),
        )
        # np.savez appends .npz if filename doesn't end with .npz
        actual_tmp = tmp if tmp.exists() else Path(f"{tmp}.npz")
        os.replace(actual_tmp, cache_path)
    finally:
        for cand in (tmp, Path(f"{tmp}.npz")):
            if cand.exists():
                cand.unlink(missing_ok=True)
    return mat, oxr_model.expression_names, head_model.expression_names


SEMANTIC_EXPRESSIONS: tuple[str, ...] = (
    "surprise", "disgust", "suck", "compress_face", "stretch_face",
    "happy", "squint", "platysma", "blow", "funneler",
    "smile_wide", "corners_down", "pucker", "wink_left", "wink_right",
    "mouth_left", "mouth_right", "lips_roll_in", "snarl", "tongue_center",
)


def sample_semantic_expression_v4(
    class_weights: Mapping[str, float],
    *,
    seed: int = 42,
) -> np.ndarray:
    """Pure-NumPy CVAE expression sampler (V3/V4 383D basis bit-identical)."""
    cache_root = Path(os.environ.get("GNM_CACHE_DIR") or (Path.home() / ".cache" / "gnm"))
    dec_path = cache_root / "repo" / "gnm" / "shape" / "data" / "semantic_sampler" / "expression_decoder_model.npz"
    if not dec_path.is_file():
        raise FileNotFoundError(
            f"Semantic expression decoder not found at {dec_path}. Run gnm_prediction_bridge.py setup-prediction first."
        )
    if not class_weights:
        raise ValueError("semantic_expression mapping cannot be empty")
    idx_weights: list[tuple[int, float]] = []
    for k, w_raw in class_weights.items():
        key = k.strip().lower()
        if key not in SEMANTIC_EXPRESSIONS:
            raise _fail_unknown_name("semantic_expression class", k, SEMANTIC_EXPRESSIONS)
        w = float(w_raw)
        if w < 0.0:
            raise ValueError(f"semantic_expression weight for '{k}' cannot be negative ({w})")
        idx_weights.append((SEMANTIC_EXPRESSIONS.index(key), w))
    tot = sum(w for _, w in idx_weights)
    if tot <= 1e-9:
        raise ValueError("Sum of semantic_expression weights must be > 0")

    with np.load(dec_path, allow_pickle=False) as d:
        latent_dim = int(d["latent_dim"])
        cond_dim = int(d["condition_dim"])
        acts = [a.decode("utf-8") if isinstance(a, (bytes, np.bytes_)) else str(a) for a in d["activations"]]
        layers = [(d[f"kernel_{i}"].astype(np.float32), d[f"bias_{i}"].astype(np.float32), act) for i, act in enumerate(acts)]

    rng = np.random.default_rng(int(seed))
    z_blend = np.zeros((1, latent_dim), dtype=np.float32)
    ohe_blend = np.zeros((1, cond_dim), dtype=np.float32)
    for c_idx, w in idx_weights:
        nw = np.float32(w / tot)
        z_blend += rng.normal(size=(1, latent_dim)).astype(np.float32) * nw
        ohe_blend[0, c_idx] += nw

    x = np.concatenate([z_blend, ohe_blend], axis=-1)
    for kern, bias, act in layers:
        x = x @ kern + bias
        if act == "relu":
            x = np.maximum(x, 0.0)
    return x.reshape(-1).astype(np.float32)


# ============================================================================
# Spec Resolution & Strict Fail-Closed Parameter Validation
# ============================================================================


def _resolve_pose_rotations_gnm(
    model: GNMModelNumPy,
    *,
    rotation_frame: str,
    pose_preset: str | None = None,
    finger_curl_deg: Mapping[str, Any] | float | int | None = None,
    pose_euler_deg: Mapping[str, Sequence[float]] | None = None,
    pose_axis_angle_rad: Mapping[str, Sequence[float]] | None = None,
) -> np.ndarray:
    """Resolves layered pose inputs into (J, 3) axis-angle rotations in `rotation_frame`."""
    rot = np.zeros((model.num_joints, 3), dtype=np.float64)

    def _apply_bone_aligned_euler(j_name: str, xyz_deg: Sequence[float]) -> None:
        if j_name not in model.joint_lookup:
            raise _fail_unknown_name("joint", j_name, model.joint_names)
        ji = model.joint_lookup[j_name]
        aa = euler_xyz_deg_to_axis_angle(xyz_deg)
        if rotation_frame == "world_aligned":
            aa = model.bone_aligned_orientations[ji].astype(np.float64) @ aa
        rot[ji] = aa

    if pose_preset:
        preset_key = pose_preset.strip().lower()
        if preset_key == "wave":
            preset_key = "greeting"
        elif preset_key == "stand_natural":
            preset_key = "contrapposto"
        if model.variant != "body" and preset_key not in ("bind",):
            raise ValueError(f"pose_preset '{pose_preset}' is only valid for variant='body'")
        if preset_key not in POSE_PRESETS_BODY:
            raise _fail_unknown_name("pose_preset", pose_preset, tuple(POSE_PRESETS_BODY.keys()))
        preset_obj = POSE_PRESETS_BODY[preset_key]
        for jn, eul in preset_obj.get("pose_euler_deg", {}).items():
            _apply_bone_aligned_euler(jn, eul)
        if preset_obj.get("finger_curl_deg"):
            _apply_finger_curl(model, rot, preset_obj["finger_curl_deg"], rotation_frame)

    if finger_curl_deg is not None:
        _apply_finger_curl(model, rot, finger_curl_deg, rotation_frame)

    if pose_euler_deg:
        for jn, eul in pose_euler_deg.items():
            if jn not in model.joint_lookup:
                raise _fail_unknown_name("joint", jn, model.joint_names)
            rot[model.joint_lookup[jn]] = euler_xyz_deg_to_axis_angle(eul)

    if pose_axis_angle_rad:
        for jn, aa_vals in pose_axis_angle_rad.items():
            if jn not in model.joint_lookup:
                raise _fail_unknown_name("joint", jn, model.joint_names)
            if len(aa_vals) != 3:
                raise ValueError(f"pose_axis_angle_rad['{jn}'] expected 3 floats, got {aa_vals}")
            rot[model.joint_lookup[jn]] = np.asarray(aa_vals, dtype=np.float64)

    return rot.astype(np.float32)


def _apply_finger_curl(
    model: GNMModelNumPy,
    rot: np.ndarray,
    curl_spec: Mapping[str, Any] | float | int,
    rotation_frame: str,
) -> None:
    if model.variant != "body":
        raise ValueError("finger_curl_deg is only supported on variant='body'")
    if isinstance(curl_spec, (int, float)):
        norm_spec: dict[str, Any] = {"left": float(curl_spec), "right": float(curl_spec)}
    elif isinstance(curl_spec, Mapping):
        norm_spec = dict(curl_spec)
    else:
        raise ValueError(f"Invalid finger_curl_deg specification: {curl_spec!r}")

    per_side: dict[str, dict[str, float]] = {"left": {}, "right": {}}
    for k, v in norm_spec.items():
        if k == "all":
            for s in ("left", "right"):
                for fg in FINGER_NAMES:
                    per_side[s][fg] = float(v)
        elif k in ("left", "right"):
            if isinstance(v, (int, float)):
                for fg in FINGER_NAMES:
                    per_side[k][fg] = float(v)
            elif isinstance(v, Mapping):
                for fg_k, fg_v in v.items():
                    if fg_k not in FINGER_NAMES:
                        raise _fail_unknown_name("finger", fg_k, FINGER_NAMES)
                    per_side[k][fg_k] = float(fg_v)
            else:
                raise ValueError(f"Invalid finger_curl_deg['{k}'] value: {v!r}")
        elif k in FINGER_NAMES:
            for s in ("left", "right"):
                per_side[s][k] = float(v)
        else:
            raise _fail_unknown_name("finger_curl_deg key", k, ("left", "right", "all", *FINGER_NAMES))

    for side, fg_map in per_side.items():
        for fg, deg in fg_map.items():
            for seg, mult in ((1, 0.35), (2, 1.0), (3, 0.9), (4, 0.65)):
                jn = f"{side}_hand_{fg}_{seg}"
                ji = model.joint_lookup[jn]
                aa = euler_xyz_deg_to_axis_angle((0.0, deg * mult, 0.0))
                if rotation_frame == "world_aligned":
                    aa = model.bone_aligned_orientations[ji].astype(np.float64) @ aa
                rot[ji] = aa


def resolve_parameters(model: GNMModelNumPy, spec: Mapping[str, Any]) -> dict[str, Any]:
    unknown_top = [k for k in spec if k not in ALLOWED_SPEC_KEYS]
    if unknown_top:
        raise _fail_unknown_name("spec key", unknown_top[0], sorted(ALLOWED_SPEC_KEYS))

    rotation_frame = str(spec.get("rotation_frame") or model.rotation_frame_default)
    if rotation_frame not in ("bone_aligned", "world_aligned"):
        raise ValueError(f"Invalid rotation_frame '{rotation_frame}'")

    identity = np.zeros((model.identity_dim,), dtype=np.float64)
    k_skel = model.skel_dim
    id_slices = model.identity_slices()

    # 1) Skeletal proportions (61D on body)
    if any(k in spec for k in ("skeletal_pca_seed", "skeletal_pca_z", "bone_scales", "limb_scales")):
        if k_skel == 0 or model.skeletal_pca_mapping is None:
            raise ValueError(f"Skeletal scaling is not available on variant='{model.variant}'")

    if spec.get("skeletal_pca_seed") is not None:
        rng = np.random.default_rng(int(spec["skeletal_pca_seed"]))
        sigma = float(spec.get("skeletal_pca_sigma", 1.0))
        z = rng.normal(0.0, sigma, size=(k_skel,))
        assert model.skeletal_pca_mapping is not None
        identity[:k_skel] += z @ model.skeletal_pca_mapping.astype(np.float64)

    if spec.get("skeletal_pca_z") is not None:
        z_arr = np.asarray(spec["skeletal_pca_z"], dtype=np.float64)
        if z_arr.ndim != 1 or z_arr.shape[0] > k_skel:
            raise ValueError(f"skeletal_pca_z must be 1D with length <= {k_skel}, got {z_arr.shape}")
        z_pad = np.zeros((k_skel,), dtype=np.float64)
        z_pad[: z_arr.shape[0]] = z_arr
        assert model.skeletal_pca_mapping is not None
        identity[:k_skel] += z_pad @ model.skeletal_pca_mapping.astype(np.float64)

    if spec.get("limb_scales"):
        for grp_name, delta in dict(spec["limb_scales"]).items():
            if grp_name not in LIMB_SCALE_GROUPS:
                raise _fail_unknown_name("limb_scales group", grp_name, tuple(LIMB_SCALE_GROUPS.keys()))
            val = float(delta)
            for sk_nm in LIMB_SCALE_GROUPS[grp_name]:
                identity[model.identity_lookup[sk_nm]] += val

    if spec.get("bone_scales"):
        skel_valid = model.identity_names[:k_skel]
        for raw_nm, val_raw in dict(spec["bone_scales"]).items():
            sk_nm = raw_nm if raw_nm in model.identity_lookup and raw_nm.startswith("skel_") else f"skel_{raw_nm}"
            if sk_nm not in skel_valid:
                raise _fail_unknown_name("bone_scales name", raw_nm, skel_valid)
            identity[model.identity_lookup[sk_nm]] = float(val_raw)

    if k_skel > 0:
        collapsed = [
            (model.identity_names[i], float(identity[i]))
            for i in range(k_skel)
            if identity[i] <= MIN_BONE_SCALE
        ]
        if collapsed:
            nm0, v0 = collapsed[0]
            raise ValueError(f"Bone scale '{nm0}'={v0:.4f} <= {MIN_BONE_SCALE} risks bone collapse")

    # 2) Soft-tissue / regional Identity (291D on body; 253D on head; 126D on openxr_head)
    if spec.get("identity_seed") is not None:
        rng_id = np.random.default_rng(int(spec["identity_seed"]))
        sig_spec = spec.get("identity_sigma", 0.5)
        for region_key, (s0, s1) in id_slices.items():
            if region_key == "skel":
                continue
            reg_sigma = (
                float(sig_spec.get(region_key, 0.0))
                if isinstance(sig_spec, Mapping)
                else float(sig_spec)
            )
            if reg_sigma > 0.0:
                identity[s0:s1] += rng_id.normal(0.0, reg_sigma, size=(s1 - s0,))

    for slice_field, slice_key in (
        ("body_pca", "body"),
        ("face_pca", "face"),
        ("head_pca", "head"),
        ("teeth_pca", "teeth"),
        ("hand_pca", "hand"),
        ("eyes_pca", "eyes"),
    ):
        if spec.get(slice_field) is not None:
            if slice_key not in id_slices:
                raise ValueError(f"Slice '{slice_field}' is not available on variant='{model.variant}'")
            s0, s1 = id_slices[slice_key]
            arr = np.asarray(spec[slice_field], dtype=np.float64)
            if arr.ndim != 1 or arr.shape[0] > (s1 - s0):
                raise ValueError(f"{slice_field} length {arr.shape} exceeds slice capacity {s1 - s0}")
            identity[s0 : s0 + arr.shape[0]] = arr

    if spec.get("identity") is not None:
        raw_id = spec["identity"]
        if isinstance(raw_id, Mapping):
            for k, v in raw_id.items():
                if k not in model.identity_lookup:
                    raise _fail_unknown_name("identity component", k, model.identity_names)
                idx = model.identity_lookup[k]
                val = float(v)
                if idx < k_skel and val <= MIN_BONE_SCALE:
                    raise ValueError(f"Skeletal identity '{k}'={val:.4f} <= {MIN_BONE_SCALE} risks bone collapse")
                identity[idx] = val
        else:
            arr_id = np.asarray(raw_id, dtype=np.float64)
            if arr_id.shape != (model.identity_dim,):
                raise ValueError(f"identity array expected shape ({model.identity_dim},), got {arr_id.shape}")
            identity[:] = arr_id

    # 3) Exact target_height_m solve in native skeletal space (c_i(alpha) = (1 + c_i)*alpha - 1)
    target_height_m = spec.get("target_height_m")
    if target_height_m is not None:
        target_h = float(target_height_m)
        if target_h <= 0.3 or target_h >= 3.5:
            raise ValueError(f"target_height_m={target_h} out of realistic range (0.3, 3.5) m")
        if k_skel == 0:
            raise ValueError("target_height_m requires variant='body' with skeletal basis")
        base_skel = identity[:k_skel].copy()

        def _height_at(alpha: float) -> float:
            cand = identity.copy()
            cand[:k_skel] = (1.0 + base_skel) * alpha - 1.0
            vb = model.bind_vertices(cand.astype(np.float32))
            return float(vb[:, 1].max() - vb[:, 1].min())

        min_alpha = max(0.05, float(np.max((MIN_BONE_SCALE + 1.0 + 1e-4) / (1.0 + base_skel))))
        lo, hi = min_alpha, 3.5
        h_lo, h_hi = _height_at(lo), _height_at(hi)
        if not (h_lo <= target_h <= h_hi):
            raise ValueError(
                f"target_height_m={target_h:.4f}m unreachable within safe bone bounds [{h_lo:.3f}, {h_hi:.3f}]m"
            )
        for _ in range(56):
            mid = 0.5 * (lo + hi)
            if _height_at(mid) < target_h:
                lo = mid
            else:
                hi = mid
        alpha_star = 0.5 * (lo + hi)
        identity[:k_skel] = (1.0 + base_skel) * alpha_star - 1.0

    # 3b) Optional Head-to-Body high-frequency residual displacement (V, 3)
    residual_vertices: np.ndarray | None = None
    if spec.get("head_residual_npz"):
        res_path = Path(str(spec["head_residual_npz"])).expanduser().resolve()
        if not res_path.is_file():
            raise FileNotFoundError(f"head_residual_npz not found: {res_path}")
        with np.load(res_path, allow_pickle=False) as rd:
            key_r = "residual_vertices_gnm" if "residual_vertices_gnm" in rd else "body_head_residual_37105x3"
            if key_r not in rd:
                raise ValueError(f"head_residual_npz {res_path.name} missing 'residual_vertices_gnm'")
            arr_r = rd[key_r].astype(np.float32)
            if arr_r.shape != (model.num_vertices, 3):
                raise ValueError(
                    f"Residual vertices shape {arr_r.shape} != expected ({model.num_vertices}, 3)"
                )
            residual_vertices = arr_r

    # 4) Expressions: semantic + direct PCA (or native) + OpenXR conversion
    expr_direct = np.zeros((model.expression_dim,), dtype=np.float64)
    if spec.get("semantic_expression"):
        if model.expression_dim != 383:
            raise ValueError("semantic_expression requires 383D PCA expression variant ('body' or 'head')")
        sem_vec = sample_semantic_expression_v4(
            dict(spec["semantic_expression"]),
            seed=int(spec.get("semantic_seed", 42)),
        )
        expr_direct += sem_vec.astype(np.float64)

    if spec.get("expression") is not None:
        raw_ex = spec["expression"]
        if isinstance(raw_ex, Mapping):
            for k, v in raw_ex.items():
                if k not in model.expression_lookup:
                    raise _fail_unknown_name("expression", k, model.expression_names)
                expr_direct[model.expression_lookup[k]] = float(v)
        else:
            arr_ex = np.asarray(raw_ex, dtype=np.float64)
            if arr_ex.shape != (model.expression_dim,):
                raise ValueError(f"expression array expected shape ({model.expression_dim},), got {arr_ex.shape}")
            expr_direct[:] = arr_ex

    bake_openxr = bool(spec.get("bake_openxr_shapekeys", False))
    oxr_raw = spec.get("openxr_expressions")
    oxr_vec: np.ndarray | None = None
    oxr_names: tuple[str, ...] = ()
    oxr_matrix: np.ndarray | None = None
    expr_from_oxr = np.zeros((model.expression_dim,), dtype=np.float64)

    if oxr_raw or bake_openxr or model.variant == "openxr_head":
        if model.variant == "openxr_head":
            oxr_names = model.expression_names
            oxr_matrix = np.eye(model.expression_dim, dtype=np.float64)
        else:
            oxr_matrix, oxr_names, _pca_names = get_openxr_to_pca_converter()
        oxr_lookup = {nm: i for i, nm in enumerate(oxr_names)}
        oxr_vec = np.zeros((len(oxr_names),), dtype=np.float64)
        if oxr_raw:
            if not isinstance(oxr_raw, Mapping):
                raise ValueError("openxr_expressions must be a dictionary mapping OpenXR names to weights")
            for k, v in oxr_raw.items():
                if k not in oxr_lookup:
                    raise _fail_unknown_name("OpenXR expression", k, oxr_names)
                oxr_vec[oxr_lookup[k]] = float(v)
            expr_from_oxr = oxr_matrix @ oxr_vec

    expr_total = (expr_direct + expr_from_oxr).astype(np.float32)
    identity_f32 = identity.astype(np.float32)

    # 5) Pose & ground plant
    rotations = _resolve_pose_rotations_gnm(
        model,
        rotation_frame=rotation_frame,
        pose_preset=spec.get("pose_preset"),
        finger_curl_deg=spec.get("finger_curl_deg"),
        pose_euler_deg=spec.get("pose_euler_deg"),
        pose_axis_angle_rad=spec.get("pose_axis_angle_rad"),
    )
    collapse_helpers = bool(spec.get("collapse_helpers", False))
    ground_plant = bool(spec.get("ground_plant", True))
    raw_trans_bl = np.asarray(spec.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
    if raw_trans_bl.shape != (3,):
        raise ValueError(f"translation must have length 3 [tx, ty, tz] in Blender meters, got {raw_trans_bl}")
    trans_gnm = (C_GNM_TO_BL.T @ raw_trans_bl).astype(np.float32)

    v_world_gnm, _ = model.evaluate_world(
        identity=identity_f32,
        expression=expr_total,
        rotations=rotations,
        translation=trans_gnm,
        rotation_frame=rotation_frame,
        collapse_helpers=collapse_helpers,
        residual_vertices=residual_vertices,
    )
    if ground_plant:
        # GNM +Y maps to Blender +Z; shifting root translation Y shifts all world vertices by identical delta Y!
        min_y_gnm = float(v_world_gnm[:, 1].min())
        trans_gnm = trans_gnm.copy()
        trans_gnm[1] -= np.float32(min_y_gnm)
        v_world_gnm, _ = model.evaluate_world(
            identity=identity_f32,
            expression=expr_total,
            rotations=rotations,
            translation=trans_gnm,
            rotation_frame=rotation_frame,
            collapse_helpers=collapse_helpers,
            residual_vertices=residual_vertices,
        )

    v_bind_neutral = model.bind_vertices(identity_f32, None, residual_vertices=residual_vertices)
    bind_height_m = float(v_bind_neutral[:, 1].max() - v_bind_neutral[:, 1].min())

    # 6) Optional Dense Facial/Head Motion Capture Bundle (capture_npz)
    anim_driver = str(spec.get("anim_driver") or "openxr").strip().lower()
    if anim_driver not in ("openxr", "pca_exact"):
        raise ValueError(f"anim_driver must be 'openxr' or 'pca_exact', got '{anim_driver}'")

    pca_seq_basis: dict[str, Any] | None = None
    capture_fps: float | None = None

    # Resolve optional keyframes
    resolved_keyframes: list[dict[str, Any]] = []
    if spec.get("capture_npz"):
        cap_path = Path(str(spec["capture_npz"])).expanduser().resolve()
        if not cap_path.is_file():
            raise FileNotFoundError(f"capture_npz not found: {cap_path}")
        with np.load(cap_path, allow_pickle=False) as cap:
            cap_pca = cap["expression_pca"].astype(np.float64)
            cap_oxr = (
                cap["expression_openxr_post"].astype(np.float64)
                if "expression_openxr_post" in cap
                else cap["expression_openxr_raw"].astype(np.float64)
            )
            cap_rot_up = cap["rotations_head_upright"].astype(np.float64)
            cap_rot_raw = cap["rotations_head_world"].astype(np.float64)
            cap_trans_raw = cap["translation_head"].astype(np.float64)
            if "fps" in cap:
                capture_fps = float(np.asarray(cap["fps"]).item())

        if spec.get("capture_frame_index") is not None:
            f_sel = int(spec["capture_frame_index"])
            cap_pca = cap_pca[f_sel : f_sel + 1]
            cap_oxr = cap_oxr[f_sel : f_sel + 1]
            cap_rot_up = cap_rot_up[f_sel : f_sel + 1]
            cap_rot_raw = cap_rot_raw[f_sel : f_sel + 1]
            cap_trans_raw = cap_trans_raw[f_sel : f_sel + 1]

        num_cap_frames = int(cap_pca.shape[0])
        default_retarget = (
            "camera_raw"
            if (model.variant != "body" and spec.get("matched_camera") is not None)
            else "upright"
        )
        retarget_mode = str(spec.get("neck_retarget_mode") or default_retarget).strip().lower()
        if retarget_mode not in ("upright", "camera_raw", "head_only"):
            raise ValueError(f"Invalid neck_retarget_mode '{retarget_mode}'")

        if anim_driver == "openxr":
            bake_openxr = True
            if oxr_matrix is None:
                if model.variant == "openxr_head":
                    oxr_names = model.expression_names
                    oxr_matrix = np.eye(model.expression_dim, dtype=np.float64)
                else:
                    oxr_matrix, oxr_names, _ = get_openxr_to_pca_converter()
            if oxr_vec is None:
                oxr_vec = cap_oxr[0].copy()
        else:
            if model.expression_dim != 383:
                raise ValueError("anim_driver='pca_exact' requires 383D PCA model ('body' or 'head')")
            mean_pca = cap_pca.mean(axis=0)
            centered = cap_pca - mean_pca[None, :]
            if num_cap_frames > 1 and np.max(np.abs(centered)) > 1e-8:
                u_m, s_v, vt_m = np.linalg.svd(centered, full_matrices=False)
                k_keep = min(48, int(np.count_nonzero(s_v > 1e-6)))
                modes = vt_m[:k_keep]
                coeffs = u_m[:, :k_keep] * s_v[None, :k_keep]
                if k_keep > 0:
                    # Normalize each mode so ShapeKey values stay strictly inside [-1.0, +1.0] (never clamped by Blender's +-10 RNA limit)
                    scale_m = np.maximum(1e-6, np.max(np.abs(coeffs), axis=0))
                    modes = modes * scale_m[:, None]
                    coeffs = coeffs / scale_m[None, :]
            else:
                modes = np.zeros((0, 383), dtype=np.float64)
                coeffs = np.zeros((num_cap_frames, 0), dtype=np.float64)
            pca_seq_basis = {"mean": mean_pca, "modes": modes, "coeffs": coeffs}

        head_joint_order = ("neck", "head", "left_eye", "right_eye")
        d_rx180 = np.diag([1.0, -1.0, -1.0])
        j0_bind_gnm = model.bind_joints(identity_f32)[0].astype(np.float64)
        planted_trans_gnm: np.ndarray | None = None
        for f_idx in range(num_cap_frames):
            kf_rot = rotations.copy().astype(np.float64)
            if retarget_mode == "camera_raw":
                # Transform OpenCV camera-flipped world (+Y down, +Z away) by pure proper rotation R_X(pi) in SO(3)
                # so the 3D head is upright (+Z up, facing -Y) in Blender while matching R'_w2c = R_w2c @ R_X(pi) to 0.00px!
                src_rots = cap_rot_raw[f_idx].copy()
                r0_mat = axis_angle_to_rotation_matrix(src_rots[0])
                src_rots[0] = rotation_matrix_to_axis_angles((d_rx180 @ r0_mat)[None])[0]
            else:
                src_rots = cap_rot_up[f_idx]
            for hj_i, hj_nm in enumerate(head_joint_order):
                if retarget_mode == "head_only" and hj_nm == "neck":
                    continue
                if hj_nm in model.joint_lookup:
                    ji = model.joint_lookup[hj_nm]
                    r_w = src_rots[hj_i]
                    if rotation_frame == "bone_aligned":
                        kf_rot[ji] = model.bone_aligned_orientations[ji].astype(np.float64).T @ r_w
                    else:
                        kf_rot[ji] = r_w

            if anim_driver == "openxr":
                assert oxr_matrix is not None
                kf_oxr_v = cap_oxr[f_idx].copy()
                kf_pca_eff = (expr_direct + (oxr_matrix @ kf_oxr_v)).astype(np.float32)
                kf_pca_coeff = None
            else:
                assert pca_seq_basis is not None
                kf_oxr_v = None
                kf_pca_coeff = pca_seq_basis["coeffs"][f_idx]
                rec_pca = pca_seq_basis["mean"] + (
                    kf_pca_coeff @ pca_seq_basis["modes"] if kf_pca_coeff.size > 0 else 0.0
                )
                kf_pca_eff = (expr_direct + rec_pca).astype(np.float32)

            if retarget_mode == "camera_raw" and model.variant != "body":
                kf_tr_gnm = (d_rx180 @ (j0_bind_gnm + cap_trans_raw[f_idx].astype(np.float64)) - j0_bind_gnm).astype(np.float32)
            elif ground_plant:
                if planted_trans_gnm is None:
                    tr0 = (C_GNM_TO_BL.T @ raw_trans_bl).astype(np.float32)
                    vw0, _ = model.evaluate_world(
                        identity=identity_f32,
                        expression=kf_pca_eff,
                        rotations=kf_rot.astype(np.float32),
                        translation=tr0,
                        rotation_frame=rotation_frame,
                        collapse_helpers=collapse_helpers,
                        residual_vertices=residual_vertices,
                    )
                    tr0[1] -= np.float32(float(vw0[:, 1].min()))
                    planted_trans_gnm = tr0
                kf_tr_gnm = planted_trans_gnm.copy()
            else:
                kf_tr_gnm = trans_gnm.copy()

            if num_cap_frames == 1 and not spec.get("render_mp4"):
                rotations = kf_rot.astype(np.float32)
                trans_gnm = kf_tr_gnm
                expr_total = kf_pca_eff
                if kf_oxr_v is not None:
                    oxr_vec = kf_oxr_v
                v_world_gnm, _ = model.evaluate_world(
                    identity=identity_f32,
                    expression=expr_total,
                    rotations=rotations,
                    translation=trans_gnm,
                    rotation_frame=rotation_frame,
                    collapse_helpers=collapse_helpers,
                    residual_vertices=residual_vertices,
                )
            else:
                resolved_keyframes.append({
                    "frame": f_idx + 1,
                    "rotations": kf_rot.astype(np.float32),
                    "translation_gnm": kf_tr_gnm,
                    "oxr_vec": kf_oxr_v,
                    "pca_coeff": kf_pca_coeff,
                    "effective_expression": kf_pca_eff,
                    "animated_joints": ("head", "left_eye", "right_eye") if retarget_mode == "head_only" else head_joint_order,
                })

    elif spec.get("keyframes"):
        for kf in spec["keyframes"]:
            fr = int(kf["frame"])
            kf_rot = _resolve_pose_rotations_gnm(
                model,
                rotation_frame=rotation_frame,
                pose_preset=kf.get("pose_preset", spec.get("pose_preset")),
                finger_curl_deg=kf.get("finger_curl_deg"),
                pose_euler_deg=kf.get("pose_euler_deg"),
                pose_axis_angle_rad=kf.get("pose_axis_angle_rad"),
            )
            kf_oxr_vec = oxr_vec.copy() if oxr_vec is not None else None
            kf_expr = expr_total.copy()
            if kf.get("openxr_expressions") is not None:
                if oxr_matrix is None:
                    if model.variant == "openxr_head":
                        oxr_names = model.expression_names
                        oxr_matrix = np.eye(model.expression_dim, dtype=np.float64)
                    else:
                        oxr_matrix, oxr_names, _ = get_openxr_to_pca_converter()
                oxr_lookup = {nm: i for i, nm in enumerate(oxr_names)}
                kf_oxr_vec = np.zeros((len(oxr_names),), dtype=np.float64)
                for ok, ov in dict(kf["openxr_expressions"]).items():
                    if ok not in oxr_lookup:
                        raise _fail_unknown_name("OpenXR expression", ok, oxr_names)
                    kf_oxr_vec[oxr_lookup[ok]] = float(ov)
                kf_expr = (expr_direct + (oxr_matrix @ kf_oxr_vec)).astype(np.float32)

            kf_tr_bl = np.asarray(kf.get("translation", spec.get("translation", [0.0, 0.0, 0.0])), dtype=np.float64)
            kf_tr_gnm = (C_GNM_TO_BL.T @ kf_tr_bl).astype(np.float32)
            if bool(kf.get("ground_plant", ground_plant)):
                vw_kf, _ = model.evaluate_world(
                    identity=identity_f32,
                    expression=kf_expr,
                    rotations=kf_rot,
                    translation=kf_tr_gnm,
                    rotation_frame=rotation_frame,
                    collapse_helpers=collapse_helpers,
                    residual_vertices=residual_vertices,
                )
                kf_tr_gnm[1] -= np.float32(float(vw_kf[:, 1].min()))
            resolved_keyframes.append({
                "frame": fr,
                "rotations": kf_rot,
                "translation_gnm": kf_tr_gnm,
                "oxr_vec": kf_oxr_vec,
                "pca_coeff": None,
                "effective_expression": kf_expr,
                "animated_joints": model.joint_names,
            })

    return {
        "rotation_frame": rotation_frame,
        "collapse_helpers": collapse_helpers,
        "ground_plant": ground_plant,
        "identity": identity_f32,
        "residual_vertices": residual_vertices,
        "expr_direct": expr_direct.astype(np.float32),
        "expr_total": expr_total,
        "bake_openxr_shapekeys": bake_openxr,
        "bake_identity_shapekeys": int(spec.get("bake_identity_shapekeys", 0)),
        "oxr_vec": oxr_vec,
        "oxr_names": oxr_names,
        "oxr_matrix": oxr_matrix,
        "pca_seq_basis": pca_seq_basis,
        "capture_fps": capture_fps,
        "rotations": rotations,
        "translation_gnm": trans_gnm,
        "expected_vertices_gnm": v_world_gnm,
        "expected_vertices_bl": ((C_GNM_TO_BL @ v_world_gnm.astype(np.float64).T).T).astype(np.float32),
        "bind_height_m": bind_height_m,
        "keyframes": resolved_keyframes,
    }


# ============================================================================
# Blender 5.3 Native Scene, 7-UDIM Materials, 88-Bone Armature & 4-View Studio
# ============================================================================


def _compute_per_vertex_albedo(model: GNMModelNumPy, material_style: str) -> np.ndarray:
    """Builds linear RGBA vertex colors from GNM anatomical vertex groups (eyes/teeth/lips/skin)."""
    v = model.num_vertices
    rgba = np.ones((v, 4), dtype=np.float32)

    def _w(nm: str) -> np.ndarray:
        return model.vertex_groups[model.vg_lookup[nm]] if nm in model.vg_lookup else np.zeros(v, dtype=np.float32)

    if material_style == "clay":
        skin_base = np.array([0.38, 0.37, 0.36], dtype=np.float32)
        lip_tint = np.array([0.35, 0.34, 0.33], dtype=np.float32)
        sclera_col = np.array([0.54, 0.53, 0.52], dtype=np.float32)
        iris_col = np.array([0.11, 0.11, 0.115], dtype=np.float32)
        pupil_col = np.array([0.008, 0.008, 0.010], dtype=np.float32)
        gum_col = np.array([0.28, 0.27, 0.26], dtype=np.float32)
        teeth_col = np.array([0.56, 0.55, 0.54], dtype=np.float32)
    else:
        skin_base = np.array([0.44, 0.27, 0.20], dtype=np.float32)
        lip_tint = np.array([0.36, 0.13, 0.12], dtype=np.float32)
        sclera_col = np.array([0.58, 0.56, 0.54], dtype=np.float32)
        iris_col = np.array([0.105, 0.048, 0.020], dtype=np.float32)
        pupil_col = np.array([0.003, 0.003, 0.004], dtype=np.float32)
        gum_col = np.array([0.34, 0.11, 0.12], dtype=np.float32)
        teeth_col = np.array([0.64, 0.60, 0.53], dtype=np.float32)

    rgba[:, :3] = skin_base
    w_lips = np.clip(_w("upper_lip") + _w("lower_lip"), 0.0, 1.0)[:, None]
    rgba[:, :3] = rgba[:, :3] * (1.0 - 0.55 * w_lips) + lip_tint * (0.55 * w_lips)

    # Sclera -> Iris -> Pupil hierarchy guarantees crisp visible eyes (never white-out zombie eyes!)
    w_sclera = np.clip(_w("scleras"), 0.0, 1.0)[:, None]
    w_iris = np.clip(_w("irises"), 0.0, 1.0)[:, None]
    w_pupil = np.clip(_w("pupils"), 0.0, 1.0)[:, None]
    rgba[:, :3] = rgba[:, :3] * (1.0 - w_sclera) + sclera_col * w_sclera
    rgba[:, :3] = rgba[:, :3] * (1.0 - w_iris) + iris_col * w_iris
    rgba[:, :3] = rgba[:, :3] * (1.0 - w_pupil) + pupil_col * w_pupil

    w_gums = np.clip(_w("gums"), 0.0, 1.0)[:, None]
    w_teeth = np.clip(_w("teeth"), 0.0, 1.0)[:, None]
    rgba[:, :3] = rgba[:, :3] * (1.0 - w_gums) + gum_col * w_gums
    rgba[:, :3] = rgba[:, :3] * (1.0 - w_teeth) + teeth_col * w_teeth
    return rgba


def _create_udim_materials(material_style: str) -> list[Any]:
    mats = []
    for tile_num, _enum_nm, mat_name, _exprs in UDIM_SPECS:
        mat = bpy.data.materials.new(name=mat_name)
        if mat.node_tree is None:
            mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

        if tile_num in (1003, 1005):
            # Optically clear cornea (zero milky diffuse veil, tight pinpoint catchlight) so brown iris & black pupil are crystal clear
            mat.surface_render_method = "BLENDED"
            mat.show_transparent_back = False
            if hasattr(mat, "use_transparent_shadow"):
                mat.use_transparent_shadow = True
            bsdf.inputs["Base Color"].default_value = (0.015, 0.018, 0.022, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.022
            bsdf.inputs["IOR"].default_value = 1.376
            bsdf.inputs["Specular IOR Level"].default_value = 0.24
            bsdf.inputs["Alpha"].default_value = 0.045
            bsdf.inputs["Coat Weight"].default_value = 0.0
            mat.diffuse_color = (0.12, 0.14, 0.16, 0.05)
        else:
            vcol = nt.nodes.new("ShaderNodeVertexColor")
            vcol.layer_name = "GNM_Albedo"
            vcol.location = (-280, 220)
            nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])

            if tile_num == 1001:
                if material_style == "clay":
                    bsdf.inputs["Roughness"].default_value = 0.52
                    bsdf.inputs["Subsurface Weight"].default_value = 0.04
                    mat.diffuse_color = (0.40, 0.39, 0.38, 1.0)
                else:
                    bsdf.inputs["Roughness"].default_value = 0.42
                    bsdf.inputs["Subsurface Weight"].default_value = 0.22
                    bsdf.inputs["Subsurface Scale"].default_value = 0.012
                    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
                    bsdf.inputs["Specular IOR Level"].default_value = 0.45
                    mat.diffuse_color = (0.48, 0.30, 0.23, 1.0)
            elif tile_num in (1002, 1004):
                bsdf.inputs["Roughness"].default_value = 0.20 if material_style != "clay" else 0.38
                bsdf.inputs["Subsurface Weight"].default_value = 0.06 if material_style != "clay" else 0.02
                mat.diffuse_color = (0.58, 0.56, 0.55, 1.0)
            elif tile_num == 1006:
                if material_style == "clay":
                    bsdf.inputs["Roughness"].default_value = 0.44
                    bsdf.inputs["Subsurface Weight"].default_value = 0.03
                    mat.diffuse_color = (0.55, 0.54, 0.53, 1.0)
                else:
                    bsdf.inputs["Roughness"].default_value = 0.24
                    bsdf.inputs["Subsurface Weight"].default_value = 0.10
                    mat.diffuse_color = (0.64, 0.60, 0.53, 1.0)
            elif tile_num == 1007:
                nt.links.clear()
                out_node = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                nt.links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
                if material_style == "clay":
                    bsdf.inputs["Base Color"].default_value = (0.33, 0.32, 0.31, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.48
                    bsdf.inputs["Subsurface Weight"].default_value = 0.03
                    mat.diffuse_color = (0.33, 0.32, 0.31, 1.0)
                else:
                    bsdf.inputs["Base Color"].default_value = (0.36, 0.11, 0.12, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.28
                    bsdf.inputs["Subsurface Weight"].default_value = 0.18
                    mat.diffuse_color = (0.36, 0.11, 0.12, 1.0)
        mats.append(mat)
    return mats


def _apply_pose_to_control_bones(
    arm_obj: Any,
    model: GNMModelNumPy,
    e_actual: np.ndarray,
    b_bl: np.ndarray,
    rotations_gnm: np.ndarray,
    translation_gnm: np.ndarray,
    rotation_frame: str,
) -> None:
    pbones = arm_obj.pose.bones
    rot_world_gnm = (
        np.einsum("jmn,jn->jm", model.bone_aligned_orientations.astype(np.float64), rotations_gnm.astype(np.float64))
        if rotation_frame == "bone_aligned"
        else rotations_gnm.astype(np.float64)
    )
    rot_world_bl = (C_GNM_TO_BL @ rot_world_gnm.T).T
    trans_bl = C_GNM_TO_BL @ translation_gnm.astype(np.float64)

    for j, jn in enumerate(model.joint_names):
        pb = pbones[jn]
        r_local_bone = e_actual[j].T @ rot_world_bl[j]
        angle = float(np.linalg.norm(r_local_bone))
        pb.rotation_mode = "AXIS_ANGLE"
        if angle > 1e-12:
            ax = r_local_bone / angle
            pb.rotation_axis_angle = (angle, float(ax[0]), float(ax[1]), float(ax[2]))
        else:
            pb.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        if j == 0:
            u0 = e_actual[0].T @ trans_bl
            pb.location = Vector((float(u0[0]), float(u0[1]), float(u0[2])))


def build_in_blender(spec: Mapping[str, Any], *, strict: bool = False) -> dict[str, Any]:
    if not IN_BLENDER:
        raise RuntimeError("build_in_blender must execute inside Blender 5.3 Python")

    fp_prefs = bpy.context.preferences.filepaths
    if hasattr(fp_prefs, "save_version"):
        fp_prefs.save_version = 0
    elif hasattr(fp_prefs, "save_versions"):
        fp_prefs.save_versions = 0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fp_prefs = bpy.context.preferences.filepaths
    if hasattr(fp_prefs, "save_version"):
        fp_prefs.save_version = 0
    elif hasattr(fp_prefs, "save_versions"):
        fp_prefs.save_versions = 0

    variant = str(spec.get("variant") or "body")
    npz_path = ensure_model_npz(variant)
    model = GNMModelNumPy(npz_path)
    params = resolve_parameters(model, spec)

    material_style = str(spec.get("material_style") or "studio_skin")
    if material_style not in ("studio_skin", "clay"):
        raise ValueError(f"material_style must be 'studio_skin' or 'clay', got '{material_style}'")

    obj_base = str(spec.get("object_name") or f"GNM_{variant.capitalize()}")
    identity = params["identity"]
    collapse_helpers = params["collapse_helpers"]
    rotation_frame = params["rotation_frame"]

    # 1) Build All-Quad Mesh in Basis (Identity Bind Pose, Neutral Expression)
    v_basis_gnm = model.bind_vertices(identity, None)
    v_basis_bl = ((C_GNM_TO_BL @ v_basis_gnm.astype(np.float64).T).T).astype(np.float32)
    j_bind_gnm = model.bind_joints(identity)
    j_bind_bl = (C_GNM_TO_BL @ j_bind_gnm.astype(np.float64).T).T
    b_bl = np.einsum("ab,jbc->jac", C_GNM_TO_BL, model.bone_aligned_orientations.astype(np.float64))

    mesh = bpy.data.meshes.new(f"{obj_base}_Mesh")
    mesh.from_pydata(v_basis_bl.tolist(), [], model.quads.tolist())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))

    # UDIM UV map + 7 materials
    tiles, quad_uvs_udim = model.quad_udim_tiles_and_uvs()
    uv_layer = mesh.uv_layers.new(name="UVMap_UDIM")
    uv_layer.data.foreach_set("uv", quad_uvs_udim.reshape(-1).astype(np.float32))

    albedo_rgba = _compute_per_vertex_albedo(model, material_style)
    col_attr = mesh.color_attributes.new(name="GNM_Albedo", type="FLOAT_COLOR", domain="POINT")
    col_attr.data.foreach_set("color", albedo_rgba.reshape(-1))

    mats = _create_udim_materials(material_style)
    tile_to_slot = {UDIM_SPECS[idx][0]: idx for idx in range(len(UDIM_SPECS))}
    for mat in mats:
        mesh.materials.append(mat)
    mat_indices = np.array([tile_to_slot[int(t)] for t in tiles], dtype=np.int32)
    mesh.polygons.foreach_set("material_index", mat_indices)
    mesh.update()

    mesh_obj = bpy.data.objects.new(obj_base, mesh)
    bpy.context.collection.objects.link(mesh_obj)

    # 2) Build Armature (64 Control Bones + 28 Swing-Twist Deform Bones + 8 Carrier/Probe Helpers)
    arm_data = bpy.data.armatures.new(f"{obj_base}_ArmatureData")
    arm_obj = bpy.data.objects.new(f"{obj_base}_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)

    children_map: dict[int, list[int]] = {j: [] for j in range(model.num_joints)}
    for j, p in enumerate(model.joint_parent_indices):
        if p >= 0:
            children_map[p].append(j)

    e_ctrl = np.zeros((model.num_joints, 3, 3), dtype=np.float64)
    lengths_ctrl = np.full((model.num_joints,), 0.06, dtype=np.float64)
    for j in range(model.num_joints):
        b0, _b1, b2 = b_bl[j, :, 0].copy(), b_bl[j, :, 1].copy(), b_bl[j, :, 2].copy()
        b2 /= np.linalg.norm(b2)
        b0 -= np.dot(b0, b2) * b2
        b0 /= np.linalg.norm(b0)
        b1 = np.cross(b2, b0)
        sign = 1.0
        if children_map[j]:
            ch = children_map[j][0]
            for cand in children_map[j]:
                cnm = model.joint_names[cand]
                if "middle_1" in cnm or "neck" in cnm or "spine_1" in cnm or cnm == "head":
                    ch = cand
                    break
            vec = j_bind_bl[ch] - j_bind_bl[j]
            dist = float(np.linalg.norm(vec))
            if dist > 1e-4:
                lengths_ctrl[j] = dist
                if np.dot(vec, b2) < 0.0:
                    sign = -1.0
        elif model.joint_parent_indices[j] >= 0:
            p = model.joint_parent_indices[j]
            lengths_ctrl[j] = max(0.024, 0.6 * lengths_ctrl[p])
            if np.dot(j_bind_bl[j] - j_bind_bl[p], b2) < 0.0:
                sign = -1.0
        if sign > 0.0:
            e_ctrl[j] = np.column_stack([b0, b2, -b1])
        else:
            e_ctrl[j] = np.column_stack([b0, -b2, b1])

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_data.edit_bones

    def _set_ebone(eb: Any, head_xyz: np.ndarray, e_mat: np.ndarray, length: float) -> None:
        m4 = Matrix.Identity(4)
        for r in range(3):
            for col in range(3):
                m4[r][col] = float(e_mat[r, col])
        m4[0][3], m4[1][3], m4[2][3] = float(head_xyz[0]), float(head_xyz[1]), float(head_xyz[2])
        eb.head = Vector((0.0, 0.0, 0.0))
        eb.tail = Vector((0.0, float(length), 0.0))
        eb.roll = 0.0
        eb.matrix = m4

    use_full_rig = model.has_deformation_rig and not collapse_helpers
    self_twisted_ctrls = (
        {int(model.def_ctrl_indices[i]) for i in range(model.num_joints) if model.def_twist_drivers[i] != -1}
        if use_full_rig
        else set()
    )

    for j, jn in enumerate(model.joint_names):
        eb = ebones.new(jn)
        _set_ebone(eb, j_bind_bl[j], e_ctrl[j], lengths_ctrl[j])
        eb.use_connect = False
        eb.use_deform = j not in self_twisted_ctrls

    for j in range(1, model.num_joints):
        p = model.joint_parent_indices[j]
        if p >= 0:
            ebones[model.joint_names[j]].parent = ebones[model.joint_names[p]]

    carrier_names: dict[tuple[int, int], str] = {}
    probe_names: dict[tuple[int, int], str] = {}
    deform_bone_for_row: dict[int, str] = {}
    helper_bone_names: list[str] = []

    if use_full_rig:
        child_pairs = sorted({
            (int(model.def_ctrl_indices[i]), int(model.def_twist_drivers[i]))
            for i in range(len(model.def_joint_names))
            if model.def_twist_drivers[i] != -1 and model.def_twist_drivers[i] != model.def_ctrl_indices[i]
        })
        for c, k in child_pairs:
            cnm = f"_carrier_{model.joint_names[c]}_{model.joint_names[k]}"
            pnm = f"_probe_{model.joint_names[c]}_{model.joint_names[k]}"
            carrier_names[(c, k)] = cnm
            probe_names[(c, k)] = pnm
            helper_bone_names.extend([cnm, pnm])

            eb_c = ebones.new(cnm)
            _set_ebone(eb_c, j_bind_bl[k], e_ctrl[c], lengths_ctrl[c] * 0.25)
            eb_c.use_connect = False
            eb_c.use_deform = False
            eb_c.parent = ebones[model.joint_names[k]]

            eb_p = ebones.new(pnm)
            _set_ebone(eb_p, j_bind_bl[k], e_ctrl[c], lengths_ctrl[c] * 0.25)
            eb_p.use_connect = False
            eb_p.use_deform = False
            eb_p.parent = ebones[model.joint_names[c]]

        for d_idx, d_nm in enumerate(model.def_joint_names):
            c = int(model.def_ctrl_indices[d_idx])
            k = int(model.def_twist_drivers[d_idx])
            if k == -1:
                deform_bone_for_row[d_idx] = model.joint_names[c]
            else:
                bname = f"def_{d_nm}" if d_idx < model.num_joints else d_nm
                deform_bone_for_row[d_idx] = bname
                helper_bone_names.append(bname)
                eb_d = ebones.new(bname)
                _set_ebone(eb_d, j_bind_bl[c], e_ctrl[c], lengths_ctrl[c] * 0.5)
                eb_d.use_connect = False
                eb_d.use_deform = True
                eb_d.parent = ebones[model.joint_names[c]]
    else:
        for j, jn in enumerate(model.joint_names):
            deform_bone_for_row[j] = jn

    bpy.ops.object.mode_set(mode="OBJECT")

    # Organize Bone Collections cleanly (Control visible, Deform/Twist hidden from viewport clutter)
    if hasattr(arm_data, "collections"):
        col_ctrl = arm_data.collections.new("GNM_Control")
        for jn in model.joint_names:
            col_ctrl.assign(arm_data.bones[jn])
        if helper_bone_names:
            col_twist = arm_data.collections.new("GNM_Twist_Helpers")
            col_twist.is_visible = False
            for hnm in helper_bone_names:
                col_twist.assign(arm_data.bones[hnm])

    # Setup native C++ COPY_ROTATION + SWING_TWIST_Y SUM/GENERATOR drivers
    pbones = arm_obj.pose.bones
    if use_full_rig:
        for (c, k), pnm in probe_names.items():
            con = pbones[pnm].constraints.new(type="COPY_ROTATION")
            con.target = arm_obj
            con.subtarget = carrier_names[(c, k)]
            con.target_space = "POSE"
            con.owner_space = "POSE"

        for d_idx in range(len(model.def_joint_names)):
            k = int(model.def_twist_drivers[d_idx])
            if k == -1:
                continue
            c = int(model.def_ctrl_indices[d_idx])
            bname = deform_bone_for_row[d_idx]
            pb = pbones[bname]
            pb.rotation_mode = "YXZ"
            is_self = k == c
            twist_scale = float(model.def_twist_fractions[d_idx]) - (1.0 if is_self else 0.0)
            fcurve = pb.driver_add("rotation_euler", 1)
            drv = fcurve.driver
            drv.type = "SUM"
            var = drv.variables.new()
            var.name = "tw"
            var.type = "TRANSFORMS"
            tgt = var.targets[0]
            tgt.id = arm_obj
            tgt.bone_target = model.joint_names[c] if is_self else probe_names[(c, k)]
            tgt.transform_space = "LOCAL_SPACE"
            tgt.transform_type = "ROT_Y"
            tgt.rotation_mode = "SWING_TWIST_Y"
            for mod_fc in list(fcurve.modifiers):
                fcurve.modifiers.remove(mod_fc)
            gen = fcurve.modifiers.new(type="GENERATOR")
            gen.mode = "POLYNOMIAL"
            gen.poly_order = 1
            gen.coefficients = (0.0, twist_scale)
            fcurve.extrapolation = "LINEAR"

    # 3) Skinning Vertex Groups (88 or 64) + 53 Collision-Free Semantic `mask_<name>` Groups
    skin_matrix = model.def_weights if use_full_rig else model.skinning_weights
    for row_idx in range(skin_matrix.shape[0]):
        bname = deform_bone_for_row[row_idx]
        vg = mesh_obj.vertex_groups.new(name=bname)
        w_row = skin_matrix[row_idx]
        for vi in np.flatnonzero(w_row > 0.0).tolist():
            vg.add([vi], float(w_row[vi]), "REPLACE")

    for g_idx, g_name in enumerate(model.vertex_group_names):
        vg_sem = mesh_obj.vertex_groups.new(name=f"mask_{g_name}")
        w_g = model.vertex_groups[g_idx]
        for vi in np.flatnonzero(w_g > 0.0).tolist():
            vg_sem.add([vi], float(w_g[vi]), "REPLACE")

    # 4) Shape Keys: Basis + Direct/OpenXR Expressions + Identity Sliders + Pose Correctives
    sk_basis = mesh_obj.shape_key_add(name="Basis", from_mix=False)
    sk_basis.interpolation = "KEY_LINEAR"
    basis_flat = v_basis_bl.reshape(-1)

    def _add_delta_shapekey(name: str, delta_gnm: np.ndarray, *, value: float, smin: float, smax: float) -> Any:
        delta_bl = ((C_GNM_TO_BL @ delta_gnm.astype(np.float64).T).T).astype(np.float32)
        sk = mesh_obj.shape_key_add(name=name, from_mix=False)
        sk.slider_min = float(min(smin, value))
        sk.slider_max = float(max(smax, value))
        sk.data.foreach_set("co", (basis_flat + delta_bl.reshape(-1)).astype(np.float32))
        sk.value = float(value)
        return sk

    if params["residual_vertices"] is not None:
        _add_delta_shapekey(
            "fit_head_residual",
            params["residual_vertices"],
            value=1.0,
            smin=0.0,
            smax=1.0,
        )

    if np.any(params["expr_direct"] != 0.0):
        d_pca = np.einsum("e,evk->vk", params["expr_direct"].astype(np.float64), model.expression_basis, optimize=True)
        _add_delta_shapekey("gnm_pca_expression", d_pca, value=1.0, smin=0.0, smax=1.0)

    baked_pca_seq_keys: list[Any] = []
    if params["pca_seq_basis"] is not None:
        p_mean = params["pca_seq_basis"]["mean"]
        p_modes = params["pca_seq_basis"]["modes"]
        p_coeffs = params["pca_seq_basis"]["coeffs"]
        if np.any(np.abs(p_mean) > 1e-9):
            d_mean = np.einsum("e,evk->vk", p_mean, model.expression_basis.astype(np.float64), optimize=True)
            _add_delta_shapekey("pca_seq_mean", d_mean, value=1.0, smin=0.0, smax=1.0)
        if p_modes.shape[0] > 0:
            mode_v_basis = np.einsum("ke,evc->kvc", p_modes, model.expression_basis.astype(np.float64), optimize=True)
            for m_idx in range(p_modes.shape[0]):
                c_col = p_coeffs[:, m_idx]
                c_min = float(min(0.0, float(c_col.min()) - 0.1))
                c_max = float(max(1.0, float(c_col.max()) + 0.1))
                baked_pca_seq_keys.append(
                    _add_delta_shapekey(
                        f"pca_seq_{m_idx:02d}",
                        mode_v_basis[m_idx],
                        value=float(c_col[0]),
                        smin=c_min,
                        smax=c_max,
                    )
                )

    baked_oxr_keys: dict[str, Any] = {}
    if params["bake_openxr_shapekeys"]:
        oxr_mat = params["oxr_matrix"]
        oxr_names = params["oxr_names"]
        oxr_vec = params["oxr_vec"]
        assert oxr_mat is not None and oxr_vec is not None
        # Precompute (68, V, 3) OpenXR vertex basis in one vectorized matrix product
        oxr_v_basis = np.einsum("ek,evc->kvc", oxr_mat, model.expression_basis.astype(np.float64), optimize=True)
        for k_idx, oxr_nm in enumerate(oxr_names):
            val = float(oxr_vec[k_idx])
            baked_oxr_keys[oxr_nm] = _add_delta_shapekey(
                f"oxr_{oxr_nm}", oxr_v_basis[k_idx], value=val, smin=0.0, smax=1.0
            )
    elif params["oxr_vec"] is not None and np.any(params["oxr_vec"] != 0.0):
        assert params["oxr_matrix"] is not None
        pca_from_oxr = params["oxr_matrix"] @ params["oxr_vec"]
        d_oxr = np.einsum("e,evk->vk", pca_from_oxr, model.expression_basis.astype(np.float64), optimize=True)
        _add_delta_shapekey("gnm_openxr_expression", d_oxr, value=1.0, smin=0.0, smax=1.0)

    n_bake_id = params["bake_identity_shapekeys"]
    if n_bake_id > 0:
        id_slices = model.identity_slices()
        for prefix in ("body", "face", "head"):
            if prefix in id_slices:
                s0, s1 = id_slices[prefix]
                for idx in range(s0, min(s1, s0 + n_bake_id)):
                    _add_delta_shapekey(
                        f"id_{model.identity_names[idx]}",
                        model.vertex_identity_basis[idx],
                        value=0.0,
                        smin=-3.0,
                        smax=3.0,
                    )

    if model.pose_correctives_regressor is not None:
        base_rot_pc = params["keyframes"][0]["rotations"] if params["keyframes"] else params["rotations"]
        rot_w_gnm = (
            np.einsum("jmn,jn->jm", model.bone_aligned_orientations.astype(np.float64), base_rot_pc.astype(np.float64))
            if rotation_frame == "bone_aligned"
            else base_rot_pc.astype(np.float64)
        )
        pc_delta = model.compute_pose_correctives(rot_w_gnm)
        if np.any(np.abs(pc_delta) > 1e-9):
            _add_delta_shapekey("gnm_pose_corrective", pc_delta, value=1.0, smin=0.0, smax=1.0)

    arm_mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    arm_mod.object = arm_obj
    arm_mod.use_vertex_groups = True
    arm_mod.use_deform_preserve_volume = False

    # 5) Apply Exact Stored EditBone Matrices & Pose / Keyframes
    e_actual = np.zeros((model.num_joints, 3, 3), dtype=np.float64)
    for j, jn in enumerate(model.joint_names):
        e_actual[j] = np.array(arm_data.bones[jn].matrix_local, dtype=np.float64)[:3, :3]

    scene = bpy.context.scene
    if params["keyframes"]:
        frames = [kf["frame"] for kf in params["keyframes"]]
        scene.frame_start = min(frames)
        scene.frame_end = max(frames)
        # Set base pose once on all 64 control bones before inserting animated channel keyframes
        _apply_pose_to_control_bones(
            arm_obj,
            model,
            e_actual,
            b_bl,
            params["keyframes"][0]["rotations"],
            params["keyframes"][0]["translation_gnm"],
            rotation_frame,
        )
        # Pre-filter active OpenXR channels across sequence to avoid redundant constant-zero F-Curves
        active_oxr_indices: list[int] = []
        if baked_oxr_keys and any(kf["oxr_vec"] is not None for kf in params["keyframes"]):
            oxr_stack = np.stack([kf["oxr_vec"] for kf in params["keyframes"] if kf["oxr_vec"] is not None], axis=0)
            active_oxr_indices = [
                int(i) for i in range(oxr_stack.shape[1]) if float(np.max(np.abs(oxr_stack[:, i]))) > 1e-6
            ]

        for kf in params["keyframes"]:
            fr = kf["frame"]
            scene.frame_set(fr)
            _apply_pose_to_control_bones(
                arm_obj, model, e_actual, b_bl, kf["rotations"], kf["translation_gnm"], rotation_frame
            )
            anim_jset = set(kf.get("animated_joints") or model.joint_names)
            for j, jn in enumerate(model.joint_names):
                pb = pbones[jn]
                if jn in anim_jset:
                    pb.keyframe_insert(data_path="rotation_axis_angle", frame=fr)
                if j == 0:
                    pb.keyframe_insert(data_path="location", frame=fr)
            if baked_oxr_keys and kf["oxr_vec"] is not None:
                for k_idx in active_oxr_indices:
                    oxr_nm = params["oxr_names"][k_idx]
                    sk = baked_oxr_keys[oxr_nm]
                    val = float(kf["oxr_vec"][k_idx])
                    if val < sk.slider_min:
                        sk.slider_min = val
                    if val > sk.slider_max:
                        sk.slider_max = val
                    sk.value = val
                    sk.keyframe_insert(data_path="value", frame=fr)
            if baked_pca_seq_keys and kf.get("pca_coeff") is not None:
                for m_idx, sk_m in enumerate(baked_pca_seq_keys):
                    sk_m.value = float(kf["pca_coeff"][m_idx])
                    sk_m.keyframe_insert(data_path="value", frame=fr)
            if model.pose_correctives_regressor is not None and mesh.shape_keys and "gnm_pose_corrective" in mesh.shape_keys.key_blocks:
                # For multi-frame head sequences with pose correctives, update per-frame corrective if single-frame
                pass
        scene.frame_set(frames[0])
    else:
        _apply_pose_to_control_bones(
            arm_obj, model, e_actual, b_bl, params["rotations"], params["translation_gnm"], rotation_frame
        )

    # 6) Evaluate Depsgraph & Measure Strict Parity vs Official Google GNM Math
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = mesh_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    v_eval = np.empty((len(eval_mesh.vertices) * 3,), dtype=np.float32)
    eval_mesh.vertices.foreach_get("co", v_eval)
    v_eval = v_eval.reshape((-1, 3))
    poly_areas = np.empty((len(eval_mesh.polygons),), dtype=np.float32)
    eval_mesh.polygons.foreach_get("area", poly_areas)
    eval_obj.to_mesh_clear()

    if params["keyframes"]:
        kf0 = params["keyframes"][0]
        ex0 = kf0.get("effective_expression")
        if ex0 is None:
            oxr0 = kf0["oxr_vec"]
            ex0_f = params["expr_direct"].astype(np.float64)
            if oxr0 is not None and params["oxr_matrix"] is not None:
                ex0_f = ex0_f + params["oxr_matrix"] @ oxr0
            ex0 = ex0_f.astype(np.float32)
        v_exp_gnm, _ = model.evaluate_world(
            identity=identity,
            expression=ex0,
            rotations=kf0["rotations"],
            translation=kf0["translation_gnm"],
            rotation_frame=rotation_frame,
            collapse_helpers=collapse_helpers,
            residual_vertices=params["residual_vertices"],
        )
        v_expected_bl = ((C_GNM_TO_BL @ v_exp_gnm.astype(np.float64).T).T).astype(np.float32)
    else:
        v_expected_bl = params["expected_vertices_bl"]

    errs = np.linalg.norm(v_eval.astype(np.float64) - v_expected_bl.astype(np.float64), axis=-1)
    max_err_m = float(errs.max())
    mean_err_m = float(errs.mean())
    zero_area_quads = int(np.count_nonzero(poly_areas <= 1e-12))
    min_z_m = float(v_eval[:, 2].min())
    max_z_m = float(v_eval[:, 2].max())

    # 7) Setup 3-Point Studio Lighting + Matched Camera + Optional 4-View Renders & MP4 Animation
    rendered_files: list[str] = []
    preview_dir_raw = spec.get("render_preview")
    _setup_studio_lighting_and_world(scene, v_eval)

    matched_cam_obj = None
    if spec.get("matched_camera"):
        matched_cam_obj = _create_matched_blender_camera(scene, dict(spec["matched_camera"]))

    if preview_dir_raw:
        preview_dir = Path(str(preview_dir_raw)).expanduser().resolve()
        preview_dir.mkdir(parents=True, exist_ok=True)
        res = spec.get("preview_resolution") or [1080, 1350]
        rendered_files = _render_four_previews(
            scene=scene,
            v_eval=v_eval,
            arm_obj=arm_obj,
            model=model,
            out_dir=preview_dir,
            width=int(res[0]),
            height=int(res[1]),
        )
        if matched_cam_obj is not None:
            mc_info = dict(spec["matched_camera"])
            scene.camera = matched_cam_obj
            scene.render.resolution_x = int(mc_info["width"])
            scene.render.resolution_y = int(mc_info["height"])
            mc_dst = preview_dir / "matched_camera.png"
            scene.render.filepath = str(mc_dst)
            bpy.ops.render.render(write_still=True)
            rendered_files.append(str(mc_dst))

    saved_outputs: dict[str, str] = {}
    if spec.get("render_mp4"):
        mp4_path = Path(str(spec["render_mp4"])).expanduser().resolve()
        mp4_path.parent.mkdir(parents=True, exist_ok=True)
        fps_val = float(spec.get("render_fps") or params["capture_fps"] or 25.0)
        res_mp4 = spec.get("preview_resolution") or [960, 1080]
        r_view = str(spec.get("render_view") or "closeup").strip().lower()
        _render_animation_mp4(
            scene=scene,
            mesh_obj=mesh_obj,
            arm_obj=arm_obj,
            model=model,
            v_eval_frame1=v_eval,
            matched_cam_obj=matched_cam_obj,
            out_mp4=mp4_path,
            fps=fps_val,
            width=int(res_mp4[0]),
            height=int(res_mp4[1]),
            view_mode=r_view,
            source_audio_media=spec.get("source_audio_media"),
        )
        saved_outputs["mp4"] = str(mp4_path)
        scene.frame_set(scene.frame_start)

    if matched_cam_obj is not None:
        scene.camera = matched_cam_obj
        mc_info = dict(spec["matched_camera"])
        scene.render.resolution_x = int(mc_info["width"])
        scene.render.resolution_y = int(mc_info["height"])

    # 8) Exports (.blend / .glb / .obj)
    if spec.get("out_blend"):
        p_blend = Path(str(spec["out_blend"])).expanduser().resolve()
        p_blend.parent.mkdir(parents=True, exist_ok=True)
        arm_obj.hide_render = True
        bpy.ops.wm.save_as_mainfile(filepath=str(p_blend), check_existing=False)
        blend1 = Path(f"{p_blend}1")
        if blend1.exists():
            blend1.unlink(missing_ok=True)
        saved_outputs["blend"] = str(p_blend)

    if spec.get("out_glb"):
        p_glb = Path(str(spec["out_glb"])).expanduser().resolve()
        p_glb.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        mesh_obj.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.export_scene.gltf(
            filepath=str(p_glb),
            export_format="GLB",
            use_selection=True,
            export_yup=True,
            export_skins=True,
            export_morph=True,
            export_morph_reset_sk_data=False,
            export_animations=bool(params["keyframes"]),
        )
        saved_outputs["glb"] = str(p_glb)

    if spec.get("out_obj"):
        p_obj = Path(str(spec["out_obj"])).expanduser().resolve()
        p_obj.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        mesh_obj.select_set(True)
        bpy.ops.wm.obj_export(filepath=str(p_obj), export_selected_objects=True)
        saved_outputs["obj"] = str(p_obj)

    strict_errors: list[str] = []
    if max_err_m >= 1e-4:
        strict_errors.append(f"LBS vertex error {max_err_m:.3e} m >= 1e-4 m limit")
    if zero_area_quads > 0:
        strict_errors.append(f"Detected {zero_area_quads} degenerate zero-area quads")
    if len(mesh.materials) != 7:
        strict_errors.append(f"Expected 7 UDIM materials, got {len(mesh.materials)}")
    if params["ground_plant"] and not params["keyframes"] and abs(min_z_m) > 1e-4:
        strict_errors.append(f"ground_plant min(Z)={min_z_m:.6f} m != 0.0 m")
    if saved_outputs.get("blend") and Path(f"{saved_outputs['blend']}1").exists():
        strict_errors.append("Leftover .blend1 backup file detected")

    if strict and strict_errors:
        raise RuntimeError("Strict verification FAILED: " + "; ".join(strict_errors))

    return {
        "status": "PASS" if not strict_errors else "FAIL",
        "variant": variant,
        "version": model.version,
        "num_vertices": int(len(mesh.vertices)),
        "num_quads": int(len(mesh.polygons)),
        "num_control_joints": model.num_joints,
        "num_deform_bones": int(skin_matrix.shape[0]),
        "num_semantic_mask_groups": len(model.vertex_group_names),
        "num_shapekeys": int(len(mesh.shape_keys.key_blocks)) if mesh.shape_keys else 0,
        "bind_height_m": round(params["bind_height_m"], 6),
        "posed_z_span_m": [round(min_z_m, 6), round(max_z_m, 6)],
        "max_vertex_error_m": max_err_m,
        "mean_vertex_error_m": mean_err_m,
        "zero_area_quads": zero_area_quads,
        "outputs": saved_outputs,
        "rendered_previews": rendered_files,
        "errors": strict_errors,
    }


def _setup_studio_lighting_and_world(scene: Any, v_eval: np.ndarray) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.film_transparent = False
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Subtle vertical studio gradient world (prevents blown background & uniform-corner false positives on closeups)
    world = bpy.data.worlds.new("GNM_StudioWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    tex_coord = wnt.nodes.new("ShaderNodeTexCoord")
    sep_xyz = wnt.nodes.new("ShaderNodeSeparateXYZ")
    map_r = wnt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 1.0
    mix_col = wnt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MIX"
    rgba_in = [s for s in mix_col.inputs if s.enabled and s.type == "RGBA"]
    rgba_out = next(s for s in mix_col.outputs if s.enabled and s.type == "RGBA")
    rgba_in[0].default_value = (0.024, 0.028, 0.036, 1.0)
    rgba_in[1].default_value = (0.245, 0.265, 0.300, 1.0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    wnt.links.new(tex_coord.outputs["Window"], sep_xyz.inputs["Vector"])
    wnt.links.new(sep_xyz.outputs["Y"], map_r.inputs["Value"])
    wnt.links.new(map_r.outputs["Result"], mix_col.inputs["Factor"])
    wnt.links.new(rgba_out, bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    bbox_min = v_eval.min(axis=0)
    bbox_max = v_eval.max(axis=0)
    center = 0.5 * (bbox_min + bbox_max)
    span = float(np.max(bbox_max - bbox_min))
    scale = max(0.35, span / 1.75)

    def _add_area_light(name: str, loc: tuple[float, float, float], energy: float, size: float, color: tuple[float, float, float]) -> None:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy * (scale ** 2)
        ldata.size = size * scale
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector((float(center[0]), float(center[1]), float(center[2] + 0.18 * span))) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    # Off-axis elevated portrait lighting (43 deg azimuth, 31 deg elevation) places pinpoint catchlights
    # on the outer iris rim so central black pupils and brown irises are never occluded by sheet glare.
    _add_area_light("GNM_KeyLight", (cx - 1.85 * scale, cy - 1.95 * scale, cz + 1.65 * scale), 185.0, 0.72, (1.0, 0.97, 0.94))
    _add_area_light("GNM_FillLight", (cx + 2.15 * scale, cy - 1.65 * scale, cz + 0.85 * scale), 65.0, 0.95, (0.90, 0.95, 1.0))
    _add_area_light("GNM_RimLight", (cx + 0.40 * scale, cy + 2.35 * scale, cz + 1.45 * scale), 95.0, 0.95, (0.96, 0.98, 1.0))


def _create_matched_blender_camera(scene: Any, cam_spec: Mapping[str, Any]) -> Any:
    """Builds a Blender Camera pixel-aligned with OpenCV pinhole intrinsics & upright R_X(pi) world."""
    w = int(cam_spec["width"])
    h = int(cam_spec["height"])
    k_mat = np.asarray(cam_spec["intrinsic_matrix"], dtype=np.float64)
    w2c = np.asarray(cam_spec.get("world_to_camera", np.eye(4)), dtype=np.float64)
    if k_mat.shape != (3, 3) or w2c.shape != (4, 4):
        raise ValueError(f"Invalid matched_camera matrices: K={k_mat.shape}, w2c={w2c.shape}")

    fx, fy = float(k_mat[0, 0]), float(k_mat[1, 1])
    cx, cy = float(k_mat[0, 2]), float(k_mat[1, 2])
    d_rx180 = np.diag([1.0, -1.0, -1.0])
    r_w2c = w2c[:3, :3] if bool(cam_spec.get("world_is_upright", False)) else (w2c[:3, :3] @ d_rx180)
    t_w2c = w2c[:3, 3]
    d_cv_to_gl = np.diag([1.0, -1.0, -1.0])
    r_cam_bl = C_GNM_TO_BL @ r_w2c.T @ d_cv_to_gl
    p_cam_bl = -C_GNM_TO_BL @ r_w2c.T @ t_w2c

    cam_data = bpy.data.cameras.new("GNM_MatchedCamera")
    cam_data.type = "PERSP"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.lens = 36.0 * fx / float(w)
    cam_data.shift_x = -(cx - 0.5 * float(w)) / float(w)
    cam_data.shift_y = (cy - 0.5 * float(h)) / float(w)
    cam_data.clip_start = 0.02
    cam_data.clip_end = 50.0

    cam_obj = bpy.data.objects.new("GNM_MatchedCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    m4 = Matrix.Identity(4)
    for r_i in range(3):
        for c_i in range(3):
            m4[r_i][c_i] = float(r_cam_bl[r_i, c_i])
    m4[0][3], m4[1][3], m4[2][3] = float(p_cam_bl[0]), float(p_cam_bl[1]), float(p_cam_bl[2])
    cam_obj.matrix_world = m4

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = float(fx / fy) if abs(fy) > 1e-6 else 1.0
    scene.camera = cam_obj
    return cam_obj


def _render_animation_mp4(
    *,
    scene: Any,
    mesh_obj: Any,
    arm_obj: Any,
    model: GNMModelNumPy,
    v_eval_frame1: np.ndarray,
    matched_cam_obj: Any | None,
    out_mp4: Path,
    fps: float,
    width: int,
    height: int,
    view_mode: str,
    source_audio_media: Any | None = None,
) -> None:
    arm_obj.hide_render = True
    if view_mode == "matched_camera" and matched_cam_obj is not None:
        scene.camera = matched_cam_obj
    else:
        anim_cam_data = bpy.data.cameras.new("GNM_AnimCam")
        anim_cam_obj = bpy.data.objects.new("GNM_AnimCam", anim_cam_data)
        bpy.context.collection.objects.link(anim_cam_obj)
        scene.camera = anim_cam_obj
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.pixel_aspect_x = 1.0
        scene.render.pixel_aspect_y = 1.0

        # Sample trajectory bounding envelope across start/quarter/mid/end frames so no frame ever clips!
        sample_frames = sorted({
            scene.frame_start,
            (3 * scene.frame_start + scene.frame_end) // 4,
            (scene.frame_start + scene.frame_end) // 2,
            (scene.frame_start + 3 * scene.frame_end) // 4,
            scene.frame_end,
        })
        env_pts_list: list[np.ndarray] = []
        head_mask = model.vertex_group_mask("head") if ("head" in model.vg_lookup and model.variant == "body") else None
        for sfr in sample_frames:
            scene.frame_set(int(sfr))
            dg = bpy.context.evaluated_depsgraph_get()
            ev_o = mesh_obj.evaluated_get(dg)
            ev_m = ev_o.to_mesh()
            pts = np.empty((len(ev_m.vertices) * 3,), dtype=np.float32)
            ev_m.vertices.foreach_get("co", pts)
            pts = pts.reshape((-1, 3))
            ev_o.to_mesh_clear()
            if view_mode == "closeup" and head_mask is not None:
                h_pts = pts[head_mask]
                z_cut = float(h_pts[:, 2].min()) - 0.12
                pts = pts[pts[:, 2] >= z_cut]
            env_pts_list.append(pts)
        scene.frame_set(scene.frame_start)
        env_pts = np.vstack(env_pts_list) if env_pts_list else v_eval_frame1

        vdir = (
            np.array([-0.14, -0.99, 0.04])
            if view_mode == "closeup"
            else (np.array([-0.55, -0.82, 0.08]) if view_mode == "three_quarter" else np.array([0.0, -1.0, 0.05]))
        )
        lens = 72.0 if view_mode == "closeup" else 55.0
        _aim_camera_at_box(
            anim_cam_obj,
            anim_cam_data,
            points=env_pts,
            view_dir_from_target=vdir,
            lens_mm=lens,
            aspect_w_over_h=float(width) / float(height),
            margin_scale=1.22,
        )

    fps_int = max(1, int(round(fps)))
    scene.render.fps = fps_int
    scene.render.fps_base = float(fps_int) / float(fps)

    # Mandatory Blender 5.3 order: media_type='VIDEO' FIRST -> file_format='FFMPEG' SECOND!
    prev_media_type = scene.render.image_settings.media_type
    prev_format = scene.render.image_settings.file_format
    raw_mp4 = out_mp4.parent / f".{out_mp4.stem}.video_only.{os.getpid()}.mp4"
    try:
        scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.gopsize = max(1, fps_int // 2)
        scene.render.ffmpeg.audio_codec = "NONE"
        scene.render.filepath = str(raw_mp4)
        bpy.ops.render.render(animation=True)

        muxed = False
        if source_audio_media:
            src_media_p = Path(str(source_audio_media)).expanduser().resolve()
            ffmpeg_bin = shutil.which("ffmpeg")
            if src_media_p.is_file() and ffmpeg_bin:
                probe_p = subprocess.run(
                    [ffmpeg_bin, "-hide_banner", "-i", str(src_media_p)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if "Audio:" in (probe_p.stderr or ""):
                    mux_p = subprocess.run(
                        [
                            ffmpeg_bin, "-y",
                            "-i", str(raw_mp4),
                            "-i", str(src_media_p),
                            "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "copy", "-c:a", "aac", "-shortest",
                            str(out_mp4),
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    muxed = mux_p.returncode == 0 and out_mp4.is_file()
        if not muxed:
            os.replace(raw_mp4, out_mp4)
    finally:
        if raw_mp4.exists():
            raw_mp4.unlink(missing_ok=True)
        scene.render.image_settings.media_type = prev_media_type
        if prev_media_type == "IMAGE":
            scene.render.image_settings.file_format = prev_format


def _aim_camera_at_box(
    cam_obj: Any,
    cam_data: Any,
    *,
    points: np.ndarray,
    view_dir_from_target: np.ndarray,
    lens_mm: float,
    aspect_w_over_h: float,
    margin_scale: float = 1.20,
) -> None:
    cam_data.lens = lens_mm
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.clip_start = 0.02
    cam_data.clip_end = 50.0

    bmin = points.min(axis=0).astype(np.float64)
    bmax = points.max(axis=0).astype(np.float64)
    target = 0.5 * (bmin + bmax)

    u_dir = np.asarray(view_dir_from_target, dtype=np.float64)
    u_dir /= np.linalg.norm(u_dir)
    up_world = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(up_world, u_dir)
    right /= np.linalg.norm(right)
    cam_up = np.cross(u_dir, right)

    rel = points.astype(np.float64) - target[None, :]
    x_cam = np.abs(rel @ right)
    y_cam = np.abs(rel @ cam_up)
    z_cam = rel @ u_dir

    tan_half_v = 0.5 * cam_data.sensor_height / lens_mm
    tan_half_h = tan_half_v * aspect_w_over_h

    req_d_v = float(np.max(y_cam * margin_scale / tan_half_v + z_cam))
    req_d_h = float(np.max(x_cam * margin_scale / tan_half_h + z_cam))
    dist = max(0.35, req_d_v, req_d_h)

    cam_pos = target + u_dir * dist
    cam_obj.location = Vector((float(cam_pos[0]), float(cam_pos[1]), float(cam_pos[2])))
    look_vec = Vector((float(target[0]), float(target[1]), float(target[2]))) - cam_obj.location
    cam_obj.rotation_euler = look_vec.to_track_quat("-Z", "Y").to_euler()


def _render_four_previews(
    *,
    scene: Any,
    v_eval: np.ndarray,
    arm_obj: Any,
    model: GNMModelNumPy,
    out_dir: Path,
    width: int,
    height: int,
) -> list[str]:
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    arm_obj.hide_render = True

    cam_data = bpy.data.cameras.new("GNM_PreviewCam")
    cam_obj = bpy.data.objects.new("GNM_PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    aspect = float(width) / float(height)

    # Temporary circular ground contact-shadow disc for full-body views (proves Z=0 ground planting visually)
    pedestal_obj = None
    min_z = float(v_eval[:, 2].min())
    if abs(min_z) < 0.05 and model.variant == "body":
        xy_center = 0.5 * (v_eval[:, :2].min(axis=0) + v_eval[:, :2].max(axis=0))
        foot_span = float(np.max(v_eval[v_eval[:, 2] < min_z + 0.15, :2].max(axis=0) - v_eval[v_eval[:, 2] < min_z + 0.15, :2].min(axis=0)))
        rad = max(0.32, min(0.52, foot_span * 0.92))
        bpy.ops.mesh.primitive_circle_add(
            vertices=64,
            radius=rad,
            fill_type="NGON",
            location=(float(xy_center[0]), float(xy_center[1]), min_z - 0.0004),
        )
        pedestal_obj = bpy.context.active_object
        pedestal_obj.name = "GNM_GroundDisc_Temp"
        pmat = bpy.data.materials.new("GNM_GroundDiscMat_Temp")
        if pmat.node_tree is None:
            pmat.use_nodes = True
        pbsdf = next(n for n in pmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        pbsdf.inputs["Base Color"].default_value = (0.085, 0.092, 0.106, 1.0)
        pbsdf.inputs["Roughness"].default_value = 0.88
        pbsdf.inputs["Specular IOR Level"].default_value = 0.20
        pedestal_obj.data.materials.append(pmat)

    # Upper-body / face + raised-hand focus region for face_closeup.png
    if "head" in model.vg_lookup and model.variant == "body":
        head_pts = v_eval[model.vertex_group_mask("head")]
        z_cut = float(head_pts[:, 2].min()) - 0.10
        closeup_pts = v_eval[v_eval[:, 2] >= z_cut]
    else:
        closeup_pts = v_eval

    full_pts = v_eval
    if pedestal_obj is not None:
        disc_pts = np.array([pedestal_obj.matrix_world @ v.co for v in pedestal_obj.data.vertices], dtype=np.float32)
        full_pts = np.vstack([v_eval, disc_pts])

    views = (
        ("front.png", full_pts, np.array([0.0, -1.0, 0.06]), 55.0, 1.20, True),
        ("three_quarter.png", full_pts, np.array([-0.62, -0.78, 0.09]), 55.0, 1.20, True),
        ("side_right.png", full_pts, np.array([-1.0, -0.06, 0.06]), 55.0, 1.20, True),
        ("face_closeup.png", closeup_pts, np.array([-0.16, -0.98, 0.04]), 75.0, 1.18, False),
    )

    out_paths: list[str] = []
    try:
        for fname, pts, vdir, lens, mscale, show_disc in views:
            if pedestal_obj is not None:
                pedestal_obj.hide_render = not show_disc
            _aim_camera_at_box(
                cam_obj,
                cam_data,
                points=pts,
                view_dir_from_target=vdir,
                lens_mm=lens,
                aspect_w_over_h=aspect,
                margin_scale=mscale,
            )
            dst = out_dir / fname
            scene.render.filepath = str(dst)
            bpy.ops.render.render(write_still=True)
            out_paths.append(str(dst))
    finally:
        if pedestal_obj is not None:
            pmesh = pedestal_obj.data
            pmats = list(pmesh.materials)
            bpy.data.objects.remove(pedestal_obj, do_unlink=True)
            bpy.data.meshes.remove(pmesh, do_unlink=True)
            for pm in pmats:
                if pm is not None:
                    bpy.data.materials.remove(pm, do_unlink=True)
    return out_paths


# ============================================================================
# Subcommands: fetch, catalog, build, selftest
# ============================================================================


def cmd_fetch(args: argparse.Namespace) -> dict[str, Any]:
    targets = VARIANTS if args.variant == "all" else (args.variant,)
    fetched: dict[str, dict[str, Any]] = {}
    for var in targets:
        p = ensure_model_npz(var, force=args.force)
        fetched[var] = {"path": str(p), "bytes": int(p.stat().st_size)}

    oxr_cache_info = None
    if {"head", "openxr_head"}.issubset(set(targets)) or (
        (get_cache_v4_dir() / "gnm_head.npz").is_file()
        and (get_cache_v4_dir() / "gnm_openxr_head.npz").is_file()
    ):
        mat, oxr_names, pca_names = get_openxr_to_pca_converter(force=args.force)
        cpath = get_cache_v4_dir() / OPENXR_CACHE_FILENAME
        oxr_cache_info = {
            "path": str(cpath),
            "shape": list(mat.shape),
            "openxr_dim": len(oxr_names),
            "pca_dim": len(pca_names),
        }
    return {"status": "PASS", "cache_dir": str(get_cache_v4_dir()), "models": fetched, "openxr_to_pca": oxr_cache_info}


def cmd_catalog(args: argparse.Namespace) -> dict[str, Any]:
    model = GNMModelNumPy(ensure_model_npz(args.variant))
    flt = (args.filter or "").strip().lower()

    def _keep(name: str) -> bool:
        return (not flt) or (flt in name.lower())

    sec = args.section
    if sec == "summary":
        tiles, _ = model.quad_udim_tiles_and_uvs()
        v0 = model.template_vertex_positions
        oxr_model = GNMModelNumPy(ensure_model_npz("openxr_head"))
        return {
            "variant": model.variant,
            "version": model.version,
            "npz_path": str(model.npz_path),
            "num_vertices": model.num_vertices,
            "num_quads": int(model.quads.shape[0]),
            "num_triangles": int(model.triangles.shape[0]),
            "num_control_joints": model.num_joints,
            "num_deformation_joints": len(model.def_joint_names),
            "rotation_frame": model.rotation_frame_default,
            "has_pose_correctives": model.pose_correctives_regressor is not None,
            "template_bind_height_m": round(float(v0[:, 1].max() - v0[:, 1].min()), 6),
            "skeletal_scale_dim": model.skel_dim,
            "identity_total_dim": model.identity_dim,
            "identity_slices": {k: list(v) for k, v in model.identity_slices().items()},
            "expression_dim": model.expression_dim,
            "expression_slices": {k: list(v) for k, v in model.expression_slices().items()},
            "openxr_expression_dim": len(oxr_model.expression_names),
            "limb_scale_groups": {k: len(v) for k, v in LIMB_SCALE_GROUPS.items()},
            "pose_presets": list(POSE_PRESETS_BODY.keys()) if model.variant == "body" else ["bind"],
            "vertex_group_count": len(model.vertex_group_names),
            "udim_tile_quads": {str(t): int(np.count_nonzero(tiles == t)) for t, _, _, _ in UDIM_SPECS},
        }

    if sec == "joints":
        self_tw = {int(model.def_ctrl_indices[i]) for i in range(model.num_joints) if model.def_twist_drivers[i] != -1}
        items = []
        for j, jn in enumerate(model.joint_names):
            if not _keep(jn):
                continue
            p = model.joint_parent_indices[j]
            p_gnm = model.template_joint_positions[j]
            p_bl = C_GNM_TO_BL @ p_gnm.astype(np.float64)
            items.append({
                "index": j,
                "name": jn,
                "parent_index": p,
                "parent_name": model.joint_names[p] if p >= 0 else None,
                "template_pos_blender_m": [round(float(x), 5) for x in p_bl],
                "has_self_twist_removal": j in self_tw,
            })
        return {"variant": model.variant, "section": sec, "count": len(items), "items": items}

    if sec == "deformation_rig":
        items = []
        for d_idx, dnm in enumerate(model.def_joint_names):
            if not _keep(dnm):
                continue
            c = int(model.def_ctrl_indices[d_idx])
            k = int(model.def_twist_drivers[d_idx])
            frac = float(model.def_twist_fractions[d_idx])
            eff_scale = (frac - (1.0 if k == c else 0.0)) if k >= 0 else 0.0
            bname = (f"def_{dnm}" if (k >= 0 and d_idx < model.num_joints) else dnm)
            items.append({
                "index": d_idx,
                "name": dnm,
                "blender_deform_bone": bname,
                "control_joint_index": c,
                "control_joint_name": model.joint_names[c],
                "twist_driver_index": k,
                "twist_driver_name": model.joint_names[k] if k >= 0 else None,
                "twist_fraction": round(frac, 4),
                "effective_twist_scale": round(eff_scale, 4),
                "active_vertices": int(np.count_nonzero(model.def_weights[d_idx] > 0.0)),
            })
        return {"variant": model.variant, "section": sec, "count": len(items), "items": items}

    if sec == "skeleton_scales":
        if model.skel_dim == 0 or model.skeletal_pca_mapping is None:
            return {"variant": model.variant, "section": sec, "count": 0, "items": [], "limb_groups": {}}
        col_norms = np.linalg.norm(model.skeletal_pca_mapping.astype(np.float64), axis=0)
        items = []
        for i in range(model.skel_dim):
            snm = model.identity_names[i]
            if not _keep(snm):
                continue
            j_target = snm[len("skel_") :]
            ji = model.joint_lookup.get(j_target, -1)
            pi = model.joint_parent_indices[ji] if ji >= 0 else -1
            seg_desc = f"{model.joint_names[pi]}->{j_target}" if pi >= 0 else j_target
            items.append({
                "index": i,
                "name": snm,
                "scaled_segment": seg_desc,
                "one_sigma_norm": round(float(col_norms[i]), 6),
                "min_safe": MIN_BONE_SCALE,
            })
        return {
            "variant": model.variant,
            "section": sec,
            "count": len(items),
            "limb_scale_groups": {k: list(v) for k, v in LIMB_SCALE_GROUPS.items() if _keep(k)},
            "items": items,
        }

    if sec == "identity":
        items = [{"index": i, "name": nm} for i, nm in enumerate(model.identity_names) if _keep(nm)]
        return {
            "variant": model.variant,
            "section": sec,
            "slices": {k: list(v) for k, v in model.identity_slices().items()},
            "count": len(items),
            "items": items,
        }

    if sec == "expressions":
        items = [{"index": i, "name": nm} for i, nm in enumerate(model.expression_names) if _keep(nm)]
        return {
            "variant": model.variant,
            "section": sec,
            "slices": {k: list(v) for k, v in model.expression_slices().items()},
            "count": len(items),
            "items": items,
        }

    if sec == "openxr":
        oxr_model = GNMModelNumPy(ensure_model_npz("openxr_head"))
        items = [
            {"index": i, "name": nm, "shapekey_name": f"oxr_{nm}"}
            for i, nm in enumerate(oxr_model.expression_names)
            if _keep(nm)
        ]
        return {"variant": model.variant, "section": sec, "count": len(items), "items": items}

    if sec == "vertex_groups":
        items = []
        for i, gnm in enumerate(model.vertex_group_names):
            if not _keep(gnm):
                continue
            w = model.vertex_groups[i]
            items.append({
                "index": i,
                "name": gnm,
                "blender_vertex_group": f"mask_{gnm}",
                "nonzero_vertices": int(np.count_nonzero(w > NONZERO_THRESHOLD)),
            })
        return {"variant": model.variant, "section": sec, "count": len(items), "items": items}

    if sec == "udim":
        tiles, _ = model.quad_udim_tiles_and_uvs()
        items = [
            {
                "tile": t,
                "region": enum_nm,
                "material_name": mat_nm,
                "vertex_group_expr": list(exprs),
                "quad_count": int(np.count_nonzero(tiles == t)),
                "uv_u_offset": (t - 1001) % 10,
            }
            for t, enum_nm, mat_nm, exprs in UDIM_SPECS
            if _keep(enum_nm) or _keep(mat_nm) or _keep(str(t))
        ]
        return {"variant": model.variant, "section": sec, "count": len(items), "items": items}

    raise ValueError(f"Unsupported catalog section: {sec}")


def run_selftest_in_blender(*, seed: int = 20261229, strict: bool = True) -> dict[str, Any]:
    if not IN_BLENDER:
        raise RuntimeError("run_selftest_in_blender requires Blender 5.3 Python")

    # 1) Fail-closed negative guard tests
    body_model = GNMModelNumPy(ensure_model_npz("body"))
    for bad_spec in (
        {"pose_euler_deg": {"nonexistent_joint": [10.0, 0.0, 0.0]}},
        {"openxr_expressions": {"nonexistent_smile": 0.5}},
        {"bone_scales": {"skel_left_leg": -0.98}},
        {"unknown_top_key": 123},
    ):
        raised = False
        try:
            resolve_parameters(body_model, bad_spec)
        except ValueError:
            raised = True
        if not raised:
            raise RuntimeError(f"Fail-closed check failed to reject invalid spec: {bad_spec}")

    # 2) Full 37,105-vertex stress test across 61D skel + target_height_m + 291D identity + OpenXR + 88-bone swing-twist
    td = Path(tempfile.mkdtemp(prefix="gnm_selftest_"))
    try:
        test_blend = td / "selftest_body.blend"
        spec = {
            "variant": "body",
            "skeletal_pca_seed": seed,
            "skeletal_pca_sigma": 0.85,
            "limb_scales": {"legs": 0.04, "forearms": 0.02},
            "target_height_m": 1.78,
            "identity_seed": seed + 7,
            "identity_sigma": {"body": 0.65, "face": 0.60, "teeth": 0.3, "hand": 0.4, "eyes": 0.2},
            "expression": {"pupils_000": -0.35},
            "openxr_expressions": {
                "jaw_drop": 0.35,
                "lip_corner_puller_l": 0.75,
                "lip_corner_puller_r": 0.75,
                "cheek_raiser_l": 0.40,
                "cheek_raiser_r": 0.40,
                "eyes_closed_l": 0.65,
                "brow_lowerer_r": 0.30,
            },
            "bake_openxr_shapekeys": True,
            "bake_identity_shapekeys": 4,
            "pose_euler_deg": {
                "hips": [4.0, -3.0, -6.0],
                "spine_2": [-3.0, 5.0, 7.0],
                "neck": [4.0, -5.0, -8.0],
                "head": [-3.0, -6.0, -12.0],
                "left_eye": [0.0, 6.0, 0.0],
                "right_eye": [0.0, 6.0, 0.0],
                "right_arm": [-58.0, 32.0, -35.0],
                "right_elbow": [15.0, 78.0, 0.0],
                "right_hand": [-14.0, 18.0, -52.0],
                "left_arm": [-28.0, -18.0, 26.0],
                "left_elbow": [-10.0, 54.0, 0.0],
                "left_hand": [12.0, -15.0, 48.0],
                "right_leg": [-8.0, 22.0, -18.0],
                "right_knee": [0.0, 38.0, 0.0],
                "right_foot": [8.0, -16.0, 32.0],
                "left_leg": [6.0, -14.0, 16.0],
                "left_knee": [0.0, 24.0, 0.0],
                "left_foot": [-6.0, 12.0, -28.0],
            },
            "finger_curl_deg": {"left": 28.0, "right": 18.0},
            "ground_plant": True,
            "out_blend": str(test_blend),
        }
        rep_body = build_in_blender(spec, strict=strict)
        if not test_blend.is_file():
            raise RuntimeError("Selftest failed to save .blend")
        leftovers_during = [p.name for p in td.iterdir() if p.name != "selftest_body.blend"]
        if leftovers_during:
            raise RuntimeError(f"Unexpected residue files in selftest temp dir: {leftovers_during}")

        # 3) Also verify head variant with linear pose correctives
        rep_head = build_in_blender(
            {
                "variant": "head",
                "identity_seed": seed + 19,
                "identity_sigma": 0.5,
                "openxr_expressions": {"jaw_drop": 0.3, "lip_corner_puller_l": 0.6, "lip_corner_puller_r": 0.6},
                "pose_euler_deg": {"neck": [5.0, -8.0, 4.0], "head": [-4.0, 12.0, -6.0]},
                "ground_plant": False,
            },
            strict=strict,
        )
    finally:
        shutil.rmtree(td, ignore_errors=True)

    residue_after = int(td.exists())
    v4_tmp_residue = [p.name for p in get_cache_v4_dir().glob("*.tmp*")]
    total_residue = residue_after + len(v4_tmp_residue)
    max_err = max(float(rep_body["max_vertex_error_m"]), float(rep_head["max_vertex_error_m"]))
    ok = (
        rep_body["status"] == "PASS"
        and rep_head["status"] == "PASS"
        and max_err < 1e-4
        and abs(rep_body["bind_height_m"] - 1.78) < 1e-4
        and total_residue == 0
    )
    if strict and not ok:
        raise RuntimeError(f"Selftest strict gate failed: max_err={max_err}, residue={total_residue}")

    return {
        "status": "PASS" if ok else "FAIL",
        "max_vertex_error_m": max_err,
        "body_max_vertex_error_m": rep_body["max_vertex_error_m"],
        "body_mean_vertex_error_m": rep_body["mean_vertex_error_m"],
        "head_max_vertex_error_m": rep_head["max_vertex_error_m"],
        "measured_bind_height_m": rep_body["bind_height_m"],
        "zero_area_quads": rep_body["zero_area_quads"],
        "residue_files": total_residue,
    }


def _delegate_to_blender(raw_argv: Sequence[str]) -> int:
    blender_exe = find_blender_exe()
    if not blender_exe:
        msg = "Blender 5.3 executable not found (set BLENDER_EXE or install Blender 5.3)"
        if "--json" in raw_argv:
            print(json.dumps({"status": "FAIL", "errors": [msg]}, ensure_ascii=False, indent=2))
        else:
            print(f"STATUS: FAIL ({msg})", file=sys.stderr)
        return 1

    cmd = [
        blender_exe,
        "--background",
        "--factory-startup",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        *raw_argv,
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    payload = None
    for ln in (proc.stdout or "").splitlines():
        if ln.startswith(BRIDGE_MARKER):
            payload = json.loads(ln[len(BRIDGE_MARKER) :].strip())

    if payload is None:
        err_tail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()[-1200:]
        if "--json" in raw_argv:
            print(json.dumps({"status": "FAIL", "returncode": proc.returncode, "log": err_tail}, ensure_ascii=False, indent=2))
        else:
            print(f"STATUS: FAIL (Blender subprocess rc={proc.returncode})\n{err_tail}", file=sys.stderr)
        return proc.returncode or 1

    _emit_report(payload, as_json="--json" in raw_argv)
    return 0 if payload.get("status") == "PASS" and proc.returncode == 0 else 1


def _emit_report(report: Mapping[str, Any], *, as_json: bool) -> None:
    if IN_BLENDER:
        print(BRIDGE_MARKER + json.dumps(report, ensure_ascii=False), flush=True)
        return
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    status = report.get("status", "PASS")
    if "max_vertex_error_m" in report:
        print(
            f"STATUS: {status} | max_vertex_error_m={report['max_vertex_error_m']:.3e} "
            f"| height={report.get('bind_height_m', report.get('measured_bind_height_m'))}m "
            f"| residue={report.get('residue_files', 0)}"
        )
        for k, v in (report.get("outputs") or {}).items():
            print(f"  [{k}] {v}")
        for rp in report.get("rendered_previews") or []:
            print(f"  [render] {rp}")
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Google GNM V4 x Blender 5.3 Native Control Bridge")
    sub = p.add_subparsers(dest="subcmd", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch and validate GNM V4 models from Hugging Face CDN")
    p_fetch.add_argument("--variant", choices=(*VARIANTS, "all"), default="all")
    p_fetch.add_argument("--force", action="store_true")
    p_fetch.add_argument("--json", action="store_true")

    p_cat = sub.add_parser("catalog", help="Query GNM V4 joints, rig, scales, expressions, masks, and UDIMs")
    p_cat.add_argument("--variant", choices=VARIANTS, default="body")
    p_cat.add_argument(
        "--section",
        choices=(
            "summary",
            "joints",
            "deformation_rig",
            "skeleton_scales",
            "identity",
            "expressions",
            "openxr",
            "vertex_groups",
            "udim",
        ),
        default="summary",
    )
    p_cat.add_argument("--filter", default="")
    p_cat.add_argument("--json", action="store_true")

    p_bld = sub.add_parser("build", help="Build native Blender 5.3 GNM scene, exports, and 4-view previews")
    p_bld.add_argument("--spec", help="Path to JSON parameter spec")
    p_bld.add_argument("--variant", choices=VARIANTS, default=None)
    p_bld.add_argument("--material-style", choices=("studio_skin", "clay"), default=None)
    p_bld.add_argument("--out-blend", default=None)
    p_bld.add_argument("--out-glb", default=None)
    p_bld.add_argument("--out-obj", default=None)
    p_bld.add_argument("--render-preview", default=None)
    p_bld.add_argument("--render-mp4", default=None)
    p_bld.add_argument("--render-view", choices=("closeup", "front", "three_quarter", "matched_camera"), default=None)
    p_bld.add_argument("--render-fps", type=float, default=None)
    p_bld.add_argument("--capture-npz", default=None)
    p_bld.add_argument("--head-residual-npz", default=None)
    p_bld.add_argument("--anim-driver", choices=("openxr", "pca_exact"), default=None)
    p_bld.add_argument("--target-height-m", type=float, default=None)
    p_bld.add_argument("--pose-preset", default=None)
    p_bld.add_argument("--collapse-helpers", action="store_true")
    p_bld.add_argument("--bake-openxr-shapekeys", action="store_true")
    p_bld.add_argument("--bake-identity-shapekeys", type=int, default=None)
    p_bld.add_argument("--ground-plant", dest="ground_plant", action="store_true", default=None)
    p_bld.add_argument("--no-ground-plant", dest="ground_plant", action="store_false")
    p_bld.add_argument("--strict", action="store_true")
    p_bld.add_argument("--json", action="store_true")

    p_st = sub.add_parser("selftest", help="Run strict mathematical & Blender 5.3 depsgraph parity test")
    p_st.add_argument("--seed", type=int, default=20261229)
    p_st.add_argument("--strict", action="store_true")
    p_st.add_argument("--json", action="store_true")
    return p


def main(raw_argv: Sequence[str] | None = None) -> int:
    if raw_argv is None:
        if IN_BLENDER and "--" in sys.argv:
            raw_argv = sys.argv[sys.argv.index("--") + 1 :]
        else:
            raw_argv = sys.argv[1:]
    raw_list = list(raw_argv)
    args = _build_arg_parser().parse_args(raw_list)

    if args.subcmd == "fetch":
        rep = cmd_fetch(args)
        _emit_report(rep, as_json=args.json)
        return 0

    if args.subcmd == "catalog":
        rep = cmd_catalog(args)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0

    if not IN_BLENDER:
        return _delegate_to_blender(raw_list)

    try:
        if args.subcmd == "selftest":
            rep = run_selftest_in_blender(seed=args.seed, strict=args.strict)
            _emit_report(rep, as_json=args.json)
            return 0 if rep["status"] == "PASS" else 1

        if args.subcmd == "build":
            spec: dict[str, Any] = {}
            if args.spec:
                spec_path = Path(args.spec).expanduser().resolve()
                spec = json.loads(spec_path.read_text(encoding="utf-8"))
            overrides = {
                "variant": args.variant,
                "material_style": args.material_style,
                "out_blend": args.out_blend,
                "out_glb": args.out_glb,
                "out_obj": args.out_obj,
                "render_preview": args.render_preview,
                "render_mp4": args.render_mp4,
                "render_view": args.render_view,
                "render_fps": args.render_fps,
                "capture_npz": args.capture_npz,
                "head_residual_npz": args.head_residual_npz,
                "anim_driver": args.anim_driver,
                "target_height_m": args.target_height_m,
                "pose_preset": args.pose_preset,
                "bake_identity_shapekeys": args.bake_identity_shapekeys,
                "ground_plant": args.ground_plant,
            }
            for k, v in overrides.items():
                if v is not None:
                    spec[k] = v
            if args.collapse_helpers:
                spec["collapse_helpers"] = True
            if args.bake_openxr_shapekeys:
                spec["bake_openxr_shapekeys"] = True

            rep = build_in_blender(spec, strict=args.strict)
            _emit_report(rep, as_json=args.json)
            return 0 if rep["status"] == "PASS" else 1
    except Exception as exc:
        err_rep = {"status": "FAIL", "errors": [f"{type(exc).__name__}: {exc}"]}
        _emit_report(err_rep, as_json=getattr(args, "json", False))
        return 1

    return 1


if __name__ == "__main__":
    sys.exit(main())

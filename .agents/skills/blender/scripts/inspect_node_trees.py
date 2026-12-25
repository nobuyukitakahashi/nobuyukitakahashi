#!/usr/bin/env python3
"""
Blender 5.3/5.2 Procedural Node-Tree Introspection & Graph Verifier (inspect_node_trees.py)
===========================================================================================
Zero-render-cost deterministic harness for Geometry Nodes, Shader Nodes & Compositor Nodes:
1. `catalog`: Queries the actual installed Blender 5.x binary for exact `bl_idname`, enabled
   input/output socket identifiers/names/types, and RNA enum options (eliminates API guessing).
2. `verify`: Loads a `.blend` file or executes a procedural `.py` builder script headlessly
   (`--factory-startup`) and deterministically detects invalid links, disconnected outputs,
   empty `NODES` modifiers, orphan/dead nodes, and unresolved Named Attribute typos before render.

Can be invoked directly with system Python (`python inspect_node_trees.py ...`); it locates
Blender 5.3/5.2 automatically and emits compact 1-line PASS output (or `--json`) to save tokens.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from typing import Any

RESULT_MARKER = "__BLENDER_NODE_INSPECT_JSON__:"

REQUIRED_3DGS_ATTRS = frozenset({
    "f_dc_0",
    "f_dc_1",
    "f_dc_2",
    "opacity",
    "scale_0",
    "scale_1",
    "scale_2",
    "rot_0",
    "rot_1",
    "rot_2",
    "rot_3",
})

BUILTIN_GEOM_ATTRS = frozenset({
    "position",
    "normal",
    "id",
    "index",
    "radius",
    "tilt",
    "curve_factor",
    "shade_smooth",
    "material_index",
    "crease",
    "crease_edge",
    "crease_vert",
    "sharp_edge",
    "sharp_face",
    "uv_map",
    "UVMap",
    "Color",
    "Col",
    "velocity",
    "age",
    "rotation",
    "scale",
    "opacity",
})

KEY_ENUM_PROPS = (
    "operation",
    "data_type",
    "domain",
    "input_type",
    "blend_type",
    "mode",
    "distribution",
    "interpolation",
    "solver",
    "grid_type",
)


def find_blender_binary() -> str | None:
    env_bin = os.environ.get("BLENDER_BIN", "").strip()
    if env_bin and os.path.isfile(env_bin):
        return env_bin
    candidates = [
        r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return shutil.which("blender")


def _delegate_to_blender(raw_argv: list[str]) -> int:
    blender_bin = find_blender_binary()
    if not blender_bin:
        err = {"status": "FAIL", "errors": ["Blender 5.x binary not found on system"]}
        if "--json" in raw_argv:
            print(json.dumps(err, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: {err['errors'][0]}", file=sys.stderr)
        return 1

    cmd = [
        blender_bin,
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
        timeout=90,
    )
    payload_line = ""
    for ln in (proc.stdout or "").splitlines():
        if ln.startswith(RESULT_MARKER):
            payload_line = ln[len(RESULT_MARKER) :].strip()
    if not payload_line:
        msg = (proc.stderr or proc.stdout or "Blender subprocess produced no inspect payload").strip()[-800:]
        if "--json" in raw_argv:
            print(json.dumps({"status": "FAIL", "errors": [msg]}, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL: {msg}", file=sys.stderr)
        return proc.returncode if proc.returncode != 0 else 1

    data = json.loads(payload_line)
    if "--json" in raw_argv:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        if data.get("mode") == "catalog":
            for n in data.get("nodes", []):
                ins = ", ".join(f"{s['name']}:{s['type']}" for s in n["inputs"][:6])
                outs = ", ".join(f"{s['name']}:{s['type']}" for s in n["outputs"][:4])
                print(f"{n['bl_idname']} ({n['label']}) | in=[{ins}] -> out=[{outs}]")
            print(f"CATALOG: {data.get('matched_count', 0)} node(s) in {data.get('domain')} (Blender {data.get('blender_version')})")
        else:
            if data.get("status") == "PASS":
                print(
                    f"PASS: {data.get('target_name')} "
                    f"({data.get('trees_checked', 0)} tree(s), {data.get('nodes_total', 0)} nodes, "
                    f"{data.get('links_total', 0)} valid links, {len(data.get('warnings') or [])} warning(s))"
                )
            else:
                print(f"FAIL: {data.get('target_name')} ({len(data.get('errors') or [])} error(s))")
                for e in data.get("errors") or []:
                    print(f"  ERROR: {e}")
                for w in data.get("warnings") or []:
                    print(f"  WARN: {w}")
    return 0 if data.get("status", "PASS") == "PASS" else (1 if ("--strict" in raw_argv or data.get("status") == "FAIL") else 0)


def _iter_all_subclasses(cls: type) -> set[type]:
    out: set[type] = set()
    stack = list(cls.__subclasses__())
    while stack:
        sub = stack.pop()
        if sub not in out:
            out.add(sub)
            stack.extend(sub.__subclasses__())
    return out


def _run_catalog_in_blender(args: argparse.Namespace) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    domain_map = {
        "geometry": ("GeometryNodeTree", ("GeometryNode", "FunctionNode")),
        "shader": ("ShaderNodeTree", ("ShaderNode",)),
        "compositor": ("CompositorNodeTree", ("CompositorNode",)),
    }
    tree_type, prefixes = domain_map[args.domain]
    kw = (args.search or "").strip().lower()

    candidate_names: list[str] = []
    for attr_name in dir(bpy.types):
        if not attr_name.startswith(prefixes) and attr_name not in ("NodeGroupInput", "NodeGroupOutput"):
            continue
        cls = getattr(bpy.types, attr_name, None)
        if not isinstance(cls, type) or not issubclass(cls, bpy.types.Node):
            continue
        if attr_name in ("GeometryNode", "FunctionNode", "ShaderNode", "CompositorNode", "GeometryNodeCustomGroup"):
            continue
        if kw and kw not in attr_name.lower():
            bl_label = str(getattr(cls, "bl_rna", None) and cls.bl_rna.name or "").lower()
            if kw not in bl_label:
                continue
        candidate_names.append(attr_name)

    candidate_names.sort()
    probe_tree = bpy.data.node_groups.new("__agy_node_catalog_probe__", tree_type)
    results: list[dict[str, Any]] = []
    try:
        for idname in candidate_names:
            try:
                node = probe_tree.nodes.new(idname)
            except Exception:
                continue
            inputs = [
                {"identifier": s.identifier, "name": s.name, "type": s.type}
                for s in node.inputs
                if getattr(s, "enabled", True)
            ]
            outputs = [
                {"identifier": s.identifier, "name": s.name, "type": s.type}
                for s in node.outputs
                if getattr(s, "enabled", True)
            ]
            enums: dict[str, list[str]] = {}
            for prop in node.bl_rna.properties:
                pid = prop.identifier
                if prop.type == "ENUM" and (pid in KEY_ENUM_PROPS or len(enums) < 4) and pid not in ("type", "bl_icon"):
                    enums[pid] = [it.identifier for it in prop.enum_items][:16]
            results.append({
                "bl_idname": idname,
                "label": node.bl_label or node.name,
                "inputs": inputs,
                "total_inputs_including_hidden": len(node.inputs),
                "outputs": outputs,
                "enums": enums,
            })
            probe_tree.nodes.remove(node)
            if len(results) >= max(1, args.limit):
                break
    finally:
        bpy.data.node_groups.remove(probe_tree)

    return {
        "status": "PASS",
        "mode": "catalog",
        "blender_version": bpy.app.version_string,
        "domain": args.domain,
        "search": args.search,
        "matched_count": len(results),
        "nodes": results,
    }


def _audit_single_tree(
    tree: Any,
    label: str,
    known_obj_attrs: set[str],
    strict_attrs: bool,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    nodes = list(tree.nodes)
    links = list(tree.links)
    non_layout_nodes = [n for n in nodes if n.bl_idname not in ("NodeFrame",)]

    if not non_layout_nodes:
        errors.append(f"[{label}] Node tree is empty (0 functional nodes)")
        return {"nodes": 0, "links": 0, "errors": errors, "warnings": warnings}

    invalid_links = 0
    adj_rev: dict[str, set[str]] = {n.name: set() for n in nodes}
    in_deg: dict[str, int] = {n.name: 0 for n in nodes}
    out_deg: dict[str, int] = {n.name: 0 for n in nodes}

    for lk in links:
        from_enabled = getattr(lk.from_socket, "enabled", True) and not getattr(lk.from_socket, "is_unavailable", False)
        to_enabled = getattr(lk.to_socket, "enabled", True) and not getattr(lk.to_socket, "is_unavailable", False)
        if not from_enabled or not to_enabled:
            invalid_links += 1
            errors.append(
                f"[{label}] Disabled/hidden socket link (set data_type/operation BEFORE linking): "
                f"{lk.from_node.name}.{lk.from_socket.name}(enabled={from_enabled}) -> "
                f"{lk.to_node.name}.{lk.to_socket.name}(enabled={to_enabled})"
            )
            continue
        if not getattr(lk, "is_valid", True):
            invalid_links += 1
            errors.append(
                f"[{label}] Invalid link: {lk.from_node.name}.{lk.from_socket.name} -> {lk.to_node.name}.{lk.to_socket.name}"
            )
            continue
        if getattr(lk, "is_muted", False):
            warnings.append(f"[{label}] Muted link between {lk.from_node.name} and {lk.to_node.name}")
        fn = lk.from_node.name
        tn = lk.to_node.name
        out_deg[fn] = out_deg.get(fn, 0) + 1
        in_deg[tn] = in_deg.get(tn, 0) + 1
        adj_rev.setdefault(tn, set()).add(fn)

    sink_types = {
        "NodeGroupOutput",
        "ShaderNodeOutputMaterial",
        "ShaderNodeOutputWorld",
        "ShaderNodeOutputLight",
        "CompositorNodeComposite",
        "CompositorNodeViewer",
        "GeometryNodeViewer",
    }
    sinks = [n for n in non_layout_nodes if n.bl_idname in sink_types and not getattr(n, "mute", False)]
    primary_sinks = [
        n for n in sinks if n.bl_idname not in ("CompositorNodeViewer", "GeometryNodeViewer")
    ] or sinks

    if not primary_sinks:
        errors.append(f"[{label}] Missing active output node (Group Output / Material Output / Composite)")
    else:
        connected_sinks = [s for s in primary_sinks if in_deg.get(s.name, 0) > 0]
        if not connected_sinks:
            errors.append(f"[{label}] Active output node '{primary_sinks[0].name}' has 0 incoming links")

    # Zone pairing validation & reachability bridge MUST run BEFORE backward reachability traversal
    is_geom_tree = getattr(tree, "bl_idname", "") == "GeometryNodeTree"
    if is_geom_tree:
        zone_input_types = {"GeometryNodeSimulationInput", "GeometryNodeRepeatInput"}
        zone_output_types = {"GeometryNodeSimulationOutput", "GeometryNodeRepeatOutput"}
        paired_output_names: set[str] = set()
        for n in non_layout_nodes:
            if n.bl_idname in zone_input_types:
                paired_out = getattr(n, "paired_output", None)
                if paired_out is None:
                    errors.append(
                        f"[{label}] Zone input '{n.name}' ({n.bl_idname}) has no paired output (call pair_with_output() before linking)"
                    )
                else:
                    paired_output_names.add(paired_out.name)
                    adj_rev.setdefault(paired_out.name, set()).add(n.name)
        for n in non_layout_nodes:
            if n.bl_idname in zone_output_types and n.name not in paired_output_names:
                errors.append(
                    f"[{label}] Zone output '{n.name}' ({n.bl_idname}) is not paired with any zone input"
                )

    # Backward reachability from all active sinks
    reachable: set[str] = set()
    stack = [s.name for s in sinks if in_deg.get(s.name, 0) > 0]
    while stack:
        curr = stack.pop()
        if curr in reachable:
            continue
        reachable.add(curr)
        for prev_n in adj_rev.get(curr, ()):
            if prev_n not in reachable:
                stack.append(prev_n)

    dead_nodes = [
        n.name
        for n in non_layout_nodes
        if n.name not in reachable and n.bl_idname not in sink_types and n.bl_idname != "NodeReroute"
    ]
    if dead_nodes:
        if not reachable:
            errors.append(f"[{label}] No nodes reach any output sink ({len(dead_nodes)} disconnected node(s))")
        else:
            warnings.append(
                f"[{label}] {len(dead_nodes)} dead/unconnected node(s) do not feed output: {', '.join(dead_nodes[:5])}"
            )

    explicit_stored_attrs: set[str] = set()
    # Named Attribute & Named Grid (Volume/SDF) consistency checks in Geometry Nodes
    if is_geom_tree:
        stored_attrs: set[str] = set(BUILTIN_GEOM_ATTRS) | set(known_obj_attrs)
        read_attrs: list[tuple[str, str]] = []
        stored_grids: set[str] = set()
        read_grids: list[tuple[str, str]] = []

        for n in non_layout_nodes:
            if n.bl_idname in ("GeometryNodeStoreNamedAttribute", "GeometryNodeRemoveNamedAttribute"):
                name_sock = next((s for s in n.inputs if s.name == "Name" or s.identifier == "Name"), None)
                if name_sock is not None and not name_sock.is_linked:
                    val = str(getattr(name_sock, "default_value", "") or "").strip()
                    if val:
                        stored_attrs.add(val)
                        explicit_stored_attrs.add(val)
            elif n.bl_idname == "GeometryNodeInputNamedAttribute":
                name_sock = next((s for s in n.inputs if s.name == "Name" or s.identifier == "Name"), None)
                if name_sock is not None and not name_sock.is_linked:
                    val = str(getattr(name_sock, "default_value", "") or "").strip()
                    if val:
                        read_attrs.append((n.name, val))
            elif n.bl_idname == "GeometryNodeStoreNamedGrid":
                name_sock = next((s for s in n.inputs if s.name == "Name" or s.identifier == "Name"), None)
                if name_sock is not None and not name_sock.is_linked:
                    val = str(getattr(name_sock, "default_value", "") or "").strip()
                    if val:
                        stored_grids.add(val)
            elif n.bl_idname in ("GeometryNodeGetNamedGrid", "GeometryNodeInputNamedGrid"):
                name_sock = next((s for s in n.inputs if s.name == "Name" or s.identifier == "Name"), None)
                if name_sock is not None and not name_sock.is_linked:
                    val = str(getattr(name_sock, "default_value", "") or "").strip()
                    if val:
                        read_grids.append((n.name, val))

        for n_name, attr_name in read_attrs:
            if attr_name not in stored_attrs:
                msg = f"[{label}] Node '{n_name}' reads Named Attribute '{attr_name}' which is neither built-in nor stored/present on mesh data"
                if strict_attrs:
                    errors.append(msg)
                else:
                    warnings.append(msg)

        for n_name, grid_name in read_grids:
            if grid_name not in stored_grids and grid_name not in known_obj_attrs:
                msg = f"[{label}] Node '{n_name}' reads Named Grid '{grid_name}' which is not stored by any Store Named Grid node in '{label}'"
                if strict_attrs:
                    errors.append(msg)
                else:
                    warnings.append(msg)

    return {
        "nodes": len(non_layout_nodes),
        "links": len(links) - invalid_links,
        "explicit_stored_attrs": explicit_stored_attrs,
        "errors": errors,
        "warnings": warnings,
    }


def _run_verify_in_blender(args: argparse.Namespace) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    target = Path(args.target).expanduser().resolve()
    if not target.is_file():
        return {
            "status": "FAIL",
            "mode": "verify",
            "target_name": target.name,
            "errors": [f"Target file not found: {target}"],
            "warnings": [],
        }

    errors: list[str] = []
    warnings: list[str] = []

    if target.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(target))
    elif target.suffix.lower() == ".py":
        # Remove default factory cube/material first only if script does not reset scene itself;
        # keep standard factory state so scripts expecting bpy.context.scene work seamlessly.
        default_mats = set(bpy.data.materials)
        try:
            runpy.run_path(str(target), run_name="__main__")
        except Exception as exc:
            return {
                "status": "FAIL",
                "mode": "verify",
                "target_name": target.name,
                "errors": [f"Builder script execution raised {type(exc).__name__}: {exc}"],
                "warnings": [],
            }
    else:
        default_mats = set()
        errors.append(f"Unsupported target extension '{target.suffix}' (expected .blend or .py)")

    known_obj_attrs: set[str] = set()
    for obj in bpy.data.objects:
        for vg in getattr(obj, "vertex_groups", []):
            known_obj_attrs.add(vg.name)
        data = getattr(obj, "data", None)
        if data is not None:
            for attr in getattr(data, "attributes", []):
                known_obj_attrs.add(attr.name)
            for uv in getattr(data, "uv_layers", []):
                known_obj_attrs.add(uv.name)
            for ca in getattr(data, "color_attributes", []):
                known_obj_attrs.add(ca.name)
        for mod in getattr(obj, "modifiers", []):
            if mod.type == "NODES" and getattr(mod, "node_group", None) is None:
                errors.append(f"Object '{obj.name}' has Geometry Nodes modifier '{mod.name}' with node_group=None")

    audited_trees: list[tuple[str, Any]] = []
    seen_ptrs: set[int] = set()

    for ng in bpy.data.node_groups:
        if ng.name.startswith("__agy_"):
            continue
        ptr = ng.as_pointer()
        if ptr not in seen_ptrs:
            seen_ptrs.add(ptr)
            audited_trees.append((f"{ng.bl_idname}:{ng.name}", ng))

    for mat in bpy.data.materials:
        if target.suffix.lower() == ".py" and mat.name == "Material" and mat.users == 0:
            continue
        nt = getattr(mat, "node_tree", None)
        if getattr(mat, "use_nodes", False) and nt is not None:
            ptr = nt.as_pointer()
            if ptr not in seen_ptrs:
                seen_ptrs.add(ptr)
                audited_trees.append((f"Material:{mat.name}", nt))

    for sc in bpy.data.scenes:
        comp_ng = getattr(sc, "compositing_node_group", None)
        if comp_ng is not None and comp_ng.as_pointer() not in seen_ptrs:
            seen_ptrs.add(comp_ng.as_pointer())
            audited_trees.append((f"SceneCompositor:{sc.name}", comp_ng))
        elif getattr(sc, "use_nodes", False) and getattr(sc, "node_tree", None) is not None:
            s_nt = sc.node_tree
            if s_nt.as_pointer() not in seen_ptrs:
                seen_ptrs.add(s_nt.as_pointer())
                audited_trees.append((f"SceneCompositor:{sc.name}", s_nt))

    if not audited_trees:
        errors.append("No Geometry, Shader, or Compositor node trees found to verify")

    total_nodes = 0
    total_links = 0
    all_explicit_stored_attrs: set[str] = set()
    for label, tree in audited_trees:
        res = _audit_single_tree(
            tree,
            label,
            known_obj_attrs,
            strict_attrs=args.strict_attrs,
        )
        total_nodes += res["nodes"]
        total_links += res["links"]
        all_explicit_stored_attrs.update(res.get("explicit_stored_attrs") or set())
        errors.extend(res["errors"])
        warnings.extend(res["warnings"])

    if getattr(args, "check_3dgs", False):
        present_3dgs = set(known_obj_attrs) | all_explicit_stored_attrs
        missing_3dgs = sorted(REQUIRED_3DGS_ATTRS - present_3dgs)
        if missing_3dgs:
            errors.append(
                f"3D Gaussian Splatting (--check-3dgs) missing required attributes on scene meshes/stores: {', '.join(missing_3dgs)}"
            )

    status = "PASS" if len(errors) == 0 else "FAIL"
    return {
        "status": status,
        "mode": "verify",
        "blender_version": bpy.app.version_string,
        "target_name": target.name,
        "trees_checked": len(audited_trees),
        "nodes_total": total_nodes,
        "links_total": total_links,
        "errors": errors,
        "warnings": warnings,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Blender 5.x Procedural Node Catalog & Graph Verifier")
    sub = p.add_subparsers(dest="command", required=True)

    p_cat = sub.add_parser("catalog", help="Query live Blender 5.x node socket identifiers and enum options")
    p_cat.add_argument("--domain", choices=["geometry", "shader", "compositor"], default="geometry")
    p_cat.add_argument("--search", default="", help="Substring filter on bl_idname or node label (e.g. 'sdf', 'grid', 'principled')")
    p_cat.add_argument("--limit", type=int, default=20)
    p_cat.add_argument("--json", action="store_true")

    p_ver = sub.add_parser("verify", help="Verify all Geometry, Shader & Compositor node trees in a .blend or .py builder")
    p_ver.add_argument("target", help="Path to .blend file or procedural .py builder script")
    p_ver.add_argument("--strict", action="store_true", help="Exit non-zero on any error")
    p_ver.add_argument("--strict-attrs", action="store_true", help="Treat unresolved Named Attribute / Named Grid reads as errors")
    p_ver.add_argument("--check-3dgs", action="store_true", help="Verify required Blender 5.3 3D Gaussian Splatting SH/opacity attributes")
    p_ver.add_argument("--json", action="store_true")
    return p


def main() -> int:
    in_blender = "bpy" in sys.modules
    if not in_blender:
        return _delegate_to_blender(sys.argv[1:])

    raw_args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = build_parser().parse_args(raw_args)
    if args.command == "catalog":
        out = _run_catalog_in_blender(args)
    else:
        out = _run_verify_in_blender(args)
    print(RESULT_MARKER + json.dumps(out, ensure_ascii=False), flush=True)
    return 0 if out.get("status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

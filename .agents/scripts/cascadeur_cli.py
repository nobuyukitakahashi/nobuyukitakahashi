#!/usr/bin/env python3
"""Zero-dependency CLI client for Cascadeur 2026.3+ local MCP / HTTP script server.

Connects to http://127.0.0.1:8765 (override via --url or CASCADEUR_MCP_URL) so
Antigravity can operate Cascadeur with 0 idle context tokens even when the
on-demand cascadeur-mcp-plugin is disabled.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = os.environ.get("CASCADEUR_MCP_URL", "http://127.0.0.1:8765").rstrip("/")
if DEFAULT_BASE_URL.endswith("/mcp"):
    DEFAULT_BASE_URL = DEFAULT_BASE_URL[:-4]

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def http_get_json(url: str, timeout: float = 10.0) -> dict[str, Any]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot reach Cascadeur server at {url}: {exc}. "
            "In Cascadeur, open a scene and run Scripts > MCP > Start script server."
        ) from exc


def mcp_request(
    base_url: str,
    method: str,
    params: dict[str, Any] | None = None,
    req_id: int = 1,
    timeout: float = 35.0,
) -> dict[str, Any]:
    endpoint = f"{base_url}/mcp"
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot reach Cascadeur MCP at {endpoint}: {exc}. "
            "In Cascadeur, open a scene and run Scripts > MCP > Start script server."
        ) from exc

    if "error" in data:
        raise RuntimeError(f"MCP JSON-RPC error: {json.dumps(data['error'], ensure_ascii=False)}")
    return data


def call_tool(
    base_url: str,
    name: str,
    arguments: dict[str, Any] | None = None,
    timeout: float = 35.0,
) -> dict[str, Any]:
    resp = mcp_request(
        base_url,
        "tools/call",
        {"name": name, "arguments": arguments or {}},
        timeout=timeout,
    )
    result = resp.get("result", {})
    is_error = bool(result.get("isError", False))
    text_parts = [
        item.get("text", "")
        for item in result.get("content", [])
        if isinstance(item, dict) and item.get("type") == "text"
    ]
    combined = "\n".join(text_parts).strip()
    parsed: Any = None
    if combined:
        try:
            parsed = json.loads(combined)
        except json.JSONDecodeError:
            parsed = {"raw_text": combined}
    else:
        parsed = {}

    if is_error or (isinstance(parsed, dict) and parsed.get("ok") is False):
        raise RuntimeError(
            f"Cascadeur tool '{name}' failed: {json.dumps(parsed, ensure_ascii=False)}"
        )
    return parsed if isinstance(parsed, dict) else {"result": parsed}


def cmd_health(args: argparse.Namespace) -> int:
    data = http_get_json(f"{args.url}/health", timeout=args.timeout)
    if args.strict:
        missing = [k for k in ("ok", "version", "pid", "server_version") if not data.get(k)]
        if data.get("ok") is not True or missing:
            raise RuntimeError(f"Health strict check failed (missing={missing}): {data}")
    summary = {
        "ok": data.get("ok"),
        "version": data.get("version"),
        "server_version": data.get("server_version"),
        "pid": data.get("pid"),
        "port": data.get("port"),
        "memory_mb": data.get("memory_mb"),
        "scenes": data.get("scenes"),
        "modal_dialog": data.get("modal_dialog"),
        "previous_crash": data.get("previous_crash"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_tools(args: argparse.Namespace) -> int:
    resp = mcp_request(args.url, "tools/list", {}, timeout=args.timeout)
    tools = [
        {"name": t.get("name"), "description": (t.get("description") or "").splitlines()[0]}
        for t in resp.get("result", {}).get("tools", [])
    ]
    print(json.dumps({"count": len(tools), "tools": tools}, ensure_ascii=False, indent=2))
    return 0


def cmd_resources(args: argparse.Namespace) -> int:
    resp = mcp_request(args.url, "resources/list", {}, timeout=args.timeout)
    resources = [
        {"uri": r.get("uri"), "name": r.get("name")}
        for r in resp.get("result", {}).get("resources", [])
    ]
    print(json.dumps({"count": len(resources), "resources": resources}, ensure_ascii=False, indent=2))
    return 0


def cmd_doc(args: argparse.Namespace) -> int:
    uri = args.name if args.name.startswith("cascadeur://") else f"cascadeur://docs/{args.name}"
    resp = mcp_request(args.url, "resources/read", {"uri": uri}, timeout=args.timeout)
    contents = resp.get("result", {}).get("contents", [])
    if not contents:
        raise RuntimeError(f"Empty resource for URI: {uri}")
    print(contents[0].get("text", ""))
    return 0


def cmd_scene_info(args: argparse.Namespace) -> int:
    res = call_tool(args.url, "scene_info", {}, timeout=args.timeout)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_open(args: argparse.Namespace) -> int:
    p = str(Path(args.path).resolve()).replace("\\", "/")
    res = call_tool(args.url, "open_scene", {"path": p}, timeout=args.timeout)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    p = str(Path(args.path).resolve()).replace("\\", "/")
    res = call_tool(args.url, "save_scene", {"path": p}, timeout=args.timeout)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    tool_args: dict[str, Any] = {}
    if args.discard:
        tool_args["discard"] = True
    if args.scene:
        tool_args["scene"] = args.scene
    res = call_tool(args.url, "close_scene", tool_args, timeout=args.timeout)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    if bool(args.code) == bool(args.file):
        raise RuntimeError("Specify exactly one of --code or --file.")
    code = args.code if args.code else Path(args.file).read_text(encoding="utf-8")
    tool_args: dict[str, Any] = {"code": code, "timeout": int(args.script_timeout)}
    if args.scene:
        tool_args["scene"] = args.scene
    res = call_tool(args.url, "run_script", tool_args, timeout=args.script_timeout + 10.0)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()
    out_posix = str(out_path).replace("\\", "/")

    # Use take_image_data callback + pure-Python PNG encoder so rendering works
    # reliably across all editions without external deps. Keep a strong reference
    # to the callback until execution finishes to prevent GC during async render.
    code = f"""
import csc, os, struct, sys, zlib

_cbs = getattr(sys, '_agy_cascadeur_render_cbs', None)
if _cbs is None:
    _cbs = []
    sys._agy_cascadeur_render_cbs = _cbs

def _make_cb(target_path):
    def _cb(data, w, h, d):
        try:
            raw_bytes = bytes(data)
            w, h = int(w), int(h)
            channels = len(raw_bytes) // (w * h) if (w * h) else 3
            def _chunk(ctype, payload):
                c = ctype + payload
                return struct.pack('>I', len(payload)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
            row_len = w * channels
            buf = bytearray()
            for y in range(h):
                buf.append(0)
                buf.extend(raw_bytes[y * row_len:(y + 1) * row_len])
            color_type = 6 if channels == 4 else (2 if channels == 3 else 0)
            ihdr = struct.pack('>IIBBBBB', w, h, 8, color_type, 0, 0, 0)
            png = b'\\x89PNG\\r\\n\\x1a\\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', zlib.compress(bytes(buf), 6)) + _chunk(b'IEND', b'')
            tmp_path = target_path + '.tmp'
            with open(tmp_path, 'wb') as f:
                f.write(png)
            os.replace(tmp_path, target_path)
        finally:
            try:
                _cbs.remove(_cb)
            except ValueError:
                pass
    return _cb

cb = _make_cb({out_posix!r})
_cbs.append(cb)
tool = app.get_tools_manager().get_tool('RenderToFile')
params = csc.tools.RenderParameters()
params.width = {int(args.width)}
params.height = {int(args.height)}
params.samples = {int(args.samples)}
tool.take_image_data(view, params, cb)
result = {{'requested': {out_posix!r}, 'width': params.width, 'height': params.height, 'samples': params.samples}}
"""
    call_tool(args.url, "run_script", {"code": code}, timeout=args.timeout)

    deadline = time.time() + float(args.wait)
    valid_size = 0
    while time.time() < deadline:
        if out_path.exists():
            sz = out_path.stat().st_size
            if sz > 128:
                with out_path.open("rb") as fh:
                    sig = fh.read(8)
                if sig == PNG_SIG:
                    valid_size = sz
                    break
        time.sleep(0.2)

    if valid_size == 0:
        raise RuntimeError(
            f"RenderToFile did not produce a valid PNG within {args.wait}s: {out_path}"
        )
    # Allow Cascadeur GUI thread one idle tick to finish post-callback cleanup
    time.sleep(0.35)
    print(
        json.dumps(
            {
                "ok": True,
                "output": str(out_path),
                "bytes": valid_size,
                "width": int(args.width),
                "height": int(args.height),
                "samples": int(args.samples),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_export_motion_json(args: argparse.Namespace) -> int:
    """Extract per-frame AutoPosing controller world positions to UTF-8 JSON.

    Works even on Cascadeur Free (no FBX export required) to feed trajectory
    curves (pelvis/root CoM, hands, feet, head) into Blender mascot-v8 drivers.
    """
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    code = f"""
import csc
b = view.animation_boundary()
start_f = {int(args.start)}
end_f = {int(args.end)}
if end_f < 0:
    end_f = int(b.last_frame)
if end_f < start_f:
    end_f = start_f

ed = app.get_tools_manager().get_tool('AutoPosingTool').editor(view)
ap_links = ps.get_scene_objects(with_behaviour='AutoPosingLink')

def get_oid(o):
    for attr in ('_CscWrapper__data', 'data', 'id', 'object_id'):
        if hasattr(o, attr):
            v = getattr(o, attr)
            if callable(v):
                try:
                    v = v()
                except Exception:
                    continue
            if v is not None:
                return v
    return None

targets = []
for o in ap_links:
    if not {bool(args.include_fingers)!r} and o.name.startswith('f_'):
        continue
    oid = get_oid(o)
    if oid is None:
        continue
    try:
        eid = ed.entity_id(oid)
        if eid is not None:
            targets.append((o.name, eid))
    except Exception:
        pass

frames_data = {{}}
for f in range(start_f, end_f + 1):
    fmap = {{}}
    for name, eid in targets:
        try:
            pos = csc.domain.get_entity_data(scene, eid, csc.domain.EntityDataType.Position, f)
            fmap[name] = [round(float(pos[0]), 4), round(float(pos[1]), 4), round(float(pos[2]), 4)]
        except Exception:
            pass
    frames_data[str(f)] = fmap

result = {{
    'scene': view.name(),
    'start_frame': start_f,
    'end_frame': end_f,
    'controller_count': len(targets),
    'controllers': [t[0] for t in targets],
    'frames': frames_data,
}}
"""
    res = call_tool(args.url, "run_script", {"code": code}, timeout=max(35.0, args.timeout))
    payload = res.get("result", {})
    if args.strict and (not isinstance(payload, dict) or payload.get("controller_count", 0) <= 0):
        raise RuntimeError(f"Strict motion export failed (0 controllers extracted): {payload}")
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "output": str(out_path),
                "scene": payload.get("scene"),
                "start_frame": payload.get("start_frame"),
                "end_frame": payload.get("end_frame"),
                "controller_count": payload.get("controller_count"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Cascadeur 2026.3+ local MCP/HTTP CLI")
    p.add_argument("--url", default=DEFAULT_BASE_URL, help="Base URL (default: http://127.0.0.1:8765)")
    p.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds")

    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("health", help="Check /health endpoint")
    sp.add_argument("--strict", action="store_true", help="Fail if required health fields are missing")
    sp.set_defaults(func=cmd_health)

    sp = sub.add_parser("tools", help="List MCP tools")
    sp.set_defaults(func=cmd_tools)

    sp = sub.add_parser("resources", help="List MCP doc resources")
    sp.set_defaults(func=cmd_resources)

    sp = sub.add_parser("doc", help="Read a Cascadeur MCP doc (e.g. guide, operations, traps)")
    sp.add_argument("name", help="Document name or cascadeur://docs/... URI")
    sp.set_defaults(func=cmd_doc)

    sp = sub.add_parser("scene-info", help="Show open scenes and status")
    sp.set_defaults(func=cmd_scene_info)

    sp = sub.add_parser("open", help="Open a .casc or .partscasc file")
    sp.add_argument("path", help="Path to .casc file")
    sp.set_defaults(func=cmd_open)

    sp = sub.add_parser("save", help="Save current scene to path")
    sp.add_argument("path", help="Output .casc path")
    sp.set_defaults(func=cmd_save)

    sp = sub.add_parser("close", help="Close active or named scene tab")
    sp.add_argument("--discard", action="store_true", help="Discard unsaved changes without prompting")
    sp.add_argument("--scene", default="", help="Optional tab name to close")
    sp.set_defaults(func=cmd_close)

    sp = sub.add_parser("run", help="Run Python code inside Cascadeur GUI thread")
    sp.add_argument("--code", default="", help="Inline Python code")
    sp.add_argument("--file", default="", help="Path to Python script file")
    sp.add_argument("--scene", default="", help="Optional target scene tab name")
    sp.add_argument("--script-timeout", type=int, default=30, help="Script execution timeout")
    sp.set_defaults(func=cmd_run)

    sp = sub.add_parser("render", help="Render viewport to PNG via RenderToFile")
    sp.add_argument("output", help="Output PNG path")
    sp.add_argument("--width", type=int, default=768)
    sp.add_argument("--height", type=int, default=512)
    sp.add_argument("--samples", type=int, default=4)
    sp.add_argument("--wait", type=float, default=20.0, help="Max seconds to wait for PNG write")
    sp.add_argument("--strict", action="store_true")
    sp.set_defaults(func=cmd_render)

    sp = sub.add_parser("export-motion-json", help="Extract AutoPosing controller trajectories to JSON")
    sp.add_argument("output", help="Output JSON path")
    sp.add_argument("--start", type=int, default=0)
    sp.add_argument("--end", type=int, default=-1, help="-1 uses scene animation boundary last_frame")
    sp.add_argument("--include-fingers", action="store_true", help="Include f_* finger controllers")
    sp.add_argument("--strict", action="store_true", help="Fail if 0 controllers extracted")
    sp.set_defaults(func=cmd_export_motion_json)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        sys.stderr.write(f"[ERROR] {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

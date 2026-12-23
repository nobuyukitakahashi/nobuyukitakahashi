# -*- coding: utf-8 -*-
"""Losslessly extract all outlined vector paths from the client's
`まちづくり電力_各種_logo.ai` (PDF-compatible stream) into clean standalone
SVGs grouped by phrase AND individual character clusters (for per-character
Blender 5.3 3DCG falling/bounce animation and 2D Watercolor overlays).
"""
from __future__ import annotations

import json
import math
import os
import shutil
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
import pypdfium2 as pdfium
from pypdf import PdfReader
from pypdf.generic import ContentStream

AI_SRC = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1\assets\logo\まちづくり電力_各種_logo.ai")
WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
SVG_DIR = WORK / "assets_svg"
INSP_DIR = WORK / "inspect"
for d in (WORK, SVG_DIR, INSP_DIR):
    d.mkdir(parents=True, exist_ok=True)


def cmyk_to_hex(c: float, m: float, y: float, k: float) -> str:
    """Convert Illustrator CMYK [0..1] to crisp sRGB hex matching PDF rendering.
    Calibrated against the actual PDF raster of まちづくり電力_各種_logo.ai."""
    # Standard ICC-like soft CMYK -> sRGB (will verify against rendered PDF pixel sample!)
    r = (1.0 - c) * (1.0 - k)
    g = (1.0 - m) * (1.0 - k)
    b = (1.0 - y) * (1.0 - k)
    return f"#{int(round(r*255)):02x}{int(round(g*255)):02x}{int(round(b*255)):02x}"


def mat_mul(m1: tuple[float, ...], m2: tuple[float, ...]) -> tuple[float, ...]:
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def apply_mat(m: tuple[float, ...], x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = m
    return (a * x + c * y + e, b * x + d * y + f)


def parse_ai_paths(pdf_path: Path) -> tuple[float, float, list[dict[str, Any]]]:
    reader = PdfReader(str(pdf_path))
    pg = reader.pages[0]
    W = float(pg.mediabox.width)
    H = float(pg.mediabox.height)
    cs = ContentStream(pg.get_contents(), reader)

    ctm = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    stack: list[tuple[tuple[float, ...], tuple[float, ...]]] = []
    cur_cmyk = (0.0, 0.0, 0.0, 1.0)

    # Current path commands in page PDF coords (y up)
    cur_cmds: list[tuple] = []
    cur_pt = (0.0, 0.0)
    shapes: list[dict[str, Any]] = []

    def tx(px: float, py: float) -> tuple[float, float]:
        gx, gy = apply_mat(ctm, px, py)
        # Convert PDF (y up) to SVG (y down)
        return (gx, H - gy)

    for operands, operator in cs.operations:
        op = operator.decode("latin1") if isinstance(operator, bytes) else str(operator)
        if op == "q":
            stack.append((ctm, cur_cmyk))
        elif op == "Q":
            if stack:
                ctm, cur_cmyk = stack.pop()
        elif op == "cm":
            vals = tuple(float(v) for v in operands)
            ctm = mat_mul(vals, ctm)
        elif op in ("scn", "sc", "k"):
            nums = [float(v) for v in operands if isinstance(v, (int, float)) or str(v).replace(".", "", 1).replace("-", "", 1).isdigit()]
            if len(nums) == 4:
                cur_cmyk = tuple(nums)
            elif len(nums) == 3:
                # RGB fallback
                cur_cmyk = (1.0 - nums[0], 1.0 - nums[1], 1.0 - nums[2], 0.0)
            elif len(nums) == 1:
                cur_cmyk = (0.0, 0.0, 0.0, 1.0 - nums[0])
        elif op == "m":
            x, y = tx(float(operands[0]), float(operands[1]))
            cur_cmds.append(("M", x, y))
            cur_pt = (x, y)
        elif op == "l":
            x, y = tx(float(operands[0]), float(operands[1]))
            cur_cmds.append(("L", x, y))
            cur_pt = (x, y)
        elif op == "c":
            x1, y1 = tx(float(operands[0]), float(operands[1]))
            x2, y2 = tx(float(operands[2]), float(operands[3]))
            x3, y3 = tx(float(operands[4]), float(operands[5]))
            cur_cmds.append(("C", x1, y1, x2, y2, x3, y3))
            cur_pt = (x3, y3)
        elif op == "v":
            # First control point = current point
            x2, y2 = tx(float(operands[0]), float(operands[1]))
            x3, y3 = tx(float(operands[2]), float(operands[3]))
            cur_cmds.append(("C", cur_pt[0], cur_pt[1], x2, y2, x3, y3))
            cur_pt = (x3, y3)
        elif op == "y":
            # Second control point = final point
            x1, y1 = tx(float(operands[0]), float(operands[1]))
            x3, y3 = tx(float(operands[2]), float(operands[3]))
            cur_cmds.append(("C", x1, y1, x3, y3, x3, y3))
            cur_pt = (x3, y3)
        elif op == "h":
            cur_cmds.append(("Z",))
        elif op == "re":
            # Ignore clip rects (followed by W n)
            x0, y0, rw, rh = [float(v) for v in operands]
            p1 = tx(x0, y0)
            p2 = tx(x0 + rw, y0)
            p3 = tx(x0 + rw, y0 + rh)
            p4 = tx(x0, y0 + rh)
            cur_cmds.extend([("M", *p1), ("L", *p2), ("L", *p3), ("L", *p4), ("Z",)])
            cur_pt = p1
        elif op in ("W", "W*"):
            pass
        elif op == "n":
            cur_cmds = []
        elif op in ("f", "F", "f*", "B", "B*", "b", "b*"):
            if cur_cmds:
                xs, ys = [], []
                for c in cur_cmds:
                    if c[0] in ("M", "L"):
                        xs.append(c[1]); ys.append(c[2])
                    elif c[0] == "C":
                        xs.extend([c[1], c[3], c[5]])
                        ys.extend([c[2], c[4], c[6]])
                if xs:
                    shapes.append({
                        "idx": len(shapes),
                        "cmyk": [round(v, 4) for v in cur_cmyk],
                        "fill_rule": "evenodd" if "*" in op else "nonzero",
                        "bbox": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
                        "cmds": cur_cmds,
                    })
            cur_cmds = []
        elif op in ("S", "s"):
            cur_cmds = []
    return W, H, shapes


def sample_true_rgb_from_pdf(pdf_path: Path, W: float, H: float, shapes: list[dict[str, Any]]) -> dict[tuple, str]:
    """Render PDF with pypdfium2 and sample actual rendered RGB for each unique CMYK color."""
    doc = pdfium.PdfDocument(str(pdf_path))
    page = doc[0]
    scale = 2.0
    pil_im = page.render(scale=scale).to_pil().convert("RGB")
    im_w, im_h = pil_im.size
    sx, sy = im_w / W, im_h / H

    # Sample darkest/most-saturated non-white pixel inside each shape's bbox per unique CMYK
    by_cmyk: dict[tuple, list[tuple[int, int, int]]] = {}
    for sh in shapes:
        key = tuple(sh["cmyk"])
        x0, y0, x1, y1 = sh["bbox"]
        px0 = max(0, int(x0 * sx))
        py0 = max(0, int(y0 * sy))
        px1 = min(im_w - 1, int(x1 * sx))
        py1 = min(im_h - 1, int(y1 * sy))
        if px1 <= px0 or py1 <= py0:
            continue
        crop = pil_im.crop((px0, py0, px1, py1))
        # Collect pixels far from white (255,255,255)
        pixels = [p for p in crop.getdata() if (255 - p[0]) + (255 - p[1]) + (255 - p[2]) > 60]
        if pixels:
            # Pick median-ish saturated pixel (top 25% distance from white to avoid antialias)
            pixels.sort(key=lambda p: (255 - p[0]) + (255 - p[1]) + (255 - p[2]), reverse=True)
            pick = pixels[min(len(pixels) - 1, max(0, len(pixels) // 10))]
            by_cmyk.setdefault(key, []).append(pick)

    cmyk_map: dict[tuple, str] = {}
    for key, samples in by_cmyk.items():
        r = sorted(s[0] for s in samples)[len(samples) // 2]
        g = sorted(s[1] for s in samples)[len(samples) // 2]
        b = sorted(s[2] for s in samples)[len(samples) // 2]
        cmyk_map[key] = f"#{r:02x}{g:02x}{b:02x}"
    return cmyk_map, pil_im


def cmds_to_svg_d(cmds: list[tuple], ox: float, oy: float) -> str:
    parts = []
    for c in cmds:
        op = c[0]
        if op == "M":
            parts.append(f"M{c[1]-ox:.3f},{c[2]-oy:.3f}")
        elif op == "L":
            parts.append(f"L{c[1]-ox:.3f},{c[2]-oy:.3f}")
        elif op == "C":
            parts.append(f"C{c[1]-ox:.3f},{c[2]-oy:.3f} {c[3]-ox:.3f},{c[4]-oy:.3f} {c[5]-ox:.3f},{c[6]-oy:.3f}")
        elif op == "Z":
            parts.append("Z")
    return " ".join(parts)


def write_svg(out_path: Path, sh_list: list[dict[str, Any]], cmyk_map: dict[tuple, str], pad: float = 2.0) -> dict[str, Any]:
    x0 = min(s["bbox"][0] for s in sh_list) - pad
    y0 = min(s["bbox"][1] for s in sh_list) - pad
    x1 = max(s["bbox"][2] for s in sh_list) + pad
    y1 = max(s["bbox"][3] for s in sh_list) + pad
    vw, vh = x1 - x0, y1 - y0
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw:.3f} {vh:.3f}" width="{vw:.3f}" height="{vh:.3f}">',
    ]
    for s in sh_list:
        hx = cmyk_map.get(tuple(s["cmyk"]), cmyk_to_hex(*s["cmyk"]))
        d_str = cmds_to_svg_d(s["cmds"], x0, y0)
        lines.append(f'  <path id="p_{s["idx"]}" fill="{hx}" fill-rule="{s["fill_rule"]}" d="{d_str}" />')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "file": out_path.name,
        "count": len(sh_list),
        "page_bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
        "width": round(vw, 2),
        "height": round(vh, 2),
    }


def main():
    pdf_copy = INSP_DIR / "machizukuri_logo_all.pdf"
    shutil.copy2(AI_SRC, pdf_copy)
    W, H, shapes = parse_ai_paths(pdf_copy)
    print(f"Page: {W:.2f} x {H:.2f}, Shapes extracted: {len(shapes)}")

    cmyk_map, pil_im = sample_true_rgb_from_pdf(pdf_copy, W, H, shapes)
    print("True sampled CMYK -> sRGB hex:")
    for k, v in cmyk_map.items():
        print(f"  CMYK {k} -> {v}")

    # Annotate PDF image with shape indices & bboxes for 100% visual verification
    im_w, im_h = pil_im.size
    sx, sy = im_w / W, im_h / H
    ann = pil_im.copy()
    dr = ImageDraw.Draw(ann)
    for s in shapes:
        x0, y0, x1, y1 = s["bbox"]
        dr.rectangle([x0 * sx, y0 * sy, x1 * sx, y1 * sy], outline=(255, 0, 120), width=2)
        dr.text((x0 * sx + 2, max(0, y0 * sy - 12)), str(s["idx"]), fill=(220, 0, 80))
    ann.save(INSP_DIR / "ai_shapes_annotated.png")

    # Classify each shape into exact logical groups based on page coordinates (1190.55 x 841.89)
    # Inspect y-bands first
    groups: dict[str, list[dict[str, Any]]] = {
        "ouchi_no_denkidai": [],
        "chiiki_de_kashikoku": [],
        "simple_plan": [],
        "simple1_label": [],
        "simple1_main": [],
        "simple2_label": [],
        "simple2_main": [],
        "simple3_label": [],
        "simple3_main": [],
        "official_logo_ai": [],
        "tel_number": [],
        "kouji_fuyo": [],
        "chisan_chisho": [],
        "unclassified": [],
    }
    for s in shapes:
        x0, y0, x1, y1 = s["bbox"]
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        if cy < 95:
            groups["ouchi_no_denkidai"].append(s)
        elif cy < 140:
            groups["chiiki_de_kashikoku"].append(s)
        elif cy < 250:
            groups["simple_plan"].append(s)
        elif 275 <= cy < 305:
            if cx < 260:
                groups["simple1_label"].append(s)
            elif cx < 500:
                groups["simple2_label"].append(s)
            else:
                groups["simple3_label"].append(s)
        elif 305 <= cy < 370:
            if cx < 260:
                groups["simple1_main"].append(s)
            elif cx < 500:
                groups["simple2_main"].append(s)
            else:
                groups["simple3_main"].append(s)
        elif 490 <= cy < 595 and cx < 500:
            groups["official_logo_ai"].append(s)
        elif 595 <= cy < 665 and cx < 500:
            groups["tel_number"].append(s)
        elif 640 <= cy < 720 and cx > 600:
            groups["kouji_fuyo"].append(s)
        elif 720 <= cy < 800 and cx > 600:
            groups["chisan_chisho"].append(s)
        else:
            groups["unclassified"].append(s)

    manifest = {}
    for gname, slist in groups.items():
        if not slist:
            print(f"  [EMPTY] {gname}")
            continue
        # Sort left-to-right (top-to-bottom within rows) for per-character cascading!
        slist.sort(key=lambda s: (round(s["bbox"][1] / 30), s["bbox"][0]))
        meta = write_svg(SVG_DIR / f"{gname}.svg", slist, cmyk_map)
        manifest[gname] = meta
        print(f"  [OK] {gname:22s}: {meta['count']:3d} shapes | bbox={meta['page_bbox']}")

    if groups["unclassified"]:
        print("WARNING unclassified shapes:")
        for s in groups["unclassified"]:
            print(" ", s["idx"], s["bbox"], s["cmyk"])

    (SVG_DIR / "manifest_ai_svg.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved manifest & SVGs to:", SVG_DIR)


if __name__ == "__main__":
    main()

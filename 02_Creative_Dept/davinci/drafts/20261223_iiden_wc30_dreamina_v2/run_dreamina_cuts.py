# -*- coding: utf-8 -*-
"""Upload Cut 2-6 Start/End keyframes to Dreamina canvas, create video nodes, quote credits,
optionally run generation and download outputs.
"""
import argparse
import json
import os
import subprocess
import sys

DC = r"C:\Users\nobuy\.local\bin\dreamina-canvas.exe"
PROJECT_ID = "36ae0e26-7b95-4481-9a9e-d1aa1437a0bc"
BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2"
KF_DIR = os.path.join(BASE, "keyframes")
CLIP_DIR = os.path.join(BASE, "clips")
STATE_PATH = os.path.join(BASE, "dreamina_state.json")
os.makedirs(CLIP_DIR, exist_ok=True)

STYLE_TAIL = (
    "Strictly preserve the exact hand-drawn transparent watercolor storybook illustration style, "
    "fine sepia ink outlines, soft translucent pigments, and uniform textured warm-white watercolor paper background. "
    "Locked-off static tripod shot, zero camera pan, zero zoom, zero tilt. "
    "No embedded text, no numbers, no letters, no logo, no watermark, clean frame."
)

CUTS = [
    {
        "cut": 2,
        "duration": 5,
        "title": "plan1_cut02_watercolor_5s_v2",
        "start_file": "cut2_start_1920x1080.png",
        "end_file": "cut2_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-1.0s] The smiling mother in the orange apron points softly toward the floating bright green cube and crumbling gray fragments; the young girl raises both arms joyfully. "
            "[1.0-3.2s] The gray jagged stone fragments rapidly break apart into tiny fading watercolor puffs and completely vanish into the white paper; meanwhile the solid green cube floats down smoothly in a gentle arc and lands solidly on the ground right between them with one soft bounce. "
            "[3.2-4.2s] The mother opens her right arm warmly in a presenting gesture while both characters smile brightly with subtle hair and clothing bounce. "
            "[4.2-5.0s] Smoothly settle and hold still in the exact pose and composition of the last frame with the green cube resting cleanly on the ground. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 3,
        "duration": 6,
        "title": "plan1_cut03_watercolor_6s_v2",
        "start_file": "cut3_start_1920x1080.png",
        "end_file": "cut3_end_1920x1080.png",
        "prompt": (
            "[0.0-6.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-1.0s] The mother and young girl stand clapping softly on the left looking happy. On the right, the gray curved stair platform has no green extension bar yet, and all three light bulbs above it are unlit pale gray with zero glow. "
            "[1.0-3.8s] A translucent green watercolor band smoothly grows and sweeps horizontally to the right across the top of the stairs. As the green band passes beneath each bulb, the three light bulbs light up ONE BY ONE from left to right: first bulb blooms warm golden-yellow at ~1.8s, second bulb blooms at ~2.6s, third bulb blooms at ~3.4s, each expanding a soft radiating golden watercolor halo and tiny painted sparkles. "
            "[3.8-4.8s] Simultaneously the mother and girl smile even more brightly, gently nodding and lifting slightly on their toes in quiet delight while the three golden bulbs shine steadily. "
            "[4.8-6.0s] Hold firmly in the exact state of the last frame with the full green horizontal bar and all three golden glowing bulbs with soft halos. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 4,
        "duration": 5,
        "title": "plan1_cut04_watercolor_5s_v2",
        "start_file": "cut4_start_1920x1080.png",
        "end_file": "cut4_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-1.0s] The mother bends down slightly smiling warmly while the girl stands grounded on the right looking excited to jump. On the far left, the circular watercolor meter dial has its needle pointing down-left in the low position with a quiet pale aqua ring. "
            "[1.0-3.2s] Smooth energetic motion: the circular meter needle smoothly sweeps clockwise from down-left all the way up to the top-right position as soft aqua watercolor ripples and tiny teal sparkles blossom around the dial. At the same time, the girl bends her knees briefly and springs HIGH upward into the air with flying ponytails while both the mother and girl raise their inner hands upward for a joyful high-five! "
            "[3.2-4.2s] Their hands meet in a crisp bright high-five burst with warm golden star sparkles radiating right at palm contact, while the girl floats happily at the peak of her jump. "
            "[4.2-5.0s] Hold smoothly into the exact joyful mid-air high-five composition and high meter needle position of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 5,
        "duration": 4,
        "title": "plan1_cut05_watercolor_4s_v2",
        "start_file": "cut5_start_1920x1080.png",
        "end_file": "cut5_end_1920x1080.png",
        "prompt": (
            "[0.0-4.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-0.8s] The mother holds a white bill paper and smartphone smiling kindly while the girl holds up a magnifying glass. Between them above, the green checkmark badge starts very small and faint with zero sparkles. "
            "[0.8-2.6s] The green scalloped checkmark badge rapidly scales up smoothly to full bold size (nearly 3x larger) with a lively soft pop bounce, becoming crisp vibrant green, while golden watercolor rays and tiny star sparkles burst outward radially around it. The girl lifts her magnifying glass slightly higher and widens her smile with a happy blink; the mother nods warmly holding her phone. "
            "[2.6-4.0s] The large bright green checkmark badge and surrounding golden sparkles settle cleanly and hold still in the exact size and position of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 6,
        "duration": 5,
        "title": "plan1_cut06_watercolor_5s_v2",
        "start_file": "cut6_start_1920x1080.png",
        "end_file": "cut6_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "Keep the entire right half of the frame completely clean blank warm-white watercolor paper with zero objects, zero marks, and zero sparkles (reserved for end-card logo). "
            "[0.0-4.2s] On the left side, the smiling mother in the orange apron and her joyful daughter wave cheerfully at the viewer: BOTH raised hands clearly wave side-to-side smoothly through 3 distinct rhythmic arcs (left-right-left-right), their heads tilt softly with warm happy smiles, both blink naturally once, and their bodies sway gently with cheerful storybook warmth while keeping their feet firmly planted in place. "
            "[4.2-5.0s] Their raised waving hands ease gently to rest in the exact smiling waving pose of the last frame. "
            + STYLE_TAIL
        ),
    },
]


def run_dc(args, timeout=900):
    cmd = [DC] + args + ["--format", "json"]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"dreamina-canvas failed ({p.returncode}): {' '.join(args)}\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
    return json.loads(p.stdout)


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"project_id": PROJECT_ID, "uploads": {}, "nodes": {}}


def save_state(st):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def cmd_prepare():
    st = load_state()
    for c in CUTS:
        key = str(c["cut"])
        for role in ("start", "end"):
            fname = c[f"{role}_file"]
            if fname in st["uploads"]:
                print(f"[skip upload] {fname} -> {st['uploads'][fname]['nodeId']}")
                continue
            fpath = os.path.join(KF_DIR, fname)
            print(f"[upload] {fname} ...")
            res = run_dc([
                "resource", "upload",
                "--project-id", PROJECT_ID,
                "--file", fpath,
                "--name", f"wc30_cut{key}_{role}_v2",
                "--as-node",
            ])
            node_id = res["data"]["nodeId"]
            resource_id = res["data"].get("resourceId", "")
            st["uploads"][fname] = {"nodeId": node_id, "resourceId": resource_id}
            save_state(st)
            print(f"  -> nodeId={node_id}")

        if key in st["nodes"]:
            print(f"[skip node] cut {key} -> {st['nodes'][key]['nodeId']}")
            continue
        start_nid = st["uploads"][c["start_file"]]["nodeId"]
        end_nid = st["uploads"][c["end_file"]]["nodeId"]
        prompt = c["prompt"].replace("{START}", start_nid).replace("{END}", end_nid)
        print(f"[create video node] cut {key} ({c['duration']}s) ...")
        res = run_dc([
            "node", "create", "video",
            "--project-id", PROJECT_ID,
            "--title", c["title"],
            "--mode", "first_last_frame",
            "--model", "seedance_2.6_flash",
            "--ratio", "16:9",
            "--resolution", "1080p",
            "--duration", str(c["duration"]),
            "--count", "1",
            "--ref", f"node:{start_nid}",
            "--ref", f"node:{end_nid}",
            "--prompt", prompt,
        ])
        vnid = (
            res["data"].get("nodeId")
            or (res["data"].get("node") or {}).get("nodeId")
            or ((res["data"].get("nodes") or [{}])[0] if isinstance(res["data"].get("nodes"), list) else {}).get("nodeId")
        )
        if not vnid:
            import re
            m = re.search(r'"nodeId"\s*:\s*"(node_[^"]+)"', json.dumps(res))
            vnid = m.group(1) if m else ""
        if not vnid:
            raise RuntimeError(f"Could not extract nodeId from create video response: {json.dumps(res)[:600]}")
        st["nodes"][key] = {"nodeId": vnid, "duration": c["duration"], "title": c["title"], "status": "draft"}
        save_state(st)
        print(f"  -> video nodeId={vnid}")

    # Quote all newly created draft nodes
    node_ids = [st["nodes"][str(c["cut"])]["nodeId"] for c in CUTS]
    print("[quote] checking credit estimates for:", node_ids)
    q = run_dc(["node", "quote", "--project-id", PROJECT_ID] + sum([["--node-id", nid] for nid in node_ids], []))
    print(json.dumps(q, ensure_ascii=False, indent=2))
    st["last_quote"] = q
    save_state(st)


def cmd_run(cut_nums=None, ceiling_per_cut=1000):
    st = load_state()
    targets = CUTS if not cut_nums else [c for c in CUTS if c["cut"] in cut_nums]
    pending = [
        c for c in targets
        if not (st["nodes"][str(c["cut"])].get("status") == "success" and os.path.exists(st["nodes"][str(c["cut"])].get("raw_path", "")))
    ]
    if not pending:
        print("[skip run] all target cuts already done")
        return
    node_ids = [st["nodes"][str(c["cut"])]["nodeId"] for c in pending]
    id_flags = sum([["--node-id", nid] for nid in node_ids], [])
    ceiling = max(ceiling_per_cut, 250 * len(pending))
    print(f"[confirm] approving credit ceiling {ceiling} for nodes:", node_ids)
    conf = run_dc(["node", "confirm", "--project-id", PROJECT_ID] + id_flags + ["--credit-ceiling", str(ceiling), "--yes"])
    token = (
        conf["data"].get("creditConfirmationToken")
        or conf["data"].get("token")
        or conf["data"].get("creditToken")
    )
    if not token:
        raise RuntimeError(f"Could not extract creditConfirmationToken: {json.dumps(conf)[:600]}")
    print("[run batch] submitting and waiting for", len(node_ids), "nodes ...")
    res = run_dc(
        ["node", "run", "--project-id", PROJECT_ID] + id_flags + [
            "--credit-token", token,
            "--yes",
            "--wait",
            "--interval", "10s",
            "--timeout", "15m",
        ],
        timeout=960,
    )
    st["last_batch_run"] = res.get("data", {})
    for c in pending:
        st["nodes"][str(c["cut"])]["status"] = "success"
    save_state(st)
    print("[run batch] completed!")


def cmd_download():
    st = load_state()
    for c in CUTS:
        key = str(c["cut"])
        info = st["nodes"][key]
        vnid = info["nodeId"]
        out_raw = os.path.join(CLIP_DIR, f"dreamina_cut{key}_v2_raw.mp4")
        if os.path.exists(out_raw) and os.path.getsize(out_raw) > 100000:
            print(f"[skip dl] {out_raw}")
            info["raw_path"] = out_raw
            save_state(st)
            continue
        show = run_dc(["node", "show", "--project-id", PROJECT_ID, "--node-id", vnid])
        node_obj = show["data"]["nodes"][0]["node"]
        rid = node_obj.get("currentResourceId") or node_obj["resources"][0]["resourceId"]
        print(f"[download] cut {key} resourceId={rid} -> {out_raw}")
        import shutil, tempfile
        tmp_dl = os.path.join(tempfile.gettempdir(), f"dreamina_cut{key}_v2_raw.mp4")
        if os.path.exists(tmp_dl):
            os.remove(tmp_dl)
        run_dc(["resource", "download", rid, "--project-id", PROJECT_ID, "--output", tmp_dl])
        shutil.move(tmp_dl, out_raw)
        info["resourceId"] = rid
        info["raw_path"] = out_raw
        save_state(st)
        print(f"  -> saved {os.path.getsize(out_raw)} bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["prepare", "run", "download", "all"])
    ap.add_argument("--cuts", type=str, default="", help="Comma-separated cut numbers, e.g. 2,3")
    ap.add_argument("--ceiling", type=int, default=300)
    args = ap.parse_args()
    cut_nums = [int(x) for x in args.cuts.split(",") if x.strip()] if args.cuts else None
    if args.action == "prepare":
        cmd_prepare()
    elif args.action == "run":
        cmd_run(cut_nums, args.ceiling)
    elif args.action == "download":
        cmd_download()
    elif args.action == "all":
        cmd_prepare()
        cmd_run(cut_nums, args.ceiling)
        cmd_download()

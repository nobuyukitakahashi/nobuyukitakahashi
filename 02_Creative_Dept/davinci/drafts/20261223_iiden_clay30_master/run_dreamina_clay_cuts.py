# -*- coding: utf-8 -*-
"""Upload Clay Cuts 2-6 Start/End keyframes to Dreamina canvas, create video nodes,
quote credits, run generation, and download raw output clips.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

DC = r"C:\Users\nobuy\.local\bin\dreamina-canvas.exe"
PROJECT_ID = "36ae0e26-7b95-4481-9a9e-d1aa1437a0bc"
BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master"
KF_DIR = os.path.join(BASE, "keyframes")
CLIP_DIR = os.path.join(BASE, "clips")
STATE_PATH = os.path.join(BASE, "dreamina_clay_state.json")
os.makedirs(CLIP_DIR, exist_ok=True)

STYLE_TAIL = (
    "Charming handcrafted stop-motion paper-clay diorama animation, strictly locked-off static tripod camera, "
    "zero camera pan, zero zoom, zero tilt, preserving exact studio background colors, floor plane, lighting, "
    "matte paper-clay textures with subtle hand-molded fingerprints, and exact figure designs and positions. "
    "Subtle authentic stop-motion feel (smooth fluid motion with crisp clay tactility), zero morphing of faces or clothes, "
    "no embedded extra text, no numbers, no letters, no logo, no watermark, clean frame."
)

CUTS = [
    {
        "cut": 2,
        "duration": 5,
        "title": "plan2_cut02_clay_5s_v1",
        "start_file": "cut2_clay_start_1920x1080.png",
        "end_file": "cut2_clay_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-0.8s] The yellow matte paper-clay hot air balloon hovers low right above the solar-paneled house roof, "
            "held down by a small dark gray clay weight hanging on a string. The sky is completely clean pale blue with zero clouds and zero stars; "
            "the house interior windows are soft and dim. "
            "[0.8-1.6s] The dark gray clay weight gently detaches and pops away into nothingness, and the yellow balloon gives a playful light upward bob as it breaks free. "
            "[1.6-3.4s] The yellow clay balloon rises smoothly straight UP into the upper-left blue sky! "
            "As it ascends, the house interior windows warmly light up golden-yellow from the lower floor to the upper rooms, "
            "and puffy white paper-clay clouds along with tiny yellow and light-blue clay stars playfully pop outward around the balloon. "
            "[3.4-4.3s] Near the porch, the mother and little girl look joyfully toward the rising balloon and give gentle happy waves while the balloon, clouds, and stars float softly with delicate bounce. "
            "[4.3-5.0s] Everything settles smoothly into the exact final position, warm house lighting, clouds, stars, and composition of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 3,
        "duration": 6,
        "title": "plan2_cut03_clay_6s_v1",
        "start_file": "cut3_clay_start_1920x1080.png",
        "end_file": "cut3_clay_end_1920x1080.png",
        "prompt": (
            "[0.0-6.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-0.9s] On the left, three thick matte clay rectangular blocks (red, yellow, and green) lean upright in a row; "
            "on the right, the mother and little girl stand smiling attentively behind a row of clay coins on a teal ribbon base. "
            "[0.9-2.8s] In crisp, satisfying domino rhythm, the three clay blocks topple flat to the left one after another with tactile weight and tiny soft clay bounce: "
            "first the green block tips flat onto the floor, then the yellow block drops flat beside it, and finally the red block lays flat on the far left—forming a neat flat row. "
            "[2.8-4.2s] Right as the last block settles, the small round cream clay light spheres along the front of the teal ribbon glow warm bright yellow sequentially from left to right, "
            "and tiny golden clay stars pop gently along the ribbon edge while the round coins give a subtle joyful wiggle. "
            "[3.4-5.0s] Reacting with pure delight, both the mother and little girl turn happily forward and throw BOTH arms wide open high into the air in a joyful celebrating cheer with bright open-mouthed smiles. "
            "[5.0-6.0s] The three flat clay blocks, glowing light spheres, coins, and cheering mother and daughter settle cleanly into the exact pose and composition of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 4,
        "duration": 5,
        "title": "plan2_cut04_clay_5s_v1",
        "start_file": "cut4_clay_start_1920x1080.png",
        "end_file": "cut4_clay_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "[0.0-0.9s] Miniature paper-clay neighborhood under a calm pale blue sky with green hills. In the lower-left foreground on the sidewalk, "
            "the mother and little girl crouch slightly with bent knees looking up eagerly at the neighborhood; the house windows are quiet and dim. "
            "[0.9-3.0s] A warm wave of energy sweeps across the entire town from left to right: miniature house windows smoothly illuminate warm golden-yellow one neighborhood block after another, "
            "soft bright sunlight reflections shimmer sequentially across the dark blue rooftop solar panels, miniature trees sway subtly in a pleasant breeze, "
            "and tiny paper-clay cars stay neatly parked. Meanwhile in the lower-left foreground, the mother and little girl spring upward excitedly from their crouch, "
            "raising their arms cheerfully and waving happily toward the bright town! "
            "[3.0-4.2s] The whole solar neighborhood glows warmly and harmoniously with gentle lively ambience while the mother and daughter bob happily waving their hands. "
            "[4.2-5.0s] Smoothly settle into the exact warm lighting, cheerful waving poses, and neighborhood layout of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 5,
        "duration": 4,
        "title": "plan2_cut05_clay_4s_v1",
        "start_file": "cut5_clay_start_1920x1080.png",
        "end_file": "cut5_clay_end_1920x1080.png",
        "prompt": (
            "[0.0-4.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "Keep the top-down angled diorama camera strictly locked, smartphone body, white paper bill, and teal magnifying glass in exact fixed positions. "
            "[0.0-0.7s] The paper-clay smartphone screen is completely matte dark charcoal-gray (turned off), and the cream tabletop around the objects has zero stars. "
            "The tiny mother and girl figurines lean calmly inspecting the paper bill and smartphone. "
            "[0.7-1.6s] Suddenly the smartphone screen lights up brightly to a clean glowing pale mint-green display with a crisp smooth illumination sweep! "
            "[1.6-2.9s] Immediately on cue, small chunky yellow and green paper-clay stars pop outward radially around the smartphone, magnifying glass, and paper bill with lively playful bounce! "
            "At the same moment, both the mother and little girl figurines lift their smiling faces joyfully and throw BOTH arms high up into a celebratory cheer with a tiny happy bounce. "
            "[2.9-4.0s] The glowing mint smartphone screen, scattered clay stars, and cheering mother and daughter settle crisply into the exact pose and layout of the last frame. "
            + STYLE_TAIL
        ),
    },
    {
        "cut": 6,
        "duration": 5,
        "title": "plan2_cut06_clay_5s_v1",
        "start_file": "cut6_clay_start_1920x1080.png",
        "end_file": "cut6_clay_end_1920x1080.png",
        "prompt": (
            "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
            "Keep the entire right half of the warm cream seamless studio background completely blank and empty with zero objects, zero marks, and zero sparkles (reserved for official logo end-card). "
            "[0.0-4.2s] On the left side, the smiling paper-clay mother (yellow-orange apron) and little girl (pink-and-white shirt, blue shorts) wave warmly right at the viewer: "
            "BOTH raised hands swing smoothly side-to-side through 3 clear rhythmic waving arcs (left-right-left-right), their heads tilt gently with happy beaming smiles, "
            "and their upper bodies sway softly with joyful handcrafted stop-motion charm while keeping their feet firmly planted on the floor. "
            "[4.2-5.0s] Their waving hands smoothly ease to rest in the exact smiling waving pose and composition of the last frame. "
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
                "--name", f"clay30_cut{key}_{role}_v1",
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
            m = re.search(r'"nodeId"\s*:\s*"(node_[^"]+)"', json.dumps(res))
            vnid = m.group(1) if m else ""
        if not vnid:
            raise RuntimeError(f"Could not extract nodeId: {json.dumps(res)[:600]}")
        st["nodes"][key] = {"nodeId": vnid, "duration": c["duration"], "title": c["title"], "status": "draft"}
        save_state(st)
        print(f"  -> video nodeId={vnid}")

    node_ids = [st["nodes"][str(c["cut"])]["nodeId"] for c in CUTS]
    print("[quote] checking credit estimates for:", node_ids)
    q = run_dc(["node", "quote", "--project-id", PROJECT_ID] + sum([["--node-id", nid] for nid in node_ids], []))
    print(json.dumps(q, ensure_ascii=False, indent=2))
    st["last_quote"] = q
    save_state(st)


def cmd_run(cut_nums=None, ceiling=1500):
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
    ceil = max(ceiling, 260 * len(pending))
    print(f"[confirm] approving credit ceiling {ceil} for nodes:", node_ids)
    conf = run_dc(["node", "confirm", "--project-id", PROJECT_ID] + id_flags + ["--credit-ceiling", str(ceil), "--yes"])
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
        out_raw = os.path.join(CLIP_DIR, f"dreamina_clay_cut{key}_v1_raw.mp4")
        if os.path.exists(out_raw) and os.path.getsize(out_raw) > 100000:
            print(f"[skip dl] {out_raw}")
            info["raw_path"] = out_raw
            save_state(st)
            continue
        show = run_dc(["node", "show", "--project-id", PROJECT_ID, "--node-id", vnid])
        node_obj = show["data"]["nodes"][0]["node"]
        rid = node_obj.get("currentResourceId") or node_obj["resources"][0]["resourceId"]
        print(f"[download] cut {key} resourceId={rid} -> {out_raw}")
        tmp_dl = os.path.join(tempfile.gettempdir(), f"dreamina_clay_cut{key}_v1_raw.mp4")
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
    ap.add_argument("--cuts", type=str, default="")
    ap.add_argument("--ceiling", type=int, default=1500)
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

# -*- coding: utf-8 -*-
"""Upload Clay Cut 1 Start/End keyframes to Dreamina canvas, create 5s video node,
quote credits, run generation, and download the output clip.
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
BASE = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_cut1_proto"
KF_DIR = os.path.join(BASE, "keyframes")
CLIP_DIR = os.path.join(BASE, "clips")
STATE_PATH = os.path.join(BASE, "dreamina_clay_cut1_state.json")
os.makedirs(CLIP_DIR, exist_ok=True)

START_FILE = "cut1_clay_start_1920x1080.png"
END_FILE = "cut1_clay_end_1920x1080.png"
TITLE = "plan2_cut01_clay_5s_proto_v1"

PROMPT_TEMPLATE = (
    "[0.0-5.0s] First frame is {{node:{START}}}. Last frame is {{node:{END}}}. "
    "Charming handcrafted stop-motion paper-clay diorama animation, strictly locked-off static tripod camera, "
    "zero camera pan, zero zoom, zero tilt, preserving the exact warm cream seamless studio backdrop, "
    "soft diffused studio lighting, floor line, matte paper-clay textures with subtle hand-molded fingerprints, "
    "and exact figure designs and positions of the mother and little girl on the right. "
    "[0.0-0.9s] The mother (yellow-orange apron) and little girl (pink-and-white shirt, blue shorts) stand still on the right "
    "smiling curiously and looking up toward the empty upper-left space; the left side of the frame is completely empty. "
    "[0.9-2.1s] Suddenly a giant chunky matte green paper-clay number '0' drops smoothly straight down from above the top-left edge "
    "with playful weight and gravity, accelerating downward and landing solidly on the floor on the left with a crisp, tactile clay squash-and-stretch bounce! "
    "[2.1-3.3s] Right upon impact, puffy matte white paper-clay dust clouds burst outward from both sides of the base of the green '0', "
    "and colorful handmade clay confetti—curled ribbons, tiny stars, dots, and curved pieces in teal, yellow, coral, and green—pop joyfully "
    "upward and outward in a radial arc around the '0' with gentle physics. "
    "[2.6-4.2s] Reacting with delight, both the mother and the little girl turn their smiling faces forward, bend their knees slightly, "
    "and throw BOTH arms wide open upward into a joyful celebrating cheer with happy open-mouthed smiles and subtle natural bobbing motion. "
    "[4.2-5.0s] The green clay '0', white dust puffs, floating clay confetti, and the cheering mother and daughter settle smoothly "
    "and hold still in the exact final pose, lighting, and composition of the last frame. "
    "Subtle authentic stop-motion feel (smooth fluid motion with crisp clay tactility), zero morphing of faces or clothes, "
    "no embedded extra text, no letters, no logo, no watermark, clean frame."
)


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
    return {"project_id": PROJECT_ID, "uploads": {}, "node": {}}


def save_state(st):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def cmd_prepare():
    st = load_state()
    for role, fname in (("start", START_FILE), ("end", END_FILE)):
        if fname in st["uploads"]:
            print(f"[skip upload] {fname} -> {st['uploads'][fname]['nodeId']}")
            continue
        fpath = os.path.join(KF_DIR, fname)
        print(f"[upload] {fname} ...")
        res = run_dc([
            "resource", "upload",
            "--project-id", PROJECT_ID,
            "--file", fpath,
            "--name", f"clay30_cut1_{role}_v1",
            "--as-node",
        ])
        node_id = res["data"]["nodeId"]
        resource_id = res["data"].get("resourceId", "")
        st["uploads"][fname] = {"nodeId": node_id, "resourceId": resource_id}
        save_state(st)
        print(f"  -> nodeId={node_id}")

    if not st["node"].get("nodeId"):
        start_nid = st["uploads"][START_FILE]["nodeId"]
        end_nid = st["uploads"][END_FILE]["nodeId"]
        prompt = PROMPT_TEMPLATE.replace("{START}", start_nid).replace("{END}", end_nid)
        print(f"[create video node] {TITLE} (5s) ...")
        res = run_dc([
            "node", "create", "video",
            "--project-id", PROJECT_ID,
            "--title", TITLE,
            "--mode", "first_last_frame",
            "--model", "seedance_2.6_flash",
            "--ratio", "16:9",
            "--resolution", "1080p",
            "--duration", "5",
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
        st["node"] = {"nodeId": vnid, "duration": 5, "title": TITLE, "status": "draft"}
        save_state(st)
        print(f"  -> video nodeId={vnid}")

    vnid = st["node"]["nodeId"]
    print("[quote] checking credit estimate for:", vnid)
    q = run_dc(["node", "quote", "--project-id", PROJECT_ID, "--node-id", vnid])
    print(json.dumps(q, ensure_ascii=False, indent=2))
    st["last_quote"] = q
    save_state(st)


def cmd_run(ceiling=300):
    st = load_state()
    vnid = st["node"]["nodeId"]
    print(f"[confirm] approving credit ceiling {ceiling} for node: {vnid}")
    conf = run_dc(["node", "confirm", "--project-id", PROJECT_ID, "--node-id", vnid, "--credit-ceiling", str(ceiling), "--yes"])
    token = (
        conf["data"].get("creditConfirmationToken")
        or conf["data"].get("token")
        or conf["data"].get("creditToken")
    )
    if not token:
        raise RuntimeError(f"Could not extract creditConfirmationToken: {json.dumps(conf)[:600]}")
    print("[run] submitting and waiting ...")
    res = run_dc(
        ["node", "run", "--project-id", PROJECT_ID, "--node-id", vnid, "--credit-token", token, "--yes", "--wait", "--interval", "10s", "--timeout", "15m"],
        timeout=960,
    )
    st["last_run"] = res.get("data", {})
    st["node"]["status"] = "success"
    save_state(st)
    print("[run] completed!")


def cmd_download():
    st = load_state()
    vnid = st["node"]["nodeId"]
    out_raw = os.path.join(CLIP_DIR, "dreamina_clay_cut1_v1_raw.mp4")
    show = run_dc(["node", "show", "--project-id", PROJECT_ID, "--node-id", vnid])
    node_obj = show["data"]["nodes"][0]["node"]
    rid = node_obj.get("currentResourceId") or node_obj["resources"][0]["resourceId"]
    print(f"[download] resourceId={rid} -> {out_raw}")
    tmp_dl = os.path.join(tempfile.gettempdir(), "dreamina_clay_cut1_v1_raw.mp4")
    if os.path.exists(tmp_dl):
        os.remove(tmp_dl)
    run_dc(["resource", "download", rid, "--project-id", PROJECT_ID, "--output", tmp_dl])
    shutil.move(tmp_dl, out_raw)
    st["node"]["resourceId"] = rid
    st["node"]["raw_path"] = out_raw
    save_state(st)
    print(f"  -> saved {os.path.getsize(out_raw)} bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["prepare", "run", "download", "all"])
    ap.add_argument("--ceiling", type=int, default=300)
    args = ap.parse_args()
    if args.action == "prepare":
        cmd_prepare()
    elif args.action == "run":
        cmd_run(args.ceiling)
    elif args.action == "download":
        cmd_download()
    elif args.action == "all":
        cmd_prepare()
        cmd_run(args.ceiling)
        cmd_download()

# -*- coding: utf-8 -*-
"""Regenerate Clay CM Cut 3 (6s) as v2 in Dreamina Canvas.

Hybrid motion specification requested by user:
  1. Blocks falling:    same as Flow (all 3 lean right in Start, stay grouped and tip smoothly LEFT together 0.8s-1.5s without straightening upright first; settled flat by 2.2s)
  2. Coins reaction:    same as Flow (spin around vertical axis playfully around 3.0s, settle forward cleanly by 4.0s-5.0s)
  3. Mother/girl cheer: same as Dreamina (arms stay calmly down watching until 4.0s; raise BOTH arms high in cheer at 4.0s-5.0s)
  4. Stars effect:      same as Flow (golden clay stars burst upward into air and sparkle above ribbon 3.0s-4.0s, then gently drift down onto ribbon edge and light spheres)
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
CLIP_DIR = os.path.join(BASE, "clips")
STATE_PATH = os.path.join(BASE, "dreamina_cut3_v2_state.json")
os.makedirs(CLIP_DIR, exist_ok=True)

# Existing uploaded Start/End keyframe nodes (reused from dreamina_clay_state.json)
START_NODE_ID = "node_hjt8346a8t"
END_NODE_ID = "node_pk59wb7hvf"

STYLE_TAIL = (
    "Charming handcrafted stop-motion paper-clay diorama animation, strictly locked-off static tripod camera, "
    "zero camera pan, zero zoom, zero tilt, preserving exact studio background colors, floor plane, lighting, "
    "matte paper-clay textures with subtle hand-molded fingerprints, and exact figure designs and positions. "
    "Subtle authentic stop-motion feel (smooth fluid motion with crisp clay tactility), zero morphing of faces or clothes, "
    "no embedded extra text, no numbers, no letters, no logo, no watermark, clean frame."
)

PROMPT = (
    f"[0.0-6.0s] First frame is {{{{node:{START_NODE_ID}}}}}. Last frame is {{{{node:{END_NODE_ID}}}}}. "
    "[0.0-0.8s] On the left, the three thick matte clay rectangular blocks (red, yellow, and green) lean to the right in a tight stack, "
    "holding their tilted pose cleanly while the mother and little girl stand calmly behind the teal ribbon with their ARMS RELAXED DOWN at their sides, smiling warmly. "
    "[0.8-2.2s] Without ever straightening upright first, all three blocks topple smoothly to the LEFT together as one grouped domino wave with natural tactile weight: "
    "the green block lowers flat onto the floor first, the yellow block leans closely behind it at a low angle and follows flat, and the red block follows closely behind yellow—never separating into isolated vertical blocks—until all three lie neatly flat side-by-side on the floor by 2.2s (red on far left, yellow middle, green right). "
    "CRITICAL: throughout 0.0s to 4.0s, BOTH the mother and little girl keep their arms calmly DOWN at their sides, watching patiently with gentle smiles—do NOT raise their arms yet. "
    "[2.2-4.0s] Right as the three blocks settle flat, the small round cream clay light spheres along the front of the teal ribbon light up bright warm yellow sequentially from left to right. "
    "Around 3.0s, the round matte clay coins standing along the teal ribbon joyfully SPIN in place around their vertical axis (showing angled sides and edges mid-spin) and then settle neatly back facing forward by 4.0s. "
    "Simultaneously from 3.0s to 4.0s, tiny golden paper-clay stars and delicate sparkling dust pop UPWARD into the air above the teal ribbon and behind the spinning coins, twinkling brightly in mid-air before gently drifting downward to settle cleanly along the ribbon edge and beside the glowing light spheres. "
    "[4.0-5.0s] ONLY NOW, after the blocks are flat, the coins finish spinning, and the stars settle, both the mother and little girl happily turn forward and throw BOTH arms wide open high into the air in a joyful celebrating cheer with bright open-mouthed smiles. "
    "[5.0-6.0s] The three flat clay blocks, glowing yellow light spheres, settled coins, landed golden stars, and cheering mother and daughter hold smoothly in the exact pose and composition of the last frame. "
    + STYLE_TAIL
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
    return {"project_id": PROJECT_ID, "start_node": START_NODE_ID, "end_node": END_NODE_ID}


def save_state(st):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def cmd_prepare():
    st = load_state()
    if "nodeId" in st and st["nodeId"]:
        print(f"[skip create] existing v2 nodeId={st['nodeId']}")
    else:
        print("[create video node] plan2_cut03_clay_6s_v2 (6s) ...")
        res = run_dc([
            "node", "create", "video",
            "--project-id", PROJECT_ID,
            "--title", "plan2_cut03_clay_6s_v2",
            "--mode", "first_last_frame",
            "--model", "seedance_2.6_flash",
            "--ratio", "16:9",
            "--resolution", "1080p",
            "--duration", "6",
            "--count", "1",
            "--ref", f"node:{START_NODE_ID}",
            "--ref", f"node:{END_NODE_ID}",
            "--prompt", PROMPT,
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
        st["nodeId"] = vnid
        st["title"] = "plan2_cut03_clay_6s_v2"
        st["duration"] = 6
        st["status"] = "draft"
        st["prompt"] = PROMPT
        save_state(st)
        print(f"  -> video nodeId={vnid}")

    print("[quote] checking credit estimate ...")
    q = run_dc(["node", "quote", "--project-id", PROJECT_ID, "--node-id", st["nodeId"]])
    print(json.dumps(q, ensure_ascii=False, indent=2))
    st["last_quote"] = q
    save_state(st)


def cmd_run(ceiling=300):
    st = load_state()
    vnid = st["nodeId"]
    if st.get("status") == "success" and os.path.exists(st.get("raw_path", "")):
        print("[skip run] v2 already done")
        return
    print(f"[confirm] approving credit ceiling {ceiling} for node {vnid} ...")
    conf = run_dc(["node", "confirm", "--project-id", PROJECT_ID, "--node-id", vnid, "--credit-ceiling", str(ceiling), "--yes"])
    token = (
        conf["data"].get("creditConfirmationToken")
        or conf["data"].get("token")
        or conf["data"].get("creditToken")
    )
    if not token:
        raise RuntimeError(f"Could not extract creditConfirmationToken: {json.dumps(conf)[:600]}")
    print(f"[run] submitting and waiting for {vnid} ...")
    res = run_dc(
        [
            "node", "run",
            "--project-id", PROJECT_ID,
            "--node-id", vnid,
            "--credit-token", token,
            "--yes",
            "--wait",
            "--interval", "10s",
            "--timeout", "15m",
        ],
        timeout=960,
    )
    st["last_run"] = res.get("data", {})
    st["status"] = "success"
    save_state(st)
    print("[run] completed!")


def cmd_download():
    st = load_state()
    vnid = st["nodeId"]
    out_raw = os.path.join(CLIP_DIR, "dreamina_clay_cut3_v2_raw.mp4")
    show = run_dc(["node", "show", "--project-id", PROJECT_ID, "--node-id", vnid])
    node_obj = show["data"]["nodes"][0]["node"]
    rid = node_obj.get("currentResourceId") or node_obj["resources"][0]["resourceId"]
    print(f"[download] cut3 v2 resourceId={rid} -> {out_raw}")
    tmp_dl = os.path.join(tempfile.gettempdir(), "dreamina_clay_cut3_v2_raw.mp4")
    if os.path.exists(tmp_dl):
        os.remove(tmp_dl)
    run_dc(["resource", "download", rid, "--project-id", PROJECT_ID, "--output", tmp_dl])
    shutil.move(tmp_dl, out_raw)
    st["resourceId"] = rid
    st["raw_path"] = out_raw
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

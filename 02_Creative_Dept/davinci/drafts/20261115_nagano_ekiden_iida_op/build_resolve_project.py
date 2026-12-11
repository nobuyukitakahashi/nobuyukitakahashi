import os
import sys
import json
import time
import subprocess

sys.stdout.reconfigure(line_buffering=True)

os.environ["RESOLVE_SCRIPT_API"] = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
os.environ["RESOLVE_SCRIPT_LIB"] = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
sys.path.append(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(PROJ_DIR, "..", "..", "..", ".."))
OUT_DIR  = os.path.join(REPO_ROOT, "02_Creative_Dept", "davinci", "final_outputs", "20261115_nagano_ekiden_iida_op")
os.makedirs(OUT_DIR, exist_ok=True)

with open(os.path.join(PROJ_DIR, "master_edl.json"), "r", encoding="utf-8") as f:
    EDL = json.load(f)
with open(os.path.join(PROJ_DIR, "v2_runs.json"), "r", encoding="utf-8") as f:
    V2_RUNS = json.load(f)

PROJECT_NAME  = "20261115_NaganoEkiden75_IidaShimoina_OP"
TIMELINE_NAME = "IidaShimoina_VictoryRoad_OP_v9"
MP4_BASENAME  = "20261115_NaganoEkiden75_IidaShimoina_OP_7min_FHD"

CDL_PRESETS = {
    "neutral":         {"NodeIndex": "1", "Slope": "1.00 1.00 1.00", "Offset": "0.00 0.00 0.00",    "Power": "1.00 1.00 1.00", "Saturation": "1.00"},
    "dark_op":         {"NodeIndex": "1", "Slope": "0.52 0.52 0.56", "Offset": "-0.02 -0.02 -0.01", "Power": "0.75 0.75 0.78", "Saturation": "0.75"},
    "warm_clean":      {"NodeIndex": "1", "Slope": "1.05 1.04 1.02", "Offset": "0.00 0.00 0.00",    "Power": "0.96 0.96 0.96", "Saturation": "1.10"},
    "crisp_day":       {"NodeIndex": "1", "Slope": "1.08 1.07 1.05", "Offset": "-0.01 -0.01 0.00",  "Power": "0.94 0.94 0.95", "Saturation": "1.14"},
    "rain_boost":      {"NodeIndex": "1", "Slope": "1.16 1.15 1.13", "Offset": "-0.02 -0.02 -0.01", "Power": "0.90 0.90 0.92", "Saturation": "1.18"},
    "rain_hero":       {"NodeIndex": "1", "Slope": "1.20 1.17 1.13", "Offset": "-0.02 -0.02 -0.01", "Power": "0.88 0.89 0.92", "Saturation": "1.22"},
    "mist_hero":       {"NodeIndex": "1", "Slope": "1.22 1.20 1.17", "Offset": "-0.03 -0.03 -0.02", "Power": "0.86 0.87 0.90", "Saturation": "1.18"},
    "victory_glow":    {"NodeIndex": "1", "Slope": "1.16 1.14 1.10", "Offset": "0.01 0.01 0.00",    "Power": "0.92 0.92 0.94", "Saturation": "1.16"},
    "victory_photo":   {"NodeIndex": "1", "Slope": "1.09 1.07 1.04", "Offset": "0.004 0.003 -0.002", "Power": "0.92 0.93 0.95", "Saturation": "1.12"},
    "interview_clean": {"NodeIndex": "1", "Slope": "1.06 1.05 1.03", "Offset": "0.00 0.00 0.00",    "Power": "0.96 0.96 0.97", "Saturation": "1.06"},
    "dark_endroll":    {"NodeIndex": "1", "Slope": "0.42 0.44 0.48", "Offset": "-0.02 -0.02 -0.01", "Power": "0.78 0.78 0.82", "Saturation": "0.72"},
}

def connect(boot_wait_sec=0):
    if boot_wait_sec > 0:
        print(f"Waiting {boot_wait_sec}s for Resolve Script Server initialization...", flush=True)
        time.sleep(boot_wait_sec)
    import DaVinciResolveScript as dvr_script
    for attempt in range(45):
        r = dvr_script.scriptapp("Resolve")
        if r is not None:
            print(f"Connected on attempt {attempt+1}! Version: {r.GetVersionString()}", flush=True)
            return r
        time.sleep(2)
    raise RuntimeError("Could not connect to DaVinci Resolve Studio")

def main():
    do_render = "--render" in sys.argv
    do_quit   = "--quit" in sys.argv
    wait_boot = 24 if "--wait-boot" in sys.argv else 0
    resolve = connect(wait_boot)
    pm = resolve.GetProjectManager()

    existing = pm.GetProjectListInCurrentFolder() or []
    if PROJECT_NAME in existing:
        cur = pm.GetCurrentProject()
        if cur and cur.GetName() == PROJECT_NAME:
            pm.CloseProject(cur)
        pm.DeleteProject(PROJECT_NAME)
        time.sleep(1)

    proj = pm.CreateProject(PROJECT_NAME)
    assert proj is not None, "Failed to create project"
    print("Project active:", proj.GetName())

    settings = {
        "timelineResolutionWidth": "1920",
        "timelineResolutionHeight": "1080",
        "timelineFrameRate": "29.97",
        "timelinePlaybackFrameRate": "29.97",
        "videoMonitorFormat": "HD 1080p 29.97",
        "imageEnableFieldProcessing": "1",
    }
    for k, v in settings.items():
        print(f"  SetSetting({k}={v}) -> {proj.SetSetting(k, v)}")

    mp = proj.GetMediaPool()
    root_folder = mp.GetRootFolder()

    bin_mxf = mp.AddSubFolder(root_folder, "01_Source_MXF_and_Titles")
    bin_gfx = mp.AddSubFolder(root_folder, "02_V2_Alpha_Overlays")
    bin_aud = mp.AddSubFolder(root_folder, "03_Audio_Masters")

    # 1. Import MXFs & pure V1 title/endroll MOVs
    mp.SetCurrentFolder(bin_mxf)
    mxf_items = mp.ImportMedia([EDL["f1"], EDL["f2"]])
    assert mxf_items and len(mxf_items) == 2, f"MXF import failed: {mxf_items}"
    mxf_map = {}
    for item in mxf_items:
        p = item.GetClipProperty("File Path") or item.GetName()
        item.SetClipProperty("Enable Deinterlacing", "1")
        if "①" in p or "①" in item.GetName():
            mxf_map["m1"] = item
        else:
            mxf_map["m2"] = item

    t_op_path     = os.path.join(PROJ_DIR, "graphics_mov", "v1_title_op.mov")
    t_finale_path = os.path.join(PROJ_DIR, "graphics_mov", "v1_finale_tape_slowfreeze.mov")
    t_photo_path  = os.path.join(PROJ_DIR, "graphics_mov", "v1_team_photo.mov")
    t_roll_path   = os.path.join(PROJ_DIR, "graphics_mov", "v1_end_roll.mov")
    t_end_path    = os.path.join(PROJ_DIR, "graphics_mov", "v1_title_end.mov")
    t_thanks_path = os.path.join(PROJ_DIR, "graphics_mov", "v1_thanks_cvn.mov")
    t_items = mp.ImportMedia([t_op_path, t_finale_path, t_photo_path, t_roll_path, t_end_path, t_thanks_path])
    assert t_items and len(t_items) == 6, f"Title/Finale/Photo/Thanks MOV import failed: {t_items}"
    for item in t_items:
        nm = item.GetName()
        if "title_op" in nm:
            mxf_map["title_op"] = item
        elif "finale_tape" in nm:
            mxf_map["finale_tape"] = item
        elif "team_photo" in nm:
            mxf_map["team_photo"] = item
        elif "end_roll" in nm:
            mxf_map["end_roll"] = item
        elif "title_end" in nm:
            mxf_map["title_end"] = item
        elif "thanks_cvn" in nm:
            mxf_map["thanks_cvn"] = item
    print("Imported V1 sources:", list(mxf_map.keys()))

    # 2. Import exact-frame RGBA alpha MOV overlays
    mp.SetCurrentFolder(bin_gfx)
    mov_map = {}
    for run in V2_RUNS:
        items = mp.ImportMedia([run["mov_path"]])
        assert items and len(items) == 1, f"Failed to import {run['mov_path']}"
        mov_map[run["idx"]] = items[0]
    print(f"Imported {len(mov_map)} / {len(V2_RUNS)} V2 alpha MOV overlays.")

    # 3. Import Audio Masters
    mp.SetCurrentFolder(bin_aud)
    a1_path = os.path.join(PROJ_DIR, "audio", "A1_live_voice_master.wav")
    a2_path = os.path.join(PROJ_DIR, "audio", "A2_bgm_3act_master.wav")
    aud_items = mp.ImportMedia([a1_path, a2_path])
    assert aud_items and len(aud_items) == 2
    aud_map = {}
    for item in aud_items:
        if "A1_" in item.GetName():
            aud_map["A1"] = item
        elif "A2_" in item.GetName():
            aud_map["A2"] = item
    print("Imported Audio Masters:", list(aud_map.keys()))

    # 4. Create Timeline
    mp.SetCurrentFolder(root_folder)
    tl = mp.CreateEmptyTimeline(TIMELINE_NAME)
    assert tl is not None
    proj.SetCurrentTimeline(tl)

    while tl.GetTrackCount("video") < 2:
        tl.AddTrack("video")
    while tl.GetTrackCount("audio") < 2:
        tl.AddTrack("audio", "stereo")
    tl.SetTrackName("video", 1, "V1_Race_Footage")
    tl.SetTrackName("video", 2, "V2_Broadcast_GFX")
    tl.SetTrackName("audio", 1, "A1_Live_Commentary_Voice")
    tl.SetTrackName("audio", 2, "A2_BGM_3Act_Orchestra")

    tl_start = tl.GetStartFrame()
    total_f  = EDL["total_frames"]

    # 5. Place V1 video-only subclips with EXCLUSIVE endFrame -> ZERO gaps!
    #    (Extend the final static white card by +2 hold frames so DaVinci's inclusive MarkOut never emits a trailing black frame)
    v1_specs = []
    for idx_c, c in enumerate(EDL["clips"]):
        extra_hold = 2 if idx_c == len(EDL["clips"]) - 1 and c["src"] == "thanks_cvn" else 0
        v1_specs.append({
            "mediaPoolItem": mxf_map[c["src"]],
            "startFrame": c["in_frame"],
            "endFrame": c["in_frame"] + c["dur_frames"] + extra_hold,
            "mediaType": 1,
            "trackIndex": 1,
            "recordFrame": tl_start + c["rec_start_frame"],
        })
    v1_added = mp.AppendToTimeline(v1_specs)
    print(f"Appended V1 clips: {len(v1_added) if v1_added else 0} / {len(v1_specs)}")

    # Verify ZERO gaps on V1!
    v1_items = tl.GetItemListInTrack("video", 1) or []
    prev_end = tl_start
    v1_gaps = 0
    for i, it in enumerate(v1_items):
        s, e = it.GetStart(), it.GetEnd()
        if s != prev_end:
            print(f"  WARN V1 gap at [{i}]: {prev_end} -> {s} (diff={s - prev_end})")
            v1_gaps += 1
        prev_end = e
    print(f"V1 Integrity Check: count={len(v1_items)}, gaps={v1_gaps}, final_rel={prev_end - tl_start} (expected >= {total_f})")
    assert v1_gaps == 0, f"V1 still has {v1_gaps} gaps!"

    # Apply DaVinci Resolve native Fusion GPU 32-bit float Lanczos smooth zoom & native fades on 21ab_team_photo!
    comp_zoom_path = os.path.join(PROJ_DIR, "team_photo_fusion_zoom.comp")
    assert os.path.exists(comp_zoom_path), f"Missing Fusion zoom comp: {comp_zoom_path}"
    photo_zoom_applied = False
    for idx, item in enumerate(v1_items):
        if idx < len(EDL["clips"]) and EDL["clips"][idx]["id"] == "21ab_team_photo":
            ok_props = item.SetProperties({
                "Scaling": resolve.SCALE_FIT,
                "ResizeFilter": resolve.RESIZE_FILTER_LANCZOS,
            })
            ok_fades = item.SetFades({"FadeIn": 28, "FadeOut": 32})
            imported_comp = item.ImportFusionComp(comp_zoom_path)
            print(f"Applied DaVinci native 20s GPU zoom on 21ab_team_photo -> props={ok_props}, fades={ok_fades}, comp={imported_comp is not None}")
            assert imported_comp is not None, "Failed to import Fusion zoom composition onto 21ab_team_photo!"
            photo_zoom_applied = True
    assert photo_zoom_applied, "21ab_team_photo clip not found on V1!"

    # Apply per-clip CDL color grading!
    resolve.OpenPage("color")
    time.sleep(0.5)
    graded_ok = 0
    for idx, item in enumerate(v1_items):
        if idx < len(EDL["clips"]):
            grade_key = EDL["clips"][idx]["grade"]
            if grade_key == "neutral":
                continue
            cdl = CDL_PRESETS[grade_key]
            if item.SetCDL(cdl):
                graded_ok += 1
    print(f"Applied SetCDL grading to {graded_ok}/{len(v1_items)} V1 clips.")

    # 6. Place V2 alpha MOV clips on Track 2!
    resolve.OpenPage("edit")
    v2_specs = []
    for run in V2_RUNS:
        v2_specs.append({
            "mediaPoolItem": mov_map[run["idx"]],
            "startFrame": 0,
            "endFrame": run["dur_frames"],
            "mediaType": 1,
            "trackIndex": 2,
            "recordFrame": tl_start + run["start"],
        })
    v2_added = mp.AppendToTimeline(v2_specs)
    v2_items = tl.GetItemListInTrack("video", 2) or []
    v2_max_rel = max((it.GetEnd() - tl_start) for it in v2_items) if v2_items else 0
    print(f"Appended V2 alpha MOVs: {len(v2_added) if v2_added else 0} / {len(v2_specs)} | v2_max_rel={v2_max_rel}")

    # 7. Place A1 and A2 audio masters!
    a1_res = mp.AppendToTimeline([{
        "mediaPoolItem": aud_map["A1"],
        "startFrame": 0,
        "endFrame": total_f,
        "mediaType": 2,
        "trackIndex": 1,
        "recordFrame": tl_start,
    }])
    a2_res = mp.AppendToTimeline([{
        "mediaPoolItem": aud_map["A2"],
        "startFrame": 0,
        "endFrame": total_f,
        "mediaType": 2,
        "trackIndex": 2,
        "recordFrame": tl_start,
    }])
    print(f"Appended A1: {bool(a1_res)} | A2: {bool(a2_res)}")

    span = tl.GetEndFrame() - tl_start
    print(f"FINAL TIMELINE SPAN: {span} frames ({span / EDL['fps']:.2f}s) | expected {total_f} frames")

    pm.SaveProject()

    drp_path = os.path.join(OUT_DIR, f"{PROJECT_NAME}.drp")
    print(f"Exported .drp -> {pm.ExportProject(PROJECT_NAME, drp_path, False)} ({drp_path})")

    if do_render:
        resolve.OpenPage("deliver")
        time.sleep(0.5)
        proj.DeleteAllRenderJobs()
        fmt_ok = proj.SetCurrentRenderFormatAndCodec("mp4", "H264_NVIDIA")
        if not fmt_ok:
            fmt_ok = proj.SetCurrentRenderFormatAndCodec("mp4", "H264")
        print("SetCurrentRenderFormatAndCodec ->", fmt_ok)

        render_settings = {
            "SelectAllFrames": False,
            "MarkIn": int(tl_start),
            "MarkOut": int(tl_start + total_f - 1),
            "TargetDir": OUT_DIR,
            "CustomName": MP4_BASENAME,
            "FormatWidth": 1920,
            "FormatHeight": 1080,
            "VideoQuality": 20000,
            "AudioCodec": "aac",
            "AudioSampleRate": 48000,
            "AudioBitRate": 320,
            "ExportVideo": True,
            "ExportAudio": True,
        }
        print("SetRenderSettings (core) ->", proj.SetRenderSettings(render_settings))
        print("SetRenderSettings (MarkIn/MarkOut) ->", proj.SetRenderSettings({
            "SelectAllFrames": False,
            "MarkIn": int(tl_start),
            "MarkOut": int(tl_start + total_f - 1),
        }))
        job_id = proj.AddRenderJob()
        print("AddRenderJob ->", job_id)
        assert job_id, "AddRenderJob failed!"

        started = proj.StartRendering(job_id)
        print("StartRendering ->", started)
        t0 = time.time()
        while proj.IsRenderingInProgress():
            st = proj.GetRenderJobStatus(job_id) or {}
            pct = st.get("CompletionPercentage", 0)
            eta = st.get("EstimatedTimeRemainingInMs", 0) / 1000.0
            print(f"  Rendering... {pct}% | elapsed={time.time()-t0:.0f}s | ETA={eta:.0f}s", flush=True)
            time.sleep(5)
        st = proj.GetRenderJobStatus(job_id) or {}
        print("Render finished status:", st)
        pm.SaveProject()
        pm.ExportProject(PROJECT_NAME, drp_path, False)

    if do_quit:
        print("Closing DaVinci Resolve cleanly...", flush=True)
        resolve.Quit()
        time.sleep(2)

if __name__ == "__main__":
    main()

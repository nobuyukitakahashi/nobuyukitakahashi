// Export 12 keyframe audit PNGs from CVN_JSports_Present_CM_15s for visual & QR verification
var AEP_PATH = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261224_cvn_jsports_present_cm_15s/CVN_JSports_Present_CM_15s.aep";
var OUT_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261224_cvn_jsports_present_cm_15s/audit_frames";
var outFolder = new Folder(OUT_DIR);
if (!outFolder.exists) { outFolder.create(); }

function findMainComp() {
    for (var i = 1; i <= app.project.numItems; i++) {
        var it = app.project.item(i);
        if (it instanceof CompItem && it.name === "CVN_JSports_Present_CM_15s") {
            return it;
        }
    }
    return null;
}

var mainComp = findMainComp();
if (!mainComp) {
    var fAep = new File(AEP_PATH);
    if (!fAep.exists) { throw new Error("AEP missing: " + fAep.fsName); }
    app.open(fAep);
    mainComp = findMainComp();
}
if (!mainComp) { throw new Error("Comp CVN_JSports_Present_CM_15s not found after opening AEP"); }

var stamps = [
    ["01_cut1_open",       0.20],
    ["02_cut1_settled",    1.40],
    ["03_cut1_late",       2.80],
    ["04_tr1_wipe",        3.20],
    ["05_cut2_arrive",     3.55],
    ["06_cut2_all5_mid",   5.00],
    ["07_cut2_all5_late",  6.80],
    ["08_tr2_wipe",        7.30],
    ["09_cut3_qr_cta",     9.20],
    ["10_tr3_wipe",       12.00],
    ["11_cut4_end_early", 12.60],
    ["12_cut4_hold_14s",  14.40]
];

var saved = [];
for (var s = 0; s < stamps.length; s++) {
    var f = new File(OUT_DIR + "/" + stamps[s][0] + ".png");
    mainComp.saveFrameToPng(stamps[s][1], f);
    saved.push({ name: stamps[s][0], time: stamps[s][1], exists: f.exists });
}

return JSON.stringify({ ok: true, count: saved.length, frames: saved });

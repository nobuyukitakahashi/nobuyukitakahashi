// Export 16 representative frames of CVN_Iida_Rugby_CM_15s (15s body) as PNGs for visual audit
var OUT_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_15s/audit_frames";
var AEP_PATH = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261212_cvn_iida_rugby_cm_15s/CVN_Iida_Rugby_CM_15s.aep";
var outFolder = new Folder(OUT_DIR);
if (!outFolder.exists) { outFolder.create(); }

function findMainComp() {
    if (!app.project) { return null; }
    for (var i = 1; i <= app.project.numItems; i++) {
        var it = app.project.item(i);
        if (it instanceof CompItem && it.name === "CVN_Iida_Rugby_CM_15s") {
            return it;
        }
    }
    return null;
}

var mainComp = findMainComp();
if (!mainComp) {
    var fAep = new File(AEP_PATH);
    if (!fAep.exists) { throw new Error("AEP not found: " + AEP_PATH); }
    app.open(fAep);
    mainComp = findMainComp();
}
if (!mainComp) { throw new Error("Comp CVN_Iida_Rugby_CM_15s not found"); }

var shots = [
    ["01_c1_portal_000.png",    0.00],
    ["02_c1_slices_045.png",    0.45],
    ["03_c1_explode_076.png",   0.76],
    ["04_c1_sandwich_180.png",  1.80],
    ["05_c1_parallax_300.png",  3.00],
    ["06_tr1_wipe_330.png",     3.30],
    ["07_c2_strobe1_358.png",   3.58],
    ["08_c2_strobe2_374.png",   3.74],
    ["09_c2_strobe3_392.png",   3.92],
    ["10_c2_strobe4_412.png",   4.12],
    ["11_c2_clash_485.png",     4.85],
    ["12_c2_origami_660.png",   6.60],
    ["13_tr2_wipe_890.png",     8.90],
    ["14_c3_cta_985.png",       9.85],
    ["15_c3_full_1120.png",    11.20],
    ["16_c4_hold_1400.png",    14.00]
];

var exported = [];
for (var s = 0; s < shots.length; s++) {
    var f = new File(OUT_DIR + "/" + shots[s][0]);
    if (f.exists) { f.remove(); }
    mainComp.saveFrameToPng(shots[s][1], f);
    exported.push({ file: shots[s][0], t: shots[s][1], exists: f.exists });
}
return JSON.stringify({ ok: true, count: exported.length, exported: exported });

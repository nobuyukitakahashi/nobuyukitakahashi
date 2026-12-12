// Export 12 representative frames of CVN_Iida_Rugby_CM_15s (15s body) as PNGs for visual audit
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
    ["01_c1_start_000.png",  0.00],
    ["02_c1_pass_035.png",   0.35],
    ["03_c1_hero_160.png",   1.60],
    ["04_tr1_wipe_330.png",  3.30],
    ["05_c2_clash_410.png",  4.10],
    ["06_c2_lift_560.png",   5.60],
    ["07_c2_orig_660.png",   6.60],
    ["08_tr2_wipe_890.png",  8.90],
    ["09_c3_cta_970.png",    9.70],
    ["10_c3_full_1100.png", 11.00],
    ["11_tr3_wipe_1260.png",12.60],
    ["12_c4_hold_1400.png", 14.00]
];

var exported = [];
for (var s = 0; s < shots.length; s++) {
    var f = new File(OUT_DIR + "/" + shots[s][0]);
    mainComp.saveFrameToPng(shots[s][1], f);
    exported.push({ file: shots[s][0], t: shots[s][1], exists: f.exists });
}
return JSON.stringify({ ok: true, count: exported.length, exported: exported });

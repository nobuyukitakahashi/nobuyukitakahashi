// Export 12 representative audit frames from CVN_Iida_Rugby_CM_30s
var AEP_PATH = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261212_cvn_iida_rugby_cm_30s/CVN_Iida_Rugby_CM_30s.aep";
var OUT_DIR  = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_30s/audit_frames";
var outF = new Folder(OUT_DIR);
if (!outF.exists) { outF.create(); }

function findMainComp() {
    if (!app.project) { return null; }
    for (var i = 1; i <= app.project.numItems; i++) {
        var it = app.project.item(i);
        if (it instanceof CompItem && it.name === "CVN_Iida_Rugby_CM_30s") {
            return it;
        }
    }
    return null;
}

var mainComp = findMainComp();
if (!mainComp) {
    var aepF = new File(AEP_PATH);
    if (!aepF.exists) { throw new Error("AEP not found: " + AEP_PATH); }
    app.open(aepF);
    mainComp = findMainComp();
}
if (!mainComp) { throw new Error("CVN_Iida_Rugby_CM_30s not found after open"); }

var times = [
    ["f01_00_00_cut1_start",      0.00],
    ["f02_00_45_cut1_slices",     0.45],
    ["f03_02_60_cut1_hero",       2.60],
    ["f04_05_80_wipe1",           5.80],
    ["f05_07_40_cut2_scrum",      7.40],
    ["f06_10_00_cut2_cheer",     10.00],
    ["f07_13_20_cut3_matchup",   13.20],
    ["f08_17_20_cut3_lower3rd",  17.20],
    ["f09_21_80_cut4_cta",       21.80],
    ["f10_24_80_cut4_tvcheer",   24.80],
    ["f11_26_80_wipe4",          26.80],
    ["f12_28_50_cut5_closing",   28.50]
];

var exported = [];
for (var k = 0; k < times.length; k++) {
    var f = new File(OUT_DIR + "/" + times[k][0] + ".png");
    mainComp.saveFrameToPng(times[k][1], f);
    exported.push(f.fsName);
}
return JSON.stringify({ ok: true, count: exported.length, files: exported });

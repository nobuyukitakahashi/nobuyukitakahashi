// Export 9 key audit frames from CVN_Iida_Rugby_CM_30s.aep for visual QA
var BASE_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm";
var FINAL_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261210_cvn_iida_rugby_cm";
var outFolder = new Folder(BASE_DIR + "/audit_frames");
if (!outFolder.exists) { outFolder.create(); }

var aepFile = new File(FINAL_DIR + "/CVN_Iida_Rugby_CM_30s.aep");
if (!aepFile.exists) {
    throw new Error("Missing project file: " + aepFile.fsName);
}

var proj = app.project;
var comp = null;
function findMainComp(p) {
    if (!p) { return null; }
    for (var i = 1; i <= p.numItems; i++) {
        var it = p.item(i);
        if (it instanceof CompItem && it.name === "CVN_Iida_Rugby_CM_30s") {
            return it;
        }
    }
    return null;
}

comp = findMainComp(proj);
if (!comp) {
    app.open(aepFile);
    proj = app.project;
    comp = findMainComp(proj);
}
if (!comp) {
    throw new Error("Main comp CVN_Iida_Rugby_CM_30s not found after opening AEP");
}

var shots = [
    { t: 0.85,  name: "f01_cut1_intro_0085.png" },
    { t: 3.20,  name: "f02_cut1_hero_0320.png" },
    { t: 6.95,  name: "f03_cut2_clash_0695.png" },
    { t: 10.50, name: "f04_cut2_full_1050.png" },
    { t: 14.50, name: "f05_cut3_flow_1450.png" },
    { t: 18.00, name: "f06_cut3_full_1800.png" },
    { t: 22.80, name: "f07_cut4_ui_2280.png" },
    { t: 25.50, name: "f08_cut4_full_2550.png" },
    { t: 28.50, name: "f09_cut5_logo_2850.png" }
];

var results = [];
for (var s = 0; s < shots.length; s++) {
    var f = new File(BASE_DIR + "/audit_frames/" + shots[s].name);
    comp.saveFrameToPng(shots[s].t, f);
    results.push({ name: shots[s].name, t: shots[s].t, exists: f.exists });
}

return JSON.stringify({ ok: true, count: results.length, files: results });

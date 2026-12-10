// Inspect uploaded AI logo files and available fonts in After Effects
app.beginUndoGroup("Inspect Logos");
var proj = app.project;
if (!proj) { proj = app.newProject(); }

var baseDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm";
var cvnFile = new File(baseDir + "/assets/cvn_logo_ver8.ai");
var faFile = new File(baseDir + "/assets/freeAccess_logo.ai");

var io1 = new ImportOptions(cvnFile);
var cvnItem = proj.importFile(io1);
var io2 = new ImportOptions(faFile);
var faItem = proj.importFile(io2);

var comp = proj.items.addComp("LogoInspect", 1920, 1080, 1.0, 2.0, 29.97);
// Checker-like gray background so both white and dark elements are visible
var bg = comp.layers.addSolid([0.85, 0.85, 0.85], "BG_LightGray", 1920, 1080, 1.0, 2.0);
var darkHalf = comp.layers.addSolid([0.05, 0.1, 0.2], "BG_DarkRight", 960, 1080, 1.0, 2.0);
darkHalf.property("Position").setValue([1440, 540]);

var l1 = comp.layers.add(cvnItem);
l1.collapseTransformation = true;
var s1 = Math.min(700 / cvnItem.width, 400 / cvnItem.height) * 100;
l1.property("Scale").setValue([s1, s1]);
l1.property("Position").setValue([480, 320]);

var l1b = comp.layers.add(cvnItem);
l1b.collapseTransformation = true;
l1b.property("Scale").setValue([s1, s1]);
l1b.property("Position").setValue([1440, 320]);

var l2 = comp.layers.add(faItem);
l2.collapseTransformation = true;
var s2 = Math.min(700 / faItem.width, 400 / faItem.height) * 100;
l2.property("Scale").setValue([s2, s2]);
l2.property("Position").setValue([480, 760]);

var l2b = comp.layers.add(faItem);
l2b.collapseTransformation = true;
l2b.property("Scale").setValue([s2, s2]);
l2b.property("Position").setValue([1440, 760]);

var outPng = new File(baseDir + "/logo_inspect.png");
comp.saveFrameToPng(0, outPng);

// Also test PostScript font names available in AE
var testFonts = [
    "NotoSansJP-Black", "NotoSansJP-Bold", "NotoSansJP-ExtraBold",
    "NotoSansCJKjp-Black", "NotoSansCJKjp-Bold",
    "YuGo-Bold", "YuGothic-Bold", "Meiryo-Bold", "BIZ-UDPGothic-Bold",
    "DFGothic-EB", "DelaGothicOne-Regular",
    "Impact", "Arial-Black", "Arial-BoldItalicMT", "ArialNarrow-BoldItalic",
    "FranklinGothic-HeavyItalic", "FranklinGothic-Heavy", "Bahnschrift"
];
var fontResults = {};
var tmpText = comp.layers.addText("テスト 123");
var tdProp = tmpText.property("Source Text");
for (var i = 0; i < testFonts.length; i++) {
    var fn = testFonts[i];
    try {
        var td = tdProp.value;
        td.font = fn;
        tdProp.setValue(td);
        fontResults[fn] = tdProp.value.font;
    } catch (e) {
        fontResults[fn] = "ERR:" + e.toString();
    }
}

app.endUndoGroup();

return JSON.stringify({
    aeVersion: app.version,
    cvn: { width: cvnItem.width, height: cvnItem.height },
    freeAccess: { width: faItem.width, height: faItem.height },
    pngExists: outPng.exists,
    fontResults: fontResults
});

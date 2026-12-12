// Extract Foreground Players (transparent PNG) & Clean Stadium Background via Photoshop 2027 AI Select Subject + Content-Aware Fill
app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;

var BASE_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_30s/assets";
var SRC_FILE = new File(BASE_DIR + "/photo_closeup_iida_1920.png");
var FG_OUT   = new File(BASE_DIR + "/photo_fg_players_1920.png");
var BG_OUT   = new File(BASE_DIR + "/photo_bg_stadium_clean_1920.png");

function savePng24(doc, outFile) {
    var opts = new ExportOptionsSaveForWeb();
    opts.format = SaveDocumentType.PNG;
    opts.PNG8 = false;
    opts.transparency = true;
    opts.interlaced = false;
    opts.quality = 100;
    doc.exportDocument(outFile, ExportType.SAVEFORWEB, opts);
}

function selectSubjectAI() {
    var desc = new ActionDescriptor();
    desc.putBoolean(stringIDToTypeID("sampleAllLayers"), false);
    executeAction(stringIDToTypeID("autoCutout"), desc, DialogModes.NO);
}

function contentAwareFillSelection() {
    var desc = new ActionDescriptor();
    desc.putEnumerated(charIDToTypeID("Usng"), charIDToTypeID("FlCn"), stringIDToTypeID("contentAware"));
    desc.putUnitDouble(charIDToTypeID("Opct"), charIDToTypeID("#Prc"), 100.0);
    desc.putEnumerated(charIDToTypeID("Md  "), charIDToTypeID("BlnM"), charIDToTypeID("Nrml"));
    executeAction(charIDToTypeID("Fl  "), desc, DialogModes.NO);
}

var doc = app.open(SRC_FILE);
var baseLayer = doc.activeLayer;
if (baseLayer.isBackgroundLayer) {
    baseLayer.isBackgroundLayer = false;
}
baseLayer.name = "Original_1920";

// 1. Run AI Select Subject to extract all rugby players precisely
selectSubjectAI();

// Slightly smooth/contract 1px? Keep crisp natural edge with 0.5px feather only when copying
var hasSel = false;
try {
    var b = doc.selection.bounds;
    if (b && b.length === 4) { hasSel = true; }
} catch (e) { hasSel = false; }

if (!hasSel) {
    doc.close(SaveOptions.DONOTSAVECHANGES);
    throw new Error("AI Select Subject returned empty selection");
}

// Duplicate selection to new Foreground layer (non-destructive pixel copy)
executeAction(charIDToTypeID("CpTL"), new ActionDescriptor(), DialogModes.NO);
var fgLayer = doc.activeLayer;
fgLayer.name = "FG_Players";

// Hide original, export transparent PNG of Foreground Players
baseLayer.visible = false;
fgLayer.visible = true;
savePng24(doc, FG_OUT);

// 2. Build Clean Background Stadium Plate (hide FG, select FG alpha, expand 10px, Content-Aware Fill on baseLayer)
baseLayer.visible = true;
fgLayer.visible = false;
doc.activeLayer = baseLayer;

// Load selection from FG_Players transparency
var descSel = new ActionDescriptor();
var refTo = new ActionReference();
refTo.putProperty(charIDToTypeID("Chnl"), charIDToTypeID("fsel"));
descSel.putReference(charIDToTypeID("null"), refTo);
var refFrom = new ActionReference();
refFrom.putEnumerated(charIDToTypeID("Chnl"), charIDToTypeID("Chnl"), charIDToTypeID("Trsp"));
refFrom.putName(charIDToTypeID("Lyr "), "FG_Players");
descSel.putReference(charIDToTypeID("T   "), refFrom);
executeAction(charIDToTypeID("setd"), descSel, DialogModes.NO);

doc.selection.expand(new UnitValue(12, "px"));
contentAwareFillSelection();
doc.selection.deselect();

savePng24(doc, BG_OUT);

doc.close(SaveOptions.DONOTSAVECHANGES);

JSON.stringify({
    ok: true,
    fgPath: FG_OUT.fsName,
    fgBytes: FG_OUT.exists ? FG_OUT.length : 0,
    bgPath: BG_OUT.fsName,
    bgBytes: BG_OUT.exists ? BG_OUT.length : 0
});

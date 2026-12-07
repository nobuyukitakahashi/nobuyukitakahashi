app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;
app.preferences.typeUnits = TypeUnits.PIXELS;

while (app.documents.length > 0) {
  app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
}

var draftDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/drafts/20261207_cvn_newyear_kimono";

function selectSubject() {
  var idautoCutout = stringIDToTypeID("autoCutout");
  var desc = new ActionDescriptor();
  desc.putBoolean(stringIDToTypeID("sampleAllLayers"), false);
  executeAction(idautoCutout, desc, DialogModes.NO);
}

function addLayerMaskFromSelection() {
  var idMk = charIDToTypeID("Mk  ");
  var desc = new ActionDescriptor();
  desc.putClass(charIDToTypeID("Nw  "), charIDToTypeID("Chnl"));
  var ref = new ActionReference();
  ref.putEnumerated(charIDToTypeID("Chnl"), charIDToTypeID("Chnl"), charIDToTypeID("Msk "));
  desc.putReference(charIDToTypeID("At  "), ref);
  desc.putEnumerated(charIDToTypeID("Usng"), charIDToTypeID("UsrM"), charIDToTypeID("RvlS"));
  executeAction(idMk, desc, DialogModes.NO);
}

function applyLayerMask() {
  var idDlt = charIDToTypeID("Dlt ");
  var desc = new ActionDescriptor();
  var ref = new ActionReference();
  ref.putEnumerated(charIDToTypeID("Chnl"), charIDToTypeID("Chnl"), charIDToTypeID("Msk "));
  desc.putReference(charIDToTypeID("null"), ref);
  desc.putBoolean(charIDToTypeID("Aply"), true);
  executeAction(idDlt, desc, DialogModes.NO);
}

function addSolidColorFillLayer(r, g, b, layerName) {
  var desc = new ActionDescriptor();
  var ref = new ActionReference();
  ref.putClass(stringIDToTypeID("contentLayer"));
  desc.putReference(charIDToTypeID("null"), ref);
  var contentDesc = new ActionDescriptor();
  var colorWrapper = new ActionDescriptor();
  var rgbDesc = new ActionDescriptor();
  rgbDesc.putDouble(charIDToTypeID("Rd  "), r);
  rgbDesc.putDouble(charIDToTypeID("Grn "), g);
  rgbDesc.putDouble(charIDToTypeID("Bl  "), b);
  colorWrapper.putObject(charIDToTypeID("Clr "), charIDToTypeID("RGBC"), rgbDesc);
  contentDesc.putObject(charIDToTypeID("Type"), stringIDToTypeID("solidColorLayer"), colorWrapper);
  desc.putObject(charIDToTypeID("Usng"), stringIDToTypeID("contentLayer"), contentDesc);
  executeAction(charIDToTypeID("Mk  "), desc, DialogModes.NO);
  app.activeDocument.activeLayer.name = layerName;
  return app.activeDocument.activeLayer;
}

// Open an asset image, cut out subject cleanly, trim/scale to targetHeightPx, and copy into masterDoc
function loadCutoutAndPlace(masterDoc, filePath, layerName, targetHeightPx, targetCenterX, targetBottomY) {
  var srcDoc = app.open(new File(filePath));
  // Ensure normal layer (not locked Background)
  if (srcDoc.activeLayer.isBackgroundLayer) {
    srcDoc.activeLayer.isBackgroundLayer = false;
  }
  srcDoc.activeLayer.name = layerName;

  // Run Photoshop AI Select Subject
  selectSubject();
  try {
    srcDoc.selection.feather(UnitValue(0.5, "px"));
  } catch (e) {}
  addLayerMaskFromSelection();
  // Apply mask so bounds reflect the exact cutout pixels
  applyLayerMask();

  var b = srcDoc.activeLayer.bounds;
  var curW = b[2].as("px") - b[0].as("px");
  var curH = b[3].as("px") - b[1].as("px");

  if (curH > 0) {
    var scaleRatio = targetHeightPx / curH;
    var newDocW = Math.round(srcDoc.width.as("px") * scaleRatio);
    var newDocH = Math.round(srcDoc.height.as("px") * scaleRatio);
    srcDoc.resizeImage(
      UnitValue(newDocW, "px"),
      UnitValue(newDocH, "px"),
      72,
      ResampleMethod.PRESERVEDETAILS
    );
  }

  var dupLayer = srcDoc.activeLayer.duplicate(masterDoc, ElementPlacement.PLACEATBEGINNING);
  srcDoc.close(SaveOptions.DONOTSAVECHANGES);

  app.activeDocument = masterDoc;
  masterDoc.activeLayer = dupLayer;
  dupLayer.name = layerName;

  var nb = dupLayer.bounds;
  var lw = nb[2].as("px") - nb[0].as("px");
  var curCenterX = (nb[0].as("px") + nb[2].as("px")) / 2.0;
  var curBottomY = nb[3].as("px");

  var dx = Math.round(targetCenterX - curCenterX);
  var dy = Math.round(targetBottomY - curBottomY);
  dupLayer.translate(UnitValue(dx, "px"), UnitValue(dy, "px"));

  var fb = dupLayer.bounds;
  return {
    name: layerName,
    bounds: [fb[0].as("px"), fb[1].as("px"), fb[2].as("px"), fb[3].as("px")]
  };
}

// Create 6000 x 3000 px @ 72 dpi master document matching original airin_kumagai.psd
var master = app.documents.add(
  UnitValue(6000, "px"),
  UnitValue(3000, "px"),
  72,
  "airin_kumagai_newyear_master",
  NewDocumentMode.RGB,
  DocumentFill.TRANSPARENT,
  1.0,
  BitsPerChannelType.EIGHT
);

// Remove initial empty transparent layer after adding solid fill
var initialEmptyLayer = master.activeLayer;
var whiteBg = addSolidColorFillLayer(255, 255, 255, "べた塗り 1");
var darkAuditBg = addSolidColorFillLayer(24, 38, 66, "_audit_dark_bg");
darkAuditBg.visible = false;
try { initialEmptyLayer.remove(); } catch (e) {}

// Place order from back to front:
// 1. Kadomatsu (center, behind characters' sleeves if near)
var infoKadomatsu = loadCutoutAndPlace(
  master,
  draftDir + "/gen_kadomatsu.png",
  "門松_CG",
  1520,   // height px (reaches nicely around chest/shoulder level without blocking hands)
  3000,   // center X
  2858    // bottom Y matching characters' feet line
);

// 2. Kumagai Airi (right character)
var infoKumagai = loadCutoutAndPlace(
  master,
  draftDir + "/gen_kumagai_kimono_v2.png",
  "熊谷愛理_着物",
  2530,   // height px matching original head-height proportion
  4300,   // center X
  2858    // bottom Y
);

// 3. Airin (left character)
var infoAirin = loadCutoutAndPlace(
  master,
  draftDir + "/gen_airin_kimono_v2.png",
  "あいりん_着物",
  2620,   // height px (including twin-bun hair ornaments, matching original top ~238..2858)
  1650,   // center X
  2858    // bottom Y
);

function exportAuditJpg(doc, outPath, maxWidth) {
  var dup = doc.duplicate("audit_export", true);
  var scale = maxWidth / dup.width.as("px");
  dup.resizeImage(
    UnitValue(Math.round(dup.width.as("px") * scale), "px"),
    UnitValue(Math.round(dup.height.as("px") * scale), "px"),
    72,
    ResampleMethod.BICUBICSHARPER
  );
  var jpgOpts = new JPEGSaveOptions();
  jpgOpts.quality = 10;
  jpgOpts.embedColorProfile = true;
  dup.saveAs(new File(outPath), jpgOpts, true, Extension.LOWERCASE);
  dup.close(SaveOptions.DONOTSAVECHANGES);
}

// Export 1: White background preview
darkAuditBg.visible = false;
whiteBg.visible = true;
exportAuditJpg(master, draftDir + "/audit_composite_white.jpg", 1600);

// Export 2: Dark navy background preview to inspect cutout edges, holes, or trapped white pockets
darkAuditBg.visible = true;
exportAuditJpg(master, draftDir + "/audit_composite_darkmask.jpg", 1600);

// Restore clean state (remove temporary dark audit layer) and save intermediate layered RGB PSD
darkAuditBg.remove();
var psdOpts = new PhotoshopSaveOptions();
psdOpts.layers = true;
psdOpts.embedColorProfile = true;
psdOpts.alphaChannels = true;
master.saveAs(new File(draftDir + "/work_rgb_layered.psd"), psdOpts, false, Extension.LOWERCASE);

return '{"airin":[' + infoAirin.bounds.join(",") + '],"kadomatsu":[' + infoKadomatsu.bounds.join(",") + '],"kumagai":[' + infoKumagai.bounds.join(",") + ']}';

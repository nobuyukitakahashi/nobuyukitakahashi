app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;
app.preferences.typeUnits = TypeUnits.PIXELS;

while (app.documents.length > 0) {
  app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
}

var draftDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/drafts/20261207_cvn_newyear_kimono";
var finalOutDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/final_outputs/20261207_cvn_newyear_kimono";
var outFolderObj = new Folder(finalOutDir);
if (!outFolderObj.exists) {
  outFolderObj.create();
}

var doc = app.open(new File(draftDir + "/work_rgb_layered.psd"));

var layerAirin = doc.artLayers.getByName("あいりん_着物");
var layerKumagai = doc.artLayers.getByName("熊谷愛理_着物");
var layerKadomatsu = doc.artLayers.getByName("門松_CG");
var layerWhiteBg = doc.artLayers.getByName("べた塗り 1");

// 1. Center the 3-element group horizontally on the 6000px canvas
// Previous bounds: left=829, right=4942 -> shift +114px so left=943, right=5056 (exact center 3000)
var shiftX = 114;
layerAirin.translate(UnitValue(shiftX, "px"), UnitValue(0, "px"));
layerKadomatsu.translate(UnitValue(shiftX, "px"), UnitValue(0, "px"));
layerKumagai.translate(UnitValue(shiftX, "px"), UnitValue(0, "px"));

// 2. Remove trapped pure-white background pocket inside Airin's left mizuhiki loop (and ankle slit if any)
function magicWandSelectPoint(x, y, tolerance) {
  var idsetd = charIDToTypeID("setd");
  var desc = new ActionDescriptor();
  var ref = new ActionReference();
  ref.putProperty(charIDToTypeID("Chnl"), charIDToTypeID("fsel"));
  desc.putReference(charIDToTypeID("null"), ref);
  var pt = new ActionDescriptor();
  pt.putUnitDouble(charIDToTypeID("Hrzn"), charIDToTypeID("#Pxl"), x);
  pt.putUnitDouble(charIDToTypeID("Vrtc"), charIDToTypeID("#Pxl"), y);
  desc.putObject(charIDToTypeID("T   "), charIDToTypeID("Pnt "), pt);
  desc.putInteger(charIDToTypeID("Tlrn"), tolerance);
  desc.putBoolean(charIDToTypeID("AntA"), true);
  desc.putBoolean(charIDToTypeID("Cntg"), true);
  executeAction(idsetd, desc, DialogModes.NO);
}

function clearWhitePocketsInBox(targetLayer, xMin, yMin, xMax, yMax, stepPx, maxAreaPx) {
  layerAirin.visible = false;
  layerKumagai.visible = false;
  layerKadomatsu.visible = false;
  layerWhiteBg.visible = false;
  targetLayer.visible = true;

  // Add temporary magenta check layer at bottom
  var magDesc = new ActionDescriptor();
  var magRef = new ActionReference();
  magRef.putClass(stringIDToTypeID("contentLayer"));
  magDesc.putReference(charIDToTypeID("null"), magRef);
  var cDesc = new ActionDescriptor();
  var clrW = new ActionDescriptor();
  var rgbD = new ActionDescriptor();
  rgbD.putDouble(charIDToTypeID("Rd  "), 0);
  rgbD.putDouble(charIDToTypeID("Grn "), 255);
  rgbD.putDouble(charIDToTypeID("Bl  "), 0);
  clrW.putObject(charIDToTypeID("Clr "), charIDToTypeID("RGBC"), rgbD);
  cDesc.putObject(charIDToTypeID("Type"), stringIDToTypeID("solidColorLayer"), clrW);
  magDesc.putObject(charIDToTypeID("Usng"), stringIDToTypeID("contentLayer"), cDesc);
  executeAction(charIDToTypeID("Mk  "), magDesc, DialogModes.NO);
  var tempGreen = doc.activeLayer;
  tempGreen.move(doc, ElementPlacement.PLACEATEND);

  doc.activeLayer = targetLayer;
  var clearedCount = 0;

  for (var sy = yMin; sy <= yMax; sy += stepPx) {
    for (var sx = xMin; sx <= xMax; sx += stepPx) {
      doc.colorSamplers.removeAll();
      var sampler = doc.colorSamplers.add([UnitValue(sx, "px"), UnitValue(sy, "px")]);
      var col = sampler.color.rgb;
      if (col.red >= 251 && col.green >= 251 && col.blue >= 251) {
        // Select contiguous pure-white pocket on targetLayer
        magicWandSelectPoint(sx, sy, 20);
        try {
          var sb = doc.selection.bounds;
          var sw = sb[2].as("px") - sb[0].as("px");
          var sh = sb[3].as("px") - sb[1].as("px");
          // Safety guard: only clear enclosed small background loops (never large body regions)
          if (sw > 4 && sh > 4 && sw * sh < maxAreaPx) {
            try { doc.selection.expand(UnitValue(1, "px")); } catch (e1) {}
            try { doc.selection.feather(UnitValue(0.5, "px")); } catch (e2) {}
            doc.selection.clear();
            clearedCount++;
          }
          doc.selection.deselect();
        } catch (eSel) {}
      }
    }
  }
  doc.colorSamplers.removeAll();
  tempGreen.remove();

  // Restore visibility
  layerAirin.visible = true;
  layerKumagai.visible = true;
  layerKadomatsu.visible = true;
  layerWhiteBg.visible = true;
  return clearedCount;
}

var ab = layerAirin.bounds;
var aLeft = ab[0].as("px");
var aTop = ab[1].as("px");
var aRight = ab[2].as("px");
var aBottom = ab[3].as("px");

// Airin upper-left mizuhiki loop box (around top-left hair bun loop)
var clearedMizuhikiL = clearWhitePocketsInBox(
  layerAirin,
  Math.round(aLeft + 380),
  Math.round(aTop + 10),
  Math.round(aLeft + 650),
  Math.round(aTop + 210),
  12,
  35000
);

// Airin upper-right mizuhiki loop box (just in case any tiny corner remained)
var clearedMizuhikiR = clearWhitePocketsInBox(
  layerAirin,
  Math.round(aRight - 650),
  Math.round(aTop + 10),
  Math.round(aRight - 380),
  Math.round(aTop + 210),
  12,
  35000
);

// Airin ankle gap box
var aMidX = Math.round((aLeft + aRight) / 2);
var clearedAnkle = clearWhitePocketsInBox(
  layerAirin,
  aMidX - 35,
  Math.round(aBottom - 260),
  aMidX + 35,
  Math.round(aBottom - 90),
  8,
  12000
);

// 3. Organize layers into a clean non-destructive LayerSet above the pure white background
var charGroup = doc.layerSets.add();
charGroup.name = "キャラクター_正月着物_CG";
charGroup.blendMode = BlendMode.NORMAL; // Isolates any group adjustment from pure white background

// Move into group (maintain order top-to-bottom: Airin, Kumagai, Kadomatsu)
layerKadomatsu.move(charGroup, ElementPlacement.INSIDE);
layerKumagai.move(layerKadomatsu, ElementPlacement.PLACEBEFORE);
layerAirin.move(layerKumagai, ElementPlacement.PLACEBEFORE);

// 4. Convert document to CMYK (prefer Japan Color 2001 Coated for Japanese commercial print)
var usedProfile = "Default CMYK";
try {
  doc.convertProfile("Japan Color 2001 Coated", Intent.RELATIVECOLORIMETRIC, true, true);
  usedProfile = "Japan Color 2001 Coated";
} catch (eProf) {
  doc.changeMode(ChangeMode.CMYK);
  usedProfile = "ChangeMode.CMYK (" + doc.colorProfileName + ")";
}

// 5. Add subtle Hue/Saturation vibrancy lift (+6 saturation) inside charGroup to keep pastel pink, light blue, and festive red lively in CMYK without affecting white paper background
doc.activeLayer = layerAirin;
var hDesc = new ActionDescriptor();
var hRef = new ActionReference();
hRef.putClass(charIDToTypeID("AdjL"));
hDesc.putReference(charIDToTypeID("null"), hRef);
var adjType = new ActionDescriptor();
var hsObj = new ActionDescriptor();
hsObj.putBoolean(charIDToTypeID("Clrz"), false);
var adjList = new ActionList();
var masterHs = new ActionDescriptor();
masterHs.putInteger(charIDToTypeID("H   "), 0);
masterHs.putInteger(charIDToTypeID("Strt"), 6);
masterHs.putInteger(charIDToTypeID("Lght"), 0);
adjList.putObject(charIDToTypeID("Hst2"), masterHs);
hsObj.putList(charIDToTypeID("Adjs"), adjList);
adjType.putObject(charIDToTypeID("Type"), charIDToTypeID("HStr"), hsObj);
hDesc.putObject(charIDToTypeID("Usng"), charIDToTypeID("AdjL"), adjType);
try {
  executeAction(charIDToTypeID("Mk  "), hDesc, DialogModes.NO);
  doc.activeLayer.name = "CMYK発色補正";
} catch (eHs) {}

// 6. Re-create bottom white fill layer in pure CMYK (C=0, M=0, Y=0, K=0) to guarantee zero scum dots on print background
layerWhiteBg.remove();
var bgDesc = new ActionDescriptor();
var bgRef = new ActionReference();
bgRef.putClass(stringIDToTypeID("contentLayer"));
bgDesc.putReference(charIDToTypeID("null"), bgRef);
var bgContent = new ActionDescriptor();
var bgClrWrap = new ActionDescriptor();
var cmykDesc = new ActionDescriptor();
cmykDesc.putDouble(charIDToTypeID("Cyn "), 0.0);
cmykDesc.putDouble(charIDToTypeID("Mgnt"), 0.0);
cmykDesc.putDouble(charIDToTypeID("Ylw "), 0.0);
cmykDesc.putDouble(charIDToTypeID("Blck"), 0.0);
bgClrWrap.putObject(charIDToTypeID("Clr "), charIDToTypeID("CMYC"), cmykDesc);
bgContent.putObject(charIDToTypeID("Type"), stringIDToTypeID("solidColorLayer"), bgClrWrap);
bgDesc.putObject(charIDToTypeID("Usng"), stringIDToTypeID("contentLayer"), bgContent);
executeAction(charIDToTypeID("Mk  "), bgDesc, DialogModes.NO);
var pureWhiteCmykBg = doc.activeLayer;
pureWhiteCmykBg.name = "べた塗り 1";
pureWhiteCmykBg.move(doc, ElementPlacement.PLACEATEND);

// 7. Export visual audit previews (white background & dark mask check) converted properly to sRGB for accurate screen viewing
function exportAuditSrgbJpg(srcDoc, outPath, maxWidth) {
  var dup = srcDoc.duplicate("cmyk_audit_dup", true);
  try {
    dup.convertProfile("sRGB IEC61966-2.1", Intent.RELATIVECOLORIMETRIC, true, false);
  } catch (eSrgb) {
    dup.changeMode(ChangeMode.RGB);
  }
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

// White background CMYK proof preview
exportAuditSrgbJpg(doc, draftDir + "/audit_cmyk_final_white.jpg", 1600);

// Dark background cutout verification preview
pureWhiteCmykBg.visible = false;
var dkDesc = new ActionDescriptor();
var dkRef = new ActionReference();
dkRef.putClass(stringIDToTypeID("contentLayer"));
dkDesc.putReference(charIDToTypeID("null"), dkRef);
var dkContent = new ActionDescriptor();
var dkClrWrap = new ActionDescriptor();
var dkCmyk = new ActionDescriptor();
dkCmyk.putDouble(charIDToTypeID("Cyn "), 90.0);
dkCmyk.putDouble(charIDToTypeID("Mgnt"), 75.0);
dkCmyk.putDouble(charIDToTypeID("Ylw "), 35.0);
dkCmyk.putDouble(charIDToTypeID("Blck"), 45.0);
dkClrWrap.putObject(charIDToTypeID("Clr "), charIDToTypeID("CMYC"), dkCmyk);
dkContent.putObject(charIDToTypeID("Type"), stringIDToTypeID("solidColorLayer"), dkClrWrap);
dkDesc.putObject(charIDToTypeID("Usng"), stringIDToTypeID("contentLayer"), dkContent);
executeAction(charIDToTypeID("Mk  "), dkDesc, DialogModes.NO);
var tempDarkCmyk = doc.activeLayer;
tempDarkCmyk.move(doc, ElementPlacement.PLACEATEND);
exportAuditSrgbJpg(doc, draftDir + "/audit_cmyk_final_darkmask.jpg", 1600);
tempDarkCmyk.remove();
pureWhiteCmykBg.visible = true;

// 8. Save final CMYK PSD to 02_Creative_Dept/photoshop/final_outputs/20261207_cvn_newyear_kimono/
var psdSaveOpts = new PhotoshopSaveOptions();
psdSaveOpts.layers = true;
psdSaveOpts.embedColorProfile = true;
psdSaveOpts.alphaChannels = true;
psdSaveOpts.maximizeCompatibility = true; // Required for Illustrator linked PSD placement!

var finalPsdPath = finalOutDir + "/airin_kumagai_newyear_cmyk.psd";
doc.saveAs(new File(finalPsdPath), psdSaveOpts, false, Extension.LOWERCASE);

var summaryObj = {
  width: doc.width.as("px"),
  height: doc.height.as("px"),
  resolution: doc.resolution,
  mode: String(doc.mode),
  profile: usedProfile,
  clearedMizuhikiL: clearedMizuhikiL,
  clearedMizuhikiR: clearedMizuhikiR,
  clearedAnkle: clearedAnkle,
  airinBounds: [layerAirin.bounds[0].as("px"), layerAirin.bounds[1].as("px"), layerAirin.bounds[2].as("px"), layerAirin.bounds[3].as("px")],
  kadomatsuBounds: [layerKadomatsu.bounds[0].as("px"), layerKadomatsu.bounds[1].as("px"), layerKadomatsu.bounds[2].as("px"), layerKadomatsu.bounds[3].as("px")],
  kumagaiBounds: [layerKumagai.bounds[0].as("px"), layerKumagai.bounds[1].as("px"), layerKumagai.bounds[2].as("px"), layerKumagai.bounds[3].as("px")]
};

doc.close(SaveOptions.DONOTSAVECHANGES);

return '{"width":' + summaryObj.width +
  ',"height":' + summaryObj.height +
  ',"resolution":' + summaryObj.resolution +
  ',"mode":"' + summaryObj.mode + '"' +
  ',"profile":"' + summaryObj.profile + '"' +
  ',"cleared":[' + summaryObj.clearedMizuhikiL + ',' + summaryObj.clearedMizuhikiR + ',' + summaryObj.clearedAnkle + ']' +
  ',"airin":[' + summaryObj.airinBounds.join(',') + ']' +
  ',"kadomatsu":[' + summaryObj.kadomatsuBounds.join(',') + ']' +
  ',"kumagai":[' + summaryObj.kumagaiBounds.join(',') + ']}';

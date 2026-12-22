var srcDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/source/";
var outlinedDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/outlined_pdf/";
var outDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/2026-12-22_iida_machi_power_flyer/";
var fOut = new Folder(outDir);
if (!fOut.exists) fOut.create();

// Printpac A4 vertical template trim box (210x297mm) measured from both EPS templates
var TRIM_L = 6.36132999999973;
var TRIM_T = 612.419884528972;
var TRIM_R = 601.637184801366;
var TRIM_B = -229.4697;
var TRIM_W = TRIM_R - TRIM_L; // 595.275855 pt (210.00 mm)
var TRIM_H = TRIM_T - TRIM_B; // 841.889585 pt (297.00 mm)
var TRIM_CX = (TRIM_L + TRIM_R) / 2; // 303.999257400683
var TRIM_CY = (TRIM_T + TRIM_B) / 2; // 191.475092264486

function closeAllDocs() {
  while (app.documents.length > 0) {
    app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
  }
}

function buildSide(sideName, tmplFile, pdfFile, outAiName, previewPngName) {
  closeAllDocs();

  var dstDoc = app.open(new File(tmplFile));
  var targetLayer = dstDoc.layers.getByName("レイヤー1");
  targetLayer.locked = false;
  targetLayer.visible = true;
  dstDoc.activeLayer = targetLayer;

  // Place full MediaBox (227.08 x 313.94 mm) so NO bottom/top text is ever clipped!
  app.preferences.PDFFileOptions.pDFCropToBox = PDFBoxType.PDFMEDIABOX;
  app.preferences.PDFFileOptions.pageToOpen = 1;

  var placed = targetLayer.placedItems.add();
  placed.file = new File(pdfFile);

  // Uniformly scale MediaBox height (890.101 pt) -> A4 Trim height (841.890 pt) = 94.584%
  // Same scale for both front and back: preserves 100% aspect ratio & relative proportions,
  // guarantees >= 6.2mm safe margin on all 4 sides (well inside Printpac 3mm safety line),
  // and keeps total placed bounds (214.8 x 297.0 mm) strictly inside BleedBox (216 x 303 mm) with zero tonbo overlap.
  var pb0 = placed.geometricBounds;
  var origW = pb0[2] - pb0[0];
  var origH = pb0[1] - pb0[3];
  var scaleRatio = TRIM_H / origH; // ~0.945836 (94.58%)
  var scalePct = scaleRatio * 100.0;
  placed.resize(scalePct, scalePct, true, true, true, true, scalePct);

  // Center precisely on Printpac A4 TrimBox center
  var pb = placed.geometricBounds;
  var pW = pb[2] - pb[0];
  var pH = pb[1] - pb[3];
  placed.left = TRIM_CX - pW / 2;
  placed.top = TRIM_CY + pH / 2;

  var alignedBounds = placed.geometricBounds;

  // Embed into native vector paths + embedded CMYK rasters (0 fonts, 0 external links)
  placed.embed();

  // Ensure document color space is CMYK
  if (dstDoc.documentColorSpace !== DocumentColorSpace.CMYK) {
    app.executeMenuCommand("doc-color-cmyk");
  }

  // Export 200% high-res preview PNG (B4 artboard with Printpac tonbo visible)
  var pngOpts = new ExportOptionsPNG24();
  pngOpts.antiAliasing = true;
  pngOpts.transparency = false;
  pngOpts.artBoardClipping = true;
  pngOpts.horizontalScale = 200;
  pngOpts.verticalScale = 200;
  dstDoc.exportFile(new File(outDir + previewPngName), ExportType.PNG24, pngOpts);

  // Save native .ai (Illustrator CC compatibility, PDF compatible ON, ICC embedded)
  var aiOpts = new IllustratorSaveOptions();
  aiOpts.compatibility = Compatibility.ILLUSTRATOR24;
  aiOpts.pdfCompatible = true;
  aiOpts.embedICCProfile = true;
  aiOpts.compressed = true;
  var outAiFile = new File(outDir + outAiName);
  dstDoc.saveAs(outAiFile, aiOpts);

  var rasterCS = [];
  for (var ri = 0; ri < dstDoc.rasterItems.length; ri++) {
    rasterCS.push(String(dstDoc.rasterItems[ri].imageColorSpace));
  }
  var layersInfo = [];
  for (var j = 0; j < dstDoc.layers.length; j++) {
    layersInfo.push({
      name: dstDoc.layers[j].name,
      visible: dstDoc.layers[j].visible,
      locked: dstDoc.layers[j].locked,
      items: dstDoc.layers[j].pageItems.length
    });
  }

  var info = {
    side: sideName,
    outFile: outAiFile.fsName,
    scalePct: Math.round(scalePct * 1000) / 1000,
    placedSizeMm: [Math.round(pW * 25.4 / 72 * 100) / 100, Math.round(pH * 25.4 / 72 * 100) / 100],
    alignedBounds: alignedBounds,
    colorSpace: String(dstDoc.documentColorSpace),
    textFrames: dstDoc.textFrames.length,
    placedItems: dstDoc.placedItems.length,
    rasterItems: dstDoc.rasterItems.length,
    rasterColorSpaces: rasterCS,
    pathItems: dstDoc.pathItems.length,
    artboards: dstDoc.artboards.length,
    layers: layersInfo
  };

  dstDoc.close(SaveOptions.DONOTSAVECHANGES);
  return info;
}

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var result = {};
try {
  result.front = buildSide(
    "front",
    srcDir + "A4たて_表面.eps",
    outlinedDir + "front_outlined_cmyk.pdf",
    "A4たて_表面.ai",
    "preview_front_200.png"
  );
  result.back = buildSide(
    "back",
    srcDir + "A4たて_裏面.eps",
    outlinedDir + "back_outlined_cmyk.pdf",
    "A4たて_裏面.ai",
    "preview_back_200.png"
  );
} finally {
  app.userInteractionLevel = origInteract;
}
return JSON.stringify(result, null, 2);

var cleanDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/clean_pdf/";
var outDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/inspect/";

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;

function exportPng(doc, name, scale) {
  var opts = new ExportOptionsPNG24();
  opts.antiAliasing = true;
  opts.transparency = false;
  opts.artBoardClipping = true;
  opts.horizontalScale = scale || 150;
  opts.verticalScale = scale || 150;
  doc.exportFile(new File(outDir + name), ExportType.PNG24, opts);
}

var res = {};
try {
  // Method 1: Direct open of clean_pdf (PieceInfo stripped)
  var files = [
    { key: "front", pdf: cleanDir + "front_clean.pdf" },
    { key: "back", pdf: cleanDir + "back_clean.pdf" }
  ];

  var installed = {};
  for (var i = 0; i < app.textFonts.length; i++) installed[app.textFonts[i].name] = true;

  for (var f = 0; f < files.length; f++) {
    var item = files[f];
    var doc = app.open(new File(item.pdf));
    exportPng(doc, "method1_open_" + item.key + ".png", 150);

    var missing = {};
    var used = {};
    for (var t = 0; t < doc.textFrames.length; t++) {
      try {
        var fn = doc.textFrames[t].textRange.characterAttributes.textFont.name;
        used[fn] = (used[fn] || 0) + 1;
        if (!installed[fn]) missing[fn] = true;
      } catch (e) {
        try {
          for (var c = 0; c < doc.textFrames[t].characters.length; c++) {
            var cfn = doc.textFrames[t].characters[c].characterAttributes.textFont.name;
            used[cfn] = (used[cfn] || 0) + 1;
            if (!installed[cfn]) missing[cfn] = true;
          }
        } catch (e2) {}
      }
    }

    var rasters = [];
    for (var r = 0; r < doc.rasterItems.length; r++) {
      rasters.push(String(doc.rasterItems[r].imageColorSpace));
    }

    res["open_" + item.key] = {
      colorSpace: String(doc.documentColorSpace),
      abRect: doc.artboards[0].artboardRect,
      textFrames: doc.textFrames.length,
      pathItems: doc.pathItems.length,
      rasterItems: doc.rasterItems.length,
      rasterColorSpaces: rasters,
      usedFonts: used,
      missingFonts: missing
    };
    doc.close(SaveOptions.DONOTSAVECHANGES);
  }
} finally {
  app.userInteractionLevel = origInteract;
}
return JSON.stringify(res, null, 2);

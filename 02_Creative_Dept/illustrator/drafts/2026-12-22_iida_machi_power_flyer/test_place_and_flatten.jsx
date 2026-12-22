var srcDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/source/";
var cleanDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/clean_pdf/";
var outDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/inspect/";

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;

var res = {};
try {
  // Open back template (which had the broken font in method 1!)
  var doc = app.open(new File(srcDir + "A4たて_裏面.eps"));
  var layer1 = doc.layers.getByName("レイヤー1");
  doc.activeLayer = layer1;

  // Set PDF crop box to TrimBox (210x297mm)
  app.preferences.PDFFileOptions.pDFCropToBox = PDFBoxType.PDFTRIMBOX;
  app.preferences.PDFFileOptions.pageToOpen = 1;

  var placed = layer1.placedItems.add();
  placed.file = new File(cleanDir + "back_clean.pdf");

  // Align placed item center to template trim center (303.999257400683, 191.475092264486)
  // Template trim box: [6.36132999999973, 612.419884528972, 601.637184801366, -229.4697]
  var trimL = 6.36132999999973;
  var trimT = 612.419884528972;
  var trimR = 601.637184801366;
  var trimB = -229.4697;
  var trimCx = (trimL + trimR) / 2;
  var trimCy = (trimT + trimB) / 2;

  var pb = placed.geometricBounds;
  var pW = pb[2] - pb[0];
  var pH = pb[1] - pb[3];
  placed.left = trimCx - pW / 2;
  placed.top = trimCy + pH / 2;

  res.placedBounds = placed.geometricBounds;
  res.placedSizeMm = [Math.round(pW * 25.4 / 72 * 100) / 100, Math.round(pH * 25.4 / 72 * 100) / 100];

  // Export preview PNG of linked placement BEFORE flattening
  var opts = new ExportOptionsPNG24();
  opts.antiAliasing = true;
  opts.transparency = false;
  opts.artBoardClipping = true;
  opts.horizontalScale = 150;
  opts.verticalScale = 150;
  doc.exportFile(new File(outDir + "method2_placed_back.png"), ExportType.PNG24, opts);

  // Test Flatten Transparency via dynamic Action (.aia)
  // Standard Illustrator Action format for Flatten Transparency (convert all text to outlines = 1, vector balance = 100)
  var aiaText = [
    "/version 3",
    "/name [ 11",
    "\t466c617474656e54657374",
    "]",
    "/isOpen 1",
    "/actionCount 1",
    "/action-1 {",
    "\t/name [ 7",
    "\t\t466c617474656e",
    "\t]",
    "\t/keyIndex 0",
    "\t/colorIndex 0",
    "\t/isOpen 1",
    "\t/eventCount 1",
    "\t/event-1 {",
    "\t\t/useRulersIn1stQuadrant 0",
    "\t\t/internalName (ai_plugin_flatten)",
    "\t\t/localizedName [ 20",
    "\t\t\t466c617474656e205472616e73706172656e6379",
    "\t\t]",
    "\t\t/isOpen 0",
    "\t\t/isOn 1",
    "\t\t/hasDialog 1",
    "\t\t/showDialog 0",
    "\t\t/parameterCount 0",
    "\t}",
    "}"
  ].join("\n");

  doc.close(SaveOptions.DONOTSAVECHANGES);
} finally {
  app.userInteractionLevel = origInteract;
}
return JSON.stringify(res, null, 2);

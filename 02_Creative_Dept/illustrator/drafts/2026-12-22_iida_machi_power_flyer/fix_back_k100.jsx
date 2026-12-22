var backAiPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/2026-12-22_iida_machi_power_flyer/A4たて_裏面.ai";
var outPngPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/2026-12-22_iida_machi_power_flyer/preview_back_200.png";

function makeK100() {
  var c = new CMYKColor();
  c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 100;
  return c;
}

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var fixedCount = 0;
try {
  while (app.documents.length > 0) app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
  var doc = app.open(new File(backAiPath));
  var layer1 = doc.layers.getByName("レイヤー1");

  function walk(container) {
    for (var i = 0; i < container.pageItems.length; i++) {
      var it = container.pageItems[i];
      if (it.typename === "GroupItem") {
        walk(it);
      } else if (it.typename === "CompoundPathItem") {
        for (var j = 0; j < it.pathItems.length; j++) checkPath(it.pathItems[j]);
      } else if (it.typename === "PathItem") {
        checkPath(it);
      }
    }
  }
  function checkPath(p) {
    if (p.stroked && p.strokeColor && p.strokeColor.typename === "CMYKColor") {
      var sc = p.strokeColor;
      var tac = sc.cyan + sc.magenta + sc.yellow + sc.black;
      if (tac > 300) {
        p.strokeColor = makeK100();
        fixedCount++;
      }
    }
    if (p.filled && p.fillColor && p.fillColor.typename === "CMYKColor") {
      var fc = p.fillColor;
      var tacF = fc.cyan + fc.magenta + fc.yellow + fc.black;
      if (tacF > 300) {
        p.fillColor = makeK100();
        fixedCount++;
      }
    }
  }
  walk(layer1);

  var pngOpts = new ExportOptionsPNG24();
  pngOpts.antiAliasing = true;
  pngOpts.transparency = false;
  pngOpts.artBoardClipping = true;
  pngOpts.horizontalScale = 200;
  pngOpts.verticalScale = 200;
  doc.exportFile(new File(outPngPath), ExportType.PNG24, pngOpts);

  var aiOpts = new IllustratorSaveOptions();
  aiOpts.compatibility = Compatibility.ILLUSTRATOR24;
  aiOpts.pdfCompatible = true;
  aiOpts.embedICCProfile = true;
  aiOpts.compressed = true;
  doc.saveAs(new File(backAiPath), aiOpts);
  doc.close(SaveOptions.DONOTSAVECHANGES);
} finally {
  app.userInteractionLevel = origInteract;
}
return JSON.stringify({ fixedHighTacPathsInLayer1: fixedCount });

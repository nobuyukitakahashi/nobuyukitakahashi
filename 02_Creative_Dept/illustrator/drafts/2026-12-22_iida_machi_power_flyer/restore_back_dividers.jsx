var backAiPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/2026-12-22_iida_machi_power_flyer/A4たて_裏面.ai";
var outPngPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/2026-12-22_iida_machi_power_flyer/preview_back_200.png";

// Exact transform from Page 2 MediaBox [0, 0, 643.487, 890.101] -> alignedBounds [-0.3190975, 612.4198845, 608.3176123, -229.4697]
var X0 = -0.31909749554598;
var Y0 = -229.4697;
var SX = (608.317612296909 - X0) / 643.487;
var SY = (612.419884528972 - Y0) / 890.101;
var STROKE_W = 1.0 * SY; // ~0.945836 pt (exact scaled 1pt PDF default line width)

// 4 Line annotations from source PDF Page 2 (Annot[2], [4], [6], [8])
var linesPdf = [
  { name: "divider_section_1_discount", x1: 37.9064, y1: 440.9204, x2: 608.1274, y2: 440.9204 },
  { name: "divider_section_2_limits",   x1: 38.2061, y1: 296.4827, x2: 607.2698, y2: 296.4954 },
  { name: "divider_section_3_supply",   x1: 38.1676, y1: 205.7993, x2: 607.5330, y2: 205.8383 },
  { name: "divider_section_4_footer",   x1: 38.5625, y1: 97.0106,  x2: 608.7840, y2: 97.0106  }
];

function makeK50() {
  var c = new CMYKColor();
  c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 50;
  return c;
}

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var added = [];
try {
  while (app.documents.length > 0) app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
  var doc = app.open(new File(backAiPath));
  var layer1 = doc.layers.getByName("レイヤー1");
  layer1.locked = false;
  layer1.visible = true;
  doc.activeLayer = layer1;

  // Remove any previous divider group if re-run (idempotency)
  for (var g = layer1.groupItems.length - 1; g >= 0; g--) {
    if (layer1.groupItems[g].name === "restored_section_dividers") {
      layer1.groupItems[g].remove();
    }
  }

  var grp = layer1.groupItems.add();
  grp.name = "restored_section_dividers";
  var k50 = makeK50();

  for (var i = 0; i < linesPdf.length; i++) {
    var ln = linesPdf[i];
    var p1 = [X0 + ln.x1 * SX, Y0 + ln.y1 * SY];
    var p2 = [X0 + ln.x2 * SX, Y0 + ln.y2 * SY];
    var path = grp.pathItems.add();
    path.name = ln.name;
    path.setEntirePath([p1, p2]);
    path.closed = false;
    path.filled = false;
    path.stroked = true;
    path.strokeWidth = STROKE_W;
    path.strokeColor = k50;
    path.strokeCap = StrokeCap.BUTTENDCAP;
    added.push({ name: ln.name, p1: p1, p2: p2, strokeWidth: STROKE_W });
  }

  // Export 200% preview PNG
  var pngOpts = new ExportOptionsPNG24();
  pngOpts.antiAliasing = true;
  pngOpts.transparency = false;
  pngOpts.artBoardClipping = true;
  pngOpts.horizontalScale = 200;
  pngOpts.verticalScale = 200;
  doc.exportFile(new File(outPngPath), ExportType.PNG24, pngOpts);

  // Save native .ai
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
return JSON.stringify({ addedDividers: added }, null, 2);

// Build S05 Logo ('検針票を / おてもとに / ご相談下さい') in Adobe Illustrator 2027
// Matching client's existing AI vector logos (simple_plan / simple1 / simple2 / simple3)
// Font: AR P版画POP体 (AR-PHanga-pop-tai4-e-JIS) + Organic Craft Logo Typography DNA
// Output:
//   - CMYK Master Outlined .ai (for Illustrator archive / print preflight)
//   - Clean Presentation-Attribute Outlined .svg (exact #37b0b0 fill, zero stroke, Blender 3DCG ready)
//   - High-res 200% PNG preview (side-by-side verification)

var OUT_AI_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/20261223_iiden_home_cm36_v2";
var OUT_SVG_PATH = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/davinci/drafts/20261223_iiden_home_cm36_v2/assets_svg/s05_kenshinhyo_logo.svg";
var OUT_AI_PATH = OUT_AI_DIR + "/s05_kenshinhyo_logo_outlined.ai";
var OUT_PNG_PATH = OUT_AI_DIR + "/s05_kenshinhyo_logo_preview_200.png";

var folder = new Folder(OUT_AI_DIR);
if (!folder.exists) folder.create();

// Create clean RGB document for exact #37b0b0 SVG export matching client SVG assets
var preset = new DocumentPreset();
preset.title = "s05_kenshinhyo_logo";
preset.width = 480;
preset.height = 300;
preset.colorMode = DocumentColorSpace.RGB;
preset.units = RulerUnits.Points;
var doc = app.documents.addDocument(DocumentColorSpace.RGB, preset);

var r = doc.artboards[0].artboardRect; // [L, T, R, B]
var abCx = (r[0] + r[2]) * 0.5;
var abCy = (r[1] + r[3]) * 0.5;

var tealRGB = new RGBColor();
tealRGB.red = 55;
tealRGB.green = 176;
tealRGB.blue = 176;

var fontObj = app.textFonts.getByName("AR-PHanga-pop-tai4-e-JIS");

// Organic Craft Logo DNA matching simple1/2/3_main.svg:
// - Kanji bold & expressive (100-104%), Hiragana slightly smaller & friendly (85-90%)
// - Gentle handcrafted baseline & tilt rhythm (+/-1.3 deg)
// - Balanced 3-line centered logo lockup with tight, harmonious line spacing
var lineDefs = [
  {
    chars: [
      { ch: "検", sc: 1.03, dy:  1.2, rot: -1.3 },
      { ch: "針", sc: 1.00, dy: -0.8, rot:  1.0 },
      { ch: "票", sc: 1.03, dy:  0.8, rot: -0.9 },
      { ch: "を", sc: 0.85, dy: -1.6, rot:  1.4 }
    ],
    baseSz: 66,
    yOff: 82,
    track: 4.5
  },
  {
    chars: [
      { ch: "お", sc: 0.90, dy:  0.8, rot: -1.3 },
      { ch: "て", sc: 0.88, dy: -1.0, rot:  1.2 },
      { ch: "も", sc: 0.90, dy:  0.9, rot: -1.0 },
      { ch: "と", sc: 0.88, dy: -0.9, rot:  1.3 },
      { ch: "に", sc: 0.88, dy:  0.5, rot: -0.9 }
    ],
    baseSz: 63,
    yOff: 4,
    track: 4.0
  },
  {
    chars: [
      { ch: "ご", sc: 0.86, dy: -1.0, rot: -1.2 },
      { ch: "相", sc: 1.02, dy:  1.1, rot:  0.9 },
      { ch: "談", sc: 1.02, dy: -0.8, rot: -1.1 },
      { ch: "下", sc: 0.98, dy:  0.9, rot:  1.1 },
      { ch: "さ", sc: 0.86, dy: -1.0, rot: -1.3 },
      { ch: "い", sc: 0.86, dy:  0.6, rot:  1.2 }
    ],
    baseSz: 64,
    yOff: -76,
    track: 3.5
  }
];

function cleanFillOnly(item, col) {
  if (item.typename == "PathItem") {
    item.filled = true;
    item.fillColor = col;
    item.stroked = false;
  } else if (item.typename == "CompoundPathItem") {
    for (var k = 0; k < item.pathItems.length; k++) {
      cleanFillOnly(item.pathItems[k], col);
    }
  } else if (item.typename == "GroupItem") {
    for (var k = 0; k < item.pageItems.length; k++) {
      cleanFillOnly(item.pageItems[k], col);
    }
  }
}

var masterGrp = doc.groupItems.add();
masterGrp.name = "S05_Kenshinhyo_Logo";

for (var li = 0; li < lineDefs.length; li++) {
  var ld = lineDefs[li];
  var lineGrp = doc.groupItems.add();
  lineGrp.name = "Line_" + (li + 1);
  var cursorX = 0;

  for (var ci = 0; ci < ld.chars.length; ci++) {
    var cd = ld.chars[ci];
    var tf = doc.textFrames.add();
    tf.contents = cd.ch;
    tf.textRange.characterAttributes.textFont = fontObj;
    tf.textRange.characterAttributes.size = ld.baseSz * cd.sc;
    tf.textRange.characterAttributes.horizontalScale = 95;
    tf.textRange.characterAttributes.verticalScale = 105;
    tf.textRange.characterAttributes.fillColor = tealRGB;
    tf.position = [cursorX, 0];

    var outGrp = tf.createOutline();
    cleanFillOnly(outGrp, tealRGB);
    outGrp.rotate(cd.rot);

    var b = outGrp.geometricBounds; // [l, t, r, b]
    var w = b[2] - b[0];
    var cy = (b[1] + b[3]) * 0.5;
    outGrp.translate(cursorX - b[0], -cy + cd.dy);
    cursorX += w + ld.track;
    outGrp.move(lineGrp, ElementPlacement.PLACEATEND);
  }

  var gb = lineGrp.geometricBounds;
  var gcx = (gb[0] + gb[2]) * 0.5;
  var gcy = (gb[1] + gb[3]) * 0.5;
  lineGrp.translate(abCx - gcx, (abCy + ld.yOff) - gcy);
  lineGrp.move(masterGrp, ElementPlacement.PLACEATEND);
}

// Fit artboard tightly around logo with clean 14pt margin
var mb = masterGrp.geometricBounds; // [l, t, r, b]
var pad = 14;
doc.artboards[0].artboardRect = [mb[0] - pad, mb[1] + pad, mb[2] + pad, mb[3] - pad];

// 1. Export clean SVG with Presentation Attributes (exact fill="#37b0b0", zero stroke)
var svgOpts = new ExportOptionsSVG();
svgOpts.embedRasterImages = false;
svgOpts.fontSubsetting = SVGFontSubsetting.None;
svgOpts.coordinatePrecision = 3;
svgOpts.cssProperties = SVGCSSPropertyLocation.PRESENTATIONATTRIBUTES;
svgOpts.documentEncoding = SVGDocumentEncoding.UTF8;
svgOpts.preserveEditability = false;
svgOpts.sVGAutoKerning = false;
doc.exportFile(new File(OUT_SVG_PATH), ExportType.SVG, svgOpts);

// 2. Export 200% transparent PNG for visual audit
var pngOpts = new ExportOptionsPNG24();
pngOpts.artBoardClipping = true;
pngOpts.transparency = true;
pngOpts.horizontalScale = 200;
pngOpts.verticalScale = 200;
doc.exportFile(new File(OUT_PNG_PATH), ExportType.PNG24, pngOpts);

// 3. Convert to CMYK & apply exact client teal CMYK (C:72 M:5 Y:29 K:0) for Illustrator .ai archive
app.executeMenuCommand("doc-color-cmyk");
var tealCMYK = new CMYKColor();
tealCMYK.cyan = 72;
tealCMYK.magenta = 5;
tealCMYK.yellow = 29;
tealCMYK.black = 0;
cleanFillOnly(masterGrp, tealCMYK);

var aiOpts = new IllustratorSaveOptions();
aiOpts.compatibility = Compatibility.ILLUSTRATOR24;
aiOpts.pdfCompatible = true;
aiOpts.embedICCProfile = true;
doc.saveAs(new File(OUT_AI_PATH), aiOpts);

var resultObj = {
  svg: OUT_SVG_PATH,
  ai: OUT_AI_PATH,
  png: OUT_PNG_PATH,
  width_pt: Math.round((mb[2] - mb[0] + pad * 2) * 100) / 100,
  height_pt: Math.round((mb[1] - mb[3] + pad * 2) * 100) / 100,
  path_count: doc.pathItems.length
};
doc.close(SaveOptions.DONOTSAVECHANGES);
return resultObj;

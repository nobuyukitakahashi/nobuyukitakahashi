app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;
app.preferences.typeUnits = TypeUnits.PIXELS;

while (app.documents.length > 0) {
  app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
}

var basePsdPath = "g:/マイドライブ/git/nobuyukitakahashi/04_Delivery_Dept/outputs/photoshop/20261207_cvn_newyear_kimono/airin_kumagai_newyear_cmyk.psd";
var draftDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/drafts/20261207_cvn_newyear_kimono";
var finalOutDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/final_outputs/20261207_cvn_newyear_kimono";

var outFolderObj = new Folder(finalOutDir);
if (!outFolderObj.exists) {
  outFolderObj.create();
}

var doc = app.open(new File(basePsdPath));

function measureFlattenedSamples(srcDoc) {
  var flatDup = srcDoc.duplicate("measure_tmp", true);
  flatDup.flatten();
  function pt(x, y) {
    flatDup.colorSamplers.removeAll();
    var s = flatDup.colorSamplers.add([UnitValue(x, "px"), UnitValue(y, "px")]);
    var c = s.color.cmyk;
    return [Math.round(c.cyan), Math.round(c.magenta), Math.round(c.yellow), Math.round(c.black)];
  }
  var res = {
    airinPinkSleeve: pt(1280, 2200),
    airinHair: pt(1800, 700),
    airinSkin: pt(1760, 1100),
    kumagaiBlue: pt(4250, 2000),
    kumagaiRedFlower: pt(4370, 2250),
    kumagaiSkin: pt(4400, 1080),
    paperWhite: pt(100, 100)
  };
  flatDup.close(SaveOptions.DONOTSAVECHANGES);
  app.activeDocument = srcDoc;
  return res;
}

var beforeStats = measureFlattenedSamples(doc);

var charGroup = doc.layerSets.getByName("キャラクター_正月着物_CG");
try {
  var oldSharedAdj = charGroup.artLayers.getByName("CMYK発色補正");
  oldSharedAdj.remove();
} catch (eOld) {}

var layerAirin = charGroup.artLayers.getByName("あいりん_着物");
var layerKumagai = charGroup.artLayers.getByName("熊谷愛理_着物");
var layerKadomatsu = charGroup.artLayers.getByName("門松_CG");

function addClippedBrightnessContrast(targetLayer, layerName, brightness, contrast) {
  doc.activeLayer = targetLayer;
  var desc = new ActionDescriptor();
  var ref = new ActionReference();
  ref.putClass(charIDToTypeID("AdjL"));
  desc.putReference(charIDToTypeID("null"), ref);
  var adjType = new ActionDescriptor();
  var bcObj = new ActionDescriptor();
  bcObj.putInteger(charIDToTypeID("Brgh"), brightness);
  bcObj.putInteger(charIDToTypeID("Cntr"), contrast);
  bcObj.putBoolean(stringIDToTypeID("useLegacy"), false);
  adjType.putObject(charIDToTypeID("Type"), charIDToTypeID("BrgC"), bcObj);
  desc.putObject(charIDToTypeID("Usng"), charIDToTypeID("AdjL"), adjType);
  executeAction(charIDToTypeID("Mk  "), desc, DialogModes.NO);
  var adjLayer = doc.activeLayer;
  adjLayer.name = layerName;
  adjLayer.grouped = true;
  return adjLayer;
}

function addClippedHueSaturation(targetLayer, layerName, hue, saturation, lightness) {
  doc.activeLayer = targetLayer;
  var desc = new ActionDescriptor();
  var ref = new ActionReference();
  ref.putClass(charIDToTypeID("AdjL"));
  desc.putReference(charIDToTypeID("null"), ref);
  var adjType = new ActionDescriptor();
  var hsObj = new ActionDescriptor();
  hsObj.putBoolean(charIDToTypeID("Clrz"), false);
  var adjList = new ActionList();
  var masterHs = new ActionDescriptor();
  masterHs.putInteger(charIDToTypeID("H   "), hue);
  masterHs.putInteger(charIDToTypeID("Strt"), saturation);
  masterHs.putInteger(charIDToTypeID("Lght"), lightness);
  adjList.putObject(charIDToTypeID("Hst2"), masterHs);
  hsObj.putList(charIDToTypeID("Adjs"), adjList);
  adjType.putObject(charIDToTypeID("Type"), charIDToTypeID("HStr"), hsObj);
  desc.putObject(charIDToTypeID("Usng"), charIDToTypeID("AdjL"), adjType);
  executeAction(charIDToTypeID("Mk  "), desc, DialogModes.NO);
  var adjLayer = doc.activeLayer;
  adjLayer.name = layerName;
  adjLayer.grouped = true;
  return adjLayer;
}

// 1. Airin (Virtual Character): Distinctly vivid & richer pink/gold density while keeping porcelain skin pure
var airinBc = addClippedBrightnessContrast(layerAirin, "あいりん_発色コントラスト", -11, 18);
var airinHs = addClippedHueSaturation(airinBc, "あいりん_彩度アップ", 0, 42, -2);

// 2. Kumagai Airi: Harmonized vividness boost matching Airin's elevated visual presence
var kumagaiBc = addClippedBrightnessContrast(layerKumagai, "熊谷愛理_発色コントラスト", -5, 12);
var kumagaiHs = addClippedHueSaturation(kumagaiBc, "熊谷愛理_彩度アップ", 0, 26, 0);

// 3. Kadomatsu: Balanced vividness so all 3 elements look cohesive
var kadomatsuBc = addClippedBrightnessContrast(layerKadomatsu, "門松_発色コントラスト", -3, 8);
var kadomatsuHs = addClippedHueSaturation(kadomatsuBc, "門松_彩度バランス", 0, 20, 0);

var afterStats = measureFlattenedSamples(doc);

function exportAuditSrgbJpg(srcDoc, outPath, maxWidth) {
  var dup = srcDoc.duplicate("vivid_audit_dup2", true);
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

exportAuditSrgbJpg(doc, draftDir + "/audit_cmyk_vivid_v2_white.jpg", 1600);

var psdSaveOpts = new PhotoshopSaveOptions();
psdSaveOpts.layers = true;
psdSaveOpts.embedColorProfile = true;
psdSaveOpts.alphaChannels = true;
psdSaveOpts.maximizeCompatibility = true;

var vividPsdPath = finalOutDir + "/airin_kumagai_newyear_cmyk_vivid.psd";
doc.saveAs(new File(vividPsdPath), psdSaveOpts, false, Extension.LOWERCASE);
doc.close(SaveOptions.DONOTSAVECHANGES);

function fmt(s) {
  return '{"airinPink":[' + s.airinPinkSleeve.join(",") + '],"airinHair":[' + s.airinHair.join(",") + '],"airinSkin":[' + s.airinSkin.join(",") + '],"kumagaiBlue":[' + s.kumagaiBlue.join(",") + '],"kumagaiRed":[' + s.kumagaiRedFlower.join(",") + '],"kumagaiSkin":[' + s.kumagaiSkin.join(",") + '],"paper":[' + s.paperWhite.join(",") + ']}';
}

return '{"before":' + fmt(beforeStats) + ',"after":' + fmt(afterStats) + '}';

app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;

function selectSubjectAndSavePng(inPath, outPngPath, targetMinWidth) {
  var f = new File(inPath);
  var doc = app.open(f);
  if (doc.mode !== DocumentMode.RGB) {
    doc.changeMode(ChangeMode.RGB);
  }
  var w = doc.width.as("px");
  var h = doc.height.as("px");
  if (targetMinWidth && w < targetMinWidth) {
    var scale = targetMinWidth / w;
    doc.resizeImage(UnitValue(Math.round(w * scale), "px"), UnitValue(Math.round(h * scale), "px"), 300, ResampleMethod.BICUBICSMOOTHER);
  }
  // Duplicate background to normal layer
  var layer = doc.activeLayer;
  if (layer.isBackgroundLayer) {
    layer.isBackgroundLayer = false;
  }
  doc.activeLayer = layer;

  // Run AI Select Subject (autoCutout)
  var idautoCutout = stringIDToTypeID("autoCutout");
  var desc = new ActionDescriptor();
  desc.putInteger(stringIDToTypeID("sampleAllLayers"), 0);
  executeAction(idautoCutout, desc, DialogModes.NO);

  // Smooth & slight feather (1.2px) for natural hair/instrument edge
  try {
    doc.selection.feather(1.2);
  } catch (e) {}

  // Invert selection and clear background
  doc.selection.invert();
  try {
    doc.selection.clear();
  } catch (e) {}
  doc.selection.deselect();

  // Save transparent PNG for visual audit
  var pngOpts = new PNGSaveOptions();
  pngOpts.compression = 6;
  pngOpts.interlaced = false;
  var outFile = new File(outPngPath);
  doc.saveAs(outFile, pngOpts, true, Extension.LOWERCASE);
  var finalW = doc.width.as("px");
  var finalH = doc.height.as("px");
  doc.close(SaveOptions.DONOTSAVECHANGES);
  return { out: outPngPath, width: finalW, height: finalH };
}

var pdir = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/光キャストビジョンコンサート/2027-04-18_光キャストビジョンコンサート_vol19/2026-04-17_光キャストビジョンコンサート_vol.19_photo_参考情報/";
var outDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";

var r1 = selectSubjectAndSavePng(pdir + "DACA6BA6-AF22-4346-86FE-14196022B201.jpg", outDir + "cutout_kusakabe_a.png", 1750);
var r2 = selectSubjectAndSavePng(pdir + "139072_ソプラノサックス_西浦颯 Topaz Gigapixel 2x スケール_cmyk.jpg", outDir + "cutout_nishiura.png", 2000);
var r3 = selectSubjectAndSavePng(pdir + "144421.jpg", outDir + "cutout_matsuura.png", 2000);

return "OK: " + r1.width + "x" + r1.height + ", " + r2.width + "x" + r2.height + ", " + r3.width + "x" + r3.height;
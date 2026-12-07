app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;

while (app.documents.length > 0) {
  app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);
}

var srcFile = new File("C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/airin_kumagai.psd");
var doc = app.open(srcFile);

var outDir = "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/photoshop/drafts/20261207_cvn_newyear_kimono";

function exportCrop(left, top, right, bottom, outName, maxDim) {
  var dup = doc.duplicate("crop_tmp", true);
  dup.crop([UnitValue(left, "px"), UnitValue(top, "px"), UnitValue(right, "px"), UnitValue(bottom, "px")]);
  var w = dup.width.as("px");
  var h = dup.height.as("px");
  var scale = maxDim / Math.max(w, h);
  if (scale < 1.0) {
    dup.resizeImage(UnitValue(Math.round(w * scale), "px"), UnitValue(Math.round(h * scale), "px"), 72, ResampleMethod.BICUBICSHARPER);
  }
  var pngOpts = new PNGSaveOptions();
  pngOpts.compression = 6;
  pngOpts.interlaced = false;
  dup.saveAs(new File(outDir + "/" + outName), pngOpts, true, Extension.LOWERCASE);
  dup.close(SaveOptions.DONOTSAVECHANGES);
}

// Full reference (1500px wide)
exportCrop(0, 0, 6000, 3000, "ref_full.png", 1500);
// Airin (left character: x 1200..3150, y 150..2950)
exportCrop(1200, 150, 3150, 2950, "ref_airin.png", 1400);
// Kumagai Airi (right character: x 3200..4700, y 200..2950)
exportCrop(3200, 200, 4700, 2950, "ref_kumagai.png", 1400);

var charLayerBounds = doc.artLayers[0].bounds;
var info = {
  width: doc.width.as("px"),
  height: doc.height.as("px"),
  resolution: doc.resolution,
  charBounds: [
    charLayerBounds[0].as("px"),
    charLayerBounds[1].as("px"),
    charLayerBounds[2].as("px"),
    charLayerBounds[3].as("px")
  ]
};
doc.close(SaveOptions.DONOTSAVECHANGES);
var resultJson = '{"width":' + info.width + ',"height":' + info.height + ',"resolution":' + info.resolution + ',"charBounds":[' + info.charBounds.join(',') + ']}';
resultJson;

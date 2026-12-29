app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;

function makeTransparentCmykPsd(cmykTifPath, alphaPngPath, outPsdPath) {
  var aDoc = app.open(new File(alphaPngPath));
  aDoc.selection.selectAll();
  aDoc.selection.copy();
  aDoc.close(SaveOptions.DONOTSAVECHANGES);

  var cDoc = app.open(new File(cmykTifPath));
  var lyr = cDoc.activeLayer;
  if (lyr.isBackgroundLayer) {
    lyr.isBackgroundLayer = false;
  }
  lyr.name = "Artist_Cutout_CMYK";

  var alphaCh = cDoc.channels.add();
  alphaCh.name = "TempAlpha";
  cDoc.activeChannels = [alphaCh];
  cDoc.paste();
  cDoc.selection.deselect();

  cDoc.activeChannels = cDoc.componentChannels;
  cDoc.selection.load(alphaCh);
  cDoc.selection.invert();
  try {
    cDoc.selection.clear();
  } catch (e) {}
  cDoc.selection.deselect();
  alphaCh.remove();

  var psdOpts = new PhotoshopSaveOptions();
  psdOpts.alphaChannels = false;
  psdOpts.annotations = false;
  psdOpts.embedColorProfile = true;
  psdOpts.layers = true;
  psdOpts.spotColors = false;

  cDoc.saveAs(new File(outPsdPath), psdOpts, true, Extension.LOWERCASE);
  var modeStr = String(cDoc.mode);
  cDoc.close(SaveOptions.DONOTSAVECHANGES);
  return modeStr;
}

var d = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var m1 = makeTransparentCmykPsd(d + "artist_matsuura_spring_cmyk_flat.tif", d + "artist_matsuura_spring_alpha.png", d + "artist_matsuura_cmyk.psd");
var m2 = makeTransparentCmykPsd(d + "artist_nishiura_full_spring_cmyk_flat.tif", d + "artist_nishiura_full_spring_alpha.png", d + "artist_nishiura_cmyk.psd");
var m3 = makeTransparentCmykPsd(d + "artist_kusakabe_spring_cmyk_flat.tif", d + "artist_kusakabe_spring_alpha.png", d + "artist_kusakabe_cmyk.psd");

return "CMYK PSDs ready: " + m1 + ", " + m2 + ", " + m3;
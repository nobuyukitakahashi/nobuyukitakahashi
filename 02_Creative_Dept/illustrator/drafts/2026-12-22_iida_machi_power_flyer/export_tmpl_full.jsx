var base = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/source/";
var outDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-22_iida_machi_power_flyer/inspect/";

var origInteract = app.userInteractionLevel;
app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
var res = {};
try {
  var dF = app.open(new File(base + "A4たて_表面.eps"));
  // Export full bounds (artBoardClipping = false) to see the "チェック" layer instructions outside the artboard
  var opts = new ExportOptionsPNG24();
  opts.antiAliasing = true;
  opts.transparency = false;
  opts.artBoardClipping = false;
  opts.horizontalScale = 100;
  opts.verticalScale = 100;
  dF.exportFile(new File(outDir + "tmpl_front_full.png"), ExportType.PNG24, opts);

  var chkLayer = dF.layers.getByName("チェック");
  res.checkLayerInfo = {
    name: chkLayer.name,
    visible: chkLayer.visible,
    locked: chkLayer.locked,
    printable: chkLayer.printable,
    itemCount: chkLayer.pageItems.length
  };
  dF.close(SaveOptions.DONOTSAVECHANGES);
} finally {
  app.userInteractionLevel = origInteract;
}
return JSON.stringify(res, null, 2);

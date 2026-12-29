app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;
var d = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var aDoc = app.open(new File(d + "veil_ecru_alpha.png"));
aDoc.selection.selectAll();
aDoc.selection.copy();
aDoc.close(SaveOptions.DONOTSAVECHANGES);

var cDoc = app.open(new File(d + "veil_ecru_cmyk_flat.tif"));
cDoc.activeLayer.isBackgroundLayer = false;
cDoc.activeLayer.name = "Smooth_Spring_Mist_Veil";
var ch = cDoc.channels.add();
cDoc.activeChannels = [ch];
cDoc.paste();
cDoc.selection.deselect();
cDoc.activeChannels = cDoc.componentChannels;
cDoc.selection.load(ch);
cDoc.selection.invert();
try { cDoc.selection.clear(); } catch(e) {}
cDoc.selection.deselect();
ch.remove();
var opts = new PhotoshopSaveOptions();
opts.alphaChannels = false;
opts.layers = true;
opts.embedColorProfile = true;
cDoc.saveAs(new File(d + "veil_ecru_smooth_cmyk.psd"), opts, true, Extension.LOWERCASE);
cDoc.close(SaveOptions.DONOTSAVECHANGES);
return "Smooth CMYK veil PSD ready";
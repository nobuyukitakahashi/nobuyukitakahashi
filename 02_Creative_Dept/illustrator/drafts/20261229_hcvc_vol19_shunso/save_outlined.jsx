var fdir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/20261229_hcvc_vol19_shunso/";
var doc = app.activeDocument;
// Unlock title & typography (keep common/トンボ/チェック locked or unlock text for full outline)
for (var i = doc.textFrames.length - 1; i >= 0; i--) {
  try {
    var tf = doc.textFrames[i];
    if (!tf.layer.locked) {
      tf.createOutline();
    }
  } catch (e) {}
}
var aiOpts = new IllustratorSaveOptions();
aiOpts.pdfCompatible = true;
aiOpts.embedICCProfile = true;
aiOpts.compressed = true;
doc.saveAs(new File(fdir + "A4たて_表面_プリントパック原紙_hcvc_vol19_outlined.ai"), aiOpts);

var pdfOpts = new PDFSaveOptions();
pdfOpts.compatibility = PDFCompatibility.ACROBAT7;
pdfOpts.preserveEditability = false;
doc.saveAs(new File(fdir + "A4たて_表面_プリントパック原紙_hcvc_vol19_outlined.pdf"), pdfOpts);
doc.close(SaveOptions.DONOTSAVECHANGES);
return "Outlined AI and PDF saved";
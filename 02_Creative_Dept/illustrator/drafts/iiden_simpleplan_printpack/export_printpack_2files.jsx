// Export Printpac-ready PDF/X-1a (2 separate files: front & back)
// - Preserves original file untouched
// - Removes guides & outside stray items
// - Splits artboard 0 (front) and artboard 1 (back) into 1-artboard A4 docs
// - Converts 4-color black (C78 M82 Y83 K67, TAC 310%) to K100% (0,0,0,100)
// - Outlines ALL textFrames & asserts remaining textFrames === 0
// - Saves PDF/X-1a:2001 (Japan) with Japanese trim marks & 3mm bleed

var SRC_PATH = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/iiden_simpleplan_printpack/source_original.pdf";
var OUT_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/iiden_simpleplan_printpack";
var DRAFT_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/iiden_simpleplan_printpack";

var BLEED_PT = 9; // Illustrator ExtendScript truncates fractional bleedOffsetRect (8.504 -> 8pt = 2.82mm); 9pt = 3.175mm guarantees >= 3.0mm Printpac bleed requirement

function ensureFolder(p) {
  var f = new Folder(p);
  if (!f.exists) f.create();
}
ensureFolder(OUT_DIR);
ensureFolder(DRAFT_DIR);

function makeK100() {
  var c = new CMYKColor();
  c.cyan = 0; c.magenta = 0; c.yellow = 0; c.black = 100;
  return c;
}

function isFourColorBlack(col) {
  if (!col || col.typename !== "CMYKColor") return false;
  var tac = col.cyan + col.magenta + col.yellow + col.black;
  return (tac > 295 && col.cyan >= 65 && col.magenta >= 65 && col.yellow >= 65 && col.black >= 55);
}

function unlockAll(doc) {
  function walkL(ls) {
    for (var i = 0; i < ls.length; i++) {
      var l = ls[i];
      try { l.locked = false; } catch (e) {}
      if (l.layers && l.layers.length > 0) walkL(l.layers);
    }
  }
  walkL(doc.layers);
  for (var j = 0; j < doc.pageItems.length; j++) {
    try { doc.pageItems[j].locked = false; } catch (e) {}
  }
}

function classifyBounds(gb, ab0, ab1) {
  var in0 = (gb[2] >= ab0[0] - 20 && gb[0] <= ab0[2] + 20 && gb[1] >= ab0[3] - 20 && gb[3] <= ab0[1] + 20);
  var in1 = (gb[2] >= ab1[0] - 20 && gb[0] <= ab1[2] + 20 && gb[1] >= ab1[3] - 20 && gb[3] <= ab1[1] + 20);
  if (in0 && in1) return "span";
  if (in0) return "front";
  if (in1) return "back";
  return "outside";
}

function processSide(sideName, keepAbIndex, outPdfName, afterPngName) {
  var doc = app.open(new File(SRC_PATH));
  var report = {
    side: sideName,
    outPdf: OUT_DIR + "/" + outPdfName,
    removedGuides: 0,
    removedOtherSide: 0,
    removedOutside: 0,
    outsideDetails: [],
    k100FillFixed: 0,
    k100StrokeFixed: 0,
    k100TextFixed: 0,
    emptyTextRemoved: 0,
    outlinedTextFrames: 0,
    remainingTextFrames: -1,
    finalArtboardCount: 0,
    finalArtboardRect: null,
    finalColorSpace: ""
  };

  try {
    unlockAll(doc);

    var ab0 = doc.artboards[0].artboardRect;
    var ab1 = doc.artboards[1].artboardRect;
    var keepLabel = (keepAbIndex === 0) ? "front" : "back";

    // 1. Remove all guides first
    for (var g = doc.pathItems.length - 1; g >= 0; g--) {
      try {
        if (doc.pathItems[g].guides) {
          doc.pathItems[g].remove();
          report.removedGuides++;
        }
      } catch (ge) {}
    }

    // 2. Remove items belonging to other side or outside artboards (per layer & sublayer top-level)
    function pruneLayers(ls) {
      for (var i = 0; i < ls.length; i++) {
        var l = ls[i];
        for (var j = l.pageItems.length - 1; j >= 0; j--) {
          var it = l.pageItems[j];
          var gb = null;
          try { gb = it.visibleBounds; } catch (e) { try { gb = it.geometricBounds; } catch (e2) {} }
          if (!gb) continue;
          var cls = classifyBounds(gb, ab0, ab1);
          if (cls === "outside") {
            report.outsideDetails.push({ layer: String(l.name), type: String(it.typename), bounds: [Math.round(gb[0]), Math.round(gb[1]), Math.round(gb[2]), Math.round(gb[3])] });
            it.remove();
            report.removedOutside++;
          } else if (cls !== keepLabel && cls !== "span") {
            it.remove();
            report.removedOtherSide++;
          }
        }
        if (l.layers && l.layers.length > 0) pruneLayers(l.layers);
      }
    }
    pruneLayers(doc.layers);

    // 3. Keep only target artboard
    var removeAbIndex = (keepAbIndex === 0) ? 1 : 0;
    doc.artboards.remove(removeAbIndex);
    doc.artboards.setActiveArtboardIndex(0);

    // Normalize coordinates to origin (0, 0) if shifted (for back side)
    var curAb = doc.artboards[0].artboardRect;
    var dx = -curAb[0];
    var dy = -curAb[1];
    if (Math.abs(dx) > 0.01 || Math.abs(dy) > 0.01) {
      function shiftLayers(ls) {
        for (var i = 0; i < ls.length; i++) {
          var l = ls[i];
          for (var j = 0; j < l.pageItems.length; j++) {
            l.pageItems[j].translate(dx, dy);
          }
          if (l.layers && l.layers.length > 0) shiftLayers(l.layers);
        }
      }
      shiftLayers(doc.layers);
      doc.artboards[0].artboardRect = [
        curAb[0] + dx,
        curAb[1] + dy,
        curAb[2] + dx,
        curAb[3] + dy
      ];
    }

    // 4. Convert 4-color black (C78 M82 Y83 K67, TAC 310%) to K100%
    var k100 = makeK100();
    for (var p = 0; p < doc.pathItems.length; p++) {
      var pi = doc.pathItems[p];
      try {
        if (pi.guides || pi.clipping) continue;
        if (pi.filled && isFourColorBlack(pi.fillColor)) {
          pi.fillColor = k100;
          report.k100FillFixed++;
        }
        if (pi.stroked && isFourColorBlack(pi.strokeColor)) {
          pi.strokeColor = k100;
          report.k100StrokeFixed++;
        }
      } catch (ce) {}
    }
    for (var tfIdx = 0; tfIdx < doc.textFrames.length; tfIdx++) {
      var tf = doc.textFrames[tfIdx];
      try {
        var ranges = tf.textRanges;
        for (var ri = 0; ri < ranges.length; ri++) {
          try {
            if (isFourColorBlack(ranges[ri].characterAttributes.fillColor)) {
              ranges[ri].characterAttributes.fillColor = k100;
              report.k100TextFixed++;
            }
          } catch (te1) {}
          try {
            if (isFourColorBlack(ranges[ri].characterAttributes.strokeColor)) {
              ranges[ri].characterAttributes.strokeColor = k100;
              report.k100TextFixed++;
            }
          } catch (te2) {}
        }
      } catch (te) {}
    }

    // 5. Outline ALL textFrames (remove empty ones first, outline non-empty)
    for (var t = doc.textFrames.length - 1; t >= 0; t--) {
      var frame = doc.textFrames[t];
      var txt = "";
      try { txt = String(frame.contents); } catch (e) {}
      if (txt.replace(/[\s\r\n\u0003]/g, "").length === 0) {
        frame.remove();
        report.emptyTextRemoved++;
      } else {
        frame.createOutline();
        report.outlinedTextFrames++;
      }
    }

    report.remainingTextFrames = Number(doc.textFrames.length);
    if (report.remainingTextFrames !== 0) {
      throw new Error("Strict outline check failed for " + sideName + ": remainingTextFrames=" + report.remainingTextFrames);
    }

    report.finalArtboardCount = Number(doc.artboards.length);
    report.finalArtboardRect = doc.artboards[0].artboardRect;
    report.finalColorSpace = String(doc.documentColorSpace).indexOf("CMYK") >= 0 ? "CMYK" : "RGB";

    // 6. Export post-process comparison PNG (150% to match ref_before_*.png)
    var pngOpts = new ExportOptionsPNG24();
    pngOpts.antiAliasing = true;
    pngOpts.artBoardClipping = true;
    pngOpts.transparency = false;
    pngOpts.horizontalScale = 150;
    pngOpts.verticalScale = 150;
    doc.exportFile(new File(DRAFT_DIR + "/" + afterPngName), ExportType.PNG24, pngOpts);

    // 7. Save Printpac-ready PDF/X-1a:2001 (Japan) with Japanese trim marks & 3mm bleed
    var pdfOpts = new PDFSaveOptions();
    pdfOpts.pDFPreset = "[PDF/X-1a:2001 (日本)]";
    pdfOpts.preserveEditability = false;
    pdfOpts.trimMarks = true;
    pdfOpts.registrationMarks = true;
    pdfOpts.colorBars = false;
    pdfOpts.pageInformation = false;
    pdfOpts.useDocumentBleed = false;
    pdfOpts.bleedOffsetRect = [BLEED_PT, BLEED_PT, BLEED_PT, BLEED_PT];
    pdfOpts.offset = BLEED_PT;
    try { pdfOpts.trimMarkWeight = PDFTrimMarkWeight.TRIMMARKWEIGHT0125; } catch (wErr) {}

    doc.saveAs(new File(report.outPdf), pdfOpts);

    return report;
  } finally {
    doc.close(SaveOptions.DONOTSAVECHANGES);
  }
}

var frontRes = processSide(
  "front",
  0,
  "シンプルプラン_表面_プリントパック入稿用_アウトライン済.pdf",
  "after_front.png"
);
var backRes = processSide(
  "back",
  1,
  "シンプルプラン_裏面_プリントパック入稿用_アウトライン済.pdf",
  "after_back.png"
);

return JSON.stringify({
  ok: true,
  front: frontRes,
  back: backRes
});

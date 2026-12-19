// Deep audit of open Illustrator document (read-only)
var doc = app.activeDocument;
var ab0 = doc.artboards[0].artboardRect; // [L, T, R, B]
var ab1 = doc.artboards[1].artboardRect;

// Collect installed font names
var installedFonts = {};
for (var fi = 0; fi < app.textFonts.length; fi++) {
  installedFonts[String(app.textFonts[fi].name)] = true;
}

// Inspect all text frames & fonts & locked/hidden state
var fontMap = {};
var missingFonts = {};
var emptyTextFrames = 0;
var lockedTextFrames = 0;
var hiddenTextFrames = 0;
var textBySide = { front: 0, back: 0, outside: 0, span: 0 };

function classifyRect(gb) {
  // gb = [L, T, R, B]
  var cx = (gb[0] + gb[2]) / 2;
  var in0 = (gb[2] >= ab0[0] - 20 && gb[0] <= ab0[2] + 20);
  var in1 = (gb[2] >= ab1[0] - 20 && gb[0] <= ab1[2] + 20);
  if (in0 && in1) return "span";
  if (in0) return "front";
  if (in1) return "back";
  return (Math.abs(cx - (ab0[0]+ab0[2])/2) < Math.abs(cx - (ab1[0]+ab1[2])/2)) ? "outside_near_front" : "outside_near_back";
}

for (var i = 0; i < doc.textFrames.length; i++) {
  var tf = doc.textFrames[i];
  if (tf.locked) lockedTextFrames++;
  if (tf.hidden) hiddenTextFrames++;
  var c = "";
  try { c = String(tf.contents); } catch (e) {}
  if (c.replace(/[\s\r\n\u0003]/g, "").length === 0) emptyTextFrames++;
  try {
    var gb = tf.geometricBounds;
    var side = classifyRect(gb);
    if (side === "front") textBySide.front++;
    else if (side === "back") textBySide.back++;
    else if (side === "span") textBySide.span++;
    else textBySide.outside++;
  } catch (e) {}

  try {
    var ranges = tf.textRanges;
    for (var r = 0; r < ranges.length; r++) {
      try {
        var fn = String(ranges[r].characterAttributes.textFont.name);
        fontMap[fn] = (fontMap[fn] || 0) + 1;
        if (!installedFonts[fn]) missingFonts[fn] = (missingFonts[fn] || 0) + 1;
      } catch (fe) {}
    }
  } catch (e) {}
}

// Inspect top-level items per layer for side classification, bleed touch, locked/hidden
var layerSummary = [];
var spanningItems = [];
var outsideItems = [];
var bleedTouchFront = [];
var bleedTouchBack = [];
var lockedItems = 0;
var hiddenItems = 0;

for (var li = 0; li < doc.layers.length; li++) {
  var lay = doc.layers[li];
  var lInfo = { name: String(lay.name), visible: lay.visible, locked: lay.locked, sublayers: lay.layers.length, front: 0, back: 0, span: 0, outside: 0, total: lay.pageItems.length };
  for (var pi = 0; pi < lay.pageItems.length; pi++) {
    var it = lay.pageItems[pi];
    if (it.locked) lockedItems++;
    if (it.hidden) hiddenItems++;
    var gb = null;
    try { gb = it.visibleBounds; } catch (e) { try { gb = it.geometricBounds; } catch (e2) {} }
    if (!gb) continue;
    var side = classifyRect(gb);
    if (side === "front") {
      lInfo.front++;
      // Check if within 3mm (8.5pt) of edge of ab0
      if (gb[0] <= ab0[0] + 9 || gb[2] >= ab0[2] - 9 || gb[1] >= ab0[1] - 9 || gb[3] <= ab0[3] + 9) {
        bleedTouchFront.push({ layer: String(lay.name), type: String(it.typename), name: String(it.name), bounds: [Math.round(gb[0]), Math.round(gb[1]), Math.round(gb[2]), Math.round(gb[3])] });
      }
    } else if (side === "back") {
      lInfo.back++;
      if (gb[0] <= ab1[0] + 9 || gb[2] >= ab1[2] - 9 || gb[1] >= ab1[1] - 9 || gb[3] <= ab1[3] + 9) {
        bleedTouchBack.push({ layer: String(lay.name), type: String(it.typename), name: String(it.name), bounds: [Math.round(gb[0]), Math.round(gb[1]), Math.round(gb[2]), Math.round(gb[3])] });
      }
    } else if (side === "span") {
      lInfo.span++;
      spanningItems.push({ layer: String(lay.name), type: String(it.typename), name: String(it.name), bounds: [Math.round(gb[0]), Math.round(gb[1]), Math.round(gb[2]), Math.round(gb[3])] });
    } else {
      lInfo.outside++;
      outsideItems.push({ layer: String(lay.name), type: String(it.typename), name: String(it.name), side: side, bounds: [Math.round(gb[0]), Math.round(gb[1]), Math.round(gb[2]), Math.round(gb[3])] });
    }
  }
  layerSummary.push(lInfo);
}

return JSON.stringify({
  artboards: [
    { name: String(doc.artboards[0].name), rect: ab0, mm: [(ab0[2]-ab0[0])*25.4/72, (ab0[1]-ab0[3])*25.4/72] },
    { name: String(doc.artboards[1].name), rect: ab1, mm: [(ab1[2]-ab1[0])*25.4/72, (ab1[1]-ab1[3])*25.4/72] }
  ],
  counts: {
    textFrames: doc.textFrames.length,
    emptyTextFrames: emptyTextFrames,
    lockedTextFrames: lockedTextFrames,
    hiddenTextFrames: hiddenTextFrames,
    rasterItems: doc.rasterItems.length,
    placedItems: doc.placedItems.length,
    symbolItems: doc.symbolItems.length,
    pluginItems: doc.pluginItems.length,
    graphItems: doc.graphItems.length,
    legacyTextItems: doc.legacyTextItems.length,
    lockedTopItems: lockedItems,
    hiddenTopItems: hiddenItems
  },
  textBySide: textBySide,
  fontsUsed: fontMap,
  missingFonts: missingFonts,
  layers: layerSummary,
  spanningItems: spanningItems,
  outsideItems: outsideItems,
  bleedTouchFront: bleedTouchFront,
  bleedTouchBack: bleedTouchBack
});

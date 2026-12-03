// 信濃毎日新聞 デジタル原稿制作ガイド Ver.6.3 準拠
// 汎用・入稿データ正規化 ＆ PDF/X-1a:2001 書き出しスクリプト（Illustrator ExtendScript）
//
// 使い方:
//   1. 原本 .ai を別名コピーした作業ファイルを作成し、Illustrator で開いて実行する
//      （または実行前に環境変数 / CONFIG.workAiPath・CONFIG.outPdfPath を指定する）。
//   2. モノクロ広告（mode: "monochrome"）およびカラー広告（mode: "color"）の双方に対応。
//   3. 原本ファイル保護のため、作業用複製ファイルに対して実行すること。

var CONFIG = {
  // 空文字の場合はアクティブドキュメントを対象にし、同フォルダへ別名保存する
  workAiPath: $.getenv("SHINMAI_WORK_AI_PATH") || "",
  outPdfPath: $.getenv("SHINMAI_OUT_PDF_PATH") || "",
  outputSuffix: "_pdfx1a",
  presetName: "信毎PDFX1-a",
  // "monochrome" (K版のみ・ラスタライズグレー300ppi) | "color" (CMYK・ラスタライズCMYK 300ppi)
  mode: $.getenv("SHINMAI_COLOR_MODE") || "monochrome",
  // 囲みケイ設定（全面広告で不要な場合は addBorder: false）
  addBorder: true,
  borderStrokeWidthPt: 0.5, // 信毎規定: 0.25pt (0.09mm) 以上
  // 広告枠レイヤー検出キーワード（見つからない場合は現在のアートボード矩形を使用）
  frameLayerKeywords: ["66", "94"],
  // 削除対象の不要レイヤー名キーワード（ゲラ書き・トリムマーク）
  removeLayerKeywords: ["トリム", "信濃毎日新聞"],
  mergedLayerName: "原稿_入稿用"
};

var PT_TO_MM = 25.4 / 72.0;

// 1. プリセット認識確認
var presets = [];
var hasPreset = false;
for (var p = 0; p < app.PDFPresetsList.length; p++) {
  presets.push(app.PDFPresetsList[p]);
  if (app.PDFPresetsList[p] === CONFIG.presetName) {
    hasPreset = true;
  }
}
if (!hasPreset) {
  throw new Error(CONFIG.presetName + " プリセットが Illustrator に認識されていません。一覧: " + presets.join(", "));
}

// 2. 対象ドキュメント取得（パス指定があれば開く、未指定ならアクティブドキュメントを使用）
var doc = null;
var saveAiPath = CONFIG.workAiPath;
var savePdfPath = CONFIG.outPdfPath;

if (saveAiPath !== "") {
  doc = app.open(new File(saveAiPath));
} else {
  if (app.documents.length === 0) {
    throw new Error("対象ドキュメントが開かれていません。SHINMAI_WORK_AI_PATH を指定するか、作業用 .ai を開いて実行してください。");
  }
  doc = app.activeDocument;
  var baseFolder = doc.fullName ? doc.fullName.parent.fsName.replace(/\\/g, "/") : "";
  var baseName = doc.name.replace(/\.[^.]+$/, "");
  if (!baseFolder) {
    throw new Error("アクティブドキュメントが未保存です。先に作業用ファイルとして保存してください。");
  }
  saveAiPath = baseFolder + "/" + baseName + CONFIG.outputSuffix + ".ai";
}

if (savePdfPath === "") {
  savePdfPath = saveAiPath.replace(/\.ai$/i, ".pdf");
}

var log = {
  presetFound: hasPreset,
  mode: CONFIG.mode,
  removedLayers: [],
  removedEmptyTextFrames: 0,
  outlinedTextFrames: 0,
  removedIsolatedPaths: 0,
  clampedRects: 0,
  convertedRichBlackPaths: 0,
  removedSwatches: [],
  finalSummary: {}
};

// 3. 全レイヤー・全アイテムのロック解除
function unlockAll(container) {
  for (var i = 0; i < container.pageItems.length; i++) {
    var it = container.pageItems[i];
    try { it.locked = false; } catch (e) {}
    if (it.typename === "GroupItem") {
      unlockAll(it);
    }
  }
}
for (var li = 0; li < doc.layers.length; li++) {
  doc.layers[li].locked = false;
  doc.layers[li].visible = true;
  unlockAll(doc.layers[li]);
}

// 4. 広告枠の座標と枠パスを取得
var framePath = null;
var F = null; // [left, top, right, bottom]
for (var li = 0; li < doc.layers.length; li++) {
  var lyr = doc.layers[li];
  var matched = true;
  for (var kw = 0; kw < CONFIG.frameLayerKeywords.length; kw++) {
    if (lyr.name.indexOf(CONFIG.frameLayerKeywords[kw]) < 0) {
      matched = false;
      break;
    }
  }
  if (matched && lyr.pathItems.length > 0) {
    framePath = lyr.pathItems[0];
    F = [
      framePath.geometricBounds[0],
      framePath.geometricBounds[1],
      framePath.geometricBounds[2],
      framePath.geometricBounds[3]
    ];
    break;
  }
}
if (!F) {
  var abRect = doc.artboards[0].artboardRect;
  F = [abRect[0], abRect[1], abRect[2], abRect[3]];
}

// 5. 不要レイヤー削除（ゲラ書き・トリムマーク）
for (var li = doc.layers.length - 1; li >= 0; li--) {
  var lname = doc.layers[li].name;
  var shouldRemove = false;
  for (var rk = 0; rk < CONFIG.removeLayerKeywords.length; rk++) {
    if (lname.indexOf(CONFIG.removeLayerKeywords[rk]) >= 0) {
      shouldRemove = true;
      break;
    }
  }
  if (shouldRemove) {
    log.removedLayers.push(lname);
    doc.layers[li].remove();
  }
}

// 6. 空テキストフレーム（孤立点）削除 ＆ 全テキストのアウトライン化
for (var ti = doc.textFrames.length - 1; ti >= 0; ti--) {
  var tf = doc.textFrames[ti];
  var trimmed = tf.contents.replace(/[\r\n\t\s\u3000]+/g, "");
  if (trimmed.length === 0) {
    tf.remove();
    log.removedEmptyTextFrames++;
  } else {
    tf.createOutline();
    log.outlinedTextFrames++;
  }
}

// 7. 孤立点削除・枠外背景クランプ・モノクロ正規化・オーバープリント安全化
function makeKOnly(kVal) {
  var c = new CMYKColor();
  c.cyan = 0;
  c.magenta = 0;
  c.yellow = 0;
  c.black = kVal;
  return c;
}

function clamp(v, minV, maxV) {
  if (v < minV) return minV;
  if (v > maxV) return maxV;
  return v;
}

function processPathItem(item) {
  if (item === framePath) return;

  if (item.pathPoints.length <= 1) {
    item.remove();
    log.removedIsolatedPaths++;
    return;
  }

  // 枠外にはみ出している背景の単純長方形（4頂点・閉パス）を広告枠 F に精密クランプ
  var gb = item.geometricBounds;
  var tol = 0.2;
  if (
    item.closed &&
    item.pathPoints.length === 4 &&
    (gb[0] < F[0] - tol || gb[1] > F[1] + tol || gb[2] > F[2] + tol || gb[3] < F[3] - tol)
  ) {
    var newPts = [];
    for (var k = 0; k < item.pathPoints.length; k++) {
      var pt = item.pathPoints[k];
      newPts.push([clamp(pt.anchor[0], F[0], F[2]), clamp(pt.anchor[1], F[3], F[1])]);
    }
    item.setEntirePath(newPts);
    item.closed = true;
    log.clampedRects++;
  }

  // モノクロモード時は CMY 混入を K 版のみへ正規化
  if (item.filled) {
    if (CONFIG.mode === "monochrome" && item.fillColor.typename === "CMYKColor") {
      var fc = item.fillColor;
      if (fc.cyan > 0.001 || fc.magenta > 0.001 || fc.yellow > 0.001) {
        var kVal = fc.black > 0 ? fc.black : Math.min(100, Math.round(fc.cyan * 0.3 + fc.magenta * 0.59 + fc.yellow * 0.11));
        item.fillColor = makeKOnly(kVal);
        log.convertedRichBlackPaths++;
      }
    }
    item.fillOverprint = false;
  }

  if (item.stroked) {
    if (CONFIG.mode === "monochrome" && item.strokeColor.typename === "CMYKColor") {
      var sc = item.strokeColor;
      if (sc.cyan > 0.001 || sc.magenta > 0.001 || sc.yellow > 0.001) {
        var skVal = sc.black > 0 ? sc.black : Math.min(100, Math.round(sc.cyan * 0.3 + sc.magenta * 0.59 + sc.yellow * 0.11));
        item.strokeColor = makeKOnly(skVal);
        log.convertedRichBlackPaths++;
      }
    }
    item.strokeOverprint = false;
  }
}

function walkContainer(container) {
  for (var i = container.pageItems.length - 1; i >= 0; i--) {
    var it = container.pageItems[i];
    if (it.typename === "PathItem") {
      processPathItem(it);
    } else if (it.typename === "CompoundPathItem") {
      for (var j = it.pathItems.length - 1; j >= 0; j--) {
        processPathItem(it.pathItems[j]);
      }
    } else if (it.typename === "GroupItem") {
      walkContainer(it);
    }
  }
}

for (var li = 0; li < doc.layers.length; li++) {
  walkContainer(doc.layers[li]);
}

// 8. 囲みケイ設定（外縁が正確に広告枠 F に一致するよう内側へ半線幅オフセット）
if (CONFIG.addBorder) {
  var strokeW = CONFIG.borderStrokeWidthPt;
  var half = strokeW / 2.0;
  if (!framePath) {
    framePath = doc.layers[0].pathItems.add();
  }
  framePath.filled = false;
  framePath.stroked = true;
  framePath.strokeWidth = strokeW;
  framePath.strokeColor = makeKOnly(100);
  framePath.strokeOverprint = false;
  framePath.fillOverprint = false;
  framePath.setEntirePath([
    [F[0] + half, F[1] - half],
    [F[2] - half, F[1] - half],
    [F[2] - half, F[3] + half],
    [F[0] + half, F[3] + half]
  ]);
  framePath.closed = true;
}

// 9. 未使用の特色・グラデーション・パターンスウォッチ整理
for (var si = doc.swatches.length - 1; si >= 0; si--) {
  var sw = doc.swatches[si];
  var sname = sw.name;
  if (sname === "[なし]" || sname === "[レジストレーション]") continue;
  try {
    var ctype = sw.color.typename;
    if (ctype === "SpotColor" || ctype === "GradientColor" || ctype === "PatternColor") {
      log.removedSwatches.push(sname + " (" + ctype + ")");
      sw.remove();
    }
  } catch (e) {}
}

// 10. レイヤーを1枚に統合（Zオーダー完全保持）
var baseLayer = doc.layers[doc.layers.length - 1];
for (var li = doc.layers.length - 2; li >= 0; li--) {
  var srcLayer = doc.layers[li];
  for (var pi = srcLayer.pageItems.length - 1; pi >= 0; pi--) {
    srcLayer.pageItems[pi].move(baseLayer, ElementPlacement.PLACEATBEGINNING);
  }
  srcLayer.remove();
}
baseLayer.name = CONFIG.mergedLayerName;

// 11. アートボードサイズを広告サイズ F に一致させる
doc.artboards[0].artboardRect = [F[0], F[1], F[2], F[3]];

// 12. ドキュメントのラスタライズ効果設定（信毎ガイドP4：高解像度300ppi、モノクロはグレー）
doc.rasterEffectSettings.colorModel =
  CONFIG.mode === "monochrome" ? RasterizationColorModel.GRAYSCALE : RasterizationColorModel.DEFAULTCOLORMODEL;
doc.rasterEffectSettings.resolution = 300;

// 13. 入稿用 .ai 保存
var aiOpts = new IllustratorSaveOptions();
aiOpts.pdfCompatible = true;
aiOpts.embedICCProfile = false;
aiOpts.compressed = true;
doc.saveAs(new File(saveAiPath), aiOpts);

// 14. 信毎公式プリセットで PDF/X-1a:2001 書き出し
var pdfOpts = new PDFSaveOptions();
pdfOpts.pDFPreset = CONFIG.presetName;
doc.saveAs(new File(savePdfPath), pdfOpts);

// 15. サマリー返却
var ab = doc.artboards[0].artboardRect;
log.finalSummary = {
  colorSpace: String(doc.documentColorSpace),
  layersCount: doc.layers.length,
  textFramesCount: doc.textFrames.length,
  artboardWidthMm: Math.round((ab[2] - ab[0]) * PT_TO_MM * 1000) / 1000,
  artboardHeightMm: Math.round((ab[1] - ab[3]) * PT_TO_MM * 1000) / 1000,
  rasterColorModel: String(doc.rasterEffectSettings.colorModel),
  rasterResolution: doc.rasterEffectSettings.resolution,
  swatchesCount: doc.swatches.length
};

return JSON.stringify(log, null, 2);

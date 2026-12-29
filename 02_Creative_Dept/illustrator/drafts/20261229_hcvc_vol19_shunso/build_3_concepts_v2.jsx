// Build v2 Refined 3 Concepts for Hikari Cast Vision Concert Vol.19 "春奏 (Shunso)"
// Key Focus: 1:1:1 Equal Visual Balance & Presence among all 3 Trio Artists + Zero Typographic Flaws

function makeCMYK(c, m, y, k) {
  var col = new CMYKColor();
  col.cyan = c;
  col.magenta = m;
  col.yellow = y;
  col.black = k;
  return col;
}

function getFontSafe(candidates) {
  for (var i = 0; i < candidates.length; i++) {
    try {
      var f = app.textFonts.getByName(candidates[i]);
      if (f) return f;
    } catch (e) {}
  }
  return app.textFonts[0];
}

function alignOpticalCenterX(item, targetCenterX) {
  if (item.typename === "TextFrame") {
    var dup = item.duplicate();
    var outl = dup.createOutline();
    var b = outl.geometricBounds;
    var cx = (b[0] + b[2]) / 2.0;
    outl.remove();
    item.left += (targetCenterX - cx);
  } else {
    var b2 = item.geometricBounds;
    var cx2 = (b2[0] + b2[2]) / 2.0;
    item.left += (targetCenterX - cx2);
  }
}

function alignOpticalLeft(item, targetLeftX) {
  if (item.typename === "TextFrame") {
    var dup = item.duplicate();
    var outl = dup.createOutline();
    var b = outl.geometricBounds;
    outl.remove();
    item.left += (targetLeftX - b[0]);
  } else {
    var b2 = item.geometricBounds;
    item.left += (targetLeftX - b2[0]);
  }
}

function alignOpticalTop(item, targetTopY) {
  if (item.typename === "TextFrame") {
    var dup = item.duplicate();
    var outl = dup.createOutline();
    var b = outl.geometricBounds;
    outl.remove();
    item.top += (targetTopY - b[1]);
  } else {
    var b2 = item.geometricBounds;
    item.top += (targetTopY - b2[1]);
  }
}

function addPointText(layer, text, x, y, fontObj, sizePt, cmykCol, tracking, justification, orientation) {
  var orient = orientation || TextOrientation.HORIZONTAL;
  var tf = layer.textFrames.pointText([x, y], orient);
  tf.contents = text;
  var tr = tf.textRange;
  tr.characterAttributes.textFont = fontObj;
  tr.characterAttributes.size = sizePt;
  tr.characterAttributes.fillColor = cmykCol;
  if (tracking !== undefined && tracking !== null) {
    tr.characterAttributes.tracking = tracking;
  }
  if (justification !== undefined && justification !== null) {
    tr.paragraphAttributes.justification = justification;
  }
  return tf;
}

function addAreaText(layer, text, left, top, width, height, fontObj, sizePt, leadingPt, cmykCol, tracking, justification) {
  var rect = layer.pathItems.rectangle(top, left, width, height);
  rect.filled = false;
  rect.stroked = false;
  var tf = layer.textFrames.areaText(rect);
  tf.contents = text;
  var tr = tf.textRange;
  tr.characterAttributes.textFont = fontObj;
  tr.characterAttributes.size = sizePt;
  tr.characterAttributes.autoLeading = false;
  tr.characterAttributes.leading = leadingPt;
  tr.characterAttributes.fillColor = cmykCol;
  if (tracking !== undefined && tracking !== null) {
    tr.characterAttributes.tracking = tracking;
  }
  if (justification !== undefined && justification !== null) {
    tr.paragraphAttributes.justification = justification;
  }
  try {
    tr.paragraphAttributes.kinsokuOrder = KinsokuOrderEnum.PUSHIN;
  } catch (e) {}
  return tf;
}

function addLine(layer, x1, y1, x2, y2, strokeWidthPt, cmykCol) {
  var p = layer.pathItems.add();
  p.setEntirePath([[x1, y1], [x2, y2]]);
  p.filled = false;
  p.stroked = true;
  p.strokeWidth = strokeWidthPt;
  p.strokeColor = cmykCol;
  return p;
}

// Create smooth arch path (rounded top portrait window: left, top, width, height)
function createArchPath(container, left, top, w, h) {
  var r = w / 2.0;
  var k = 0.55228475 * r;
  var right = left + w;
  var bottom = top - h;
  var archSpringY = top - r;
  var cx = left + r;

  var p = container.pathItems.add();
  p.closed = true;

  // Bottom-left corner
  var pt0 = p.pathPoints.add();
  pt0.anchor = [left, bottom];
  pt0.leftDirection = [left, bottom];
  pt0.rightDirection = [left, bottom];
  pt0.pointType = PointType.CORNER;

  // Arch left spring point
  var pt1 = p.pathPoints.add();
  pt1.anchor = [left, archSpringY];
  pt1.leftDirection = [left, archSpringY];
  pt1.rightDirection = [left, archSpringY + k];
  pt1.pointType = PointType.SMOOTH;

  // Arch apex
  var pt2 = p.pathPoints.add();
  pt2.anchor = [cx, top];
  pt2.leftDirection = [cx - k, top];
  pt2.rightDirection = [cx + k, top];
  pt2.pointType = PointType.SMOOTH;

  // Arch right spring point
  var pt3 = p.pathPoints.add();
  pt3.anchor = [right, archSpringY];
  pt3.leftDirection = [right, archSpringY + k];
  pt3.rightDirection = [right, archSpringY];
  pt3.pointType = PointType.SMOOTH;

  // Bottom-right corner
  var pt4 = p.pathPoints.add();
  pt4.anchor = [right, bottom];
  pt4.leftDirection = [right, bottom];
  pt4.rightDirection = [right, bottom];
  pt4.pointType = PointType.CORNER;

  return p;
}

function placeImageFitWidth(container, filePath, left, top, targetWidth) {
  var pl = container.placedItems.add();
  pl.file = new File(filePath);
  var origW = pl.width;
  var origH = pl.height;
  var scale = targetWidth / origW;
  pl.width = targetWidth;
  pl.height = origH * scale;
  pl.left = left;
  pl.top = top;
  return pl;
}

function placeImageExactRect(container, filePath, left, top, w, h) {
  var pl = container.placedItems.add();
  pl.file = new File(filePath);
  pl.width = w;
  pl.height = h;
  pl.left = left;
  pl.top = top;
  return pl;
}

function exportPng(doc, outPngPath, scalePct) {
  var opts = new ExportOptionsPNG24();
  opts.antiAliasing = true;
  opts.transparency = false;
  opts.artBoardClipping = true;
  opts.horizontalScale = scalePct;
  opts.verticalScale = scalePct;
  doc.exportFile(new File(outPngPath), ExportType.PNG24, opts);
}

function fixExistingHeaderLayer(doc, inkCol) {
  try {
    var titleLayer = doc.layers.getByName("title");
    titleLayer.locked = false;
    titleLayer.visible = true;
    for (var i = 0; i < doc.textFrames.length; i++) {
      var tf = doc.textFrames[i];
      if (tf.layer.name === "title") {
        if (tf.contents === "vOL.19") {
          tf.contents = "VOL.19";
        }
        tf.textRange.characterAttributes.fillColor = inkCol;
      }
    }
  } catch (e) {}
}

while (app.documents.length > 0) {
  app.documents[0].close(SaveOptions.DONOTSAVECHANGES);
}

var ddir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var baseTemplate = ddir + "backup_original_template.ai";

// Fonts
var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold", "SourceHanSerif-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium", "SourceHanSerif-Light"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium", "KozMinPr6N-Medium"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "SourceHanSans-Regular", "KozGoPr6N-Regular"]);
var fRoman = getFontSafe(["BodoniMT", "BodoniBT-Book", "AGaramondPro-Regular"]);
var fRomanIt = getFontSafe(["BodoniMT-Italic", "BodoniBT-BookItalic", "Garamond-Italic"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "Garamond", "BodoniMT"]);

var BLEED_L = -2.19;
var BLEED_T = 620.96;
var BLEED_W = 612.28;
var BLEED_H = 686.19;
var CENTER_X = 303.95;

// Manual line-broken profile texts guaranteeing ZERO leading punctuation (禁則完全準拠) & clean rag!
var profMatsuuraLines =
  "駒ヶ根市出身、伊那市在住。国立音楽大学\r" +
  "教育音楽学科卒業。フルートを石原利矩氏\r" +
  "に師事。「伊那フルートアンサンブル」代表、\r" +
  "フルートアンサンブル「ケ・セラ」指導、\r" +
  "「飯田ミュージックアカデミー」フルート科講師、\r" +
  "音楽教室 MUSIC STUDIO più 主宰。";

var profNishiuraLines =
  "長野県出身。13歳よりサクソフォンを始める。\r" +
  "国立音楽大学音楽学部ソリスト・コース卒業。\r" +
  "堀江裕介、林田和之、坂東邦宣、雲井雅人の\r" +
  "各氏に師事。第30回中部日本個人・重奏コン\r" +
  "テスト長野県大会金賞（1位）・本大会金賞。\r" +
  "第6回Kサクソフォンコンクール特別優秀賞。\r" +
  "2026年仏Gap音楽キャンプ修了（ディプロマ）。";

var profKusakabeLines =
  "長野県出身。国立音楽大学音楽学部器楽科\r" +
  "ピアノ専攻卒業。2010年より10回に亘り\r" +
  "チェコ・プラハのミュージックキャンプに参加し、\r" +
  "ソロ・室内楽・教育法のディプロマを取得。\r" +
  "多数の公演に出演。2020年シュターミッツ\r" +
  "四重奏団との共演CD「ZROD〜原点」を\r" +
  "リリース、好評発売中。";

function buildThreeColumnProfilesOrdered(typoLayer, topY, orderArray, colInk, colRole, colRule) {
  var marginL = 36.0;
  var colW = 166.0;
  var gap = 20.0;
  for (var i = 0; i < 3; i++) {
    var item = orderArray[i];
    var x = marginL + i * (colW + gap);
    var tfName = addPointText(typoLayer, item.name, x, topY, fSubMin, 12.0, colInk, 50, Justification.LEFT);
    alignOpticalLeft(tfName, x);
    alignOpticalTop(tfName, topY);

    var nameBounds = tfName.geometricBounds;
    var roleX = nameBounds[2] + 6.5;
    var tfRole = addPointText(typoLayer, item.role, roleX, topY - 2.0, fTsukuMin, 7.5, colRole, 60, Justification.LEFT);
    alignOpticalTop(tfRole, topY - 2.5);

    var tfBody = addPointText(typoLayer, item.body, x, topY - 19.5, fBodySans, 6.35, colInk, 5, Justification.LEFT);
    tfBody.textRange.characterAttributes.autoLeading = false;
    tfBody.textRange.characterAttributes.leading = 9.8;
    alignOpticalLeft(tfBody, x);
    alignOpticalTop(tfBody, topY - 17.5);

    if (i < 2) {
      var ruleX = x + colW + gap / 2.0;
      addLine(typoLayer, ruleX, topY - 1.0, ruleX, topY - 90.0, 0.35, colRule);
    }
  }
}

var pMat = { name: "松浦 美恵子", role: "フルート", en: "Flute", body: profMatsuuraLines };
var pNis = { name: "西浦 颯", role: "サクソフォン", en: "Saxophone", body: profNishiuraLines };
var pKus = { name: "日下部 かおり", role: "ピアノ", en: "Piano", body: profKusakabeLines };

// ============================================================================
// MEASURED 1:1:1 HEAD & PRESENCE SCALE RATIOS:
// From audit_coord_ruler.jpg pixel measurements:
// - Matsuura (1838x1263): head height = 670px (36.4% of width). At W = 186pt -> head = 67.7pt, H = 127.8pt
// - Nishiura (1922x2154): head height = 520px (27.1% of width). At W = 242pt -> head = 65.5pt, H = 271.2pt
// - Kusakabe (1315x2260): head height = 640px (48.7% of width). At W = 135pt -> head = 65.7pt, H = 232.0pt
// Notice how W=(186, 242, 135) gives IDENTICAL head heights (~66pt) for all 3 musicians!
// ============================================================================

// ============================================================================
// CONCEPT A (v2): 春光ボタニカル ＆ 均等トライアングル・アンサンブル
// ============================================================================
(function buildConceptA_v2() {
  var doc = app.open(new File(baseTemplate));
  var cInk = makeCMYK(52, 50, 52, 65);
  var cMuted = makeCMYK(42, 38, 42, 25);
  var cRose = makeCMYK(14, 76, 46, 2);
  var cSage = makeCMYK(58, 26, 62, 12);
  var cGold = makeCMYK(22, 34, 72, 6);

  fixExistingHeaderLayer(doc, cInk);

  var titleLayer = doc.layers.getByName("title");
  var bgLayer = doc.layers.add();
  bgLayer.name = "visual_stage";
  bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);

  var typoLayer = doc.layers.add();
  typoLayer.name = "typography";
  typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

  var grp = bgLayer.groupItems.add();
  placeImageExactRect(grp, ddir + "bg_concept_a_lumiere_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

  // Subtle translucent ivory pill glow behind top series header so blossoms don't reduce contrast
  var hdrGlow = grp.pathItems.roundedRectangle(609.0, 195.0, 220.0, 24.0, 10.0, 10.0);
  hdrGlow.filled = true;
  hdrGlow.fillColor = makeCMYK(1, 2, 4, 0);
  hdrGlow.opacity = 72.0;
  hdrGlow.stroked = false;

  // Equalized 1:1:1 Trio Placement!
  // Eye levels closely harmonized (tops at 468, 482, 468 -> gentle 14pt chamber trio arc, equal head size ~66pt!)
  // Bottoms softly enveloped by graduated warm-ecru mist around Y = 230..330 so Matsuura is elevated and equal!
  // 1. Nishiura (center): W=240pt -> head center X = 142 + 240*(570/1922) = 213pt -> shift left=152 so head center X = 223pt
  placeImageFitWidth(grp, ddir + "artist_nishiura_cmyk.psd", 154.0, 480.0, 238.0);
  // 2. Kusakabe (right of trio): W=135pt -> head center X = 278 + 135*(760/1315) = 356pt (gracefully covers Nishiura's extended hand!)
  placeImageFitWidth(grp, ddir + "artist_kusakabe_cmyk.psd", 280.0, 468.0, 134.0);
  // 3. Matsuura (left of trio, elevated to eye-level parity!): W=186pt -> head center X = -2 + 186*(1310/1838) = 130pt!
  // Look at the head X spacing: Matsuura=130pt, Nishiura=225pt, Kusakabe=358pt -> balanced, airy, and Matsuura's head top=462pt matches Kusakabe=468pt!
  placeImageFitWidth(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 462.0, 186.0);

  // Multi-step soft ecru mist gradient band from Y=335 down to Y=210 so all 3 torsos melt harmoniously at the same visual horizon!
  var mistSteps = 18;
  for (var m = 0; m < mistSteps; m++) {
    var t = m / (mistSteps - 1); // 0 at top (338), 1 at bottom (214)
    var yTop = 338.0 - t * 116.0;
    var band = grp.pathItems.rectangle(yTop, BLEED_L, BLEED_W, 14.0);
    band.filled = true;
    band.fillColor = makeCMYK(2, 3, 6, 0);
    band.stroked = false;
    band.opacity = 4.0 + t * t * 76.0;
  }

  // Solid clean ecru base below Y=222 for crystal-clear typography
  var veil = grp.pathItems.rectangle(224.0, BLEED_L, BLEED_W, 289.23);
  veil.filled = true;
  veil.fillColor = makeCMYK(2, 3, 6, 0);
  veil.opacity = 93.0;
  veil.stroked = false;

  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Right-side Hero Vertical Display Title shifted slightly left (heroX = 492) to avoid right cherry branch!
  var heroX = 490.0;
  var tfHaru = addPointText(typoLayer, "春", heroX, 540.0, fHeroMin, 76.0, cInk, 0, Justification.CENTER);
  alignOpticalCenterX(tfHaru, heroX);
  alignOpticalTop(tfHaru, 544.0);

  var tfSou = addPointText(typoLayer, "奏", heroX, 454.0, fHeroMin, 76.0, cInk, 0, Justification.CENTER);
  alignOpticalCenterX(tfSou, heroX);
  alignOpticalTop(tfSou, 458.0);

  // Ruby placed cleanly above/left-clear of branch
  var tfRuby = addPointText(typoLayer, "しゅんそう", heroX + 46.0, 536.0, fTsukuMin, 8.2, cRose, 220, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfRuby, 538.0);

  var tfEn = addPointText(typoLayer, "S H U N S O", heroX, 362.0, fGaramond, 8.2, cGold, 200, Justification.CENTER);
  alignOpticalCenterX(tfEn, heroX);

  addLine(typoLayer, 439.0, 542.0, 439.0, 330.0, 0.45, cGold);
  var tfSub = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 423.0, 540.0, fTsukuMin, 12.8, cInk, 115, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfSub, 540.0);

  // Equal Trio Credit Line directly beneath the 3 musicians
  var tfTrioCap = addPointText(typoLayer, "Flute  松浦 美恵子     ×     Saxophone  西浦 颯     ×     Piano  日下部 かおり", CENTER_X, 222.0, fSubMin, 9.2, cSage, 75, Justification.CENTER);
  alignOpticalCenterX(tfTrioCap, CENTER_X);

  // Mid-Lower Architectural Info Grid (Y = 206 down to 76)
  addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
  addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
  addLine(typoLayer, 298.0, 196.0, 298.0, 86.0, 0.35, cGold);

  var tfYear = addPointText(typoLayer, "2027", 38.0, 190.0, fRoman, 13.5, cGold, 120, Justification.LEFT);
  alignOpticalLeft(tfYear, 38.0);
  alignOpticalTop(tfYear, 193.0);

  var tfDate = addPointText(typoLayer, "4.18", 38.0, 174.0, fRoman, 46.0, cInk, 20, Justification.LEFT);
  alignOpticalLeft(tfDate, 38.0);
  alignOpticalTop(tfDate, 176.0);

  addPointText(typoLayer, "SUN", 134.0, 154.0, fRoman, 13.0, cRose, 140, Justification.LEFT);
  addPointText(typoLayer, "［日］", 168.0, 154.5, fTsukuMin, 9.5, cInk, 40, Justification.LEFT);
  addPointText(typoLayer, "開場 14:00  ／  開演 14:30", 134.0, 137.0, fSubMin, 11.2, cInk, 50, Justification.LEFT);

  var tfVenue = addPointText(typoLayer, "会場：サロンド タツ   飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 113.0, fBodySans, 7.6, cInk, 15, Justification.LEFT);
  alignOpticalLeft(tfVenue, 38.0);

  var tfPriceLabel = addPointText(typoLayer, "入場料：お1人様", 38.0, 91.0, fSubMin, 9.2, cInk, 30, Justification.LEFT);
  alignOpticalLeft(tfPriceLabel, 38.0);
  addPointText(typoLayer, "6,600", 116.0, 90.5, fRoman, 21.0, cInk, 20, Justification.LEFT);
  addPointText(typoLayer, "円（税込・全席自由）", 172.0, 91.0, fSubMin, 8.8, cInk, 25, Justification.LEFT);

  var tfProgHead = addPointText(typoLayer, "PROGRAM", 316.0, 192.0, fGaramond, 8.8, cGold, 260, Justification.LEFT);
  alignOpticalLeft(tfProgHead, 316.0);
  alignOpticalTop(tfProgHead, 193.0);

  var progText = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》　ほか";
  var tfProgA = addPointText(typoLayer, progText, 316.0, 174.0, fTsukuMin, 8.8, cInk, 35, Justification.LEFT);
  tfProgA.textRange.characterAttributes.autoLeading = false;
  tfProgA.textRange.characterAttributes.leading = 14.6;
  alignOpticalLeft(tfProgA, 316.0);
  alignOpticalTop(tfProgA, 178.0);

  var tfProgNote = addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます。", 316.0, 86.0, fBodySans, 6.2, cMuted, 15, Justification.LEFT);
  alignOpticalLeft(tfProgNote, 316.0);

  buildThreeColumnProfilesOrdered(typoLayer, 62.0, [pMat, pNis, pKus], cInk, cRose, cGold);

  doc.saveAs(new File(ddir + "draft_concept_A_v2.ai"));
  exportPng(doc, ddir + "preview_concept_A_v2.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

// ============================================================================
// CONCEPT B (v2): 春霞シルクスコア ＆ 全幅パノラマ完全対等トリオ
// ============================================================================
(function buildConceptB_v2() {
  var doc = app.open(new File(baseTemplate));
  var cInk = makeCMYK(58, 52, 48, 62);
  var cMuted = makeCMYK(42, 36, 38, 22);
  var cSakura = makeCMYK(12, 74, 40, 0);
  var cLeaf = makeCMYK(56, 20, 65, 8);
  var cGold = makeCMYK(22, 34, 74, 5);

  fixExistingHeaderLayer(doc, cInk);

  var titleLayer = doc.layers.getByName("title");
  var bgLayer = doc.layers.add();
  bgLayer.name = "visual_stage";
  bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);

  var typoLayer = doc.layers.add();
  typoLayer.name = "typography";
  typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

  var grp = bgLayer.groupItems.add();
  placeImageExactRect(grp, ddir + "bg_concept_c_harusai_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

  // Full-Width Equal 1:1:1 Trio Panorama!
  // Order: Left = Matsuura (Flute), Center = Nishiura (Sax, extended left arm naturally behind Kusakabe!), Right = Kusakabe (Piano)
  // Head centers evenly spaced across A4 width:
  // - Matsuura: left=2.0, W=196pt -> head=71pt, head center X = 2 + 196*(1310/1838) = 142pt, top=434pt
  // - Nishiura: left=226.0, W=256pt -> head=69pt, head center X = 226 + 256*(570/1922) = 302pt (DEAD CENTER!), top=442pt
  // - Kusakabe: left=386.0, W=143pt -> head=69.6pt, head center X = 386 + 143*(760/1315) = 468pt, top=434pt
  // Look at those 3 head centers: 142pt | 302pt | 468pt (spacings: 160pt and 166pt -> symmetrical to within 2mm!)
  // And head heights: 71pt | 69pt | 70pt (100% visually equal!)
  // And Nishiura's extended hand (reaches 226 + 256*0.86 = 446pt) tucks right behind Kusakabe's torso (386..529pt)! ZERO floating arm!
  placeImageFitWidth(grp, ddir + "artist_nishiura_cmyk.psd", 226.0, 442.0, 256.0);
  placeImageFitWidth(grp, ddir + "artist_kusakabe_cmyk.psd", 386.0, 436.0, 143.0);
  placeImageFitWidth(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 432.0, 198.0);

  // Smooth pearl-ivory mist rising from Y=318 down to Y=212 so all 3 figures share an identical soft horizon!
  var mistStepsB = 18;
  for (var mb = 0; mb < mistStepsB; mb++) {
    var tb = mb / (mistStepsB - 1);
    var yTopB = 318.0 - tb * 102.0;
    var bandB = grp.pathItems.rectangle(yTopB, BLEED_L, BLEED_W, 13.0);
    bandB.filled = true;
    bandB.fillColor = makeCMYK(1, 2, 5, 0);
    bandB.stroked = false;
    bandB.opacity = 5.0 + tb * tb * 80.0;
  }

  var veil = grp.pathItems.rectangle(222.0, BLEED_L, BLEED_W, 287.23);
  veil.filled = true;
  veil.fillColor = makeCMYK(1, 2, 5, 0);
  veil.opacity = 94.0;
  veil.stroked = false;

  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Centered Festive Classical Header
  var tfFr = addPointText(typoLayer, "Printemps en Trio", CENTER_X, 568.0, fRomanIt, 12.0, cGold, 110, Justification.CENTER);
  alignOpticalCenterX(tfFr, CENTER_X);

  var tfTitle = addPointText(typoLayer, "春  奏", CENTER_X, 548.0, fHeroMin, 62.0, cInk, 80, Justification.CENTER);
  alignOpticalCenterX(tfTitle, CENTER_X);
  alignOpticalTop(tfTitle, 550.0);

  var tfRubyB = addPointText(typoLayer, "― しゅんそう ―", CENTER_X, 481.0, fTsukuMin, 8.4, cSakura, 200, Justification.CENTER);
  alignOpticalCenterX(tfRubyB, CENTER_X);

  var tfSubB = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", CENTER_X, 463.0, fSubMin, 13.4, cInk, 130, Justification.CENTER);
  alignOpticalCenterX(tfSubB, CENTER_X);

  addLine(typoLayer, 184.0, 451.0, 424.0, 451.0, 0.4, cGold);

  // Individual aligned name captions directly below each artist on the mist horizon (X = 138, 304, 466)
  var cap1 = addPointText(typoLayer, "Flute  松浦 美恵子", 136.0, 221.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
  alignOpticalCenterX(cap1, 136.0);
  var cap2 = addPointText(typoLayer, "Saxophone  西浦 颯", 304.0, 221.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
  alignOpticalCenterX(cap2, 304.0);
  var cap3 = addPointText(typoLayer, "Piano  日下部 かおり", 468.0, 221.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
  alignOpticalCenterX(cap3, 468.0);

  // Symphonic Central Date & Program Layout (Y = 206 down to 76)
  addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
  addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
  addLine(typoLayer, 224.0, 196.0, 224.0, 86.0, 0.35, cGold);
  addLine(typoLayer, 396.0, 196.0, 396.0, 86.0, 0.35, cGold);

  // Program (Left block)
  var tfPhB = addPointText(typoLayer, "PROGRAM", 38.0, 192.0, fGaramond, 8.2, cLeaf, 220, Justification.LEFT);
  alignOpticalLeft(tfPhB, 38.0);
  alignOpticalTop(tfPhB, 193.0);
  var progShort = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》　ほか";
  var tfPrB = addPointText(typoLayer, progShort, 38.0, 175.0, fTsukuMin, 7.8, cInk, 15, Justification.LEFT);
  tfPrB.textRange.characterAttributes.autoLeading = false;
  tfPrB.textRange.characterAttributes.leading = 13.5;
  alignOpticalLeft(tfPrB, 38.0);
  alignOpticalTop(tfPrB, 178.0);
  addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます", 38.0, 86.0, fBodySans, 5.8, cMuted, 5, Justification.LEFT);

  // Date & Time (Center spotlight block)
  var cxMid = 310.0;
  var tfYrB = addPointText(typoLayer, "2027年", cxMid, 190.0, fTsukuMin, 10.5, cInk, 120, Justification.CENTER);
  alignOpticalCenterX(tfYrB, cxMid);
  var tfDtB = addPointText(typoLayer, "4/18", cxMid - 16.0, 174.0, fRoman, 42.0, cInk, 10, Justification.CENTER);
  alignOpticalCenterX(tfDtB, cxMid - 16.0);
  alignOpticalTop(tfDtB, 174.0);
  addPointText(typoLayer, "［日］", cxMid + 36.0, 162.0, fSubMin, 9.2, cInk, 20, Justification.LEFT);
  addPointText(typoLayer, "SUN", cxMid + 37.0, 146.0, fRoman, 11.5, cSakura, 100, Justification.LEFT);

  var tfTmB = addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", cxMid, 112.0, fSubMin, 10.5, cInk, 40, Justification.CENTER);
  alignOpticalCenterX(tfTmB, cxMid);

  // Venue & Ticket (Right block: baseline aligned cleanly!)
  addPointText(typoLayer, "会場：サロンド タツ", 410.0, 184.0, fSubMin, 10.0, cInk, 35, Justification.LEFT);
  addPointText(typoLayer, "飯田市銀座3-1-1 トップヒルズ第2D棟", 410.0, 169.0, fBodySans, 7.0, cInk, 10, Justification.LEFT);
  addLine(typoLayer, 410.0, 154.0, 570.0, 154.0, 0.3, cGold);
  addPointText(typoLayer, "入場料：お1人様 〈全席自由〉", 410.0, 138.0, fTsukuMin, 8.6, cInk, 30, Justification.LEFT);
  var tfPriceB = addPointText(typoLayer, "6,600", 410.0, 104.0, fRoman, 27.0, cInk, 15, Justification.LEFT);
  alignOpticalLeft(tfPriceB, 410.0);
  alignOpticalTop(tfPriceB, 124.0);
  addPointText(typoLayer, "円（税込）", 486.0, 105.0, fSubMin, 9.0, cInk, 20, Justification.LEFT);

  // Bottom 3-Column Profiles (exact same order: Matsuura | Nishiura | Kusakabe!)
  buildThreeColumnProfilesOrdered(typoLayer, 62.0, [pMat, pNis, pKus], cInk, cSakura, cGold);

  doc.saveAs(new File(ddir + "draft_concept_B_v2.ai"));
  exportPng(doc, ddir + "preview_concept_B_v2.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

// ============================================================================
// CONCEPT C (v2): パリ室内楽サロン・モダン ＆ 3連ラウンドアーチ完全均等ポートレート
// ============================================================================
(function buildConceptC_v2() {
  var doc = app.open(new File(baseTemplate));
  var cNavy = makeCMYK(88, 68, 36, 28);
  var cMuted = makeCMYK(58, 42, 30, 10);
  var cCoral = makeCMYK(10, 75, 42, 0);
  var cGold = makeCMYK(24, 34, 72, 6);
  var cArchBg = makeCMYK(4, 3, 7, 0);        // Warm luminous salon ecru inside arches

  fixExistingHeaderLayer(doc, cNavy);

  var titleLayer = doc.layers.getByName("title");
  var bgLayer = doc.layers.add();
  bgLayer.name = "visual_stage";
  bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);

  var typoLayer = doc.layers.add();
  typoLayer.name = "typography";
  typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

  var grp = bgLayer.groupItems.add();
  placeImageExactRect(grp, ddir + "bg_concept_3_french_modern_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Top Architectural Asymmetric Header (Y = 576 .. 436)
  // Left: Horizontal Sculptural Title + French Label; Middle-Right: Poetic Subtitle beneath cherry blossom branch
  addPointText(typoLayer, "CHAMBER MUSIC IN SPRING  —  SALON CONCERT", 38.0, 566.0, fGaramond, 7.6, cGold, 220, Justification.LEFT);
  var tfTitleC = addPointText(typoLayer, "春 奏", 38.0, 548.0, fHeroMin, 60.0, cNavy, 60, Justification.LEFT);
  alignOpticalLeft(tfTitleC, 36.0);
  alignOpticalTop(tfTitleC, 548.0);

  addPointText(typoLayer, "しゅんそう", 198.0, 534.0, fTsukuMin, 9.0, cCoral, 180, Justification.LEFT);
  addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 198.0, 512.0, fSubMin, 14.2, cNavy, 100, Justification.LEFT);
  addLine(typoLayer, 198.0, 498.0, 456.0, 498.0, 0.45, cGold);
  addPointText(typoLayer, "フルート・サクソフォン・ピアノが織りなす春の室内楽アンサンブル", 198.0, 484.0, fTsukuMin, 8.6, cMuted, 50, Justification.LEFT);

  // 3 IDENTICAL French Salon Arch Portrait Windows (100% Equal Width=162pt, Height=212pt, Gap=25pt!)
  // X positions: 36.0 | 223.0 | 410.0 (exact match to 3-column profile grid below!)
  var archW = 162.0;
  var archH = 210.0;
  var archTop = 446.0;
  var archXs = [36.0, 223.0, 410.0];

  // Inside each arch, head top is placed at Y = 426pt and head height = 65pt!
  // 1. Matsuura (arch center X = 117): W = 182pt -> head = 66pt, head center in image is 71.3% of W (129.7pt) -> left = 117 - 129.7 = -12.7pt (clipped cleanly inside arch!)
  //    Wait: bottom of Matsuura image at W=182 is H=125pt -> 428 - 125 = 303pt. To fill down to arch bottom (236pt) gracefully or match arch height, let's make archH = 182pt (top=440, bottom=258) and scale heads to 72pt so all 3 fill the exact arch from top to bottom!
  //    Let's verify math!
  //    If archTop = 442, archH = 178 -> archBottom = 264!
  //    For Matsuura to reach Y=264 from headTop=424 (span = 160pt): image H = 165pt -> W = 165 * (1838/1263) = 240pt -> head height = 240 * (670/1838) = 87.5pt.
  //    Let's match all 3 to head height = 80pt inside 178pt arches:
  //    - Matsuura: W = 220pt (H = 151pt), top = 422 -> bottom = 271, soft warm blush gradient at arch base! Head center X = 117 -> left = 117 - 220*(1310/1838) = -39.8pt.
  //    - Nishiura: W = 295pt (head = 295*520/1922 = 79.8pt! H = 330pt, clipped cleanly by arch bottom 264!), top = 422. Head center X = 304 -> left = 304 - 295*(570/1922) = 216.5pt.
  //    - Kusakabe: W = 164pt (head = 164*640/1315 = 79.8pt! H = 282pt, clipped cleanly by arch bottom 264!), top = 422. Head center X = 491 -> left = 491 - 164*(760/1315) = 396.2pt.
  //    ALL THREE HEADS ARE EXACTLY 80.0 pt TALL, IDENTICAL EYE LEVEL, IN THREE IDENTICAL 162x178pt SALON ARCHES!

  archTop = 442.0;
  archH = 176.0;
  var artistSpecs = [
    { file: ddir + "artist_matsuura_cmyk.psd", left: -39.8, top: 424.0, w: 220.0, tint: makeCMYK(4, 8, 8, 0) },
    { file: ddir + "artist_nishiura_cmyk.psd", left: 216.5, top: 424.0, w: 295.0, tint: makeCMYK(5, 3, 8, 0) },
    { file: ddir + "artist_kusakabe_cmyk.psd", left: 396.2, top: 424.0, w: 164.0, tint: makeCMYK(3, 7, 6, 0) }
  ];

  for (var a = 0; a < 3; a++) {
    var ax = archXs[a];
    // Background fill arch
    var bgArch = createArchPath(bgLayer, ax, archTop, archW, archH);
    bgArch.filled = true;
    bgArch.fillColor = artistSpecs[a].tint;
    bgArch.stroked = false;

    // Clipped artist group inside arch
    var aGrp = bgLayer.groupItems.add();
    placeImageFitWidth(aGrp, artistSpecs[a].file, artistSpecs[a].left, artistSpecs[a].top, artistSpecs[a].w);

    // Subtle bottom cream fade inside arch so Matsuura's lower edge & others blend smoothly
    for (var s = 0; s < 8; s++) {
      var st = s / 7.0;
      var sy = (archTop - archH) + 28.0 * (1.0 - st);
      var sb = aGrp.pathItems.rectangle(sy, ax, archW, 6.0);
      sb.filled = true;
      sb.fillColor = cArchBg;
      sb.stroked = false;
      sb.opacity = 12.0 + st * 78.0;
    }

    var maskArch = createArchPath(aGrp, ax, archTop, archW, archH);
    maskArch.filled = false;
    maskArch.stroked = false;
    maskArch.clipping = true;
    aGrp.clipped = true;

    // Delicate 0.55pt champagne-gold arch border frame on top
    var borderArch = createArchPath(bgLayer, ax, archTop, archW, archH);
    borderArch.filled = false;
    borderArch.stroked = true;
    borderArch.strokeWidth = 0.6;
    borderArch.strokeColor = cGold;
  }

  // Name & Instrument captions centered beneath each arch (Y = 252 .. 236)
  var archLabels = [
    { cx: 117.0, role: "FLUTE", name: "松浦 美恵子" },
    { cx: 304.0, role: "SAXOPHONE", name: "西浦 颯" },
    { cx: 491.0, role: "PIANO", name: "日下部 かおり" }
  ];
  for (var k = 0; k < 3; k++) {
    var rTf = addPointText(typoLayer, archLabels[k].role, archLabels[k].cx, 253.0, fGaramond, 7.0, cCoral, 180, Justification.CENTER);
    alignOpticalCenterX(rTf, archLabels[k].cx);
    var nTf = addPointText(typoLayer, archLabels[k].name, archLabels[k].cx, 238.0, fSubMin, 12.6, cNavy, 60, Justification.CENTER);
    alignOpticalCenterX(nTf, archLabels[k].cx);
  }

  // Clean Horizontal Info & Program Grid across Y = 222 .. 84
  addLine(typoLayer, 36.0, 222.0, 572.0, 222.0, 0.55, cNavy);
  addLine(typoLayer, 36.0, 84.0, 572.0, 84.0, 0.55, cNavy);
  addLine(typoLayer, 286.0, 212.0, 286.0, 94.0, 0.35, cGold);

  // Left half: Big Date, Time, Venue, Ticket
  var tfY3 = addPointText(typoLayer, "2027", 38.0, 207.0, fRoman, 12.5, cGold, 130, Justification.LEFT);
  alignOpticalLeft(tfY3, 38.0);
  alignOpticalTop(tfY3, 210.0);

  var tfD3 = addPointText(typoLayer, "04.18", 38.0, 192.0, fRoman, 42.0, cNavy, 15, Justification.LEFT);
  alignOpticalLeft(tfD3, 38.0);
  alignOpticalTop(tfD3, 193.0);

  addPointText(typoLayer, "SUN ［日］", 148.0, 176.0, fSubMin, 9.8, cCoral, 70, Justification.LEFT);
  addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", 148.0, 159.0, fSubMin, 10.6, cNavy, 35, Justification.LEFT);

  addPointText(typoLayer, "会場：サロンド タツ   長野県飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 131.0, fBodySans, 7.3, cNavy, 10, Justification.LEFT);

  addPointText(typoLayer, "入場料：お1人様", 38.0, 104.0, fTsukuMin, 9.0, cNavy, 30, Justification.LEFT);
  addPointText(typoLayer, "6,600", 114.0, 103.5, fRoman, 21.5, cNavy, 15, Justification.LEFT);
  addPointText(typoLayer, "円（税込・全席自由）", 172.0, 104.0, fTsukuMin, 8.6, cNavy, 20, Justification.LEFT);

  // Right half: Program (single clean block, zero 1-char orphans!)
  var tfPhC = addPointText(typoLayer, "PROGRAM", 304.0, 207.0, fGaramond, 8.2, cGold, 240, Justification.LEFT);
  alignOpticalLeft(tfPhC, 304.0);
  alignOpticalTop(tfPhC, 209.0);

  var progC =
    "エルガー：《愛の挨拶》《威風堂々》\r" +
    "グリーグ：《春によす》\r" +
    "プーランク：《フルート・ソナタ》《トリオ》\r" +
    "イベール：《2つの間奏曲》\r" +
    "サン＝サーンス：《白鳥》　ほか";
  var tfPrC = addPointText(typoLayer, progC, 304.0, 190.0, fTsukuMin, 8.6, cNavy, 30, Justification.LEFT);
  tfPrC.textRange.characterAttributes.autoLeading = false;
  tfPrC.textRange.characterAttributes.leading = 15.2;
  alignOpticalLeft(tfPrC, 304.0);
  alignOpticalTop(tfPrC, 194.0);

  addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます。", 304.0, 96.0, fBodySans, 6.2, cMuted, 10, Justification.LEFT);

  // Bottom 3-Column Profiles (Y = 68 down to -55) — concise bio without duplicate oversized header since names are above, or keep clean 3-column header for instant scanning!
  buildThreeColumnProfilesOrdered(typoLayer, 68.0, [pMat, pNis, pKus], cNavy, cCoral, cGold);

  doc.saveAs(new File(ddir + "draft_concept_C_v2.ai"));
  exportPng(doc, ddir + "preview_concept_C_v2.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

return "Built v2 equal-balance 3 concepts successfully";

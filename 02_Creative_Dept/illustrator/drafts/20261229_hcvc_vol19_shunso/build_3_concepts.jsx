// Build 3 Distinct Non-Mediocre Editorial Flyer Concepts for Hikari Cast Vision Concert Vol.19 "春奏 (Shunso)"
// Strictly CMYK, Commercial Pro OpenType Fonts, Printpac A4 Template Exact Coordinates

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

// Optical center helper using temporary outline bounds
function alignOpticalCenterX(item, targetCenterX) {
  if (item.typename === "TextFrame") {
    var dup = item.duplicate();
    var outl = dup.createOutline();
    var b = outl.geometricBounds; // [L, T, R, B]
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

// Close any currently open documents without touching original file
while (app.documents.length > 0) {
  app.documents[0].close(SaveOptions.DONOTSAVECHANGES);
}

var ddir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var baseTemplate = ddir + "backup_original_template.ai";

// Fonts
var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold", "SourceHanSerif-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium", "SourceHanSerif-Light"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium", "KozMinPr6N-Medium"]);
var fBoldMin = getFontSafe(["ShipporiMincho-SemiBold", "SourceHanSerif-SemiBold", "KozMinPr6N-Bold"]);
var fBodyMin = getFontSafe(["SourceHanSerif-Light", "KozMinPr6N-Regular", "YuMincho-Regular"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "SourceHanSans-Regular", "KozGoPr6N-Regular"]);
var fRoman = getFontSafe(["BodoniMT", "BodoniBT-Book", "AGaramondPro-Regular"]);
var fRomanIt = getFontSafe(["BodoniMT-Italic", "BodoniBT-BookItalic", "Garamond-Italic"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "Garamond", "BodoniMT"]);

// Template geometry constants
var BLEED_L = -2.19;
var BLEED_T = 620.96;
var BLEED_W = 612.28;
var BLEED_H = 686.19; // Down to COMMON_TOP (-65.23)
var TRIM_L = 6.31;
var TRIM_R = 601.59;
var CENTER_X = 303.95;

// Profile texts (Verified from 2026.11.08 official leaflet)
var profMatsuura = "駒ヶ根市出身、伊那市在住。国立音楽大学教育音楽学科卒業。フルートを石原利矩氏に師事。「伊那フルートアンサンブル」代表、フルートアンサンブル「ケ・セラ」指導、「飯田ミュージックアカデミー」フルート科講師、音楽教室 MUSIC STUDIO più（ぴゅう）主宰。";
var profNishiura = "長野県出身。13歳よりサクソフォンを始める。国立音楽大学音楽学部ソリスト・コース卒業。サクソフォンを堀江裕介、林田和之、坂東邦宣、雲井雅人の各氏に師事。第30回中部日本個人・重奏コンテスト長野県大会金賞（1位）・本大会金賞。第6回Kサクソフォンコンクール特別優秀賞。2026年フランスGapミュージックキャンプ修了（ディプロマ取得）。";
var profKusakabe = "長野県出身。国立音楽大学音楽学部器楽科ピアノ専攻卒業。2010年より10回に亘りチェコ共和国プラハで開催されるミュージックキャンプ・プラハに参加し、ピアノソロ・室内楽・ピアノ教育法のディプロマを取得。多数のコンサートに出演。2020年チェコの名門シュターミッツ四重奏団との初共演CD「ZROD〜原点」をリリース、好評発売中。";

function buildThreeColumnProfiles(typoLayer, topY, colInk, colRole, colRule) {
  var marginL = 36.0;
  var colW = 164.0;
  var gap = 22.0;
  var data = [
    { name: "松浦 美恵子", role: "フルート", en: "Flute", body: profMatsuura },
    { name: "西浦 颯", role: "サクソフォン", en: "Saxophone", body: profNishiura },
    { name: "日下部 かおり", role: "ピアノ", en: "Piano", body: profKusakabe }
  ];
  for (var i = 0; i < 3; i++) {
    var x = marginL + i * (colW + gap);
    var tfName = addPointText(typoLayer, data[i].name, x, topY, fSubMin, 12.2, colInk, 60, Justification.LEFT);
    alignOpticalLeft(tfName, x);
    alignOpticalTop(tfName, topY);

    var nameBounds = tfName.geometricBounds;
    var roleX = nameBounds[2] + 7.0;
    var tfRole = addPointText(typoLayer, data[i].role, roleX, topY - 2.0, fTsukuMin, 7.6, colRole, 80, Justification.LEFT);
    alignOpticalTop(tfRole, topY - 2.5);

    addAreaText(typoLayer, data[i].body, x, topY - 17.5, colW, 102.0, fBodySans, 6.4, 9.8, colInk, 10, Justification.LEFT);

    if (i < 2) {
      var ruleX = x + colW + gap / 2.0;
      addLine(typoLayer, ruleX, topY - 1.0, ruleX, topY - 115.0, 0.35, colRule);
    }
  }
}

// ============================================================================
// CONCEPT A: 春光ボタニカル ＆ 非対称アンサンブル (Suntory Hall CMG Editorial)
// ============================================================================
(function buildConceptA() {
  var doc = app.open(new File(baseTemplate));
  var cInk = makeCMYK(52, 50, 52, 65);       // Deep warm charcoal-brown
  var cMuted = makeCMYK(42, 38, 42, 25);     // Warm taupe gray
  var cRose = makeCMYK(14, 76, 46, 2);       // Refined spring sakura crimson
  var cSage = makeCMYK(58, 26, 62, 12);      // Spring sage leaf green
  var cGold = makeCMYK(22, 34, 72, 6);       // Champagne brass gold

  fixExistingHeaderLayer(doc, cInk);

  var titleLayer = doc.layers.getByName("title");
  var bgLayer = doc.layers.add();
  bgLayer.name = "visual_stage";
  bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);

  var typoLayer = doc.layers.add();
  typoLayer.name = "typography";
  typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

  // Clipped bleed group for background + 3 artists
  var grp = bgLayer.groupItems.add();
  placeImageExactRect(grp, ddir + "bg_concept_a_lumiere_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

  // Trio Ensemble Placement (overlapping naturally, no boxes!)
  // 1. Nishiura (Sax) center-left back (extended left arm tucked naturally behind Kusakabe)
  placeImageFitWidth(grp, ddir + "artist_nishiura_cmyk.psd", 150.0, 492.0, 212.0);
  // 2. Kusakabe (Piano) center-right front
  placeImageFitWidth(grp, ddir + "artist_kusakabe_cmyk.psd", 268.0, 480.0, 152.0);
  // 3. Matsuura (Flute) left full-bleed foreground
  placeImageFitWidth(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 412.0, 206.0);

  // Soft warm ecru band veil behind lower text zone for crisp contrast
  var veil = grp.pathItems.rectangle(212.0, BLEED_L, BLEED_W, 277.23);
  veil.filled = true;
  veil.fillColor = makeCMYK(2, 3, 6, 0);
  veil.opacity = 86.0;
  veil.stroked = false;

  // Clipping path on top of grp
  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Right-side Hero Vertical Display Title: 『春 奏』
  var heroX = 506.0;
  var tfHaru = addPointText(typoLayer, "春", heroX, 536.0, fHeroMin, 78.0, cInk, 0, Justification.CENTER);
  alignOpticalCenterX(tfHaru, heroX);
  alignOpticalTop(tfHaru, 540.0);

  var tfSou = addPointText(typoLayer, "奏", heroX, 448.0, fHeroMin, 78.0, cInk, 0, Justification.CENTER);
  alignOpticalCenterX(tfSou, heroX);
  alignOpticalTop(tfSou, 452.0);

  // Vertical ruby & English accent beside Hero Title
  var tfRuby = addPointText(typoLayer, "しゅんそう", heroX + 51.0, 520.0, fTsukuMin, 8.8, cRose, 260, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfRuby, 528.0);

  var tfEn = addPointText(typoLayer, "S H U N S O", heroX, 354.0, fGaramond, 8.5, cGold, 220, Justification.CENTER);
  alignOpticalCenterX(tfEn, heroX);

  // Vertical poetic subtitle to the left of Hero Title with hairline
  addLine(typoLayer, 450.0, 538.0, 450.0, 326.0, 0.45, cGold);
  var tfSub = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 432.0, 536.0, fTsukuMin, 13.2, cInk, 120, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfSub, 536.0);

  // Subtle Trio Instrument Caption above info rule
  var tfTrioCap = addPointText(typoLayer, "Flute  松浦 美恵子    ×    Saxophone  西浦 颯    ×    Piano  日下部 かおり", CENTER_X, 220.0, fTsukuMin, 8.8, cSage, 90, Justification.CENTER);
  alignOpticalCenterX(tfTrioCap, CENTER_X);

  // Mid-Lower Architectural Info Grid (Y = 206 down to 76)
  addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
  addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
  addLine(typoLayer, 298.0, 196.0, 298.0, 86.0, 0.35, cGold);

  // Left Column: Date, Time, Venue, Ticket
  var tfYear = addPointText(typoLayer, "2027", 38.0, 190.0, fRoman, 13.5, cGold, 120, Justification.LEFT);
  alignOpticalLeft(tfYear, 38.0);
  alignOpticalTop(tfYear, 193.0);

  var tfDate = addPointText(typoLayer, "4.18", 38.0, 174.0, fRoman, 46.0, cInk, 20, Justification.LEFT);
  alignOpticalLeft(tfDate, 38.0);
  alignOpticalTop(tfDate, 176.0);

  var tfSun = addPointText(typoLayer, "SUN", 134.0, 154.0, fRoman, 13.0, cRose, 140, Justification.LEFT);
  var tfNichiyo = addPointText(typoLayer, "［日］", 168.0, 154.5, fTsukuMin, 9.5, cInk, 40, Justification.LEFT);

  var tfTime = addPointText(typoLayer, "開場 14:00  ／  開演 14:30", 134.0, 137.0, fSubMin, 11.2, cInk, 50, Justification.LEFT);

  var tfVenue = addPointText(typoLayer, "会場：サロンド タツ   飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 113.0, fBodySans, 7.6, cInk, 20, Justification.LEFT);
  alignOpticalLeft(tfVenue, 38.0);

  var tfPriceLabel = addPointText(typoLayer, "入場料：お1人様", 38.0, 91.0, fSubMin, 9.2, cInk, 40, Justification.LEFT);
  alignOpticalLeft(tfPriceLabel, 38.0);
  var tfPriceNum = addPointText(typoLayer, "6,600", 116.0, 92.0, fRoman, 21.0, cInk, 20, Justification.LEFT);
  var tfPriceYen = addPointText(typoLayer, "円（税込・全席自由）", 171.0, 91.0, fSubMin, 8.8, cInk, 30, Justification.LEFT);

  // Right Column: Program
  var tfProgHead = addPointText(typoLayer, "PROGRAM", 316.0, 192.0, fGaramond, 8.8, cGold, 260, Justification.LEFT);
  alignOpticalLeft(tfProgHead, 316.0);
  alignOpticalTop(tfProgHead, 193.0);

  var progText = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》　ほか";
  addAreaText(typoLayer, progText, 316.0, 178.0, 254.0, 84.0, fTsukuMin, 8.8, 14.6, cInk, 35, Justification.LEFT);

  var tfProgNote = addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます。", 316.0, 86.0, fBodySans, 6.2, cMuted, 20, Justification.LEFT);
  alignOpticalLeft(tfProgNote, 316.0);

  // Bottom 3-Column Profiles (Y = 62 down to -55)
  buildThreeColumnProfiles(typoLayer, 63.0, cInk, cRose, cGold);

  doc.saveAs(new File(ddir + "draft_concept_A.ai"));
  exportPng(doc, ddir + "preview_concept_A.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

// ============================================================================
// CONCEPT B: 春霞シルクスコア ＆ センター祝祭シンフォニー (Tokyo Harusai x Vol.18 Evolution)
// ============================================================================
(function buildConceptB() {
  var doc = app.open(new File(baseTemplate));
  var cInk = makeCMYK(58, 52, 48, 62);       // Refined classic sepia-black
  var cMuted = makeCMYK(42, 36, 38, 22);
  var cSakura = makeCMYK(12, 74, 40, 0);     // Bright festive cherry rose
  var cLeaf = makeCMYK(56, 20, 65, 8);       // Fresh young leaf green
  var cGold = makeCMYK(22, 34, 74, 5);       // Warm gold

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

  // Harmonious Trio Stage across the flowing silk ribbons
  // Center: Kusakabe (Piano), Right: Nishiura (Sax - arm extending naturally off right bleed!), Left: Matsuura (Flute)
  placeImageFitWidth(grp, ddir + "artist_nishiura_cmyk.psd", 386.0, 442.0, 232.0);
  placeImageFitWidth(grp, ddir + "artist_kusakabe_cmyk.psd", 224.0, 448.0, 156.0);
  placeImageFitWidth(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 408.0, 222.0);

  var veil = grp.pathItems.rectangle(210.0, BLEED_L, BLEED_W, 275.23);
  veil.filled = true;
  veil.fillColor = makeCMYK(1, 2, 5, 0);
  veil.opacity = 88.0;
  veil.stroked = false;

  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Centered Festive Classical Header
  var tfFr = addPointText(typoLayer, "Printemps en Trio", CENTER_X, 566.0, fRomanIt, 12.5, cGold, 110, Justification.CENTER);
  alignOpticalCenterX(tfFr, CENTER_X);

  var tfTitle = addPointText(typoLayer, "春  奏", CENTER_X, 544.0, fHeroMin, 64.0, cInk, 80, Justification.CENTER);
  alignOpticalCenterX(tfTitle, CENTER_X);
  alignOpticalTop(tfTitle, 548.0);

  var tfRubyB = addPointText(typoLayer, "― しゅんそう ―", CENTER_X, 474.0, fTsukuMin, 8.6, cSakura, 200, Justification.CENTER);
  alignOpticalCenterX(tfRubyB, CENTER_X);

  var tfSubB = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", CENTER_X, 456.0, fSubMin, 13.8, cInk, 140, Justification.CENTER);
  alignOpticalCenterX(tfSubB, CENTER_X);

  // Subtle decorative gold diamond hairline under subtitle
  addLine(typoLayer, 174.0, 444.0, 434.0, 444.0, 0.4, cGold);

  // Symphonic Central Date & Program Layout (Y = 206 down to 76)
  addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
  addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);

  // Left: Program list, Center: Big Date, Right: Venue & Ticket
  addLine(typoLayer, 224.0, 196.0, 224.0, 86.0, 0.35, cGold);
  addLine(typoLayer, 396.0, 196.0, 396.0, 86.0, 0.35, cGold);

  // Program (Left block)
  var tfPhB = addPointText(typoLayer, "PROGRAM", 38.0, 192.0, fGaramond, 8.2, cLeaf, 220, Justification.LEFT);
  alignOpticalLeft(tfPhB, 38.0);
  alignOpticalTop(tfPhB, 193.0);
  var progShort = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》 ほか";
  addAreaText(typoLayer, progShort, 38.0, 179.0, 180.0, 92.0, fTsukuMin, 7.8, 13.6, cInk, 15, Justification.LEFT);
  addPointText(typoLayer, "※曲目は変更となる場合がございます", 38.0, 86.0, fBodySans, 5.8, cMuted, 10, Justification.LEFT);

  // Date & Time (Center spotlight block: X = 224..396, center = 310)
  var cxMid = 310.0;
  var tfYrB = addPointText(typoLayer, "2027年", cxMid, 190.0, fTsukuMin, 10.5, cInk, 120, Justification.CENTER);
  alignOpticalCenterX(tfYrB, cxMid);
  var tfDtB = addPointText(typoLayer, "4/18", cxMid - 12.0, 174.0, fRoman, 42.0, cInk, 10, Justification.CENTER);
  alignOpticalCenterX(tfDtB, cxMid - 14.0);
  alignOpticalTop(tfDtB, 174.0);
  addPointText(typoLayer, "SUN", cxMid + 34.0, 146.0, fRoman, 11.5, cSakura, 100, Justification.LEFT);
  addPointText(typoLayer, "［日］", cxMid + 33.0, 161.0, fSubMin, 9.0, cInk, 20, Justification.LEFT);

  var tfTmB = addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", cxMid, 114.0, fSubMin, 10.5, cInk, 40, Justification.CENTER);
  alignOpticalCenterX(tfTmB, cxMid);

  // Venue & Ticket (Right block: X = 410..572)
  addPointText(typoLayer, "会場：サロンド タツ", 410.0, 184.0, fSubMin, 10.0, cInk, 40, Justification.LEFT);
  addPointText(typoLayer, "飯田市銀座3-1-1 トップヒルズ第2D棟", 410.0, 169.0, fBodySans, 7.0, cInk, 10, Justification.LEFT);
  addLine(typoLayer, 410.0, 154.0, 570.0, 154.0, 0.3, cGold);
  addPointText(typoLayer, "お1人様 〈全席自由〉", 410.0, 138.0, fTsukuMin, 8.8, cInk, 40, Justification.LEFT);
  addPointText(typoLayer, "6,600", 410.0, 118.0, fRoman, 28.0, cInk, 20, Justification.LEFT);
  addPointText(typoLayer, "円（税込）", 488.0, 103.0, fSubMin, 9.0, cInk, 20, Justification.LEFT);

  // Bottom 3-Column Profiles
  buildThreeColumnProfiles(typoLayer, 63.0, cInk, cSakura, cGold);

  doc.saveAs(new File(ddir + "draft_concept_B.ai"));
  exportPng(doc, ddir + "preview_concept_B.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

// ============================================================================
// CONCEPT C: パリ室内楽サロン・モダン (Oji Hall / French Prussian Navy & Sakura)
// ============================================================================
(function buildConceptC() {
  var doc = app.open(new File(baseTemplate));
  var cNavy = makeCMYK(88, 68, 36, 28);      // Sophisticated French Prussian Navy
  var cMuted = makeCMYK(58, 42, 30, 10);     // Slate blue-gray
  var cCoral = makeCMYK(10, 75, 42, 0);      // Parisian spring blossom coral
  var cCeladon = makeCMYK(58, 18, 44, 4);    // Celadon sage
  var cGold = makeCMYK(24, 34, 72, 6);       // Fine brass gold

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

  // Right 64% Visual Stage (X = 195 .. 610) beneath the upper-right cherry branch!
  // Nishiura center-right, Kusakabe right-front, Matsuura mid-left playing toward center
  placeImageFitWidth(grp, ddir + "artist_nishiura_cmyk.psd", 285.0, 468.0, 204.0);
  placeImageFitWidth(grp, ddir + "artist_kusakabe_cmyk.psd", 412.0, 456.0, 148.0);
  placeImageFitWidth(grp, ddir + "artist_matsuura_cmyk.psd", 162.0, 396.0, 186.0);

  var veil = grp.pathItems.rectangle(192.0, BLEED_L, BLEED_W, 257.23);
  veil.filled = true;
  veil.fillColor = makeCMYK(2, 1, 4, 0);
  veil.opacity = 88.0;
  veil.stroked = false;

  var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
  clip.filled = false;
  clip.stroked = false;
  clip.clipping = true;
  grp.clipped = true;

  // Asymmetric Left Editorial Column (X = 38 .. 190) — Oji Hall / JAGDA Swiss-Japanese Grid
  addLine(typoLayer, 38.0, 560.0, 176.0, 560.0, 0.6, cNavy);
  var tfEdition = addPointText(typoLayer, "CHAMBER MUSIC IN SPRING", 38.0, 548.0, fGaramond, 7.2, cGold, 220, Justification.LEFT);
  alignOpticalLeft(tfEdition, 38.0);

  // Sculptural Vertical Title on Left Architectural Axis
  var leftHeroX = 88.0;
  var tfH3 = addPointText(typoLayer, "春", leftHeroX, 526.0, fHeroMin, 74.0, cNavy, 0, Justification.CENTER);
  alignOpticalCenterX(tfH3, leftHeroX);
  alignOpticalTop(tfH3, 528.0);

  var tfS3 = addPointText(typoLayer, "奏", leftHeroX, 442.0, fHeroMin, 74.0, cNavy, 0, Justification.CENTER);
  alignOpticalCenterX(tfS3, leftHeroX);
  alignOpticalTop(tfS3, 444.0);

  var tfR3 = addPointText(typoLayer, "しゅんそう", 42.0, 518.0, fTsukuMin, 8.2, cCoral, 240, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfR3, 520.0);

  var tfSub3 = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 150.0, 526.0, fTsukuMin, 12.6, cNavy, 110, Justification.LEFT, TextOrientation.VERTICAL);
  alignOpticalTop(tfSub3, 526.0);
  addLine(typoLayer, 168.0, 526.0, 168.0, 310.0, 0.35, cGold);

  // Date & Ticket in Left Column below Vertical Title
  addLine(typoLayer, 38.0, 336.0, 152.0, 336.0, 0.4, cCoral);
  var tfY3 = addPointText(typoLayer, "2027", 38.0, 320.0, fRoman, 12.0, cGold, 140, Justification.LEFT);
  alignOpticalLeft(tfY3, 38.0);
  var tfD3 = addPointText(typoLayer, "04.18", 38.0, 304.0, fRoman, 40.0, cNavy, 15, Justification.LEFT);
  alignOpticalLeft(tfD3, 38.0);
  alignOpticalTop(tfD3, 304.0);
  addPointText(typoLayer, "SUN ［日］", 38.0, 254.0, fSubMin, 9.5, cCoral, 80, Justification.LEFT);
  addPointText(typoLayer, "14:00 開場 ／ 14:30 開演", 38.0, 236.0, fSubMin, 10.0, cNavy, 30, Justification.LEFT);

  // Clean horizontal band across Y = 192 .. 76 for Program & Venue/Price
  addLine(typoLayer, 36.0, 192.0, 572.0, 192.0, 0.5, cNavy);
  addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cNavy);
  addLine(typoLayer, 260.0, 182.0, 260.0, 86.0, 0.35, cGold);

  // Left half of band: Venue & Ticket
  addPointText(typoLayer, "VENUE & TICKET", 38.0, 178.0, fGaramond, 7.8, cGold, 220, Justification.LEFT);
  addPointText(typoLayer, "会場：サロンド タツ", 38.0, 160.0, fSubMin, 10.5, cNavy, 40, Justification.LEFT);
  addPointText(typoLayer, "長野県飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 144.0, fBodySans, 7.2, cNavy, 15, Justification.LEFT);
  addPointText(typoLayer, "入場料：お1人様", 38.0, 118.0, fTsukuMin, 9.0, cNavy, 30, Justification.LEFT);
  addPointText(typoLayer, "6,600", 114.0, 119.0, fRoman, 24.0, cNavy, 20, Justification.LEFT);
  addPointText(typoLayer, "円（税込・全席自由）", 176.0, 118.0, fTsukuMin, 8.5, cNavy, 20, Justification.LEFT);

  // Right half of band: Program in 2 sub-columns
  addPointText(typoLayer, "PROGRAM", 278.0, 178.0, fGaramond, 7.8, cGold, 220, Justification.LEFT);
  var progCol1 = "エルガー：《愛の挨拶》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》\rイベール：《2つの間奏曲》";
  var progCol2 = "サン＝サーンス：《白鳥》\rプーランク：《トリオ》\rエルガー：《威風堂々》　ほか\r※曲目・曲順は変更となる場合がございます";
  addAreaText(typoLayer, progCol1, 278.0, 166.0, 142.0, 82.0, fTsukuMin, 8.2, 14.5, cNavy, 20, Justification.LEFT);
  addAreaText(typoLayer, progCol2, 426.0, 166.0, 148.0, 82.0, fTsukuMin, 8.2, 14.5, cNavy, 20, Justification.LEFT);

  // Bottom 3-Column Profiles
  buildThreeColumnProfiles(typoLayer, 63.0, cNavy, cCoral, cGold);

  doc.saveAs(new File(ddir + "draft_concept_C.ai"));
  exportPng(doc, ddir + "preview_concept_C.png", 180);
  doc.close(SaveOptions.DONOTSAVECHANGES);
})();

return "Built and exported 3 concepts successfully";

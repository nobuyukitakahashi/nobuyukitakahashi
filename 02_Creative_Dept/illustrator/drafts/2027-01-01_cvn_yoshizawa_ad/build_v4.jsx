// Build v4: Free-Concept Editorial x Modern Japanese PR Version (W123 x H87mm CMYK)
// Breaks away from full gold background: Clean ivory washi white + deep cvn emerald + crimson/gold mizuhiki accents
// Asymmetric split: Left = New Year Typography + Dual Brand Cards (Hikari Cast Vision & cvn NEWS), Right = Celebratory Kimono Duo Stage
// Source: 2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm.ai (read-only official logos, PSD, trim marks)
// Output: 2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm_v4.ai + preview PNG

#target illustrator

var srcPath = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm.ai";
var outAiPath = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm_v4.ai";
var previewPngPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2027-01-01_cvn_yoshizawa_ad/v4_adframe_preview.png";

function cmyk(c, m, y, k) {
  var col = new CMYKColor();
  col.cyan = c; col.magenta = m; col.yellow = y; col.black = k;
  return col;
}

function getFont(names) {
  for (var i = 0; i < names.length; i++) {
    try { return app.textFonts.getByName(names[i]); } catch (e) {}
  }
  return app.textFonts[0];
}

function moveAndScaleToBox(item, targetCenterX, targetCenterY, targetWidth) {
  var b = item.geometricBounds;
  var w = b[2] - b[0];
  var scalePct = (targetWidth / w) * 100;
  item.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
  var nb = item.geometricBounds;
  item.translate(targetCenterX - (nb[0] + nb[2]) / 2, targetCenterY - (nb[1] + nb[3]) / 2);
}

function moveLeftAlignToBox(item, targetLeftX, targetCenterY, targetWidth) {
  var b = item.geometricBounds;
  var w = b[2] - b[0];
  var scalePct = (targetWidth / w) * 100;
  item.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
  var nb = item.geometricBounds;
  item.translate(targetLeftX - nb[0], targetCenterY - (nb[1] + nb[3]) / 2);
}

function moveRightAlignToBox(item, targetRightX, targetCenterY, targetWidth) {
  var b = item.geometricBounds;
  var w = b[2] - b[0];
  var scalePct = (targetWidth / w) * 100;
  item.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
  var nb = item.geometricBounds;
  item.translate(targetRightX - nb[2], targetCenterY - (nb[1] + nb[3]) / 2);
}

function addText(layer, text, x, y, font, size, color, align, tracking) {
  var tf = layer.textFrames.add();
  tf.contents = text;
  tf.left = x;
  tf.top = y;
  var attr = tf.textRange.characterAttributes;
  attr.textFont = font;
  attr.size = size;
  attr.fillColor = color;
  if (tracking !== undefined) attr.tracking = tracking;
  if (align) tf.textRange.paragraphAttributes.justification = align;
  return tf;
}

// Exact visual ink-bounds measurement via temporary outlined duplicate (preserves editable live text)
function getVisualBounds(tf) {
  var dup = tf.duplicate();
  var outlined = dup.createOutline();
  var b = outlined.geometricBounds;
  outlined.remove();
  return b;
}

function centerTextInBox(tf, cx, cy) {
  var b = getVisualBounds(tf);
  tf.translate(cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2);
}

function alignTextLeftCenterY(tf, leftX, cy) {
  var b = getVisualBounds(tf);
  tf.translate(leftX - b[0], cy - (b[1] + b[3]) / 2);
}

function alignTextRightCenterY(tf, rightX, cy) {
  var b = getVisualBounds(tf);
  tf.translate(rightX - b[2], cy - (b[1] + b[3]) / 2);
}

function placeCroppedPSD(layer, srcPsdFile, u1, u2, v1, v2, destCenterX, destBottomY, destHeight) {
  var fullH = destHeight / (v2 - v1);
  var fullW = fullH * 2.0;
  var sliceW = fullW * (u2 - u1);
  var sliceH = destHeight;

  var grp = layer.groupItems.add();
  var placed = grp.placedItems.add();
  placed.file = srcPsdFile;
  placed.width = fullW;
  placed.height = fullH;

  var destLeft = destCenterX - sliceW / 2;
  var destTop = destBottomY + sliceH;
  placed.left = destLeft - u1 * fullW;
  placed.top = destTop + v1 * fullH;

  var mask = grp.pathItems.rectangle(destTop, destLeft, sliceW, sliceH);
  mask.filled = false; mask.stroked = false; mask.clipping = true;
  grp.clipped = true;
  return grp;
}

// Draw a smooth decorative Bezier curve (mizuhiki ribbon style)
function addCurve(layer, pts, strokeCol, width, opacity) {
  var p = layer.pathItems.add();
  p.filled = false;
  p.stroked = true;
  p.strokeColor = strokeCol;
  p.strokeWidth = width;
  if (opacity !== undefined) p.opacity = opacity;
  for (var i = 0; i < pts.length; i++) {
    var pt = p.pathPoints.add();
    pt.anchor = pts[i].a;
    pt.leftDirection = pts[i].l || pts[i].a;
    pt.rightDirection = pts[i].r || pts[i].a;
    pt.pointType = PointType.SMOOTH;
  }
  return p;
}

// Open source document
var doc = app.open(new File(srcPath));

// Coordinates of 123x87mm trim frame
var L = 102.71, T = -286.01, R = 451.37, B = -532.62;
var W = R - L; // 348.66pt (123mm)
var H = T - B; // 246.61pt (87mm)
var BLEED = 8.504; // 3mm
var BL = L - BLEED, BT = T + BLEED, BR = R + BLEED, BB = B - BLEED;
var BW = BR - BL, BH = BT - BB;
var SL = L + 12.0, SR = R - 12.0;

// Official assets from source
var srcLayer = doc.layers.getByName("レイヤー 3");
var origCvnLogo    = srcLayer.pageItems[0];
var origHikariLogo = srcLayer.pageItems[4];
var origNewsBadge  = srcLayer.pageItems[8];
var psdFile        = srcLayer.pageItems[9].file;

// Fonts
var fMinchoSB = getFont(["ShipporiMincho-SemiBold", "SourceHanSerif-SemiBold", "YuMincho-Demibold", "KozMinPr6N-Bold"]);
var fMinchoM  = getFont(["ShipporiMincho-Medium", "SourceHanSerif-Medium", "YuMincho-Regular"]);
var fSansH    = getFont(["SourceHanSansJP-Heavy", "KozGoPr6N-Heavy", "SourceHanSansJP-Bold"]);
var fSansB    = getFont(["SourceHanSansJP-Bold", "SourceHanSans-Bold", "KozGoPr6N-Bold"]);
var fSansM    = getFont(["SourceHanSansJP-Medium", "SourceHanSans-Medium", "KozGoPr6N-Medium"]);
var fDinB     = getFont(["DIN2014-Bold", "Montserrat-Bold", "SourceHanSansJP-Heavy"]);
var fMontB    = getFont(["Montserrat-Bold", "DIN2014-Bold", "SourceHanSansJP-Bold"]);
var fMontM    = getFont(["Montserrat-Medium", "DIN2014-Regular", "SourceHanSansJP-Medium"]);

// Palette (CMYK - Crisp Editorial Ivory x Deep CVN Emerald x Warm Champagne Gold x Crimson)
var colIvory       = cmyk(1, 1, 4, 0);
var colSoftChamp   = cmyk(2, 4, 14, 0);
var colSoftSakura  = cmyk(0, 8, 5, 0);
var colSoftMint    = cmyk(10, 0, 8, 0);
var colCvnGreen    = cmyk(90, 0, 70, 0);
var colDeepEmerald = cmyk(94, 24, 76, 40);
var colDarkTeal    = cmyk(90, 30, 68, 52);
var colCrimson     = cmyk(6, 92, 82, 2);
var colGold        = cmyk(16, 35, 80, 6);
var colGoldBright  = cmyk(4, 24, 86, 0);
var colOrangeGold  = cmyk(6, 51, 90, 0);
var colWhite       = cmyk(0, 0, 0, 0);
var colInk         = cmyk(0, 0, 0, 92);
var colSubInk      = cmyk(0, 0, 0, 62);
var colBorder      = cmyk(10, 12, 22, 0);

// Structured layers
var layBg     = doc.layers.add(); layBg.name = "v4_background_graphic";
var layChars  = doc.layers.add(); layChars.name = "v4_right_stage_chars";
var layLeft   = doc.layers.add(); layLeft.name = "v4_editorial_brands";

// --- 1. BACKGROUND & MODERN JAPANESE GRAPHIC GEOMETRY (Clipped to 3mm bleed) ---
var bgClipGrp = layBg.groupItems.add();

// Base clean washi-ivory canvas
var canvas = bgClipGrp.pathItems.rectangle(BT, BL, BW, BH);
canvas.filled = true; canvas.fillColor = colIvory; canvas.stroked = false;

// Right celebratory stage: Diagonal soft champagne-gold sunrise panel (gives asymmetric dynamic energy)
var rightPanel = bgClipGrp.pathItems.add();
rightPanel.setEntirePath([
  [330, BT],
  [BR, BT],
  [BR, BB],
  [292, BB]
]);
rightPanel.closed = true;
rightPanel.filled = true;
rightPanel.fillColor = colSoftChamp;
rightPanel.stroked = false;

// Subtle luminous sakura-white sunrise circle framed directly behind the kimono duo (clear of top-right cvn logo!)
var sunCircle = bgClipGrp.pathItems.ellipse(-332, 316, 138, 138);
sunCircle.filled = true;
sunCircle.fillColor = colWhite;
sunCircle.opacity = 82;
sunCircle.stroked = true;
sunCircle.strokeColor = colGold;
sunCircle.strokeWidth = 0.7;

// Secondary delicate outer gold ring around the sunrise circle
var sunRing = bgClipGrp.pathItems.ellipse(-327, 311, 148, 148);
sunRing.filled = false;
sunRing.stroked = true;
sunRing.strokeColor = colGold;
sunRing.strokeWidth = 0.45;
sunRing.opacity = 50;

// Subtle geometric diagonal light-ray ribbons (symbolizing "Hikari" / optical fiber light)
var ray1 = bgClipGrp.pathItems.add();
ray1.setEntirePath([[326, BT], [334, BT], [296, BB], [288, BB]]);
ray1.closed = true; ray1.filled = true; ray1.fillColor = colCvnGreen; ray1.opacity = 12; ray1.stroked = false;

var ray2 = bgClipGrp.pathItems.add();
ray2.setEntirePath([[319, BT], [322, BT], [284, BB], [281, BB]]);
ray2.closed = true; ray2.filled = true; ray2.fillColor = colOrangeGold; ray2.opacity = 22; ray2.stroked = false;

// Delicate diamond confetti accents (modern Japanese motif, sparse and tasteful)
var diamonds = [
  [325, -305, 4.5, colGold, 55],
  [442, -335, 3.8, colCrimson, 45],
  [318, -372, 3.2, colCvnGreen, 40],
  [444, -468, 4.2, colGold, 60],
  [308, -495, 3.5, colOrangeGold, 45],
  [436, -514, 3.0, colCvnGreen, 45]
];
for (var di = 0; di < diamonds.length; di++) {
  var dm = diamonds[di];
  var r = dm[2];
  var dp = bgClipGrp.pathItems.add();
  dp.setEntirePath([[dm[0], dm[1] + r], [dm[0] + r, dm[1]], [dm[0], dm[1] - r], [dm[0] - r, dm[1]]]);
  dp.closed = true; dp.filled = true; dp.fillColor = dm[3]; dp.opacity = dm[4]; dp.stroked = false;
}

// Top tricolor modern mizuhiki edge bar (3.2pt along top trim edge + bleed)
var topBarH = BLEED + 2.8;
var topBar1 = bgClipGrp.pathItems.rectangle(BT, BL, 232, topBarH);
topBar1.filled = true; topBar1.fillColor = colCvnGreen; topBar1.stroked = false;
var topBar2 = bgClipGrp.pathItems.rectangle(BT, BL + 232, 68, topBarH);
topBar2.filled = true; topBar2.fillColor = colOrangeGold; topBar2.stroked = false;
var topBar3 = bgClipGrp.pathItems.rectangle(BT, BL + 300, BW - 300, topBarH);
topBar3.filled = true; topBar3.fillColor = colCrimson; topBar3.stroked = false;

// Bottom subtle emerald anchor line
var botBar = bgClipGrp.pathItems.rectangle(B + 1.6, BL, BW, BLEED + 1.6);
botBar.filled = true; botBar.fillColor = colDeepEmerald; botBar.stroked = false;

// Flowing Mizuhiki curves sweeping gracefully across the lower-right character stage
addCurve(bgClipGrp, [
  { a: [298, -488], l: [298, -488], r: [338, -476] },
  { a: [386, -502], l: [362, -496], r: [414, -508] },
  { a: [462, -486], l: [440, -496], r: [462, -486] }
], colGold, 1.3, 75);

addCurve(bgClipGrp, [
  { a: [295, -494], l: [295, -494], r: [340, -482] },
  { a: [388, -507], l: [364, -501], r: [416, -513] },
  { a: [462, -492], l: [442, -502], r: [462, -492] }
], colCrimson, 0.9, 65);

addCurve(bgClipGrp, [
  { a: [293, -499], l: [293, -499], r: [342, -487] },
  { a: [390, -512], l: [366, -506], r: [418, -517] },
  { a: [462, -497], l: [444, -506], r: [462, -497] }
], colCvnGreen, 0.85, 65);

// Clip entire background to 3mm bleed box
var bgMask = bgClipGrp.pathItems.rectangle(BT, BL, BW, BH);
bgMask.filled = false; bgMask.stroked = false; bgMask.clipping = true;
bgClipGrp.clipped = true;

// --- 2. RIGHT STAGE: KIMONO DUO + KADOMATSU (Well-separated faces, framed cleanly inside sunrise circle) ---
// Blue kimono character on the right
placeCroppedPSD(layChars, psdFile, 0.625, 0.885, 0.04, 0.99, 417, -509, 148);
// Pink kimono character (Airin with hagoita) on the left-front with generous clearance from blue kimono face
placeCroppedPSD(layChars, psdFile, 0.085, 0.418, 0.02, 0.99, 345, -509, 150);
// Compact Kadomatsu tucked cleanly at bottom-center between their feet
placeCroppedPSD(layChars, psdFile, 0.430, 0.618, 0.44, 0.99, 381, -518, 48);

// --- 3. TOP BAR: NEW YEAR GREETING (Left) + COMPANY LOGO (Right) ---
// Left-top: Crimson stamp "謹賀新年" + "2027" + "HAPPY NEW YEAR"
var nyStampW = 43, nyStampH = 12.0, nyTop = -295.5;
var nyStamp = layLeft.pathItems.roundedRectangle(nyTop, SL, nyStampW, nyStampH, 2.2, 2.2);
nyStamp.filled = true; nyStamp.fillColor = colCrimson; nyStamp.stroked = false;

var tfStamp = addText(layLeft, "謹賀新年", SL, nyTop, fSansB, 7.0, colWhite, Justification.CENTER, 80);
centerTextInBox(tfStamp, SL + nyStampW / 2, nyTop - nyStampH / 2);

var tfYear = addText(layLeft, "2027", SL + nyStampW + 5, nyTop, fMontB, 9.6, colGold, Justification.LEFT, 70);
alignTextLeftCenterY(tfYear, SL + nyStampW + 5.5, nyTop - nyStampH / 2);

var tfEn = addText(layLeft, "HAPPY NEW YEAR", SL + nyStampW + 35, nyTop, fMontM, 5.5, colSubInk, Justification.LEFT, 120);
alignTextLeftCenterY(tfEn, SL + nyStampW + 36, nyTop - nyStampH / 2);

// Right-top: Official "株式会社 cvn" logo (crisp green in clean open top-right zone)
var cvnCopy = origCvnLogo.duplicate(layLeft, ElementPlacement.INSIDE);
moveRightAlignToBox(cvnCopy, SR, -302.0, 76.0);

// --- 4. LEFT EDITORIAL ZONE: MAIN NEW YEAR HEADLINE ---
var tfHead1 = addText(layLeft, "新しい一年に、", SL, -318, fMinchoSB, 12.6, colInk, Justification.LEFT, 35);
alignTextLeftCenterY(tfHead1, SL, -321.5);

var tfHead2 = addText(layLeft, "地域の「光」と「今」を。", SL, -335, fMinchoSB, 12.6, colDeepEmerald, Justification.LEFT, 35);
alignTextLeftCenterY(tfHead2, SL, -338.0);

var tfLead = addText(layLeft, "飯田・下伊那の暮らしを彩る、株式会社cvnの2つの柱。", SL, -350, fSansM, 6.0, colSubInk, Justification.LEFT, 15);
alignTextLeftCenterY(tfLead, SL, -352.5);

// --- 5. LEFT MODULE 1: 光キャストビジョン (Clean Luminous Brand Card with generous breathing room) ---
var modL = SL;
var modW = 190.0;
var card1T = -362.0, card1H = 61.5, card1B = card1T - card1H; // -362.0 .. -423.5

var card1 = layLeft.pathItems.roundedRectangle(card1T, modL, modW, card1H, 4.5, 4.5);
card1.filled = true; card1.fillColor = colWhite;
card1.stroked = true; card1.strokeColor = colGold; card1.strokeWidth = 0.7;

// Left vertical orange-gold light bar clipped inside card1
var c1AccentGrp = layLeft.groupItems.add();
var c1Bar = c1AccentGrp.pathItems.rectangle(card1T + 1, modL - 1, 4.8, card1H + 2);
c1Bar.filled = true; c1Bar.fillColor = colOrangeGold; c1Bar.stroked = false;
var c1Clip = c1AccentGrp.pathItems.roundedRectangle(card1T, modL, modW, card1H, 4.5, 4.5);
c1Clip.filled = false; c1Clip.stroked = false; c1Clip.clipping = true;
c1AccentGrp.clipped = true;

// Card 1 eyebrow label
var tfC1Tag = addText(layLeft, "総合光サービスブランド", modL + 11, card1T - 5, fSansB, 6.0, colOrangeGold, Justification.LEFT, 55);
alignTextLeftCenterY(tfC1Tag, modL + 11.5, card1T - 8.2);

// Official "光キャストビジョン" Logo with crisp clearance above and below
var hikariCopy = origHikariLogo.duplicate(layLeft, ElementPlacement.INSIDE);
moveLeftAlignToBox(hikariCopy, modL + 12.0, card1T - 29.8, 134.0);

// Card 1 bottom descriptor (clean 6pt gap below logo)
var tfC1Desc = addText(layLeft, "テレビ・ネット・電話、地域をつなぐ高速光インフラ", modL + 11, card1B + 8, fSansM, 6.0, colSubInk, Justification.LEFT, 15);
alignTextLeftCenterY(tfC1Desc, modL + 11.5, card1B + 8.5);

// --- 6. LEFT MODULE 2: cvn NEWS (Bold Deep Emerald Anchor Card) ---
var card2T = -429.0, card2H = 93.0, card2B = card2T - card2H; // -429.0 .. -522.0

var card2 = layLeft.pathItems.roundedRectangle(card2T, modL, modW, card2H, 4.5, 4.5);
card2.filled = true; card2.fillColor = colDeepEmerald;
card2.stroked = false;

// Top subtle bright-green accent strip inside card2
var c2TopGrp = layLeft.groupItems.add();
var c2Strip = c2TopGrp.pathItems.rectangle(card2T, modL, modW, 2.2);
c2Strip.filled = true; c2Strip.fillColor = colCvnGreen; c2Strip.stroked = false;
var c2Clip = c2TopGrp.pathItems.roundedRectangle(card2T, modL, modW, card2H, 4.5, 4.5);
c2Clip.filled = false; c2Clip.stroked = false; c2Clip.clipping = true;
c2TopGrp.clipped = true;

// Row 1 inside Card 2: Eyebrow "株式会社cvn 看板番組" + Channel "地デジ 11ch 総合"
var tfC2Tag = addText(layLeft, "株式会社cvn 看板番組", modL + 10, card2T - 8, fSansB, 5.6, colGoldBright, Justification.LEFT, 45);
alignTextLeftCenterY(tfC2Tag, modL + 10.5, card2T - 10.2);

// Official "cvn NEWS" white badge (left)
var newsBadgeCopy = origNewsBadge.duplicate(layLeft, ElementPlacement.INSIDE);
moveLeftAlignToBox(newsBadgeCopy, modL + 10.5, card2T - 26.5, 68.0);

// Right of badge: "地デジ 11ch 総合" (tightened optical kerning around 11)
var chBaseX = modL + 86.0;
var tfCh1 = addText(layLeft, "地デジ", chBaseX, card2T - 20, fSansB, 7.2, colWhite, Justification.LEFT, 15);
alignTextLeftCenterY(tfCh1, chBaseX, card2T - 21.8);

var tfCh2 = addText(layLeft, "11", chBaseX + 24.0, card2T - 20, fDinB, 14.5, colGoldBright, Justification.LEFT, -30);
alignTextLeftCenterY(tfCh2, chBaseX + 24.0, card2T - 20.6);

var tfCh3 = addText(layLeft, "ch 総合", chBaseX + 38.5, card2T - 20, fSansB, 7.6, colWhite, Justification.LEFT, 15);
alignTextLeftCenterY(tfCh3, chBaseX + 38.5, card2T - 21.8);

// Directly below channel: "18:00-18:10 on air"
var tfAirTime = addText(layLeft, "18:00-18:10", chBaseX, card2T - 34, fDinB, 11.2, colWhite, Justification.LEFT, 15);
alignTextLeftCenterY(tfAirTime, chBaseX, card2T - 34.8);

var tfAirLbl = addText(layLeft, "on air", chBaseX + 61.0, card2T - 34, fMontB, 7.2, colGoldBright, Justification.LEFT, 20);
alignTextLeftCenterY(tfAirLbl, chBaseX + 61.5, card2T - 34.4);

// Subtle horizontal divider inside card 2
var c2Div = layLeft.pathItems.add();
c2Div.setEntirePath([[modL + 10.5, card2T - 44.8], [modL + modW - 10.5, card2T - 44.8]]);
c2Div.filled = false; c2Div.stroked = true; c2Div.strokeColor = colWhite; c2Div.strokeWidth = 0.45; c2Div.opacity = 32;

// Row 2: Program description
var tfC2Sub = addText(layLeft, "飯田下伊那地域のニュースをお届けします", modL + 10.5, card2T - 53, fSansB, 6.8, colWhite, Justification.LEFT, 20);
alignTextLeftCenterY(tfC2Sub, modL + 10.5, card2T - 53.6);

// Row 3: Clean schedule sub-box (darker teal inset rounded box with exact symmetric vertical padding)
var schBoxT = card2T - 61.8, schBoxH = 24.5;
var schBox = layLeft.pathItems.roundedRectangle(schBoxT, modL + 9.5, modW - 19.0, schBoxH, 3, 3);
schBox.filled = true; schBox.fillColor = colDarkTeal; schBox.stroked = false;

// Row 1 inside schedule box (centered at y = schBoxT - 7.6)
var row1Y = schBoxT - 7.6;
var dPillW = 43, dPillH = 9.6;
var dPill = layLeft.pathItems.roundedRectangle(row1Y + dPillH / 2, modL + 13.5, dPillW, dPillH, 2, 2);
dPill.filled = true; dPill.fillColor = colCvnGreen; dPill.stroked = false;

var tfDPill = addText(layLeft, "毎週 月〜金", modL + 13.5, row1Y, fSansB, 5.8, colWhite, Justification.CENTER, 15);
centerTextInBox(tfDPill, modL + 13.5 + dPillW / 2, row1Y);

var tfFirst = addText(layLeft, "初回放送 18:00-", modL + 61.0, row1Y, fSansB, 6.4, colGoldBright, Justification.LEFT, 15);
alignTextLeftCenterY(tfFirst, modL + 61.0, row1Y);

// Row 2 inside schedule box (centered at y = schBoxT - 18.2, matching ~3.5pt bottom visual margin)
var tfRe = addText(layLeft, "再放送  19:00-  20:00-  21:00-  22:00-  23:00-", modL + 13.5, schBoxT - 18.2, fSansM, 6.1, colWhite, Justification.LEFT, 10);
alignTextLeftCenterY(tfRe, modL + 13.5, schBoxT - 18.2);

// Clean up old layers
try { doc.layers.getByName("レイヤー 2").remove(); } catch (e) {}
try { doc.layers.getByName("レイヤー 3").remove(); } catch (e) {}

// Update base label cleanly to indicate v4
var baseLayer = doc.layers.getByName("base");
baseLayer.locked = false;
for (var bi = 0; bi < baseLayer.textFrames.length; bi++) {
  baseLayer.textFrames[bi].contents = "ヨシザワ印刷年末広告　CMYKカラー　123×87mm（v4 自由発想PR刷新案）";
}
for (var bp = 0; bp < baseLayer.pathItems.length; bp++) {
  if (baseLayer.pathItems[bp].name === "123_87mm") {
    baseLayer.pathItems[bp].filled = false;
    baseLayer.pathItems[bp].stroked = false;
  }
}
baseLayer.zOrder(ZOrderMethod.BRINGTOFRONT);
baseLayer.locked = true;

// Save v4.ai
var saveOpts = new IllustratorSaveOptions();
saveOpts.compatibility = Compatibility.ILLUSTRATOR24;
saveOpts.pdfCompatible = true;
saveOpts.embedICCProfile = true;
doc.saveAs(new File(outAiPath), saveOpts);

// Export high-res PNG clipped to 123x87mm for visual audit
doc.artboards[0].artboardRect = [L, T, R, B];
var expOpts = new ExportOptionsPNG24();
expOpts.antiAliasing = true;
expOpts.transparency = false;
expOpts.artBoardClipping = true;
expOpts.horizontalScale = 300;
expOpts.verticalScale = 300;
doc.exportFile(new File(previewPngPath), ExportType.PNG24, expOpts);

doc.close(SaveOptions.DONOTSAVECHANGES);
"OK v4 saved and preview exported";

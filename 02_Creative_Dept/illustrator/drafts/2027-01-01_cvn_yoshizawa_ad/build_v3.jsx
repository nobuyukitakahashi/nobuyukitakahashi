// Build v3: Refined Re-layout of Yoshizawa Printing 2027 New Year Ad (W123 x H87mm CMYK)
// Source: 2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm.ai (read-only template for official logos, PSD, gold bg, trim marks)
// Output: 2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm_v3.ai + preview PNG

#target illustrator

var srcPath = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm.ai";
var outAiPath = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm_v3.ai";
var previewPngPath = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2027-01-01_cvn_yoshizawa_ad/v3_adframe_preview.png";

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
  var b = item.geometricBounds; // [L, T, R, B]
  var w = b[2] - b[0];
  var scalePct = (targetWidth / w) * 100;
  item.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
  var nb = item.geometricBounds;
  var cx = (nb[0] + nb[2]) / 2;
  var cy = (nb[1] + nb[3]) / 2;
  item.translate(targetCenterX - cx, targetCenterY - cy);
}

function moveRightAlignToBox(item, targetRightX, targetCenterY, targetWidth) {
  var b = item.geometricBounds;
  var w = b[2] - b[0];
  var scalePct = (targetWidth / w) * 100;
  item.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
  var nb = item.geometricBounds;
  var cy = (nb[1] + nb[3]) / 2;
  item.translate(targetRightX - nb[2], targetCenterY - cy);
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
  var b = outlined.geometricBounds; // [L, T, R, B] of actual glyphs
  outlined.remove();
  return b;
}

function centerTextInBox(tf, cx, cy) {
  var b = getVisualBounds(tf);
  var curCx = (b[0] + b[2]) / 2;
  var curCy = (b[1] + b[3]) / 2;
  tf.translate(cx - curCx, cy - curCy);
}

function alignTextLeftCenterY(tf, leftX, cy) {
  var b = getVisualBounds(tf);
  var curCy = (b[1] + b[3]) / 2;
  tf.translate(leftX - b[0], cy - curCy);
}

function alignTextRightCenterY(tf, rightX, cy) {
  var b = getVisualBounds(tf);
  var curCy = (b[1] + b[3]) / 2;
  tf.translate(rightX - b[2], cy - curCy);
}

// Place a cropped slice of the linked PSD inside a clipping group
function placeCroppedPSD(layer, srcPsdFile, u1, u2, v1, v2, destCenterX, destBottomY, destHeight) {
  // Original PSD aspect is 2:1 (6000x3000).
  // Slice height fraction = (v2 - v1), slice width fraction = (u2 - u1)
  var fullH = destHeight / (v2 - v1);
  var fullW = fullH * 2.0;
  var sliceW = fullW * (u2 - u1);
  var sliceH = destHeight;

  var grp = layer.groupItems.add();
  var placed = grp.placedItems.add();
  placed.file = srcPsdFile;
  placed.width = fullW;
  placed.height = fullH;

  // Position full PSD so the slice [u1..u2, v1..v2] lands at [destLeft..destRight, destTop..destBottom]
  var destLeft = destCenterX - sliceW / 2;
  var destTop = destBottomY + sliceH;
  placed.left = destLeft - u1 * fullW;
  placed.top = destTop + v1 * fullH;

  // Clipping path on top of placed item inside grp
  var mask = grp.pathItems.rectangle(destTop, destLeft, sliceW, sliceH);
  mask.filled = false;
  mask.stroked = false;
  mask.clipping = true;
  grp.clipped = true;
  return grp;
}

// Open source document
var doc = app.open(new File(srcPath));

// Coordinates of 123x87mm trim frame
var L = 102.71, T = -286.01, R = 451.37, B = -532.62;
var W = R - L; // 348.66pt (123mm)
var H = T - B; // 246.61pt (87mm)
var CX = (L + R) / 2; // 277.04
var BLEED = 8.504; // 3mm
var BL = L - BLEED, BT = T + BLEED, BR = R + BLEED, BB = B - BLEED;
var BW = BR - BL, BH = BT - BB;
var SL = L + 12.0, SR = R - 12.0; // ~4.2mm safe margin

// Locate original official assets in "レイヤー 3"
var srcLayer = doc.layers.getByName("レイヤー 3");
var origCvnLogo = srcLayer.pageItems[0];      // 株式会社 cvn
var origHikariLogo = srcLayer.pageItems[4];   // 光 キャストビジョン
var origNewsBadge = srcLayer.pageItems[8];    // cvn NEWS white pill + green text
var origPsd = srcLayer.pageItems[9];          // airin_kumagai_newyear_cmyk_vivid.psd
var origGoldBg = srcLayer.pageItems[10];      // gold traditional pattern bg
var psdFile = origPsd.file;

// Fonts
var fMinchoSB = getFont(["ShipporiMincho-SemiBold", "SourceHanSerif-SemiBold", "YuMincho-Demibold", "KozMinPr6N-Bold"]);
var fSansH    = getFont(["SourceHanSansJP-Heavy", "KozGoPr6N-Heavy", "SourceHanSansJP-Bold"]);
var fSansB    = getFont(["SourceHanSansJP-Bold", "SourceHanSans-Bold", "KozGoPr6N-Bold"]);
var fSansM    = getFont(["SourceHanSansJP-Medium", "SourceHanSans-Medium", "KozGoPr6N-Medium"]);
var fDinB     = getFont(["DIN2014-Bold", "Montserrat-Bold", "SourceHanSansJP-Heavy"]);
var fMontB    = getFont(["Montserrat-Bold", "DIN2014-Bold", "SourceHanSansJP-Bold"]);
var fMontSB   = getFont(["Montserrat-SemiBold", "DIN2014-Demi", "SourceHanSansJP-Medium"]);

// Colors (CMYK strictly)
var colCvnGreen   = cmyk(90, 0, 70, 0);
var colDeepGreen  = cmyk(92, 22, 76, 38);
var colMidGreen   = cmyk(88, 12, 72, 16);
var colCrimson    = cmyk(8, 92, 84, 4);
var colGoldLine   = cmyk(18, 36, 82, 8);
var colGoldBright = cmyk(4, 24, 86, 0);
var colCream      = cmyk(2, 3, 10, 0);
var colWhite      = cmyk(0, 0, 0, 0);
var colInk        = cmyk(0, 0, 0, 92);
var colSubInk     = cmyk(0, 0, 0, 68);
var colOrangeGold = cmyk(6, 51, 90, 0);

// Create clean structured layers above base
var layBg     = doc.layers.add(); layBg.name = "v3_bg";
var layChars  = doc.layers.add(); layChars.name = "v3_characters";
var layHeader = doc.layers.add(); layHeader.name = "v3_header";
var layBrand  = doc.layers.add(); layBrand.name = "v3_hikari_brand";
var layNews   = doc.layers.add(); layNews.name = "v3_cvn_news_dock";

// --- 1. BACKGROUND (Original Gold Pattern clipped cleanly to 3mm bleed) ---
var bgGroup = layBg.groupItems.add();
var bgCopy = origGoldBg.duplicate(bgGroup, ElementPlacement.INSIDE);
// Fit gold bg to bleed rect
var bgb = bgCopy.geometricBounds;
var sx = (BW / (bgb[2] - bgb[0])) * 102;
var sy = (BH / (bgb[1] - bgb[3])) * 102;
var sMax = Math.max(sx, sy);
bgCopy.resize(sMax, sMax, true, true, true, true, sMax, Transformation.CENTER);
var bgb2 = bgCopy.geometricBounds;
bgCopy.translate(((BL + BR)/2) - ((bgb2[0] + bgb2[2])/2), ((BT + BB)/2) - ((bgb2[1] + bgb2[3])/2));
var bgMask = bgGroup.pathItems.rectangle(BT, BL, BW, BH);
bgMask.filled = false; bgMask.stroked = false; bgMask.clipping = true;
bgGroup.clipped = true;

// Soft luminous center backdrop behind the center brand area so logo & characters pop cleanly
var centerGlow = layBg.pathItems.roundedRectangle(-332.0, L + 98, 152, 72, 10, 10);
centerGlow.filled = true;
centerGlow.fillColor = colWhite;
centerGlow.opacity = 72;
centerGlow.stroked = true;
centerGlow.strokeColor = colGoldLine;
centerGlow.strokeWidth = 0.55;

// --- 2. CHARACTERS (3 cleanly separated slices from official CMYK PSD: Left Airin, Right Kumagai, Center-bottom Kadomatsu) ---
// Left character (Pink kimono / Airin) -> left side of middle band
placeCroppedPSD(layChars, psdFile, 0.085, 0.418, 0.02, 0.99, L + 51, -468, 134);

// Right character (Blue kimono) -> right side of middle band (balanced scale & height)
placeCroppedPSD(layChars, psdFile, 0.625, 0.885, 0.04, 0.99, R - 50, -468, 135);

// Kadomatsu -> cleanly framed under the center logo card with >=7pt clearance below card bottom (-404.0pt)
placeCroppedPSD(layChars, psdFile, 0.430, 0.618, 0.44, 0.99, CX, -462.5, 51);

// --- 3. HEADER BAND (New Year greeting + Catchcopy + Company Logo) ---
// Clean ivory-white translucent top header band extending to bleed
var hdrBottom = -327.0;
var hdrBg = layHeader.pathItems.rectangle(BT, BL, BW, BT - hdrBottom);
hdrBg.filled = true;
hdrBg.fillColor = colWhite;
hdrBg.opacity = 93;
hdrBg.stroked = false;

// Double refined divider lines at bottom of header (gold + cvn green)
var lineGold = layHeader.pathItems.add();
lineGold.setEntirePath([[BL, hdrBottom + 1.8], [BR, hdrBottom + 1.8]]);
lineGold.filled = false; lineGold.stroked = true;
lineGold.strokeColor = colGoldLine; lineGold.strokeWidth = 0.65;

var lineGreen = layHeader.pathItems.add();
lineGreen.setEntirePath([[BL, hdrBottom], [BR, hdrBottom]]);
lineGreen.filled = false; lineGreen.stroked = true;
lineGreen.strokeColor = colCvnGreen; lineGreen.strokeWidth = 1.4;

// Left-top: Crimson New Year pill "謹賀新年" + "2027"
var pillW = 44, pillH = 12.0, pillY = -294.5;
var nyPill = layHeader.pathItems.roundedRectangle(pillY, SL, pillW, pillH, 2.2, 2.2);
nyPill.filled = true; nyPill.fillColor = colCrimson; nyPill.stroked = false;

var tfNy = addText(layHeader, "謹賀新年", SL, pillY, fSansB, 7.2, colWhite, Justification.CENTER, 90);
centerTextInBox(tfNy, SL + pillW / 2, pillY - pillH / 2);

var tfYear = addText(layHeader, "2027", SL + pillW + 5, pillY, fMontB, 9.2, colGoldLine, Justification.LEFT, 80);
alignTextLeftCenterY(tfYear, SL + pillW + 5.5, pillY - pillH / 2);

// Small subtle subtitle next to 2027
var tfSubNy = addText(layHeader, "本年もよろしくお願い申し上げます", SL + pillW + 35, pillY, fMinchoSB, 6.2, colSubInk, Justification.LEFT, 30);
alignTextLeftCenterY(tfSubNy, SL + pillW + 36, pillY - pillH / 2);

// New Year Catchcopy (Left-aligned below greeting, ample clearance from right subtitle)
var tfCatch = addText(layHeader, "地域の「今」と「未来」を、光でつなぐ新しい一年へ。", SL, -310, fMinchoSB, 8.9, colInk, Justification.LEFT, 10);
alignTextLeftCenterY(tfCatch, SL, -317.0);

// Right-top: Official "株式会社 cvn" logo
var cvnCopy = origCvnLogo.duplicate(layHeader, ElementPlacement.INSIDE);
moveRightAlignToBox(cvnCopy, SR, -300.5, 74.0);

var tfCorpTag = addText(layHeader, "光サービス ＆ 地域情報", SR, -315, fSansM, 5.6, colSubInk, Justification.RIGHT, 35);
alignTextRightCenterY(tfCorpTag, SR, -317.0);

// --- 4. CENTER BRAND STAGE: 光キャストビジョン ---
// Small refined pill above logo: "総合光サービスブランド"
var brandTagW = 88, brandTagH = 12.2, brandTagTop = -337.8;
var brandTag = layBrand.pathItems.roundedRectangle(brandTagTop, CX - brandTagW/2, brandTagW, brandTagH, 6.1, 6.1);
brandTag.filled = true; brandTag.fillColor = colCvnGreen; brandTag.stroked = false;

var tfBrandTag = addText(layBrand, "総合光サービスブランド", CX, brandTagTop, fSansB, 6.4, colWhite, Justification.CENTER, 60);
centerTextInBox(tfBrandTag, CX, brandTagTop - brandTagH / 2);

// Official "光キャストビジョン" Logo centered cleanly inside the luminous card
var hikariCopy = origHikariLogo.duplicate(layBrand, ElementPlacement.INSIDE);
moveAndScaleToBox(hikariCopy, CX, -368.5, 134.0);

// Clean 1-line descriptor beneath Hikari Cast Vision logo
var tfHikariSub = addText(layBrand, "飯田・下伊那の暮らしを支える光ネットワーク", CX, -392, fSansM, 6.3, colInk, Justification.CENTER, 25);
centerTextInBox(tfHikariSub, CX, -394.5);

// --- 5. BOTTOM DOCK: cvn NEWS (2-tone crisp broadcast info card, zero overlap!) ---
var dockL = L + 11.5, dockR = R - 11.5, dockW = dockR - dockL; // 325.66pt
var dockT = -463.0, dockB = -521.5, dockH = dockT - dockB; // 58.5pt
var splitY = -498.5; // Top dark green zone = 35.5pt, Bottom white zone = 23.0pt

// Outer card container (white base + subtle gold border)
var dockBase = layNews.pathItems.roundedRectangle(dockT, dockL, dockW, dockH, 5, 5);
dockBase.filled = true; dockBase.fillColor = colWhite;
dockBase.stroked = true; dockBase.strokeColor = colDeepGreen; dockBase.strokeWidth = 0.85;

// Clipped top dark-green header inside the rounded card
var topDockGrp = layNews.groupItems.add();
var topRect = topDockGrp.pathItems.rectangle(dockT + 1, dockL - 1, dockW + 2, (dockT - splitY) + 1);
topRect.filled = true; topRect.fillColor = colDeepGreen; topRect.stroked = false;
// Thin luminous gold accent strip on the very top edge of the card
var topGoldBar = topDockGrp.pathItems.rectangle(dockT, dockL, dockW, 1.8);
topGoldBar.filled = true; topGoldBar.fillColor = colGoldBright; topGoldBar.stroked = false;

var topClip = topDockGrp.pathItems.roundedRectangle(dockT, dockL, dockW, dockH, 5, 5);
topClip.filled = false; topClip.stroked = false; topClip.clipping = true;
topDockGrp.clipped = true;

// Inside Top Dark-Green Zone (y: -464.8 .. -498.5, centerY = -481.6)
// Left block: "看板番組" tiny label + Official "cvn NEWS" badge
var tfProgTag = addText(layNews, "株式会社cvn 看板番組", dockL + 10, -468, fSansM, 5.2, colGoldBright, Justification.LEFT, 40);
alignTextLeftCenterY(tfProgTag, dockL + 11, -470.5);

var newsBadgeCopy = origNewsBadge.duplicate(layNews, ElementPlacement.INSIDE);
moveAndScaleToBox(newsBadgeCopy, dockL + 44.5, -486.0, 67.0);

// Vertical subtle divider 1
var vDiv1 = layNews.pathItems.add();
vDiv1.setEntirePath([[dockL + 85, -469.5], [dockL + 85, -493.5]]);
vDiv1.filled = false; vDiv1.stroked = true; vDiv1.strokeColor = colWhite; vDiv1.strokeWidth = 0.45; vDiv1.opacity = 40;

// Middle block: "地デジ 11ch 総合" + "飯田下伊那地域のニュースをお届けします"
var tfChPre = addText(layNews, "地デジ", dockL + 93, -475, fSansB, 8.2, colWhite, Justification.LEFT, 20);
alignTextLeftCenterY(tfChPre, dockL + 93, -478.2);

var tfChNum = addText(layNews, "11", dockL + 121, -475, fDinB, 16.5, colGoldBright, Justification.LEFT, -30);
alignTextLeftCenterY(tfChNum, dockL + 120.5, -477.0);

var tfChPost = addText(layNews, "ch 総合", dockL + 138, -475, fSansB, 8.6, colWhite, Justification.LEFT, 20);
alignTextLeftCenterY(tfChPost, dockL + 137.5, -478.2);

var tfNewsSub = addText(layNews, "飯田下伊那地域のニュースをお届けします", dockL + 93, -490, fSansM, 6.1, colWhite, Justification.LEFT, 15);
alignTextLeftCenterY(tfNewsSub, dockL + 93, -492.0);

// Vertical subtle divider 2
var vDiv2 = layNews.pathItems.add();
vDiv2.setEntirePath([[dockR - 104, -469.5], [dockR - 104, -493.5]]);
vDiv2.filled = false; vDiv2.stroked = true; vDiv2.strokeColor = colWhite; vDiv2.strokeWidth = 0.45; vDiv2.opacity = 40;

// Right block: "18:00-18:10" + "on air"
var tfTime = addText(layNews, "18:00-18:10", dockR - 53, -475, fDinB, 14.2, colWhite, Justification.CENTER, 20);
centerTextInBox(tfTime, dockR - 53, -476.5);

var onAirPillW = 48, onAirPillH = 10.2;
var onAirPill = layNews.pathItems.roundedRectangle(-486.0, dockR - 53 - onAirPillW/2, onAirPillW, onAirPillH, 5.1, 5.1);
onAirPill.filled = true; onAirPill.fillColor = colCvnGreen; onAirPill.stroked = false;

var tfOnAir = addText(layNews, "ON AIR", dockR - 53, -486, fMontB, 6.6, colWhite, Justification.CENTER, 90);
centerTextInBox(tfOnAir, dockR - 53, -486.0 - onAirPillH / 2);

// Bottom White Zone (y: -498.5 .. -521.5, exact visual centerY = -510.0)
var schedY = -510.0;
// Green day badge "毎週 月〜金" + schedule centered visually across the dock width
var dayPillW = 50, dayPillH = 12.6;
var schedStartL = dockL + 16;
var dayPill = layNews.pathItems.roundedRectangle(schedY + dayPillH/2, schedStartL, dayPillW, dayPillH, 2.5, 2.5);
dayPill.filled = true; dayPill.fillColor = colCvnGreen; dayPill.stroked = false;

var tfDay = addText(layNews, "毎週 月〜金", schedStartL, schedY, fSansB, 6.8, colWhite, Justification.CENTER, 20);
centerTextInBox(tfDay, schedStartL + dayPillW/2, schedY);

var tfSched = addText(layNews, "初回放送 18:00-   ｜   再放送  19:00-  20:00-  21:00-  22:00-  23:00-", schedStartL + 58, schedY, fSansM, 7.6, colInk, Justification.LEFT, 12);
alignTextLeftCenterY(tfSched, schedStartL + 57.5, schedY);

// Clean outer border on top so clipping seam is razor sharp
var dockBorder = layNews.pathItems.roundedRectangle(dockT, dockL, dockW, dockH, 5, 5);
dockBorder.filled = false; dockBorder.stroked = true;
dockBorder.strokeColor = colDeepGreen; dockBorder.strokeWidth = 0.85;

// Remove old messy layers ("レイヤー 2", "レイヤー 3") while keeping "base" (trim marks & 123x87mm guide)
try { doc.layers.getByName("レイヤー 2").remove(); } catch (e) {}
try { doc.layers.getByName("レイヤー 3").remove(); } catch (e) {}

// Update base top label cleanly to indicate v3
var baseLayer = doc.layers.getByName("base");
baseLayer.locked = false;
for (var bi = 0; bi < baseLayer.textFrames.length; bi++) {
  baseLayer.textFrames[bi].contents = "ヨシザワ印刷年末広告　CMYKカラー　123×87mm（v3 再レイアウト案）";
}
// Move base layer to the very top so trim marks & guide remain visible on A4 sheet, hide 123_87mm white fill if any
for (var bp = 0; bp < baseLayer.pathItems.length; bp++) {
  if (baseLayer.pathItems[bp].name === "123_87mm") {
    baseLayer.pathItems[bp].filled = false;
    baseLayer.pathItems[bp].stroked = false;
  }
}
baseLayer.zOrder(ZOrderMethod.BRINGTOFRONT);
baseLayer.locked = true;

// Save as v3.ai (editable text + CMYK + PDF compatible)
var saveOpts = new IllustratorSaveOptions();
saveOpts.compatibility = Compatibility.ILLUSTRATOR24;
saveOpts.pdfCompatible = true;
saveOpts.embedICCProfile = true;
doc.saveAs(new File(outAiPath), saveOpts);

// Export high-res PNG clipped to the exact 123x87mm ad frame for visual audit!
// Temporarily set artboard 0 to exact 123x87mm, export PNG, then restore A4 artboard WITHOUT saving
var origAbRect = doc.artboards[0].artboardRect;
doc.artboards[0].artboardRect = [L, T, R, B];
var expOpts = new ExportOptionsPNG24();
expOpts.antiAliasing = true;
expOpts.transparency = false;
expOpts.artBoardClipping = true;
expOpts.horizontalScale = 300;
expOpts.verticalScale = 300;
doc.exportFile(new File(previewPngPath), ExportType.PNG24, expOpts);

doc.close(SaveOptions.DONOTSAVECHANGES);
"OK v3 saved and preview exported";

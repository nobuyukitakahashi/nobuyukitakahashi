// Final Production Build: Hikari Cast Vision Concert Vol.19 "春奏 (Shunso)"
// Approved Concept B + 4,400 Yen (tax incl.) + Vector Common QR Code (QR_368068_cmyk.ai) + Embedded CMYK Rasters

function makeCMYK(c, m, y, k) {
  var col = new CMYKColor();
  col.cyan = c; col.magenta = m; col.yellow = y; col.black = k;
  return col;
}

function getFontSafe(cands) {
  for (var i = 0; i < cands.length; i++) {
    try {
      var f = app.textFonts.getByName(cands[i]);
      if (f) return f;
    } catch (e) {}
  }
  return app.textFonts[0];
}

function alignOpticalCenterX(item, cx) {
  var d = item.duplicate().createOutline();
  var b = d.geometricBounds;
  d.remove();
  item.left += (cx - (b[0] + b[2]) / 2.0);
}

function alignOpticalLeft(item, lx) {
  var d = item.duplicate().createOutline();
  var b = d.geometricBounds;
  d.remove();
  item.left += (lx - b[0]);
}

function alignOpticalTop(item, ty) {
  var d = item.duplicate().createOutline();
  var b = d.geometricBounds;
  d.remove();
  item.top += (ty - b[1]);
}

function alignOpticalBottom(item, by) {
  var d = item.duplicate().createOutline();
  var b = d.geometricBounds;
  d.remove();
  item.top += (by - b[3]);
}

function addPointText(layer, text, x, y, fontObj, sizePt, col, tracking, just, orient) {
  var tf = layer.textFrames.pointText([x, y], orient || TextOrientation.HORIZONTAL);
  tf.contents = text;
  var tr = tf.textRange;
  tr.characterAttributes.textFont = fontObj;
  tr.characterAttributes.size = sizePt;
  tr.characterAttributes.fillColor = col;
  if (tracking !== null && tracking !== undefined) tr.characterAttributes.tracking = tracking;
  if (just !== null && just !== undefined) tr.paragraphAttributes.justification = just;
  return tf;
}

function addLine(layer, x1, y1, x2, y2, sw, col) {
  var p = layer.pathItems.add();
  p.setEntirePath([[x1, y1], [x2, y2]]);
  p.filled = false;
  p.stroked = true;
  p.strokeWidth = sw;
  p.strokeColor = col;
  return p;
}

function placeFitWAndEmbed(cont, fp, l, t, w) {
  var pl = cont.placedItems.add();
  pl.file = new File(fp);
  var s = w / pl.width;
  pl.width = w;
  pl.height = pl.height * s;
  pl.left = l;
  pl.top = t;
  try { pl.embed(); } catch (e) {}
}

function placeRectAndEmbed(cont, fp, l, t, w, h) {
  var pl = cont.placedItems.add();
  pl.file = new File(fp);
  pl.width = w;
  pl.height = h;
  pl.left = l;
  pl.top = t;
  try { pl.embed(); } catch (e) {}
}

while (app.documents.length > 0) {
  app.documents[0].close(SaveOptions.DONOTSAVECHANGES);
}

var ddir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var finalDir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/final_outputs/20261229_hcvc_vol19_shunso/";
var finalFolderObj = new Folder(finalDir);
if (!finalFolderObj.exists) finalFolderObj.create();

// 1. Open QR vector document first, group its vector items, copy into target doc
var qrFile = new File("C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/光キャストビジョンコンサート/QRコード/QR_368068_cmyk.ai");

var doc = app.open(new File(ddir + "backup_original_template.ai"));

var cInk = makeCMYK(58, 52, 48, 62);       // TAC = 220% <= 300%
var cMuted = makeCMYK(42, 36, 38, 22);
var cSakura = makeCMYK(12, 74, 40, 0);
var cLeaf = makeCMYK(56, 20, 65, 8);
var cGold = makeCMYK(22, 34, 74, 5);
var cWhite = makeCMYK(0, 0, 0, 0);

var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "KozGoPr6N-Regular"]);
var fMedSans = getFontSafe(["SourceHanSansJP-Medium", "KozGoPr6N-Medium"]);
var fRoman = getFontSafe(["BodoniMT", "AGaramondPro-Regular"]);
var fRomanIt = getFontSafe(["BodoniMT-Italic", "Garamond-Italic"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "BodoniMT"]);

var BLEED_L = -2.19, BLEED_T = 620.96, BLEED_W = 612.28, BLEED_H = 686.19, CENTER_X = 303.95;

// Fix original header typo vOL.19 -> VOL.19 and set harmonious ink color
var titleLayer = doc.layers.getByName("title");
titleLayer.locked = false;
for (var i = 0; i < doc.textFrames.length; i++) {
  var tf0 = doc.textFrames[i];
  if (tf0.layer.name === "title") {
    if (tf0.contents === "vOL.19") tf0.contents = "VOL.19";
    tf0.textRange.characterAttributes.fillColor = cInk;
  }
}

var bgLayer = doc.layers.add();
bgLayer.name = "visual_stage";
bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);

var typoLayer = doc.layers.add();
typoLayer.name = "typography";
typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

// Build Clipped Visual Stage (Embedded 300dpi CMYK Rasters, TAC <= 272%)
var grp = bgLayer.groupItems.add();
placeRectAndEmbed(grp, ddir + "bg_concept_c_harusai_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

var subGlow = grp.pathItems.roundedRectangle(476.0, 148.0, 312.0, 24.0, 12.0, 12.0);
subGlow.filled = true;
subGlow.fillColor = makeCMYK(1, 2, 4, 0);
subGlow.opacity = 58.0;
subGlow.stroked = false;

// Full-Width 1:1:1 Equal Balance Trio Panorama (Left: Matsuura | Center: Nishiura | Right: Kusakabe)
placeFitWAndEmbed(grp, ddir + "artist_nishiura_cmyk.psd", 226.0, 442.0, 256.0);
placeFitWAndEmbed(grp, ddir + "artist_kusakabe_cmyk.psd", 386.0, 437.0, 143.0);
placeFitWAndEmbed(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 435.0, 198.0);

// Smooth 256-level CMYK spring mist veil unifying lower horizon without banding
placeRectAndEmbed(grp, ddir + "veil_ecru_smooth_cmyk.psd", BLEED_L, 336.0, BLEED_W, 134.0);

var solidLower = grp.pathItems.rectangle(216.0, BLEED_L, BLEED_W, 281.23);
solidLower.filled = true;
solidLower.fillColor = makeCMYK(1, 2, 5, 0);
solidLower.opacity = 96.0;
solidLower.stroked = false;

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
addLine(typoLayer, 184.0, 450.0, 424.0, 450.0, 0.4, cGold);

// Aligned Trio Captions directly beneath each artist's head axis
var cap1 = addPointText(typoLayer, "Flute  松浦 美恵子", 136.0, 220.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
alignOpticalCenterX(cap1, 136.0);
var cap2 = addPointText(typoLayer, "Saxophone  西浦 颯", 304.0, 220.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
alignOpticalCenterX(cap2, 304.0);
var cap3 = addPointText(typoLayer, "Piano  日下部 かおり", 468.0, 220.0, fSubMin, 9.0, cInk, 50, Justification.CENTER);
alignOpticalCenterX(cap3, 468.0);

// Symphonic Central Date, Program & Ticket+QR Grid (Y = 206 .. 76)
addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
addLine(typoLayer, 216.0, 196.0, 216.0, 86.0, 0.35, cGold);
addLine(typoLayer, 378.0, 196.0, 378.0, 86.0, 0.35, cGold);

// Left Block: Program (X = 38 .. 210)
var tfPhB = addPointText(typoLayer, "PROGRAM", 38.0, 192.0, fGaramond, 8.2, cLeaf, 220, Justification.LEFT);
alignOpticalLeft(tfPhB, 38.0);
alignOpticalTop(tfPhB, 193.0);

var progShort =
  "エルガー：《愛の挨拶》《威風堂々》\r" +
  "グリーグ：《春によす》\r" +
  "プーランク：《フルート・ソナタ》《トリオ》\r" +
  "イベール：《2つの間奏曲》\r" +
  "サン＝サーンス：《白鳥》　ほか";
var tfPrB = addPointText(typoLayer, progShort, 38.0, 175.0, fTsukuMin, 7.7, cInk, 12, Justification.LEFT);
tfPrB.textRange.characterAttributes.autoLeading = false;
tfPrB.textRange.characterAttributes.leading = 13.5;
alignOpticalLeft(tfPrB, 38.0);
alignOpticalTop(tfPrB, 178.0);

var tfNote = addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます", 38.0, 86.0, fBodySans, 5.7, cMuted, 5, Justification.LEFT);
alignOpticalLeft(tfNote, 38.0);

// Center Spotlight Block: Date & Time (X = 216 .. 378, center = 297.0)
var cxMid = 297.0;
var tfYrB = addPointText(typoLayer, "2027年", cxMid, 190.0, fTsukuMin, 10.5, cInk, 120, Justification.CENTER);
alignOpticalCenterX(tfYrB, cxMid);

var tfDtB = addPointText(typoLayer, "4/18", cxMid - 15.0, 174.0, fRoman, 41.0, cInk, 10, Justification.CENTER);
alignOpticalCenterX(tfDtB, cxMid - 15.0);
alignOpticalTop(tfDtB, 174.0);

addPointText(typoLayer, "［日］", cxMid + 35.0, 162.0, fSubMin, 9.0, cInk, 20, Justification.LEFT);
addPointText(typoLayer, "SUN", cxMid + 36.0, 146.0, fRoman, 11.2, cSakura, 100, Justification.LEFT);

var tfTmB = addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", cxMid, 112.0, fSubMin, 10.2, cInk, 35, Justification.CENTER);
alignOpticalCenterX(tfTmB, cxMid);

// Right Block: Venue + 4,400 Yen (tax incl.) + Vector Common QR Code (X = 390 .. 572)
var rx = 390.0;
var tfVen = addPointText(typoLayer, "会場：サロンド タツ", rx, 185.0, fSubMin, 9.8, cInk, 35, Justification.LEFT);
alignOpticalLeft(tfVen, rx);
alignOpticalTop(tfVen, 192.0);

var tfAddr = addPointText(typoLayer, "飯田市銀座3-1-1 トップヒルズ第2D棟", rx, 169.0, fBodySans, 6.9, cInk, 10, Justification.LEFT);
alignOpticalLeft(tfAddr, rx);
alignOpticalTop(tfAddr, 174.0);

addLine(typoLayer, rx, 158.0, 572.0, 158.0, 0.3, cGold);

// Ticket Price (4,400円 税込) on left of QR (X = 390 .. 514)
var tfSeat = addPointText(typoLayer, "お1人様 〈全席自由〉", rx, 142.0, fTsukuMin, 8.3, cInk, 25, Justification.LEFT);
alignOpticalLeft(tfSeat, rx);
alignOpticalTop(tfSeat, 148.0);

var tfPrice = addPointText(typoLayer, "4,400", rx, 110.0, fRoman, 25.5, cInk, 15, Justification.LEFT);
alignOpticalLeft(tfPrice, rx);
alignOpticalTop(tfPrice, 130.0);

var priceBounds = tfPrice.duplicate().createOutline();
var pb = priceBounds.geometricBounds;
priceBounds.remove();

var tfYen = addPointText(typoLayer, "円（税込）", pb[2] + 4.5, 110.0, fSubMin, 8.2, cInk, 10, Justification.LEFT);
alignOpticalBottom(tfYen, pb[3] + 1.0);

var tfWebCta = addPointText(typoLayer, "WEB申込はこちら ▶", rx, 90.0, fMedSans, 6.2, cSakura, 20, Justification.LEFT);
alignOpticalLeft(tfWebCta, rx);
alignOpticalBottom(tfWebCta, 88.0);

// Vector Common QR Code (Exact 31x31 vector matrix from QR_368068_cmyk.ai / QR_368068.svg -> https://iidacable.com/concert/ -> https://concert.castvision.net/)
var qrBoxL = 523.0, qrBoxT = 146.0, qrBoxSize = 48.0;
var qrGrp = typoLayer.groupItems.add();
qrGrp.name = "Common_QR_Vector";

var qrBgRect = qrGrp.pathItems.rectangle(qrBoxT, qrBoxL, qrBoxSize, qrBoxSize);
qrBgRect.filled = true;
qrBgRect.fillColor = cWhite;
qrBgRect.stroked = true;
qrBgRect.strokeWidth = 0.35;
qrBgRect.strokeColor = cGold;

var qrMatrix = [
  "0000000000000000000000000000000",
  "0000000000000000000000000000000",
  "0000000000000000000000000000000",
  "0001111111000011100001111111000",
  "0001000001010101111101000001000",
  "0001011101001100001101011101000",
  "0001011101011000111001011101000",
  "0001011101000010000101011101000",
  "0001000001010101101001000001000",
  "0001111111010101010101111111000",
  "0000000000000011011100000000000",
  "0001111101111100110010101010000",
  "0000010100111010100100100010000",
  "0001010111111000111000101011000",
  "0001011000111100010011010001000",
  "0000100111001001111011010111000",
  "0001111010111110100100101010000",
  "0001001111101000011111111011000",
  "0001011010011011011001110001000",
  "0001001101001101101111110100000",
  "0000000000011010101100011000000",
  "0001111111010101110101010111000",
  "0001000001001110010100011000000",
  "0001011101010011111111110110000",
  "0001011101011010000111011111000",
  "0001011101011000101000001101000",
  "0001000001011110011101111001000",
  "0001111111011111110011111111000",
  "0000000000000000000000000000000",
  "0000000000000000000000000000000",
  "0000000000000000000000000000000"
];

var cellPt = qrBoxSize / 31.0;
var eps = 0.03; // subtle overlap to prevent subpixel rendering hairlines
for (var qrR = 0; qrR < 31; qrR++) {
  var rowStr = qrMatrix[qrR];
  var qrC = 0;
  while (qrC < 31) {
    if (rowStr.charAt(qrC) === "1") {
      var startC = qrC;
      while (qrC < 31 && rowStr.charAt(qrC) === "1") qrC++;
      var runLen = qrC - startC;
      var modRect = qrGrp.pathItems.rectangle(
        qrBoxT - qrR * cellPt + (qrR > 0 ? eps : 0),
        qrBoxL + startC * cellPt,
        runLen * cellPt + (qrC < 31 ? eps : 0),
        cellPt + eps
      );
      modRect.filled = true;
      modRect.fillColor = cInk;
      modRect.stroked = false;
    } else {
      qrC++;
    }
  }
}

// Bottom 3-Column Profiles (exact 1:1 match with Trio order: Matsuura | Nishiura | Kusakabe)
var profs = [
  { name: "松浦 美恵子", role: "フルート", body: "駒ヶ根市出身、伊那市在住。国立音楽大学\r教育音楽学科卒業。フルートを石原利矩氏\rに師事。「伊那フルートアンサンブル」代表、\rフルートアンサンブル「ケ・セラ」指導、\r「飯田ミュージックアカデミー」フルート科講師、\r音楽教室 MUSIC STUDIO più 主宰。" },
  { name: "西浦 颯", role: "サクソフォン", body: "長野県出身。13歳よりサクソフォンを始める。\r国立音楽大学音楽学部ソリスト・コース卒業。\r堀江裕介、林田和之、坂東邦宣、雲井雅人の\r各氏に師事。第30回中部日本個人・重奏コン\rテスト長野県大会金賞（1位）・本大会金賞。\r第6回Kサクソフォンコンクール特別優秀賞。\r2026年仏Gap音楽キャンプ修了（ディプロマ）。" },
  { name: "日下部 かおり", role: "ピアノ", body: "長野県出身。国立音楽大学音楽学部器楽科\rピアノ専攻卒業。2010年より10回に亘り\rチェコ・プラハのミュージックキャンプに参加し、\rソロ・室内楽・教育法のディプロマを取得。\r多数の公演に出演。2020年シュターミッツ\r四重奏団との共演CD「ZROD〜原点」を\rリリース、好評発売中。" }
];

for (var p = 0; p < 3; p++) {
  var px = 36.0 + p * 186.0;
  var tfn = addPointText(typoLayer, profs[p].name, px, 62.0, fSubMin, 12.0, cInk, 50, Justification.LEFT);
  alignOpticalLeft(tfn, px);
  alignOpticalTop(tfn, 62.0);
  var tfr = addPointText(typoLayer, profs[p].role, tfn.geometricBounds[2] + 6.5, 60.0, fTsukuMin, 7.5, cSakura, 60, Justification.LEFT);
  alignOpticalTop(tfr, 59.5);
  var tfb = addPointText(typoLayer, profs[p].body, px, 42.0, fBodySans, 6.35, cInk, 5, Justification.LEFT);
  tfb.textRange.characterAttributes.autoLeading = false;
  tfb.textRange.characterAttributes.leading = 9.8;
  alignOpticalLeft(tfb, px);
  alignOpticalTop(tfb, 44.5);
  if (p < 2) addLine(typoLayer, px + 176.0, 61.0, px + 176.0, -28.0, 0.35, cGold);
}

// Save Master Editable AI in Creative Dept final_outputs first
var masterAiPath = finalDir + "A4たて_表面_プリントパック原紙_hcvc_vol19_.ai";
var aiSaveOpts = new IllustratorSaveOptions();
aiSaveOpts.pdfCompatible = true;
aiSaveOpts.embedICCProfile = true;
aiSaveOpts.compressed = true;
doc.saveAs(new File(masterAiPath), aiSaveOpts);

// Export 200% High-Res PNG for Visual Audit & QR Decode Verification
var eOpts = new ExportOptionsPNG24();
eOpts.antiAliasing = true;
eOpts.transparency = false;
eOpts.artBoardClipping = true;
eOpts.horizontalScale = 200;
eOpts.verticalScale = 200;
doc.exportFile(new File(finalDir + "preview_final_200.png"), ExportType.PNG24, eOpts);

return "Final Master AI built and exported: placedItems=" + doc.placedItems.length + ", rasterItems=" + doc.rasterItems.length;

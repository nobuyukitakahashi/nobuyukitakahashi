// Final Production Build — Concept A: 春光ボタニカル ＆ 非対称均等アンサンブル
// 4,400 Yen (tax incl.) + Vector Common QR Code (31x31 matrix from QR_368068_cmyk.ai) + Embedded CMYK Rasters + Outlined PDF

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

var doc = app.open(new File(ddir + "backup_original_template.ai"));

var cInk = makeCMYK(52, 50, 52, 65);       // TAC = 219% <= 300%
var cMuted = makeCMYK(42, 38, 42, 25);
var cRose = makeCMYK(14, 76, 46, 2);
var cSage = makeCMYK(58, 26, 62, 12);
var cGold = makeCMYK(22, 34, 72, 6);
var cWhite = makeCMYK(0, 0, 0, 0);

var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "KozGoPr6N-Regular"]);
var fMedSans = getFontSafe(["SourceHanSansJP-Medium", "KozGoPr6N-Medium"]);
var fRoman = getFontSafe(["BodoniMT", "AGaramondPro-Regular"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "BodoniMT"]);

var BLEED_L = -2.19, BLEED_T = 620.96, BLEED_W = 612.28, BLEED_H = 686.19, CENTER_X = 303.95;

// Fix header typo vOL.19 -> VOL.19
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

var grp = bgLayer.groupItems.add();
placeRectAndEmbed(grp, ddir + "bg_concept_a_lumiere_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

var hdrGlow = grp.pathItems.roundedRectangle(609.0, 196.0, 218.0, 23.0, 10.0, 10.0);
hdrGlow.filled = true;
hdrGlow.fillColor = makeCMYK(1, 2, 4, 0);
hdrGlow.opacity = 72.0;
hdrGlow.stroked = false;

// Equalized 1:1:1 Trio Ensemble
placeFitWAndEmbed(grp, ddir + "artist_nishiura_cmyk.psd", 150.0, 474.0, 240.0);
placeFitWAndEmbed(grp, ddir + "artist_kusakabe_cmyk.psd", 276.0, 468.0, 134.0);
placeFitWAndEmbed(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 468.0, 192.0);

placeRectAndEmbed(grp, ddir + "veil_ecru_smooth_cmyk.psd", BLEED_L, 352.0, BLEED_W, 146.0);

var solidLower = grp.pathItems.rectangle(218.0, BLEED_L, BLEED_W, 283.23);
solidLower.filled = true;
solidLower.fillColor = makeCMYK(2, 3, 5, 0);
solidLower.opacity = 95.0;
solidLower.stroked = false;

var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
clip.filled = false;
clip.stroked = false;
clip.clipping = true;
grp.clipped = true;

// Sculptural Vertical Display Title
var heroX = 484.0;
var tfRubyTop = addPointText(typoLayer, "― し ゅ ん そ う ―", heroX, 556.0, fTsukuMin, 8.0, cRose, 140, Justification.CENTER);
alignOpticalCenterX(tfRubyTop, heroX);

var tfHaru = addPointText(typoLayer, "春", heroX, 536.0, fHeroMin, 75.0, cInk, 0, Justification.CENTER);
alignOpticalCenterX(tfHaru, heroX);
alignOpticalTop(tfHaru, 540.0);

var tfSou = addPointText(typoLayer, "奏", heroX, 451.0, fHeroMin, 75.0, cInk, 0, Justification.CENTER);
alignOpticalCenterX(tfSou, heroX);
alignOpticalTop(tfSou, 455.0);

var tfEn = addPointText(typoLayer, "S H U N S O", heroX, 360.0, fGaramond, 8.0, cGold, 200, Justification.CENTER);
alignOpticalCenterX(tfEn, heroX);

addLine(typoLayer, 434.0, 542.0, 434.0, 330.0, 0.45, cGold);
var tfSub = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 418.0, 540.0, fTsukuMin, 12.8, cInk, 115, Justification.LEFT, TextOrientation.VERTICAL);
alignOpticalTop(tfSub, 540.0);

// Trio Equal Credit Line
var tfTrioCap = addPointText(typoLayer, "Flute  松浦 美恵子     ×     Saxophone  西浦 颯     ×     Piano  日下部 かおり", CENTER_X, 222.0, fSubMin, 9.2, cSage, 75, Justification.CENTER);
alignOpticalCenterX(tfTrioCap, CENTER_X);

// Mid-Lower Architectural Info Grid (Y = 206 .. 76; Divider at X = 334.0)
addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
addLine(typoLayer, 334.0, 196.0, 334.0, 86.0, 0.35, cGold);

var tfYear = addPointText(typoLayer, "2027", 38.0, 190.0, fRoman, 13.5, cGold, 120, Justification.LEFT);
alignOpticalLeft(tfYear, 38.0);
alignOpticalTop(tfYear, 193.0);

var tfDate = addPointText(typoLayer, "4.18", 38.0, 174.0, fRoman, 45.0, cInk, 20, Justification.LEFT);
alignOpticalLeft(tfDate, 38.0);
alignOpticalTop(tfDate, 176.0);

addPointText(typoLayer, "SUN", 132.0, 155.0, fRoman, 12.5, cRose, 130, Justification.LEFT);
addPointText(typoLayer, "［日］", 165.0, 155.5, fTsukuMin, 9.2, cInk, 35, Justification.LEFT);
addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", 132.0, 138.0, fSubMin, 10.6, cInk, 35, Justification.LEFT);

var tfVenue = addPointText(typoLayer, "会場：サロンド タツ   飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 114.0, fBodySans, 7.3, cInk, 10, Justification.LEFT);
alignOpticalLeft(tfVenue, 38.0);

var tfPriceLabel = addPointText(typoLayer, "入場料：お1人様", 38.0, 91.0, fSubMin, 9.0, cInk, 25, Justification.LEFT);
alignOpticalLeft(tfPriceLabel, 38.0);
var tfPriceA = addPointText(typoLayer, "4,400", 113.0, 90.5, fRoman, 21.5, cInk, 15, Justification.LEFT);
alignOpticalLeft(tfPriceA, 113.0);
var pbA = tfPriceA.duplicate().createOutline();
var pbBoundsA = pbA.geometricBounds;
pbA.remove();
var tfYenA = addPointText(typoLayer, "円（税込・全席自由）", pbBoundsA[2] + 4.5, 91.0, fSubMin, 8.4, cInk, 20, Justification.LEFT);
alignOpticalBottom(tfYenA, pbBoundsA[3] + 0.8);

// Vector Common QR Code in dedicated right pocket of left block (X = 272 .. 320, Y = 171 .. 123)
var qrBoxL = 272.0, qrBoxT = 171.0, qrBoxSize = 48.0;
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
var eps = 0.03;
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

var tfWebCtaA = addPointText(typoLayer, "WEB申込 ▶", qrBoxL + qrBoxSize / 2.0, 111.0, fMedSans, 6.0, cRose, 20, Justification.CENTER);
alignOpticalCenterX(tfWebCtaA, qrBoxL + qrBoxSize / 2.0);

// Right Block: Program (X = 350 .. 572)
var tfProgHead = addPointText(typoLayer, "PROGRAM", 350.0, 192.0, fGaramond, 8.6, cGold, 240, Justification.LEFT);
alignOpticalLeft(tfProgHead, 350.0);
alignOpticalTop(tfProgHead, 193.0);

var progText =
  "エルガー：《愛の挨拶》《威風堂々》\r" +
  "グリーグ：《春によす》\r" +
  "プーランク：《フルート・ソナタ》《トリオ》\r" +
  "イベール：《2つの間奏曲》\r" +
  "サン＝サーンス：《白鳥》　ほか";
var tfProgA = addPointText(typoLayer, progText, 350.0, 174.0, fTsukuMin, 8.5, cInk, 25, Justification.LEFT);
tfProgA.textRange.characterAttributes.autoLeading = false;
tfProgA.textRange.characterAttributes.leading = 14.5;
alignOpticalLeft(tfProgA, 350.0);
alignOpticalTop(tfProgA, 178.0);

var tfProgNote = addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます", 350.0, 86.0, fBodySans, 6.0, cMuted, 10, Justification.LEFT);
alignOpticalLeft(tfProgNote, 350.0);

// Bottom 3-Column Profiles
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
  var tfr = addPointText(typoLayer, profs[p].role, tfn.geometricBounds[2] + 6.5, 60.0, fTsukuMin, 7.5, cRose, 60, Justification.LEFT);
  alignOpticalTop(tfr, 59.5);
  var tfb = addPointText(typoLayer, profs[p].body, px, 42.0, fBodySans, 6.35, cInk, 5, Justification.LEFT);
  tfb.textRange.characterAttributes.autoLeading = false;
  tfb.textRange.characterAttributes.leading = 9.8;
  alignOpticalLeft(tfb, px);
  alignOpticalTop(tfb, 44.5);
  if (p < 2) addLine(typoLayer, px + 176.0, 61.0, px + 176.0, -28.0, 0.35, cGold);
}

// 1. Save Editable Master AI
var aiSaveOpts = new IllustratorSaveOptions();
aiSaveOpts.pdfCompatible = true;
aiSaveOpts.embedICCProfile = true;
aiSaveOpts.compressed = true;
doc.saveAs(new File(finalDir + "A4たて_表面_プリントパック原紙_hcvc_vol19_案A_春光ボタニカル.ai"), aiSaveOpts);

// 2. Export 200% High-Res PNG for Visual Audit & QR Decode Verification
var eOpts = new ExportOptionsPNG24();
eOpts.antiAliasing = true;
eOpts.transparency = false;
eOpts.artBoardClipping = true;
eOpts.horizontalScale = 200;
eOpts.verticalScale = 200;
doc.exportFile(new File(finalDir + "preview_final_A_200.png"), ExportType.PNG24, eOpts);

// 3. Outline unlocked text frames and save Outlined AI + Outlined PDF
for (var t = doc.textFrames.length - 1; t >= 0; t--) {
  try {
    var tfItem = doc.textFrames[t];
    if (!tfItem.layer.locked) {
      tfItem.createOutline();
    }
  } catch (e) {}
}
doc.saveAs(new File(finalDir + "A4たて_表面_プリントパック原紙_hcvc_vol19_案A_春光ボタニカル_outlined.ai"), aiSaveOpts);

var pdfOpts = new PDFSaveOptions();
pdfOpts.compatibility = PDFCompatibility.ACROBAT7;
pdfOpts.preserveEditability = false;
doc.saveAs(new File(finalDir + "A4たて_表面_プリントパック原紙_hcvc_vol19_案A_春光ボタニカル_outlined.pdf"), pdfOpts);

return "Concept A Final AI + Outlined PDF built: placedItems=" + doc.placedItems.length + ", rasterItems=" + doc.rasterItems.length;

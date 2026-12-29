// Concept C (v3 Final Candidate): パリ室内楽サロン・モダン ＆ 3連ラウンドアーチ完全均等ポートレート
function makeCMYK(c, m, y, k) { var col = new CMYKColor(); col.cyan = c; col.magenta = m; col.yellow = y; col.black = k; return col; }
function getFontSafe(cands) { for (var i = 0; i < cands.length; i++) { try { var f = app.textFonts.getByName(cands[i]); if (f) return f; } catch (e) {} } return app.textFonts[0]; }
function alignOpticalCenterX(item, cx) { var d = item.duplicate().createOutline(); var b = d.geometricBounds; d.remove(); item.left += (cx - (b[0] + b[2]) / 2.0); }
function alignOpticalLeft(item, lx) { var d = item.duplicate().createOutline(); var b = d.geometricBounds; d.remove(); item.left += (lx - b[0]); }
function alignOpticalTop(item, ty) { var d = item.duplicate().createOutline(); var b = d.geometricBounds; d.remove(); item.top += (ty - b[1]); }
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
  var p = layer.pathItems.add(); p.setEntirePath([[x1, y1], [x2, y2]]); p.filled = false; p.stroked = true; p.strokeWidth = sw; p.strokeColor = col; return p;
}
function placeFitW(cont, fp, l, t, w) {
  var pl = cont.placedItems.add(); pl.file = new File(fp); var s = w / pl.width; pl.width = w; pl.height = pl.height * s; pl.left = l; pl.top = t; return pl;
}
function placeRect(cont, fp, l, t, w, h) {
  var pl = cont.placedItems.add(); pl.file = new File(fp); pl.width = w; pl.height = h; pl.left = l; pl.top = t; return pl;
}
function createArchPath(container, left, top, w, h) {
  var r = w / 2.0, k = 0.55228475 * r, right = left + w, bottom = top - h, archSpringY = top - r, cx = left + r;
  var p = container.pathItems.add(); p.closed = true;
  var pt0 = p.pathPoints.add(); pt0.anchor = [left, bottom]; pt0.leftDirection = [left, bottom]; pt0.rightDirection = [left, bottom]; pt0.pointType = PointType.CORNER;
  var pt1 = p.pathPoints.add(); pt1.anchor = [left, archSpringY]; pt1.leftDirection = [left, archSpringY]; pt1.rightDirection = [left, archSpringY + k]; pt1.pointType = PointType.SMOOTH;
  var pt2 = p.pathPoints.add(); pt2.anchor = [cx, top]; pt2.leftDirection = [cx - k, top]; pt2.rightDirection = [cx + k, top]; pt2.pointType = PointType.SMOOTH;
  var pt3 = p.pathPoints.add(); pt3.anchor = [right, archSpringY]; pt3.leftDirection = [right, archSpringY + k]; pt3.rightDirection = [right, archSpringY]; pt3.pointType = PointType.SMOOTH;
  var pt4 = p.pathPoints.add(); pt4.anchor = [right, bottom]; pt4.leftDirection = [right, bottom]; pt4.rightDirection = [right, bottom]; pt4.pointType = PointType.CORNER;
  return p;
}

while (app.documents.length > 0) { app.documents[0].close(SaveOptions.DONOTSAVECHANGES); }

var ddir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var doc = app.open(new File(ddir + "backup_original_template.ai"));

var cNavy = makeCMYK(88, 68, 36, 28);
var cMuted = makeCMYK(58, 42, 30, 10);
var cCoral = makeCMYK(10, 75, 42, 0);
var cGold = makeCMYK(24, 34, 72, 6);

var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "KozGoPr6N-Regular"]);
var fRoman = getFontSafe(["BodoniMT", "AGaramondPro-Regular"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "BodoniMT"]);

var BLEED_L = -2.19, BLEED_T = 620.96, BLEED_W = 612.28, BLEED_H = 686.19;

var titleLayer = doc.layers.getByName("title");
titleLayer.locked = false;
for (var i = 0; i < doc.textFrames.length; i++) {
  var tf0 = doc.textFrames[i];
  if (tf0.layer.name === "title") {
    if (tf0.contents === "vOL.19") tf0.contents = "VOL.19";
    tf0.textRange.characterAttributes.fillColor = cNavy;
  }
}

var bgLayer = doc.layers.add(); bgLayer.name = "visual_stage"; bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);
var typoLayer = doc.layers.add(); typoLayer.name = "typography"; typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

var grp = bgLayer.groupItems.add();
placeRect(grp, ddir + "bg_concept_3_french_modern_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);
var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
clip.filled = false; clip.stroked = false; clip.clipping = true; grp.clipped = true;

// Top-Left Clean Alabaster Editorial Header (X = 36 .. 300 -> 100% clear of upper-right cherry branch!)
addPointText(typoLayer, "CHAMBER MUSIC IN SPRING  —  SALON CONCERT", 38.0, 568.0, fGaramond, 7.5, cGold, 220, Justification.LEFT);
var tfTitleC = addPointText(typoLayer, "春 奏", 36.0, 550.0, fHeroMin, 56.0, cNavy, 50, Justification.LEFT);
alignOpticalLeft(tfTitleC, 36.0); alignOpticalTop(tfTitleC, 550.0);

addPointText(typoLayer, "― しゅんそう ―", 190.0, 526.0, fTsukuMin, 8.8, cCoral, 160, Justification.LEFT);
addLine(typoLayer, 36.0, 482.0, 290.0, 482.0, 0.45, cGold);
var tfSubC = addPointText(typoLayer, "三つの音色が紡ぐ、春の名曲たち", 36.0, 466.0, fSubMin, 13.4, cNavy, 90, Justification.LEFT);
alignOpticalLeft(tfSubC, 36.0);
addPointText(typoLayer, "フルート・サクソフォン・ピアノによる春の室内楽アンサンブル", 36.0, 449.0, fTsukuMin, 8.0, cMuted, 40, Justification.LEFT);

// 3 IDENTICAL French Salon Arches (archTop = 432, archW = 162, archH = 166 -> bottom = 266; ZERO stripe rectangles, pure crisp arch clipping!)
var archW = 162.0, archH = 166.0, archTop = 432.0;
var archXs = [36.0, 223.0, 410.0];
var artistSpecs = [
  { file: ddir + "artist_matsuura_cmyk.psd", left: -48.3, top: 418.0, w: 232.0, tint: makeCMYK(3, 6, 6, 0) },
  { file: ddir + "artist_nishiura_cmyk.psd", left: 212.7, top: 418.0, w: 308.0, tint: makeCMYK(4, 3, 6, 0) },
  { file: ddir + "artist_kusakabe_cmyk.psd", left: 391.9, top: 418.0, w: 171.5, tint: makeCMYK(3, 6, 5, 0) }
];

for (var a = 0; a < 3; a++) {
  var ax = archXs[a];
  var bgArch = createArchPath(bgLayer, ax, archTop, archW, archH);
  bgArch.filled = true; bgArch.fillColor = artistSpecs[a].tint; bgArch.stroked = false;

  var aGrp = bgLayer.groupItems.add();
  placeFitW(aGrp, artistSpecs[a].file, artistSpecs[a].left, artistSpecs[a].top, artistSpecs[a].w);

  var maskArch = createArchPath(aGrp, ax, archTop, archW, archH);
  maskArch.filled = false; maskArch.stroked = false; maskArch.clipping = true; aGrp.clipped = true;

  var borderArch = createArchPath(bgLayer, ax, archTop, archW, archH);
  borderArch.filled = false; borderArch.stroked = true; borderArch.strokeWidth = 0.65; borderArch.strokeColor = cGold;
}

var archLabels = [
  { cx: 117.0, role: "FLUTE", name: "松浦 美恵子" },
  { cx: 304.0, role: "SAXOPHONE", name: "西浦 颯" },
  { cx: 491.0, role: "PIANO", name: "日下部 かおり" }
];
for (var k = 0; k < 3; k++) {
  var rTf = addPointText(typoLayer, archLabels[k].role, archLabels[k].cx, 253.0, fGaramond, 7.0, cCoral, 180, Justification.CENTER);
  alignOpticalCenterX(rTf, archLabels[k].cx);
  var nTf = addPointText(typoLayer, archLabels[k].name, archLabels[k].cx, 238.0, fSubMin, 12.4, cNavy, 60, Justification.CENTER);
  alignOpticalCenterX(nTf, archLabels[k].cx);
}

// Info & Program Grid (Y = 220 .. 82)
addLine(typoLayer, 36.0, 220.0, 572.0, 220.0, 0.55, cNavy);
addLine(typoLayer, 36.0, 82.0, 572.0, 82.0, 0.55, cNavy);
addLine(typoLayer, 286.0, 210.0, 286.0, 92.0, 0.35, cGold);

var tfY3 = addPointText(typoLayer, "2027", 38.0, 205.0, fRoman, 12.5, cGold, 130, Justification.LEFT);
alignOpticalLeft(tfY3, 38.0); alignOpticalTop(tfY3, 208.0);
var tfD3 = addPointText(typoLayer, "04.18", 38.0, 190.0, fRoman, 42.0, cNavy, 15, Justification.LEFT);
alignOpticalLeft(tfD3, 38.0); alignOpticalTop(tfD3, 191.0);
addPointText(typoLayer, "SUN ［日］", 148.0, 174.0, fSubMin, 9.8, cCoral, 70, Justification.LEFT);
addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", 148.0, 157.0, fSubMin, 10.6, cNavy, 35, Justification.LEFT);
addPointText(typoLayer, "会場：サロンド タツ   長野県飯田市銀座3-1-1 トップヒルズ第2D棟", 38.0, 129.0, fBodySans, 7.3, cNavy, 10, Justification.LEFT);
addPointText(typoLayer, "入場料：お1人様", 38.0, 102.0, fTsukuMin, 9.0, cNavy, 30, Justification.LEFT);
addPointText(typoLayer, "6,600", 114.0, 101.5, fRoman, 21.5, cNavy, 15, Justification.LEFT);
addPointText(typoLayer, "円（税込・全席自由）", 172.0, 102.0, fTsukuMin, 8.6, cNavy, 20, Justification.LEFT);

var tfPhC = addPointText(typoLayer, "PROGRAM", 304.0, 205.0, fGaramond, 8.2, cGold, 240, Justification.LEFT);
alignOpticalLeft(tfPhC, 304.0); alignOpticalTop(tfPhC, 207.0);
var progC = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》　ほか";
var tfPrC = addPointText(typoLayer, progC, 304.0, 188.0, fTsukuMin, 8.6, cNavy, 30, Justification.LEFT);
tfPrC.textRange.characterAttributes.autoLeading = false; tfPrC.textRange.characterAttributes.leading = 15.0;
alignOpticalLeft(tfPrC, 304.0); alignOpticalTop(tfPrC, 192.0);
addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます。", 304.0, 94.0, fBodySans, 6.2, cMuted, 10, Justification.LEFT);

var profs = [
  { name: "松浦 美恵子", role: "フルート", body: "駒ヶ根市出身、伊那市在住。国立音楽大学\r教育音楽学科卒業。フルートを石原利矩氏\rに師事。「伊那フルートアンサンブル」代表、\rフルートアンサンブル「ケ・セラ」指導、\r「飯田ミュージックアカデミー」フルート科講師、\r音楽教室 MUSIC STUDIO più 主宰。" },
  { name: "西浦 颯", role: "サクソフォン", body: "長野県出身。13歳よりサクソフォンを始める。\r国立音楽大学音楽学部ソリスト・コース卒業。\r堀江裕介、林田和之、坂東邦宣、雲井雅人の\r各氏に師事。第30回中部日本個人・重奏コン\rテスト長野県大会金賞（1位）・本大会金賞。\r第6回Kサクソフォンコンクール特別優秀賞。\r2026年仏Gap音楽キャンプ修了（ディプロマ）。" },
  { name: "日下部 かおり", role: "ピアノ", body: "長野県出身。国立音楽大学音楽学部器楽科\rピアノ専攻卒業。2010年より10回に亘り\rチェコ・プラハのミュージックキャンプに参加し、\rソロ・室内楽・教育法のディプロマを取得。\r多数の公演に出演。2020年シュターミッツ\r四重奏団との共演CD「ZROD〜原点」を\rリリース、好評発売中。" }
];

for (var p = 0; p < 3; p++) {
  var px = 36.0 + p * 186.0;
  var tfn = addPointText(typoLayer, profs[p].name, px, 66.0, fSubMin, 11.6, cNavy, 50, Justification.LEFT);
  alignOpticalLeft(tfn, px); alignOpticalTop(tfn, 66.0);
  var tfr = addPointText(typoLayer, profs[p].role, tfn.geometricBounds[2] + 6.5, 64.0, fTsukuMin, 7.3, cCoral, 60, Justification.LEFT);
  alignOpticalTop(tfr, 63.5);
  var tfb = addPointText(typoLayer, profs[p].body, px, 46.0, fBodySans, 6.3, cNavy, 5, Justification.LEFT);
  tfb.textRange.characterAttributes.autoLeading = false; tfb.textRange.characterAttributes.leading = 9.7;
  alignOpticalLeft(tfb, px); alignOpticalTop(tfb, 48.5);
  if (p < 2) addLine(typoLayer, px + 176.0, 65.0, px + 176.0, -26.0, 0.35, cGold);
}

doc.saveAs(new File(ddir + "draft_concept_C_v3.ai"));
var eOpts = new ExportOptionsPNG24(); eOpts.antiAliasing = true; eOpts.transparency = false; eOpts.artBoardClipping = true; eOpts.horizontalScale = 180; eOpts.verticalScale = 180;
doc.exportFile(new File(ddir + "preview_concept_C_v3.png"), ExportType.PNG24, eOpts);
doc.close(SaveOptions.DONOTSAVECHANGES);
return "Concept C v3 OK";

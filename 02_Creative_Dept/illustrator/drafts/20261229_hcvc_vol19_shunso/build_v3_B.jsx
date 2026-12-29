// Concept B (v3 Final Candidate): 春霞シルクスコア ＆ 全幅パノラマ完全対等トリオ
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

while (app.documents.length > 0) { app.documents[0].close(SaveOptions.DONOTSAVECHANGES); }

var ddir = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/20261229_hcvc_vol19_shunso/";
var doc = app.open(new File(ddir + "backup_original_template.ai"));

var cInk = makeCMYK(58, 52, 48, 62);
var cMuted = makeCMYK(42, 36, 38, 22);
var cSakura = makeCMYK(12, 74, 40, 0);
var cLeaf = makeCMYK(56, 20, 65, 8);
var cGold = makeCMYK(22, 34, 74, 5);

var fHeroMin = getFontSafe(["DNPShueiShogoMinStd-Hv", "ShipporiMincho-SemiBold"]);
var fTsukuMin = getFontSafe(["TsukuAOldMinPr6N-L", "ShipporiMincho-Medium"]);
var fSubMin = getFontSafe(["ShipporiMincho-Medium", "SourceHanSerif-Medium"]);
var fBodySans = getFontSafe(["SourceHanSansJP-Regular", "KozGoPr6N-Regular"]);
var fRoman = getFontSafe(["BodoniMT", "AGaramondPro-Regular"]);
var fRomanIt = getFontSafe(["BodoniMT-Italic", "Garamond-Italic"]);
var fGaramond = getFontSafe(["AGaramondPro-Regular", "BodoniMT"]);

var BLEED_L = -2.19, BLEED_T = 620.96, BLEED_W = 612.28, BLEED_H = 686.19, CENTER_X = 303.95;

var titleLayer = doc.layers.getByName("title");
titleLayer.locked = false;
for (var i = 0; i < doc.textFrames.length; i++) {
  var tf0 = doc.textFrames[i];
  if (tf0.layer.name === "title") {
    if (tf0.contents === "vOL.19") tf0.contents = "VOL.19";
    tf0.textRange.characterAttributes.fillColor = cInk;
  }
}

var bgLayer = doc.layers.add(); bgLayer.name = "visual_stage"; bgLayer.move(titleLayer, ElementPlacement.PLACEAFTER);
var typoLayer = doc.layers.add(); typoLayer.name = "typography"; typoLayer.move(titleLayer, ElementPlacement.PLACEBEFORE);

var grp = bgLayer.groupItems.add();
placeRect(grp, ddir + "bg_concept_c_harusai_cmyk.tif", BLEED_L, BLEED_T, BLEED_W, BLEED_H);

// Soft luminous backdrop behind subtitle so silk ribbons never reduce legibility
var subGlow = grp.pathItems.roundedRectangle(476.0, 148.0, 312.0, 24.0, 12.0, 12.0);
subGlow.filled = true; subGlow.fillColor = makeCMYK(1, 2, 4, 0); subGlow.opacity = 58.0; subGlow.stroked = false;

// Full-Width 1:1:1 Symmetrical Trio Panorama (head heights 70pt, head centers X = 142 | 302 | 468, equal eye level!)
placeFitW(grp, ddir + "artist_nishiura_cmyk.psd", 226.0, 442.0, 256.0);
placeFitW(grp, ddir + "artist_kusakabe_cmyk.psd", 386.0, 437.0, 143.0);
placeFitW(grp, ddir + "artist_matsuura_cmyk.psd", BLEED_L, 435.0, 198.0);

// Ultra-smooth 256-level dithered CMYK spring mist veil (ZERO banding!)
placeRect(grp, ddir + "veil_ecru_smooth_cmyk.psd", BLEED_L, 336.0, BLEED_W, 134.0);

var solidLower = grp.pathItems.rectangle(216.0, BLEED_L, BLEED_W, 281.23);
solidLower.filled = true; solidLower.fillColor = makeCMYK(1, 2, 5, 0); solidLower.opacity = 96.0; solidLower.stroked = false;

var clip = grp.pathItems.rectangle(BLEED_T, BLEED_L, BLEED_W, BLEED_H);
clip.filled = false; clip.stroked = false; clip.clipping = true; grp.clipped = true;

// Centered Festive Classical Header
var tfFr = addPointText(typoLayer, "Printemps en Trio", CENTER_X, 568.0, fRomanIt, 12.0, cGold, 110, Justification.CENTER);
alignOpticalCenterX(tfFr, CENTER_X);

var tfTitle = addPointText(typoLayer, "春  奏", CENTER_X, 548.0, fHeroMin, 62.0, cInk, 80, Justification.CENTER);
alignOpticalCenterX(tfTitle, CENTER_X); alignOpticalTop(tfTitle, 550.0);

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

// Symphonic Central Date & Program Layout
addLine(typoLayer, 36.0, 206.0, 572.0, 206.0, 0.5, cGold);
addLine(typoLayer, 36.0, 76.0, 572.0, 76.0, 0.5, cGold);
addLine(typoLayer, 224.0, 196.0, 224.0, 86.0, 0.35, cGold);
addLine(typoLayer, 396.0, 196.0, 396.0, 86.0, 0.35, cGold);

var tfPhB = addPointText(typoLayer, "PROGRAM", 38.0, 192.0, fGaramond, 8.2, cLeaf, 220, Justification.LEFT);
alignOpticalLeft(tfPhB, 38.0); alignOpticalTop(tfPhB, 193.0);
var progShort = "エルガー：《愛の挨拶》《威風堂々》\rグリーグ：《春によす》\rプーランク：《フルート・ソナタ》《トリオ》\rイベール：《2つの間奏曲》\rサン＝サーンス：《白鳥》　ほか";
var tfPrB = addPointText(typoLayer, progShort, 38.0, 175.0, fTsukuMin, 7.8, cInk, 15, Justification.LEFT);
tfPrB.textRange.characterAttributes.autoLeading = false; tfPrB.textRange.characterAttributes.leading = 13.5;
alignOpticalLeft(tfPrB, 38.0); alignOpticalTop(tfPrB, 178.0);
addPointText(typoLayer, "※曲目・曲順は変更となる場合がございます", 38.0, 86.0, fBodySans, 5.8, cMuted, 5, Justification.LEFT);

var cxMid = 310.0;
var tfYrB = addPointText(typoLayer, "2027年", cxMid, 190.0, fTsukuMin, 10.5, cInk, 120, Justification.CENTER);
alignOpticalCenterX(tfYrB, cxMid);
var tfDtB = addPointText(typoLayer, "4/18", cxMid - 16.0, 174.0, fRoman, 42.0, cInk, 10, Justification.CENTER);
alignOpticalCenterX(tfDtB, cxMid - 16.0); alignOpticalTop(tfDtB, 174.0);
addPointText(typoLayer, "［日］", cxMid + 36.0, 162.0, fSubMin, 9.2, cInk, 20, Justification.LEFT);
addPointText(typoLayer, "SUN", cxMid + 37.0, 146.0, fRoman, 11.5, cSakura, 100, Justification.LEFT);
var tfTmB = addPointText(typoLayer, "開場 14:00 ／ 開演 14:30", cxMid, 112.0, fSubMin, 10.5, cInk, 40, Justification.CENTER);
alignOpticalCenterX(tfTmB, cxMid);

addPointText(typoLayer, "会場：サロンド タツ", 410.0, 184.0, fSubMin, 10.0, cInk, 35, Justification.LEFT);
addPointText(typoLayer, "飯田市銀座3-1-1 トップヒルズ第2D棟", 410.0, 169.0, fBodySans, 7.0, cInk, 10, Justification.LEFT);
addLine(typoLayer, 410.0, 154.0, 570.0, 154.0, 0.3, cGold);
addPointText(typoLayer, "入場料：お1人様 〈全席自由〉", 410.0, 138.0, fTsukuMin, 8.6, cInk, 30, Justification.LEFT);
var tfPriceB = addPointText(typoLayer, "6,600", 410.0, 104.0, fRoman, 27.0, cInk, 15, Justification.LEFT);
alignOpticalLeft(tfPriceB, 410.0); alignOpticalTop(tfPriceB, 124.0);
addPointText(typoLayer, "円（税込）", 486.0, 105.0, fSubMin, 9.0, cInk, 20, Justification.LEFT);

var profs = [
  { name: "松浦 美恵子", role: "フルート", body: "駒ヶ根市出身、伊那市在住。国立音楽大学\r教育音楽学科卒業。フルートを石原利矩氏\rに師事。「伊那フルートアンサンブル」代表、\rフルートアンサンブル「ケ・セラ」指導、\r「飯田ミュージックアカデミー」フルート科講師、\r音楽教室 MUSIC STUDIO più 主宰。" },
  { name: "西浦 颯", role: "サクソフォン", body: "長野県出身。13歳よりサクソフォンを始める。\r国立音楽大学音楽学部ソリスト・コース卒業。\r堀江裕介、林田和之、坂東邦宣、雲井雅人の\r各氏に師事。第30回中部日本個人・重奏コン\rテスト長野県大会金賞（1位）・本大会金賞。\r第6回Kサクソフォンコンクール特別優秀賞。\r2026年仏Gap音楽キャンプ修了（ディプロマ）。" },
  { name: "日下部 かおり", role: "ピアノ", body: "長野県出身。国立音楽大学音楽学部器楽科\rピアノ専攻卒業。2010年より10回に亘り\rチェコ・プラハのミュージックキャンプに参加し、\rソロ・室内楽・教育法のディプロマを取得。\r多数の公演に出演。2020年シュターミッツ\r四重奏団との共演CD「ZROD〜原点」を\rリリース、好評発売中。" }
];

for (var p = 0; p < 3; p++) {
  var px = 36.0 + p * 186.0;
  var tfn = addPointText(typoLayer, profs[p].name, px, 62.0, fSubMin, 12.0, cInk, 50, Justification.LEFT);
  alignOpticalLeft(tfn, px); alignOpticalTop(tfn, 62.0);
  var tfr = addPointText(typoLayer, profs[p].role, tfn.geometricBounds[2] + 6.5, 60.0, fTsukuMin, 7.5, cSakura, 60, Justification.LEFT);
  alignOpticalTop(tfr, 59.5);
  var tfb = addPointText(typoLayer, profs[p].body, px, 42.0, fBodySans, 6.35, cInk, 5, Justification.LEFT);
  tfb.textRange.characterAttributes.autoLeading = false; tfb.textRange.characterAttributes.leading = 9.8;
  alignOpticalLeft(tfb, px); alignOpticalTop(tfb, 44.5);
  if (p < 2) addLine(typoLayer, px + 176.0, 61.0, px + 176.0, -28.0, 0.35, cGold);
}

doc.saveAs(new File(ddir + "draft_concept_B_v3.ai"));
var eOpts = new ExportOptionsPNG24(); eOpts.antiAliasing = true; eOpts.transparency = false; eOpts.artBoardClipping = true; eOpts.horizontalScale = 180; eOpts.verticalScale = 180;
doc.exportFile(new File(ddir + "preview_concept_B_v3.png"), ExportType.PNG24, eOpts);
doc.close(SaveOptions.DONOTSAVECHANGES);
return "Concept B v3 OK";

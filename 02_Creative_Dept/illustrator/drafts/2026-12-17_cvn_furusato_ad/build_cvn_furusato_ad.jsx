// Build: 南信州新聞 ふるさと合同企業説明会 株式会社cvn 企業広告 (W122.5 x H99mm CMYK)
// Editorial 62:38 Asymmetric Split / Anti-Box / TAC <= 230% Newspaper-Safe

#target illustrator

var logoSrcPath = "C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm/2027-01-01_ヨシザワ印刷_年末広告_W123_H87mm.ai";
var photoPath   = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-17_cvn_furusato_ad/assets/photo_staff_cmyk.tif";

var MM = 2.83464567;
var W = 122.5 * MM; // 347.244pt
var H = 99.0 * MM;  // 280.630pt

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

function alignBottomTo(tf, targetBottomY) {
  var b = getVisualBounds(tf);
  tf.translate(0, targetBottomY - b[3]);
}

function addLine(layer, x1, y1, x2, y2, color, width, opacity) {
  var p = layer.pathItems.add();
  p.setEntirePath([[x1, y1], [x2, y2]]);
  p.filled = false;
  p.stroked = true;
  p.strokeColor = color;
  p.strokeWidth = width;
  if (opacity !== undefined) p.opacity = opacity;
  return p;
}

// 1. Open logo source temporarily to grab official cvn vector logo
var srcDoc = app.open(new File(logoSrcPath));
var srcLayer = srcDoc.layers.getByName("レイヤー 3");
var origCvnLogo = srcLayer.pageItems[0];

// 2. Create new CMYK Document (122.5 x 99 mm)
var preset = new DocumentPreset();
preset.title = "cvn_furusato_ad_99x122.5mm";
preset.width = W;
preset.height = H;
preset.colorMode = DocumentColorSpace.CMYK;
preset.units = RulerUnits.Millimeters;

var doc = app.documents.addDocument(DocumentColorSpace.CMYK, preset);
// Ensure artboard rect starts at [0, 0, W, -H]
doc.artboards[0].artboardRect = [0, 0, W, -H];

// Duplicate official cvn logo into new doc, then close source without saving
var layLogo = doc.layers.add(); layLogo.name = "04_公式ロゴ";
var cvnLogo = origCvnLogo.duplicate(layLogo, ElementPlacement.PLACEATBEGINNING);
srcDoc.close(SaveOptions.DONOTSAVECHANGES);

// Fonts (Commercial DTP Pro Fonts)
var fMinchoHv = getFont(["DNPShueiShogoMinStd-Hv", "KozMinPr6N-Heavy", "ShipporiMincho-SemiBold"]);
var fSansHv   = getFont(["KozGoPr6N-Heavy", "DNPShueiGoKinStd-B", "SourceHanSansJP-Heavy"]);
var fSansB    = getFont(["KozGoPr6N-Bold", "SourceHanSansJP-Bold"]);
var fSansM    = getFont(["KozGoPr6N-Medium", "SourceHanSansJP-Medium"]);
var fSansR    = getFont(["KozGoPr6N-Regular", "SourceHanSansJP-Regular"]);
var fDinB     = getFont(["DIN2014-Bold", "Montserrat-Bold", "KozGoPr6N-Heavy"]);
var fDinD     = getFont(["DIN2014-Demi", "Montserrat-SemiBold", "KozGoPr6N-Bold"]);

// Palette (Newspaper-safe CMYK: TAC <= 215%)
var colCanvas      = cmyk(1, 1, 3, 0);     // Crisp warm paper white
var colCvnGreen    = cmyk(90, 0, 70, 0);   // CVN Brand Green (Official C90 M0 Y70 K0, TAC 160%)
var colDeepEmerald = cmyk(90, 20, 70, 35); // Deep Emerald (TAC 215%)
var colAccentOrg   = cmyk(0, 58, 95, 0);   // Sharp Accent Orange (TAC 153%)
var colInk         = cmyk(0, 0, 0, 92);    // Newspaper Crisp Black
var colSubInk      = cmyk(0, 0, 0, 62);    // Muted Gray Ink
var colHairline    = cmyk(0, 0, 0, 22);    // Subtle Hairline
var colWhite       = cmyk(0, 0, 0, 0);     // Paper White
var colSoftMint    = cmyk(18, 0, 14, 0);   // Soft Mint for dark panel subtext

// Grid Constants (62:38 Asymmetric Split)
var splitX = 214.0;
var rightW = W - splitX; // 133.244pt
var padL   = 14.0;
var contentW = splitX - padL * 2; // 186pt
var photoH = 154.0;

// Layers
var layGuide = doc.layers.add(); layGuide.name = "01_ガイド_仕上がり枠";
var layBg    = doc.layers.add(); layBg.name    = "02_背景_グラフィック";
var layPhoto = doc.layers.add(); layPhoto.name = "03_写真_マスク";
// layLogo already created as "04_公式ロゴ"
var layCopy  = doc.layers.add(); layCopy.name  = "05_メインコピー_本文";
var layInfo  = doc.layers.add(); layInfo.name  = "06_ブース案内_募集要項";

// Reorder layers top-to-bottom: Guide -> Info -> Copy -> Logo -> Photo -> Bg
layGuide.zOrder(ZOrderMethod.BRINGTOFRONT);
layInfo.zOrder(ZOrderMethod.SENDTOBACK);
layCopy.zOrder(ZOrderMethod.SENDTOBACK);
layLogo.zOrder(ZOrderMethod.SENDTOBACK);
layPhoto.zOrder(ZOrderMethod.SENDTOBACK);
layBg.zOrder(ZOrderMethod.SENDTOBACK);

// Remove default empty "レイヤー 1" if present
try {
  var defLay = doc.layers.getByName("レイヤー 1");
  if (defLay.pageItems.length === 0) defLay.remove();
} catch (e) {}

// --- LAYER 02: BACKGROUND ---
var leftBg = layBg.pathItems.rectangle(0, 0, splitX, H);
leftBg.filled = true; leftBg.fillColor = colCanvas; leftBg.stroked = false;

var rightBg = layBg.pathItems.rectangle(-photoH, splitX, rightW, H - photoH);
rightBg.filled = true; rightBg.fillColor = colDeepEmerald; rightBg.stroked = false;

// --- LAYER 03: PHOTO (Full-Bleed Right Top) ---
var photoGrp = layPhoto.groupItems.add();
var placed = photoGrp.placedItems.add();
placed.file = new File(photoPath);
// Image is 1286 x 880 (aspect ~1.461). Scale height to photoH + 2pt
var pH = photoH + 2;
var pW = pH * (1286 / 880); // ~228pt
placed.width = pW;
placed.height = pH;
// Shift slightly left so both the staff member AND the car's "cvn" logo stay cleanly inside the frame
placed.left = splitX - 64;
placed.top = 1;
placed.embed(); // Embed CMYK TIFF for portable single-file delivery

var photoMask = photoGrp.pathItems.rectangle(0, splitX, rightW, photoH);
photoMask.filled = false; photoMask.stroked = false; photoMask.clipping = true;
photoGrp.clipped = true;

// Subtle 1.5pt accent bar separating photo and deep emerald panel
var divBar = layBg.pathItems.rectangle(-photoH, splitX, rightW, 2.0);
divBar.filled = true; divBar.fillColor = colAccentOrg; divBar.stroked = false;

// --- LAYER 04: OFFICIAL LOGO ---
var lb = cvnLogo.geometricBounds;
var lw = lb[2] - lb[0];
var targetLogoW = 54.0;
var scalePct = (targetLogoW / lw) * 100;
cvnLogo.resize(scalePct, scalePct, true, true, true, true, scalePct, Transformation.CENTER);
var nlb = cvnLogo.geometricBounds;
cvnLogo.translate(padL - nlb[0], -14.0 - nlb[1]);

// Vertical hairline & former name note next to logo
var logoRight = padL + targetLogoW;
addLine(layBg, logoRight + 8, -14.5, logoRight + 8, -33.5, colHairline, 0.5);
var tfOld = addText(layCopy, "旧 飯田ケーブルテレビ\r2026年5月 創立40周年で社名変更", logoRight + 14, -15.5, fSansM, 5.8, colSubInk, Justification.LEFT, 20);
tfOld.textRange.leading = 8.8;

// --- LAYER 05: MAIN COPY & LEAD (High-Tension Editorial Typography) ---
// Tagline
var tfTag = addText(layCopy, "DELIGHT COMMUNITY", padL, -50, fDinD, 6.8, colCvnGreen, Justification.LEFT, 120);

// Hero Headline (Extreme jump ratio vs body, crisp modern geometric sans)
var tfHero1 = addText(layCopy, "「テレビだけの会社」じゃ、", padL - 2.0, -67, fSansHv, 14.5, colInk, Justification.LEFT, -20);
var tfHero2 = addText(layCopy, "もう、なくなった。", padL - 1.5, -90, fSansHv, 20.5, colDeepEmerald, Justification.LEFT, -45);

// Sharp accent underline under Hero
var heroAccent = layBg.pathItems.rectangle(-120, padL, 38, 2.2);
heroAccent.filled = true; heroAccent.fillColor = colAccentOrg; heroAccent.stroked = false;

// Lead paragraph
var leadStr = "光回線10Gbps・スマホ・電気・地域番組まで。\r“1人で4役”の番組制作も、最新インフラも、\r飯田下伊那の暮らしの真ん中にいる会社です。";
var tfLead = addText(layCopy, leadStr, padL, -131, fSansR, 7.2, colInk, Justification.LEFT, 10);
tfLead.textRange.leading = 11.4;

// --- LAYER 06: 4 KEY METRICS (No card boxes, hairline-separated, baseline-aligned) ---
addLine(layBg, padL, -179, splitX - padL, -179, colHairline, 0.5);

var metrics = [
  { num: "43",  unit: "名",     label: "少数精鋭", x: padL },
  { num: "14",  unit: "市町村", label: "全エリア", x: padL + 42 },
  { num: "113", unit: "日+α",   label: "年間休日", x: padL + 93 },
  { num: "100", unit: "%",      label: "男性育休", x: padL + 148 }
];

for (var i = 0; i < metrics.length; i++) {
  var m = metrics[i];
  var tfNum = addText(layInfo, m.num, m.x, -187, fDinB, 17.5, colCvnGreen, Justification.LEFT, -20);
  var nb = getVisualBounds(tfNum);
  var tfUnit = addText(layInfo, m.unit, nb[2] + 1.2, -187, fSansB, 6.2, colDeepEmerald, Justification.LEFT, -10);
  alignBottomTo(tfUnit, nb[3]);
  addText(layInfo, m.label, m.x, -210, fSansM, 5.8, colSubInk, Justification.LEFT, 10);
}

addLine(layBg, padL, -227, splitX - padL, -227, colHairline, 0.5);

// Footer on Left Column
var tfVisit = addText(layInfo, "会社見学いつでも歓迎", padL, -240, fSansB, 7.5, colAccentOrg, Justification.LEFT, 20);
var tfAddr  = addText(layInfo, "株式会社cvn｜長野県飯田市（castvision.net）", padL, -255, fSansR, 6.0, colSubInk, Justification.LEFT, 10);

// --- LAYER 06: RIGHT PANEL (Booth & Recruitment Info on Deep Emerald) ---
var rPad = splitX + 11.0;
var rContentW = rightW - 22.0;

// Event Date Badge (sharp rectangle, minimal rx)
var badge = layInfo.pathItems.roundedRectangle(-162, rPad, rContentW, 13.5, 1.5, 1.5);
badge.filled = true; badge.fillColor = colAccentOrg; badge.stroked = false;
var tfDate = addText(layInfo, "12/27(日) 13:00-16:00", rPad, -165, fDinB, 7.5, colWhite, Justification.LEFT, 20);
centerTextInBox(tfDate, rPad + rContentW / 2, -162 - 13.5 / 2);

var tfBooth = addText(layInfo, "エス・バード\rブースで話そう！", rPad, -181, fSansHv, 10.0, colWhite, Justification.LEFT, 10);
tfBooth.textRange.leading = 13.0;

addLine(layInfo, rPad, -210, W - 11.0, -210, colWhite, 0.35, 35);

addText(layInfo, "募集職種", rPad, -216, fSansB, 5.8, colSoftMint, Justification.LEFT, 20);
addText(layInfo, "編成・営業・技術・総務", rPad, -225.5, fSansB, 7.8, colWhite, Justification.LEFT, 0);
addText(layInfo, "飯田市内勤務・転勤なし", rPad, -237, fSansR, 6.0, colSoftMint, Justification.LEFT, 10);

addLine(layInfo, rPad, -248, W - 11.0, -248, colWhite, 0.35, 35);

addText(layInfo, "TEL 0265-52-6011", rPad, -253.5, fDinB, 9.2, colWhite, Justification.LEFT, 10);
addText(layInfo, "平日 9:00-17:00｜採用担当：小林", rPad, -265.5, fSansR, 5.5, colSoftMint, Justification.LEFT, 0);

// --- LAYER 01: OUTER TRIM FRAME (Newspaper Ad Frame 0.5pt) ---
var frame = layGuide.pathItems.rectangle(0, 0, W, H);
frame.filled = false;
frame.stroked = true;
frame.strokeColor = cmyk(0, 0, 0, 85);
frame.strokeWidth = 0.5;

"DONE";

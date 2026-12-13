// build_hanazono_ad.jsx
// 第106回全国高等学校ラグビーフットボール大会 南信州新聞 広告（2026-12-19掲載用）
// 仕上がりサイズ: 186.5mm x 65.0mm (塗り足し3mm / A4横トンボ台紙 297x210mm / CMYK / TAC <= 300%)
// Design v4.0 Final: 高橋修正確定稿完全準拠（日本式二重トンボ・サテライトコース3行注記・K100単色フリーアクセスロゴ・営業時間上配置）

#target illustrator

(function () {
    var MM_TO_PT = 2.834645669291339;
    function mm(v) { return v * MM_TO_PT; }
    function ptToMm(v) { return v / MM_TO_PT; }

    function makeCMYK(c, m, y, k) {
        var col = new CMYKColor();
        col.cyan = c;
        col.magenta = m;
        col.yellow = y;
        col.black = k;
        return col;
    }

    function getRegistrationColor(doc) {
        for (var i = 0; i < doc.spots.length; i++) {
            if (doc.spots[i].colorType === ColorModel.REGISTRATION) {
                var sc = new SpotColor();
                sc.spot = doc.spots[i];
                sc.tint = 100;
                return sc;
            }
        }
        var names = ["[レジストレーション]", "[Registration]"];
        for (var n = 0; n < names.length; n++) {
            try {
                return doc.swatches.getByName(names[n]).color;
            } catch (e) {}
        }
        return makeCMYK(100, 100, 100, 100);
    }

    function resolveFont(candidates) {
        for (var i = 0; i < candidates.length; i++) {
            try {
                return app.textFonts.getByName(candidates[i]);
            } catch (e) {}
        }
        throw new Error("Required professional font not found: " + candidates.join(", "));
    }

    var FONT_HERO_JP   = resolveFont(["KozGoPr6N-Heavy", "KozGoPro-Heavy", "SourceHanSansJP-Heavy"]);
    var FONT_SUB_JP    = resolveFont(["RodinProN-DB", "DNPShueiGoKinStd-B", "KozGoPr6N-Bold"]);
    var FONT_BOLD_JP   = resolveFont(["KozGoPr6N-Bold", "KozGoPro-Bold", "SourceHanSansJP-Bold"]);
    var FONT_MED_JP    = resolveFont(["KozGoPr6N-Medium", "KozGoPro-Medium", "SourceHanSansJP-Medium"]);
    var FONT_NUM_BOLD  = resolveFont(["DIN2014-Bold", "FuturaBT-Bold", "FranklinGothic-Demi"]);
    var FONT_CH_ITALIC = resolveFont(["FuturaBT-BoldItalic", "FranklinGothic-HeavyItalic", "FuturaBT-MediumItalic"]);

    function createRect(container, leftMm, topMm, widthMm, heightMm, fillCol, strokeCol, strokePt) {
        var r = container.pathItems.rectangle(mm(-topMm), mm(leftMm), mm(widthMm), mm(heightMm));
        if (fillCol) {
            r.filled = true;
            r.fillColor = fillCol;
        } else {
            r.filled = false;
        }
        if (strokeCol && strokePt > 0) {
            r.stroked = true;
            r.strokeColor = strokeCol;
            r.strokeWidth = strokePt;
        } else {
            r.stroked = false;
        }
        return r;
    }

    function createRoundedRect(container, leftMm, topMm, widthMm, heightMm, rMm, fillCol, strokeCol, strokePt) {
        var rr = container.pathItems.roundedRectangle(mm(-topMm), mm(leftMm), mm(widthMm), mm(heightMm), mm(rMm), mm(rMm));
        if (fillCol) {
            rr.filled = true;
            rr.fillColor = fillCol;
        } else {
            rr.filled = false;
        }
        if (strokeCol && strokePt > 0) {
            rr.stroked = true;
            rr.strokeColor = strokeCol;
            rr.strokeWidth = strokePt;
        } else {
            rr.stroked = false;
        }
        return rr;
    }

    function createPolyline(container, ptsMm, strokeCol, strokePt) {
        var p = container.pathItems.add();
        p.filled = false;
        p.stroked = true;
        p.strokeColor = strokeCol;
        p.strokeWidth = strokePt;
        var arr = [];
        for (var i = 0; i < ptsMm.length; i++) {
            arr.push([mm(ptsMm[i][0]), mm(-ptsMm[i][1])]);
        }
        p.setEntirePath(arr);
        return p;
    }

    function createLine(container, x1Mm, y1Mm, x2Mm, y2Mm, strokeCol, strokePt) {
        return createPolyline(container, [[x1Mm, y1Mm], [x2Mm, y2Mm]], strokeCol, strokePt);
    }

    function measureOutlinedBounds(tf) {
        var dup = tf.duplicate();
        var out = dup.createOutline();
        var b = [out.geometricBounds[0], out.geometricBounds[1], out.geometricBounds[2], out.geometricBounds[3]];
        out.remove();
        return b;
    }

    function makeText(container, str, fontObj, sizePt, colorObj, tracking, hScale) {
        var tf = container.textFrames.add();
        tf.contents = str;
        var ca = tf.textRange.characterAttributes;
        ca.textFont = fontObj;
        ca.size = sizePt;
        ca.fillColor = colorObj;
        if (tracking !== undefined && tracking !== null) ca.tracking = tracking;
        if (hScale !== undefined && hScale !== null) ca.horizontalScale = hScale;
        return tf;
    }

    function placeOpticalTopLeft(tf, leftMm, topMm) {
        var b = measureOutlinedBounds(tf);
        tf.translate(mm(leftMm) - b[0], mm(-topMm) - b[1]);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalExactBox(tf, leftMm, topMm, widthMm, heightMm) {
        var b = measureOutlinedBounds(tf);
        var curW = b[2] - b[0];
        var curH = b[1] - b[3];
        if (curW > 0 && curH > 0) {
            tf.resize((mm(widthMm) / curW) * 100.0, (mm(heightMm) / curH) * 100.0, true, false, false, false, 100.0, Transformation.TOPLEFT);
        }
        var b2 = measureOutlinedBounds(tf);
        tf.translate(mm(leftMm) - b2[0], mm(-topMm) - b2[1]);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalLeftCenterY(tf, leftMm, centerYMm) {
        var b = measureOutlinedBounds(tf);
        var curCy = (b[1] + b[3]) / 2.0;
        tf.translate(mm(leftMm) - b[0], mm(-centerYMm) - curCy);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalRightCenterY(tf, rightMm, centerYMm) {
        var b = measureOutlinedBounds(tf);
        var curCy = (b[1] + b[3]) / 2.0;
        tf.translate(mm(rightMm) - b[2], mm(-centerYMm) - curCy);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalLeftBottom(tf, leftMm, bottomMm) {
        var b = measureOutlinedBounds(tf);
        tf.translate(mm(leftMm) - b[0], mm(-bottomMm) - b[3]);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalRightBottom(tf, rightMm, bottomMm) {
        var b = measureOutlinedBounds(tf);
        tf.translate(mm(rightMm) - b[2], mm(-bottomMm) - b[3]);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalCenterBottom(tf, centerXMm, bottomMm) {
        var b = measureOutlinedBounds(tf);
        var curCx = (b[0] + b[2]) / 2.0;
        tf.translate(mm(centerXMm) - curCx, mm(-bottomMm) - b[3]);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalCenterInBox(tf, leftMm, topMm, widthMm, heightMm) {
        var b = measureOutlinedBounds(tf);
        var cx = mm(leftMm + widthMm / 2.0);
        var cy = mm(-(topMm + heightMm / 2.0));
        var curCx = (b[0] + b[2]) / 2.0;
        var curCy = (b[1] + b[3]) / 2.0;
        tf.translate(cx - curCx, cy - curCy);
        return measureOutlinedBounds(tf);
    }

    function fitTextSpanWidthExact(tf, leftMm, topMm, targetWMm) {
        var nChars = tf.contents.length;
        if (nChars > 1) {
            for (var iter = 0; iter < 3; iter++) {
                var b = measureOutlinedBounds(tf);
                var curW = ptToMm(b[2] - b[0]);
                var diffMm = targetWMm - curW;
                if (Math.abs(diffMm) < 0.08) break;
                var sizePt = tf.textRange.characterAttributes.size;
                var addTrack = Math.round((mm(diffMm) / (nChars - 1)) / (sizePt / 1000.0));
                if (addTrack === 0) break;
                var curTrack = tf.textRange.characterAttributes.tracking || 0;
                var nextTrack = Math.max(-80, Math.min(240, curTrack + addTrack));
                tf.textRange.characterAttributes.tracking = nextTrack;
            }
        }
        var b2 = measureOutlinedBounds(tf);
        var w2 = ptToMm(b2[2] - b2[0]);
        if (Math.abs(targetWMm - w2) > 0.15 && w2 > 0) {
            var curScale = tf.textRange.characterAttributes.horizontalScale || 100;
            var newScale = curScale * (targetWMm / w2);
            if (newScale >= 80 && newScale <= 115) {
                tf.textRange.characterAttributes.horizontalScale = newScale;
            }
        }
        return placeOpticalTopLeft(tf, leftMm, topMm);
    }

    function fitGroupExactBox(groupItem, leftMm, topMm, widthMm, heightMm) {
        var b = groupItem.geometricBounds;
        var w = b[2] - b[0];
        var h = b[1] - b[3];
        if (w <= 0 || h <= 0) return;
        var scaleX = (mm(widthMm) / w) * 100.0;
        var scaleY = (mm(heightMm) / h) * 100.0;
        groupItem.resize(scaleX, scaleY, true, true, true, true, (scaleX + scaleY) / 2.0, Transformation.TOPLEFT);
        var b2 = groupItem.geometricBounds;
        groupItem.translate(mm(leftMm) - b2[0], mm(-topMm) - b2[1]);
    }

    function recolorItemSolid(item, targetCol) {
        if (item.typename === "GroupItem") {
            for (var i = 0; i < item.pageItems.length; i++) recolorItemSolid(item.pageItems[i], targetCol);
        } else if (item.typename === "CompoundPathItem") {
            for (var j = 0; j < item.pathItems.length; j++) recolorItemSolid(item.pathItems[j], targetCol);
        } else if (item.typename === "PathItem") {
            if (item.filled) item.fillColor = targetCol;
            if (item.stroked) item.strokeColor = targetCol;
        }
    }

    var BASE_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-19_minamishinshu_hanazono_ad";
    var ASSETS_DIR = BASE_DIR + "/assets";

    var TRIM_W = 186.5;
    var TRIM_H = 65.0;
    var BLEED  = 3.0;

    for (var dIdx = app.documents.length - 1; dIdx >= 0; dIdx--) {
        if (app.documents[dIdx].name.indexOf("2026-12-19_minamishinshu_hanazono_ad") >= 0) {
            app.documents[dIdx].close(SaveOptions.DONOTSAVECHANGES);
        }
    }

    // 1. A4横 (297 x 210mm) CMYKドキュメント作成（原点 0,0..186.5,65.0 を中央配置）
    var preset = new DocumentPreset();
    preset.title = "2026-12-19_minamishinshu_hanazono_ad";
    preset.width = mm(297.0);
    preset.height = mm(210.0);
    preset.colorMode = DocumentColorSpace.CMYK;
    preset.units = RulerUnits.Millimeters;

    var doc = app.documents.addDocument(DocumentColorSpace.CMYK, preset);
    doc.artboards[0].artboardRect = [mm(-55.25), mm(72.5), mm(241.75), mm(-137.5)];

    var COL_WHITE      = makeCMYK(0, 0, 0, 0);
    var COL_NAVY_BLACK = makeCMYK(86, 78, 45, 78); // TAC 287%
    var COL_K100       = makeCMYK(0, 0, 0, 100);   // 単色スミ100%
    var COL_J_RED      = makeCMYK(0, 100, 95, 0);  // TAC 195%
    var COL_J_NAVY     = makeCMYK(100, 92, 25, 20);// TAC 237%
    var COL_REG        = getRegistrationColor(doc);

    // レイヤー構成（高橋修正確定稿準拠：base 65-186.5 台紙 + アートワークレイヤー）
    var lyrBase = doc.layers[0];
    lyrBase.name = "base 65-186.5";
    var lyrArt  = doc.layers.add();
    lyrArt.name = "04_Typography";

    // =========================================================
    // base 65-186.5 (仕上がりガイド矩形 + 日本式二重トンボ [レジストレーション] 0.3pt)
    // =========================================================
    createRect(lyrBase, 0, 0, TRIM_W, TRIM_H, null, null, 0);
    var trimGrp = lyrBase.groupItems.add();
    // 4隅コーナートンボ
    var gBR = trimGrp.groupItems.add();
    createPolyline(gBR, [[186.5, 77], [186.5, 68], [198.5, 68]], COL_REG, 0.3);
    createPolyline(gBR, [[198.5, 65], [189.5, 65], [189.5, 77]], COL_REG, 0.3);
    var gTR = trimGrp.groupItems.add();
    createPolyline(gTR, [[186.5, -12], [186.5, -3], [198.5, -3]], COL_REG, 0.3);
    createPolyline(gTR, [[198.5, 0], [189.5, 0], [189.5, -12]], COL_REG, 0.3);
    var gTL = trimGrp.groupItems.add();
    createPolyline(gTL, [[0, -12], [0, -3], [-12, -3]], COL_REG, 0.3);
    createPolyline(gTL, [[-12, 0], [-3, 0], [-3, -12]], COL_REG, 0.3);
    var gBL = trimGrp.groupItems.add();
    createPolyline(gBL, [[0, 77], [0, 68], [-12, 68]], COL_REG, 0.3);
    createPolyline(gBL, [[-12, 65], [-3, 65], [-3, 77]], COL_REG, 0.3);
    // 上下左右センタートンボ
    var gCL = trimGrp.groupItems.add();
    createLine(gCL, -6.35, 19.8, -6.35, 45.2, COL_REG, 0.3);
    createLine(gCL, -12.7, 32.5, -4.2333, 32.5, COL_REG, 0.3);
    var gCR = trimGrp.groupItems.add();
    createLine(gCR, 192.85, 45.2, 192.85, 19.8, COL_REG, 0.3);
    createLine(gCR, 199.2, 32.5, 190.7333, 32.5, COL_REG, 0.3);
    var gCT = trimGrp.groupItems.add();
    createLine(gCT, 93.25, -12.7, 93.25, -4.2333, COL_REG, 0.3);
    createLine(gCT, 80.55, -6.35, 105.95, -6.35, COL_REG, 0.3);
    var gCB = trimGrp.groupItems.add();
    createLine(gCB, 93.25, 77.7, 93.25, 69.2333, COL_REG, 0.3);
    createLine(gCB, 105.95, 71.35, 80.55, 71.35, COL_REG, 0.3);

    // =========================================================
    // アートワーク構築（3mm塗り足し濃紺黒帯 + 区切り線 + 写真 + ロゴ + 組版）
    // =========================================================
    var HEADER_H = 25.0;
    var RX_LEFT  = 85.6;
    var RX_RIGHT = 183.2;
    var RX_SPAN  = RX_RIGHT - RX_LEFT; // 97.6mm

    // 上段濃紺黒帯（上・左・右に 3.0mm 塗り足し: L=-3, T=-3, W=192.5, H=28）
    createRect(lyrArt, -BLEED, -BLEED, TRIM_W + BLEED * 2, HEADER_H + BLEED, COL_NAVY_BLACK, null, 0);

    // 区切り罫線2本（K100 単色スミ）
    createLine(lyrArt, RX_LEFT, 43.7, RX_RIGHT, 43.7, COL_K100, 0.3);
    createLine(lyrArt, 2.8, 50.85, 183.3, 50.85, COL_K100, 0.45);

    // 写真（350dpi CMYK UCR補正済 TIFF を埋め込み・実測座標へ精密配置）
    var photoFile = new File(ASSETS_DIR + "/photo_cmyk_350dpi.tif");
    if (!photoFile.exists) {
        throw new Error("Photo file not found: " + photoFile.fsName);
    }
    var placedPhoto = lyrArt.placedItems.add();
    placedPhoto.file = photoFile;
    placedPhoto.embed();

    var raster = lyrArt.pageItems[0];
    var rb = raster.geometricBounds;
    var rScaleX = (mm(82.3617) / (rb[2] - rb[0])) * 100.0;
    var rScaleY = (mm(54.6779) / (rb[1] - rb[3])) * 100.0;
    raster.resize(rScaleX, rScaleY, true, true, true, true, (rScaleX + rScaleY) / 2.0, Transformation.TOPLEFT);
    var rb2 = raster.geometricBounds;
    raster.translate(mm(1.8799) - rb2[0], mm(3.4336) - rb2[1]);

    var clipGroup = lyrArt.groupItems.add();
    raster.move(clipGroup, ElementPlacement.PLACEATEND);
    var clipRect = clipGroup.pathItems.rectangle(mm(-2.6913), mm(3.0794), mm(79.9628), mm(46.0475));
    clipRect.filled = false;
    clipRect.stroked = false;
    clipRect.move(clipGroup, ElementPlacement.PLACEATBEGINNING);
    clipGroup.clipped = true;

    // CVN 緑ロゴ2種
    var cvnFile = new File(ASSETS_DIR + "/cvn_logo_ver8.ai");
    var cvnDoc = app.open(cvnFile);
    var cvnRoot = cvnDoc.layers[0].pageItems[0];
    var cvnSubGroup = cvnRoot.pageItems[0].duplicate(lyrArt, ElementPlacement.PLACEATBEGINNING);
    fitGroupExactBox(cvnSubGroup, 38.2, 55.855, 26.2, 6.49);
    var cvnMainGroup = cvnRoot.pageItems[5].duplicate(lyrArt, ElementPlacement.PLACEATBEGINNING);
    fitGroupExactBox(cvnMainGroup, 2.8, 55.606, 32.0, 6.988);
    cvnDoc.close(SaveOptions.DONOTSAVECHANGES);

    // J SPORTS ロゴ（白地純正CMYK）
    var jsFile = new File(ASSETS_DIR + "/jsports.ai");
    var jsDoc = app.open(jsFile);
    var jsGroup = jsDoc.layers[0].pageItems[0].duplicate(lyrArt, ElementPlacement.PLACEATBEGINNING);
    jsDoc.close(SaveOptions.DONOTSAVECHANGES);

    function convertJsColors(item) {
        if (item.typename === "GroupItem") {
            for (var k = 0; k < item.pageItems.length; k++) convertJsColors(item.pageItems[k]);
        } else if (item.typename === "CompoundPathItem") {
            for (var k = 0; k < item.pathItems.length; k++) convertJsColors(item.pathItems[k]);
        } else if (item.typename === "PathItem") {
            if (item.filled && item.fillColor.typename === "RGBColor") {
                var fc = item.fillColor;
                if (fc.red > 235 && fc.green > 235 && fc.blue > 235) item.fillColor = COL_WHITE;
                else if (fc.red > 150 && fc.green < 55 && fc.blue < 55) item.fillColor = COL_J_RED;
                else if (fc.blue > 50 && fc.red < 55) item.fillColor = COL_J_NAVY;
                else item.fillColor = COL_WHITE;
            }
            if (item.stroked && item.strokeColor.typename === "RGBColor") {
                item.strokeColor = COL_WHITE;
            }
        }
    }
    convertJsColors(jsGroup);
    fitGroupExactBox(jsGroup, 85.15, 34.525, 23.335, 8.35);

    // フリーアクセスロゴ（freeAccess_logo.ai をマーク部と番号部 0800-800-2794 に分離し K100 単色スミで個別精密配置）
    var faFile = new File(ASSETS_DIR + "/freeAccess_logo.ai");
    var faDoc = app.open(faFile);
    var faMarkGroup = lyrArt.groupItems.add();
    var faNumGroup  = lyrArt.groupItems.add();
    var faItems = faDoc.layers[0].pageItems;
    for (var fIdx = 0; fIdx < faItems.length; fIdx++) {
        var dupFa = faItems[fIdx].duplicate(lyrArt, ElementPlacement.PLACEATBEGINNING);
        if (fIdx === 13) {
            dupFa.move(faMarkGroup, ElementPlacement.PLACEATEND);
        } else {
            dupFa.move(faNumGroup, ElementPlacement.PLACEATEND);
        }
    }
    faDoc.close(SaveOptions.DONOTSAVECHANGES);
    recolorItemSolid(faMarkGroup, COL_K100);
    recolorItemSolid(faNumGroup, COL_K100);
    fitGroupExactBox(faMarkGroup, 69.392, 53.547, 16.969, 8.814);
    fitGroupExactBox(faNumGroup, 88.626, 55.557, 74.775, 6.804);

    doc.activate();

    // 写真右下クレジット
    var creditStr = "写真提供：飯田高校ラグビー班";
    var tfCreditShadow = makeText(lyrArt, creditStr, FONT_BOLD_JP, 5.4, COL_K100, 15, 100);
    tfCreditShadow.opacity = 78;
    placeOpticalRightBottom(tfCreditShadow, 80.72, 47.27);

    var tfCredit = makeText(lyrArt, creditStr, FONT_BOLD_JP, 5.4, COL_WHITE, 15, 100);
    placeOpticalRightBottom(tfCredit, 80.50, 47.05);

    // Zone 1: 大会名 + 対戦カード (飯田 × 松山聖陵)
    var tfTourney = makeText(lyrArt, "第106回 全国高等学校ラグビーフットボール大会", FONT_SUB_JP, 10.2, COL_WHITE, 20, 100);
    for (var cIdx = 1; cIdx <= 3; cIdx++) {
        tfTourney.characters[cIdx].characterAttributes.textFont = FONT_NUM_BOLD;
        tfTourney.characters[cIdx].characterAttributes.size = 11.4;
    }
    tfTourney.characters[0].characterAttributes.tracking = -80;
    tfTourney.characters[3].characterAttributes.tracking = -80;
    fitTextSpanWidthExact(tfTourney, RX_LEFT, 2.3, RX_SPAN);

    var HERO_CY = 15.5;
    var tfHome = makeText(lyrArt, "飯田", FONT_HERO_JP, 44.8, COL_WHITE, -15, 96);
    placeOpticalLeftCenterY(tfHome, RX_LEFT - 0.1, HERO_CY);

    var tfAway = makeText(lyrArt, "松山聖陵", FONT_HERO_JP, 44.8, COL_WHITE, -38, 89);
    placeOpticalRightCenterY(tfAway, RX_RIGHT + 0.1, HERO_CY);

    createLine(lyrArt, 127.6471, 9.7345, 115.9182, 21.4634, COL_WHITE, 1.05);
    createLine(lyrArt, 115.9182, 9.7345, 127.6471, 21.4634, COL_WHITE, 1.05);

    // Zone 2 左ブロック上段: 12月28日 [月] AM 10:55
    var DATE_BASE_Y = 33.25;
    var tfMNum = makeText(lyrArt, "12", FONT_NUM_BOLD, 27.8, COL_NAVY_BLACK, -25, 100);
    placeOpticalLeftBottom(tfMNum, 85.6, DATE_BASE_Y);

    var tfMKan = makeText(lyrArt, "月", FONT_HERO_JP, 15.8, COL_NAVY_BLACK, 0, 100);
    placeOpticalLeftBottom(tfMKan, 95.132, 33.1);

    var tfDNum = makeText(lyrArt, "28", FONT_NUM_BOLD, 27.8, COL_NAVY_BLACK, -20, 100);
    placeOpticalLeftBottom(tfDNum, 101.073, DATE_BASE_Y);

    var tfDKan = makeText(lyrArt, "日", FONT_HERO_JP, 15.8, COL_NAVY_BLACK, 0, 100);
    placeOpticalLeftBottom(tfDKan, 111.585, 33.1);

    // 曜日ボックス [月] (6.7 x 6.7mm)
    createRoundedRect(lyrArt, 117.337, 26.537, 6.7, 6.7, 0.85, COL_WHITE, COL_NAVY_BLACK, 1.25);
    var tfDow = makeText(lyrArt, "月", FONT_HERO_JP, 15.4, COL_NAVY_BLACK, 0, 100);
    placeOpticalCenterInBox(tfDow, 117.337, 26.537, 6.7, 6.7);

    // AM 縦積み
    var tfAmM = makeText(lyrArt, "M", FONT_NUM_BOLD, 13.0, COL_NAVY_BLACK, 0, 104);
    placeOpticalExactBox(tfAmM, 125.663, 30.132, 3.177, 3.242);
    var tfAmA = makeText(lyrArt, "A", FONT_NUM_BOLD, 13.0, COL_NAVY_BLACK, 0, 104);
    placeOpticalExactBox(tfAmA, 125.773, 26.371, 3.001, 3.241);

    // 10:55
    var tfTimeH = makeText(lyrArt, "10", FONT_NUM_BOLD, 28.2, COL_NAVY_BLACK, -25, 100);
    placeOpticalExactBox(tfTimeH, 130.568, 26.347, 8.203, 7.039);

    var tfColon = makeText(lyrArt, ":", FONT_NUM_BOLD, 23.0, COL_NAVY_BLACK, 0, 100);
    placeOpticalExactBox(tfColon, 140.238, 27.84, 1.102, 4.053);

    var tfTimeM = makeText(lyrArt, "55", FONT_NUM_BOLD, 28.2, COL_NAVY_BLACK, -20, 100);
    placeOpticalExactBox(tfTimeM, 142.638, 26.437, 9.544, 6.949);

    // Zone 2 左ブロック下段: [J SPORTS] 4 にて 生中継
    var tfCh4 = makeText(lyrArt, "4", FONT_CH_ITALIC, 26.8, COL_NAVY_BLACK, 0, 100);
    placeOpticalExactBox(tfCh4, 107.775, 34.912, 6.064, 7.376);

    var tfNite = makeText(lyrArt, "にて", FONT_HERO_JP, 15.6, COL_NAVY_BLACK, -10, 100);
    placeOpticalExactBox(tfNite, 116.379, 36.499, 9.894, 4.803);

    var tfNama = makeText(lyrArt, "生中継", FONT_HERO_JP, 23.0, COL_J_RED, 10, 100);
    placeOpticalExactBox(tfNama, 127.684, 34.793, 24.25, 7.714);

    // Zone 2 右ブロック上段: [1回戦 / キックオフ] (シャープ矩形 K100)
    createRect(lyrArt, 155.062, 26.437, 10.264, 6.937, COL_K100, null, 0);
    var tfR1Top = makeText(lyrArt, "1回戦", FONT_HERO_JP, 9.5, COL_WHITE, 10, 100);
    tfR1Top.characters[0].characterAttributes.textFont = FONT_NUM_BOLD;
    placeOpticalExactBox(tfR1Top, 155.928, 27.302, 8.443, 3.252);

    var tfR1Bot = makeText(lyrArt, "キックオフ", FONT_BOLD_JP, 5.2, COL_WHITE, -10, 95);
    placeOpticalExactBox(tfR1Bot, 155.928, 31.176, 8.443, 1.631);

    // Zone 2 右ブロック下段: サテライトコース注記3行 (K100 / Medium ウェイト)
    var tfSat1 = makeText(lyrArt, "サテライトコースご契約者様も", FONT_MED_JP, 5.3, COL_K100, 0, 100);
    placeOpticalExactBox(tfSat1, 154.932, 35.282, 26.302, 1.818);

    var tfSat2 = makeText(lyrArt, "J-SPORTS4 のお申込みが必要です", FONT_MED_JP, 5.3, COL_K100, 0, 100);
    placeOpticalExactBox(tfSat2, 154.872, 37.852, 29.241, 1.825);

    var tfSat3 = makeText(lyrArt, "詳しくはお問い合わせください", FONT_MED_JP, 5.3, COL_K100, 0, 100);
    placeOpticalExactBox(tfSat3, 154.877, 40.444, 26.454, 1.804);

    // メタデータ2行 (K100)
    var metaLine1 = "■会場：東大阪市花園ラグビー場 第2グラウンド   ■2回戦予定：勝利時 12/30(水) 13:15〜 第2グラウンド vs 長崎北陽台(長崎県代表)";
    var tfMeta1 = makeText(lyrArt, metaLine1, FONT_MED_JP, 5.25, COL_K100, -5, 97);
    var boldR1 = [[0, 4], [26, 7]];
    for (var br = 0; br < boldR1.length; br++) {
        for (var bc = boldR1[br][0]; bc < boldR1[br][0] + boldR1[br][1] && bc < tfMeta1.characters.length; bc++) {
            tfMeta1.characters[bc].characterAttributes.textFont = FONT_BOLD_JP;
        }
    }
    var idx2R = metaLine1.indexOf("■2回戦");
    if (idx2R >= 0) tfMeta1.characters[idx2R + 1].characterAttributes.tracking = -90;
    placeOpticalExactBox(tfMeta1, 85.6, 44.513, 97.606, 1.874);

    var metaLine2 = "■録画再放送：J SPORTS 1 ｜ 2027年1月21日(木) 14:30〜16:00『花園全試合一挙放送！ 1回戦 #14』";
    var tfMeta2 = makeText(lyrArt, metaLine2, FONT_MED_JP, 5.25, COL_K100, -5, 97);
    for (var mc = 0; mc < 7 && mc < tfMeta2.characters.length; mc++) {
        tfMeta2.characters[mc].characterAttributes.textFont = FONT_BOLD_JP;
    }
    placeOpticalExactBox(tfMeta2, 85.6, 46.756, 82.787, 1.882);

    // Zone 3: 営業時間（フリーアクセス番号の真上左揃え K100）
    var tfHours1 = makeText(lyrArt, "AM9:00〜PM5:00", FONT_NUM_BOLD, 6.2, COL_K100, 8, 98);
    tfHours1.characters[6].characterAttributes.textFont = FONT_BOLD_JP;
    placeOpticalExactBox(tfHours1, 88.723, 52.397, 19.664, 1.898);

    var tfHours2 = makeText(lyrArt, "〈年中無休〉", FONT_BOLD_JP, 5.4, COL_K100, 10, 100);
    placeOpticalExactBox(tfHours2, 109.701, 52.445, 9.35, 1.826);

    return "BUILD_V4_0_FINAL_OK";
})();

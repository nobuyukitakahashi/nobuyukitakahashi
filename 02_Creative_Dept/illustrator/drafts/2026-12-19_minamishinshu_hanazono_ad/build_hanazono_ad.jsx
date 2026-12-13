// build_hanazono_ad.jsx
// 第106回全国高等学校ラグビーフットボール大会 南信州新聞 広告（2026-12-19掲載用）
// サイズ: 186.5mm x 65.0mm (CMYK / TAC <= 300%)
// Design DNA v3.1: 前年実物見本 (DOC261211) のL字オーバーラップ骨格・2大主役フルスパン特大組版・商用DTPプロ書体混植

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

    // 商用DTPプロ書体を優先順位リストから解決（フリー書体ハードコード排除）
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
    var FONT_NUM_DEMI  = resolveFont(["DIN2014-Demi", "FuturaBT-Medium", "KozGoPr6N-Bold"]);
    var FONT_CH_ITALIC = resolveFont(["FuturaBT-BoldItalic", "FranklinGothic-HeavyItalic", "FuturaBT-MediumItalic"]);

    function createRect(layer, leftMm, topMm, widthMm, heightMm, fillCol, strokeCol, strokePt) {
        var r = layer.pathItems.rectangle(mm(-topMm), mm(leftMm), mm(widthMm), mm(heightMm));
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

    function createRoundedRect(layer, leftMm, topMm, widthMm, heightMm, rMm, fillCol, strokeCol, strokePt) {
        var rr = layer.pathItems.roundedRectangle(mm(-topMm), mm(leftMm), mm(widthMm), mm(heightMm), mm(rMm), mm(rMm));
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

    function createLine(layer, x1Mm, y1Mm, x2Mm, y2Mm, strokeCol, strokePt) {
        var p = layer.pathItems.add();
        p.filled = false;
        p.stroked = true;
        p.strokeColor = strokeCol;
        p.strokeWidth = strokePt;
        p.setEntirePath([[mm(x1Mm), mm(-y1Mm)], [mm(x2Mm), mm(-y2Mm)]]);
        return p;
    }

    // 仮アウトライン実測による精密バウンディング取得 [leftPt, topPt, rightPt, bottomPt]
    function measureOutlinedBounds(tf) {
        var dup = tf.duplicate();
        var out = dup.createOutline();
        var b = [out.geometricBounds[0], out.geometricBounds[1], out.geometricBounds[2], out.geometricBounds[3]];
        out.remove();
        return b;
    }

    function makeText(layer, str, fontObj, sizePt, colorObj, tracking, hScale) {
        var tf = layer.textFrames.add();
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

    function placeOpticalRightCenterY(tf, rightMm, centerYMm) {
        var b = measureOutlinedBounds(tf);
        var curCy = (b[1] + b[3]) / 2.0;
        tf.translate(mm(rightMm) - b[2], mm(-centerYMm) - curCy);
        return measureOutlinedBounds(tf);
    }

    function placeOpticalLeftCenterY(tf, leftMm, centerYMm) {
        var b = measureOutlinedBounds(tf);
        var curCy = (b[1] + b[3]) / 2.0;
        tf.translate(mm(leftMm) - b[0], mm(-centerYMm) - curCy);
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

    // 指定横幅 targetWMm に光学左右端が100%一致するようトラッキング反復収束で配置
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
            if (newScale >= 82 && newScale <= 112) {
                tf.textRange.characterAttributes.horizontalScale = newScale;
            }
        }
        return placeOpticalTopLeft(tf, leftMm, topMm);
    }

    function fitGroupToBox(groupItem, leftMm, topMm, maxWMm, maxHMm, centerH, centerV) {
        var b = groupItem.geometricBounds;
        var w = b[2] - b[0];
        var h = b[1] - b[3];
        if (w <= 0 || h <= 0) return;
        var scaleW = (mm(maxWMm) / w) * 100.0;
        var scaleH = (mm(maxHMm) / h) * 100.0;
        var scale = Math.min(scaleW, scaleH);
        groupItem.resize(scale, scale, true, true, true, true, scale, Transformation.TOPLEFT);

        var b2 = groupItem.geometricBounds;
        var w2 = b2[2] - b2[0];
        var h2 = b2[1] - b2[3];
        var targetX = mm(leftMm) + (centerH ? (mm(maxWMm) - w2) / 2.0 : 0);
        var targetY = mm(-topMm) - (centerV ? (mm(maxHMm) - h2) / 2.0 : 0);
        groupItem.translate(targetX - b2[0], targetY - b2[1]);
    }

    var BASE_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/illustrator/drafts/2026-12-19_minamishinshu_hanazono_ad";
    var ASSETS_DIR = BASE_DIR + "/assets";

    var W_MM = 186.5;
    var H_MM = 65.0;

    // 既存の同名ドキュメントをクリーンアップ
    for (var dIdx = app.documents.length - 1; dIdx >= 0; dIdx--) {
        if (app.documents[dIdx].name.indexOf("2026-12-19_minamishinshu_hanazono_ad") >= 0) {
            app.documents[dIdx].close(SaveOptions.DONOTSAVECHANGES);
        }
    }

    // 1. 新規CMYKドキュメント作成
    var preset = new DocumentPreset();
    preset.title = "2026-12-19_minamishinshu_hanazono_ad";
    preset.width = mm(W_MM);
    preset.height = mm(H_MM);
    preset.colorMode = DocumentColorSpace.CMYK;
    preset.units = RulerUnits.Millimeters;

    var doc = app.documents.addDocument(DocumentColorSpace.CMYK, preset);
    doc.artboards[0].artboardRect = [0, 0, mm(W_MM), mm(-H_MM)];

    // カラー定義 (すべて TAC <= 300% の純粋CMYK / 新聞見当ズレ防止のため小文字はK単色)
    var COL_WHITE      = makeCMYK(0, 0, 0, 0);
    var COL_NAVY_BLACK = makeCMYK(86, 78, 45, 78); // TAC 287%: 前年見本準拠の重厚な濃紺黒
    var COL_K100       = makeCMYK(0, 0, 0, 100);   // 単色スミ100%（極小文字・細罫線の滲み/版ズレゼロ）
    var COL_K85        = makeCMYK(0, 0, 0, 85);    // 補足メタデータ用スミ85%
    var COL_HAIRLINE   = makeCMYK(0, 0, 0, 32);    // 0.3pt 区切り極細罫線
    var COL_OUTER_RULE = makeCMYK(0, 0, 0, 85);    // 新聞広告外枠罫線
    var COL_J_RED      = makeCMYK(0, 100, 95, 0);  // TAC 195%: J SPORTS & 「生中継」鮮烈赤
    var COL_J_NAVY     = makeCMYK(100, 92, 25, 20);// TAC 237%: J SPORTS 純正ネイビー

    // レイヤー構成
    var lyrBg    = doc.layers[0]; lyrBg.name = "01_Background";
    var lyrPhoto = doc.layers.add(); lyrPhoto.name = "02_Photo";
    var lyrLogos = doc.layers.add(); lyrLogos.name = "03_Logos";
    var lyrText  = doc.layers.add(); lyrText.name = "04_Typography";
    var lyrFrame = doc.layers.add(); lyrFrame.name = "05_OuterFrame";

    // レイアウト骨格定数（前年実物見本 DNA 計測準拠）
    var HEADER_H = 25.0;       // 上部濃紺黒帯の高さ (mm)
    var PHOTO_L  = 2.8;        // 写真左マージン (mm)
    var PHOTO_T  = 2.5;        // 写真上マージン (mm)
    var PHOTO_W  = 79.2;       // 写真幅 (mm) -> X = 2.8 .. 82.0mm (画面幅の42.5%)
    var PHOTO_H  = 45.8;       // 写真高 (mm) -> Y = 2.5 .. 48.3mm (黒帯と白場を跨ぐオーバーラップ配置)

    var RX_LEFT  = 85.6;       // 右カラム左端 (mm)
    var RX_RIGHT = 183.2;      // 右カラム右端 (mm)
    var RX_SPAN  = RX_RIGHT - RX_LEFT; // 97.6mm

    // =========================================================
    // 01_Background (黒帯×純白キャンバスのハイコントラスト2トーン)
    // =========================================================
    createRect(lyrBg, 0, 0, W_MM, H_MM, COL_WHITE, null, 0);
    createRect(lyrBg, 0, 0, W_MM, HEADER_H, COL_NAVY_BLACK, null, 0);

    // =========================================================
    // 02_Photo (350dpi CMYK TIFF を埋め込み＋スクラム主役フレーミング)
    // =========================================================
    var photoFile = new File(ASSETS_DIR + "/photo_cmyk_350dpi.tif");
    if (!photoFile.exists) {
        throw new Error("Photo file not found: " + photoFile.fsName);
    }
    var placedPhoto = lyrPhoto.placedItems.add();
    placedPhoto.file = photoFile;
    placedPhoto.embed();

    if (lyrPhoto.pageItems.length === 0) {
        throw new Error("pageItems is empty after embed");
    }
    var raster = lyrPhoto.pageItems[0];
    var rb = raster.geometricBounds;
    var rw = rb[2] - rb[0];
    var rh = rb[1] - rb[3];
    var rScale = Math.max((mm(PHOTO_W) / rw) * 100.0, (mm(PHOTO_H) / rh) * 100.0) * 1.03;
    raster.resize(rScale, rScale, true, true, true, true, rScale, Transformation.CENTER);

    var rb2 = raster.geometricBounds;
    var targetCX = mm(PHOTO_L + PHOTO_W / 2.0);
    var targetCY = mm(-(PHOTO_T + PHOTO_H / 2.0)) + mm(1.8);
    var curCX = (rb2[0] + rb2[2]) / 2.0;
    var curCY = (rb2[1] + rb2[3]) / 2.0;
    raster.translate(targetCX - curCX, targetCY - curCY);

    var clipGroup = lyrPhoto.groupItems.add();
    raster.move(clipGroup, ElementPlacement.PLACEATEND);
    var clipRect = clipGroup.pathItems.rectangle(mm(-PHOTO_T), mm(PHOTO_L), mm(PHOTO_W), mm(PHOTO_H));
    clipRect.filled = false;
    clipRect.stroked = false;
    clipRect.move(clipGroup, ElementPlacement.PLACEATBEGINNING);
    clipGroup.clipped = true;

    // =========================================================
    // 03_Logos (J SPORTS 白地純正配色・大型化 + CVN 緑ロゴ2種)
    // =========================================================
    var jsFile = new File(ASSETS_DIR + "/jsports.ai");
    var jsDoc = null;
    for (var i = 0; i < app.documents.length; i++) {
        if (app.documents[i].name.indexOf("jsports") >= 0) {
            jsDoc = app.documents[i];
            break;
        }
    }
    var openedJsHere = false;
    if (!jsDoc) {
        jsDoc = app.open(jsFile);
        openedJsHere = true;
    }

    var jsSrcGroup = jsDoc.layers[0].pageItems[0];
    var jsGroup = jsSrcGroup.duplicate(lyrLogos, ElementPlacement.PLACEATEND);

    function convertJsColors(item) {
        if (item.typename === "GroupItem") {
            for (var k = 0; k < item.pageItems.length; k++) convertJsColors(item.pageItems[k]);
        } else if (item.typename === "CompoundPathItem") {
            for (var k = 0; k < item.pathItems.length; k++) convertJsColors(item.pathItems[k]);
        } else if (item.typename === "PathItem") {
            if (item.filled) {
                var fc = item.fillColor;
                if (fc.typename === "RGBColor") {
                    if (fc.red > 235 && fc.green > 235 && fc.blue > 235) {
                        item.fillColor = COL_WHITE;
                    } else if (fc.red > 150 && fc.green < 55 && fc.blue < 55) {
                        item.fillColor = COL_J_RED;
                    } else if (fc.blue > 50 && fc.red < 55) {
                        item.fillColor = COL_J_NAVY;
                    } else {
                        item.fillColor = COL_WHITE;
                    }
                }
            }
            if (item.stroked) {
                var sc = item.strokeColor;
                if (sc.typename === "RGBColor") {
                    item.strokeColor = COL_WHITE;
                }
            }
        }
    }
    convertJsColors(jsGroup);

    // J SPORTS ロゴを上下に美しい呼吸余白を保ちつつ堂々としたサイズ (高8.35mm) で白地生中継ブロック左端に配置
    var LIVE_CY = 38.7;
    fitGroupToBox(jsGroup, RX_LEFT - 0.45, LIVE_CY - 4.175, 36.0, 8.35, false, true);

    if (openedJsHere) {
        jsDoc.close(SaveOptions.DONOTSAVECHANGES);
    }

    // CVN ロゴ2種（左側に端正なペアで引き締め配置し、中央の特大フリーアクセスロゴ領域を最大化）
    var cvnFile = new File(ASSETS_DIR + "/cvn_logo_ver8.ai");
    var cvnDoc = null;
    for (var i = 0; i < app.documents.length; i++) {
        if (app.documents[i].name.indexOf("cvn_logo_ver8") >= 0) {
            cvnDoc = app.documents[i];
            break;
        }
    }
    var openedCvnHere = false;
    if (!cvnDoc) {
        cvnDoc = app.open(cvnFile);
        openedCvnHere = true;
    }

    var FOOTER_AXIS_Y = 59.1; // 下段フッター全要素の光学視覚センター軸 (mm)
    var cvnRoot = cvnDoc.layers[0].pageItems[0];
    var cvnMainGroup = cvnRoot.pageItems[5].duplicate(lyrLogos, ElementPlacement.PLACEATEND);
    fitGroupToBox(cvnMainGroup, PHOTO_L, FOOTER_AXIS_Y - 3.5, 32.0, 7.0, false, true);

    var cvnMainRightMm = ptToMm(cvnMainGroup.geometricBounds[2]);
    var cvnSubGroup = cvnRoot.pageItems[0].duplicate(lyrLogos, ElementPlacement.PLACEATEND);
    fitGroupToBox(cvnSubGroup, cvnMainRightMm + 3.4, FOOTER_AXIS_Y - 3.25, 26.2, 6.5, false, true);
    var cvnSubRightMm = ptToMm(cvnSubGroup.geometricBounds[2]);

    if (openedCvnHere) {
        cvnDoc.close(SaveOptions.DONOTSAVECHANGES);
    }

    // 公式フリーアクセスロゴ (freeAccess_logo.ai: 全14パーツを1グループに統合して取り込み)
    var faFile = new File(ASSETS_DIR + "/freeAccess_logo.ai");
    if (!faFile.exists) {
        throw new Error("FreeAccess logo file not found: " + faFile.fsName);
    }
    var faDoc = null;
    for (var i = 0; i < app.documents.length; i++) {
        if (app.documents[i].name.indexOf("freeAccess_logo") >= 0) {
            faDoc = app.documents[i];
            break;
        }
    }
    var openedFaHere = false;
    if (!faDoc) {
        faDoc = app.open(faFile);
        openedFaHere = true;
    }

    var faGroup = lyrLogos.groupItems.add();
    var faItems = faDoc.layers[0].pageItems;
    for (var fIdx = 0; fIdx < faItems.length; fIdx++) {
        var dupFa = faItems[fIdx].duplicate(lyrLogos, ElementPlacement.PLACEATEND);
        dupFa.move(faGroup, ElementPlacement.PLACEATEND);
    }

    if (openedFaHere) {
        faDoc.close(SaveOptions.DONOTSAVECHANGES);
    }

    doc.activate();

    // =========================================================
    // 04_Typography (商用DTPプロ書体 × フルスパン光学実測組版)
    // =========================================================

    // --- [Photo Credit: 写真内右下クレジット（K100単色シャドウ＋高視認純白ゴシック）] ---
    var creditStr = "写真提供：飯田高校ラグビー班";
    var creditRightMm = PHOTO_L + PHOTO_W - 1.5;
    var creditBottomMm = PHOTO_T + PHOTO_H - 1.25;

    var tfCreditShadow = makeText(lyrText, creditStr, FONT_BOLD_JP, 5.4, COL_K100, 15, 100);
    tfCreditShadow.opacity = 78;
    placeOpticalRightBottom(tfCreditShadow, creditRightMm + 0.22, creditBottomMm + 0.22);

    var tfCredit = makeText(lyrText, creditStr, FONT_BOLD_JP, 5.4, COL_WHITE, 15, 100);
    placeOpticalRightBottom(tfCredit, creditRightMm, creditBottomMm);

    // --- [Zone 1: 濃紺黒ヘッダー帯 (Y = 0 .. 25.0mm)] ---
    // 1-A. 大会名 -> 対戦カードの左右端 (RX_LEFT..RX_RIGHT = 97.6mm) と100%完全整列
    var tfTourney = makeText(lyrText, "第106回 全国高等学校ラグビーフットボール大会", FONT_SUB_JP, 10.2, COL_WHITE, 20, 100);
    for (var cIdx = 1; cIdx <= 3; cIdx++) {
        tfTourney.characters[cIdx].characterAttributes.textFont = FONT_NUM_BOLD;
        tfTourney.characters[cIdx].characterAttributes.size = 11.4;
    }
    // 和欧境界の余分なアキを引き締め
    tfTourney.characters[0].characterAttributes.tracking = -80;
    tfTourney.characters[3].characterAttributes.tracking = -80;
    fitTextSpanWidthExact(tfTourney, RX_LEFT, 2.3, RX_SPAN);

    // 1-B. 対戦カード Hero (飯田 × 松山聖陵) -> 特大 44.8pt + 極細シャープクロス
    var HERO_CY = 15.5;
    var tfHome = makeText(lyrText, "飯田", FONT_HERO_JP, 44.8, COL_WHITE, -15, 96);
    var bHome = placeOpticalLeftCenterY(tfHome, RX_LEFT - 0.1, HERO_CY);

    var tfAway = makeText(lyrText, "松山聖陵", FONT_HERO_JP, 44.8, COL_WHITE, -38, 89);
    var bAway = placeOpticalRightCenterY(tfAway, RX_RIGHT + 0.1, HERO_CY);

    var gapLeftMm  = ptToMm(bHome[2]);
    var gapRightMm = ptToMm(bAway[0]);
    var crossCxMm  = (gapLeftMm + gapRightMm) / 2.0;
    var crossHalf  = 3.95;
    createLine(lyrText, crossCxMm - crossHalf, HERO_CY - crossHalf, crossCxMm + crossHalf, HERO_CY + crossHalf, COL_WHITE, 1.05);
    createLine(lyrText, crossCxMm + crossHalf, HERO_CY - crossHalf, crossCxMm - crossHalf, HERO_CY + crossHalf, COL_WHITE, 1.05);

    // --- [Zone 2: 右側・純白キャンバス (Y = 25.0 .. 50.0mm)] ---
    // 2-A. 1回戦キックオフ日時行 -> 前年同等の特大 27.8pt 数字で RX_LEFT..RX_RIGHT 全幅に緊張感あるリズムを展開
    var DATE_BASE_Y = 33.25; // 光学下端ベースライン (mm)

    // 先に右端の 2段組み濃紺黒角丸バッジ [1回戦 / キックオフ] を確定 (装飾レイヤー 1/2)
    var kickW = 19.2;
    var kickH = 7.2;
    var kickL = RX_RIGHT - kickW;
    var kickT = DATE_BASE_Y - kickH + 0.15;
    createRoundedRect(lyrText, kickL, kickT, kickW, kickH, 1.5, COL_NAVY_BLACK, null, 0);

    var tfR1Top = makeText(lyrText, "1回戦", FONT_HERO_JP, 9.7, COL_WHITE, 18, 100);
    tfR1Top.characters[0].characterAttributes.textFont = FONT_NUM_BOLD;
    tfR1Top.characters[0].characterAttributes.size = 10.6;
    placeOpticalCenterInBox(tfR1Top, kickL, kickT + 0.45, kickW, 3.75);

    var tfR1Bot = makeText(lyrText, "キックオフ", FONT_BOLD_JP, 5.9, COL_WHITE, -5, 96);
    placeOpticalCenterInBox(tfR1Bot, kickL, kickT + 4.15, kickW, 2.55);

    // 左端から日付・曜日・AM縦積み・時刻を大きなジャンプ率で連鎖配置
    var curX = RX_LEFT;
    var tfMNum = makeText(lyrText, "12", FONT_NUM_BOLD, 27.8, COL_NAVY_BLACK, -25, 100);
    var bMNum = placeOpticalLeftBottom(tfMNum, curX, DATE_BASE_Y);
    curX = ptToMm(bMNum[2]) + 0.95;

    var tfMKan = makeText(lyrText, "月", FONT_HERO_JP, 15.8, COL_NAVY_BLACK, 0, 100);
    var bMKan = placeOpticalLeftBottom(tfMKan, curX, DATE_BASE_Y - 0.15);
    curX = ptToMm(bMKan[2]) + 1.25;

    var tfDNum = makeText(lyrText, "28", FONT_NUM_BOLD, 27.8, COL_NAVY_BLACK, -20, 100);
    var bDNum = placeOpticalLeftBottom(tfDNum, curX, DATE_BASE_Y);
    curX = ptToMm(bDNum[2]) + 0.95;

    var tfDKan = makeText(lyrText, "日", FONT_HERO_JP, 15.8, COL_NAVY_BLACK, 0, 100);
    var bDKan = placeOpticalLeftBottom(tfDKan, curX, DATE_BASE_Y - 0.15);
    curX = ptToMm(bDKan[2]) + 1.65;

    // 曜日白抜き太黒枠ボックス [月] (装飾レイヤー 2/2)
    var dowSize = 6.0;
    var dowTop  = DATE_BASE_Y - dowSize - 0.2;
    createRoundedRect(lyrText, curX, dowTop, dowSize, dowSize, 0.8, COL_WHITE, COL_NAVY_BLACK, 1.25);
    var tfDow = makeText(lyrText, "月", FONT_HERO_JP, 12.2, COL_NAVY_BLACK, 0, 100);
    placeOpticalCenterInBox(tfDow, curX, dowTop, dowSize, dowSize);
    curX += dowSize + 3.4;

    // AM 縦2段積み (同一中心X amCenterMm に A と M を精密上下積み)
    var tfAmM = makeText(lyrText, "M", FONT_NUM_BOLD, 9.8, COL_NAVY_BLACK, 0, 104);
    var bAmM = placeOpticalLeftBottom(tfAmM, curX, DATE_BASE_Y);
    var amCenterMm = ptToMm((bAmM[0] + bAmM[2]) / 2.0);

    var tfAmA = makeText(lyrText, "A", FONT_NUM_BOLD, 9.8, COL_NAVY_BLACK, 0, 104);
    var numTopMm = ptToMm(-bMNum[1]); // 数字 "12" の上端Y (mm)
    placeOpticalCenterBottom(tfAmA, amCenterMm, numTopMm + ptToMm(bAmM[1] - bAmM[3]));
    curX = ptToMm(bAmM[2]) + 1.6;

    // キックオフ時刻 10:55 (特大 28.2pt DIN Bold)
    var tfTimeH = makeText(lyrText, "10", FONT_NUM_BOLD, 28.2, COL_NAVY_BLACK, -25, 100);
    var bTimeH = placeOpticalLeftBottom(tfTimeH, curX, DATE_BASE_Y);
    curX = ptToMm(bTimeH[2]) + 1.05;

    var tfColon = makeText(lyrText, ":", FONT_NUM_BOLD, 23.0, COL_NAVY_BLACK, 0, 100);
    var numMidY = ptToMm(-(bTimeH[1] + bTimeH[3]) / 2.0);
    var bColon = placeOpticalLeftCenterY(tfColon, curX, numMidY);
    curX = ptToMm(bColon[2]) + 1.05;

    var tfTimeM = makeText(lyrText, "55", FONT_NUM_BOLD, 28.2, COL_NAVY_BLACK, -20, 100);
    placeOpticalLeftBottom(tfTimeM, curX, DATE_BASE_Y);

    // 2-B. メイン生中継行：[J SPORTS] 4 にて 生中継（間延びゼロの凝縮感で上の日時塊と垂直ライン整列）
    var jsRightMm = ptToMm(jsGroup.geometricBounds[2]);
    var tfCh4  = makeText(lyrText, "4", FONT_CH_ITALIC, 26.8, COL_NAVY_BLACK, 0, 100);
    var bCh4   = placeOpticalLeftCenterY(tfCh4, jsRightMm + 2.8, LIVE_CY - 0.1);

    var tfNite = makeText(lyrText, "にて", FONT_HERO_JP, 15.6, COL_NAVY_BLACK, -10, 100);
    var bNite  = placeOpticalLeftCenterY(tfNite, ptToMm(bCh4[2]) + 2.5, LIVE_CY + 0.2);

    var tfNama = makeText(lyrText, "生中継", FONT_HERO_JP, 23.0, COL_J_RED, 10, 100);
    placeOpticalLeftCenterY(tfNama, ptToMm(bNite[2]) + 1.5, LIVE_CY - 0.05);

    // 2-C. 最下段・補足メタデータ2行（極細ヘアライン下に会場・2回戦予定・録画再放送を端正に集約）
    createLine(lyrBg, RX_LEFT, 43.7, RX_RIGHT, 43.7, COL_HAIRLINE, 0.3);

    function placeFittedMetaLine(textStr, boldRanges, cyMm) {
        var tf = makeText(lyrText, textStr, FONT_MED_JP, 5.25, COL_K100, -5, 97);
        for (var r = 0; r < boldRanges.length; r++) {
            var st = boldRanges[r][0];
            var len = boldRanges[r][1];
            for (var c = st; c < st + len && c < tf.characters.length; c++) {
                tf.characters[c].characterAttributes.textFont = FONT_BOLD_JP;
            }
        }
        var b = measureOutlinedBounds(tf);
        var curW = ptToMm(b[2] - b[0]);
        if (curW > RX_SPAN && curW > 0) {
            tf.textRange.characterAttributes.horizontalScale = Math.max(82, 97 * (RX_SPAN / curW));
        }
        return placeOpticalLeftCenterY(tf, RX_LEFT, cyMm);
    }

    // 1行目: 会場 + 2回戦予定（"2"の前後の和欧アキも引き締め）
    var metaLine1 = "■会場：東大阪市花園ラグビー場 第2グラウンド   ■2回戦予定：勝利時 12/30(水) 13:15〜 第2グラウンド vs 長崎北陽台(長崎県代表)";
    var tfMeta1 = makeText(lyrText, metaLine1, FONT_MED_JP, 5.25, COL_K100, -5, 97);
    var boldR1 = [[0, 4], [26, 7]];
    for (var br = 0; br < boldR1.length; br++) {
        for (var bc = boldR1[br][0]; bc < boldR1[br][0] + boldR1[br][1] && bc < tfMeta1.characters.length; bc++) {
            tfMeta1.characters[bc].characterAttributes.textFont = FONT_BOLD_JP;
        }
    }
    var idx2R = metaLine1.indexOf("■2回戦");
    if (idx2R >= 0) {
        tfMeta1.characters[idx2R + 1].characterAttributes.tracking = -90;
    }
    var bM1 = measureOutlinedBounds(tfMeta1);
    var wM1 = ptToMm(bM1[2] - bM1[0]);
    if (wM1 > RX_SPAN && wM1 > 0) {
        tfMeta1.textRange.characterAttributes.horizontalScale = Math.max(82, 97 * (RX_SPAN / wM1));
    }
    placeOpticalLeftCenterY(tfMeta1, RX_LEFT, 45.45);

    // 2行目: 録画再放送
    var metaLine2 = "■録画再放送：J SPORTS 1 ｜ 2027年1月21日(木) 14:30〜16:00『花園全試合一挙放送！ 1回戦 #14』";
    placeFittedMetaLine(metaLine2, [[0, 7]], 48.05);

    // --- [Zone 3: 下段 CVN ＆ 特大フリーアクセス フッターエリア (Y = 50.8 .. 65.0mm / 空きスペース完全ゼロ)] ---
    var INQ_CY = 50.85;
    var dotR = 1.05;
    var dot = lyrText.pathItems.ellipse(mm(-(INQ_CY - dotR)), mm(PHOTO_L), mm(dotR * 2), mm(dotR * 2));
    dot.filled = true;
    dot.fillColor = COL_NAVY_BLACK;
    dot.stroked = false;

    var tfInq = makeText(lyrText, "J SPORTS視聴に関するお問い合わせは", FONT_SUB_JP, 6.5, COL_K100, 5, 100);
    var bInq = placeOpticalLeftCenterY(tfInq, PHOTO_L + 2.6, INQ_CY);
    var ruleStartX = ptToMm(bInq[2]) + 1.8;
    createLine(lyrBg, ruleStartX, INQ_CY, RX_RIGHT, INQ_CY, COL_K100, 0.45);

    // 右端（フリーアクセスロゴの右横）：お問い合わせ時間を電話番号数字の上下高にピタッと凝縮2段組みで整列
    var tfHours1 = makeText(lyrText, "AM9:00〜PM5:00", FONT_NUM_BOLD, 7.6, COL_K100, 8, 98);
    tfHours1.characters[6].characterAttributes.textFont = FONT_BOLD_JP;
    tfHours1.characters[6].characterAttributes.size = 7.0;
    var bHours1 = placeOpticalRightCenterY(tfHours1, RX_RIGHT, FOOTER_AXIS_Y - 1.55);
    var hoursLeftMm = ptToMm(bHours1[0]);
    var hoursCxMm   = (hoursLeftMm + RX_RIGHT) / 2.0;

    var tfHours2 = makeText(lyrText, "〈年中無休〉", FONT_BOLD_JP, 7.0, COL_K100, 10, 100);
    var bH2 = measureOutlinedBounds(tfHours2);
    var curH2Cx = (bH2[0] + bH2[2]) / 2.0;
    var curH2Cy = (bH2[1] + bH2[3]) / 2.0;
    tfHours2.translate(mm(hoursCxMm) - curH2Cx, mm(-(FOOTER_AXIS_Y + 1.55)) - curH2Cy);

    // 下段センター：公式フリーアクセスロゴ (freeAccess_logo.ai) を空きスペースなしの特大サイズで配置
    var faLeftMm  = cvnSubRightMm + 3.9;
    var faRightMm = hoursLeftMm - 3.2;
    var faMaxWMm  = faRightMm - faLeftMm;

    var faOrigB = faGroup.geometricBounds;
    var faOrigW = faOrigB[2] - faOrigB[0];
    var faOrigH = faOrigB[1] - faOrigB[3];
    var faScale = (mm(faMaxWMm) / faOrigW) * 100.0;
    faGroup.resize(faScale, faScale, true, true, true, true, faScale, Transformation.TOPLEFT);

    // 電波突起を除いた数字 "0800-800-2794" 本体中心（上端から全高の63.0%）を FOOTER_AXIS_Y に一致させる
    var faNewB = faGroup.geometricBounds;
    var faNewH = faNewB[1] - faNewB[3];
    var faTargetLeftPt = mm(faLeftMm);
    var faTargetTopPt  = mm(-FOOTER_AXIS_Y) + (faNewH * 0.630);
    faGroup.translate(faTargetLeftPt - faNewB[0], faTargetTopPt - faNewB[1]);

    // =========================================================
    // 05_OuterFrame (新聞紙面引き締め用の極細外枠)
    // =========================================================
    createRect(lyrFrame, 0.1, 0.1, W_MM - 0.2, H_MM - 0.2, null, COL_OUTER_RULE, 0.45);

    return "BUILD_V3_1_OK";
})();

// ============================================================================
// J SPORTS x cvn ご契約者様限定 プレミアムグッズ プレゼント告知 15秒CM (High-Contrast 3D Slam v3.1)
//   - Spec: 1920x1080 Full HD / 30fps CFR / 15.000s Body (450f) + 21.000s Master (630f, Pre/Post 3s Color Bars)
//   - v3.1 Art Direction (Breaking "Safe/Uniform" Habit — Dramatic Typographic Contrast + 3D Off-Screen Slam):
//       1) STRICTLY ZERO slanted boxes / parallelogram frames / card borders!
//       2) CUT 1: Pure White (#FFFFFF) + translucent stadium light ("背景透過イメージ"),
//                 dramatic scale contrast: "ご契約者様"[52] + "限定"[94 Red] / Official Logos /
//                 "グッズ"[114 Navy] + "プレゼント！"[164 Crimson] diving from Camera-Front 3D!
//       3) CUT 2: High-jump headline "人気グッズ"[126 White] + "が"[60] + "当たる！"[138 Crimson]
//                 + ALL 5 prize cutouts scaled up boldly and flying from 5 off-screen 3D vectors into ONE cut!
//       4) CUT 3: EXTREME NUMBER-VS-KANJI CONTRAST (Jump Ratio > 3.0x!):
//                 "12"[194 Red] "月"[62 Navy] "28"[194 Red] "日"[62 Navy] "▶"
//                 "2027"[66 Navy] "年"[44] "1"[198 Red] "月"[62 Navy] "31"[198 Red] "日"[62 Navy]
//                 + "詳しくは"[50] "応募サイト"[102 Navy] "を"[52] "チェック！"[104 Red]
//                 Each token measured dynamically via sourceRectAtTime() for pixel-exact baseline alignment,
//                 flying in from distinct OFF-SCREEN 3D vectors and snapping with camera impact shake!
//       5) CUT 4: Pure White end card — Left [J SPORTS x cvn] + mixed-scale period, Right frameless 390px QR.
//       6) All audio ends cleanly at 14.00s (1s before end); 14.00s..15.00s complete static hold & silence.
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// ============================================================================

app.beginUndoGroup("Build J SPORTS x cvn Present 15s CM v3.1 Dramatic 3D Typo");

var BASE_DIR  = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261224_cvn_jsports_present_cm_15s";
var FINAL_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261224_cvn_jsports_present_cm_15s";
var W = 1920;
var H = 1080;
var FPS = 30.0;
var FD_EXACT = 1.0 / 30.0;

if (app.project) {
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
}
var proj = app.newProject();

var fAssets   = proj.items.addFolder("01_Assets");
var fPrecomps = proj.items.addFolder("02_PreComps");
var fCuts     = proj.items.addFolder("03_Cuts");

// Broadcast Palette (0..1 RGB)
var COL_WHITE       = [1.000, 1.000, 1.000]; // #FFFFFF Pure White
var COL_ICE_DIV     = [0.835, 0.865, 0.920]; // #D5DDEB Subtle Divider
var COL_INDIGO_DEEP = [0.043, 0.078, 0.220]; // #0B1438 Deep Broadcast Navy
var COL_INDIGO_MID  = [0.102, 0.180, 0.478]; // #1A2E7A Royal Indigo
var COL_RED         = [0.902, 0.000, 0.090]; // #E60017 J SPORTS Crimson
var COL_RED_BRIGHT  = [1.000, 0.180, 0.240]; // #FF2E3D Vivid Broadcast Red (on dark bg)
var COL_SLATE_MUTED = [0.340, 0.390, 0.480]; // #57637A Subtle Caption Ink
var COL_CVN_GREEN   = [0.000, 0.650, 0.395]; // #00A665 CVN Emerald
var COL_CVN_GREEN_B = [0.000, 0.860, 0.525]; // #00DB86 Luminous Emerald

var FONT_JP_BLACK = "NotoSansJP-Black";
var FONT_JP_BOLD  = "NotoSansJP-Bold";
var FONT_JP_MED   = "NotoSansJP-Medium";
var FONT_EN_ITAL  = "Arial-BoldItalicMT";
var FONT_EN_BOLD  = "Arial-BoldMT";

var SKEW_TAN = 0.268; // tan(15 deg) for signature full-screen wipes & flash streaks ONLY
var effectLog = [];

// ============================================================================
// UTILITY HELPERS
// ============================================================================
function importAsset(relPath) {
    var f = new File(BASE_DIR + "/" + relPath);
    if (!f.exists) {
        throw new Error("Missing asset: " + f.fsName);
    }
    var item = proj.importFile(new ImportOptions(f));
    item.parentFolder = fAssets;
    return item;
}

function setEase(prop, keyIdx, inInf, outInf) {
    var vt = prop.propertyValueType;
    var dims = 1;
    if (vt === PropertyValueType.TwoD) { dims = 2; }
    else if (vt === PropertyValueType.ThreeD) { dims = 3; }
    var eIn = new KeyframeEase(0, inInf);
    var eOut = new KeyframeEase(0, outInf);
    var inArr = [], outArr = [];
    for (var d = 0; d < dims; d++) { inArr.push(eIn); outArr.push(eOut); }
    try { prop.setTemporalEaseAtKey(keyIdx, inArr, outArr); }
    catch (e) {
        try { prop.setTemporalEaseAtKey(keyIdx, [eIn], [eOut]); } catch (e2) {}
    }
}

function animProp(prop, times, vals, inInf, outInf) {
    var iIn = (typeof inInf === "number") ? inInf : 92;
    var iOut = (typeof outInf === "number") ? outInf : 10;
    for (var i = 0; i < times.length; i++) {
        prop.setValueAtTime(times[i], vals[i]);
    }
    for (var k = 1; k <= prop.numKeys; k++) {
        setEase(prop, k, iIn, iOut);
    }
}

// High-speed 3D Off-Screen Slam-In: flies aggressively from off-screen 3D & SNAPS sharply into target!
function anim3DSlam(layer, tStart, tLand, posFrom, posTo, rotFromXYZ, rotToXYZ, scaleFromPct, scaleToPct) {
    var pProp = layer.property("Position");
    var tPre = Math.max(tStart + 0.04, tLand - 0.035);
    var midPos = [
        posTo[0] + (posTo[0] - posFrom[0]) * 0.012,
        posTo[1] + (posTo[1] - posFrom[1]) * 0.012,
        posTo[2] + (posTo[2] - posFrom[2]) * 0.012
    ];
    animProp(pProp, [tStart, tPre, tLand + 0.04], [posFrom, midPos, posTo], 93, 10);

    if (rotFromXYZ) {
        var rTo = rotToXYZ || [0, 0, 0];
        if (rotFromXYZ[0] !== rTo[0]) { animProp(layer.property("X Rotation"), [tStart, tLand], [rotFromXYZ[0], rTo[0]], 93, 10); }
        if (rotFromXYZ[1] !== rTo[1]) { animProp(layer.property("Y Rotation"), [tStart, tLand], [rotFromXYZ[1], rTo[1]], 93, 10); }
        if (rotFromXYZ[2] !== rTo[2]) { animProp(layer.property("Z Rotation"), [tStart, tLand], [rotFromXYZ[2], rTo[2]], 93, 10); }
    }
    if (typeof scaleFromPct === "number" && typeof scaleToPct === "number") {
        animProp(layer.property("Scale"), [tStart, tLand], [
            [scaleFromPct, scaleFromPct, 100],
            [scaleToPct, scaleToPct, 100]
        ], 93, 10);
    }
    if (tStart > 0.01) {
        var op = layer.property("Opacity");
        op.setValueAtTime(Math.max(0, tStart - 0.01), 0);
        op.setValueAtTime(tStart + 0.05, 100);
    }
}

function attachToParent(layer, parentLayer, localPos) {
    if (parentLayer) { layer.parent = parentLayer; }
    if (layer.threeDLayer) {
        try { layer.property("Orientation").setValue([0, 0, 0]); } catch (e) {}
        try { layer.property("X Rotation").setValue(0); } catch (e) {}
        try { layer.property("Y Rotation").setValue(0); } catch (e) {}
        try { layer.property("Z Rotation").setValue(0); } catch (e) {}
        try { layer.property("Scale").setValue([100, 100, 100]); } catch (e) {}
    } else {
        try { layer.property("Rotation").setValue(0); } catch (e) {}
        try { layer.property("Scale").setValue([100, 100, 100]); } catch (e) {}
    }
    if (localPos) { layer.property("Position").setValue(localPos); }
}

function tryAddEffect(layer, matchName, label) {
    try {
        var fx = layer.property("ADBE Effect Parade").addProperty(matchName);
        if (fx) { return fx; }
    } catch (e) {
        effectLog.push("FX_SKIP:" + (label || matchName) + ":" + e.toString());
    }
    return null;
}

function addSoftShadow(layer, opacity, dist, softness, dirDeg, col) {
    var fx = tryAddEffect(layer, "ADBE Drop Shadow", "DropShadow");
    if (!fx) { return null; }
    try {
        if (col) { fx.property(1).setValue(col); }
        fx.property(2).setValue(opacity !== undefined ? opacity : 80);
        fx.property(3).setValue(dirDeg !== undefined ? dirDeg : 145);
        fx.property(4).setValue(dist !== undefined ? dist : 14);
        fx.property(5).setValue(softness !== undefined ? softness : 26);
    } catch (e) {}
    return fx;
}

function addLightSweep(layer, tStart, tEnd, widthPx, intensity, angleDeg) {
    var fx = tryAddEffect(layer, "CC Light Sweep", "LightSweep");
    if (!fx) { return null; }
    try {
        var cProp = fx.property(1);
        cProp.setValueAtTime(tStart, [-650, H * 0.5]);
        cProp.setValueAtTime(tEnd, [2650, H * 0.5]);
        setEase(cProp, 1, 25, 45);
        setEase(cProp, 2, 55, 25);
        fx.property(2).setValue(angleDeg || -22);
        fx.property(4).setValue(widthPx || 125);
        var pk = intensity || 52;
        var intP = fx.property(5);
        var edgeP = fx.property(6);
        intP.setValueAtTime(Math.max(0, tStart - 0.04), 0);
        intP.setValueAtTime(tStart + 0.08, pk);
        intP.setValueAtTime(Math.max(tStart + 0.12, tEnd - 0.10), pk);
        intP.setValueAtTime(tEnd + 0.04, 0);
        edgeP.setValueAtTime(Math.max(0, tStart - 0.04), 0);
        edgeP.setValueAtTime(tStart + 0.08, 20);
        edgeP.setValueAtTime(Math.max(tStart + 0.12, tEnd - 0.10), 20);
        edgeP.setValueAtTime(tEnd + 0.04, 0);
        fx.property(7).setValue(4);
    } catch (e) {
        effectLog.push("LS_PARAM:" + e.toString());
    }
    return fx;
}

function addPolyMask(layer, maskName, verts, featherPx) {
    var m = layer.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
    m.name = maskName;
    var sh = new Shape();
    sh.vertices = verts;
    sh.closed = true;
    m.property("ADBE Mask Shape").setValue(sh);
    if (featherPx && featherPx > 0) {
        try { m.property("ADBE Mask Feather").setValue([featherPx, featherPx]); } catch (e) {}
    }
    return m;
}

function addSlantPoly(comp, name, w, h, skewPx, fillCol, strokeCol, strokeW, is3D, parentLayer, localPos) {
    var sl = comp.layers.addShape();
    sl.name = name;
    var vGrp = sl.property("ADBE Root Vectors Group")
                 .addProperty("ADBE Vector Group")
                 .property("ADBE Vectors Group");
    var pathProp = vGrp.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");
    var hw = w * 0.5;
    var hh = h * 0.5;
    var sk = (typeof skewPx === "number") ? skewPx : (h * SKEW_TAN * 0.5);
    var sh = new Shape();
    sh.vertices = [[-hw + sk, -hh], [hw + sk, -hh], [hw - sk, hh], [-hw - sk, hh]];
    sh.closed = true;
    pathProp.setValue(sh);

    if (fillCol) {
        var fill = vGrp.addProperty("ADBE Vector Graphic - Fill");
        fill.property("ADBE Vector Fill Color").setValue(fillCol);
    }
    if (strokeCol && strokeW > 0) {
        var stroke = vGrp.addProperty("ADBE Vector Graphic - Stroke");
        stroke.property("ADBE Vector Stroke Color").setValue(strokeCol);
        stroke.property("ADBE Vector Stroke Width").setValue(strokeW);
    }
    if (is3D) { sl.threeDLayer = true; }
    if (parentLayer || localPos) { attachToParent(sl, parentLayer, localPos); }
    sl.motionBlur = true;
    return sl;
}

function addHairline(comp, name, w, h, fillCol, is3D, parentLayer, localPos) {
    var sl = comp.layers.addShape();
    sl.name = name;
    var vGrp = sl.property("ADBE Root Vectors Group")
                 .addProperty("ADBE Vector Group")
                 .property("ADBE Vectors Group");
    var rect = vGrp.addProperty("ADBE Vector Shape - Rect");
    rect.property("ADBE Vector Rect Size").setValue([w, h]);
    rect.property("ADBE Vector Rect Roundness").setValue(Math.min(w, h) * 0.5);
    var fill = vGrp.addProperty("ADBE Vector Graphic - Fill");
    fill.property("ADBE Vector Fill Color").setValue(fillCol);
    if (is3D) { sl.threeDLayer = true; }
    if (parentLayer || localPos) { attachToParent(sl, parentLayer, localPos); }
    sl.motionBlur = true;
    return sl;
}

function addKineticText(comp, name, str, fontPS, sizePx, fillCol, opts) {
    opts = opts || {};
    var tl = comp.layers.addText(str);
    tl.name = name;
    var tdProp = tl.property("ADBE Text Properties").property("ADBE Text Document");
    var td = tdProp.value;
    td.font = fontPS;
    td.fontSize = sizePx;
    if (fillCol) {
        td.applyFill = true;
        td.fillColor = fillCol;
    } else {
        td.applyFill = false;
    }
    td.justification = opts.align || ParagraphJustification.CENTER_JUSTIFY;
    td.tracking = (typeof opts.tracking === "number") ? opts.tracking : 0;
    if (opts.italic) {
        try { td.fauxItalic = true; } catch (e) {}
    }
    if (opts.strokeCol && opts.strokeW > 0) {
        td.applyStroke = true;
        td.strokeColor = opts.strokeCol;
        td.strokeWidth = opts.strokeW;
        td.strokeOverFill = (opts.strokeOverFill === true);
    } else {
        td.applyStroke = false;
    }
    tdProp.setValue(td);

    var r = tl.sourceRectAtTime(0, false);
    var ax = r.left + r.width * 0.5;
    if (opts.anchorMode === "left")  { ax = r.left; }
    if (opts.anchorMode === "right") { ax = r.left + r.width; }
    var ay = r.top + r.height * 0.5;
    if (opts.anchorY === "bottom") { ay = r.top + r.height; }

    if (opts.is3D) {
        tl.threeDLayer = true;
        tl.property("Anchor Point").setValue([ax, ay, 0]);
    } else {
        tl.property("Anchor Point").setValue([ax, ay]);
    }
    attachToParent(tl, opts.parent || null, opts.pos || null);
    tl.motionBlur = true;
    return tl;
}

// ============================================================================
// DYNAMIC BASELINE-ALIGNED MIXED-SCALE TYPOGRAPHY ENGINE
// Places tokens with wildly contrasting font sizes/weights/colors on a crisp shared baseline
// with ZERO overlap, and animates each token from distinct OFF-SCREEN 3D vectors!
// ============================================================================
function addMixedTypoRow(comp, prefix, tokens, anchorX, baseY, baseZ, alignMode, parentLayer) {
    // 1. Create layers and measure exact rendered bounding boxes
    var items = [];
    var totalW = 0;
    for (var i = 0; i < tokens.length; i++) {
        var tk = tokens[i];
        var tl = comp.layers.addText(tk.text);
        tl.name = prefix + "_Tk" + i;
        var tdProp = tl.property("ADBE Text Properties").property("ADBE Text Document");
        var td = tdProp.value;
        td.font = tk.font || FONT_JP_BLACK;
        td.fontSize = tk.size;
        td.applyFill = true;
        td.fillColor = tk.col;
        td.justification = ParagraphJustification.LEFT_JUSTIFY;
        td.tracking = (typeof tk.tracking === "number") ? tk.tracking : 0;
        if (tk.italic) {
            try { td.fauxItalic = true; } catch (e) {}
        }
        if (tk.strokeCol && tk.strokeW > 0) {
            td.applyStroke = true;
            td.strokeColor = tk.strokeCol;
            td.strokeWidth = tk.strokeW;
            td.strokeOverFill = false;
        } else {
            td.applyStroke = false;
        }
        tdProp.setValue(td);

        var r = tl.sourceRectAtTime(0, false);
        tl.threeDLayer = true;
        // Center anchor horizontally, BOTTOM anchor vertically for rock-solid baseline alignment!
        var ax = r.left + r.width * 0.5;
        var ay = r.top + r.height;
        tl.property("Anchor Point").setValue([ax, ay, 0]);
        if (parentLayer) { tl.parent = parentLayer; }
        tl.motionBlur = true;

        var gapL = (typeof tk.gapL === "number") ? tk.gapL : (i === 0 ? 0 : 10);
        totalW += gapL + r.width;
        items.push({ layer: tl, w: r.width, h: r.height, gapL: gapL, tk: tk });
    }

    // 2. Compute exact X positions based on alignMode ("center" or "left")
    var cursorX = (alignMode === "center") ? (anchorX - totalW * 0.5) : anchorX;
    for (var j = 0; j < items.length; j++) {
        var it = items[j];
        cursorX += it.gapL;
        var cx = cursorX + it.w * 0.5;
        var cy = baseY + (it.tk.dy || 0);
        var cz = baseZ + (it.tk.dz || 0);
        it.targetPos = [cx, cy, cz];
        it.layer.property("Position").setValue(it.targetPos);

        if (it.tk.shadow) {
            addSoftShadow(it.layer, it.tk.shadow[0], it.tk.shadow[1], it.tk.shadow[2], 145, it.tk.shadow[3]);
        }
        if (it.tk.sweep) {
            addLightSweep(it.layer, it.tk.sweep[0], it.tk.sweep[1], 150, 54, -20);
        }
        if (it.tk.slam) {
            var sl = it.tk.slam;
            var fromP = [cx + sl.dx, cy + sl.dy, cz + sl.dz];
            anim3DSlam(it.layer, sl.t0, sl.t1, fromP, it.targetPos, sl.rot, [0, 0, 0], sl.sc0 || 140, 100);
        }
        cursorX += it.w;
    }
    return { items: items, totalW: totalW };
}

function add3DCameraRig(comp, name) {
    var shakeRig = comp.layers.addNull();
    shakeRig.name = name + "_CamShake";
    shakeRig.threeDLayer = true;
    shakeRig.property("Anchor Point").setValue([0, 0, 0]);
    shakeRig.property("Position").setValue([W * 0.5, H * 0.5, 0]);

    var rig = comp.layers.addNull();
    rig.name = name + "_CamOrbit";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    rig.parent = shakeRig;
    rig.property("Position").setValue([0, 0, 0]);

    var cam = comp.layers.addCamera(name + "_Cam", [W * 0.5, H * 0.5]);
    cam.property("Position").setValue([W * 0.5, H * 0.5, -2050]);
    cam.property("Point of Interest").setValue([W * 0.5, H * 0.5, 0]);
    try { cam.property("Camera Options").property("Zoom").setValue(2050); } catch (e) {}
    cam.parent = rig;
    cam.property("Point of Interest").setValue([0, 0, 0]);
    cam.property("Position").setValue([0, 0, -2050]);
    return { shakeRig: shakeRig, rig: rig, cam: cam };
}

function addImpactShake(shakeRig, tHit, ampPx) {
    var a = ampPx || 26;
    var p = shakeRig.property("Position");
    var cx = W * 0.5, cy = H * 0.5;
    var pts = [
        [tHit - 0.02, [cx, cy, 0]],
        [tHit + 0.01, [cx + a, cy - a * 0.72, -38]],
        [tHit + 0.05, [cx - a * 0.78, cy + a * 0.58, 20]],
        [tHit + 0.09, [cx + a * 0.42, cy - a * 0.30, -10]],
        [tHit + 0.14, [cx - a * 0.18, cy + a * 0.12, 4]],
        [tHit + 0.19, [cx, cy, 0]]
    ];
    for (var i = 0; i < pts.length; i++) {
        p.setValueAtTime(pts[i][0], pts[i][1]);
    }
}

function addSpeedStreaks(comp, prefix, tBurst, durBurst, colA, colB, zDepth) {
    var specs = [
        { y: 155, h: 12, w: 1350, x0: -1350, x1: 3250, col: colA, op: 84, dt: 0.00 },
        { y: 925, h: 14, w: 1400, x0: 3250,  x1: -1350, col: colB, op: 80, dt: 0.03 }
    ];
    for (var i = 0; i < specs.length; i++) {
        var sp = specs[i];
        var st = addSlantPoly(comp, prefix + "_Streak_" + i, sp.w, sp.h, 28, sp.col, null, 0, true, null, [sp.x0, sp.y, zDepth || -240]);
        st.inPoint = tBurst + sp.dt;
        st.outPoint = tBurst + sp.dt + durBurst + 0.06;
        st.property("Opacity").setValue(sp.op);
        animProp(st.property("Position"), [st.inPoint, st.inPoint + durBurst], [[sp.x0, sp.y, zDepth || -240], [sp.x1, sp.y, zDepth || -240]], 30, 30);
    }
}

function addShutterFlash(comp, name, tPeak, peakOp, durComp, colFlash) {
    var fl = comp.layers.addSolid(colFlash || COL_WHITE, name, W, H, 1.0, durComp);
    fl.blendingMode = BlendingMode.ADD;
    var op = fl.property("Opacity");
    op.setValueAtTime(Math.max(0, tPeak - 0.04), 0);
    op.setValueAtTime(tPeak, peakOp || 46);
    op.setValueAtTime(tPeak + 0.16, 0);
    setEase(op, 2, 25, 84);
    fl.inPoint = Math.max(0, tPeak - 0.05);
    fl.outPoint = tPeak + 0.20;
    return fl;
}

// ============================================================================
// 1. IMPORT ALL ASSETS
// ============================================================================
var cvnAiItem      = importAsset("assets/cvn_logo_ver8.ai");
var jsLogoItem     = importAsset("assets/jsports_logo_alpha.png");
var qrItem         = importAsset("assets/qr_jsports_present.png");
var colorBarsItem  = importAsset("assets/smpte_hd_colorbars_1920x1080.png");
var highKeyBgItem  = importAsset("assets/hero_stadium_highkey_1920.png");
var cut2BgItem     = importAsset("assets/cut2_sports_duotone_1920.png");

var prize01Item    = importAsset("assets/prize_01_canterbury_bag.png");
var prize02Item    = importAsset("assets/prize_02_narifuri_hipbag.png");
var prize03Item    = importAsset("assets/prize_03_potari_frontbag.png");
var prize04Item    = importAsset("assets/prize_04_carp_hotsand.png");
var prize05Item    = importAsset("assets/prize_05_tdf_tshirt.png");

var masterAudioItem = importAsset("masters/cm_master_audio_15s_48k24b.wav");

var pcCvn = proj.items.addComp("PreComp_CVN_Logo", 1200, 300, 1.0, 20.0, FPS);
pcCvn.parentFolder = fPrecomps;
var cvnLayer = pcCvn.layers.add(cvnAiItem);
cvnLayer.name = "CVN_TopMainGreen_Vector";
cvnLayer.collapseTransformation = true;
cvnLayer.property("Anchor Point").setValue([135.0, 29.3]);
cvnLayer.property("Position").setValue([600, 150]);
cvnLayer.property("Scale").setValue([390, 390]);
addPolyMask(cvnLayer, "TopGreenLogoMask", [[-4, -4], [276, -4], [276, 78], [-4, 78]], 0);

var pcCollab = proj.items.addComp("PreComp_JSports_x_CVN", 1260, 260, 1.0, 20.0, FPS);
pcCollab.parentFolder = fPrecomps;
var lkJs = pcCollab.layers.add(jsLogoItem);
lkJs.name = "Lockup_JSPORTS";
lkJs.property("Position").setValue([310, 130]);
lkJs.property("Scale").setValue([78, 78]);

addKineticText(pcCollab, "Lockup_X", "×", FONT_EN_BOLD, 78, COL_INDIGO_DEEP, {
    is3D: false, italic: false, pos: [625, 128]
});

var lkCvn = pcCollab.layers.add(pcCvn);
lkCvn.name = "Lockup_CVN";
lkCvn.collapseTransformation = true;
lkCvn.property("Position").setValue([955, 132]);
lkCvn.property("Scale").setValue([49, 49]);


// ============================================================================
// 2. CUT 1 (0.00s - 3.20s / 96f):
//    PURE WHITE + TRANSLUCENT STADIUM ("背景透過イメージ") — BOLD CONTRAST + 3D SLAM!
//    - Top: "ご契約者様"[52 Med/Bold Navy] + "限定"[96 Black Crimson!]
//    - Mid: Huge Frameless [J SPORTS x cvn] Official Logos (width ~80%)
//    - Bot: "グッズ"[110 Navy] + "プレゼント！"[162 Crimson Italic!] slamming from Z=-1550!
// ============================================================================
var cut1 = proj.items.addComp("CUT01_CollabHook_White3DSlam", W, H, 1.0, 3.8, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

cut1.layers.addSolid(COL_WHITE, "C1_BG_PureWhite", W, H, 1.0, 3.8);

var c1BgAtmo = cut1.layers.add(highKeyBgItem);
c1BgAtmo.name = "C1_BG_TranslucentStadium";
c1BgAtmo.motionBlur = true;
c1BgAtmo.property("Opacity").setValue(24);
animProp(c1BgAtmo.property("Scale"), [0.0, 3.20], [[102, 102], [110, 110]], 20, 20);

var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.36, 0.70, 3.20], [0.0, 4.8, -2.0, 1.6], 88, 18);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.36, 0.70, 3.20], [0.0, -1.6, 0.8, -0.5], 86, 18);
animProp(cam1.cam.property("Position"),   [0.0, 0.36, 0.70, 3.20], [
    [0, 0, -2060], [0, 0, -2140], [0, 0, -1990], [0, 0, -1880]
], 86, 18);
addImpactShake(cam1.shakeRig, 0.34, 22);
addImpactShake(cam1.shakeRig, 0.68, 32);

// Center Official Logos: HUGE Frameless J SPORTS x cvn on White
// Strictly velocity=0 on 0.00s..0.06s so Pre-10f Hold (f80..f89) & CM Body Frame 0 (f90) match with ZERO blur jump!
var c1Js = cut1.layers.add(jsLogoItem);
c1Js.name = "C1_JSPORTS_Direct";
c1Js.threeDLayer = true;
c1Js.motionBlur = true;
addLightSweep(c1Js, 0.78, 1.58, 140, 48, -20);
animProp(c1Js.property("Position"),   [0.00, 0.06, 0.12, 0.40], [[565, 490, -20], [565, 490, -20], [435, 490, -310], [565, 490, -20]], 92, 10);
animProp(c1Js.property("Y Rotation"), [0.00, 0.06, 0.12, 0.40], [0, 0, 36, 0], 92, 10);
c1Js.property("Scale").setValue([96, 96, 100]);

var c1X = addKineticText(cut1, "C1_X_Direct", "×", FONT_EN_BOLD, 100, COL_INDIGO_DEEP, {
    is3D: true, italic: false, pos: [950, 488, -24]
});
animProp(c1X.property("Z Rotation"), [0.00, 0.06, 0.12, 0.40], [0, 0, -90, 0], 92, 10);
animProp(c1X.property("Scale"),      [0.00, 0.06, 0.12, 0.40], [[100, 100, 100], [100, 100, 100], [165, 165, 100], [100, 100, 100]], 92, 10);

var c1Cvn = cut1.layers.add(pcCvn);
c1Cvn.name = "C1_CVN_Direct";
c1Cvn.threeDLayer = true;
c1Cvn.collapseTransformation = false;
c1Cvn.motionBlur = true;
addLightSweep(c1Cvn, 0.88, 1.68, 140, 44, -20);
animProp(c1Cvn.property("Position"),   [0.00, 0.06, 0.12, 0.40], [[1365, 492, -20], [1365, 492, -20], [1495, 492, -310], [1365, 492, -20]], 92, 10);
animProp(c1Cvn.property("Y Rotation"), [0.00, 0.06, 0.12, 0.40], [0, 0, -36, 0], 92, 10);
c1Cvn.property("Scale").setValue([61, 61, 100]);

// Top Mixed-Contrast Row (baseY = 266): "ご契約者様" (54 Navy) + "限定" (98 Crimson!)
addMixedTypoRow(cut1, "C1_Top", [
    {
        text: "ご契約者様", font: FONT_JP_BOLD, size: 54, col: COL_INDIGO_DEEP, tracking: 24, dy: -6,
        slam: { t0: 0.06, t1: 0.34, dx: -1900, dy: -160, dz: -900, rot: [0, 62, -10], sc0: 135 }
    },
    {
        text: "限定", font: FONT_JP_BLACK, size: 98, col: COL_RED, tracking: 14, gapL: 20, italic: true,
        shadow: [38, 8, 18, [0.16, 0.0, 0.03]],
        slam: { t0: 0.14, t1: 0.42, dx: 1800, dy: -320, dz: -1200, rot: [28, -58, 12], sc0: 150 }
    }
], W * 0.5, 266, -18, "center", null);

// Bottom High-Contrast Hero Row (baseY = 895): "グッズ" (108 Navy) + "プレゼント！" (160 Crimson!)
addMixedTypoRow(cut1, "C1_Hero", [
    {
        text: "グッズ", font: FONT_JP_BLACK, size: 108, col: COL_INDIGO_DEEP, tracking: 6, dy: -8,
        slam: { t0: 0.28, t1: 0.58, dx: -2100, dy: 400, dz: -1150, rot: [-24, 62, -8], sc0: 140 }
    },
    {
        text: "プレゼント！", font: FONT_JP_BLACK, size: 158, col: COL_RED, tracking: 8, gapL: 16, italic: true,
        shadow: [50, 12, 26, [0.18, 0.0, 0.03]],
        sweep: [1.10, 2.15],
        slam: { t0: 0.36, t1: 0.68, dx: 300, dy: 900, dz: -1580, rot: [-72, -14, 6], sc0: 155 }
    }
], W * 0.5, 895, -36, "center", null);

addSpeedStreaks(cut1, "C1_Slam", 0.62, 0.34, COL_RED, COL_CVN_GREEN, -260);
addShutterFlash(cut1, "C1_SlamFlash", 0.68, 42, 3.8, COL_WHITE);


// ============================================================================
// 3. CUT 2 (3.20s - 7.30s / 123f):
//    DRAMATIC JUMP-RATIO HEADLINE ("人気グッズ"[126] "が"[58] "当たる！"[142])
//    + ALL 5 PRIZES SCALED UP BOLDLY IN ONE SINGLE GROUPED CUT!
// ============================================================================
var cut2 = proj.items.addComp("CUT02_All5Prizes_OneCut_3DSlam", W, H, 1.0, 4.6, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

cut2.layers.addSolid(COL_INDIGO_DEEP, "C2_BG_Navy", W, H, 1.0, 4.6);

var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 0.45, 4.10], [-4.8, 0.8, -1.8], 86, 20);
animProp(cam2.rig.property("X Rotation"), [0.0, 0.45, 4.10], [1.8, -0.3, 0.5], 84, 20);
animProp(cam2.cam.property("Position"),   [0.0, 0.45, 4.10], [[0, 0, -2180], [0, 0, -2030], [0, 0, -1930]], 84, 20);
addImpactShake(cam2.shakeRig, 0.40, 30);

var c2Bg = cut2.layers.add(cut2BgItem);
c2Bg.name = "C2_BG_StudioNavy";
c2Bg.threeDLayer = true;
c2Bg.motionBlur = true;
animProp(c2Bg.property("Position"), [0.0, 4.10], [[W * 0.5, H * 0.5, 240], [W * 0.5 + 16, H * 0.5, 240]], 20, 20);
animProp(c2Bg.property("Scale"),    [0.0, 4.10], [[120, 120, 100], [126, 126, 100]], 20, 20);

var c2Halo = cut2.layers.addSolid(COL_WHITE, "C2_StudioStageGlow", W, H, 1.0, 4.6);
c2Halo.threeDLayer = true;
c2Halo.property("Position").setValue([W * 0.5, 675, 140]);
c2Halo.property("Opacity").setValue(28);
addPolyMask(c2Halo, "StageGlowMask", [[140, 360], [1780, 360], [1780, 980], [140, 980]], 240);

// Upper Sub + Dramatic Mixed-Scale Headline (NO box!)
var c2Sub = addKineticText(cut2, "C2_Sub_Shop", "J-SPORTS オンラインショップ", FONT_JP_BOLD, 38, [0.80, 0.87, 1.00], {
    is3D: true, italic: false, tracking: 46, pos: [W * 0.5, 106, -12]
});
anim3DSlam(c2Sub, 0.04, 0.30, [2350, 70, -850], [W * 0.5, 106, -12], [0, -58, 6], [0, 0, 0], 130, 100);

addMixedTypoRow(cut2, "C2_Hero", [
    {
        text: "人気グッズ", font: FONT_JP_BLACK, size: 122, col: COL_WHITE, tracking: 8, italic: true,
        shadow: [110, 10, 22, [0.01, 0.02, 0.08]],
        slam: { t0: 0.06, t1: 0.36, dx: -1950, dy: -260, dz: -1250, rot: [32, 62, -10], sc0: 145 }
    },
    {
        text: "が", font: FONT_JP_BOLD, size: 58, col: [0.86, 0.91, 1.0], gapL: 12, dy: -12,
        slam: { t0: 0.12, t1: 0.38, dx: 0, dy: -700, dz: -900, rot: [55, 0, 0], sc0: 130 }
    },
    {
        text: "当たる！", font: FONT_JP_BLACK, size: 138, col: COL_RED_BRIGHT, tracking: 10, gapL: 14, italic: true,
        strokeCol: COL_WHITE, strokeW: 4,
        shadow: [120, 12, 26, [0.02, 0.0, 0.05]],
        sweep: [0.75, 1.85],
        slam: { t0: 0.14, t1: 0.42, dx: 1850, dy: -360, dz: -1480, rot: [58, -52, 8], sc0: 155 }
    }
], W * 0.5, 294, -28, "center", null);

// All 5 Prize Cutouts — BOLD SCALE flying from 5 off-screen 3D vectors into ONE SINGLE CUT!
function addPrize3DSlam(item, name, posFrom, posTo, rotFrom, rotTo, scalePct, tDelay) {
    var lyr = cut2.layers.add(item);
    lyr.name = name;
    lyr.threeDLayer = true;
    lyr.motionBlur = true;
    addSoftShadow(lyr, 130, 18, 36, 145, [0.01, 0.02, 0.08]);
    var t0 = 0.14 + tDelay;
    var tLand = t0 + 0.34;
    animProp(lyr.property("Position"), [t0, tLand, 4.10], [
        posFrom,
        posTo,
        [posTo[0], posTo[1] - 8, posTo[2] - 12]
    ], 92, 12);
    animProp(lyr.property("X Rotation"), [t0, tLand], [rotFrom[0], rotTo[0]], 92, 12);
    animProp(lyr.property("Y Rotation"), [t0, tLand], [rotFrom[1], rotTo[1]], 92, 12);
    animProp(lyr.property("Z Rotation"), [t0, tLand], [rotFrom[2], rotTo[2]], 92, 12);
    animProp(lyr.property("Scale"), [t0, tLand], [
        [scalePct * 1.28, scalePct * 1.28, 100],
        [scalePct, scalePct, 100]
    ], 92, 12);
    var op = lyr.property("Opacity");
    op.setValueAtTime(Math.max(0, t0 - 0.01), 0);
    op.setValueAtTime(t0 + 0.06, 100);
    return lyr;
}

addPrize3DSlam(prize05Item, "Prize05_TdF_TShirt",      [-750,  450, -900],  [375, 650,  65], [15,  55, -24], [0, 0, -3], 49, 0.12);
addPrize3DSlam(prize04Item, "Prize04_Carp_HotSand",    [2680,  450, -900],  [1515, 660, 65], [15, -55,  24], [0, 0,  4], 49, 0.15);
addPrize3DSlam(prize02Item, "Prize02_Narifuri_Bag",    [-600, 1450, -750],  [640, 790,  15], [-35, 45, -18], [0, 0, -2], 45, 0.06);
addPrize3DSlam(prize03Item, "Prize03_Potari_Bag",      [2520, 1450, -750],  [1280, 785, 15], [-35,-45,  18], [0, 0,  3], 44, 0.08);
addPrize3DSlam(prize01Item, "Prize01_Canterbury_Hero", [960,  1550, -1250], [960, 675, -35], [-58,  0,   0], [0, 0,  0], 63, 0.00);

addSpeedStreaks(cut2, "C2_Burst", 0.34, 0.34, COL_RED_BRIGHT, COL_CVN_GREEN_B, -280);
addShutterFlash(cut2, "C2_ArriveFlash", 0.40, 46, 4.6, COL_WHITE);


// ============================================================================
// 4. CUT 3 (7.30s - 12.00s / 141f):
//    EXTREME NUMBER-VS-KANJI TYPO CONTRAST (JUMP RATIO > 3.0x!) + 3D OFF-SCREEN SLAM!
//    - ZERO boxes/parallelograms! Fills stage boldly with crisp hierarchy:
//      Row 1: "12"[194 Red] "月"[62 Navy] "28"[194 Red] "日"[62 Navy] "▶"[92 Red]
//      Row 2: "2027"[64 Navy] "年"[42] "1"[198 Red] "月"[62 Navy] "31"[198 Red] "日"[62 Navy]
//      Row 3: "詳しくは"[48] "応募サイト"[100 Navy] "を"[50] "チェック！"[104 Red]
//    - Right: Huge Frameless QR Code (410x410px) slamming in from OFF-SCREEN RIGHT-FRONT 3D!
// ============================================================================
var cut3 = proj.items.addComp("CUT03_BoldPeriod_and_QR_3DSlam", W, H, 1.0, 5.2, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

cut3.layers.addSolid(COL_WHITE, "C3_BG_PureWhite", W, H, 1.0, 5.2);

var c3Bg = cut3.layers.add(highKeyBgItem);
c3Bg.name = "C3_BG_TranslucentWhite";
c3Bg.property("Opacity").setValue(20);
animProp(c3Bg.property("Scale"), [0.0, 4.70], [[102, 102], [108, 108]], 20, 20);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 0.42, 0.85, 4.70], [4.5, -1.8, 0.6, -0.8], 88, 18);
animProp(cam3.rig.property("X Rotation"), [0.0, 0.42, 4.70], [-1.5, 0.4, -0.3], 86, 18);
animProp(cam3.cam.property("Position"),   [0.0, 0.42, 4.70], [[0, 0, -2160], [0, 0, -2030], [0, 0, -1950]], 86, 18);
addImpactShake(cam3.shakeRig, 0.40, 28);
addImpactShake(cam3.shakeRig, 0.60, 24);
addImpactShake(cam3.shakeRig, 0.82, 22);

// Sub Label: "応募期間" [46 Navy Black] + "｜ ご契約者様限定" [34 Muted] (Centered closer to X=960!)
addMixedTypoRow(cut3, "C3_Label", [
    {
        text: "応募期間", font: FONT_JP_BLACK, size: 46, col: COL_INDIGO_DEEP, tracking: 24,
        slam: { t0: 0.02, t1: 0.28, dx: -1650, dy: -120, dz: -850, rot: [0, 58, -8], sc0: 130 }
    },
    {
        text: "｜ ご契約者様限定", font: FONT_JP_BOLD, size: 32, col: COL_SLATE_MUTED, tracking: 16, gapL: 22, dy: -4,
        slam: { t0: 0.06, t1: 0.32, dx: -1400, dy: -120, dz: -750, rot: [0, 50, -5], sc0: 125 }
    }
], 785, 178, -14, "center", null);

// ROW 1 (Start Date, baseY = 418): "12"[190 Red] "月"[60 Navy] "28"[190 Red] "日"[60 Navy] "▶"[84 Red]
addMixedTypoRow(cut3, "C3_Date1", [
    {
        text: "12", font: FONT_EN_ITAL, size: 190, col: COL_RED, tracking: -10,
        shadow: [42, 10, 22, [0.18, 0.0, 0.03]], sweep: [0.85, 1.85],
        slam: { t0: 0.08, t1: 0.38, dx: -1950, dy: -220, dz: -1380, rot: [28, 66, -12], sc0: 150 }
    },
    {
        text: "月", font: FONT_JP_BLACK, size: 60, col: COL_INDIGO_DEEP, gapL: 8, dy: -12,
        slam: { t0: 0.14, t1: 0.40, dx: -900, dy: -650, dz: -900, rot: [45, 35, 0], sc0: 130 }
    },
    {
        text: "28", font: FONT_EN_ITAL, size: 190, col: COL_RED, tracking: -10, gapL: 16,
        shadow: [42, 10, 22, [0.18, 0.0, 0.03]], sweep: [0.95, 1.95],
        slam: { t0: 0.12, t1: 0.42, dx: 200, dy: -750, dz: -1520, rot: [68, -22, 8], sc0: 155 }
    },
    {
        text: "日", font: FONT_JP_BLACK, size: 60, col: COL_INDIGO_DEEP, gapL: 8, dy: -12,
        slam: { t0: 0.18, t1: 0.44, dx: 400, dy: -650, dz: -900, rot: [45, -35, 0], sc0: 130 }
    },
    {
        text: "▶", font: FONT_JP_BLACK, size: 82, col: COL_RED, gapL: 30, dy: -28,
        slam: { t0: 0.22, t1: 0.48, dx: -1400, dy: 0, dz: -1100, rot: [0, 72, 0], sc0: 160 }
    }
], 785, 418, -26, "center", null);

// ROW 2 (End Date, baseY = 648): "2027"[64 Navy] "年"[42] "1"[194 Red] "月"[60 Navy] "31"[194 Red] "日"[60 Navy]
addMixedTypoRow(cut3, "C3_Date2", [
    {
        text: "2027", font: FONT_EN_ITAL, size: 64, col: COL_INDIGO_DEEP, tracking: 2, dy: -10,
        slam: { t0: 0.24, t1: 0.52, dx: -1700, dy: 240, dz: -950, rot: [-20, 60, -8], sc0: 135 }
    },
    {
        text: "年", font: FONT_JP_BOLD, size: 42, col: COL_INDIGO_DEEP, gapL: 4, dy: -12,
        slam: { t0: 0.26, t1: 0.54, dx: -1200, dy: 240, dz: -850, rot: [-20, 50, -5], sc0: 130 }
    },
    {
        text: "1", font: FONT_EN_ITAL, size: 194, col: COL_RED, tracking: -12, gapL: 18,
        shadow: [42, 10, 22, [0.18, 0.0, 0.03]], sweep: [1.10, 2.10],
        slam: { t0: 0.26, t1: 0.58, dx: 1850, dy: 300, dz: -1480, rot: [-42, -58, 10], sc0: 155 }
    },
    {
        text: "月", font: FONT_JP_BLACK, size: 60, col: COL_INDIGO_DEEP, gapL: 6, dy: -12,
        slam: { t0: 0.30, t1: 0.60, dx: 900, dy: 650, dz: -900, rot: [-45, -35, 0], sc0: 130 }
    },
    {
        text: "31", font: FONT_EN_ITAL, size: 194, col: COL_RED, tracking: -10, gapL: 14,
        shadow: [42, 10, 22, [0.18, 0.0, 0.03]], sweep: [1.20, 2.20],
        slam: { t0: 0.30, t1: 0.62, dx: 450, dy: 820, dz: -1580, rot: [-68, -18, -8], sc0: 160 }
    },
    {
        text: "日", font: FONT_JP_BLACK, size: 60, col: COL_INDIGO_DEEP, gapL: 8, dy: -12,
        slam: { t0: 0.34, t1: 0.64, dx: 1200, dy: 650, dz: -900, rot: [-45, -35, 0], sc0: 130 }
    }
], 785, 648, -30, "center", null);

// ROW 3 (High-Contrast Subtractive CTA, baseY = 895):
// "詳しくは"[44] + "応募サイト"[92 Navy] + "を"[46] + "チェック！"[98 Crimson!]
addMixedTypoRow(cut3, "C3_CTA", [
    {
        text: "詳しくは", font: FONT_JP_BOLD, size: 44, col: COL_INDIGO_MID, dy: -8,
        slam: { t0: 0.44, t1: 0.72, dx: -1450, dy: 450, dz: -900, rot: [-36, 52, 0], sc0: 130 }
    },
    {
        text: "応募サイト", font: FONT_JP_BLACK, size: 92, col: COL_INDIGO_DEEP, gapL: 14, tracking: 4,
        slam: { t0: 0.48, t1: 0.78, dx: -400, dy: 900, dz: -1350, rot: [-64, 24, -6], sc0: 148 }
    },
    {
        text: "を", font: FONT_JP_BOLD, size: 46, col: COL_INDIGO_DEEP, gapL: 6, dy: -8,
        slam: { t0: 0.52, t1: 0.80, dx: 0, dy: 850, dz: -900, rot: [-55, 0, 0], sc0: 130 }
    },
    {
        text: "チェック！", font: FONT_JP_BLACK, size: 98, col: COL_RED, gapL: 6, tracking: 4, italic: true,
        shadow: [38, 8, 18, [0.16, 0.0, 0.03]],
        slam: { t0: 0.54, t1: 0.84, dx: 1550, dy: 700, dz: -1480, rot: [-58, -48, 8], sc0: 155 }
    }
], 785, 895, -24, "center", null);

// --- RIGHT SIDE: Huge Frameless QR Code (400x400px, MULTIPLY blend for zero box edge!) ---
var c3QrRig = cut3.layers.addNull();
c3QrRig.name = "C3_QR_Rig";
c3QrRig.threeDLayer = true;
c3QrRig.property("Anchor Point").setValue([0, 0, 0]);
c3QrRig.property("Position").setValue([1560, 515, -26]);

var c3QrImg = cut3.layers.add(qrItem);
c3QrImg.name = "C3_QR_Code_Frameless";
c3QrImg.threeDLayer = true;
c3QrImg.blendingMode = BlendingMode.MULTIPLY;
attachToParent(c3QrImg, c3QrRig, [0, -24, -10]);
c3QrImg.property("Scale").setValue([40, 40, 100]); // 400 x 400 px razor-sharp QR!

addKineticText(cut3, "C3_QR_Caption", "特設サイトはこちら", FONT_JP_BLACK, 34, COL_INDIGO_DEEP, {
    is3D: true, italic: false, tracking: 16, parent: c3QrRig, pos: [0, 224, -12]
});

anim3DSlam(c3QrRig, 0.36, 0.74, [2800, 380, -1420], [1560, 515, -26], [18, -68, 12], [0, 0, 0], 142, 100);

addSpeedStreaks(cut3, "C3_Burst", 0.38, 0.34, COL_RED, COL_INDIGO_MID, -260);
addShutterFlash(cut3, "C3_SlamFlash", 0.40, 36, 5.2, COL_WHITE);


// ============================================================================
// 5. CUT 4 (12.00s - 15.00s / 90f):
//    PURE WHITE FRAMELESS END CARD — LEFT: [J SPORTS x cvn] + MIXED-CONTRAST PERIOD | RIGHT: LARGE FRAMELESS QR
//    - Snaps in fast from LEFT & RIGHT off-screen 3D (0.00s..0.40s) -> locks rock-solid by 12.42s!
//    - 14.00s..15.00s (last 30f): COMPLETE STATIC HOLD & COMPLETE AUDIO SILENCE!
// ============================================================================
var cut4 = proj.items.addComp("CUT04_EndCard_LeftLogo_RightQR", W, H, 1.0, 3.6, FPS);
cut4.parentFolder = fCuts;
cut4.motionBlur = true;
cut4.shutterAngle = 180;

cut4.layers.addSolid(COL_WHITE, "C4_BG_PureWhite", W, H, 1.0, 3.6);

var cam4 = add3DCameraRig(cut4, "Cut4");
animProp(cam4.cam.property("Position"), [0.00, 0.40], [[0, 0, -2140], [0, 0, -2050]], 90, 12);

// Left Group: Official Logos + Mixed-Scale Period (Numbers Big, Kanji Tight!)
var c4LeftRig = cut4.layers.addNull();
c4LeftRig.name = "C4_Left_Rig";
c4LeftRig.threeDLayer = true;
c4LeftRig.property("Anchor Point").setValue([0, 0, 0]);
c4LeftRig.property("Position").setValue([640, 520, 0]);

var c4Logo = cut4.layers.add(pcCollab);
c4Logo.name = "C4_Left_JSports_x_CVN";
c4Logo.threeDLayer = true;
c4Logo.collapseTransformation = false;
attachToParent(c4Logo, c4LeftRig, [0, -76, 0]);
c4Logo.property("Scale").setValue([88, 88, 100]);

addKineticText(cut4, "C4_Left_Sub", "ご契約者様限定  応募期間", FONT_JP_BOLD, 32, COL_INDIGO_MID, {
    is3D: true, italic: false, tracking: 34, parent: c4LeftRig, pos: [0, 82, 0]
});

// Unified Mixed-Contrast Period on End Card (Big Red Numbers vs Crisp Compact Kanji!)
addMixedTypoRow(cut4, "C4_Period", [
    { text: "12",   font: FONT_EN_ITAL,  size: 86, col: COL_RED,         tracking: -6 },
    { text: "月",   font: FONT_JP_BOLD,  size: 36, col: COL_INDIGO_DEEP, gapL: 4, dy: -6 },
    { text: "28",   font: FONT_EN_ITAL,  size: 86, col: COL_RED,         tracking: -6, gapL: 8 },
    { text: "日",   font: FONT_JP_BOLD,  size: 36, col: COL_INDIGO_DEEP, gapL: 4, dy: -6 },
    { text: "▶",    font: FONT_JP_BLACK, size: 42, col: COL_RED,         gapL: 18, dy: -14 },
    { text: "2027", font: FONT_EN_ITAL,  size: 40, col: COL_INDIGO_DEEP, gapL: 18, dy: -6 },
    { text: "年",   font: FONT_JP_BOLD,  size: 28, col: COL_INDIGO_DEEP, gapL: 2, dy: -6 },
    { text: "1",    font: FONT_EN_ITAL,  size: 86, col: COL_RED,         tracking: -6, gapL: 8 },
    { text: "月",   font: FONT_JP_BOLD,  size: 36, col: COL_INDIGO_DEEP, gapL: 4, dy: -6 },
    { text: "31",   font: FONT_EN_ITAL,  size: 86, col: COL_RED,         tracking: -6, gapL: 8 },
    { text: "日",   font: FONT_JP_BOLD,  size: 36, col: COL_INDIGO_DEEP, gapL: 4, dy: -6 }
], 0, 206, 0, "center", c4LeftRig);

animProp(c4LeftRig.property("Position"),   [0.00, 0.38], [[-1450, 520, -680], [640, 520, 0]], 92, 10);
animProp(c4LeftRig.property("Y Rotation"), [0.00, 0.38], [50, 0], 92, 10);

var c4Div = addHairline(cut4, "C4_Divider", 2, 410, COL_ICE_DIV, false, null, [1255, 535]);
animProp(c4Div.property("Opacity"), [0.16, 0.38], [0, 100], 60, 30);

// Right Group: Large Frameless QR Code (390x390px) + Contrasting CTA + URL
var c4RightRig = cut4.layers.addNull();
c4RightRig.name = "C4_Right_Rig";
c4RightRig.threeDLayer = true;
c4RightRig.property("Anchor Point").setValue([0, 0, 0]);
c4RightRig.property("Position").setValue([1530, 515, 0]);

var c4Qr = cut4.layers.add(qrItem);
c4Qr.name = "C4_Right_QRCode";
c4Qr.threeDLayer = true;
attachToParent(c4Qr, c4RightRig, [0, -40, 0]);
c4Qr.property("Scale").setValue([39, 39, 100]); // 390 x 390 px!

addKineticText(cut4, "C4_Right_Sub", "詳しくは応募サイトをチェック！", FONT_JP_BLACK, 29, COL_INDIGO_DEEP, {
    is3D: true, italic: false, tracking: 8, parent: c4RightRig, pos: [0, 204, 0]
});
addKineticText(cut4, "C4_Right_URL", "jsports-present.castvision.net", FONT_EN_BOLD, 22, COL_SLATE_MUTED, {
    is3D: true, italic: false, tracking: 8, parent: c4RightRig, pos: [0, 244, 0]
});

animProp(c4RightRig.property("Position"),   [0.02, 0.40], [[3450, 515, -680], [1530, 515, 0]], 92, 10);
animProp(c4RightRig.property("Y Rotation"), [0.02, 0.40], [-50, 0], 92, 10);


// ============================================================================
// 6. MAIN 15s CM BODY COMP (15.000s = 450 frames @ 30fps CFR)
//    + 3 SIGNATURE 3D ORIGAMI FULL-SCREEN WIPES (synced to SEs @ 3.20s, 7.30s, 12.00s)
// ============================================================================
var mainComp = proj.items.addComp("CVN_JSports_Present_CM_15s", W, H, 1.0, 450 * FD_EXACT, FPS);
var fd = mainComp.frameDuration;
mainComp.duration = 450 * fd;
mainComp.motionBlur = true;
mainComp.shutterAngle = 180;

var lCut1 = mainComp.layers.add(cut1); lCut1.startTime = 0.00;  lCut1.outPoint = 3.20;
var lCut2 = mainComp.layers.add(cut2); lCut2.startTime = 3.20;  lCut2.inPoint = 3.20;  lCut2.outPoint = 7.30;
var lCut3 = mainComp.layers.add(cut3); lCut3.startTime = 7.30;  lCut3.inPoint = 7.30;  lCut3.outPoint = 12.00;
var lCut4 = mainComp.layers.add(cut4); lCut4.startTime = 12.00; lCut4.inPoint = 12.00; lCut4.outPoint = 450 * fd;

function addOrigamiFullWipe(tCenter, colLead, colMid, colTrail, dirSign, idx) {
    var d = dirSign || 1;
    var p1 = addSlantPoly(mainComp, "OrigamiWipe_A_" + idx, 2500, 1550, 420, colLead, null, 0, true, null, [-1800 * d, H * 0.5, -180]);
    addSoftShadow(p1, 95, 20, 36, 145, [0.02, 0.04, 0.14]);
    p1.inPoint = tCenter - 0.18; p1.outPoint = tCenter + 0.22;
    animProp(p1.property("Position"),   [tCenter - 0.17, tCenter - 0.01, tCenter + 0.19], [[W*0.5 - 2400*d, H*0.5, -180], [W*0.5, H*0.5, -180], [W*0.5 + 2400*d, H*0.5, -180]], 45, 45);
    animProp(p1.property("Y Rotation"), [tCenter - 0.17, tCenter, tCenter + 0.19], [-26*d, 0, 24*d], 45, 45);

    var p2 = addSlantPoly(mainComp, "OrigamiWipe_B_" + idx, 1150, 1550, 420, colMid, null, 0, true, null, [-1600 * d, H * 0.5, -260]);
    p2.inPoint = tCenter - 0.13; p2.outPoint = tCenter + 0.24;
    animProp(p2.property("Position"),   [tCenter - 0.12, tCenter + 0.03, tCenter + 0.21], [[W*0.5 - 2300*d, H*0.5, -260], [W*0.5, H*0.5, -260], [W*0.5 + 2300*d, H*0.5, -260]], 45, 45);

    var p3 = addSlantPoly(mainComp, "OrigamiWipe_C_" + idx, 420, 1550, 420, colTrail, null, 0, true, null, [-1500 * d, H * 0.5, -320]);
    p3.inPoint = tCenter - 0.09; p3.outPoint = tCenter + 0.25;
    animProp(p3.property("Position"),   [tCenter - 0.08, tCenter + 0.06, tCenter + 0.23], [[W*0.5 - 2200*d, H*0.5, -320], [W*0.5, H*0.5, -320], [W*0.5 + 2200*d, H*0.5, -320]], 45, 45);
}

addOrigamiFullWipe(3.20,  COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED,       1, 1);
addOrigamiFullWipe(7.30,  COL_WHITE,       COL_INDIGO_MID, COL_RED,      -1, 2);
addOrigamiFullWipe(12.00, COL_INDIGO_DEEP, COL_WHITE,      COL_CVN_GREEN, 1, 3);

var audioLayer = mainComp.layers.add(masterAudioItem);
audioLayer.name = "Master_Audio_15s_48k24b_14sCutoff";
audioLayer.startTime = 0.0;


// ============================================================================
// 7. BROADCAST MASTER WITH PRE/POST 3s LEADERS (21.000s = 630 frames @ 30fps CFR)
// ============================================================================
var masterComp = proj.items.addComp("CVN_JSports_Present_CM_15s_Master21s", W, H, 1.0, 630 * fd, FPS);
masterComp.duration = 630 * fd;
masterComp.displayStartTime = 0;
masterComp.motionBlur = true;
masterComp.shutterAngle = 180;

var mPostBars = masterComp.layers.add(colorBarsItem);
mPostBars.name = "Post_ColorBars_80f";
mPostBars.startTime = 0;
mPostBars.inPoint   = 550 * fd;
mPostBars.outPoint  = 630 * fd;

var mPostHold = masterComp.layers.add(cut4);
mPostHold.name = "Post_Cut4_EndCardHold_10f";
mPostHold.audioEnabled = false;
mPostHold.startTime = 540 * fd - 1.5;
mPostHold.inPoint   = 540 * fd;
mPostHold.outPoint  = 550 * fd;

var mMainBody = masterComp.layers.add(mainComp);
mMainBody.name = "CM_Main_15s_450f";
mMainBody.startTime = 90 * fd;
mMainBody.inPoint   = 90 * fd;
mMainBody.outPoint  = 540 * fd;

var mPreHold = masterComp.layers.add(mainComp);
mPreHold.name = "Pre_CM_FirstFrameHold_10f";
mPreHold.audioEnabled = false;
mPreHold.startTime = 80 * fd;
mPreHold.timeRemapEnabled = true;
var trPreHold = mPreHold.property("ADBE Time Remapping");
while (trPreHold.numKeys > 1) {
    trPreHold.removeKey(trPreHold.numKeys);
}
trPreHold.setValueAtKey(1, 0.0);
trPreHold.setInterpolationTypeAtKey(1, KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD);
mPreHold.inPoint   = 80 * fd;
mPreHold.outPoint  = 90 * fd;

var mPreBars = masterComp.layers.add(colorBarsItem);
mPreBars.name = "Pre_ColorBars_80f";
mPreBars.startTime = 0;
mPreBars.inPoint   = 0;
mPreBars.outPoint  = 80 * fd;

var finalFolder = new Folder(FINAL_DIR);
if (!finalFolder.exists) { finalFolder.create(); }
var aepFile = new File(FINAL_DIR + "/CVN_JSports_Present_CM_15s.aep");
proj.save(aepFile);

try { masterComp.openInViewer(); } catch (_e) {}

app.endUndoGroup();

return JSON.stringify({
    ok: true,
    version: "present_15s_v3_3_jsports_hyphen_cut3_center",
    aeVersion: app.version,
    mainComp: mainComp.name,
    mainFrames: Math.round(mainComp.duration / fd),
    masterComp: masterComp.name,
    masterFrames: Math.round(masterComp.duration / fd),
    width: masterComp.width,
    height: masterComp.height,
    fps: masterComp.frameRate,
    numItems: proj.numItems,
    aepSaved: aepFile.exists,
    aepPath: aepFile.fsName,
    effectWarnings: effectLog
});

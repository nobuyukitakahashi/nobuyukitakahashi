// ============================================================================
// CVN 飯田高校 全国高校ラグビー出場「J SPORTS 4 生中継告知」30秒TVCM (Photo Hybrid v1)
// Reference DNA: J SPORTS Official 3D Origami Kinetic x Provided Rugby Scrum Photo
//   - Clean High-Contrast Tricolor: Pure White x Royal Indigo/Deep Navy x Crimson Red + CVN Emerald Accent
//   - Unified ~15-deg Forward Kinetic Skew across 3D Origami Ribbons, Photo Slices & Typography
//   - Zero Boxed-Infographic Feel & Zero Course/Pricing/STB/Web/QR/Congestion copy
//   - Provided Scrum Photo showcased in 4 distinct broadcast treatments (NO face cropping/alteration):
//       CUT1: 3-Panel 3D Origami Photo Slice Assembly -> Full Hero Scrum + Hanazono Kinetic Title
//       CUT2: Telephoto Cinematic Zoom/Pan onto Iida Green/White Players + Diagonal Origami Frame
//       CUT3: Deep-Indigo Broadcast Duotone Photo Backdrop behind Matchup Split + 3D Origami Lower-Third
//       CUT4: Slanted 3D Origami Photo Window flanking Pure White Call-to-Action (0800-800-2794)
//       CUT5: Pure White Centered Complete Hold [cvn Logo] + [FreeAccess 0800-800-2794] ONLY
//   - Strict Broadcast Spec: 30.00s Body (900f) + Pre/Post 3s Leaders (36.00s = 1080f @ 29.97fps)
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// ============================================================================

app.beginUndoGroup("Build CVN Iida Rugby 30s Photo Hybrid CM");

var BASE_DIR  = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_30s";
var FINAL_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261212_cvn_iida_rugby_cm_30s";
var W = 1920;
var H = 1080;
var FPS = 29.97;
var FD_EXACT = 1001.0 / 30000.0;

if (app.project) {
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
}
var proj = app.newProject();

var fAssets   = proj.items.addFolder("01_Assets");
var fPrecomps = proj.items.addFolder("02_PreComps");
var fCuts     = proj.items.addFolder("03_Cuts");

// J SPORTS Reference Tricolor + Depth Shades + CVN/Iida Emerald (0..1 RGB)
var COL_WHITE       = [1.000, 1.000, 1.000]; // #FFFFFF Pure White
var COL_OFFWHITE    = [0.955, 0.968, 0.990]; // #F4F7FC Satin Paper White
var COL_ICE_SHADOW  = [0.855, 0.885, 0.945]; // #DAE2F1 Origami Fold Shade
var COL_INDIGO_DEEP = [0.055, 0.095, 0.265]; // #0E1844 Deep Broadcast Navy
var COL_INDIGO_MID  = [0.110, 0.175, 0.455]; // #1C2D74 Royal Indigo
var COL_INDIGO_LT   = [0.215, 0.300, 0.650]; // #374DA6 Illuminated Indigo
var COL_RED         = [0.902, 0.000, 0.090]; // #E60017 J SPORTS Crimson Red
var COL_RED_BRIGHT  = [1.000, 0.140, 0.210]; // #FF2436 Kinetic Accent Red
var COL_RED_DEEP    = [0.580, 0.000, 0.055]; // #94000E Red Fold Shadow
var COL_SLATE_DARK  = [0.090, 0.120, 0.200]; // #171F33 High-Contrast Dark Ink
var COL_CVN_GREEN   = [0.000, 0.635, 0.388]; // #00A263 CVN / Iida Emerald Green
var COL_CVN_GREEN_D = [0.000, 0.410, 0.250]; // #006940 Emerald Fold Shade

var FONT_JP_BLACK = "NotoSansJP-Black";
var FONT_JP_BOLD  = "NotoSansJP-Bold";
var FONT_EN_HEAVY = "Impact";
var FONT_EN_ITAL  = "Arial-BoldItalicMT";

var SKEW_TAN = 0.268; // tan(15 deg) unified forward-speed slant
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
    var iIn = (typeof inInf === "number") ? inInf : 84;
    var iOut = (typeof outInf === "number") ? outInf : 22;
    for (var i = 0; i < times.length; i++) {
        prop.setValueAtTime(times[i], vals[i]);
    }
    for (var k = 1; k <= prop.numKeys; k++) {
        setEase(prop, k, iIn, iOut);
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

function isDescendantOf(layer, rootRig) {
    var cur = layer;
    while (cur) {
        if (cur === rootRig) { return true; }
        cur = cur.parent;
    }
    return false;
}

function setSubtreeInOut(comp, rootRig, tIn, tOut, fadeDur) {
    var fd = (typeof fadeDur === "number") ? fadeDur : 0.0;
    for (var i = 1; i <= comp.numLayers; i++) {
        var lyr = comp.layer(i);
        if (lyr === rootRig || lyr.nullLayer) { continue; }
        if (isDescendantOf(lyr, rootRig)) {
            if (typeof tIn === "number" && tIn > 0) { lyr.inPoint = tIn; }
            if (typeof tOut === "number") { lyr.outPoint = tOut; }
            if (fd > 0) {
                var op = lyr.property("Opacity");
                if (op && op.numKeys === 0) {
                    var target = op.value;
                    op.setValueAtTime(tIn, 0);
                    op.setValueAtTime(tIn + fd, target);
                }
            }
        }
    }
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
        fx.property(2).setValue(opacity !== undefined ? opacity : 95);
        fx.property(3).setValue(dirDeg !== undefined ? dirDeg : 145);
        fx.property(4).setValue(dist !== undefined ? dist : 16);
        fx.property(5).setValue(softness !== undefined ? softness : 34);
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
        fx.property(4).setValue(widthPx || 110);
        var pk = intensity || 55;
        var intP = fx.property(5);
        var edgeP = fx.property(6);
        intP.setValueAtTime(Math.max(0, tStart - 0.04), 0);
        intP.setValueAtTime(tStart + 0.08, pk);
        intP.setValueAtTime(Math.max(tStart + 0.12, tEnd - 0.10), pk);
        intP.setValueAtTime(tEnd + 0.04, 0);
        edgeP.setValueAtTime(Math.max(0, tStart - 0.04), 0);
        edgeP.setValueAtTime(tStart + 0.08, 22);
        edgeP.setValueAtTime(Math.max(tStart + 0.12, tEnd - 0.10), 22);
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
        td.strokeOverFill = false;
    } else {
        td.applyStroke = false;
    }
    tdProp.setValue(td);

    var r = tl.sourceRectAtTime(0, false);
    var ax = r.left + r.width * 0.5;
    if (opts.anchorMode === "left")  { ax = r.left; }
    if (opts.anchorMode === "right") { ax = r.left + r.width; }
    var ay = r.top + r.height * 0.5;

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

function addOrigamiRibbon3D(comp, name, w, h, mainCol, foldCol, accentCol, pos3D, parentLayer) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    var sk = h * SKEW_TAN * 0.5;
    var fold = addSlantPoly(comp, name + "_FoldBack", w * 0.98, h * 0.86, sk * 0.86, foldCol, null, 0, true, rig, [-28, h * 0.16, 26]);
    var face = addSlantPoly(comp, name + "_MainFace", w, h, sk, mainCol, null, 0, true, rig, [0, 0, 0]);
    addSoftShadow(face, 90, 18, 36, 145, [0.04, 0.07, 0.18]);
    var accent = null;
    if (accentCol) {
        var ah = Math.max(10, Math.min(22, h * 0.13));
        accent = addSlantPoly(comp, name + "_AccentEdge", w * 1.01, ah, ah * SKEW_TAN * 0.5, accentCol, null, 0, true, rig, [sk * 0.85, -h * 0.5 + ah * 0.5, -5]);
    }
    return { rig: rig, face: face, fold: fold, accent: accent };
}

function addFlipBadge3D(comp, name, w, h, fillCol, foldCol, textStr, fontPS, fontSize, txtCol, pos3D, parentLayer, italicTxt) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    var sk = h * SKEW_TAN * 0.5;
    for (var d = 3; d >= 1; d--) {
        addSlantPoly(comp, name + "_Side" + d, w, h, sk, foldCol, null, 0, true, rig, [0, 0, d * 5]);
    }
    var front = addSlantPoly(comp, name + "_Tile", w, h, sk, fillCol, null, 0, true, rig, [0, 0, 0]);
    addSoftShadow(front, 115, 18, 36, 145, [0.05, 0.08, 0.22]);

    var txt = null;
    if (textStr) {
        txt = addKineticText(comp, name + "_Txt", textStr, fontPS, fontSize, txtCol, {
            is3D: true, italic: (italicTxt !== false), tracking: 16, parent: rig, pos: [0, 2, -8]
        });
    }
    return { rig: rig, front: front, txt: txt };
}

function add3DCameraRig(comp, name) {
    var rig = comp.layers.addNull();
    rig.name = name + "_CamOrbit";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    rig.property("Position").setValue([W * 0.5, H * 0.5, 0]);

    var cam = comp.layers.addCamera(name + "_Cam", [W * 0.5, H * 0.5]);
    cam.property("Position").setValue([W * 0.5, H * 0.5, -2050]);
    cam.property("Point of Interest").setValue([W * 0.5, H * 0.5, 0]);
    try { cam.property("Camera Options").property("Zoom").setValue(2050); } catch (e) {}
    cam.parent = rig;
    cam.property("Point of Interest").setValue([0, 0, 0]);
    cam.property("Position").setValue([0, 0, -2050]);
    return { rig: rig, cam: cam };
}

function addSpeedStreaks(comp, prefix, tBurst, durBurst, colA, colB, zDepth) {
    var specs = [
        { y: 165, h: 12, w: 940,  x0: -920, x1: 2820, col: colA, op: 85, dt: 0.00 },
        { y: 310, h: 6,  w: 1180, x0: 2820, x1: -960, col: colB, op: 72, dt: 0.04 },
        { y: 745, h: 14, w: 1060, x0: -960, x1: 2860, col: colB, op: 80, dt: 0.02 },
        { y: 905, h: 8,  w: 900,  x0: 2760, x1: -860, col: colA, op: 76, dt: 0.06 }
    ];
    for (var i = 0; i < specs.length; i++) {
        var sp = specs[i];
        var st = addSlantPoly(comp, prefix + "_Streak_" + i, sp.w, sp.h, 30, sp.col, null, 0, true, null, [sp.x0, sp.y, zDepth || -220]);
        st.inPoint = tBurst + sp.dt;
        st.outPoint = tBurst + sp.dt + durBurst + 0.12;
        st.property("Opacity").setValue(sp.op);
        animProp(st.property("Position"), [st.inPoint, st.inPoint + durBurst], [[sp.x0, sp.y, zDepth || -220], [sp.x1, sp.y, zDepth || -220]], 35, 35);
    }
}

function addShutterFlash(comp, name, tPeak, peakOp, durComp) {
    var fl = comp.layers.addSolid(COL_WHITE, name, W, H, 1.0, durComp);
    fl.blendingMode = BlendingMode.ADD;
    var op = fl.property("Opacity");
    op.setValueAtTime(Math.max(0, tPeak - 0.06), 0);
    op.setValueAtTime(tPeak, peakOp || 48);
    op.setValueAtTime(tPeak + 0.24, 0);
    setEase(op, 2, 30, 80);
    fl.inPoint = Math.max(0, tPeak - 0.08);
    fl.outPoint = tPeak + 0.30;
    return fl;
}

function addJSports4Homage(comp, name, scalePct, pos3D, parentLayer, darkBgMode) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    var jTile = addSlantPoly(comp, name + "_JTile", 74, 82, 12, COL_RED, null, 0, true, rig, [-210, 0, -4]);
    addKineticText(comp, name + "_J", "J", FONT_EN_ITAL, 60, COL_WHITE, { is3D: true, italic: false, parent: jTile, pos: [-2, 2, -6] });

    var spCol = darkBgMode ? COL_WHITE : COL_INDIGO_DEEP;
    addKineticText(comp, name + "_SPORTS", "SPORTS", FONT_EN_ITAL, 62, spCol, {
        is3D: true, italic: false, tracking: 24, parent: rig, pos: [-16, 3, -6]
    });

    var fourTile = addSlantPoly(comp, name + "_4Tile", 82, 82, 12, COL_RED, null, 0, true, rig, [186, 0, -4]);
    addSoftShadow(fourTile, 85, 10, 18, 145, [0.05, 0.08, 0.2]);
    addKineticText(comp, name + "_4", "4", FONT_EN_ITAL, 64, COL_WHITE, { is3D: true, italic: false, parent: fourTile, pos: [-2, 2, -6] });

    if (scalePct && scalePct !== 100) {
        rig.property("Scale").setValue([scalePct, scalePct, 100]);
    }
    return rig;
}

// ============================================================================
// 1. IMPORT ASSETS & VECTOR-SHARP CROPPED LOGO PRECOMPS
// ============================================================================
var cvnAiItem       = importAsset("assets/cvn_logo_ver8.ai");
var faAiItem        = importAsset("assets/freeAccess_logo.ai");
var colorBarsItem   = importAsset("assets/smpte_hd_colorbars_1920x1080.png");
var photoHeroItem   = importAsset("assets/photo_hero_1920.png");
var photoPlateItem  = importAsset("assets/photo_closeup_iida_1920.png");
var photoIndigoItem = importAsset("assets/photo_indigo_duotone_1920.png");
var masterAudioItem = importAsset("masters/cm_master_audio_30s_48k24b.wav");

var pcCvn = proj.items.addComp("PreComp_CVN_Logo", 1200, 300, 1.0, 20.0, FPS);
pcCvn.parentFolder = fPrecomps;
var cvnLayer = pcCvn.layers.add(cvnAiItem);
cvnLayer.name = "CVN_TopMainGreen_Vector";
cvnLayer.collapseTransformation = true;
cvnLayer.property("Anchor Point").setValue([135.0, 29.3]);
cvnLayer.property("Position").setValue([600, 150]);
cvnLayer.property("Scale").setValue([390, 390]);
var mCvn = cvnLayer.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
mCvn.name = "TopGreenLogoMask";
var shCvnMask = new Shape();
shCvnMask.vertices = [[-4, -4], [276, -4], [276, 78], [-4, 78]];
shCvnMask.closed = true;
mCvn.property("ADBE Mask Shape").setValue(shCvnMask);

var pcFa = proj.items.addComp("PreComp_FreeAccess_Logo", 1400, 200, 1.0, 20.0, FPS);
pcFa.parentFolder = fPrecomps;
var faLayer = pcFa.layers.add(faAiItem);
faLayer.name = "FreeAccess_0800_Vector";
faLayer.collapseTransformation = true;
faLayer.property("Anchor Point").setValue([292.7, 127.4]);
faLayer.property("Position").setValue([700, 100]);
faLayer.property("Scale").setValue([285, 285]);
var mFa = faLayer.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
mFa.name = "FreeAccessTightMask";
var shFaMask = new Shape();
shFaMask.vertices = [[50, 92], [536, 92], [536, 164], [50, 164]];
shFaMask.closed = true;
mFa.property("ADBE Mask Shape").setValue(shFaMask);


// ============================================================================
// 2. CUT 1 (0.00s - 5.80s / 174f):
//    OPENING IMPACT: 3-Panel 3D Origami Photo Slice Assembly -> Hero Scrum + Hanazono Kinetic Title
//    - Frame 0 (also Pre-10f Hold!): Striking J SPORTS asymmetric composition ALREADY visible
//      (NO black start!): Slanted 3D photo slices framed by Deep Indigo left split & Crimson accent.
//    - 0.05s..0.95s: Dynamic 3D camera swoop + 3 slanted photo panels lock together into the full
//      high-impact scrum photo while lens-pass 3D origami strips & shutter flash sweep across!
//    - 0.70s..5.80s: Left-top Crimson 3D-Flip "祝！花園出場" + Deep Indigo tag "全国高校ラグビー 長野県代表"
//      + Bottom-spanning Satin-White Origami Ribbon & giant 3D "飯田高校" (strictly keeping all
//      Iida Green/White players' faces 100% clear & unobstructed in upper-center-right!).
// ============================================================================
var cut1 = proj.items.addComp("CUT01_Opening_PhotoOrigami", W, H, 1.0, 6.2, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

cut1.layers.addSolid(COL_INDIGO_DEEP, "C1_BG_DeepIndigo", W, H, 1.0, 6.2);

var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.75, 2.20, 5.80], [11, 2, -2, -4], 82, 24);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.75, 5.80], [-3, 1, 1.5], 80, 24);
animProp(cam1.cam.property("Position"),   [0.0, 0.80, 5.80], [[0, 0, -2220], [0, 0, -2030], [0, 0, -1870]], 84, 22);

// Base unified scrum photo behind slices (fades seamlessly in as the 3 slanted slices lock at t=0.80s)
var c1PhotoRig = cut1.layers.addNull();
c1PhotoRig.name = "C1_PhotoMaster_Rig";
c1PhotoRig.threeDLayer = true;
c1PhotoRig.property("Anchor Point").setValue([0, 0, 0]);
c1PhotoRig.property("Position").setValue([W * 0.5 + 85, H * 0.48, 80]);
animProp(c1PhotoRig.property("Position"), [0.0, 0.90, 5.80], [[W * 0.5 + 110, H * 0.48, 120], [W * 0.5 + 70, H * 0.47, 60], [W * 0.5 + 25, H * 0.46, -20]], 78, 22);
animProp(c1PhotoRig.property("Scale"),    [0.0, 5.80], [[108, 108, 100], [118, 118, 100]], 20, 20);

var c1PhotoFull = cut1.layers.add(photoPlateItem);
c1PhotoFull.name = "C1_Photo_FullUnified";
c1PhotoFull.threeDLayer = true;
attachToParent(c1PhotoFull, c1PhotoRig, [0, 0, 2]);
c1PhotoFull.property("Opacity").setValueAtTime(0.65, 0);
c1PhotoFull.property("Opacity").setValueAtTime(0.95, 100);

// 3 Diagonal 3D Origami Photo Slices (visible crisply at Frame 0, then converge into the full photo!)
// Slant dx across 1080px height = 1080 * 0.268 = 290px
var sliceDefs = [
    { name: "C1_PhotoSlice_L", xL: -180, xR: 680,  pos0: [-150, -55, 140], pos1: [0, 0, 0], t0: 0.04, t1: 0.82 },
    { name: "C1_PhotoSlice_M", xL: 680,  xR: 1320, pos0: [0,     45, -70], pos1: [0, 0, 0], t0: 0.02, t1: 0.78 },
    { name: "C1_PhotoSlice_R", xL: 1320, xR: 2150, pos0: [165,  -40, 110], pos1: [0, 0, 0], t0: 0.06, t1: 0.86 }
];
for (var s = 0; s < sliceDefs.length; s++) {
    var sd = sliceDefs[s];
    var sp = cut1.layers.add(photoPlateItem);
    sp.name = sd.name;
    sp.threeDLayer = true;
    sp.motionBlur = true;
    attachToParent(sp, c1PhotoRig, sd.pos0);
    addPolyMask(sp, "SlantSliceMask", [
        [sd.xL + 145, -20],
        [sd.xR + 145, -20],
        [sd.xR - 145, H + 20],
        [sd.xL - 145, H + 20]
    ], 1);
    addSoftShadow(sp, 95, 18, 28, 135, [0.02, 0.04, 0.14]);
    animProp(sp.property("Position"), [sd.t0, sd.t1], [sd.pos0, sd.pos1], 88, 16);
    sp.outPoint = 1.05;
}

// Left Deep-Indigo Diagonal Origami Wing (creates high-contrast dark broadcast zone on left edge
// while leaving center-right scrum & all Iida green/white players completely open!)
var c1LeftWing = addSlantPoly(cut1, "C1_LeftIndigoWing", 1180, 1650, 440, COL_INDIGO_DEEP, null, 0, true, null, [-140, H * 0.5, -15]);
c1LeftWing.property("Opacity").setValue(92);
addSoftShadow(c1LeftWing, 120, 26, 48, 125, [0.01, 0.02, 0.09]);
animProp(c1LeftWing.property("Position"), [0.0, 0.80, 5.80], [[-30, H * 0.5, -15], [-210, H * 0.5, -15], [-245, H * 0.5, -15]], 86, 18);

// Razor-sharp Crimson Origami Diagonal Accent Line riding the right edge of LeftIndigoWing
var c1WingEdge = addSlantPoly(cut1, "C1_LeftCrimsonEdge", 24, 1650, 440, COL_RED, null, 0, true, null, [460, H * 0.5, -22]);
animProp(c1WingEdge.property("Position"), [0.0, 0.80, 5.80], [[570, H * 0.5, -22], [390, H * 0.5, -22], [355, H * 0.5, -22]], 86, 18);

// Top-right 2D HUD edge tag ("106TH HANAZONO RUGBY") locked strictly inside 90% title-safe (x:[1280..1740], y:[79..129])
var c1TopTag = cut1.layers.addNull();
c1TopTag.name = "C1_TopRightTag_Rig";
c1TopTag.threeDLayer = false;
c1TopTag.property("Anchor Point").setValue([0, 0]);
c1TopTag.property("Position").setValue([2380, 104]);
addSlantPoly(cut1, "C1_TopTag_Bar", 460, 50, 13, COL_INDIGO_DEEP, null, 0, false, c1TopTag, [0, 0]);
addSlantPoly(cut1, "C1_TopTag_Red", 16, 50, 13, COL_RED, null, 0, false, c1TopTag, [-230, 0]);
addKineticText(cut1, "C1_TopTag_Txt", "106TH HANAZONO RUGBY", FONT_EN_ITAL, 25, COL_WHITE, {
    is3D: false, italic: false, tracking: 32, parent: c1TopTag, pos: [6, 1]
});
animProp(c1TopTag.property("Position"), [0.35, 0.90], [[2380, 104], [1510, 104]], 88, 16);
setSubtreeInOut(cut1, c1TopTag, 0.34, 6.2, 0.06);

// LEFT-TOP HERO BADGE (x=475, y=215 - strictly inside 90% safe & off the Iida players' faces!):
// Crimson 3D-Flip Slant Badge: 「祝！花園出場」
var c1Badge = addFlipBadge3D(cut1, "C1_FlipBadge_Hanazono", 640, 128, COL_RED, COL_RED_DEEP, "祝！花園出場", FONT_JP_BLACK, 74, COL_WHITE, [470, 215, -45], null, true);
addLightSweep(c1Badge.front, 0.85, 1.95, 115, 65, -20);
animProp(c1Badge.rig.property("X Rotation"), [0.0, 0.25, 0.82], [0, -85, 0], 88, 16);
animProp(c1Badge.rig.property("Position"),   [0.0, 0.82, 5.80], [[455, 215, -45], [475, 215, -45], [492, 215, -55]], 84, 20);

// Secondary crisp Indigo/Emerald slant tag below badge: 「全国高校ラグビー 長野県代表」
var c1SubRig = cut1.layers.addNull();
c1SubRig.name = "C1_SubNagano_Rig";
c1SubRig.threeDLayer = true;
c1SubRig.property("Anchor Point").setValue([0, 0, 0]);
c1SubRig.property("Position").setValue([455, 358, -42]);
var c1SubBar = addSlantPoly(cut1, "C1_NaganoBar", 660, 74, 18, COL_WHITE, null, 0, true, c1SubRig, [0, 0, 0]);
addSoftShadow(c1SubBar, 105, 14, 24, 145, [0.02, 0.04, 0.14]);
addSlantPoly(cut1, "C1_NaganoGreenTip", 22, 74, 18, COL_CVN_GREEN, null, 0, true, c1SubRig, [-328, 0, -4]);
addKineticText(cut1, "C1_Txt_Nagano", "全国高校ラグビー 長野県代表", FONT_JP_BLACK, 38, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 14, parent: c1SubRig, pos: [8, 2, -10]
});
animProp(c1SubRig.property("Position"), [0.55, 1.12, 5.80], [[-380, 358, -42], [455, 358, -42], [472, 358, -50]], 88, 16);
setSubtreeInOut(cut1, c1SubRig, 0.52, 6.2, 0.08);

// BOTTOM HERO RIBBON (y=848 over green turf! Strictly inside 90% title-safe & keeps ALL players visible!)
var c1HeroRig = cut1.layers.addNull();
c1HeroRig.name = "C1_HeroIida_Rig";
c1HeroRig.threeDLayer = true;
c1HeroRig.property("Anchor Point").setValue([0, 0, 0]);
c1HeroRig.property("Position").setValue([W * 0.5, 848, -55]);

var c1HeroRib = addOrigamiRibbon3D(cut1, "C1_HeroWhiteRibbon", 2320, 186, COL_WHITE, COL_INDIGO_DEEP, COL_RED, [0, 0, 12], c1HeroRig);
addLightSweep(c1HeroRib.face, 1.55, 2.85, 150, 48, -20);
// Emerald Iida accent bar tucked on bottom-right edge of ribbon
addSlantPoly(cut1, "C1_HeroEmeraldBar", 760, 15, 4, COL_CVN_GREEN, null, 0, true, c1HeroRig, [640, 86, 2]);

// Left sub-label on ribbon: "長野代表 / IIDA"
var c1YearTile = addFlipBadge3D(cut1, "C1_YearTile", 232, 118, COL_INDIGO_DEEP, COL_INDIGO_MID, null, FONT_EN_ITAL, 10, COL_WHITE, [-580, 2, -14], c1HeroRig, false);
addKineticText(cut1, "C1_Year_Top", "長野代表", FONT_JP_BLACK, 32, COL_WHITE, { is3D: true, italic: true, tracking: 18, parent: c1YearTile.rig, pos: [6, -22, -12] });
addKineticText(cut1, "C1_Year_Bot", "IIDA", FONT_EN_ITAL, 48, COL_CVN_GREEN, { is3D: true, italic: false, tracking: 28, parent: c1YearTile.rig, pos: [-4, 24, -12] });

// Massive kinetic "飯田高校" centered on the bottom white ribbon
var c1HeroMain = addKineticText(cut1, "C1_Txt_IidaMain", "飯田高校", FONT_JP_BLACK, 152, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 40, parent: c1HeroRig, pos: [-55, 4, -16]
});
addSoftShadow(c1HeroMain, 85, 14, 24, 145, [0.04, 0.08, 0.22]);
addLightSweep(c1HeroMain, 1.85, 3.20, 145, 60, -18);

// Right vertical-slanted tagline on ribbon: "全国の舞台へ！"
addSlantPoly(cut1, "C1_HeroDiv", 8, 118, 16, COL_RED, null, 0, true, c1HeroRig, [335, 2, -10]);
addKineticText(cut1, "C1_Txt_Goal1", "全国の舞台へ！", FONT_JP_BLACK, 46, COL_RED, {
    is3D: true, italic: true, tracking: 14, parent: c1HeroRig, pos: [560, -22, -14]
});
addKineticText(cut1, "C1_Txt_Goal2", "ROAD TO HANAZONO", FONT_EN_ITAL, 26, COL_SLATE_DARK, {
    is3D: true, italic: false, tracking: 32, parent: c1HeroRig, pos: [545, 32, -14]
});

animProp(c1HeroRig.property("X Rotation"), [0.75, 1.32], [86, 0], 88, 16);
animProp(c1HeroRig.property("Position"),   [0.75, 1.32, 5.80], [[W * 0.5, 1020, 140], [W * 0.5, 848, -55], [W * 0.5 + 16, 848, -68]], 88, 16);
setSubtreeInOut(cut1, c1HeroRig, 0.72, 6.2, 0.06);

// Foreground lens-pass 3D origami strips + subtle shutter flash at photo lock-in (t=0.80s)
var c1Fg1 = addSlantPoly(cut1, "C1_FG_LensPass_Red", 720, 1450, 360, COL_RED, null, 0, true, null, [-1150, H * 0.5, -820]);
c1Fg1.inPoint = 0.08; c1Fg1.outPoint = 0.62;
animProp(c1Fg1.property("Position"), [0.08, 0.56], [[-1150, H * 0.5, -820], [2950, H * 0.5, -820]], 40, 40);

addShutterFlash(cut1, "C1_LockFlash", 0.80, 40, 6.2);
addSpeedStreaks(cut1, "C1", 0.72, 0.45, COL_RED, COL_WHITE, -280);


// ============================================================================
// 3. CUT 2 (5.80s - 11.60s / 174f):
//    DRAMATIC PHOTO CLOSE-UP ON IIDA GREEN/WHITE PLAYERS + PASSIONATE CHEERING COPY
//    - Uses high-res photo_hero_1920.png (1920x1279) with smooth telephoto push-in onto the
//      Iida High School players & scrum center (right-of-center framing!).
//    - Left slanted Deep-Indigo gradient origami wing creates a razor-sharp dark stage for
//      2-beat box-free kinetic typography while Iida players glow vividly on the right!
//    - Beat 1 (0.00s..2.85s): "PRIDE OF IIDA" + "熱きスクラム、" + "魂のタックル。"
//    - Beat 2 (2.85s..5.80s): Bottom 3D Origami Ribbon unfolds: "地元・飯田から" + "熱い声援を！"
// ============================================================================
var cut2 = proj.items.addComp("CUT02_ScrumCloseup_Cheer", W, H, 1.0, 6.2, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

cut2.layers.addSolid(COL_INDIGO_DEEP, "C2_BG_Navy", W, H, 1.0, 6.2);

var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 1.00, 5.80], [-8, -2, 3], 80, 24);
animProp(cam2.rig.property("X Rotation"), [0.0, 5.80], [2, -1.5], 40, 40);
animProp(cam2.cam.property("Position"),   [0.0, 5.80], [[0, 0, -2080], [0, 0, -1840]], 35, 35);

// High-res photo pushed smoothly into the Iida High School green/white scrum players on right-center!
var c2Photo = cut2.layers.add(photoHeroItem);
c2Photo.name = "C2_Photo_TelephotoIida";
c2Photo.threeDLayer = true;
c2Photo.motionBlur = true;
// Shift left slightly so the Iida players (originally x=55%..85% of image) sit heroically in center-right (x=900..1700)!
animProp(c2Photo.property("Position"), [0.0, 5.80], [[W * 0.5 - 40, H * 0.5 + 30, 80], [W * 0.5 - 175, H * 0.5 + 65, -20]], 30, 30);
animProp(c2Photo.property("Scale"),    [0.0, 5.80], [[114, 114, 100], [134, 134, 100]], 30, 30);

// (Top header strip removed per QA title-safe audit: preserves clean full-bleed red stadium backdrop & zero top-edge clip)

// Left dramatic slanted Indigo shade wing (creates razor-crisp left typography stage without hiding Iida players!)
var c2ShadeL = addSlantPoly(cut2, "C2_LeftIndigoStage", 1180, 1650, 440, COL_INDIGO_DEEP, null, 0, true, null, [185, H * 0.5, -18]);
c2ShadeL.property("Opacity").setValue(88);
addSoftShadow(c2ShadeL, 125, 28, 55, 120, [0.01, 0.02, 0.08]);
animProp(c2ShadeL.property("Position"), [0.0, 0.55, 5.80], [[-380, H * 0.5, -18], [170, H * 0.5, -18], [135, H * 0.5, -18]], 88, 16);

// Twin diagonal energy accents along the photo split edge (Crimson + Iida Emerald!)
var c2SeamRed = addSlantPoly(cut2, "C2_SeamRed", 22, 1650, 440, COL_RED, null, 0, true, null, [780, H * 0.5, -24]);
animProp(c2SeamRed.property("Position"), [0.0, 0.55, 5.80], [[215, H * 0.5, -24], [765, H * 0.5, -24], [730, H * 0.5, -24]], 88, 16);

var c2SeamGrn = addSlantPoly(cut2, "C2_SeamEmerald", 10, 1650, 440, COL_CVN_GREEN, null, 0, true, null, [804, H * 0.5, -24]);
animProp(c2SeamGrn.property("Position"), [0.0, 0.55, 5.80], [[239, H * 0.5, -24], [789, H * 0.5, -24], [754, H * 0.5, -24]], 88, 16);

// LEFT STAGE TYPOGRAPHY (x=150..690 strictly inside 90% title safe & generous clearance from crimson diagonal seam!)
var c2CopyRig = cut2.layers.addNull();
c2CopyRig.name = "C2_Copy_Rig";
c2CopyRig.threeDLayer = true;
c2CopyRig.property("Anchor Point").setValue([0, 0, 0]);
c2CopyRig.property("Position").setValue([408, 430, -48]);

// Tag badge: "PRIDE OF IIDA"
var c2Pride = addFlipBadge3D(cut2, "C2_PrideTag", 350, 60, COL_CVN_GREEN, COL_CVN_GREEN_D, "PRIDE OF IIDA", FONT_EN_ITAL, 33, COL_WHITE, [-55, -210, -10], c2CopyRig, false);
animProp(c2Pride.rig.property("X Rotation"), [0.16, 0.68], [-88, 0], 88, 16);

// Line 1: "一丸となって押し込む" (crisp smaller lead-in)
var c2L0 = addKineticText(cut2, "C2_Txt_Lead", "一丸となって押し込む", FONT_JP_BOLD, 42, [0.78, 0.87, 1.0], {
    is3D: true, italic: true, tracking: 20, parent: c2CopyRig, pos: [-30, -118, -8]
});
animProp(c2L0.property("Position"), [0.24, 0.78], [[-520, -118, -8], [-30, -118, -8]], 88, 16);

// Line 2 Hero: "熱きスクラム"
var c2L1 = addKineticText(cut2, "C2_Txt_Scrum", "熱きスクラム", FONT_JP_BLACK, 94, COL_WHITE, {
    is3D: true, italic: true, tracking: 14, parent: c2CopyRig, pos: [-12, -18, -12]
});
addSoftShadow(c2L1, 115, 16, 26, 145, [0.01, 0.02, 0.08]);
addLightSweep(c2L1, 0.90, 2.00, 120, 68, -18);
animProp(c2L1.property("Position"), [0.34, 0.88], [[-650, -18, -12], [-12, -18, -12]], 90, 14);

// Crimson underline slash
var c2USlash = addSlantPoly(cut2, "C2_ScrumSlash", 520, 14, 4, COL_RED_BRIGHT, null, 0, true, c2CopyRig, [-22, 52, -8]);
animProp(c2USlash.property("Scale"), [0.55, 1.02], [[0, 100, 100], [100, 100, 100]], 88, 16);

// Line 3 Hero: "魂のタックル！"
var c2L2 = addKineticText(cut2, "C2_Txt_Tackle", "魂のタックル！", FONT_JP_BLACK, 82, COL_WHITE, {
    is3D: true, italic: true, tracking: 12, parent: c2CopyRig, pos: [-6, 126, -12]
});
addSoftShadow(c2L2, 115, 16, 26, 145, [0.01, 0.02, 0.08]);
animProp(c2L2.property("Position"), [0.78, 1.34], [[-620, 126, -12], [-6, 126, -12]], 90, 14);
setSubtreeInOut(cut2, c2CopyRig, 0.14, 6.2, 0.06);

// BEAT 2 BOTTOM 3D ORIGAMI CHEER RIBBON (t=2.55s..5.80s, strictly inside 90% title-safe!)
var c2CheerRig = cut2.layers.addNull();
c2CheerRig.name = "C2_CheerBanner_Rig";
c2CheerRig.threeDLayer = true;
c2CheerRig.property("Anchor Point").setValue([0, 0, 0]);
c2CheerRig.property("Position").setValue([W * 0.5, 850, -58]);

var c2CheerRib = addOrigamiRibbon3D(cut2, "C2_CheerRibbon", 2280, 168, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [0, 0, 12], c2CheerRig);
addLightSweep(c2CheerRib.face, 3.15, 4.45, 150, 50, -20);

var c2LocBadge = addFlipBadge3D(cut2, "C2_LocalBadge", 410, 106, COL_RED, COL_RED_DEEP, "地元・飯田から", FONT_JP_BLACK, 50, COL_WHITE, [-470, 2, -16], c2CheerRig, true);
animProp(c2LocBadge.rig.property("X Rotation"), [2.62, 3.16], [-88, 0], 88, 16);

var c2CheerTxt = addKineticText(cut2, "C2_Txt_CheerMain", "熱い声援を送りましょう！", FONT_JP_BLACK, 78, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 16, parent: c2CheerRig, pos: [210, 4, -16]
});
addSoftShadow(c2CheerTxt, 75, 12, 20, 145, [0.04, 0.08, 0.22]);

animProp(c2CheerRig.property("X Rotation"), [2.52, 3.08], [86, 0], 88, 16);
animProp(c2CheerRig.property("Position"),   [2.52, 3.08, 5.80], [[W * 0.5, 1025, 150], [W * 0.5, 850, -58], [W * 0.5 - 15, 850, -68]], 88, 16);
setSubtreeInOut(cut2, c2CheerRig, 2.50, 6.2, 0.06);

addShutterFlash(cut2, "C2_OpenFlash", 0.08, 45, 6.2);
addSpeedStreaks(cut2, "C2", 2.58, 0.42, COL_RED, COL_CVN_GREEN, -290);


// ============================================================================
// 4. CUT 3 (11.60s - 20.40s / 8.80s = 264f):
//    J SPORTS OFFICIAL DNA MATCHUP SPLIT + DEEP INDIGO PHOTO BACKDROP + 3D ORIGAMI LOWER-THIRD
//    - 0.00s..3.25s (11.60s..14.85s): Full-screen diagonal split clash!
//      Left Deep-Indigo (layered over photo_indigo_duotone_1920.png!) "飯田高校（長野県代表）"
//      vs Right Satin-White "松山聖陵（愛媛県代表）" sliced by blazing Crimson Seam + "1回戦" & "VS"!
//    - 3.25s..8.80s (14.85s..20.40s): Matchup lifts cleanly to upper arena (y=300) while the
//      signature multi-piece 3D Origami Lower-Third unfolds below:
//      Crimson 3D-Flip "12.28 月曜/MON" + Satin-White "KICK OFF 午前10:55" +
//      "J SPORTS 4 で生中継！" + Deep Indigo "LIVE BROADCAST" arch ribbon!
// ============================================================================
var cut3 = proj.items.addComp("CUT03_Matchup_LiveOrigami", W, H, 1.0, 9.2, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

cut3.layers.addSolid(COL_OFFWHITE, "C3_BG_White", W, H, 1.0, 9.2);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 0.60, 3.20, 3.90, 8.80], [-14, -3, 3, -4, 4], 80, 26);
animProp(cam3.rig.property("X Rotation"), [0.0, 3.15, 3.90, 8.80], [3, 1, -3, 1], 78, 28);
animProp(cam3.cam.property("Position"),   [0.0, 0.55, 3.15, 3.85, 8.80], [[0, 0, -2300], [0, 0, -2030], [0, 0, -1960], [0, 0, -2080], [0, 0, -1970]], 82, 24);

// Left Split Field (Deep Indigo solid base + Deep-Indigo Duotone Scrum Photo masked diagonally!)
var c3LeftField = addSlantPoly(cut3, "C3_SplitField_Indigo", 1850, 1950, 520, COL_INDIGO_DEEP, null, 0, true, null, [175, H * 0.5, 220]);
addSoftShadow(c3LeftField, 115, 24, 45, 135, [0.03, 0.06, 0.16]);
animProp(c3LeftField.property("Position"), [0.0, 0.45, 3.20, 3.80], [[-500, H * 0.5, 220], [175, H * 0.5, 220], [175, H * 0.5, 220], [45, H * 0.5, 220]], 86, 20);

// Dramatic Deep-Indigo Duotone Scrum Photo riding seamlessly inside the left diagonal field!
var c3PhotoDuo = cut3.layers.add(photoIndigoItem);
c3PhotoDuo.name = "C3_LeftPhoto_IndigoDuotone";
c3PhotoDuo.threeDLayer = true;
c3PhotoDuo.parent = c3LeftField;
c3PhotoDuo.property("Position").setValue([120, 0, -4]);
c3PhotoDuo.property("Scale").setValue([118, 118, 100]);
c3PhotoDuo.property("Opacity").setValue(82);
// Mask strictly aligned to the right diagonal edge of c3LeftField so it NEVER leaks onto white side!
addPolyMask(c3PhotoDuo, "LeftDiagonalClip", [
    [-200, -150],
    [1365, -150],
    [1015, H + 150],
    [-200, H + 150]
], 0);

// Giant parallax background typography on right white field
var c3BgR = addKineticText(cut3, "C3_BG_WordR", "ROUND 1", FONT_EN_HEAVY, 340, COL_ICE_SHADOW, {
    is3D: true, italic: true, tracking: 28, pos: [1520, 800, 420]
});
c3BgR.property("Opacity").setValue(58);
animProp(c3BgR.property("Position"), [0.0, 8.80], [[1620, 800, 420], [1380, 800, 380]], 15, 15);

// Central blazing Crimson Diagonal Origami Seam (shifts smoothly left in sync with LeftField)
var c3Seam = addSlantPoly(cut3, "C3_CrimsonSeam", 42, 1950, 520, COL_RED, null, 0, true, null, [W * 0.5 - 24, H * 0.5, 150]);
addSoftShadow(c3Seam, 95, 14, 24, 145, [0.04, 0.06, 0.16]);
animProp(c3Seam.property("Scale"),    [0.08, 0.50], [[100, 0, 100], [100, 100, 100]], 88, 16);
animProp(c3Seam.property("Position"), [0.0, 3.20, 3.80], [[W * 0.5 - 24, H * 0.5, 150], [W * 0.5 - 24, H * 0.5, 150], [W * 0.5 - 154, H * 0.5, 150]], 86, 20);

// MATCHUP MASTER RIG (lifts cleanly to y=300 at t=3.20s)
var c3MatchRig = cut3.layers.addNull();
c3MatchRig.name = "C3_Matchup_Rig";
c3MatchRig.threeDLayer = true;
c3MatchRig.property("Anchor Point").setValue([0, 0, 0]);
c3MatchRig.property("Position").setValue([W * 0.5 - 12, 515, -35]);
animProp(c3MatchRig.property("Position"), [0.0, 3.20, 3.80], [[W * 0.5 - 12, 515, -35], [W * 0.5 - 12, 515, -35], [W * 0.5 - 40, 300, -20]], 86, 18);
animProp(c3MatchRig.property("Scale"),    [0.0, 3.20, 3.80], [[100, 100, 100], [100, 100, 100], [88, 88, 100]], 86, 18);

// Left Team: 飯田高校（長野県代表）
var c3IidaRig = cut3.layers.addNull();
c3IidaRig.name = "C3_Team_Iida_Rig";
c3IidaRig.threeDLayer = true;
c3IidaRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3IidaRig, c3MatchRig, [-490, 0, 0]);

var c3IidaMain = addKineticText(cut3, "C3_Txt_Iida", "飯田高校", FONT_JP_BLACK, 148, COL_WHITE, {
    is3D: true, italic: true, tracking: 22, parent: c3IidaRig, pos: [0, -18, -8]
});
addSoftShadow(c3IidaMain, 125, 16, 28, 145, [0.01, 0.02, 0.08]);
addSlantPoly(cut3, "C3_IidaAccentLine", 560, 14, 4, COL_CVN_GREEN, null, 0, true, c3IidaRig, [-10, 74, -4]);
addKineticText(cut3, "C3_Txt_IidaPref", "長野県代表", FONT_JP_BOLD, 46, [0.85, 0.92, 1.0], {
    is3D: true, italic: true, tracking: 42, parent: c3IidaRig, pos: [-20, 118, -8]
});
animProp(c3IidaRig.property("Position"), [0.10, 0.58], [[-1280, 0, -280], [-490, 0, 0]], 90, 14);

// Right Team: 松山聖陵（愛媛県代表）
var c3MatsuRig = cut3.layers.addNull();
c3MatsuRig.name = "C3_Team_Matsu_Rig";
c3MatsuRig.threeDLayer = true;
c3MatsuRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3MatsuRig, c3MatchRig, [515, 0, 0]);

var c3MatsuMain = addKineticText(cut3, "C3_Txt_Matsu", "松山聖陵", FONT_JP_BLACK, 148, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 22, parent: c3MatsuRig, pos: [0, -18, -8]
});
addSoftShadow(c3MatsuMain, 75, 14, 24, 145, [0.04, 0.08, 0.22]);
addSlantPoly(cut3, "C3_MatsuAccentLine", 560, 12, 4, COL_INDIGO_MID, null, 0, true, c3MatsuRig, [10, 74, -4]);
addKineticText(cut3, "C3_Txt_MatsuPref", "愛媛県代表", FONT_JP_BOLD, 46, COL_SLATE_DARK, {
    is3D: true, italic: true, tracking: 42, parent: c3MatsuRig, pos: [20, 118, -8]
});
animProp(c3MatsuRig.property("Position"), [0.14, 0.62, 3.20, 3.80], [[1290, 0, -280], [515, 0, 0], [515, 0, 0], [565, 0, 0]], 90, 14);

// Center X-Axis 3D Flip "VS" Crimson Tile + "1回戦" Top Tag
var c3VsBadge = addFlipBadge3D(cut3, "C3_VS_Tile", 186, 134, COL_RED, COL_RED_DEEP, "VS", FONT_EN_ITAL, 82, COL_WHITE, [0, -4, -22], c3MatchRig, false);
addLightSweep(c3VsBadge.front, 0.65, 1.60, 95, 70, -20);
animProp(c3VsBadge.rig.property("X Rotation"), [0.22, 0.66], [-90, 0], 88, 16);
animProp(c3VsBadge.rig.property("Scale"),      [0.22, 0.60, 0.72], [[50, 50, 100], [112, 112, 100], [100, 100, 100]], 86, 20);

var c3R1Badge = addFlipBadge3D(cut3, "C3_Round1_Tile", 240, 68, COL_INDIGO_DEEP, COL_INDIGO_MID, "1回戦", FONT_JP_BLACK, 42, COL_WHITE, [22, -138, -22], c3MatchRig, true);
animProp(c3R1Badge.rig.property("X Rotation"), [0.30, 0.72], [-88, 0], 88, 16);
addSpeedStreaks(cut3, "C3_Clash", 0.42, 0.45, COL_RED_BRIGHT, COL_WHITE, -320);

// MULTI-LAYER 3D ORIGAMI LOWER-THIRD (t=3.32s..8.80s, synced to SE4 RibbonSnap @ 14.95s = cut3 t=3.35s!)
var c3LowRig = cut3.layers.addNull();
c3LowRig.name = "C3_OrigamiLowerThird_Rig";
c3LowRig.threeDLayer = true;
c3LowRig.property("Anchor Point").setValue([0, 0, 0]);
c3LowRig.property("Position").setValue([W * 0.5, 755, -35]);

var c3TailInd = addOrigamiRibbon3D(cut3, "C3_LT_TailIndigo", 1050, 96, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-720, 128, 30], c3LowRig);
animProp(c3TailInd.rig.property("Position"), [3.34, 3.88], [[-1550, 160, 80], [-720, 128, 30]], 88, 16);

var c3ArchR = addOrigamiRibbon3D(cut3, "C3_LT_ArchRight", 1180, 92, COL_INDIGO_MID, COL_INDIGO_DEEP, null, [560, -124, 22], c3LowRig);
animProp(c3ArchR.rig.property("Position"), [3.40, 3.96], [[1550, -150, 80], [560, -124, 22]], 88, 16);
addKineticText(cut3, "C3_Txt_LiveTag", "LIVE BROADCAST", FONT_EN_ITAL, 36, COL_WHITE, {
    is3D: true, italic: false, tracking: 60, parent: c3ArchR.rig, pos: [-260, 2, -8]
});

var c3WhiteRibbon = addOrigamiRibbon3D(cut3, "C3_LT_WhiteRibbon", 1640, 212, COL_WHITE, COL_ICE_SHADOW, null, [40, 0, 0], c3LowRig);
addLightSweep(c3WhiteRibbon.face, 4.30, 5.80, 165, 48, -20);
animProp(c3WhiteRibbon.rig.property("X Rotation"), [3.32, 3.90], [86, 0], 88, 16);
animProp(c3WhiteRibbon.rig.property("Position"),   [3.32, 3.90], [[40, 140, 160], [40, 0, 0]], 88, 16);

var c3TimeRig = cut3.layers.addNull();
c3TimeRig.name = "C3_TimeText_Rig";
c3TimeRig.threeDLayer = true;
c3TimeRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3TimeRig, c3LowRig, [-175, 0, -18]);
addKineticText(cut3, "C3_Txt_KickLabel", "KICK OFF", FONT_EN_ITAL, 36, COL_RED, {
    is3D: true, italic: false, tracking: 45, parent: c3TimeRig, pos: [-105, -56, 0]
});
addKineticText(cut3, "C3_Txt_KickTime", "午前10:55", FONT_JP_BLACK, 82, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 14, parent: c3TimeRig, pos: [10, 20, 0]
});
animProp(c3TimeRig.property("Position"), [3.48, 4.00], [[-320, 0, -18], [-175, 0, -18]], 88, 16);

addSlantPoly(cut3, "C3_LT_Divider", 10, 148, 20, COL_RED, null, 0, true, c3LowRig, [122, 0, -12]);

var c3JsRig = cut3.layers.addNull();
c3JsRig.name = "C3_JSports4_Block_Rig";
c3JsRig.threeDLayer = true;
c3JsRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3JsRig, c3LowRig, [455, -28, -22]);
addJSports4Homage(cut3, "C3_JS4", 92, [0, 0, 0], c3JsRig, false);
addKineticText(cut3, "C3_Txt_LiveJP", "で生中継！", FONT_JP_BLACK, 54, COL_RED, {
    is3D: true, italic: true, tracking: 24, parent: c3JsRig, pos: [28, 76, -4]
});
animProp(c3JsRig.property("Position"),   [3.52, 4.08], [[680, -28, -140], [455, -28, -22]], 88, 16);
animProp(c3JsRig.property("Y Rotation"), [3.52, 4.08], [-42, 0], 88, 16);

var c3DateRig = cut3.layers.addNull();
c3DateRig.name = "C3_DateFlip_Rig";
c3DateRig.threeDLayer = true;
c3DateRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3DateRig, c3LowRig, [-625, -14, -36]);

var c3DateBase = addFlipBadge3D(cut3, "C3_DateTile", 320, 236, COL_RED, COL_RED_DEEP, null, FONT_EN_ITAL, 10, COL_WHITE, [0, 0, 0], c3DateRig, false);
addLightSweep(c3DateBase.front, 3.90, 5.10, 110, 68, -20);
addKineticText(cut3, "C3_Txt_DateNum", "12.28", FONT_EN_ITAL, 100, COL_WHITE, {
    is3D: true, italic: false, tracking: 6, parent: c3DateRig, pos: [4, -22, -14]
});
addKineticText(cut3, "C3_Txt_DateDay", "月曜 / MON", FONT_JP_BLACK, 38, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c3DateRig, pos: [-8, 62, -14]
});
animProp(c3DateRig.property("X Rotation"), [3.38, 3.96], [-90, 0], 88, 16);
animProp(c3DateRig.property("Y Rotation"), [3.38, 4.00], [32, -5], 86, 18);

setSubtreeInOut(cut3, c3LowRig, 3.30, 9.2, 0.06);
addSpeedStreaks(cut3, "C3_Reveal", 3.36, 0.42, COL_RED, COL_INDIGO_MID, -300);


// ============================================================================
// 5. CUT 4 (20.40s - 26.80s / 6.40s = 192f):
//    PURE WHITE STUDIO x SLANTED 3D PHOTO WINDOW x HIGH-IMPACT PHONE CTA (0800-800-2794)
//    - ZERO course/pricing/STB/Web/QR/congestion copy!
//    - Right background: Slanted 3D Origami Photo Panel (subtle soft opacity & crimson edge)
//      keeping the rugby energy alive while preserving 100% phone number legibility!
//    - Row 1 (y=192): [J SPORTS 4 homage] + "をご希望の方は"
//    - Row 2 (y=396): Full-bleed Crimson 3D Origami Slash + "今すぐお電話ください！"
//    - Row 3 (y=655): Unfolding White-Satin x CVN-Green 3D Origami Shelf + FreeAccess 0800-800-2794
//    - Row 4 (y=882): Deep Indigo Slant Banner + "ご自宅のテレビで、飯田高校を応援しよう！"
// ============================================================================
var cut4 = proj.items.addComp("CUT04_CallCTA_PhotoOrigami", W, H, 1.0, 6.8, FPS);
cut4.parentFolder = fCuts;
cut4.motionBlur = true;
cut4.shutterAngle = 180;

cut4.layers.addSolid(COL_OFFWHITE, "C4_BG_PureWhite", W, H, 1.0, 6.8);

var cam4 = add3DCameraRig(cut4, "Cut4");
animProp(cam4.rig.property("Y Rotation"), [0.0, 0.70, 6.40], [10, -2, 3], 82, 24);
animProp(cam4.rig.property("X Rotation"), [0.0, 0.70, 6.40], [-3, 1, -1], 80, 24);
animProp(cam4.cam.property("Position"),   [0.0, 0.60, 6.40], [[0, 0, -2260], [0, 0, -2030], [0, 0, -1940]], 84, 22);

// Slanted 3D Photo Accent Window on far right (soft blended so CTA text/phone stay ultra-clean!)
var c4PhotoWin = cut4.layers.add(photoPlateItem);
c4PhotoWin.name = "C4_RightSlant_PhotoAccent";
c4PhotoWin.threeDLayer = true;
c4PhotoWin.motionBlur = true;
c4PhotoWin.property("Opacity").setValue(24);
addPolyMask(c4PhotoWin, "RightPhotoSlant", [
    [1220, -40],
    [2060, -40],
    [1820, H + 40],
    [960, H + 40]
], 12);
animProp(c4PhotoWin.property("Position"), [0.0, 6.40], [[W * 0.5 + 140, H * 0.5, 220], [W * 0.5 + 60, H * 0.5, 190]], 20, 20);
animProp(c4PhotoWin.property("Scale"),    [0.0, 6.40], [[114, 114, 100], [122, 122, 100]], 20, 20);

// Giant subtle counter-sliding watermark on pure white studio
var c4BgTxt = addKineticText(cut4, "C4_BG_CallNow", "CALL NOW", FONT_EN_HEAVY, 380, COL_ICE_SHADOW, {
    is3D: true, italic: true, tracking: 38, pos: [W * 0.45, H * 0.50, 520]
});
c4BgTxt.property("Opacity").setValue(46);
animProp(c4BgTxt.property("Position"), [0.0, 6.40], [[W * 0.58, H * 0.50, 520], [W * 0.34, H * 0.50, 480]], 18, 18);

// Edge-breaking asymmetric 3D Origami Ribbons (top-left Deep Indigo + bottom-right CVN Green)
var c4RibTop = addOrigamiRibbon3D(cut4, "C4_Ribbon_TopLeft", 1550, 112, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [220, 68, 90], null);
c4RibTop.rig.property("Z Rotation").setValue(-9);
animProp(c4RibTop.rig.property("Position"), [0.0, 0.58, 6.40], [[-760, 58, 90], [210, 66, 70], [310, 64, 60]], 88, 16);

var c4RibBot = addOrigamiRibbon3D(cut4, "C4_Ribbon_BotRight", 1680, 108, COL_CVN_GREEN, COL_CVN_GREEN_D, COL_INDIGO_DEEP, [1560, 1010, 80], null);
c4RibBot.rig.property("Z Rotation").setValue(-9);
animProp(c4RibBot.rig.property("Position"), [0.05, 0.68, 6.40], [[2460, 1030, 80], [1560, 1005, 60], [1440, 1000, 50]], 88, 16);

// ROW 1 (y=196): [J SPORTS 4 homage] + "をご希望の方は"
var c4TopRig = cut4.layers.addNull();
c4TopRig.name = "C4_TopRow_Rig";
c4TopRig.threeDLayer = true;
c4TopRig.property("Anchor Point").setValue([0, 0, 0]);
c4TopRig.property("Position").setValue([W * 0.5, 196, -25]);
addJSports4Homage(cut4, "C4_JS4", 106, [-365, 0, 0], c4TopRig, false);
addKineticText(cut4, "C4_Txt_Request", "をご希望の方は", FONT_JP_BLACK, 74, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 18, parent: c4TopRig, pos: [215, 4, -6]
});
animProp(c4TopRig.property("Position"),   [0.06, 0.56], [[W * 0.5, 120, -340], [W * 0.5, 196, -25]], 88, 16);
animProp(c4TopRig.property("X Rotation"), [0.06, 0.56], [-65, 0], 88, 16);

// ROW 2 (y=396): Giant Crimson Kinetic Ribbon-Slash + "今すぐお電話ください！"
var c4CtaRig = cut4.layers.addNull();
c4CtaRig.name = "C4_MainCTA_Rig";
c4CtaRig.threeDLayer = true;
c4CtaRig.property("Anchor Point").setValue([0, 0, 0]);
c4CtaRig.property("Position").setValue([W * 0.5, 396, -40]);

var c4CtaRib = addOrigamiRibbon3D(cut4, "C4_CTA_SlashRibbon", 2250, 166, COL_RED, COL_RED_DEEP, COL_WHITE, [0, 0, 12], c4CtaRig);
addLightSweep(c4CtaRib.face, 1.00, 2.25, 145, 62, -20);
animProp(c4CtaRib.rig.property("Position"), [0.26, 0.80], [[-2200, 0, 12], [0, 0, 12]], 88, 16);

var c4CtaTxt = addKineticText(cut4, "C4_Txt_CallNow", "今すぐお電話ください！", FONT_JP_BLACK, 114, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c4CtaRig, pos: [8, 4, -14]
});
addSoftShadow(c4CtaTxt, 105, 12, 22, 145, [0.32, 0.0, 0.03]);
animProp(c4CtaTxt.property("Position"), [0.34, 0.84], [[480, 4, -14], [8, 4, -14]], 90, 14);
animProp(c4CtaTxt.property("Scale"),    [0.34, 0.78, 0.92], [[85, 85, 100], [104, 104, 100], [100, 100, 100]], 86, 20);

// ROW 3 (y=655): Full-bleed White-Satin Origami Ribbon + Indigo Wing + FreeAccess 0800-800-2794 Vector Logo
var c4FaRig = cut4.layers.addNull();
c4FaRig.name = "C4_FreeAccess_Rig";
c4FaRig.threeDLayer = true;
c4FaRig.property("Anchor Point").setValue([0, 0, 0]);
c4FaRig.property("Position").setValue([W * 0.5, 655, -30]);

var c4FaWingL = addOrigamiRibbon3D(cut4, "C4_FA_IndigoWingL", 680, 114, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-920, -90, 22], c4FaRig);
var c4FaShelf = addOrigamiRibbon3D(cut4, "C4_FA_OrigamiShelf", 2320, 206, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [90, 0, 10], c4FaRig);
addLightSweep(c4FaShelf.face, 1.85, 3.20, 145, 42, -20);

var c4FaLogo = cut4.layers.add(pcFa);
c4FaLogo.name = "C4_FreeAccess_Vector";
c4FaLogo.threeDLayer = true;
c4FaLogo.collapseTransformation = false;
c4FaLogo.motionBlur = true;
attachToParent(c4FaLogo, c4FaRig, [-3, 6, -16]);
animProp(c4FaLogo.property("Scale"), [0.95, 1.48, 3.30, 3.60, 3.90], [[82, 82, 100], [92, 92, 100], [92, 92, 100], [96, 96, 100], [92, 92, 100]], 82, 22);

animProp(c4FaRig.property("X Rotation"), [0.80, 1.38], [86, 0], 88, 16);
animProp(c4FaRig.property("Position"),   [0.80, 1.38], [[W * 0.5, 780, 150], [W * 0.5, 655, -30]], 88, 16);
setSubtreeInOut(cut4, c4FaRig, 0.78, 6.8, 0.08);

// ROW 4 (y=868): Deep Indigo Slanted Sub-Banner (synced to "ご自宅のテレビで応援しよう！" @ ~2.7s)
var c4BotRig = cut4.layers.addNull();
c4BotRig.name = "C4_CheerTV_Rig";
c4BotRig.threeDLayer = true;
c4BotRig.property("Anchor Point").setValue([0, 0, 0]);
c4BotRig.property("Position").setValue([W * 0.5, 868, -32]);

var c4BotBar = addSlantPoly(cut4, "C4_TVBar", 1280, 86, 22, COL_INDIGO_DEEP, null, 0, true, c4BotRig, [0, 0, 0]);
addSoftShadow(c4BotBar, 90, 14, 24, 145, [0.04, 0.07, 0.18]);
addSlantPoly(cut4, "C4_TVBar_RedTip", 26, 86, 22, COL_RED, null, 0, true, c4BotRig, [-640, 0, -4]);
addSlantPoly(cut4, "C4_TVBar_GrnTip", 26, 86, 22, COL_CVN_GREEN, null, 0, true, c4BotRig, [640, 0, -4]);
addKineticText(cut4, "C4_Txt_TVCheer", "ご自宅のテレビで、飯田高校を応援しよう！", FONT_JP_BLACK, 48, COL_WHITE, {
    is3D: true, italic: true, tracking: 18, parent: c4BotRig, pos: [4, 2, -10]
});
animProp(c4BotRig.property("Position"), [2.55, 3.12], [[W * 0.5 + 880, 868, -32], [W * 0.5, 868, -32]], 88, 16);
setSubtreeInOut(cut4, c4BotRig, 2.52, 6.8, 0.08);

addSpeedStreaks(cut4, "C4", 0.30, 0.42, COL_RED, COL_CVN_GREEN, -280);


// ============================================================================
// 6. CUT 5 (26.80s - 30.00s / 3.20s = 96f):
//    Pure White Background Centered Complete Hold: [cvn Logo] + [FreeAccess 0800-800-2794] ONLY
//    - Settles crisply by t=0.40s -> 2.80s (84f) rock-solid static hold matching Post 10f Hold!
// ============================================================================
var cut5 = proj.items.addComp("CUT05_Closing_CVN", W, H, 1.0, 4.2, FPS);
cut5.parentFolder = fCuts;

cut5.layers.addSolid(COL_WHITE, "C5_BG_PureWhite", W, H, 1.0, 4.2);

var c5Cvn = cut5.layers.add(pcCvn);
c5Cvn.name = "CVN_MainColor_Logo";
c5Cvn.collapseTransformation = true;
c5Cvn.property("Position").setValue([W * 0.5 - 4.3, 405]);
animProp(c5Cvn.property("Scale"),   [0.00, 0.36], [[94.0, 94.0], [100.14, 100.14]], 84, 18);
animProp(c5Cvn.property("Opacity"), [0.00, 0.26], [0, 100], 60, 30);

var c5Fa = cut5.layers.add(pcFa);
c5Fa.name = "FreeAccess_0800_Logo";
c5Fa.collapseTransformation = true;
c5Fa.property("Position").setValue([W * 0.5 - 2.4, 698]);
animProp(c5Fa.property("Scale"),   [0.06, 0.40], [[77.0, 77.0], [82.06, 82.06]], 84, 18);
animProp(c5Fa.property("Opacity"), [0.06, 0.30], [0, 100], 60, 30);


// ============================================================================
// 7. MAIN 30s CM BODY COMP (30s00f = 900f @ 29.97fps) + 4 INTEGRATED 3D ORIGAMI WIPES
// ============================================================================
var mainComp = proj.items.addComp("CVN_Iida_Rugby_CM_30s", W, H, 1.0, 900 * FD_EXACT, FPS);
var fd = mainComp.frameDuration;
mainComp.duration = 900 * fd;
mainComp.motionBlur = true;
mainComp.shutterAngle = 180;

var lCut1 = mainComp.layers.add(cut1); lCut1.startTime = 0.0;   lCut1.outPoint = 5.80;
var lCut2 = mainComp.layers.add(cut2); lCut2.startTime = 5.80;  lCut2.inPoint = 5.80;  lCut2.outPoint = 11.60;
var lCut3 = mainComp.layers.add(cut3); lCut3.startTime = 11.60; lCut3.inPoint = 11.60; lCut3.outPoint = 20.40;
var lCut4 = mainComp.layers.add(cut4); lCut4.startTime = 20.40; lCut4.inPoint = 20.40; lCut4.outPoint = 26.80;
var lCut5 = mainComp.layers.add(cut5); lCut5.startTime = 26.80; lCut5.inPoint = 26.80; lCut5.outPoint = 900 * fd;

function addOrigamiFullWipe(tCenter, colLead, colMid, colTrail, dirSign, idx) {
    var d = dirSign || 1;
    var p1 = addSlantPoly(mainComp, "OrigamiWipe_A_" + idx, 2500, 1550, 420, colLead, null, 0, true, null, [-1800 * d, H * 0.5, -180]);
    addSoftShadow(p1, 100, 20, 36, 145, [0.02, 0.04, 0.14]);
    p1.inPoint = tCenter - 0.24; p1.outPoint = tCenter + 0.28;
    animProp(p1.property("Position"),   [tCenter - 0.22, tCenter - 0.01, tCenter + 0.24], [[W*0.5 - 2400*d, H*0.5, -180], [W*0.5, H*0.5, -180], [W*0.5 + 2400*d, H*0.5, -180]], 45, 45);
    animProp(p1.property("Y Rotation"), [tCenter - 0.22, tCenter, tCenter + 0.24], [-28*d, 0, 26*d], 45, 45);

    var p2 = addSlantPoly(mainComp, "OrigamiWipe_B_" + idx, 1150, 1550, 420, colMid, null, 0, true, null, [-1600 * d, H * 0.5, -260]);
    p2.inPoint = tCenter - 0.18; p2.outPoint = tCenter + 0.30;
    animProp(p2.property("Position"),   [tCenter - 0.16, tCenter + 0.04, tCenter + 0.26], [[W*0.5 - 2300*d, H*0.5, -260], [W*0.5, H*0.5, -260], [W*0.5 + 2300*d, H*0.5, -260]], 45, 45);

    var p3 = addSlantPoly(mainComp, "OrigamiWipe_C_" + idx, 420, 1550, 420, colTrail, null, 0, true, null, [-1500 * d, H * 0.5, -320]);
    p3.inPoint = tCenter - 0.13; p3.outPoint = tCenter + 0.32;
    animProp(p3.property("Position"),   [tCenter - 0.11, tCenter + 0.08, tCenter + 0.28], [[W*0.5 - 2200*d, H*0.5, -320], [W*0.5, H*0.5, -320], [W*0.5 + 2200*d, H*0.5, -320]], 45, 45);
}

// 4 signature 3D origami full-screen wipes synced to SE2, SE3, SE5, SE6!
addOrigamiFullWipe(5.80,  COL_WHITE,       COL_RED,        COL_CVN_GREEN,  1, 1);
addOrigamiFullWipe(11.60, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED,       -1, 2);
addOrigamiFullWipe(20.40, COL_WHITE,       COL_INDIGO_MID, COL_RED,        1, 3);
addOrigamiFullWipe(26.80, COL_INDIGO_DEEP, COL_WHITE,      COL_CVN_GREEN, -1, 4);

var audioLayer = mainComp.layers.add(masterAudioItem);
audioLayer.name = "Master_Audio_30s_48k24b";
audioLayer.startTime = 0.0;


// ============================================================================
// 8. BROADCAST MASTER WITH PRE/POST 3s LEADERS (36s00f = 1080 frames @ 29.97fps)
//    - Pre   3s (90f):    0..79   (80f) HD Color Bars + 80..89 (10f) CM 1st-Frame (f90) Hold [Silent]
//    - Body 30s (900f):  90..989 (900f) CVN_Iida_Rugby_CM_30s [Master Audio Synced]
//    - Post  3s (90f):  990..999  (10f) CUT05 Logo+FreeAccess Hold + 1000..1079 (80f) HD Color Bars [Silent]
// ============================================================================
var masterComp = proj.items.addComp("CVN_Iida_Rugby_CM_30s_Master36s", W, H, 1.0, 1080 * fd, FPS);
masterComp.duration = 1080 * fd;
masterComp.displayStartTime = 0;
masterComp.motionBlur = true;
masterComp.shutterAngle = 180;

var mPostBars = masterComp.layers.add(colorBarsItem);
mPostBars.name = "Post_ColorBars_80f";
mPostBars.startTime = 0;
mPostBars.inPoint   = 1000 * fd;
mPostBars.outPoint  = 1080 * fd;

var mPostHold = masterComp.layers.add(cut5);
mPostHold.name = "Post_Cut5_LogoHold_10f";
mPostHold.audioEnabled = false;
mPostHold.startTime = 990 * fd - 1.5; // settled static pure-white logo hold frame
mPostHold.inPoint   = 990 * fd;
mPostHold.outPoint  = 1000 * fd;

var mMainBody = masterComp.layers.add(mainComp);
mMainBody.name = "CM_Main_30s_900f";
mMainBody.startTime = 90 * fd;
mMainBody.inPoint   = 90 * fd;
mMainBody.outPoint  = 990 * fd;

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
var aepFile = new File(FINAL_DIR + "/CVN_Iida_Rugby_CM_30s.aep");
proj.save(aepFile);

try { masterComp.openInViewer(); } catch (_e) {}

app.endUndoGroup();

return JSON.stringify({
    ok: true,
    version: "30s_v1_photo_origami_hybrid_master36s",
    aeVersion: app.version,
    mainComp: mainComp.name,
    mainFrames: Math.round(mainComp.duration / fd),
    masterComp: masterComp.name,
    masterFrames: Math.round(masterComp.duration / fd),
    width: masterComp.width,
    height: masterComp.height,
    fps: masterComp.frameRate,
    leaderTimelineFrames: {
        preBars:  [Math.round(mPreBars.inPoint / fd),  Math.round(mPreBars.outPoint / fd)],
        preHold:  [Math.round(mPreHold.inPoint / fd),  Math.round(mPreHold.outPoint / fd)],
        cmBody:   [Math.round(mMainBody.inPoint / fd), Math.round(mMainBody.outPoint / fd)],
        postHold: [Math.round(mPostHold.inPoint / fd), Math.round(mPostHold.outPoint / fd)],
        postBars: [Math.round(mPostBars.inPoint / fd), Math.round(mPostBars.outPoint / fd)]
    },
    numItems: proj.numItems,
    aepSaved: aepFile.exists,
    aepPath: aepFile.fsName,
    effectWarnings: effectLog
});

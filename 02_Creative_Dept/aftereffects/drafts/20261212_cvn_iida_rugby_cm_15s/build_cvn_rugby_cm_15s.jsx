// ============================================================================
// CVN 飯田高校 全国高校ラグビー出場「J SPORTS 4 生中継告知」15秒TVCM (v1)
// Reference DNA: J SPORTS Official "12月のオススメ番組"
//   - Clean High-Contrast Tricolor: Pure White x Royal Indigo/Deep Navy x Crimson Red
//   - Unified ~15-deg Forward Kinetic Skew across 3D Origami Ribbons & Typography
//   - Zero Boxed-Infographic Feel: Edge-Breaking 3D Origami Ribbons, Asymmetric Layering,
//     Foreground Lens-Pass Parallax, X-Axis 3D Flip Badges, Integrated Full-Screen Origami Wipes
//   - Strict Spec: 15.00s Body (450f) + Pre/Post 3s Leaders (21.00s = 630f @ 29.97fps)
//   - Zero course/pricing/Web/QR/congestion copy; J SPORTS 4 homage typography only
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// ============================================================================

app.beginUndoGroup("Build CVN Iida Rugby 15s Origami Motion CM");

var BASE_DIR  = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261212_cvn_iida_rugby_cm_15s";
var FINAL_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261212_cvn_iida_rugby_cm_15s";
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

// J SPORTS Official Reference Tricolor + Depth Shades (0..1 RGB)
var COL_WHITE       = [1.000, 1.000, 1.000]; // #FFFFFF Pure White
var COL_OFFWHITE    = [0.955, 0.968, 0.990]; // #F4F7FC Satin Paper White
var COL_ICE_SHADOW  = [0.855, 0.885, 0.945]; // #DAE2F1 Origami Fold Shade
var COL_INDIGO_DEEP = [0.055, 0.095, 0.265]; // #0E1844 Deep Broadcast Navy
var COL_INDIGO_MID  = [0.110, 0.175, 0.455]; // #1C2D74 Royal Indigo (Origami Face)
var COL_INDIGO_LT   = [0.215, 0.300, 0.650]; // #374DA6 Illuminated Indigo Fold
var COL_RED         = [0.902, 0.000, 0.090]; // #E60017 J SPORTS Crimson Red
var COL_RED_BRIGHT  = [1.000, 0.140, 0.210]; // #FF2436 Kinetic Accent Red
var COL_RED_DEEP    = [0.580, 0.000, 0.055]; // #94000E Red Fold Shadow
var COL_SLATE_DARK  = [0.090, 0.120, 0.200]; // #171F33 High-Contrast Dark Ink
var COL_CVN_GREEN   = [0.000, 0.635, 0.388]; // #00A263 CVN Brand Green
var COL_CVN_GREEN_D = [0.000, 0.410, 0.250]; // #006940 CVN Fold Shade

// Verified Fonts on this Windows machine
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
        try { layer.property("Scale").setValue([100, 100]); } catch (e) {}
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

// Create skewed parallelogram (15-deg forward slant by default)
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

// Create kinetic text with optional faux-italic (15-deg broadcast forward slant) & clean centering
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

// Multi-layer 3D Origami Ribbon: main face + angled folded under-flap + crimson/accent edge strip
function addOrigamiRibbon3D(comp, name, w, h, mainCol, foldCol, accentCol, pos3D, parentLayer) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    var sk = h * SKEW_TAN * 0.5;
    // Back folded shadow flap (stepped depth + slight Z offset)
    var fold = addSlantPoly(comp, name + "_FoldBack", w * 0.98, h * 0.86, sk * 0.86, foldCol, null, 0, true, rig, [-28, h * 0.16, 26]);
    // Main satin paper ribbon face
    var face = addSlantPoly(comp, name + "_MainFace", w, h, sk, mainCol, null, 0, true, rig, [0, 0, 0]);
    addSoftShadow(face, 85, 18, 36, 145, [0.04, 0.07, 0.18]);
    // Optional razor-sharp accent edge strip along top or bottom
    var accent = null;
    if (accentCol) {
        var ah = Math.max(10, Math.min(22, h * 0.13));
        accent = addSlantPoly(comp, name + "_AccentEdge", w * 1.01, ah, ah * SKEW_TAN * 0.5, accentCol, null, 0, true, rig, [sk * 0.85, -h * 0.5 + ah * 0.5, -5]);
    }
    return { rig: rig, face: face, fold: fold, accent: accent };
}

// 3D Flip Parallelogram Badge (J SPORTS signature "12" style: crimson slant tile with paper drop shadow)
function addFlipBadge3D(comp, name, w, h, fillCol, foldCol, textStr, fontPS, fontSize, txtCol, pos3D, parentLayer, italicTxt) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    var sk = h * SKEW_TAN * 0.5;
    // Subtle 3D thickness layers (3 steps)
    for (var d = 3; d >= 1; d--) {
        addSlantPoly(comp, name + "_Side" + d, w, h, sk, foldCol, null, 0, true, rig, [0, 0, d * 5]);
    }
    var front = addSlantPoly(comp, name + "_Tile", w, h, sk, fillCol, null, 0, true, rig, [0, 0, 0]);
    addSoftShadow(front, 110, 18, 36, 145, [0.05, 0.08, 0.22]);

    var txt = null;
    if (textStr) {
        txt = addKineticText(comp, name + "_Txt", textStr, fontPS, fontSize, txtCol, {
            is3D: true, italic: (italicTxt !== false), tracking: 16, parent: rig, pos: [0, 2, -8]
        });
    }
    return { rig: rig, front: front, txt: txt };
}

// 3D Camera Orbit Rig (local coords strictly aligned to avoid tilt/roll distortion)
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

// Add dynamic kinetic speed streaks (diagonal 15-deg energy bursts, zero boxy feel)
function addSpeedStreaks(comp, prefix, tBurst, durBurst, colA, colB, zDepth) {
    var specs = [
        { y: 170, h: 12, w: 920,  x0: -900, x1: 2800, col: colA, op: 85, dt: 0.00 },
        { y: 310, h: 6,  w: 1150, x0: 2800, x1: -950, col: colB, op: 70, dt: 0.04 },
        { y: 740, h: 14, w: 1050, x0: -950, x1: 2850, col: colB, op: 80, dt: 0.02 },
        { y: 900, h: 8,  w: 880,  x0: 2750, x1: -850, col: colA, op: 75, dt: 0.06 }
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

// Build signature J SPORTS 4 homage typography (NO official logo; bold italic crimson-accent badge)
function addJSports4Homage(comp, name, scalePct, pos3D, parentLayer, darkBgMode) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer || null, pos3D);

    // Compact slanted crimson "J" block + indigo/white "SPORTS" + slanted crimson "4" tile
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
var masterAudioItem = importAsset("masters/cm_master_audio_15s_48k24b.wav");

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
// 2. CUT 1 (0.00s - 3.30s / 99f):
//    Reference 0:00 + 0:02.5 DNA!
//    - Frame 0 (also used as Pre-10f Hold!) starts with crisp asymmetric diagonal split:
//      Left Deep Indigo origami field + Right Pure White satin space + bold crimson/indigo
//      3D origami ribbons breaking screen edges -> ZERO black start, instant broadcast polish!
//    - 0.05s..0.75s: High-speed 3D camera swoop + foreground lens-pass origami ribbons + streaks
//    - 0.65s..3.30s: Box-free kinetic hero! Crimson 3D-flip slant tile "祝！花園出場" +
//      massive edge-to-edge kinetic "飯田高校" (deep indigo + 3D paper drop shadow) &
//      asymmetric origami ribbons slicing diagonally across the pure white field!
// ============================================================================
var cut1 = proj.items.addComp("CUT01_Hanazono_Iida", W, H, 1.0, 3.6, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

// Clean pure satin-white broadcast studio background
cut1.layers.addSolid(COL_OFFWHITE, "C1_BG_PureWhite", W, H, 1.0, 3.6);

var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.55, 1.35, 3.30], [18, 4, -2, -6], 82, 24);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.60, 3.30], [-6, 1, 2], 80, 25);
animProp(cam1.cam.property("Position"),   [0.0, 0.55, 1.45, 3.30], [[0, 0, -2350], [0, 0, -2060], [0, 0, -2010], [0, 0, -1930]], 84, 22);

// Giant parallax background kinetic typography (moves counter-direction across white canvas)
var c1BgTxt1 = addKineticText(cut1, "C1_BG_Hanazono", "HANAZONO", FONT_EN_HEAVY, 390, COL_ICE_SHADOW, {
    is3D: true, italic: true, tracking: 35, pos: [W * 0.45, 290, 520]
});
c1BgTxt1.property("Opacity").setValue(52);
animProp(c1BgTxt1.property("Position"), [0.0, 3.30], [[W * 0.34, 290, 520], [W * 0.64, 290, 480]], 20, 20);

var c1BgTxt2 = addKineticText(cut1, "C1_BG_Rugby", "106TH RUGBY", FONT_EN_HEAVY, 320, null, {
    is3D: true, italic: true, tracking: 30, strokeCol: COL_ICE_SHADOW, strokeW: 6, pos: [W * 0.56, 830, 460]
});
c1BgTxt2.property("Opacity").setValue(68);
animProp(c1BgTxt2.property("Position"), [0.0, 3.30], [[W * 0.68, 830, 460], [W * 0.36, 830, 420]], 20, 20);

// Reference 0:00 Signature Asymmetric Left Indigo Split Plane (present cleanly at t=0.0, then sweeps back to form left architectural wing)
var c1SplitL = addSlantPoly(cut1, "C1_OrigamiSplit_Left", 1550, 1750, 460, COL_INDIGO_DEEP, null, 0, true, null, [210, H * 0.5, 140]);
addSoftShadow(c1SplitL, 90, 22, 42, 135, [0.03, 0.06, 0.16]);
animProp(c1SplitL.property("Position"),   [0.0, 0.62, 3.30], [[210, H * 0.5, 140], [-480, H * 0.5, 180], [-560, H * 0.5, 180]], 86, 20);
animProp(c1SplitL.property("Y Rotation"), [0.0, 0.65], [14, 0], 84, 20);

// Secondary Royal Indigo folded under-wing that stays dynamically slicing bottom-right edge
var c1WingR = addOrigamiRibbon3D(cut1, "C1_Wing_BotRight", 1800, 175, COL_INDIGO_MID, COL_INDIGO_DEEP, COL_RED, [1520, 960, 80], null);
c1WingR.rig.property("Z Rotation").setValue(-12);
animProp(c1WingR.rig.property("Position"),   [0.0, 0.72, 3.30], [[1680, 995, 80], [1340, 945, 40], [1240, 935, 30]], 86, 18);
animProp(c1WingR.rig.property("Y Rotation"), [0.0, 0.75], [-38, -8], 84, 20);

// Top-right slashing crimson accent ribbon (Z=180 behind left indigo split so zero floating fragment on frame 0!)
var c1TopSlash = addOrigamiRibbon3D(cut1, "C1_Slash_TopRight", 1550, 96, COL_RED, COL_RED_DEEP, COL_WHITE, [1480, 118, 180], null);
c1TopSlash.rig.property("Z Rotation").setValue(-12);
animProp(c1TopSlash.rig.property("Position"), [0.0, 0.68, 3.30], [[1420, 108, 180], [1500, 112, 180], [1600, 110, 180]], 86, 18);

// Opening Kinetic Headline visible & striking from t=0.0 -> pops out as Hero arrives
// Crimson 3D-Flip Slant Badge: 「祝！花園出場」 (J SPORTS "12" style X-axis 3D flip!)
var c1Badge = addFlipBadge3D(cut1, "C1_FlipBadge_Hanazono", 740, 142, COL_RED, COL_RED_DEEP, "祝！花園出場", FONT_JP_BLACK, 86, COL_WHITE, [W * 0.5 - 120, 255, -20], null, true);
addLightSweep(c1Badge.front, 0.78, 1.85, 115, 65, -20);
animProp(c1Badge.rig.property("X Rotation"), [0.18, 0.72], [-88, 0], 88, 16);
animProp(c1Badge.rig.property("Y Rotation"), [0.18, 0.80, 3.30], [28, -4, 4], 84, 22);
animProp(c1Badge.rig.property("Position"),   [0.18, 0.72, 3.30], [[W * 0.5 - 240, 210, -240], [W * 0.5 - 105, 252, -20], [W * 0.5 - 70, 252, -30]], 86, 18);
setSubtreeInOut(cut1, c1Badge.rig, 0.16, 3.6, 0.08);

// Small sharp indigo slant tag beside/below badge: 「全国高校ラグビー 長野県代表」
var c1SubRig = cut1.layers.addNull();
c1SubRig.name = "C1_Sub_Nagano_Rig";
c1SubRig.threeDLayer = true;
c1SubRig.property("Anchor Point").setValue([0, 0, 0]);
c1SubRig.property("Position").setValue([W * 0.5 + 45, 412, -25]);
var c1SubBar = addSlantPoly(cut1, "C1_NaganoBar", 820, 86, 20, COL_INDIGO_DEEP, null, 0, true, c1SubRig, [0, 0, 0]);
addSoftShadow(c1SubBar, 85, 12, 24, 145, [0.04, 0.07, 0.18]);
addSlantPoly(cut1, "C1_NaganoRedTip", 26, 86, 20, COL_RED, null, 0, true, c1SubRig, [-410, 0, -4]);
addKineticText(cut1, "C1_Txt_Nagano", "全国高校ラグビー　長野県代表", FONT_JP_BLACK, 48, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c1SubRig, pos: [6, 2, -10]
});
animProp(c1SubRig.property("Position"), [0.55, 1.05, 3.30], [[W * 0.5 + 480, 412, -25], [W * 0.5 + 35, 412, -25], [W * 0.5 + 10, 412, -35]], 88, 16);
setSubtreeInOut(cut1, c1SubRig, 0.52, 3.6, 0.10);

// HERO TYPOGRAPHY (Zero Box! Huge edge-spanning kinetic 3D layered "飯田高校")
var c1HeroRig = cut1.layers.addNull();
c1HeroRig.name = "C1_Hero_Iida_Rig";
c1HeroRig.threeDLayer = true;
c1HeroRig.property("Anchor Point").setValue([0, 0, 0]);
c1HeroRig.property("Position").setValue([W * 0.5, 650, -40]);

// Dynamic slanted crimson underline slash beneath hero text (breaks across asymmetrically, NOT a box)
var c1HeroSlash = addSlantPoly(cut1, "C1_HeroCrimsonSlash", 1220, 22, 8, COL_RED, null, 0, true, c1HeroRig, [60, 128, 12]);
animProp(c1HeroSlash.property("Scale"), [0.95, 1.38], [[0, 100, 100], [100, 100, 100]], 88, 16);

// 3D stepped indigo extrusion shadow behind "飯田高校"
var c1HeroBack = addKineticText(cut1, "C1_Txt_Iida_Extrude", "飯田高校", FONT_JP_BLACK, 268, COL_INDIGO_LT, {
    is3D: true, italic: true, tracking: 38, parent: c1HeroRig, pos: [14, 14, 26]
});
c1HeroBack.property("Opacity").setValue(45);
var c1HeroMain = addKineticText(cut1, "C1_Txt_Iida_Main", "飯田高校", FONT_JP_BLACK, 268, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 38, strokeCol: COL_WHITE, strokeW: 10, parent: c1HeroRig, pos: [0, 0, -6]
});
addSoftShadow(c1HeroMain, 95, 22, 36, 145, [0.05, 0.09, 0.24]);
addLightSweep(c1HeroMain, 1.30, 2.45, 150, 62, -18);

animProp(c1HeroRig.property("Position"),   [0.72, 1.24, 3.30], [[W * 0.5 - 320, 690, -520], [W * 0.5, 650, -40], [W * 0.5 + 24, 646, -65]], 90, 14);
animProp(c1HeroRig.property("Y Rotation"), [0.72, 1.28, 3.30], [-22, 2, -3], 86, 18);
setSubtreeInOut(cut1, c1HeroRig, 0.70, 3.6, 0.10);

// Foreground lens-pass 3D origami strips (whoosh right across camera lens at t=0.12..0.62!)
var c1Fg1 = addSlantPoly(cut1, "C1_FG_LensPass_Red", 780, 1450, 360, COL_RED, null, 0, true, null, [-1100, H * 0.5, -820]);
c1Fg1.inPoint = 0.08; c1Fg1.outPoint = 0.65;
animProp(c1Fg1.property("Position"), [0.08, 0.58], [[-1100, H * 0.5, -820], [2900, H * 0.5, -820]], 40, 40);

var c1Fg2 = addSlantPoly(cut1, "C1_FG_LensPass_Indigo", 420, 1450, 360, COL_INDIGO_MID, null, 0, true, null, [-1250, H * 0.5, -620]);
c1Fg2.inPoint = 0.16; c1Fg2.outPoint = 0.72;
animProp(c1Fg2.property("Position"), [0.16, 0.66], [[-1250, H * 0.5, -620], [2800, H * 0.5, -620]], 40, 40);

addSpeedStreaks(cut1, "C1", 0.62, 0.42, COL_RED, COL_INDIGO_MID, -260);


// ============================================================================
// 3. CUT 2 (3.30s - 8.90s / 5.60s = 168f):
//    Matchup Card ONLY (NO course/pricing!) + Reference 0:19.6 3D Origami Lower-Third!
//    - 0.00s..2.05s (3.30s..5.35s): Full-screen diagonal split clash!
//      Left Deep Indigo (飯田高校 長野県代表) vs Right Satin White (松山聖陵 愛媛県代表)
//      sliced by a blazing Crimson 3D Origami Slash + X-axis 3D Flip "1回戦" & "VS" tiles!
//    - 2.05s..5.60s (5.35s..8.90s): Matchup lifts cleanly to upper arena while the signature
//      J SPORTS multi-piece 3D Origami Lower-Third unfolds from below:
//      Crimson 3D-Flip "12.28 MON" + Stepped Satin-White Ribbon "午前10:55 キックオフ" +
//      Interlocking Deep-Indigo Arch Ribbon + Right 3D Block "J SPORTS 4 で生中継！"
// ============================================================================
var cut2 = proj.items.addComp("CUT02_Matchup_Origami", W, H, 1.0, 5.9, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

cut2.layers.addSolid(COL_OFFWHITE, "C2_BG_White", W, H, 1.0, 5.9);

var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 0.55, 2.15, 2.75, 5.60], [-14, -3, 3, -4, 4], 80, 26);
animProp(cam2.rig.property("X Rotation"), [0.0, 2.00, 2.75, 5.60], [3, 1, -3, 1], 78, 28);
animProp(cam2.cam.property("Position"),   [0.0, 0.50, 2.10, 2.70, 5.60], [[0, 0, -2300], [0, 0, -2030], [0, 0, -1970], [0, 0, -2080], [0, 0, -1990]], 82, 24);

// Full-screen diagonal split architecture (Left Royal/Deep Indigo field vs Right Satin White field)
// Shifts cleanly left when matchup lifts to y=315 so diagonal seam NEVER touches "松山聖陵" on right!
var c2LeftField = addSlantPoly(cut2, "C2_SplitField_Indigo", 1850, 1950, 520, COL_INDIGO_DEEP, null, 0, true, null, [215, H * 0.5, 220]);
addSoftShadow(c2LeftField, 115, 24, 45, 135, [0.03, 0.06, 0.16]);
animProp(c2LeftField.property("Position"), [0.0, 0.45, 2.02, 2.58], [[-500, H * 0.5, 220], [175, H * 0.5, 220], [175, H * 0.5, 220], [45, H * 0.5, 220]], 86, 20);

// Dramatic angled Royal Indigo secondary origami fold across left side
var c2LeftFold = addSlantPoly(cut2, "C2_SplitFold_Royal", 980, 1950, 520, COL_INDIGO_MID, null, 0, true, null, [-120, H * 0.5, 260]);
c2LeftFold.property("Opacity").setValue(85);
animProp(c2LeftFold.property("Position"), [0.0, 5.60], [[-180, H * 0.5, 260], [-80, H * 0.5, 240]], 20, 20);

// Giant parallax background typography on both sides of the split
var c2BgL = addKineticText(cut2, "C2_BG_WordL", "FIRST", FONT_EN_HEAVY, 360, COL_INDIGO_LT, {
    is3D: true, italic: true, tracking: 30, pos: [440, 250, 420]
});
c2BgL.property("Opacity").setValue(24);
animProp(c2BgL.property("Position"), [0.0, 5.60], [[360, 250, 420], [540, 250, 390]], 15, 15);

var c2BgR = addKineticText(cut2, "C2_BG_WordR", "ROUND", FONT_EN_HEAVY, 360, COL_ICE_SHADOW, {
    is3D: true, italic: true, tracking: 30, pos: [1520, 820, 420]
});
c2BgR.property("Opacity").setValue(58);
animProp(c2BgR.property("Position"), [0.0, 5.60], [[1600, 820, 420], [1400, 820, 390]], 15, 15);

// Central blazing Crimson Diagonal Origami Seam slicing top-to-bottom across the split (synced with LeftField shift!)
var c2Seam = addSlantPoly(cut2, "C2_CrimsonSeam", 42, 1950, 520, COL_RED, null, 0, true, null, [W * 0.5 - 24, H * 0.5, 150]);
addSoftShadow(c2Seam, 95, 14, 24, 145, [0.04, 0.06, 0.16]);
animProp(c2Seam.property("Scale"),    [0.08, 0.50], [[100, 0, 100], [100, 100, 100]], 88, 16);
animProp(c2Seam.property("Position"), [0.0, 2.02, 2.58], [[W * 0.5 - 24, H * 0.5, 150], [W * 0.5 - 24, H * 0.5, 150], [W * 0.5 - 154, H * 0.5, 150]], 86, 20);

// MATCHUP MASTER RIG (lifts smoothly to y=300 at t=2.02s while keeping VS aligned with diagonal seam!)
var c2MatchRig = cut2.layers.addNull();
c2MatchRig.name = "C2_Matchup_Rig";
c2MatchRig.threeDLayer = true;
c2MatchRig.property("Anchor Point").setValue([0, 0, 0]);
c2MatchRig.property("Position").setValue([W * 0.5, 515, -35]);
animProp(c2MatchRig.property("Position"), [0.0, 2.02, 2.58], [[W * 0.5 - 12, 515, -35], [W * 0.5 - 12, 515, -35], [W * 0.5 - 40, 300, -20]], 86, 18);
animProp(c2MatchRig.property("Scale"),    [0.0, 2.02, 2.58], [[100, 100, 100], [100, 100, 100], [88, 88, 100]], 86, 18);

// Left Team: 飯田高校（長野県代表） - Pure White Kinetic Typography over Deep Indigo (ZERO box!)
var c2IidaRig = cut2.layers.addNull();
c2IidaRig.name = "C2_Team_Iida_Rig";
c2IidaRig.threeDLayer = true;
c2IidaRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2IidaRig, c2MatchRig, [-490, 0, 0]);

var c2IidaMain = addKineticText(cut2, "C2_Txt_Iida", "飯田高校", FONT_JP_BLACK, 148, COL_WHITE, {
    is3D: true, italic: true, tracking: 22, parent: c2IidaRig, pos: [0, -18, -8]
});
addSoftShadow(c2IidaMain, 110, 16, 26, 145, [0.01, 0.02, 0.08]);
addSlantPoly(cut2, "C2_IidaAccentLine", 560, 12, 4, COL_RED_BRIGHT, null, 0, true, c2IidaRig, [-10, 74, -4]);
addKineticText(cut2, "C2_Txt_IidaPref", "長野県代表", FONT_JP_BOLD, 46, [0.82, 0.89, 1.0], {
    is3D: true, italic: true, tracking: 42, parent: c2IidaRig, pos: [-20, 118, -8]
});
animProp(c2IidaRig.property("Position"), [0.10, 0.58], [[-1280, 0, -280], [-490, 0, 0]], 90, 14);

// Right Team: 松山聖陵（愛媛県代表） - Deep Indigo Kinetic Typography over Satin White (ZERO box!)
var c2MatsuRig = cut2.layers.addNull();
c2MatsuRig.name = "C2_Team_Matsu_Rig";
c2MatsuRig.threeDLayer = true;
c2MatsuRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2MatsuRig, c2MatchRig, [515, 0, 0]);

var c2MatsuMain = addKineticText(cut2, "C2_Txt_Matsu", "松山聖陵", FONT_JP_BLACK, 148, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 22, parent: c2MatsuRig, pos: [0, -18, -8]
});
addSoftShadow(c2MatsuMain, 75, 14, 24, 145, [0.04, 0.08, 0.22]);
addSlantPoly(cut2, "C2_MatsuAccentLine", 560, 12, 4, COL_INDIGO_MID, null, 0, true, c2MatsuRig, [10, 74, -4]);
addKineticText(cut2, "C2_Txt_MatsuPref", "愛媛県代表", FONT_JP_BOLD, 46, COL_SLATE_DARK, {
    is3D: true, italic: true, tracking: 42, parent: c2MatsuRig, pos: [20, 118, -8]
});
animProp(c2MatsuRig.property("Position"), [0.14, 0.62, 2.02, 2.58], [[1290, 0, -280], [515, 0, 0], [515, 0, 0], [565, 0, 0]], 90, 14);

// Center X-Axis 3D Flip "VS" Crimson Parallelogram Tile + "1回戦" Top Tag
var c2VsBadge = addFlipBadge3D(cut2, "C2_VS_Tile", 186, 134, COL_RED, COL_RED_DEEP, "VS", FONT_EN_ITAL, 82, COL_WHITE, [0, -4, -22], c2MatchRig, false);
addLightSweep(c2VsBadge.front, 0.65, 1.50, 95, 70, -20);
animProp(c2VsBadge.rig.property("X Rotation"), [0.22, 0.66], [-90, 0], 88, 16);
animProp(c2VsBadge.rig.property("Scale"),      [0.22, 0.60, 0.72], [[50, 50, 100], [112, 112, 100], [100, 100, 100]], 86, 20);

var c2R1Badge = addFlipBadge3D(cut2, "C2_Round1_Tile", 240, 68, COL_INDIGO_DEEP, COL_INDIGO_MID, "1回戦", FONT_JP_BLACK, 42, COL_WHITE, [22, -138, -22], c2MatchRig, true);
animProp(c2R1Badge.rig.property("X Rotation"), [0.30, 0.72], [-88, 0], 88, 16);

addSpeedStreaks(cut2, "C2_Clash", 0.42, 0.45, COL_RED_BRIGHT, COL_WHITE, -320);

// ----------------------------------------------------------------------------
// SIGNATURE REFERENCE 0:19.6 MULTI-LAYER 3D ORIGAMI LOWER-THIRD (t=2.12s..5.60s)
// Non-boxy asymmetric interlocking ribbons:
//  - Left Crimson 3D-Flip Slant Tile: "12.28" / "MON" (like J SPORTS "12")
//  - Under-tucked Deep Indigo x Red Folded Tail Ribbon on bottom-left
//  - Stepped Satin-White Main 3D Ribbon: "午前10:55 キックオフ"
//  - Interlocking Deep-Indigo Arch Ribbon wrapping top-right
//  - Right 3D Extruded White/Red Block: "J SPORTS 4 で生中継！"
// ----------------------------------------------------------------------------
var c2LowRig = cut2.layers.addNull();
c2LowRig.name = "C2_OrigamiLowerThird_Rig";
c2LowRig.threeDLayer = true;
c2LowRig.property("Anchor Point").setValue([0, 0, 0]);
c2LowRig.property("Position").setValue([W * 0.5, 755, -35]);

// 1) Under-tucked bottom-left Indigo + Crimson origami tail (extends beyond left screen edge!)
var c2TailInd = addOrigamiRibbon3D(cut2, "C2_LT_TailIndigo", 1050, 96, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-720, 128, 30], c2LowRig);
animProp(c2TailInd.rig.property("Position"), [2.14, 2.66], [[-1550, 160, 80], [-720, 128, 30]], 88, 16);

// 2) Top-right interlocking Royal Indigo arch ribbon (breaks right edge!)
var c2ArchR = addOrigamiRibbon3D(cut2, "C2_LT_ArchRight", 1180, 92, COL_INDIGO_MID, COL_INDIGO_DEEP, null, [560, -124, 22], c2LowRig);
animProp(c2ArchR.rig.property("Position"), [2.20, 2.74], [[1550, -150, 80], [560, -124, 22]], 88, 16);
addKineticText(cut2, "C2_Txt_LiveTag", "LIVE BROADCAST", FONT_EN_ITAL, 36, COL_WHITE, {
    is3D: true, italic: false, tracking: 60, parent: c2ArchR.rig, pos: [-260, 2, -8]
});

// 3) Main Stepped Satin-White 3D Ribbon (unfolds along Y-axis with origami shadow!)
var c2WhiteRibbon = addOrigamiRibbon3D(cut2, "C2_LT_WhiteRibbon", 1640, 212, COL_WHITE, COL_ICE_SHADOW, null, [40, 0, 0], c2LowRig);
addLightSweep(c2WhiteRibbon.face, 2.85, 4.10, 160, 45, -20);
animProp(c2WhiteRibbon.rig.property("X Rotation"), [2.12, 2.68], [86, 0], 88, 16);
animProp(c2WhiteRibbon.rig.property("Position"),   [2.12, 2.68], [[40, 140, 160], [40, 0, 0]], 88, 16);

// Kickoff time crisp dark-indigo italic typography on white ribbon (center-left, clean title-safe)
var c2TimeRig = cut2.layers.addNull();
c2TimeRig.name = "C2_TimeText_Rig";
c2TimeRig.threeDLayer = true;
c2TimeRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2TimeRig, c2LowRig, [-175, 0, -18]);
addKineticText(cut2, "C2_Txt_KickLabel", "KICK OFF", FONT_EN_ITAL, 36, COL_RED, {
    is3D: true, italic: false, tracking: 45, parent: c2TimeRig, pos: [-105, -56, 0]
});
addKineticText(cut2, "C2_Txt_KickTime", "午前10:55", FONT_JP_BLACK, 82, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 14, parent: c2TimeRig, pos: [10, 20, 0]
});
animProp(c2TimeRig.property("Position"), [2.28, 2.78], [[-320, 0, -18], [-175, 0, -18]], 88, 16);

// Vertical crimson slash divider on the white ribbon
addSlantPoly(cut2, "C2_LT_Divider", 10, 148, 20, COL_RED, null, 0, true, c2LowRig, [122, 0, -12]);

// Right side of ribbon: J SPORTS 4 homage + "で生中継！"
var c2JsRig = cut2.layers.addNull();
c2JsRig.name = "C2_JSports4_Block_Rig";
c2JsRig.threeDLayer = true;
c2JsRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2JsRig, c2LowRig, [455, -28, -22]);
addJSports4Homage(cut2, "C2_JS4", 92, [0, 0, 0], c2JsRig, false);
addKineticText(cut2, "C2_Txt_LiveJP", "で生中継！", FONT_JP_BLACK, 54, COL_RED, {
    is3D: true, italic: true, tracking: 24, parent: c2JsRig, pos: [28, 76, -4]
});
animProp(c2JsRig.property("Position"),   [2.32, 2.86], [[680, -28, -140], [455, -28, -22]], 88, 16);
animProp(c2JsRig.property("Y Rotation"), [2.32, 2.86], [-42, 0], 88, 16);

// 4) Signature Left Overhanging Crimson 3D-Flip Date Tile: "12.28" + "(月)" (strictly inside 90% title-safe!)
var c2DateRig = cut2.layers.addNull();
c2DateRig.name = "C2_DateFlip_Rig";
c2DateRig.threeDLayer = true;
c2DateRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2DateRig, c2LowRig, [-625, -14, -36]);

var c2DateBase = addFlipBadge3D(cut2, "C2_DateTile", 320, 236, COL_RED, COL_RED_DEEP, null, FONT_EN_ITAL, 10, COL_WHITE, [0, 0, 0], c2DateRig, false);
addLightSweep(c2DateBase.front, 2.65, 3.65, 110, 68, -20);
addKineticText(cut2, "C2_Txt_DateNum", "12.28", FONT_EN_ITAL, 100, COL_WHITE, {
    is3D: true, italic: false, tracking: 6, parent: c2DateRig, pos: [4, -22, -14]
});
addKineticText(cut2, "C2_Txt_DateDay", "月曜 / MON", FONT_JP_BLACK, 38, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c2DateRig, pos: [-8, 62, -14]
});
animProp(c2DateRig.property("X Rotation"), [2.18, 2.74], [-90, 0], 88, 16);
animProp(c2DateRig.property("Y Rotation"), [2.18, 2.78], [32, -5], 86, 18);

setSubtreeInOut(cut2, c2LowRig, 2.10, 5.9, 0.06);
addSpeedStreaks(cut2, "C2_Reveal", 2.14, 0.42, COL_RED, COL_INDIGO_MID, -300);


// ============================================================================
// 4. CUT 3 (8.90s - 12.60s / 3.70s = 111f):
//    Clean Pure White Studio x Dynamic Edge-Breaking 3D Origami Ribbons (NO Course / NO Price!)
//    - Top: J SPORTS 4 homage (3D flip) + "をご希望のお客様は"
//    - Center Hero (Box-Free!): Huge Crimson/Indigo kinetic "今すぐお電話ください！"
//    - Bottom: Unfolding White x CVN-Green 3D Origami Ribbon carrying crisp
//      FreeAccess Vector Logo (0800-800-2794)
// ============================================================================
var cut3 = proj.items.addComp("CUT03_CallCTA_Origami", W, H, 1.0, 4.0, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

cut3.layers.addSolid(COL_OFFWHITE, "C3_BG_PureWhite", W, H, 1.0, 4.0);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 0.65, 3.70], [10, -2, 4], 82, 24);
animProp(cam3.rig.property("X Rotation"), [0.0, 0.65, 3.70], [-4, 1, -1], 80, 24);
animProp(cam3.cam.property("Position"),   [0.0, 0.55, 3.70], [[0, 0, -2280], [0, 0, -2030], [0, 0, -1950]], 84, 22);

// Giant counter-sliding kinetic watermark on pure white studio
var c3BgTxt = addKineticText(cut3, "C3_BG_CallNow", "CALL NOW", FONT_EN_HEAVY, 390, COL_ICE_SHADOW, {
    is3D: true, italic: true, tracking: 40, pos: [W * 0.52, H * 0.48, 520]
});
c3BgTxt.property("Opacity").setValue(48);
animProp(c3BgTxt.property("Position"), [0.0, 3.70], [[W * 0.64, H * 0.48, 520], [W * 0.36, H * 0.48, 480]], 18, 18);

// Edge-breaking asymmetric 3D Origami Ribbons (top-left Deep Indigo + bottom-right Crimson & CVN Green)
var c3RibTop = addOrigamiRibbon3D(cut3, "C3_Ribbon_TopLeft", 1550, 128, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [260, 88, 90], null);
c3RibTop.rig.property("Z Rotation").setValue(-10);
animProp(c3RibTop.rig.property("Position"), [0.0, 0.58, 3.70], [[-750, 75, 90], [220, 82, 70], [340, 80, 60]], 88, 16);

var c3RibBot = addOrigamiRibbon3D(cut3, "C3_Ribbon_BotRight", 1680, 118, COL_CVN_GREEN, COL_CVN_GREEN_D, COL_INDIGO_DEEP, [1540, 995, 80], null);
c3RibBot.rig.property("Z Rotation").setValue(-10);
animProp(c3RibBot.rig.property("Position"), [0.05, 0.68, 3.70], [[2450, 1020, 80], [1540, 990, 60], [1420, 985, 50]], 88, 16);

// TOP ROW (y=248): [J SPORTS 4 homage] + "をご希望のお客様は" (Box-free clean high-contrast row)
var c3TopRig = cut3.layers.addNull();
c3TopRig.name = "C3_TopRow_Rig";
c3TopRig.threeDLayer = true;
c3TopRig.property("Anchor Point").setValue([0, 0, 0]);
c3TopRig.property("Position").setValue([W * 0.5, 250, -25]);

addJSports4Homage(cut3, "C3_JS4", 108, [-395, 0, 0], c3TopRig, false);
addKineticText(cut3, "C3_Txt_Request", "をご希望のお客様は", FONT_JP_BLACK, 74, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 18, parent: c3TopRig, pos: [248, 4, -6]
});
animProp(c3TopRig.property("Position"),   [0.06, 0.56], [[W * 0.5, 165, -360], [W * 0.5, 250, -25]], 88, 16);
animProp(c3TopRig.property("X Rotation"), [0.06, 0.56], [-65, 0], 88, 16);

// CENTER HERO (y=465): Giant Crimson Kinetic Ribbon-Slash + "今すぐお電話ください！"
var c3CtaRig = cut3.layers.addNull();
c3CtaRig.name = "C3_MainCTA_Rig";
c3CtaRig.threeDLayer = true;
c3CtaRig.property("Anchor Point").setValue([0, 0, 0]);
c3CtaRig.property("Position").setValue([W * 0.5, 468, -40]);

// Dynamic angled crimson origami slash ribbon shooting across full width behind CTA text
var c3CtaRib = addOrigamiRibbon3D(cut3, "C3_CTA_SlashRibbon", 2250, 178, COL_RED, COL_RED_DEEP, COL_WHITE, [0, 0, 12], c3CtaRig);
addLightSweep(c3CtaRib.face, 0.95, 2.05, 140, 62, -20);
animProp(c3CtaRib.rig.property("Position"), [0.28, 0.80], [[-2200, 0, 12], [0, 0, 12]], 88, 16);

var c3CtaTxt = addKineticText(cut3, "C3_Txt_CallNow", "今すぐお電話ください！", FONT_JP_BLACK, 118, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c3CtaRig, pos: [8, 4, -14]
});
addSoftShadow(c3CtaTxt, 105, 12, 22, 145, [0.32, 0.0, 0.03]);
animProp(c3CtaTxt.property("Position"), [0.34, 0.84], [[480, 4, -14], [8, 4, -14]], 90, 14);
animProp(c3CtaTxt.property("Scale"),    [0.34, 0.78, 0.92], [[85, 85, 100], [104, 104, 100], [100, 100, 100]], 86, 20);

// BOTTOM ROW (y=755): Full-bleed Edge-Breaking White-Satin Origami Ribbon + Indigo Fold Wing + FreeAccess 0800 Logo (Zero Box!)
var c3FaRig = cut3.layers.addNull();
c3FaRig.name = "C3_FreeAccess_Rig";
c3FaRig.threeDLayer = true;
c3FaRig.property("Anchor Point").setValue([0, 0, 0]);
c3FaRig.property("Position").setValue([W * 0.5, 760, -30]);

var c3FaWingL = addOrigamiRibbon3D(cut3, "C3_FA_IndigoWingL", 680, 120, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-920, -96, 22], c3FaRig);
var c3FaShelf = addOrigamiRibbon3D(cut3, "C3_FA_OrigamiShelf", 2320, 218, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [90, 0, 10], c3FaRig);
addLightSweep(c3FaShelf.face, 1.55, 2.75, 140, 42, -20);

var c3FaLogo = cut3.layers.add(pcFa);
c3FaLogo.name = "C3_FreeAccess_Vector";
c3FaLogo.threeDLayer = true;
c3FaLogo.collapseTransformation = false;
c3FaLogo.motionBlur = true;
attachToParent(c3FaLogo, c3FaRig, [-3, 6, -16]);
animProp(c3FaLogo.property("Scale"), [0.95, 1.48, 2.30, 2.55, 2.80], [[82, 82, 100], [92, 92, 100], [92, 92, 100], [96, 96, 100], [92, 92, 100]], 82, 22);

animProp(c3FaRig.property("X Rotation"), [0.82, 1.38], [86, 0], 88, 16);
animProp(c3FaRig.property("Position"),   [0.82, 1.38], [[W * 0.5, 880, 150], [W * 0.5, 760, -30]], 88, 16);
setSubtreeInOut(cut3, c3FaRig, 0.80, 4.0, 0.08);

addSpeedStreaks(cut3, "C3", 0.30, 0.42, COL_RED, COL_CVN_GREEN, -280);


// ============================================================================
// 5. CUT 4 (12.60s - 15.00s / 2.40s + hold):
//    Pure White Background Centered Complete Hold: [cvn Logo] + [FreeAccess 0800-800-2794] ONLY
//    - Settles crisply by t=0.38s -> 2.00s+ (60f+) rock-solid static hold matching Post 10f Hold!
// ============================================================================
var cut4 = proj.items.addComp("CUT04_Closing_CVN", W, H, 1.0, 3.6, FPS);
cut4.parentFolder = fCuts;

cut4.layers.addSolid(COL_WHITE, "C4_BG_PureWhite", W, H, 1.0, 3.6);

var c4Cvn = cut4.layers.add(pcCvn);
c4Cvn.name = "CVN_MainColor_Logo";
c4Cvn.collapseTransformation = true;
c4Cvn.property("Position").setValue([W * 0.5 - 4.3, 405]);
animProp(c4Cvn.property("Scale"),   [0.00, 0.36], [[94.0, 94.0], [100.14, 100.14]], 84, 18);
animProp(c4Cvn.property("Opacity"), [0.00, 0.26], [0, 100], 60, 30);

var c4Fa = cut4.layers.add(pcFa);
c4Fa.name = "FreeAccess_0800_Logo";
c4Fa.collapseTransformation = true;
c4Fa.property("Position").setValue([W * 0.5 - 2.4, 698]);
animProp(c4Fa.property("Scale"),   [0.06, 0.40], [[77.0, 77.0], [82.06, 82.06]], 84, 18);
animProp(c4Fa.property("Opacity"), [0.06, 0.30], [0, 100], 60, 30);


// ============================================================================
// 6. MAIN 15s CM BODY COMP (15s00f = 450f @ 29.97fps) + INTEGRATED 3D ORIGAMI WIPES
//    - Reference 0:03.2 / 0:12.0 / 0:27.0 DNA: multi-panel 3D origami planes fold & sweep
//      diagonally across the full screen with crisp depth contrast!
// ============================================================================
var mainComp = proj.items.addComp("CVN_Iida_Rugby_CM_15s", W, H, 1.0, 450 * FD_EXACT, FPS);
var fd = mainComp.frameDuration;
mainComp.duration = 450 * fd;
mainComp.motionBlur = true;
mainComp.shutterAngle = 180;

var lCut1 = mainComp.layers.add(cut1); lCut1.startTime = 0.0;  lCut1.outPoint = 3.30;
var lCut2 = mainComp.layers.add(cut2); lCut2.startTime = 3.30; lCut2.inPoint = 3.30; lCut2.outPoint = 8.90;
var lCut3 = mainComp.layers.add(cut3); lCut3.startTime = 8.90; lCut3.inPoint = 8.90; lCut3.outPoint = 12.60;
var lCut4 = mainComp.layers.add(cut4); lCut4.startTime = 12.60; lCut4.inPoint = 12.60; lCut4.outPoint = 450 * fd;

// Full-Screen 3D Origami Multi-Ribbon Wipe (3 staggered 3D folding planes sweeping screen edges!)
function addOrigamiFullWipe(tCenter, colLead, colMid, colTrail, dirSign, idx) {
    var d = dirSign || 1;
    var camW = mainComp.layers.addNull(); // lightweight 3D group not needed; direct 3D layers use active default camera
    camW.remove();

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

// 3 signature 3D origami full-screen wipes synced to SE2, SE4, SE5!
addOrigamiFullWipe(3.30,  COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED,       1, 1);
addOrigamiFullWipe(8.90,  COL_WHITE,       COL_INDIGO_MID, COL_RED,      -1, 2);
addOrigamiFullWipe(12.60, COL_INDIGO_DEEP, COL_WHITE,      COL_CVN_GREEN, 1, 3);

var audioLayer = mainComp.layers.add(masterAudioItem);
audioLayer.name = "Master_Audio_15s_48k24b";
audioLayer.startTime = 0.0;


// ============================================================================
// 7. BROADCAST MASTER WITH PRE/POST 3s LEADERS (21s00f = 630 frames @ 29.97fps)
//    - Pre   3s (90f):   0..79   (80f) HD Color Bars + 80..89 (10f) CM 1st-Frame (f90) Hold [Silent]
//    - Body 15s (450f): 90..539 (450f) CVN_Iida_Rugby_CM_15s [Master Audio Synced]
//    - Post  3s (90f): 540..549  (10f) CUT04 Logo+FreeAccess Hold + 550..629 (80f) HD Color Bars [Silent]
// ============================================================================
var masterComp = proj.items.addComp("CVN_Iida_Rugby_CM_15s_Master21s", W, H, 1.0, 630 * fd, FPS);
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
mPostHold.name = "Post_Cut4_LogoHold_10f";
mPostHold.audioEnabled = false;
mPostHold.startTime = 540 * fd - 1.5; // settled static white logo hold frame (t=1.5s..1.83s)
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
var aepFile = new File(FINAL_DIR + "/CVN_Iida_Rugby_CM_15s.aep");
proj.save(aepFile);

try { masterComp.openInViewer(); } catch (_e) {}

app.endUndoGroup();

return JSON.stringify({
    ok: true,
    version: "15s_v2_origami_kinetic_master21s",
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

// ============================================================================
// CVN 飯田高校 全国高校ラグビー応援「サテライトコース切替訴求」30秒TVCM (v3)
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// Spec: 1920x1080 / 29.97fps / 30.00s / Title Safe 90% / J SPORTS 3D Motion
// Fixes in v3:
//  - Fix 3D camera local position after parenting ([0,0,-Z] instead of [W/2,H/2,-Z])
//    so all cuts stay crisp, level, and centered with genuine 3D orbit depth
//  - Fix CC Light Sweep sweep range (-600..2600) + fade-out so light never stalls over text
//  - Fix CUT2 VS emblem text (3D layered extrusion + zero 2D DropShadow clipping)
//  - Fix CUT3 Satellite card entry Z/Y trajectory so it never overlaps header ribbon
// ============================================================================

app.beginUndoGroup("Build CVN Iida Rugby 30s CM v3");

var BASE_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/20261210_cvn_iida_rugby_cm";
var FINAL_DIR = "G:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/final_outputs/20261210_cvn_iida_rugby_cm";
var W = 1920;
var H = 1080;
var FPS = 29.97;

// Create fresh project so no leftover items pollute the .aep
if (app.project) {
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
}
var proj = app.newProject();

// Folders for clean AE project organization
var fAssets = proj.items.addFolder("01_Assets");
var fPrecomps = proj.items.addFolder("02_PreComps");
var fCuts = proj.items.addFolder("03_Cuts");

// Color palette (0..1 RGB)
var COL_NAVY_DARK   = [0.024, 0.055, 0.125]; // #060E20
var COL_NAVY_MID    = [0.051, 0.122, 0.235]; // #0D1F3C
var COL_NAVY_LIGHT  = [0.102, 0.200, 0.360]; // #1A335C
var COL_RED         = [0.902, 0.000, 0.071]; // #E60012 (J SPORTS Red)
var COL_RED_DARK    = [0.520, 0.000, 0.045]; // #85000B
var COL_RED_BRIGHT  = [1.000, 0.180, 0.240]; // #FF2E3D
var COL_WHITE       = [1.000, 1.000, 1.000]; // #FFFFFF
var COL_SILVER      = [0.760, 0.805, 0.865]; // #C2CDDD
var COL_METAL_DARK  = [0.160, 0.205, 0.275]; // #293446
var COL_CVN_GREEN   = [0.000, 0.635, 0.388]; // #00A263
var COL_CVN_GREEN_D = [0.000, 0.390, 0.235]; // #00633C
var COL_GOLD        = [0.960, 0.780, 0.220]; // #F5C738
var COL_BLACK       = [0.030, 0.040, 0.060]; // #080A0F
var COL_TEXT_DARK   = [0.065, 0.115, 0.210]; // #101D36

// Verified fonts on this machine (confirmed via app.fonts.allFonts)
var FONT_JP_BLACK = "NotoSansJP-Black";
var FONT_JP_BOLD  = "NotoSansJP-Bold";
var FONT_JP_EXB   = "NotoSansJP-ExtraBold";
var FONT_EN_HEAVY = "Impact";
var FONT_EN_ITAL  = "Arial-BoldItalicMT";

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
    var valType = prop.propertyValueType;
    var dims = 1;
    if (valType === PropertyValueType.TwoD) {
        dims = 2;
    } else if (valType === PropertyValueType.ThreeD) {
        dims = 3;
    } else if (valType === PropertyValueType.TwoD_SPATIAL || valType === PropertyValueType.ThreeD_SPATIAL) {
        dims = 1;
    }
    var inArr = [];
    var outArr = [];
    var eIn = new KeyframeEase(0, inInf);
    var eOut = new KeyframeEase(0, outInf);
    for (var d = 0; d < dims; d++) {
        inArr.push(eIn);
        outArr.push(eOut);
    }
    try {
        prop.setTemporalEaseAtKey(keyIdx, inArr, outArr);
    } catch (e) {
        try {
            prop.setTemporalEaseAtKey(keyIdx, [eIn], [eOut]);
        } catch (e2) {}
    }
}

function animProp(prop, times, vals, inInf, outInf) {
    var infIn = (typeof inInf === "number") ? inInf : 78;
    var infOut = (typeof outInf === "number") ? outInf : 35;
    for (var i = 0; i < times.length; i++) {
        prop.setValueAtTime(times[i], vals[i]);
    }
    for (var k = 1; k <= prop.numKeys; k++) {
        setEase(prop, k, infIn, infOut);
    }
}

// Safely parent a layer and reset local Orientation/Rotation/Scale BEFORE placing at localPos
function attachToParent(layer, parentLayer, localPos) {
    if (parentLayer) {
        layer.parent = parentLayer;
    }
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
    if (localPos) {
        layer.property("Position").setValue(localPos);
    }
}

// Check if layer is rootRig or any descendant of rootRig
function isDescendantOf(layer, rootRig) {
    var cur = layer;
    while (cur) {
        if (cur === rootRig) { return true; }
        cur = cur.parent;
    }
    return false;
}

// Set inPoint and smooth opacity fade-in on ALL visual descendants of a rig Null
function revealSubtree(comp, rootRig, tIn, fadeDur) {
    var fd = (typeof fadeDur === "number") ? fadeDur : 0.16;
    for (var i = 1; i <= comp.numLayers; i++) {
        var lyr = comp.layer(i);
        if (lyr === rootRig || lyr.nullLayer) { continue; }
        if (isDescendantOf(lyr, rootRig)) {
            if (tIn > 0) {
                lyr.inPoint = tIn;
            }
            if (fd > 0) {
                var opProp = lyr.property("Opacity");
                if (opProp && opProp.numKeys === 0) {
                    var targetOp = opProp.value;
                    opProp.setValueAtTime(tIn, 0);
                    opProp.setValueAtTime(tIn + fd, targetOp);
                    setEase(opProp, 1, 40, 40);
                    setEase(opProp, 2, 60, 30);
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

function addLightSweep(layer, tStart, tEnd, xStart, xEnd, widthPx, intensity, angleDeg) {
    var fx = tryAddEffect(layer, "CC Light Sweep", "LightSweep");
    if (!fx) { return null; }
    try {
        // Use wide off-canvas sweep coordinates + smooth intensity fade-out so light never stalls over text
        var sx = (xStart <= xEnd) ? -600 : 2600;
        var ex = (xStart <= xEnd) ? 2600 : -600;
        var cProp = fx.property(1); // Center
        cProp.setValueAtTime(tStart, [sx, H * 0.5]);
        cProp.setValueAtTime(tEnd, [ex, H * 0.5]);
        setEase(cProp, 1, 25, 45);
        setEase(cProp, 2, 55, 25);
        fx.property(2).setValue(angleDeg || -28);
        fx.property(4).setValue(widthPx || 95);
        var peak = intensity || 65;
        var intProp = fx.property(5); // Sweep Intensity
        var edgeProp = fx.property(6); // Edge Intensity
        intProp.setValueAtTime(Math.max(0, tStart - 0.05), 0);
        intProp.setValueAtTime(tStart + 0.12, peak);
        intProp.setValueAtTime(Math.max(tStart + 0.15, tEnd - 0.15), peak);
        intProp.setValueAtTime(tEnd + 0.05, 0);
        edgeProp.setValueAtTime(Math.max(0, tStart - 0.05), 0);
        edgeProp.setValueAtTime(tStart + 0.12, 24);
        edgeProp.setValueAtTime(Math.max(tStart + 0.15, tEnd - 0.15), 24);
        edgeProp.setValueAtTime(tEnd + 0.05, 0);
        fx.property(7).setValue(4);
    } catch (e) {
        effectLog.push("LS_PARAM:" + e.toString());
    }
    return fx;
}

function addDropShadow(layer, opacity, dist, softness, dirDeg) {
    var fx = tryAddEffect(layer, "ADBE Drop Shadow", "DropShadow");
    if (!fx) { return null; }
    try {
        fx.property(2).setValue(opacity !== undefined ? opacity : 165);
        fx.property(3).setValue(dirDeg !== undefined ? dirDeg : 135);
        fx.property(4).setValue(dist !== undefined ? dist : 14);
        fx.property(5).setValue(softness !== undefined ? softness : 24);
    } catch (e) {}
    return fx;
}

function addGlow(layer, thresh, radius, intensity) {
    var fx = tryAddEffect(layer, "ADBE Glo2", "Glow");
    if (!fx) { return null; }
    try {
        fx.property(2).setValue(thresh !== undefined ? thresh : 55);
        fx.property(3).setValue(radius !== undefined ? radius : 36);
        fx.property(4).setValue(intensity !== undefined ? intensity : 0.8);
    } catch (e) {}
    return fx;
}

function addGradientBG(comp, name, colCenter, colOuter, dur) {
    var bg = comp.layers.addSolid(colOuter, name, W, H, 1.0, dur);
    var ramp = tryAddEffect(bg, "ADBE Ramp", "Ramp");
    if (ramp) {
        try {
            ramp.property(1).setValue([W * 0.5, H * 0.42]);
            ramp.property(2).setValue(colCenter);
            ramp.property(3).setValue([W * 0.5, H * 1.15]);
            ramp.property(4).setValue(colOuter);
            ramp.property(5).setValue(2); // Radial
        } catch (e) {}
    }
    return bg;
}

// Create skewed / chamfered sports polygon shape layer centered at [0,0]
function addSkewRectShape(comp, name, w, h, skewPx, fillCol, strokeCol, strokeW, is3D, parentLayer, localPos) {
    var sl = comp.layers.addShape();
    sl.name = name;
    var contents = sl.property("ADBE Root Vectors Group");
    var grp = contents.addProperty("ADBE Vector Group");
    var vGrp = grp.property("ADBE Vectors Group");
    var pathProp = vGrp.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");

    var hw = w * 0.5;
    var hh = h * 0.5;
    var sk = skewPx || 0;
    var sh = new Shape();
    sh.vertices = [
        [-hw + sk, -hh],
        [ hw + sk, -hh],
        [ hw - sk,  hh],
        [-hw - sk,  hh]
    ];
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
    if (is3D) {
        sl.threeDLayer = true;
    }
    if (parentLayer || localPos) {
        attachToParent(sl, parentLayer, localPos);
    }
    sl.motionBlur = true;
    return sl;
}

// Create a true 3D multi-layer extruded sports panel attached to a 3D controller Null
// Supports optional parentLayer cleanly without any inherited transform distortion!
function addExtruded3DPanel(comp, name, w, h, skewPx, frontCol, sideCol, edgeCol, depthLayers, zStep, pos3D, parentLayer) {
    var rig = comp.layers.addNull();
    rig.name = name + "_Rig";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    attachToParent(rig, parentLayer, pos3D);

    var nDepth = depthLayers || 4;
    var dz = zStep || 6;
    for (var d = nDepth; d >= 1; d--) {
        var shade = 1.0 - (d / (nDepth + 2)) * 0.35;
        var colD = [sideCol[0] * shade, sideCol[1] * shade, sideCol[2] * shade];
        addSkewRectShape(comp, name + "_Extrude_" + d, w, h, skewPx, colD, null, 0, true, rig, [0, 0, d * dz]);
    }

    var front = addSkewRectShape(comp, name + "_Front", w, h, skewPx, frontCol, edgeCol, edgeCol ? 3.5 : 0, true, rig, [0, 0, 0]);

    var bevelH = Math.max(6, Math.min(12, h * 0.11));
    var bevel = addSkewRectShape(comp, name + "_Bevel", w - 8, bevelH, skewPx * (bevelH / h), [1, 1, 1], null, 0, true, rig, [skewPx * 0.85, -h * 0.5 + bevelH * 0.5 + 2, -2.5]);
    bevel.property("Opacity").setValue(22);

    return { rig: rig, front: front, bevel: bevel };
}

// Create crisp centered text layer (3D + safely parented with zero rotation skew)
function addStyledText(comp, name, str, fontPS, sizePx, fillCol, tracking, strokeCol, strokeW, is3D, parentLayer, posVal) {
    var tl = comp.layers.addText(str);
    tl.name = name;
    var tdProp = tl.property("ADBE Text Properties").property("ADBE Text Document");
    var td = tdProp.value;
    td.font = fontPS;
    td.fontSize = sizePx;
    td.fillColor = fillCol;
    td.justification = ParagraphJustification.CENTER_JUSTIFY;
    td.tracking = tracking || 0;
    if (strokeCol && strokeW > 0) {
        td.applyStroke = true;
        td.strokeColor = strokeCol;
        td.strokeWidth = strokeW;
        td.strokeOverFill = false;
    } else {
        td.applyStroke = false;
    }
    tdProp.setValue(td);

    var r = tl.sourceRectAtTime(0, false);
    if (is3D) {
        tl.threeDLayer = true;
        tl.property("Anchor Point").setValue([r.left + r.width * 0.5, r.top + r.height * 0.5, 0]);
    } else {
        tl.property("Anchor Point").setValue([r.left + r.width * 0.5, r.top + r.height * 0.5]);
    }
    attachToParent(tl, parentLayer, posVal);
    tl.motionBlur = true;
    return tl;
}

// Create 3D Camera with Orbit Rig Null centered at [960, 540, 0]
// IMPORTANT: After parenting cam to rig, cam Position & Point of Interest MUST be
// animated in rig-local coordinates ([0, 0, -Z] and [0, 0, 0]) to avoid camera roll/tilt!
function add3DCameraRig(comp, name) {
    var rig = comp.layers.addNull();
    rig.name = name + "_CamOrbit";
    rig.threeDLayer = true;
    rig.property("Anchor Point").setValue([0, 0, 0]);
    rig.property("Position").setValue([W * 0.5, H * 0.5, 0]);

    var cam = comp.layers.addCamera(name + "_Cam", [W * 0.5, H * 0.5]);
    cam.property("Position").setValue([W * 0.5, H * 0.5, -2050]);
    cam.property("Point of Interest").setValue([W * 0.5, H * 0.5, 0]);
    try {
        cam.property("Camera Options").property("Zoom").setValue(2050);
    } catch (e) {}
    cam.parent = rig;
    // Explicitly enforce rig-local origin alignment
    cam.property("Point of Interest").setValue([0, 0, 0]);
    cam.property("Position").setValue([0, 0, -2050]);
    return { rig: rig, cam: cam };
}

// Build rich 3D parallax stadium backdrop (for dark sports cuts 1, 2, 4)
function addDark3DStadiumSpace(comp, dur, watermarkWord) {
    addGradientBG(comp, "BG_DeepNavy", COL_NAVY_MID, COL_NAVY_DARK, dur);

    if (watermarkWord) {
        var wm = addStyledText(comp, "BG_Watermark_" + watermarkWord, watermarkWord, FONT_EN_HEAVY, 360, COL_NAVY_LIGHT, 40, null, 0, true, null, [W * 0.5, H * 0.52, 720]);
        wm.property("Opacity").setValue(18);
        animProp(wm.property("Position"), [0, dur], [[W * 0.44, H * 0.52, 720], [W * 0.56, H * 0.52, 680]], 10, 10);
    }

    var gridLayer = comp.layers.addShape();
    gridLayer.name = "BG_3D_GridFloor";
    gridLayer.threeDLayer = true;
    var gCont = gridLayer.property("ADBE Root Vectors Group");
    var gGrp = gCont.addProperty("ADBE Vector Group");
    var gv = gGrp.property("ADBE Vectors Group");
    for (var gx = -1400; gx <= 1400; gx += 200) {
        var p1 = gv.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");
        var s1 = new Shape();
        s1.vertices = [[gx, -1200], [gx, 1200]];
        s1.closed = false;
        p1.setValue(s1);
    }
    for (var gy = -1200; gy <= 1200; gy += 200) {
        var p2 = gv.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");
        var s2 = new Shape();
        s2.vertices = [[-1400, gy], [1400, gy]];
        s2.closed = false;
        p2.setValue(s2);
    }
    var gStroke = gv.addProperty("ADBE Vector Graphic - Stroke");
    gStroke.property("ADBE Vector Stroke Color").setValue([0.24, 0.44, 0.78]);
    gStroke.property("ADBE Vector Stroke Width").setValue(2.0);
    gridLayer.property("Position").setValue([W * 0.5, H * 0.88, 340]);
    gridLayer.property("X Rotation").setValue(78);
    gridLayer.property("Opacity").setValue(24);
    animProp(gridLayer.property("Position"), [0, dur], [[W * 0.5, H * 0.88, 420], [W * 0.5, H * 0.88, 120]], 10, 10);

    var beamDefs = [
        { x0: -250, y: 260, z: 360, w: 980, h: 16, col: COL_RED, op: 55, dx: 520 },
        { x0: 1450, y: 820, z: 280, w: 1100, h: 12, col: COL_RED_BRIGHT, op: 48, dx: -560 },
        { x0: 420,  y: 170, z: 480, w: 1200, h: 6,  col: COL_SILVER, op: 32, dx: 380 },
        { x0: 1180, y: 920, z: 420, w: 1050, h: 8,  col: [0.22, 0.52, 0.95], op: 34, dx: -400 }
    ];
    for (var b = 0; b < beamDefs.length; b++) {
        var bd = beamDefs[b];
        var bm = addSkewRectShape(comp, "BG_Beam_" + b, bd.w, bd.h, 80, bd.col, null, 0, true, null, [bd.x0, bd.y, bd.z]);
        bm.property("Z Rotation").setValue(-14);
        bm.property("Opacity").setValue(bd.op);
        animProp(bm.property("Position"), [0, dur], [[bd.x0, bd.y, bd.z], [bd.x0 + bd.dx, bd.y - 60, bd.z - 80]], 10, 10);
    }

    var shards = [
        [240, 220, 160, 16], [1680, 180, 220, 14], [320, 860, 140, 18], [1600, 840, 260, 14],
        [680, 150, 310, 12], [1280, 910, 190, 16], [150, 560, 280, 12], [1780, 520, 150, 15],
        [920, 120, 380, 10], [1040, 960, 340, 12]
    ];
    for (var s = 0; s < shards.length; s++) {
        var sd = shards[s];
        var colS = (s % 3 === 0) ? COL_RED_BRIGHT : COL_SILVER;
        var shL = addSkewRectShape(comp, "BG_Shard_" + s, sd[3] * 1.8, sd[3] * 0.7, 6, colS, null, 0, true, null, [sd[0], sd[1], sd[2]]);
        shL.property("Opacity").setValue(38 + (s % 4) * 10);
        animProp(shL.property("Position"), [0, dur], [[sd[0], sd[1], sd[2]], [sd[0] + ((s % 2 === 0) ? 140 : -140), sd[1] - 90, sd[2] - 120]], 10, 10);
        animProp(shL.property("Y Rotation"), [0, dur], [s * 25, s * 25 + 180], 10, 10);
    }
}

// ============================================================================
// 1. IMPORT ASSETS & BUILD VECTOR-SHARP CROPPED LOGO PRECOMPS
// ============================================================================
var cvnAiItem = importAsset("assets/cvn_logo_ver8.ai");
var faAiItem  = importAsset("assets/freeAccess_logo.ai");
var masterAudioItem = importAsset("masters/cm_master_audio_30s_48k24b.wav");
var colorBarsItem   = importAsset("assets/smpte_hd_colorbars_1920x1080.png");

// PreComp_CVN_Logo: extract ONLY top row main green logo from cvn_logo_ver8.ai (272x404)
var pcCvn = proj.items.addComp("PreComp_CVN_Logo", 1200, 300, 1.0, 30.0, FPS);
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

// PreComp_FreeAccess_Logo: extract ONLY green [FREE phone] 0800-800-2794 from freeAccess_logo.ai (596x842)
var pcFa = proj.items.addComp("PreComp_FreeAccess_Logo", 1400, 200, 1.0, 30.0, FPS);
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
// 2. CUT 1 (0:00 - 0:06 / 6.0s): 祝！全国高校ラグビー出場 / 長野県代表 飯田高校
// ============================================================================
var cut1 = proj.items.addComp("CUT01_Opening", W, H, 1.0, 6.0, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

addDark3DStadiumSpace(cut1, 6.0, "RUGBY");
var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.85, 3.2, 6.0], [-14, -4, 4, 8], 75, 40);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.9, 6.0], [5, 1.5, -2], 75, 40);
animProp(cam1.cam.property("Position"),   [0.0, 0.75, 2.2, 6.0], [[0, 0, -2420], [0, 0, -2120], [0, 0, -2040], [0, 0, -1940]], 75, 35);

// 3D Split Red Armored Doors opening dramatically on beat 0.0..0.60s
var gateL = addExtruded3DPanel(cut1, "C1_GateL", 1120, 1280, 90, COL_NAVY_DARK, COL_RED_DARK, COL_RED, 3, 8, [W*0.25, H*0.5, -180], null);
var gateR = addExtruded3DPanel(cut1, "C1_GateR", 1120, 1280, 90, COL_NAVY_DARK, COL_RED_DARK, COL_RED, 3, 8, [W*0.75, H*0.5, -180], null);
animProp(gateL.rig.property("Position"),   [0.06, 0.58], [[W*0.25, H*0.5, -180], [-720, H*0.5, -360]], 80, 20);
animProp(gateL.rig.property("Y Rotation"), [0.06, 0.58], [0, 52], 80, 20);
animProp(gateR.rig.property("Position"),   [0.06, 0.58], [[W*0.75, H*0.5, -180], [W+720, H*0.5, -360]], 80, 20);
animProp(gateR.rig.property("Y Rotation"), [0.06, 0.58], [0, -52], 80, 20);

// Top 3D Extruded Red Ribbon Banner: 「祝！全国高校ラグビー出場」
var c1TopPanel = addExtruded3DPanel(cut1, "C1_TopBanner", 1240, 118, 28, COL_RED, COL_RED_DARK, COL_SILVER, 5, 6, [W*0.5, 230, 0], null);
var c1TopTxt = addStyledText(cut1, "C1_Txt_Shuku", "祝！全国高校ラグビー出場", FONT_JP_BLACK, 70, COL_WHITE, 40, null, 0, true, c1TopPanel.rig, [0, 2, -10]);
addDropShadow(c1TopTxt, 175, 6, 10, 135);
addLightSweep(c1TopPanel.front, 0.85, 2.1, -150, 1400, 110, 75, -24);
animProp(c1TopPanel.rig.property("Position"),   [0.20, 0.72], [[W*0.5, 165, -750], [W*0.5, 230, 0]], 85, 20);
animProp(c1TopPanel.rig.property("X Rotation"), [0.20, 0.72], [-72, 0], 85, 20);
animProp(c1TopPanel.rig.property("Y Rotation"), [0.20, 0.85, 6.0], [22, -3, 3], 80, 25);
revealSubtree(cut1, c1TopPanel.rig, 0.18, 0.14);

// Mid 3D Metallic Plate: 「長野県代表」 (unfolds on X-axis at 0.92s)
var c1MidPanel = addExtruded3DPanel(cut1, "C1_MidBadge", 560, 88, 22, COL_NAVY_LIGHT, COL_METAL_DARK, COL_SILVER, 4, 5, [W*0.5, 378, 10], null);
addStyledText(cut1, "C1_Txt_Nagano", "長野県代表", FONT_JP_BLACK, 52, COL_WHITE, 120, null, 0, true, c1MidPanel.rig, [0, 2, -12]);
animProp(c1MidPanel.rig.property("X Rotation"), [0.92, 1.48], [88, 0], 85, 18);
animProp(c1MidPanel.rig.property("Scale"),      [0.92, 1.48], [[70, 70, 70], [100, 100, 100]], 82, 20);
revealSubtree(cut1, c1MidPanel.rig, 0.90, 0.15);

// Hero 3D Extruded Main Title: 「飯田高校」 (enters dramatically at 1.42s)
var c1HeroRig = cut1.layers.addNull();
c1HeroRig.name = "C1_HeroIida_Rig";
c1HeroRig.threeDLayer = true;
c1HeroRig.property("Anchor Point").setValue([0, 0, 0]);
c1HeroRig.property("Position").setValue([W*0.5, 600, -35]);

var c1HeroBack = addExtruded3DPanel(cut1, "C1_HeroBacking", 1240, 240, 46, [0.04, 0.09, 0.19], COL_METAL_DARK, COL_RED, 5, 7, [0, 6, 36], c1HeroRig);
c1HeroBack.front.property("Opacity").setValue(90);

for (var ex = 4; ex >= 1; ex--) {
    var exTxt = addStyledText(cut1, "C1_Hero_Ex_" + ex, "飯田高校", FONT_JP_BLACK, 176, [0.18, 0.24, 0.34], 55, COL_RED_DARK, 3, true, c1HeroRig, [0, 0, ex * 7]);
    exTxt.property("Opacity").setValue(92);
}
var c1HeroTxt = addStyledText(cut1, "C1_Txt_Iida", "飯田高校", FONT_JP_BLACK, 176, COL_WHITE, 55, COL_NAVY_DARK, 4, true, c1HeroRig, [0, 0, -8]);
addLightSweep(c1HeroTxt, 2.25, 3.6, -200, 1500, 130, 85, -26);
addDropShadow(c1HeroTxt, 200, 14, 24, 135);

var c1BarL = addSkewRectShape(cut1, "C1_UnderlineL", 560, 14, 18, COL_RED, null, 0, true, c1HeroRig, [-280, 128, -10]);
var c1BarR = addSkewRectShape(cut1, "C1_UnderlineR", 560, 14, 18, COL_SILVER, null, 0, true, c1HeroRig, [280, 128, -10]);
animProp(c1BarL.property("Position"), [1.95, 2.48], [[0, 128, -10], [-280, 128, -10]], 85, 18);
animProp(c1BarL.property("Scale"),    [1.95, 2.48], [[0, 100, 100], [100, 100, 100]], 85, 18);
animProp(c1BarR.property("Position"), [1.95, 2.48], [[0, 128, -10], [280, 128, -10]], 85, 18);
animProp(c1BarR.property("Scale"),    [1.95, 2.48], [[0, 100, 100], [100, 100, 100]], 85, 18);

// Animate Hero Rig AFTER building all children + hide before 1.40s
animProp(c1HeroRig.property("Position"),   [1.42, 2.02, 5.8], [[W*0.5, 620, -900], [W*0.5, 600, -35], [W*0.5, 595, -75]], 88, 18);
animProp(c1HeroRig.property("Y Rotation"), [1.42, 2.15, 6.0], [-36, 4, -4], 84, 25);
revealSubtree(cut1, c1HeroRig, 1.40, 0.14);

var c1SubEn = addStyledText(cut1, "C1_SubEn", "ALL JAPAN HIGH SCHOOL RUGBY CHAMPIONSHIP", FONT_EN_ITAL, 32, COL_SILVER, 150, null, 0, true, null, [W*0.5, 855, 20]);
c1SubEn.inPoint = 2.25;
animProp(c1SubEn.property("Opacity"), [2.25, 2.75], [0, 90], 50, 50);

var c1Flash = cut1.layers.addSolid(COL_WHITE, "C1_ImpactFlash", W, H, 1.0, 0.45);
animProp(c1Flash.property("Opacity"), [0.0, 0.05, 0.35], [75, 90, 0], 70, 25);

// ============================================================================
// 3. CUT 2 (0:06 - 0:12 / 6.0s): 1回戦 vs 松山聖陵（愛媛） / 12/28 10:55 / J SPORTS 4
// ============================================================================
var cut2 = proj.items.addComp("CUT02_Matchup_3D", W, H, 1.0, 6.0, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

addDark3DStadiumSpace(cut2, 6.0, "LIVE");
var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 0.65, 2.2, 4.0, 6.0], [12, -5, -2, 6, 9], 75, 35);
animProp(cam2.rig.property("X Rotation"), [0.0, 1.8, 3.2, 6.0], [-4, -1.5, 2.5, 1], 70, 35);
animProp(cam2.cam.property("Position"),   [0.0, 0.55, 2.0, 6.0], [[0, 0, -2340], [0, 0, -2140], [0, 0, -2160], [0, 0, -2060]], 75, 35);

// Master Matchup Container Rig
var c2MatchRig = cut2.layers.addNull();
c2MatchRig.name = "C2_Matchup_Rig";
c2MatchRig.threeDLayer = true;
c2MatchRig.property("Anchor Point").setValue([0, 0, 0]);
c2MatchRig.property("Position").setValue([W*0.5, 470, 0]);

// Top 3D tag 「1回戦」
var c2Round = addExtruded3DPanel(cut2, "C2_Round1", 280, 66, 18, COL_RED, COL_RED_DARK, COL_WHITE, 4, 5, [0, -148, -20], c2MatchRig);
addStyledText(cut2, "C2_Txt_Round1", "1 回 戦", FONT_JP_BLACK, 40, COL_WHITE, 80, null, 0, true, c2Round.rig, [0, 2, -10]);
animProp(c2Round.rig.property("X Rotation"), [0.22, 0.72], [-88, 0], 85, 18);
revealSubtree(cut2, c2Round.rig, 0.20, 0.14);

// Left 3D Metallic Card: 「飯田高校（長野県代表）」
var c2Left = addExtruded3DPanel(cut2, "C2_CardLeft", 610, 190, 32, COL_NAVY_LIGHT, COL_RED_DARK, COL_RED, 6, 7, [-415, 0, 0], c2MatchRig);
addLightSweep(c2Left.front, 0.55, 1.65, -100, 750, 95, 75, -25);
addStyledText(cut2, "C2_Txt_Iida", "飯田高校", FONT_JP_BLACK, 80, COL_WHITE, 30, null, 0, true, c2Left.rig, [0, -18, -10]);
addStyledText(cut2, "C2_Txt_IidaSub", "長 野 県 代 表", FONT_JP_BOLD, 30, COL_SILVER, 110, null, 0, true, c2Left.rig, [0, 54, -10]);
animProp(c2Left.rig.property("Position"),   [0.05, 0.50], [[-1450, 0, -320], [-415, 0, 0]], 88, 15);
animProp(c2Left.rig.property("Y Rotation"), [0.05, 0.55], [60, 8], 85, 20);

// Right 3D Metallic Card: 「松山聖陵（愛媛県代表）」
var c2Right = addExtruded3DPanel(cut2, "C2_CardRight", 610, 190, 32, COL_METAL_DARK, COL_NAVY_DARK, COL_SILVER, 6, 7, [415, 0, 0], c2MatchRig);
addLightSweep(c2Right.front, 0.60, 1.75, 750, -100, 95, 75, 25);
addStyledText(cut2, "C2_Txt_Matsu", "松山聖陵", FONT_JP_BLACK, 80, COL_WHITE, 30, null, 0, true, c2Right.rig, [0, -18, -10]);
addStyledText(cut2, "C2_Txt_MatsuSub", "愛 媛 県 代 表", FONT_JP_BOLD, 30, COL_SILVER, 110, null, 0, true, c2Right.rig, [0, 54, -10]);
animProp(c2Right.rig.property("Position"),   [0.05, 0.50], [[1450, 0, -320], [415, 0, 0]], 88, 15);
animProp(c2Right.rig.property("Y Rotation"), [0.05, 0.55], [-60, -8], 85, 20);

// Center 3D Extruded "VS" Emblem (pure 3D layered text, no 2D DropShadow clipping)
var c2Vs = addExtruded3DPanel(cut2, "C2_VS_Emblem", 185, 128, 30, COL_RED, COL_RED_DARK, COL_WHITE, 6, 7, [0, 0, -55], c2MatchRig);
addStyledText(cut2, "C2_Txt_VS_Shadow", "VS", FONT_EN_ITAL, 82, COL_RED_DARK, 12, null, 0, true, c2Vs.rig, [3, 7, -10]);
addStyledText(cut2, "C2_Txt_VS", "VS", FONT_EN_ITAL, 82, COL_WHITE, 12, COL_NAVY_DARK, 2, true, c2Vs.rig, [-2, 3, -18]);
animProp(c2Vs.rig.property("Scale"),      [0.32, 0.58, 0.72], [[210, 210, 210], [94, 94, 94], [100, 100, 100]], 86, 20);
animProp(c2Vs.rig.property("Y Rotation"), [0.32, 0.65], [-75, 0], 85, 20);
revealSubtree(cut2, c2Vs.rig, 0.30, 0.10);

// Animate Master Matchup Rig AFTER children are built
animProp(c2MatchRig.property("Position"), [0.0, 1.80, 2.45], [[W*0.5, 475, 0], [W*0.5, 475, 0], [W*0.5, 295, 50]], 82, 22);
animProp(c2MatchRig.property("Scale"),    [0.0, 1.80, 2.45], [[100, 100, 100], [100, 100, 100], [88, 88, 88]], 82, 22);

// 3D Unfolding Schedule Module (1.90s): 「12月28日(月) 午前10:55 キックオフ」
var c2Sched = addExtruded3DPanel(cut2, "C2_Schedule3D", 1360, 152, 28, COL_WHITE, COL_SILVER, COL_RED, 5, 6, [W*0.5, 575, -10], null);
addLightSweep(c2Sched.front, 2.55, 3.8, -150, 1500, 120, 60, -22);
var c2SchedTag = addSkewRectShape(cut2, "C2_KickoffTag", 280, 102, 18, COL_RED, null, 0, true, c2Sched.rig, [-490, 0, -6]);
addStyledText(cut2, "C2_Txt_KOTag", "KICK OFF", FONT_EN_ITAL, 42, COL_WHITE, 22, null, 0, true, c2SchedTag, [-4, 2, -6]);
addStyledText(cut2, "C2_Txt_DateTime", "12月28日(月) 午前10:55 キックオフ", FONT_JP_BLACK, 50, COL_TEXT_DARK, 12, null, 0, true, c2Sched.rig, [155, 2, -10]);
animProp(c2Sched.rig.property("X Rotation"), [1.90, 2.48], [88, 0], 86, 18);
animProp(c2Sched.rig.property("Position"),   [1.90, 2.48], [[W*0.5, 660, 120], [W*0.5, 575, -10]], 85, 20);
revealSubtree(cut2, c2Sched.rig, 1.88, 0.14);

// Bottom Broadcast Channel 3D Homage Module (3.15s): 「J SPORTS 4 で生中継！」
var c2JsRig = cut2.layers.addNull();
c2JsRig.name = "C2_JSPORTS4_Rig";
c2JsRig.threeDLayer = true;
c2JsRig.property("Anchor Point").setValue([0, 0, 0]);
c2JsRig.property("Position").setValue([W*0.5, 795, -25]);

var c2JsBlock = addExtruded3DPanel(cut2, "C2_JS4_Block", 580, 128, 24, COL_BLACK, COL_METAL_DARK, COL_RED, 5, 6, [-240, 0, 0], c2JsRig);
addLightSweep(c2JsBlock.front, 3.85, 5.1, -120, 720, 100, 85, -24);
var c2JsRedBar = addSkewRectShape(cut2, "C2_JS4_RedStripe", 110, 90, 16, COL_RED, null, 0, true, c2JsBlock.rig, [205, 0, -6]);
addStyledText(cut2, "C2_Txt_JSPORTS", "J SPORTS", FONT_EN_ITAL, 70, COL_WHITE, 18, null, 0, true, c2JsBlock.rig, [-58, 3, -10]);
addStyledText(cut2, "C2_Txt_4", "4", FONT_EN_ITAL, 80, COL_WHITE, 0, null, 0, true, c2JsRedBar, [-4, 3, -6]);

var c2LiveBlock = addExtruded3DPanel(cut2, "C2_Live_Block", 450, 128, 24, COL_RED, COL_RED_DARK, COL_WHITE, 5, 6, [295, 0, 0], c2JsRig);
addStyledText(cut2, "C2_Txt_Live", "で生中継！", FONT_JP_BLACK, 62, COL_WHITE, 22, null, 0, true, c2LiveBlock.rig, [0, 3, -10]);

animProp(c2JsRig.property("Position"),   [3.15, 3.72], [[W*0.5, 860, -520], [W*0.5, 795, -25]], 88, 18);
animProp(c2JsRig.property("Y Rotation"), [3.15, 3.78], [140, 0], 85, 20);
revealSubtree(cut2, c2JsRig, 3.12, 0.16);

var c2Flash = cut2.layers.addSolid(COL_WHITE, "C2_ClashFlash", W, H, 1.0, 0.40);
c2Flash.startTime = 0.36;
animProp(c2Flash.property("Opacity"), [0.36, 0.43, 0.72], [0, 75, 0], 65, 25);

// ============================================================================
// 4. CUT 3 (0:12 - 0:20 / 8.0s): 白背景反転 / 3Dコース切替インフォグラフィック
// ============================================================================
var cut3 = proj.items.addComp("CUT03_CourseSwitch_3D", W, H, 1.0, 8.0, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

addGradientBG(cut3, "BG_WhiteStudio", COL_WHITE, [0.89, 0.92, 0.96], 8.0);

var c3BgBeam1 = addSkewRectShape(cut3, "C3_BgBand1", 1900, 180, 160, [0.91, 0.95, 0.98], null, 0, true, null, [W*0.5, 240, 420]);
c3BgBeam1.property("Z Rotation").setValue(-8);
var c3BgBeam2 = addSkewRectShape(cut3, "C3_BgBand2", 1800, 120, 140, [0.88, 0.97, 0.93], null, 0, true, null, [W*0.5, 860, 380]);
c3BgBeam2.property("Z Rotation").setValue(-8);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 1.6, 3.8, 6.2, 8.0], [-9, -5, 6, 2, -2], 72, 35);
animProp(cam3.rig.property("X Rotation"), [0.0, 3.5, 8.0], [3, -1.5, 1.5], 70, 35);
animProp(cam3.cam.property("Position"),   [0.0, 1.4, 3.8, 8.0], [[0, 0, -2260], [0, 0, -2160], [0, 0, -2120], [0, 0, -2160]], 70, 35);

// Top 3D Header Bar: 「cvn「シンプルコース」ご契約中の方へ」（cvnと他文字の高さを揃えて大きく）
var c3Header = addExtruded3DPanel(cut3, "C3_Header3D", 1580, 126, 26, COL_NAVY_MID, COL_METAL_DARK, COL_CVN_GREEN, 4, 6, [W*0.5, 148, 0], null);
addLightSweep(c3Header.front, 0.75, 2.0, -120, 1740, 120, 65, -24);
var c3HdrMainSize = 64;
var c3HdrMain = addStyledText(cut3, "C3_Txt_Header_Main", "「シンプルコース」ご契約中の方へ", FONT_JP_BLACK, c3HdrMainSize, COL_WHITE, 8, null, 0, true, c3Header.rig, [0, 2, -10]);
var rC3Main = c3HdrMain.sourceRectAtTime(0, false);
var c3HdrCvn = addStyledText(cut3, "C3_Txt_Header_CVN", "cvn", FONT_JP_BLACK, c3HdrMainSize, COL_WHITE, 12, null, 0, true, c3Header.rig, [0, 2, -10]);
var rC3CvnInit = c3HdrCvn.sourceRectAtTime(0, false);
var c3CvnScaledSize = Math.round(c3HdrMainSize * (rC3Main.height / Math.max(1, rC3CvnInit.height)));
var tdCvnProp = c3HdrCvn.property("ADBE Text Properties").property("ADBE Text Document");
var tdCvnDoc = tdCvnProp.value;
tdCvnDoc.fontSize = c3CvnScaledSize;
tdCvnProp.setValue(tdCvnDoc);
var rC3Cvn = c3HdrCvn.sourceRectAtTime(0, false);
c3HdrCvn.property("Anchor Point").setValue([rC3Cvn.left + rC3Cvn.width * 0.5, rC3Cvn.top + rC3Cvn.height * 0.5, 0]);
var c3HdrGap = 10;
var c3HdrTotalW = rC3Cvn.width + c3HdrGap + rC3Main.width;
if (c3HdrTotalW > 1460) {
    var shrink = 1460 / c3HdrTotalW;
    c3HdrCvn.property("Scale").setValue([shrink * 100, shrink * 100, 100]);
    c3HdrMain.property("Scale").setValue([shrink * 100, shrink * 100, 100]);
    c3HdrTotalW = 1460;
    c3HdrCvn.property("Position").setValue([-c3HdrTotalW * 0.5 + (rC3Cvn.width * shrink) * 0.5, 2, -10]);
    c3HdrMain.property("Position").setValue([c3HdrTotalW * 0.5 - (rC3Main.width * shrink) * 0.5, 2, -10]);
} else {
    c3HdrCvn.property("Position").setValue([-c3HdrTotalW * 0.5 + rC3Cvn.width * 0.5, 2, -10]);
    c3HdrMain.property("Position").setValue([c3HdrTotalW * 0.5 - rC3Main.width * 0.5, 2, -10]);
}
animProp(c3Header.rig.property("Position"),   [0.08, 0.65], [[W*0.5, 70, -260], [W*0.5, 148, 0]], 86, 20);
animProp(c3Header.rig.property("X Rotation"), [0.08, 0.65], [-68, 0], 86, 20);
revealSubtree(cut3, c3Header.rig, 0.06, 0.14);

// Left 3D Card: シンプルコース
var c3CardSimple = addExtruded3DPanel(cut3, "C3_CardSimple", 510, 305, 24, [0.95, 0.97, 0.99], [0.68, 0.74, 0.82], COL_NAVY_LIGHT, 6, 8, [450, 515, 20], null);
var c3SimpleTag = addSkewRectShape(cut3, "C3_SimpleTag", 260, 52, 12, COL_METAL_DARK, null, 0, true, c3CardSimple.rig, [0, -94, -7]);
addStyledText(cut3, "C3_Txt_CurPlan", "現在のコース", FONT_JP_BOLD, 28, COL_WHITE, 40, null, 0, true, c3SimpleTag, [0, 1, -6]);
addStyledText(cut3, "C3_Txt_Simple", "シンプル\rコース", FONT_JP_BLACK, 64, COL_TEXT_DARK, 15, null, 0, true, c3CardSimple.rig, [0, 24, -10]);
animProp(c3CardSimple.rig.property("Position"),   [0.70, 1.32, 2.6, 3.2], [[210, 515, 120], [460, 515, 0], [460, 515, 0], [445, 515, 45]], 84, 22);
animProp(c3CardSimple.rig.property("Y Rotation"), [0.70, 1.35, 3.2], [72, 10, 14], 84, 22);
revealSubtree(cut3, c3CardSimple.rig, 0.68, 0.16);

// Center 3D Morphing Triple Chevrons (▶ ▶ ▶)
var c3ArrowRig = cut3.layers.addNull();
c3ArrowRig.name = "C3_Arrows3D_Rig";
c3ArrowRig.threeDLayer = true;
c3ArrowRig.property("Anchor Point").setValue([0, 0, 0]);
c3ArrowRig.property("Position").setValue([855, 515, -25]);

for (var a = 0; a < 3; a++) {
    var chv = cut3.layers.addShape();
    chv.name = "C3_Chevron3D_" + a;
    chv.threeDLayer = true;
    chv.motionBlur = true;
    attachToParent(chv, c3ArrowRig, [0, 0, 0]);
    var cCont = chv.property("ADBE Root Vectors Group");
    var cGrp = cCont.addProperty("ADBE Vector Group");
    var cv = cGrp.property("ADBE Vectors Group");
    var cp = cv.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");
    var cs = new Shape();
    cs.vertices = [[-26, -64], [10, -64], [46, 0], [10, 64], [-26, 64], [10, 0]];
    cs.closed = true;
    cp.setValue(cs);
    var cFill = cv.addProperty("ADBE Vector Graphic - Fill");
    cFill.property("ADBE Vector Fill Color").setValue(a === 2 ? COL_RED : (a === 1 ? COL_RED_BRIGHT : COL_CVN_GREEN));
    addDropShadow(chv, 110, 8, 12, 135);

    var t0 = 1.90 + a * 0.14;
    var xTarget = -66 + a * 68;
    chv.inPoint = t0;
    animProp(chv.property("Position"),   [t0, t0 + 0.42], [[xTarget - 110, 0, -220], [xTarget, 0, -a * 14]], 86, 20);
    animProp(chv.property("Y Rotation"), [t0, t0 + 0.42], [-90, 0], 86, 20);
    animProp(chv.property("Opacity"),    [t0, t0 + 0.12], [0, 100], 50, 50);
    animProp(chv.property("Scale"), [t0 + 0.5, t0 + 1.0, t0 + 1.5, t0 + 2.0, t0 + 2.5], [[100,100,100], [116,116,116], [100,100,100], [116,116,116], [100,100,100]], 60, 60);
}

// Right Hero 3D Extruded Upgrade Card: 「サテライトコース」
var c3CardSat = addExtruded3DPanel(cut3, "C3_CardSatellite", 630, 340, 26, COL_NAVY_MID, COL_CVN_GREEN_D, COL_CVN_GREEN, 7, 8, [1355, 515, -20], null);
addLightSweep(c3CardSat.front, 3.10, 4.45, -120, 820, 120, 80, -24);
addDropShadow(c3CardSat.front, 150, 18, 32, 135);

var c3SatBadge = addExtruded3DPanel(cut3, "C3_SatBadge", 440, 58, 16, COL_RED, COL_RED_DARK, COL_WHITE, 3, 5, [0, -112, -18], c3CardSat.rig);
addStyledText(cut3, "C3_Txt_JS4OK", "J SPORTS 4 視聴OK!", FONT_JP_BLACK, 33, COL_WHITE, 18, null, 0, true, c3SatBadge.rig, [0, 2, -9]);

addStyledText(cut3, "C3_Txt_Sat", "サテライト\rコース", FONT_JP_BLACK, 74, COL_WHITE, 18, null, 0, true, c3CardSat.rig, [0, 12, -12]);

var c3SatBar = addSkewRectShape(cut3, "C3_SatBottomBar", 510, 46, 12, COL_CVN_GREEN, null, 0, true, c3CardSat.rig, [0, 122, -9]);
addStyledText(cut3, "C3_Txt_ChangeOK", "への変更で視聴OK！", FONT_JP_BLACK, 29, COL_WHITE, 26, null, 0, true, c3SatBar, [0, 1, -6]);

// Enter smoothly from right-rear (+Z) so perspective never magnifies into header ribbon!
animProp(c3CardSat.rig.property("Position"),   [2.30, 2.98], [[1780, 515, 160], [1355, 515, -20]], 88, 18);
animProp(c3CardSat.rig.property("Y Rotation"), [2.30, 3.05], [-85, -9], 86, 20);
animProp(c3CardSat.rig.property("Scale"),      [2.30, 2.95, 3.15], [[72, 72, 72], [103, 103, 103], [100, 100, 100]], 86, 20);
revealSubtree(cut3, c3CardSat.rig, 2.28, 0.16);

// Bottom 3D Info Banner (unfolds on X-axis at 4.30s): 「POINT フリーアクセスへお電話ください」
var c3StbBar = addExtruded3DPanel(cut3, "C3_Point_Banner", 1380, 114, 24, COL_WHITE, [0.76, 0.82, 0.89], COL_CVN_GREEN, 5, 6, [W*0.5, 865, -10], null);
addDropShadow(c3StbBar.front, 90, 12, 22, 135);
var c3TagW = 215;
var c3TagGap = 36;
var c3TxtPoint = addStyledText(cut3, "C3_Txt_PointCall", "フリーアクセスへお電話ください", FONT_JP_BLACK, 52, COL_TEXT_DARK, 18, null, 0, true, c3StbBar.rig, [0, 2, -10]);
var rC3Pt = c3TxtPoint.sourceRectAtTime(0, false);
var c3PtTotalW = c3TagW + c3TagGap + rC3Pt.width;
var c3TagX = -c3PtTotalW * 0.5 + c3TagW * 0.5;
var c3TxtX =  c3PtTotalW * 0.5 - rC3Pt.width * 0.5;
var c3CheckTag = addSkewRectShape(cut3, "C3_EasyTag", c3TagW, 68, 14, COL_CVN_GREEN, null, 0, true, c3StbBar.rig, [c3TagX, 0, -7]);
addStyledText(cut3, "C3_Txt_EasyTag", "POINT", FONT_EN_ITAL, 38, COL_WHITE, 36, null, 0, true, c3CheckTag, [-2, 2, -6]);
c3TxtPoint.property("Position").setValue([c3TxtX, 2, -10]);
animProp(c3StbBar.rig.property("X Rotation"), [4.30, 4.88], [88, 0], 86, 18);
animProp(c3StbBar.rig.property("Position"),   [4.30, 4.88], [[W*0.5, 935, 120], [W*0.5, 865, -10]], 86, 18);
revealSubtree(cut3, c3StbBar.rig, 4.28, 0.14);

// ============================================================================
// 5. CUT 4 (0:20 - 0:27 / 7.0s): コース変更のお申し込みは今すぐ！ / フリーアクセス番号ロゴ（QRなし）
// ============================================================================
var cut4 = proj.items.addComp("CUT04_PhoneApply_3D", W, H, 1.0, 7.0, FPS);
cut4.parentFolder = fCuts;
cut4.motionBlur = true;
cut4.shutterAngle = 180;

addDark3DStadiumSpace(cut4, 7.0, "FREE ACCESS");
var cam4 = add3DCameraRig(cut4, "Cut4");
animProp(cam4.rig.property("Y Rotation"), [0.0, 1.8, 4.5, 7.0], [-10, -3, 5, 8], 72, 35);
animProp(cam4.rig.property("X Rotation"), [0.0, 3.0, 7.0], [4, 0, -2], 70, 35);
animProp(cam4.cam.property("Position"),   [0.0, 0.9, 4.0, 7.0], [[0, 0, -2300], [0, 0, -2140], [0, 0, -2080], [0, 0, -2020]], 75, 35);

// Top 3D Extruded Headline Banner: 「コース変更のお申し込みは今すぐ！」
var c4Head = addExtruded3DPanel(cut4, "C4_Header3D", 1380, 116, 26, COL_RED, COL_RED_DARK, COL_WHITE, 5, 6, [W*0.5, 172, -10], null);
addLightSweep(c4Head.front, 0.78, 2.05, -150, 1550, 120, 75, -24);
addStyledText(cut4, "C4_Txt_Now", "コース変更のお申し込みは今すぐ！", FONT_JP_BLACK, 64, COL_WHITE, 18, null, 0, true, c4Head.rig, [0, 3, -10]);
animProp(c4Head.rig.property("Position"),   [0.10, 0.68], [[W*0.5, 80, -480], [W*0.5, 172, -10]], 86, 20);
animProp(c4Head.rig.property("X Rotation"), [0.10, 0.68], [-72, 0], 86, 20);
revealSubtree(cut4, c4Head.rig, 0.08, 0.14);

// Center 3D Extruded FreeAccess Phone Logo Plate (replaces 24H ONLINE / Web CTA)
var c4UiRig = cut4.layers.addNull();
c4UiRig.name = "C4_FreeAccess3D_Rig";
c4UiRig.threeDLayer = true;
c4UiRig.property("Anchor Point").setValue([0, 0, 0]);
c4UiRig.property("Position").setValue([W*0.5, 505, -20]);

var c4Panel = addExtruded3DPanel(cut4, "C4_PhonePlate", 1380, 315, 28, COL_WHITE, COL_CVN_GREEN_D, COL_CVN_GREEN, 6, 8, [0, 0, 0], c4UiRig);
addDropShadow(c4Panel.front, 160, 18, 34, 135);
addLightSweep(c4Panel.front, 2.1, 3.6, -150, 1550, 140, 60, -24);

// Clean sports-broadcast accent bars at top & bottom of white plate
addSkewRectShape(cut4, "C4_PlateTopBar", 1330, 12, 4, COL_CVN_GREEN, null, 0, true, c4UiRig, [10, -138, -7]);
addSkewRectShape(cut4, "C4_PlateBotBar", 1330, 10, 4, COL_NAVY_MID,  null, 0, true, c4UiRig, [-10, 138, -7]);

// Supplied FreeAccess Number Logo (0800-800-2794) centered large on 3D plate
var c4FaLogo = cut4.layers.add(pcFa);
c4FaLogo.name = "C4_FreeAccess_0800_Logo";
c4FaLogo.threeDLayer = true;
c4FaLogo.collapseTransformation = false;
c4FaLogo.motionBlur = true;
attachToParent(c4FaLogo, c4UiRig, [-3, 0, -16]);
animProp(c4FaLogo.property("Scale"), [2.6, 2.85, 3.08, 4.6, 4.85, 5.08], [[90,90,100], [94,94,100], [90,90,100], [90,90,100], [94,94,100], [90,90,100]], 75, 35);

// Animate FreeAccess Plate Rig AFTER children + hide before 1.12s
animProp(c4UiRig.property("Position"),   [1.15, 1.85], [[W*0.5, 515, -800], [W*0.5, 505, -20]], 86, 20);
animProp(c4UiRig.property("Y Rotation"), [1.15, 1.92, 6.8], [52, -5, 5], 84, 25);
revealSubtree(cut4, c4UiRig, 1.12, 0.16);

// Bottom Pulsing Red Urgency 3D Alert Ribbon (3.25s): 「※試合直前は混雑します。お早めに！」
var c4UrgRig = addExtruded3DPanel(cut4, "C4_Urgency3D", 1380, 112, 24, [0.16, 0.02, 0.04], COL_RED_DARK, COL_RED_BRIGHT, 5, 6, [W*0.5, 840, -15], null);
var c4PulseGlow = addSkewRectShape(cut4, "C4_UrgencyPulse", 1392, 122, 25, null, COL_RED_BRIGHT, 8, true, c4UrgRig.rig, [0, 0, -5]);
addGlow(c4PulseGlow, 25, 42, 1.4);
animProp(c4PulseGlow.property("Opacity"), [3.25, 3.8, 4.3, 4.8, 5.3, 5.8, 6.3, 6.8], [0, 50, 100, 45, 100, 45, 100, 75], 50, 50);

var c4WarnTag = addSkewRectShape(cut4, "C4_WarnTag", 205, 66, 14, COL_RED, null, 0, true, c4UrgRig.rig, [-540, 0, -8]);
addStyledText(cut4, "C4_Txt_Warn", "お早めに!", FONT_JP_BLACK, 33, COL_WHITE, 10, null, 0, true, c4WarnTag, [0, 2, -6]);
addStyledText(cut4, "C4_Txt_Congest", "※試合直前は混雑します。お早めに！", FONT_JP_BLACK, 50, COL_WHITE, 18, null, 0, true, c4UrgRig.rig, [110, 2, -10]);
animProp(c4UrgRig.rig.property("X Rotation"), [3.25, 3.82], [88, 0], 86, 18);
revealSubtree(cut4, c4UrgRig.rig, 3.22, 0.16);

// ============================================================================
// 6. CUT 5 (0:27 - 0:30 / 3.0s+hold): 純白背景センター固定 [cvnロゴ] + [フリーアクセスロゴ] のみ
//    duration=4.0s so 900th frame of mainComp & post-leader 10f hold reuse identical static frame
// ============================================================================
var cut5 = proj.items.addComp("CUT05_Closing_CVN", W, H, 1.0, 4.0, FPS);
cut5.parentFolder = fCuts;

cut5.layers.addSolid(COL_WHITE, "BG_PureWhite", W, H, 1.0, 4.0);

var c5Cvn = cut5.layers.add(pcCvn);
c5Cvn.name = "CVN_MainColor_Logo";
c5Cvn.collapseTransformation = true;
// Matched visual pixel width = 1060px centered at x=960 (compensates +4.3px vector bbox offset at 100.14%)
c5Cvn.property("Position").setValue([W * 0.5 - 4.3, 405]);
animProp(c5Cvn.property("Scale"),   [0.00, 0.48], [[94.0, 94.0], [100.14, 100.14]], 82, 20);
animProp(c5Cvn.property("Opacity"), [0.00, 0.34], [0, 100], 60, 35);

var c5Fa = cut5.layers.add(pcFa);
c5Fa.name = "FreeAccess_0800_Logo";
c5Fa.collapseTransformation = true;
// Matched visual pixel width = 1060px centered at x=960 (compensates +2.4px vector bbox offset at 82.06%)
c5Fa.property("Position").setValue([W * 0.5 - 2.4, 698]);
animProp(c5Fa.property("Scale"),   [0.08, 0.52], [[77.0, 77.0], [82.06, 82.06]], 82, 20);
animProp(c5Fa.property("Opacity"), [0.08, 0.42], [0, 100], 60, 35);

// ============================================================================
// 7. MAIN CM BODY COMPOSITION (30s00f = 900 frames @ 29.97fps / 1920x1080) + TRANSITIONS + MASTER AUDIO
// ============================================================================
var FD_EXACT = 1001.0 / 30000.0;
var mainComp = proj.items.addComp("CVN_Iida_Rugby_CM_30s", W, H, 1.0, 900 * FD_EXACT, FPS);
var fd = mainComp.frameDuration;
mainComp.duration = 900 * fd;
mainComp.motionBlur = true;
mainComp.shutterAngle = 180;

var lCut1 = mainComp.layers.add(cut1); lCut1.startTime = 0.0;
var lCut2 = mainComp.layers.add(cut2); lCut2.startTime = 6.0;
var lCut3 = mainComp.layers.add(cut3); lCut3.startTime = 12.0;
var lCut4 = mainComp.layers.add(cut4); lCut4.startTime = 20.0;
var lCut5 = mainComp.layers.add(cut5); lCut5.startTime = 27.0;

function addSlashTransition(tCenter, colMain, colAccent, idx) {
    var s1 = addSkewRectShape(mainComp, "Trans_SlashA_" + idx, 2500, 1300, 340, colMain, null, 0, false, null, [W*0.5, H*0.5]);
    s1.inPoint = tCenter - 0.22;
    s1.outPoint = tCenter + 0.26;
    animProp(s1.property("Position"), [tCenter - 0.20, tCenter, tCenter + 0.22], [[-1550, H*0.5], [W*0.5, H*0.5], [W + 1550, H*0.5]], 45, 45);

    var s2 = addSkewRectShape(mainComp, "Trans_SlashB_" + idx, 520, 1300, 340, colAccent, null, 0, false, null, [W*0.5, H*0.5]);
    s2.inPoint = tCenter - 0.16;
    s2.outPoint = tCenter + 0.28;
    animProp(s2.property("Position"), [tCenter - 0.14, tCenter + 0.04, tCenter + 0.24], [[-1400, H*0.5], [W*0.5, H*0.5], [W + 1400, H*0.5]], 45, 45);
}

addSlashTransition(6.0,  COL_RED,       COL_WHITE,     1);
addSlashTransition(12.0, COL_WHITE,     COL_CVN_GREEN, 2);
addSlashTransition(20.0, COL_NAVY_DARK, COL_RED,       3);
addSlashTransition(27.0, COL_WHITE,     COL_CVN_GREEN, 4);

var audioLayer = mainComp.layers.add(masterAudioItem);
audioLayer.name = "Master_Audio_30s_48k24b";
audioLayer.startTime = 0.0;

// ============================================================================
// 8. BROADCAST MASTER WITH PRE/POST 3s LEADER FRAMES (36s00f = 1080 frames @ 29.97fps)
//    - Pre  3s (90f):  0..79  (80f) HD Color Bars + 80..89 (10f) CM Body First Frame (f90) Hold [Silent]
//    - Body 30s (900f): 90..989 (900f) CVN_Iida_Rugby_CM_30s [Master Audio Synced]
//    - Post 3s (90f):  990..999 (10f) CUT05 Logo+FreeAccess Hold + 1000..1079 (80f) HD Color Bars [Silent]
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
mPostHold.startTime = 990 * fd - 2.0; // static fully settled CUT5 logo+freeAccess frame (t=2.0s..2.33s)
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
if (!finalFolder.exists) {
    finalFolder.create();
}
var aepFile = new File(FINAL_DIR + "/CVN_Iida_Rugby_CM_30s.aep");
proj.save(aepFile);

try { masterComp.openInViewer(); } catch (_e) {}

app.endUndoGroup();

return JSON.stringify({
    ok: true,
    version: "v6_with_3s_leaders_pre_firstframe_hold",
    aeVersion: app.version,
    mainComp: mainComp.name,
    mainFrames: Math.round(mainComp.duration / fd),
    masterComp: masterComp.name,
    masterFrames: Math.round(masterComp.duration / fd),
    width: masterComp.width,
    height: masterComp.height,
    fps: masterComp.frameRate,
    frameDuration: fd,
    duration: masterComp.duration,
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

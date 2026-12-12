// ============================================================================
// CVN 飯田高校 全国高校ラグビー出場「J SPORTS 4 生中継告知」30秒TVCM (Dynamic v2)
// Based on J SPORTS Official YouTube Broadcast Study (6 Promos Frame-by-Frame):
//   1. Typo-Window Portal Breakthrough (Giant "IIDA" Alpha Track Matte -> Z-Zoom Through)
//   2. 5-Slice Diagonal Photo Assembly from All 4 Screen Edges + Spot-Green -> Full-Color Explosion
//   3. 3-Layer Z-Axis Sandwich (Telephoto Soft BG x Giant Traversing "IIDA" / "HANAZONO" x Cutout Players)
//   4. Pseudo Multi-Camera 3-Panel Slant Split (Opposite Slide Directions) -> 2.5D Cutout + Echo Trails + Giant Ticker
//   5. Rapid 4-Beat Full-Screen Typo Strobe (0.22s/beat) -> SV-League Vertical Giant Kanji x Cutout Matchup Clash
//   6. Active Slanted Photo Slits flanking Ultra-Crisp Call CTA (0800-800-2794) + Pure White CUT5 Complete Hold
//   - Strict Broadcast Spec: 30.00s Body (900f) + Pre/Post 3s Leaders (36.00s = 1080f @ 29.97fps)
//   - ZERO face/uniform alteration (Photoshop pixel-exact cutout), ZERO forbidden words, 90% title-safe
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// ============================================================================

app.beginUndoGroup("Build CVN Iida Rugby 30s Dynamic v2 CM");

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

// Broadcast Palette (0..1 RGB)
var COL_WHITE       = [1.000, 1.000, 1.000]; // #FFFFFF Pure White
var COL_OFFWHITE    = [0.960, 0.972, 0.992]; // #F5F8FD Satin Studio White
var COL_ICE_SHADOW  = [0.850, 0.882, 0.945]; // #D9E1F1 Origami Shadow
var COL_INDIGO_DEEP = [0.043, 0.078, 0.220]; // #0B1438 Deep Broadcast Navy
var COL_INDIGO_MID  = [0.102, 0.180, 0.478]; // #1A2E7A Royal Indigo
var COL_INDIGO_LT   = [0.220, 0.330, 0.720]; // #3854B8 Highlight Indigo
var COL_RED         = [0.902, 0.000, 0.090]; // #E60017 J SPORTS Crimson
var COL_RED_BRIGHT  = [1.000, 0.145, 0.215]; // #FF2537 Energy Crimson
var COL_RED_DEEP    = [0.560, 0.000, 0.055]; // #8F000E Deep Red Fold
var COL_SLATE_DARK  = [0.086, 0.118, 0.200]; // #161E33 Dark Ink
var COL_CVN_GREEN   = [0.000, 0.650, 0.395]; // #00A665 CVN / Iida Emerald
var COL_CVN_GREEN_B = [0.000, 0.860, 0.525]; // #00DB86 Luminous Emerald Accent
var COL_CVN_GREEN_D = [0.000, 0.400, 0.245]; // #00663E Deep Emerald Fold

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
    var iIn = (typeof inInf === "number") ? inInf : 88;
    var iOut = (typeof outInf === "number") ? outInf : 16;
    for (var i = 0; i < times.length; i++) {
        prop.setValueAtTime(times[i], vals[i]);
    }
    for (var k = 1; k <= prop.numKeys; k++) {
        setEase(prop, k, iIn, iOut);
    }
}

function setAlphaMatte(targetLayer, matteLayer) {
    // Move matteLayer directly above targetLayer for full compatibility across AE versions
    try { matteLayer.moveBefore(targetLayer); } catch (e0) {}
    try {
        if (typeof targetLayer.setTrackMatte === "function") {
            targetLayer.setTrackMatte(matteLayer, TrackMatteType.ALPHA);
            matteLayer.enabled = false;
            return;
        }
    } catch (e1) {
        effectLog.push("MATTE_NEW_API:" + e1.toString());
    }
    try {
        targetLayer.trackMatteType = TrackMatteType.ALPHA;
        matteLayer.enabled = false;
    } catch (e2) {
        effectLog.push("MATTE_LEGACY:" + e2.toString());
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
        fx.property(2).setValue(opacity !== undefined ? opacity : 110);
        fx.property(3).setValue(dirDeg !== undefined ? dirDeg : 145);
        fx.property(4).setValue(dist !== undefined ? dist : 16);
        fx.property(5).setValue(softness !== undefined ? softness : 32);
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
        fx.property(4).setValue(widthPx || 115);
        var pk = intensity || 58;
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
    if (typeof opts.leading === "number") {
        try { td.leading = opts.leading; } catch (e) {}
    }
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
    var fold = addSlantPoly(comp, name + "_FoldBack", w * 0.98, h * 0.86, sk * 0.86, foldCol, null, 0, true, rig, [-24, h * 0.15, 24]);
    var face = addSlantPoly(comp, name + "_MainFace", w, h, sk, mainCol, null, 0, true, rig, [0, 0, 0]);
    addSoftShadow(face, 95, 16, 34, 145, [0.03, 0.06, 0.16]);
    var accent = null;
    if (accentCol) {
        var ah = Math.max(10, Math.min(20, h * 0.12));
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
    addSoftShadow(front, 115, 16, 32, 145, [0.04, 0.07, 0.20]);

    var txt = null;
    if (textStr) {
        txt = addKineticText(comp, name + "_Txt", textStr, fontPS, fontSize, txtCol, {
            is3D: true, italic: (italicTxt !== false), tracking: 16, parent: rig, pos: [0, 2, -8]
        });
    }
    return { rig: rig, front: front, txt: txt };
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
    var a = ampPx || 24;
    var p = shakeRig.property("Position");
    var cx = W * 0.5, cy = H * 0.5;
    var pts = [
        [tHit - 0.02, [cx, cy, 0]],
        [tHit + 0.01, [cx + a, cy - a * 0.72, -35]],
        [tHit + 0.05, [cx - a * 0.78, cy + a * 0.58, 18]],
        [tHit + 0.09, [cx + a * 0.48, cy - a * 0.36, -12]],
        [tHit + 0.14, [cx - a * 0.22, cy + a * 0.16, 4]],
        [tHit + 0.20, [cx, cy, 0]]
    ];
    for (var i = 0; i < pts.length; i++) {
        p.setValueAtTime(pts[i][0], pts[i][1]);
    }
}

function addSpeedStreaks(comp, prefix, tBurst, durBurst, colA, colB, zDepth) {
    var specs = [
        { y: 150, h: 14, w: 1020, x0: -1020, x1: 2920, col: colA, op: 88, dt: 0.00 },
        { y: 315, h: 7,  w: 1240, x0: 2920,  x1: -1060, col: colB, op: 78, dt: 0.03 },
        { y: 745, h: 16, w: 1120, x0: -1060, x1: 2960, col: colB, op: 82, dt: 0.02 },
        { y: 915, h: 9,  w: 960,  x0: 2860,  x1: -960, col: colA, op: 80, dt: 0.05 }
    ];
    for (var i = 0; i < specs.length; i++) {
        var sp = specs[i];
        var st = addSlantPoly(comp, prefix + "_Streak_" + i, sp.w, sp.h, 30, sp.col, null, 0, true, null, [sp.x0, sp.y, zDepth || -220]);
        st.inPoint = tBurst + sp.dt;
        st.outPoint = tBurst + sp.dt + durBurst + 0.10;
        st.property("Opacity").setValue(sp.op);
        animProp(st.property("Position"), [st.inPoint, st.inPoint + durBurst], [[sp.x0, sp.y, zDepth || -220], [sp.x1, sp.y, zDepth || -220]], 35, 35);
    }
}

function addShutterFlash(comp, name, tPeak, peakOp, durComp, colFlash) {
    var fl = comp.layers.addSolid(colFlash || COL_WHITE, name, W, H, 1.0, durComp);
    fl.blendingMode = BlendingMode.ADD;
    var op = fl.property("Opacity");
    op.setValueAtTime(Math.max(0, tPeak - 0.05), 0);
    op.setValueAtTime(tPeak, peakOp || 68);
    op.setValueAtTime(tPeak + 0.20, 0);
    setEase(op, 2, 25, 84);
    fl.inPoint = Math.max(0, tPeak - 0.06);
    fl.outPoint = tPeak + 0.24;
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
// 1. IMPORT ALL ASSETS (INCLUDING v2 NON-DESTRUCTIVE CUTOUT / CLEAN BG / SPOT / ECHO)
// ============================================================================
var cvnAiItem         = importAsset("assets/cvn_logo_ver8.ai");
var faAiItem          = importAsset("assets/freeAccess_logo.ai");
var colorBarsItem     = importAsset("assets/smpte_hd_colorbars_1920x1080.png");
var photoHeroItem     = importAsset("assets/photo_hero_1920.png");
var photoPlateItem    = importAsset("assets/photo_closeup_iida_1920.png");
var photoIndigoItem   = importAsset("assets/photo_indigo_duotone_1920.png");
var photoFgItem       = importAsset("assets/photo_fg_players_1920.png");
var photoBgSoftItem   = importAsset("assets/photo_bg_stadium_soft_1920.png");
var photoSpotGrnItem  = importAsset("assets/photo_spot_green_1920.png");
var photoEchoEmItem   = importAsset("assets/photo_fg_echo_emerald_1920.png");
var photoEchoCrItem   = importAsset("assets/photo_fg_echo_crimson_1920.png");
var masterAudioItem   = importAsset("masters/cm_master_audio_30s_48k24b.wav");

// Vector-sharp cropped logo precomps (strictly identical to approved CUT5 hold spec)
var pcCvn = proj.items.addComp("PreComp_CVN_Logo", 1200, 300, 1.0, 20.0, FPS);
pcCvn.parentFolder = fPrecomps;
var cvnLayer = pcCvn.layers.add(cvnAiItem);
cvnLayer.name = "CVN_TopMainGreen_Vector";
cvnLayer.collapseTransformation = true;
cvnLayer.property("Anchor Point").setValue([135.0, 29.3]);
cvnLayer.property("Position").setValue([600, 150]);
cvnLayer.property("Scale").setValue([390, 390]);
addPolyMask(cvnLayer, "TopGreenLogoMask", [[-4, -4], [276, -4], [276, 78], [-4, 78]], 0);

var pcFa = proj.items.addComp("PreComp_FreeAccess_Logo", 1400, 200, 1.0, 20.0, FPS);
pcFa.parentFolder = fPrecomps;
var faLayer = pcFa.layers.add(faAiItem);
faLayer.name = "FreeAccess_0800_Vector";
faLayer.collapseTransformation = true;
faLayer.property("Anchor Point").setValue([292.7, 127.4]);
faLayer.property("Position").setValue([700, 100]);
faLayer.property("Scale").setValue([285, 285]);
addPolyMask(faLayer, "FreeAccessTightMask", [[50, 92], [536, 92], [536, 164], [50, 164]], 0);


// ============================================================================
// 2. CUT 1 (0.00s - 5.80s / 174f):
//    [PHASE A: 0.00s..0.46s] Giant "IIDA" Typo-Window Portal (Pre-10f Hold Frame = Iconic Poster!)
//      -> Full-color/spot rugby scrum visible INSIDE giant "IIDA" letters + crisp outline & red/emerald speed slashes!
//      -> Rapid Z-zoom breakthrough through the giant "IIDA" portal!
//    [PHASE B: 0.30s..0.94s] 5-Slice Diagonal Photo Assembly from TOP / BOTTOM / LEFT / RIGHT off-screen!
//      -> High-contrast Spot-Green slices fly in with motion blur -> SNAP into 1 unified frame at t=0.94s!
//    [PHASE C: 0.94s..5.80s] Flash + Camera Impact Shake -> Full-Color 3-LAYER Z-AXIS SANDWICH!
//      -> Z-Back (+220): Telephoto Soft Stadium BG (slow zoom)
//      -> Z-Mid  (+55):  GIANT "IIDA" & Outline "HANAZONO" TRAVERSING BEHIND THE PLAYERS!
//      -> Z-Front (0):   Photoshop Precision Cutout Players (faster 2.5D parallax push-in, 100% faces intact!)
//      -> Foreground:    "祝！花園出場" + "全国高校ラグビー 長野県代表" + Giant Bottom "飯田高校" Ribbon
//      -> ZERO unnatural dark left overlay!
// ============================================================================
var cut1 = proj.items.addComp("CUT01_Opening_DynamicV2", W, H, 1.0, 6.2, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

cut1.layers.addSolid(COL_INDIGO_DEEP, "C1_BG_DeepNavy", W, H, 1.0, 6.2);

var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.94, 2.40, 5.80], [0, 4.5, -2.5, -5.0], 84, 22);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.94, 5.80], [0, -1.5, 1.5], 80, 24);
animProp(cam1.cam.property("Position"),   [0.0, 0.94, 5.80], [[0, 0, -2050], [0, 0, -2020], [0, 0, -1840]], 75, 25);
addImpactShake(cam1.shakeRig, 0.94, 28);

// --- PHASE C: 3-LAYER Z-AXIS SANDWICH (starts instantaneously at t=0.94s on lock-in flash!) ---
// Z-Back (+220): Clean Telephoto Soft Stadium BG
var c1BgPlate = cut1.layers.add(photoBgSoftItem);
c1BgPlate.name = "C1_ZBack_StadiumSoftBG";
c1BgPlate.threeDLayer = true;
c1BgPlate.motionBlur = true;
c1BgPlate.inPoint = 0.92;
animProp(c1BgPlate.property("Position"), [0.92, 5.80], [[W * 0.5, H * 0.5, 220], [W * 0.5 + 32, H * 0.5 - 10, 220]], 20, 20);
animProp(c1BgPlate.property("Scale"),    [0.92, 5.80], [[121, 121, 100], [128, 128, 100]], 20, 20);

// Z-Mid-Far (+115): Giant Outline "HANAZONO" drifting Left -> Right behind players!
var c1MidOutline = addKineticText(cut1, "C1_ZMid_OutlineHANAZONO", "HANAZONO 106TH", FONT_EN_HEAVY, 235, null, {
    is3D: true, italic: true, tracking: 30, strokeCol: COL_CVN_GREEN_B, strokeW: 5, pos: [W * 0.5 - 240, 255, 115]
});
c1MidOutline.inPoint = 0.94;
c1MidOutline.property("Opacity").setValue(72);
animProp(c1MidOutline.property("Position"), [0.94, 1.55, 5.80], [[W * 0.5 - 780, 245, 115], [W * 0.5 - 120, 245, 115], [W * 0.5 + 240, 245, 115]], 88, 16);

// Z-Mid-Near (+52): MASSIVE "IIDA" traversing RIGHT -> LEFT directly BEHIND the rugby players!
var c1MidIida = addKineticText(cut1, "C1_ZMid_GiantIIDA_BehindPlayers", "IIDA", FONT_EN_HEAVY, 470, COL_WHITE, {
    is3D: true, italic: true, tracking: 46, strokeCol: COL_CVN_GREEN_B, strokeW: 10, pos: [W * 0.5 + 90, 425, 52]
});
c1MidIida.inPoint = 0.94;
c1MidIida.property("Opacity").setValue(94);
addSoftShadow(c1MidIida, 130, 18, 36, 145, [0.02, 0.04, 0.14]);
animProp(c1MidIida.property("Position"), [0.94, 1.65, 5.80], [[W * 0.5 + 1150, 428, 52], [W * 0.5 + 135, 428, 52], [W * 0.5 - 140, 428, 52]], 90, 14);

// Z-Mid Accent Slash (+40): Crimson & Emerald diagonal energy beam passing behind players
var c1MidBeam = addSlantPoly(cut1, "C1_ZMid_CrimsonBeam", 2600, 44, 12, COL_RED, null, 0, true, null, [W * 0.5, 510, 42]);
c1MidBeam.inPoint = 0.94;
c1MidBeam.property("Opacity").setValue(85);
animProp(c1MidBeam.property("Position"), [0.94, 1.48, 5.80], [[-1400, 510, 42], [W * 0.5, 510, 42], [W * 0.5 + 180, 510, 42]], 88, 16);

// Z-Front Echo (+14): Brief Emerald Energy Echo bursting outward from players on color explosion!
var c1EchoEm = cut1.layers.add(photoEchoEmItem);
c1EchoEm.name = "C1_ZFront_EmeraldEcho";
c1EchoEm.threeDLayer = true;
c1EchoEm.motionBlur = true;
c1EchoEm.blendingMode = BlendingMode.SCREEN;
c1EchoEm.inPoint = 0.94;
c1EchoEm.outPoint = 1.68;
animProp(c1EchoEm.property("Position"), [0.94, 1.55], [[W * 0.5, H * 0.5, 14], [W * 0.5 - 75, H * 0.5 - 14, 24]], 86, 18);
animProp(c1EchoEm.property("Scale"),    [0.94, 1.55], [[109, 109, 100], [122, 122, 100]], 86, 18);
animProp(c1EchoEm.property("Opacity"),  [0.94, 1.06, 1.62], [0, 88, 0], 60, 40);

// Z-Front (0): PRECISION CUTOUT PLAYERS (faster push-in than BG -> true 2.5D parallax depth!)
var c1FgPlayers = cut1.layers.add(photoFgItem);
c1FgPlayers.name = "C1_ZFront_PlayersCutout";
c1FgPlayers.threeDLayer = true;
c1FgPlayers.motionBlur = true;
c1FgPlayers.inPoint = 0.92;
addSoftShadow(c1FgPlayers, 95, 14, 28, 150, [0.02, 0.04, 0.12]);
animProp(c1FgPlayers.property("Position"), [0.92, 5.80], [[W * 0.5, H * 0.5, 0], [W * 0.5 - 32, H * 0.5 - 6, -45]], 24, 24);
animProp(c1FgPlayers.property("Scale"),    [0.92, 5.80], [[108, 108, 100], [118, 118, 100]], 24, 24);

// --- PHASE B: 5-SLICE DIAGONAL PHOTO ASSEMBLY FROM TOP / BOTTOM / LEFT / RIGHT (0.30s..0.96s) ---
var c1SliceRig = cut1.layers.addNull();
c1SliceRig.name = "C1_5SliceAssembly_Rig";
c1SliceRig.threeDLayer = true;
c1SliceRig.property("Anchor Point").setValue([0, 0, 0]);
c1SliceRig.property("Position").setValue([W * 0.5, H * 0.5, 0]);
c1SliceRig.property("Scale").setValue([108, 108, 100]);

// 5 slanted slices covering x = -220..2160; dx over 1080px height = 290px (half = 145px)
var sliceSpecs = [
    { name: "C1_Slice_1_LeftTop",   xL: -220, xR: 395,  p0: [-780, -860,  220], t0: 0.30, t1: 0.78 },
    { name: "C1_Slice_2_Bottom",    xL: 395,  xR: 780,  p0: [ -90, 1120, -140], t0: 0.35, t1: 0.82 },
    { name: "C1_Slice_3_TopHero",   xL: 780,  xR: 1170, p0: [  70,-1120, -220], t0: 0.40, t1: 0.86 },
    { name: "C1_Slice_4_Bottom",    xL: 1170, xR: 1555, p0: [ -70, 1120, -120], t0: 0.45, t1: 0.90 },
    { name: "C1_Slice_5_Right",     xL: 1555, xR: 2160, p0: [ 860, -480,  180], t0: 0.50, t1: 0.94 }
];
for (var s = 0; s < sliceSpecs.length; s++) {
    var sp = sliceSpecs[s];
    // Alternate Spot-Green & Full-Color slices for electric pre-explosion rhythm!
    var srcImg = (s % 2 === 0) ? photoSpotGrnItem : photoPlateItem;
    var slLyr = cut1.layers.add(srcImg);
    slLyr.name = sp.name;
    slLyr.threeDLayer = true;
    slLyr.motionBlur = true;
    attachToParent(slLyr, c1SliceRig, sp.p0);
    addPolyMask(slLyr, "DiagonalSlice", [
        [sp.xL + 145, -20],
        [sp.xR + 145, -20],
        [sp.xR - 145, H + 20],
        [sp.xL - 145, H + 20]
    ], 0);
    addSoftShadow(slLyr, 110, 16, 28, 135, [0.01, 0.02, 0.10]);
    slLyr.inPoint = sp.t0;
    slLyr.outPoint = 0.96;
    animProp(slLyr.property("Position"), [sp.t0, sp.t1], [sp.p0, [0, 0, 0]], 92, 10);
}

// --- PHASE A: GIANT "IIDA" TYPO-WINDOW PORTAL (0.00s..0.52s — ALSO PRE-10f HOLD FRAME!) ---
// Clean, dramatic broadcast poster at Frame 0: NO unnatural dark mask over half the photo!
var c1PortalBg = cut1.layers.addSolid(COL_INDIGO_DEEP, "C1_Portal_Backdrop", W, H, 1.0, 0.55);
c1PortalBg.inPoint = 0.0;
c1PortalBg.outPoint = 0.44;
animProp(c1PortalBg.property("Opacity"), [0.28, 0.44], [100, 0], 40, 40);

// Diagonal geometric broadcast frame accents visible at Frame 0
var c1PAccentL = addSlantPoly(cut1, "C1_Portal_AccentRedL", 32, 1450, 390, COL_RED, null, 0, false, null, [185, H * 0.5]);
c1PAccentL.outPoint = 0.44;
animProp(c1PAccentL.property("Position"), [0.04, 0.42], [[185, H * 0.5], [-380, H * 0.5]], 20, 88);

var c1PAccentR = addSlantPoly(cut1, "C1_Portal_AccentGrnR", 24, 1450, 390, COL_CVN_GREEN_B, null, 0, false, null, [1735, H * 0.5]);
c1PAccentR.outPoint = 0.44;
animProp(c1PAccentR.property("Position"), [0.04, 0.42], [[1735, H * 0.5], [2320, H * 0.5]], 20, 88);

// Portal Rig scaling through camera (0.05s -> 0.48s)
var c1PortalRig = cut1.layers.addNull();
c1PortalRig.name = "C1_TypoPortal_Rig";
c1PortalRig.threeDLayer = false;
c1PortalRig.property("Anchor Point").setValue([0, 0]);
c1PortalRig.property("Position").setValue([W * 0.5, H * 0.52]);
animProp(c1PortalRig.property("Scale"), [0.00, 0.08, 0.46], [[100, 100], [104, 104], [760, 760]], 18, 92);

// Photo INSIDE the giant "IIDA" letters (Alpha Matte!)
var c1PortalPhoto = cut1.layers.add(photoPlateItem);
c1PortalPhoto.name = "C1_Portal_PhotoInsideIIDA";
c1PortalPhoto.motionBlur = true;
attachToParent(c1PortalPhoto, c1PortalRig, [0, -10]);
animProp(c1PortalPhoto.property("Scale"), [0.00, 0.46], [[108, 108], [136, 136]], 30, 30);
c1PortalPhoto.outPoint = 0.48;
animProp(c1PortalPhoto.property("Opacity"), [0.34, 0.48], [100, 0], 40, 40);

// Matte Text Layer: Giant ultra-heavy "IIDA"
var c1PortalMatte = addKineticText(cut1, "C1_Portal_IIDAMatte", "IIDA", FONT_EN_HEAVY, 640, COL_WHITE, {
    is3D: false, italic: true, tracking: 28, parent: c1PortalRig, pos: [0, 12]
});
c1PortalMatte.outPoint = 0.48;
setAlphaMatte(c1PortalPhoto, c1PortalMatte);

// Crisp White Outline Stroke around the Giant "IIDA" window so letter edges pop like J SPORTS NBA PV!
var c1PortalStroke = addKineticText(cut1, "C1_Portal_IIDAStroke", "IIDA", FONT_EN_HEAVY, 640, null, {
    is3D: false, italic: true, tracking: 28, strokeCol: COL_WHITE, strokeW: 10, parent: c1PortalRig, pos: [0, 12]
});
c1PortalStroke.outPoint = 0.48;
animProp(c1PortalStroke.property("Opacity"), [0.32, 0.48], [95, 0], 40, 40);

// Top & bottom crisp poster copy visible at Frame 0 (strictly inside 90% safe!)
var c1PortalTop = addKineticText(cut1, "C1_Portal_TopTitle", "祝！花園出場  —  全国高校ラグビー 長野県代表", FONT_JP_BLACK, 44, COL_WHITE, {
    is3D: false, italic: true, tracking: 24, pos: [W * 0.5, 165]
});
c1PortalTop.outPoint = 0.44;
animProp(c1PortalTop.property("Position"), [0.04, 0.40], [[W * 0.5, 165], [W * 0.5, 40]], 20, 88);
animProp(c1PortalTop.property("Opacity"),  [0.24, 0.42], [100, 0], 40, 40);

var c1PortalBot = addKineticText(cut1, "C1_Portal_BotSub", "106TH HANAZONO  //  IIDA HIGH SCHOOL RUGBY", FONT_EN_ITAL, 32, COL_CVN_GREEN_B, {
    is3D: false, italic: false, tracking: 65, pos: [W * 0.5, 912]
});
c1PortalBot.outPoint = 0.44;
animProp(c1PortalBot.property("Position"), [0.04, 0.40], [[W * 0.5, 912], [W * 0.5, 1040]], 20, 88);
animProp(c1PortalBot.property("Opacity"),  [0.24, 0.42], [100, 0], 40, 40);

// --- FOREGROUND HERO GRAPHICS AFTER LOCK-IN (1.02s..5.80s, 100% clear of players' faces & inside 90% safe!) ---
// Top-left Crimson 3D-Flip Badge: 「祝！花園出場」 (y=152, sits over red stadium stands — ZERO player overlap!)
var c1Badge = addFlipBadge3D(cut1, "C1_FlipBadge_Hanazono", 560, 108, COL_RED, COL_RED_DEEP, "祝！花園出場", FONT_JP_BLACK, 64, COL_WHITE, [430, 152, -55], null, true);
addLightSweep(c1Badge.front, 1.50, 2.55, 115, 68, -20);
animProp(c1Badge.rig.property("X Rotation"), [0.98, 1.46], [-88, 0], 90, 14);
animProp(c1Badge.rig.property("Position"),   [0.98, 1.46, 5.80], [[210, 152, -55], [430, 152, -55], [452, 152, -65]], 90, 14);
setSubtreeInOut(cut1, c1Badge.rig, 0.96, 6.2, 0.05);

// Crisp White/Emerald sub-bar beside/below badge: 「全国高校ラグビー 長野県代表」 (y=248, still over upper wall!)
var c1SubRig = cut1.layers.addNull();
c1SubRig.name = "C1_SubNagano_Rig";
c1SubRig.threeDLayer = true;
c1SubRig.property("Anchor Point").setValue([0, 0, 0]);
c1SubRig.property("Position").setValue([442, 248, -50]);
var c1SubBar = addSlantPoly(cut1, "C1_NaganoBar", 600, 62, 16, COL_WHITE, null, 0, true, c1SubRig, [0, 0, 0]);
addSoftShadow(c1SubBar, 105, 12, 22, 145, [0.02, 0.04, 0.14]);
addSlantPoly(cut1, "C1_NaganoGreenTip", 22, 62, 16, COL_CVN_GREEN, null, 0, true, c1SubRig, [-298, 0, -4]);
addKineticText(cut1, "C1_Txt_Nagano", "全国高校ラグビー 長野県代表", FONT_JP_BLACK, 34, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 12, parent: c1SubRig, pos: [8, 2, -10]
});
animProp(c1SubRig.property("Position"), [1.14, 1.62, 5.80], [[-360, 248, -50], [442, 248, -50], [462, 248, -58]], 90, 14);
setSubtreeInOut(cut1, c1SubRig, 1.12, 6.2, 0.06);

// Top-right 2D HUD edge tag (strictly inside 90% title safe!)
var c1TopTag = cut1.layers.addNull();
c1TopTag.name = "C1_TopRightTag_Rig";
c1TopTag.threeDLayer = false;
c1TopTag.property("Anchor Point").setValue([0, 0]);
c1TopTag.property("Position").setValue([2380, 106]);
addSlantPoly(cut1, "C1_TopTag_Bar", 450, 48, 13, COL_INDIGO_DEEP, null, 0, false, c1TopTag, [0, 0]);
addSlantPoly(cut1, "C1_TopTag_Red", 16, 48, 13, COL_RED, null, 0, false, c1TopTag, [-224, 0]);
addKineticText(cut1, "C1_TopTag_Txt", "106TH HANAZONO RUGBY", FONT_EN_ITAL, 24, COL_WHITE, {
    is3D: false, italic: false, tracking: 30, parent: c1TopTag, pos: [6, 1]
});
animProp(c1TopTag.property("Position"), [1.02, 1.50], [[2380, 106], [1515, 106]], 90, 14);
setSubtreeInOut(cut1, c1TopTag, 1.00, 6.2, 0.06);

// BOTTOM HERO RIBBON (y=852 over green turf! Keeps ALL players' bodies & faces 100% open!)
var c1HeroRig = cut1.layers.addNull();
c1HeroRig.name = "C1_HeroIida_Rig";
c1HeroRig.threeDLayer = true;
c1HeroRig.property("Anchor Point").setValue([0, 0, 0]);
c1HeroRig.property("Position").setValue([W * 0.5, 852, -62]);

var c1HeroRib = addOrigamiRibbon3D(cut1, "C1_HeroWhiteRibbon", 2320, 178, COL_WHITE, COL_INDIGO_DEEP, COL_RED, [0, 0, 12], c1HeroRig);
addLightSweep(c1HeroRib.face, 1.85, 3.10, 150, 50, -20);
addSlantPoly(cut1, "C1_HeroEmeraldBar", 780, 14, 4, COL_CVN_GREEN, null, 0, true, c1HeroRig, [640, 82, 2]);

var c1YearTile = addFlipBadge3D(cut1, "C1_YearTile", 232, 114, COL_INDIGO_DEEP, COL_INDIGO_MID, null, FONT_EN_ITAL, 10, COL_WHITE, [-580, 2, -14], c1HeroRig, false);
addKineticText(cut1, "C1_Year_Top", "長野代表", FONT_JP_BLACK, 32, COL_WHITE, { is3D: true, italic: true, tracking: 16, parent: c1YearTile.rig, pos: [6, -21, -12] });
addKineticText(cut1, "C1_Year_Bot", "IIDA", FONT_EN_ITAL, 48, COL_CVN_GREEN_B, { is3D: true, italic: false, tracking: 28, parent: c1YearTile.rig, pos: [-4, 24, -12] });

var c1HeroMain = addKineticText(cut1, "C1_Txt_IidaMain", "飯田高校", FONT_JP_BLACK, 148, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 38, parent: c1HeroRig, pos: [-55, 4, -16]
});
addSoftShadow(c1HeroMain, 85, 14, 24, 145, [0.04, 0.08, 0.22]);
addLightSweep(c1HeroMain, 2.15, 3.45, 145, 62, -18);

addSlantPoly(cut1, "C1_HeroDiv", 8, 112, 16, COL_RED, null, 0, true, c1HeroRig, [335, 2, -10]);
addKineticText(cut1, "C1_Txt_Goal1", "全国の舞台へ！", FONT_JP_BLACK, 46, COL_RED, {
    is3D: true, italic: true, tracking: 14, parent: c1HeroRig, pos: [558, -22, -14]
});
addKineticText(cut1, "C1_Txt_Goal2", "ROAD TO HANAZONO", FONT_EN_ITAL, 25, COL_SLATE_DARK, {
    is3D: true, italic: false, tracking: 32, parent: c1HeroRig, pos: [545, 31, -14]
});

animProp(c1HeroRig.property("X Rotation"), [1.22, 1.72], [88, 0], 90, 14);
animProp(c1HeroRig.property("Position"),   [1.22, 1.72, 5.80], [[W * 0.5, 1020, 140], [W * 0.5, 852, -62], [W * 0.5 + 18, 852, -74]], 90, 14);
setSubtreeInOut(cut1, c1HeroRig, 1.20, 6.2, 0.05);

// Flash + Speed streaks on Portal & 5-Slice Assembly Lock-In!
addShutterFlash(cut1, "C1_LockFlash", 0.94, 72, 6.2, COL_WHITE);
addSpeedStreaks(cut1, "C1_Burst", 0.88, 0.40, COL_RED, COL_CVN_GREEN_B, -280);


// ============================================================================
// 3. CUT 2 (5.80s - 11.60s / 174f):
//    [BEAT 1: 0.00s..2.55s] PSEUDO MULTI-CAMERA 3-PANEL SLANT SPLIT (OPPOSITE SLIDES!)
//      -> 1 photo decomposed into 3 totally different telephoto crops inside 3 independent slanted windows:
//         Left Panel:   Scrum Collision Close-Up (Spot-Green -> Full Color, flies in from TOP, pushes RIGHT)
//         Center Panel: Iida Green/White Players' Fierce Faces Close-Up (flies in from BOTTOM, zooms IN!)
//         Right Panel:  Playmaker & #12 Stance Close-Up (flies in from TOP, pans LEFT)
//      -> Bold kinetic typography ("熱きスクラム" / "魂のタックル！") anchored cleanly on lower-left dark ribbon
//    [BEAT 2: 2.55s..5.80s] 3 PANELS EXPLODE APART -> 2.5D CUTOUT PLAYERS + EMERALD/CRIMSON ECHO TRAILS
//                           + 3-ROW GIANT DIAGONAL SCROLLING "IIDA" TYPOGRAPHY TICKER WALL!
//      -> Pure broadcast sports visual energy! Bottom cheer ribbon: "地元・飯田から 熱い声援を送りましょう！"
// ============================================================================
var cut2 = proj.items.addComp("CUT02_MultiSplit_EchoTicker", W, H, 1.0, 6.2, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

cut2.layers.addSolid(COL_INDIGO_DEEP, "C2_BG_DeepNavy", W, H, 1.0, 6.2);

var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 2.50, 2.65, 5.80], [-5, 3, -6, 4], 80, 22);
animProp(cam2.rig.property("X Rotation"), [0.0, 2.55, 5.80], [2, -1.5, 1.5], 50, 50);
animProp(cam2.cam.property("Position"),   [0.0, 2.50, 2.65, 5.80], [[0, 0, -2050], [0, 0, -1960], [0, 0, -2140], [0, 0, -1880]], 75, 25);
addImpactShake(cam2.shakeRig, 2.56, 26);

// --- BEAT 2: 2.5D CUTOUT PLAYERS + ECHO TRAILS + GIANT SCROLLING "IIDA" TYPO WALL (t=2.55s..5.80s) ---
// Dramatic dark diagonal split background
var c2B2Slash = addSlantPoly(cut2, "C2_B2_BGSlash", 1300, 1750, 460, COL_INDIGO_MID, null, 0, true, null, [1320, H * 0.5, 240]);
c2B2Slash.inPoint = 2.54;
c2B2Slash.property("Opacity").setValue(55);

// 3-Row Giant Counter-Scrolling Typography Ticker Wall behind the cutout players! (Z = +155)
var c2Tick1 = addKineticText(cut2, "C2_Ticker_Row1", "IIDA   IIDA   IIDA   IIDA   IIDA", FONT_EN_HEAVY, 260, null, {
    is3D: true, italic: true, tracking: 45, strokeCol: COL_CVN_GREEN_B, strokeW: 5, pos: [W * 0.5, 195, 155]
});
c2Tick1.inPoint = 2.54;
c2Tick1.property("Opacity").setValue(68);
animProp(c2Tick1.property("Position"), [2.54, 5.80], [[W * 0.5 + 480, 195, 155], [W * 0.5 - 520, 195, 155]], 10, 10);

var c2Tick2 = addKineticText(cut2, "C2_Ticker_Row2", "HANAZONO   NAGANO   IIDA   RUGBY", FONT_EN_HEAVY, 235, COL_INDIGO_LT, {
    is3D: true, italic: true, tracking: 36, pos: [W * 0.5, 480, 165]
});
c2Tick2.inPoint = 2.54;
c2Tick2.property("Opacity").setValue(46);
animProp(c2Tick2.property("Position"), [2.54, 5.80], [[W * 0.5 - 460, 480, 165], [W * 0.5 + 460, 480, 165]], 10, 10);

var c2Tick3 = addKineticText(cut2, "C2_Ticker_Row3", "PRIDE OF IIDA   PRIDE OF IIDA   PRIDE", FONT_EN_HEAVY, 245, null, {
    is3D: true, italic: true, tracking: 40, strokeCol: COL_RED_BRIGHT, strokeW: 5, pos: [W * 0.5, 750, 155]
});
c2Tick3.inPoint = 2.54;
c2Tick3.property("Opacity").setValue(62);
animProp(c2Tick3.property("Position"), [2.54, 5.80], [[W * 0.5 + 420, 750, 155], [W * 0.5 - 520, 750, 155]], 10, 10);

// Giant vertical-ish Japanese watermark "飯田高校" glowing behind players (Z = +95)
var c2BgJp = addKineticText(cut2, "C2_B2_GiantJP", "飯田高校", FONT_JP_BLACK, 380, COL_WHITE, {
    is3D: true, italic: true, tracking: 35, pos: [W * 0.5, 420, 95]
});
c2BgJp.inPoint = 2.54;
c2BgJp.property("Opacity").setValue(18);
animProp(c2BgJp.property("Scale"), [2.54, 3.10, 5.80], [[82, 82, 100], [104, 104, 100], [116, 116, 100]], 86, 18);

// Twin Dynamic Motion Echo Trails behind foreground players (J SPORTS NBA 20.5s style!)
var c2EchoCr = cut2.layers.add(photoEchoCrItem);
c2EchoCr.name = "C2_B2_EchoCrimson";
c2EchoCr.threeDLayer = true;
c2EchoCr.motionBlur = true;
c2EchoCr.blendingMode = BlendingMode.SCREEN;
c2EchoCr.inPoint = 2.55;
animProp(c2EchoCr.property("Position"), [2.55, 3.05, 5.80], [[W * 0.5 - 90, H * 0.5 + 40, 42], [W * 0.5 - 15, H * 0.5 + 42, 42], [W * 0.5 + 28, H * 0.5 + 40, 42]], 88, 16);
animProp(c2EchoCr.property("Scale"),    [2.55, 5.80], [[128, 128, 100], [142, 142, 100]], 20, 20);
c2EchoCr.property("Opacity").setValue(78);

var c2EchoEm = cut2.layers.add(photoEchoEmItem);
c2EchoEm.name = "C2_B2_EchoEmerald";
c2EchoEm.threeDLayer = true;
c2EchoEm.motionBlur = true;
c2EchoEm.blendingMode = BlendingMode.SCREEN;
c2EchoEm.inPoint = 2.55;
animProp(c2EchoEm.property("Position"), [2.55, 3.05, 5.80], [[W * 0.5 - 110, H * 0.5 + 40, 22], [W * 0.5 - 190, H * 0.5 + 32, 22], [W * 0.5 - 235, H * 0.5 + 26, 22]], 88, 16);
animProp(c2EchoEm.property("Scale"),    [2.55, 5.80], [[128, 128, 100], [142, 142, 100]], 20, 20);
c2EchoEm.property("Opacity").setValue(84);

// Foreground Cutout Players zoomed powerfully on Iida Green/White Heroes! (Z = 0)
var c2B2Fg = cut2.layers.add(photoFgItem);
c2B2Fg.name = "C2_B2_CutoutPlayersHero";
c2B2Fg.threeDLayer = true;
c2B2Fg.motionBlur = true;
c2B2Fg.inPoint = 2.55;
addSoftShadow(c2B2Fg, 130, 18, 34, 145, [0.01, 0.02, 0.08]);
animProp(c2B2Fg.property("Position"), [2.55, 3.00, 5.80], [[W * 0.5 - 110, H * 0.5 + 160, 120], [W * 0.5 - 110, H * 0.5 + 40, 0], [W * 0.5 - 140, H * 0.5 + 28, -40]], 90, 14);
animProp(c2B2Fg.property("Scale"),    [2.55, 3.00, 5.80], [[112, 112, 100], [128, 128, 100], [140, 140, 100]], 86, 18);

// --- BEAT 1: PSEUDO MULTI-CAMERA 3-PANEL SLANT SPLIT (t=0.00s..2.60s) ---
// Helper to create an independent Slanted Track-Matte Window with its own internal telephoto crop & motion!
function addMultiCamPanel(idx, winX, winW, enterFromY, exitToY, photoItem, pPos0, pPos1, pScale0, pScale1, edgeCol, tIn) {
    var winH = 1240;
    var sk = winH * SKEW_TAN * 0.5;
    // Window Matte (drives outer panel slide in/out)
    var matte = addSlantPoly(cut2, "C2_WinMatte_" + idx, winW, winH, sk, COL_WHITE, null, 0, false, null, [winX, H * 0.5]);
    matte.inPoint = tIn;
    matte.outPoint = 2.66;
    animProp(matte.property("Position"), [tIn, tIn + 0.38, 2.38, 2.64], [[winX, enterFromY], [winX, H * 0.5], [winX, H * 0.5], [winX, exitToY]], 90, 14);

    // Photo inside window (independent telephoto crop & punch motion!)
    var ph = cut2.layers.add(photoItem);
    ph.name = "C2_WinPhoto_" + idx;
    ph.motionBlur = true;
    ph.inPoint = tIn;
    ph.outPoint = 2.66;
    animProp(ph.property("Position"), [tIn, 2.62], [pPos0, pPos1], 25, 25);
    animProp(ph.property("Scale"),    [tIn, 2.62], [pScale0, pScale1], 25, 25);
    setAlphaMatte(ph, matte);

    // Razor-sharp double-line broadcast border along right border of window for unmistakable multi-cam separation
    if (edgeCol) {
        var edgeBg = addSlantPoly(cut2, "C2_WinEdgeW_" + idx, 28, winH, sk, COL_WHITE, null, 0, false, matte, [winW * 0.5, 0]);
        edgeBg.inPoint = tIn;
        edgeBg.outPoint = 2.66;
        var edge = addSlantPoly(cut2, "C2_WinEdge_" + idx, 14, winH, sk, edgeCol, null, 0, false, matte, [winW * 0.5, 0]);
        edge.inPoint = tIn;
        edge.outPoint = 2.66;
    }
}

// Panel 1 (LEFT: x=0..630): Extreme Tight Close-Up on Scrum Collision (Spot-Green) — enters from TOP, pushes RIGHT!
addMultiCamPanel(1, 315, 650, -760, -820, photoSpotGrnItem, [430, 415], [565, 435], [225, 225], [248, 248], COL_RED, 0.00);
// Panel 2 (CENTER: x=630..1290): Hero Portrait Close-Up on Iida Players' Fierce Faces — enters from BOTTOM, zooms IN!
addMultiCamPanel(2, 960, 650, 1840, 1900, photoHeroItem, [680, 560], [630, 540], [182, 182], [208, 208], COL_CVN_GREEN_B, 0.06);
// Panel 3 (RIGHT: x=1290..1920): Extreme Tight Close-Up on Right-Side Iida Playmaker — enters from TOP, pans LEFT!
addMultiCamPanel(3, 1605, 650, -760, -820, photoSpotGrnItem, [810, 545], [710, 525], [228, 228], [250, 250], null, 0.12);

// Beat 1 High-Impact Copy Overlay (Anchored cleanly in lower-left/mid-left inside 90% safe — exits cleanly at 2.55s!)
var c2B1Rig = cut2.layers.addNull();
c2B1Rig.name = "C2_B1_CopyRig";
c2B1Rig.threeDLayer = false;
c2B1Rig.property("Anchor Point").setValue([0, 0]);
c2B1Rig.property("Position").setValue([500, 770]);

var c2B1Plate = addSlantPoly(cut2, "C2_B1_DarkBacking", 880, 295, 75, COL_INDIGO_DEEP, null, 0, false, c2B1Rig, [0, 0]);
c2B1Plate.property("Opacity").setValue(90);
addSoftShadow(c2B1Plate, 125, 18, 34, 145, [0.01, 0.02, 0.08]);
addSlantPoly(cut2, "C2_B1_RedAccent", 22, 295, 75, COL_RED, null, 0, false, c2B1Rig, [-442, 0]);
addSlantPoly(cut2, "C2_B1_GrnAccent", 12, 295, 75, COL_CVN_GREEN_B, null, 0, false, c2B1Rig, [440, 0]);

var c2B1Tag = addSlantPoly(cut2, "C2_B1_PridePill", 320, 48, 12, COL_CVN_GREEN, null, 0, false, c2B1Rig, [-220, -148]);
addKineticText(cut2, "C2_B1_PrideTxt", "PRIDE OF IIDA", FONT_EN_ITAL, 28, COL_WHITE, {
    is3D: false, italic: false, tracking: 24, parent: c2B1Tag, pos: [2, 1]
});
addKineticText(cut2, "C2_B1_Lead", "一丸となって押し込む", FONT_JP_BOLD, 38, [0.78, 0.88, 1.0], {
    is3D: false, italic: true, tracking: 20, parent: c2B1Rig, pos: [-110, -84]
});
var c2B1Main = addKineticText(cut2, "C2_B1_Scrum", "熱きスクラム", FONT_JP_BLACK, 96, COL_WHITE, {
    is3D: false, italic: true, tracking: 14, parent: c2B1Rig, pos: [-55, -2]
});
addLightSweep(c2B1Main, 0.65, 1.75, 125, 70, -18);
addKineticText(cut2, "C2_B1_Tackle", "魂のタックル！", FONT_JP_BLACK, 72, COL_CVN_GREEN_B, {
    is3D: false, italic: true, tracking: 16, parent: c2B1Rig, pos: [65, 92]
});

animProp(c2B1Rig.property("Position"), [0.16, 0.58, 2.34, 2.58], [[-560, 770], [565, 770], [565, 770], [-640, 770]], 90, 14);
setSubtreeInOut(cut2, c2B1Rig, 0.14, 2.60, 0.05);

// Beat 2 Top 2D HUD Tag (strictly locked inside 90% title-safe regardless of 3D camera push!)
var c2B2TopRig = cut2.layers.addNull();
c2B2TopRig.name = "C2_B2_TopTag_Rig";
c2B2TopRig.threeDLayer = false;
c2B2TopRig.property("Anchor Point").setValue([0, 0]);
c2B2TopRig.property("Position").setValue([-320, 118]);
addSlantPoly(cut2, "C2_B2_TopBar", 430, 56, 15, COL_CVN_GREEN, null, 0, false, c2B2TopRig, [0, 0]);
addSlantPoly(cut2, "C2_B2_TopRed", 16, 56, 15, COL_RED, null, 0, false, c2B2TopRig, [-215, 0]);
addKineticText(cut2, "C2_B2_TopTxt", "GO TO HANAZONO // IIDA", FONT_EN_ITAL, 26, COL_WHITE, {
    is3D: false, italic: false, tracking: 24, parent: c2B2TopRig, pos: [6, 1]
});
animProp(c2B2TopRig.property("Position"), [2.58, 3.02], [[-320, 118], [365, 118]], 90, 14);
setSubtreeInOut(cut2, c2B2TopRig, 2.58, 6.2, 0.05);

var c2CheerRig = cut2.layers.addNull();
c2CheerRig.name = "C2_CheerBanner_Rig";
c2CheerRig.threeDLayer = true;
c2CheerRig.property("Anchor Point").setValue([0, 0, 0]);
c2CheerRig.property("Position").setValue([W * 0.5, 852, -62]);

var c2CheerRib = addOrigamiRibbon3D(cut2, "C2_CheerRibbon", 2280, 168, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [0, 0, 12], c2CheerRig);
addLightSweep(c2CheerRib.face, 3.25, 4.55, 150, 52, -20);

var c2LocBadge = addFlipBadge3D(cut2, "C2_LocalBadge", 410, 106, COL_RED, COL_RED_DEEP, "地元・飯田から", FONT_JP_BLACK, 50, COL_WHITE, [-470, 2, -16], c2CheerRig, true);
animProp(c2LocBadge.rig.property("X Rotation"), [2.66, 3.16], [-88, 0], 90, 14);

var c2CheerTxt = addKineticText(cut2, "C2_Txt_CheerMain", "熱い声援を送りましょう！", FONT_JP_BLACK, 78, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 16, parent: c2CheerRig, pos: [210, 4, -16]
});
addSoftShadow(c2CheerTxt, 75, 12, 20, 145, [0.04, 0.08, 0.22]);

animProp(c2CheerRig.property("X Rotation"), [2.58, 3.08], [88, 0], 90, 14);
animProp(c2CheerRig.property("Position"),   [2.58, 3.08, 5.80], [[W * 0.5, 1025, 150], [W * 0.5, 852, -62], [W * 0.5 - 16, 852, -72]], 90, 14);
setSubtreeInOut(cut2, c2CheerRig, 2.56, 6.2, 0.05);

addShutterFlash(cut2, "C2_OpenFlash", 0.04, 48, 6.2, COL_WHITE);
addShutterFlash(cut2, "C2_B2ExplodeFlash", 2.56, 76, 6.2, COL_WHITE);
addSpeedStreaks(cut2, "C2_Burst", 2.52, 0.42, COL_RED, COL_CVN_GREEN_B, -290);


// ============================================================================
// 4. CUT 3 (11.60s - 20.40s / 8.80s = 264f):
//    [BEAT 0: 0.00s..1.04s] RAPID 4-BEAT FULL-SCREEN TYPO STROBE (J SPORTS Pace Contrast!)
//      -> 0.00..0.38s: Navy "1回戦" | 0.38..0.60s: Emerald "飯田高校"
//      -> 0.60..0.82s: Red "VS"     | 0.82..1.04s: White "松山聖陵"
//    [BEAT 1: 1.04s..3.32s] CLEAN SPLIT ARENA x UNCROPPED CENTER-HERO CUTOUT PLAYERS + UPPER MATCHUP CARD
//      -> Subtractive broadcast design: NO edge-clipped photos, NO background watermark noise
//      -> Symmetric Deep Navy / Satin White diagonal arena split cleanly behind center VS badge
//      -> 100% opaque uncropped Iida scrum cutout centered proudly at ~75% width (zero edge clipping)
//    [BEAT 2: 3.32s..8.80s] Center players recede softly in depth -> Signature Multi-Layer 3D Lower-Third
//      -> "12.28 月曜/MON" + "KICK OFF 午前10:55" + "J SPORTS 4 で生中継！" (synced to SE4 @ 14.95s!)
// ============================================================================
var cut3 = proj.items.addComp("CUT03_TypoStrobe_MatchupV2", W, H, 1.0, 9.2, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

cut3.layers.addSolid(COL_OFFWHITE, "C3_BG_White", W, H, 1.0, 9.2);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 1.04, 1.50, 3.25, 3.90, 8.80], [0, -8, -1.5, 2, -3, 3], 82, 24);
animProp(cam3.rig.property("X Rotation"), [0.0, 1.04, 3.25, 3.90, 8.80], [0, 2.0, 0.8, -2.0, 0.8], 78, 26);
animProp(cam3.cam.property("Position"),   [0.0, 1.04, 1.50, 3.25, 3.90, 8.80], [[0, 0, -2050], [0, 0, -2240], [0, 0, -2020], [0, 0, -1960], [0, 0, -2060], [0, 0, -1960]], 82, 24);
addImpactShake(cam3.shakeRig, 1.06, 24);

// --- BEAT 1 & 2: CLEAN SYMMETRIC MATCHUP ARENA (starts at t=1.04s right after 4-beat Strobe!) ---
// Left Split Field (Deep Navy: right diagonal edge passes cleanly behind center VS @ x=960, y=242)
var c3LeftField = addSlantPoly(cut3, "C3_SplitField_Navy", 1880, 1960, 520, COL_INDIGO_DEEP, null, 0, true, null, [-142, H * 0.5, 220]);
c3LeftField.inPoint = 1.04;
addSoftShadow(c3LeftField, 110, 22, 42, 135, [0.03, 0.06, 0.16]);
animProp(c3LeftField.property("Position"), [1.04, 1.38, 8.80], [[-720, H * 0.5, 220], [-142, H * 0.5, 220], [-142, H * 0.5, 220]], 88, 18);

// Central Blazing Crimson Diagonal Seam (passes cleanly through screen center x=960 at upper header y=242)
// Reason kept (decor 1/2): structural split boundary separating Iida Navy vs Matsuyama White matchup halves.
var c3Seam = addSlantPoly(cut3, "C3_CrimsonSeam", 42, 1960, 520, COL_RED, null, 0, true, null, [W * 0.5 - 171, H * 0.5, 150]);
c3Seam.inPoint = 1.04;
addSoftShadow(c3Seam, 95, 14, 24, 145, [0.04, 0.06, 0.16]);
animProp(c3Seam.property("Scale"),    [1.04, 1.38], [[100, 0, 100], [100, 100, 100]], 90, 14);
animProp(c3Seam.property("Position"), [1.04, 8.80], [[W * 0.5 - 171, H * 0.5, 150], [W * 0.5 - 171, H * 0.5, 150]], 86, 20);

// 100% OPAQUE UNCROPPED CENTER-HERO CUTOUT PLAYERS (width ~75%, zero edge clipping, visually centered at x=960)
// Recedes cleanly in center depth as Beat 2 Lower-Third unfolds at t=3.16s..3.50s (never shoved to side edge!)
var c3CenterFg = cut3.layers.add(photoFgItem);
c3CenterFg.name = "C3_Center_CutoutIidaPlayers";
c3CenterFg.threeDLayer = true;
c3CenterFg.motionBlur = true;
c3CenterFg.inPoint = 1.04;
c3CenterFg.outPoint = 3.58;
addSoftShadow(c3CenterFg, 95, 14, 28, 145, [0.02, 0.04, 0.12]);
animProp(c3CenterFg.property("Position"), [1.04, 1.44, 3.16, 3.50], [[930, 745, 120], [930, 678, -18], [930, 670, -34], [930, 725, 110]], 88, 16);
animProp(c3CenterFg.property("Scale"),    [1.04, 1.44, 3.16, 3.50], [[74, 74, 100], [80, 80, 100], [82, 82, 100], [74, 74, 100]], 88, 16);
animProp(c3CenterFg.property("Opacity"),  [1.04, 1.18, 3.16, 3.48], [0, 100, 100, 0], 45, 45);

// MATCHUP MASTER RIG (strictly centered at x=960 in upper arena y=242 -> y=274 with generous clearance above players!)
var c3MatchRig = cut3.layers.addNull();
c3MatchRig.name = "C3_Matchup_Rig";
c3MatchRig.threeDLayer = true;
c3MatchRig.property("Anchor Point").setValue([0, 0, 0]);
c3MatchRig.property("Position").setValue([W * 0.5, 242, -35]);
animProp(c3MatchRig.property("Position"), [1.04, 3.22, 3.76], [[W * 0.5, 242, -35], [W * 0.5, 242, -35], [W * 0.5, 274, -20]], 88, 16);
animProp(c3MatchRig.property("Scale"),    [1.04, 3.22, 3.76], [[88, 88, 100], [88, 88, 100], [88, 88, 100]], 88, 16);

// Left Team: 飯田高校（長野県代表）
var c3IidaRig = cut3.layers.addNull();
c3IidaRig.name = "C3_Team_Iida_Rig";
c3IidaRig.threeDLayer = true;
c3IidaRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3IidaRig, c3MatchRig, [-490, 0, 0]);

var c3IidaMain = addKineticText(cut3, "C3_Txt_Iida", "飯田高校", FONT_JP_BLACK, 146, COL_WHITE, {
    is3D: true, italic: true, tracking: 22, parent: c3IidaRig, pos: [0, -18, -8]
});
addSoftShadow(c3IidaMain, 130, 14, 24, 145, [0.01, 0.02, 0.08]);
addSlantPoly(cut3, "C3_IidaAccentLine", 550, 12, 4, COL_CVN_GREEN_B, null, 0, true, c3IidaRig, [-8, 72, -4]);
addKineticText(cut3, "C3_Txt_IidaPref", "長野県代表", FONT_JP_BOLD, 42, [0.88, 0.95, 1.0], {
    is3D: true, italic: false, tracking: 55, parent: c3IidaRig, pos: [-8, 114, -8]
});
animProp(c3IidaRig.property("Position"), [1.04, 1.44], [[-1280, 0, -280], [-490, 0, 0]], 92, 12);

// Right Team: 松山聖陵（愛媛県代表）
var c3MatsuRig = cut3.layers.addNull();
c3MatsuRig.name = "C3_Team_Matsu_Rig";
c3MatsuRig.threeDLayer = true;
c3MatsuRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c3MatsuRig, c3MatchRig, [490, 0, 0]);

var c3MatsuMain = addKineticText(cut3, "C3_Txt_Matsu", "松山聖陵", FONT_JP_BLACK, 146, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 22, parent: c3MatsuRig, pos: [0, -18, -8]
});
addSoftShadow(c3MatsuMain, 65, 12, 20, 145, [0.04, 0.08, 0.22]);
addSlantPoly(cut3, "C3_MatsuAccentLine", 550, 12, 4, COL_INDIGO_MID, null, 0, true, c3MatsuRig, [8, 72, -4]);
addKineticText(cut3, "C3_Txt_MatsuPref", "愛媛県代表", FONT_JP_BOLD, 42, COL_SLATE_DARK, {
    is3D: true, italic: false, tracking: 55, parent: c3MatsuRig, pos: [8, 114, -8]
});
animProp(c3MatsuRig.property("Position"), [1.06, 1.48, 8.80], [[1280, 0, -280], [490, 0, 0], [490, 0, 0]], 92, 12);

// Center 3D Flip "VS" + "1回戦"
var c3VsBadge = addFlipBadge3D(cut3, "C3_VS_Tile", 184, 130, COL_RED, COL_RED_DEEP, "VS", FONT_EN_ITAL, 80, COL_WHITE, [0, -4, -22], c3MatchRig, false);
addLightSweep(c3VsBadge.front, 1.50, 2.40, 95, 72, -20);
animProp(c3VsBadge.rig.property("X Rotation"), [1.10, 1.52], [-90, 0], 90, 14);
animProp(c3VsBadge.rig.property("Scale"),      [1.10, 1.42, 1.54], [[50, 50, 100], [114, 114, 100], [100, 100, 100]], 88, 18);

var c3R1Badge = addFlipBadge3D(cut3, "C3_Round1_Tile", 232, 64, COL_INDIGO_DEEP, COL_INDIGO_MID, "1回戦", FONT_JP_BLACK, 40, COL_WHITE, [22, -134, -22], c3MatchRig, false);
animProp(c3R1Badge.rig.property("X Rotation"), [1.16, 1.56], [-88, 0], 90, 14);
setSubtreeInOut(cut3, c3MatchRig, 1.04, 9.2, 0.0);

// --- BEAT 0: 4-BEAT FULL-SCREEN TYPO STROBE (Card 1 holds across Wipe 2 exit -> 100% crisp visibility!) ---
function addStrobeCard(idx, tStart, tEnd, bgCol, mainStr, mainFont, mainSize, mainCol, subStr, subCol, strokeOnlySub) {
    var bg = cut3.layers.addSolid(bgCol, "C3_StrobeBG_" + idx, W, H, 1.0, tEnd - tStart + 0.02);
    bg.startTime = tStart;
    bg.inPoint = tStart;
    bg.outPoint = tEnd;

    // Giant outline/watermark English behind strobe text
    var bSub = addKineticText(cut3, "C3_StrobeSub_" + idx, subStr, FONT_EN_HEAVY, 360, strokeOnlySub ? null : subCol, {
        is3D: false, italic: true, tracking: 35, strokeCol: strokeOnlySub ? subCol : null, strokeW: strokeOnlySub ? 6 : 0, pos: [W * 0.5, H * 0.52]
    });
    bSub.inPoint = tStart; bSub.outPoint = tEnd;
    bSub.property("Opacity").setValue(strokeOnlySub ? 55 : 24);
    animProp(bSub.property("Scale"), [tStart, tEnd], [[118, 118], [98, 98]], 20, 20);

    // Punching main Japanese / VS typography
    var mTxt = addKineticText(cut3, "C3_StrobeMain_" + idx, mainStr, mainFont, mainSize, mainCol, {
        is3D: false, italic: true, tracking: 24, pos: [W * 0.5, H * 0.50]
    });
    mTxt.inPoint = tStart; mTxt.outPoint = tEnd;
    animProp(mTxt.property("Scale"), [tStart, tStart + 0.09, tEnd], [[145, 145], [102, 102], [96, 96]], 90, 14);
}
addStrobeCard(1, 0.00, 0.38, COL_INDIGO_DEEP, "1回戦",    FONT_JP_BLACK, 260, COL_WHITE,       "ROUND 1",   COL_RED_BRIGHT,  true);
addStrobeCard(2, 0.38, 0.60, COL_CVN_GREEN,   "飯田高校", FONT_JP_BLACK, 235, COL_WHITE,       "NAGANO",    COL_WHITE,       true);
addStrobeCard(3, 0.60, 0.82, COL_RED,         "VS",       FONT_EN_ITAL,  380, COL_WHITE,       "HANAZONO",  COL_WHITE,       true);
addStrobeCard(4, 0.82, 1.04, COL_WHITE,       "松山聖陵", FONT_JP_BLACK, 235, COL_INDIGO_DEEP, "EHIME",     COL_INDIGO_MID,  true);

// --- BEAT 2: MULTI-LAYER 3D ORIGAMI LOWER-THIRD (t=3.32s..8.80s, synced to SE4 @ 14.95s!) ---
var c3LowRig = cut3.layers.addNull();
c3LowRig.name = "C3_OrigamiLowerThird_Rig";
c3LowRig.threeDLayer = true;
c3LowRig.property("Anchor Point").setValue([0, 0, 0]);
c3LowRig.property("Position").setValue([W * 0.5, 755, -35]);

var c3TailInd = addOrigamiRibbon3D(cut3, "C3_LT_TailIndigo", 1050, 96, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-720, 128, 30], c3LowRig);
animProp(c3TailInd.rig.property("Position"), [3.34, 3.86], [[-1550, 160, 80], [-720, 128, 30]], 90, 14);

var c3ArchR = addOrigamiRibbon3D(cut3, "C3_LT_ArchRight", 1180, 92, COL_INDIGO_MID, COL_INDIGO_DEEP, null, [560, -124, 22], c3LowRig);
animProp(c3ArchR.rig.property("Position"), [3.40, 3.94], [[1550, -150, 80], [560, -124, 22]], 90, 14);
addKineticText(cut3, "C3_Txt_LiveTag", "LIVE BROADCAST", FONT_EN_ITAL, 36, COL_WHITE, {
    is3D: true, italic: false, tracking: 60, parent: c3ArchR.rig, pos: [-260, 2, -8]
});

var c3WhiteRibbon = addOrigamiRibbon3D(cut3, "C3_LT_WhiteRibbon", 1640, 212, COL_WHITE, COL_ICE_SHADOW, null, [40, 0, 0], c3LowRig);
addLightSweep(c3WhiteRibbon.face, 4.30, 5.80, 165, 50, -20);
animProp(c3WhiteRibbon.rig.property("X Rotation"), [3.32, 3.88], [86, 0], 90, 14);
animProp(c3WhiteRibbon.rig.property("Position"),   [3.32, 3.88], [[40, 140, 160], [40, 0, 0]], 90, 14);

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
animProp(c3TimeRig.property("Position"), [3.48, 3.98], [[-320, 0, -18], [-175, 0, -18]], 90, 14);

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
animProp(c3JsRig.property("Position"),   [3.52, 4.06], [[680, -28, -140], [455, -28, -22]], 90, 14);
animProp(c3JsRig.property("Y Rotation"), [3.52, 4.06], [-42, 0], 90, 14);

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
animProp(c3DateRig.property("X Rotation"), [3.38, 3.94], [-90, 0], 90, 14);
animProp(c3DateRig.property("Y Rotation"), [3.38, 3.98], [32, -5], 88, 16);

setSubtreeInOut(cut3, c3LowRig, 3.30, 9.2, 0.05);
addShutterFlash(cut3, "C3_ClashFlash", 1.06, 68, 9.2, COL_WHITE);
addSpeedStreaks(cut3, "C3_Clash", 1.04, 0.42, COL_RED_BRIGHT, COL_CVN_GREEN_B, -320);
addSpeedStreaks(cut3, "C3_Reveal", 3.36, 0.40, COL_RED, COL_INDIGO_MID, -300);


// ============================================================================
// 5. CUT 4 (20.40s - 26.80s / 6.40s = 192f):
//    FULL-WIDE HIGH-KEY SOFT PHOTO BG (1920x1080 UNCROPPED) x MINIMALIST CENTERED 3D ORIGAMI CALL CTA
//    - Subtractive broadcast design: NO edge photo slits, NO background watermark English, NO corner border bars
//    - Full-width rugby scrum photo breathes cleanly across entire 1920x1080 canvas in luminous high-key soft focus
//    - Centered 4-tier CTA hierarchy inside 90% title-safe (only 1 ribbon-mounted CTA line) seamlessly bridging into CUT 5
//    - ZERO forbidden words (no course/pricing/STB/Web/QR/congestion)
// ============================================================================
var cut4 = proj.items.addComp("CUT04_CallCTA_FullWideHighKey", W, H, 1.0, 6.8, FPS);
cut4.parentFolder = fCuts;
cut4.motionBlur = true;
cut4.shutterAngle = 180;

// Base Pure White Luminous Studio Canvas
cut4.layers.addSolid(COL_WHITE, "C4_BG_PureWhite", W, H, 1.0, 6.8);

// Full-Width 1920x1080 Uncropped Scrum Photo (Soft High-Key Background with Gentle Slow Push-In)
var c4FullPhoto = cut4.layers.add(photoHeroItem);
c4FullPhoto.name = "C4_BG_FullWideScrumPhoto";
c4FullPhoto.motionBlur = true;
c4FullPhoto.property("Opacity").setValue(36);
animProp(c4FullPhoto.property("Position"), [0.00, 6.40], [[W * 0.5, H * 0.50], [W * 0.5, H * 0.492]], 20, 20);
animProp(c4FullPhoto.property("Scale"),    [0.00, 6.40], [[102, 102], [108, 108]], 20, 20);
var c4BlurFx = tryAddEffect(c4FullPhoto, "ADBE Gaussian Blur 2", "C4_SoftBlur");
if (c4BlurFx) {
    try { c4BlurFx.property(1).setValue(10); } catch (e) {}
    try { c4BlurFx.property(3).setValue(1); } catch (e) {} // Repeat Edge Pixels = ON
}

// Soft Center High-Key Halo Veil (keeps outer photo vivid while guaranteeing broadcast contrast behind centered CTA)
var c4Halo = cut4.layers.addSolid(COL_WHITE, "C4_SoftCenterVeil", W, H, 1.0, 6.8);
c4Halo.property("Opacity").setValue(58);
addPolyMask(c4Halo, "CenterSoftVeilMask", [
    [200, 120],
    [1720, 120],
    [1720, 955],
    [200, 955]
], 220);

var cam4 = add3DCameraRig(cut4, "Cut4");
animProp(cam4.rig.property("Y Rotation"), [0.0, 0.65, 6.40], [3.0, -0.6, 0.8], 84, 22);
animProp(cam4.rig.property("X Rotation"), [0.0, 0.65, 6.40], [-1.0, 0.3, -0.3], 80, 24);
animProp(cam4.cam.property("Position"),   [0.0, 0.60, 6.40], [[0, 0, -2120], [0, 0, -2040], [0, 0, -1985]], 84, 22);

// --- CENTERED 4-TIER CTA STACK (Clean Whitespace, Strict 90% Safe, Zero Edge Slits / Zero Clutter) ---

// ROW 1 (y=202): [J SPORTS 4 homage] + "をご希望の方は" (non-italic Bold sub-tier for clear typographic hierarchy)
var c4TopRig = cut4.layers.addNull();
c4TopRig.name = "C4_TopRow_Rig";
c4TopRig.threeDLayer = true;
c4TopRig.property("Anchor Point").setValue([0, 0, 0]);
c4TopRig.property("Position").setValue([W * 0.5, 202, -20]);
addJSports4Homage(cut4, "C4_JS4", 86, [-228, 0, 0], c4TopRig, false);
var c4ReqTxt = addKineticText(cut4, "C4_Txt_Request", "をご希望の方は", FONT_JP_BOLD, 56, COL_INDIGO_DEEP, {
    is3D: true, italic: false, tracking: 20, parent: c4TopRig, pos: [212, 3, -6]
});
addSoftShadow(c4ReqTxt, 45, 6, 14, 145, [1.0, 1.0, 1.0]);
animProp(c4TopRig.property("Position"),   [0.06, 0.54], [[W * 0.5, 136, -240], [W * 0.5, 202, -20]], 90, 14);
animProp(c4TopRig.property("X Rotation"), [0.06, 0.54], [-55, 0], 90, 14);

// ROW 2 (y=396): Floating Crimson 3D Origami Ribbon + "今すぐお電話ください！" (width 1340 leaves wide photo breathing room!)
var c4CtaRig = cut4.layers.addNull();
c4CtaRig.name = "C4_MainCTA_Rig";
c4CtaRig.threeDLayer = true;
c4CtaRig.property("Anchor Point").setValue([0, 0, 0]);
c4CtaRig.property("Position").setValue([W * 0.5, 396, -34]);

var c4CtaRib = addOrigamiRibbon3D(cut4, "C4_CTA_FloatingRibbon", 1340, 152, COL_RED, COL_RED_DEEP, null, [0, 0, 12], c4CtaRig);
addLightSweep(c4CtaRib.face, 0.95, 2.20, 140, 52, -20);
animProp(c4CtaRib.rig.property("X Rotation"), [0.22, 0.72], [-86, 0], 90, 14);
animProp(c4CtaRib.rig.property("Position"),   [0.22, 0.72], [[0, 40, 140], [0, 0, 12]], 90, 14);

var c4CtaTxt = addKineticText(cut4, "C4_Txt_CallNow", "今すぐお電話ください！", FONT_JP_BLACK, 82, COL_WHITE, {
    is3D: true, italic: true, tracking: 18, parent: c4CtaRig, pos: [0, 3, -14]
});
addSoftShadow(c4CtaTxt, 85, 8, 16, 145, [0.30, 0.0, 0.03]);
animProp(c4CtaTxt.property("Position"), [0.28, 0.76], [[0, 26, -14], [0, 3, -14]], 92, 12);
animProp(c4CtaTxt.property("Opacity"),  [0.28, 0.48], [0, 100], 60, 30);

// ROW 3 (y=638): Clean White Origami Shelf + FreeAccess 0800-800-2794 Vector Logo (aligns visually with CUT 5 hold!)
var c4FaRig = cut4.layers.addNull();
c4FaRig.name = "C4_FreeAccess_Rig";
c4FaRig.threeDLayer = true;
c4FaRig.property("Anchor Point").setValue([0, 0, 0]);
c4FaRig.property("Position").setValue([W * 0.5, 638, -28]);

var c4FaShelf = addOrigamiRibbon3D(cut4, "C4_FA_OrigamiShelf", 1180, 180, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [0, 0, 10], c4FaRig);
addLightSweep(c4FaShelf.face, 1.85, 3.15, 140, 36, -20);

var c4FaLogo = cut4.layers.add(pcFa);
c4FaLogo.name = "C4_FreeAccess_Vector";
c4FaLogo.threeDLayer = true;
c4FaLogo.collapseTransformation = false;
c4FaLogo.motionBlur = true;
attachToParent(c4FaLogo, c4FaRig, [-2, 6, -16]);
animProp(c4FaLogo.property("Scale"), [0.92, 1.44, 3.20, 3.50, 3.80], [[74, 74, 100], [80, 80, 100], [80, 80, 100], [84, 84, 100], [80, 80, 100]], 84, 20);

animProp(c4FaRig.property("X Rotation"), [0.78, 1.34], [86, 0], 90, 14);
animProp(c4FaRig.property("Position"),   [0.78, 1.34], [[W * 0.5, 760, 140], [W * 0.5, 638, -28]], 90, 14);
setSubtreeInOut(cut4, c4FaRig, 0.76, 6.8, 0.06);

// ROW 4 (y=858): Clean Non-Italic Sub-Message (no heavy dark banner -> respects max 1 ribbon-text per cut!)
// Reason kept (decor 1/2): subtle emerald divider separating phone CTA from TV cheer closing note.
var c4BotRig = cut4.layers.addNull();
c4BotRig.name = "C4_CheerTV_Rig";
c4BotRig.threeDLayer = true;
c4BotRig.property("Anchor Point").setValue([0, 0, 0]);
c4BotRig.property("Position").setValue([W * 0.5, 858, -24]);

addSlantPoly(cut4, "C4_TVCheer_Rule", 820, 5, 2, COL_CVN_GREEN, null, 0, true, c4BotRig, [0, -44, -4]);
var c4CheerTxt = addKineticText(cut4, "C4_Txt_TVCheer", "ご自宅のテレビで、飯田高校を応援しよう！", FONT_JP_BOLD, 44, COL_INDIGO_DEEP, {
    is3D: true, italic: false, tracking: 24, parent: c4BotRig, pos: [0, 4, -8]
});
addSoftShadow(c4CheerTxt, 55, 6, 14, 145, [1.0, 1.0, 1.0]);
animProp(c4BotRig.property("Position"), [2.52, 3.04], [[W * 0.5, 905, -24], [W * 0.5, 858, -24]], 90, 14);
setSubtreeInOut(cut4, c4BotRig, 2.50, 6.8, 0.14);


// ============================================================================
// 6. CUT 5 (26.80s - 30.00s / 3.20s = 96f):
//    Pure White Background Centered Complete Hold: [cvn Logo] + [FreeAccess 0800-800-2794] ONLY
// ============================================================================
var cut5 = proj.items.addComp("CUT05_Closing_CVN", W, H, 1.0, 4.2, FPS);
cut5.parentFolder = fCuts;

cut5.layers.addSolid(COL_WHITE, "C5_BG_PureWhite", W, H, 1.0, 4.2);

var c5Cvn = cut5.layers.add(pcCvn);
c5Cvn.name = "CVN_MainColor_Logo";
c5Cvn.collapseTransformation = true;
c5Cvn.property("Position").setValue([W * 0.5 - 4.3, 405]);
animProp(c5Cvn.property("Scale"),   [0.00, 0.36], [[94.0, 94.0], [100.14, 100.14]], 86, 16);
animProp(c5Cvn.property("Opacity"), [0.00, 0.26], [0, 100], 60, 30);

var c5Fa = cut5.layers.add(pcFa);
c5Fa.name = "FreeAccess_0800_Logo";
c5Fa.collapseTransformation = true;
c5Fa.property("Position").setValue([W * 0.5 - 2.4, 698]);
animProp(c5Fa.property("Scale"),   [0.06, 0.40], [[77.0, 77.0], [82.06, 82.06]], 86, 16);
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
    p1.inPoint = tCenter - 0.22; p1.outPoint = tCenter + 0.26;
    animProp(p1.property("Position"),   [tCenter - 0.20, tCenter - 0.01, tCenter + 0.22], [[W*0.5 - 2400*d, H*0.5, -180], [W*0.5, H*0.5, -180], [W*0.5 + 2400*d, H*0.5, -180]], 45, 45);
    animProp(p1.property("Y Rotation"), [tCenter - 0.20, tCenter, tCenter + 0.22], [-28*d, 0, 26*d], 45, 45);

    var p2 = addSlantPoly(mainComp, "OrigamiWipe_B_" + idx, 1150, 1550, 420, colMid, null, 0, true, null, [-1600 * d, H * 0.5, -260]);
    p2.inPoint = tCenter - 0.16; p2.outPoint = tCenter + 0.28;
    animProp(p2.property("Position"),   [tCenter - 0.14, tCenter + 0.04, tCenter + 0.24], [[W*0.5 - 2300*d, H*0.5, -260], [W*0.5, H*0.5, -260], [W*0.5 + 2300*d, H*0.5, -260]], 45, 45);

    var p3 = addSlantPoly(mainComp, "OrigamiWipe_C_" + idx, 420, 1550, 420, colTrail, null, 0, true, null, [-1500 * d, H * 0.5, -320]);
    p3.inPoint = tCenter - 0.11; p3.outPoint = tCenter + 0.30;
    animProp(p3.property("Position"),   [tCenter - 0.09, tCenter + 0.08, tCenter + 0.26], [[W*0.5 - 2200*d, H*0.5, -320], [W*0.5, H*0.5, -320], [W*0.5 + 2200*d, H*0.5, -320]], 45, 45);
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
mPostHold.startTime = 990 * fd - 1.5;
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
    version: "30s_v2_3_center_hero_matchup_fullwide_cta_master36s",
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

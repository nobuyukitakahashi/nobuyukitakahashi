// ============================================================================
// CVN 飯田高校 全国高校ラグビー出場「J SPORTS 4 生中継告知」15秒TVCM (Photo-Dynamic v3.2)
// Integrates Photoshop Non-Destructive Cutout + J SPORTS Official Dynamic DNA into 15.00s:
//   - CUT 1 (0.00s..3.30s): Giant "IIDA" Typo-Window Portal (Pre-10f Hold!)
//       -> 5-Slice Diagonal Photo Assembly -> Impact Flash -> 3-Layer Z-Axis Sandwich
//       (Telephoto Soft BG x Giant Traversing "IIDA"/"HANAZONO" x Cutout Players) + "祝！花園出場 / 飯田高校"
//   - CUT 2 (3.30s..8.90s): Rapid 4-Beat Full-Screen Typo Strobe ("1回戦" / "飯田高校[NAGANO]" / "VS" / "松山聖陵[EHIME]")
//       -> Clean Centered Split Arena (Navy x Crimson Seam x Satin White) + Uncropped Center Hero Cutout Players (Width ~75%)
//       -> Upper Symmetric Matchup Header ("1回戦 / 飯田高校 VS 松山聖陵")
//       -> Multi-Layer 3D Origami Lower-Third ("12.28 月曜/MON" / "KICK OFF 午前10:55" / "J SPORTS 4 で生中継！") synced to SE3 @ 5.45s
//   - CUT 3 (8.90s..12.60s): Full-Wide High-Key Soft Scrum Photo BG (1920x1080 uncropped)
//       + Minimalist Centered 3D Origami Call CTA ("J SPORTS 4 をご希望のお客様は / 今すぐお電話ください！ / 0800-800-2794")
//   - CUT 4 (12.60s..15.00s): Pure White Background Centered Complete Hold ([cvn Logo] + [0800-800-2794] ONLY, 2.0s static hold)
//   - Broadcast Master: 15.00s Body (450f) + Pre/Post 3s Leaders = 21.00s (630f @ 29.97fps)
//   - ZERO face/uniform alteration, ZERO forbidden words, 90% title-safe, prefecture symmetry (長野/愛媛)
// Adobe After Effects 2027 ExtendScript (ES3 compatible)
// ============================================================================

app.beginUndoGroup("Build CVN Iida Rugby 15s Photo-Dynamic v3 CM");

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
    op.setValueAtTime(tPeak + 0.18, 0);
    setEase(op, 2, 25, 84);
    fl.inPoint = Math.max(0, tPeak - 0.06);
    fl.outPoint = tPeak + 0.22;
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
// 1. IMPORT ALL ASSETS (INCLUDING NON-DESTRUCTIVE CUTOUT / CLEAN BG / SPOT / ECHO)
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
var masterAudioItem   = importAsset("masters/cm_master_audio_15s_48k24b.wav");

// Vector-sharp cropped logo precomps (strictly identical to approved CUT4 hold spec)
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
// 2. CUT 1 (0.00s - 3.30s / 99f):
//    [PHASE A: 0.00s..0.34s] Giant "IIDA" Typo-Window Portal (Pre-10f Hold Frame = Iconic Poster!)
//      -> Rapid Z-zoom breakthrough through the giant "IIDA" letters (0.04s -> 0.34s)
//    [PHASE B: 0.20s..0.72s] 5-Slice Diagonal Photo Assembly from TOP / BOTTOM / LEFT / RIGHT off-screen
//      -> Alternating Spot-Green & Full-Color slices snap together at t=0.72s!
//    [PHASE C: 0.72s..3.30s] Impact Flash + Camera Shake -> Full-Color 3-LAYER Z-AXIS SANDWICH!
//      -> Z-Back (+220): Telephoto Soft Stadium BG
//      -> Z-Mid  (+115/+52/+42): Giant "HANAZONO 106TH" + Massive "IIDA" + Crimson Beam BEHIND players!
//      -> Z-Front (+14/0): Emerald Energy Echo + Photoshop Precision Cutout Players (100% faces intact!)
//      -> Foreground: "祝！花園出場" + "全国高校ラグビー 長野県代表" + Giant Bottom "飯田高校" Ribbon
// ============================================================================
var cut1 = proj.items.addComp("CUT01_Opening_PhotoDynamicV3", W, H, 1.0, 3.8, FPS);
cut1.parentFolder = fCuts;
cut1.motionBlur = true;
cut1.shutterAngle = 180;

cut1.layers.addSolid(COL_INDIGO_DEEP, "C1_BG_DeepNavy", W, H, 1.0, 3.8);

var cam1 = add3DCameraRig(cut1, "Cut1");
animProp(cam1.rig.property("Y Rotation"), [0.0, 0.72, 1.85, 3.30], [0, 4.5, -2.2, -5.0], 84, 22);
animProp(cam1.rig.property("X Rotation"), [0.0, 0.72, 3.30], [0, -1.5, 1.5], 80, 24);
animProp(cam1.cam.property("Position"),   [0.0, 0.72, 3.30], [[0, 0, -2050], [0, 0, -2020], [0, 0, -1830]], 75, 25);
addImpactShake(cam1.shakeRig, 0.72, 28);

// --- PHASE C: 3-LAYER Z-AXIS SANDWICH (starts instantaneously at t=0.72s on lock-in flash!) ---
var c1BgPlate = cut1.layers.add(photoBgSoftItem);
c1BgPlate.name = "C1_ZBack_StadiumSoftBG";
c1BgPlate.threeDLayer = true;
c1BgPlate.motionBlur = true;
c1BgPlate.inPoint = 0.70;
animProp(c1BgPlate.property("Position"), [0.70, 3.30], [[W * 0.5, H * 0.5, 220], [W * 0.5 + 34, H * 0.5 - 10, 220]], 20, 20);
animProp(c1BgPlate.property("Scale"),    [0.70, 3.30], [[121, 121, 100], [129, 129, 100]], 20, 20);

// Z-Mid-Far (+115): Giant Outline "HANAZONO 106TH" drifting Left -> Right behind players
var c1MidOutline = addKineticText(cut1, "C1_ZMid_OutlineHANAZONO", "HANAZONO 106TH", FONT_EN_HEAVY, 235, null, {
    is3D: true, italic: true, tracking: 30, strokeCol: COL_CVN_GREEN_B, strokeW: 5, pos: [W * 0.5 - 240, 255, 115]
});
c1MidOutline.inPoint = 0.72;
c1MidOutline.property("Opacity").setValue(74);
animProp(c1MidOutline.property("Position"), [0.72, 1.24, 3.30], [[W * 0.5 - 780, 245, 115], [W * 0.5 - 120, 245, 115], [W * 0.5 + 220, 245, 115]], 88, 16);

// Z-Mid-Near (+52): MASSIVE "IIDA" traversing RIGHT -> LEFT directly BEHIND the rugby players
var c1MidIida = addKineticText(cut1, "C1_ZMid_GiantIIDA_BehindPlayers", "IIDA", FONT_EN_HEAVY, 470, COL_WHITE, {
    is3D: true, italic: true, tracking: 46, strokeCol: COL_CVN_GREEN_B, strokeW: 10, pos: [W * 0.5 + 90, 425, 52]
});
c1MidIida.inPoint = 0.72;
c1MidIida.property("Opacity").setValue(94);
addSoftShadow(c1MidIida, 130, 18, 36, 145, [0.02, 0.04, 0.14]);
animProp(c1MidIida.property("Position"), [0.72, 1.32, 3.30], [[W * 0.5 + 1150, 428, 52], [W * 0.5 + 130, 428, 52], [W * 0.5 - 150, 428, 52]], 90, 14);

// Z-Mid Accent Slash (+42): Crimson diagonal energy beam passing behind players
var c1MidBeam = addSlantPoly(cut1, "C1_ZMid_CrimsonBeam", 2600, 44, 12, COL_RED, null, 0, true, null, [W * 0.5, 510, 42]);
c1MidBeam.inPoint = 0.72;
c1MidBeam.property("Opacity").setValue(85);
animProp(c1MidBeam.property("Position"), [0.72, 1.20, 3.30], [[-1400, 510, 42], [W * 0.5, 510, 42], [W * 0.5 + 190, 510, 42]], 88, 16);

// Z-Front Echo (+14): Twin Emerald + Crimson Energy Echoes bursting outward on color explosion!
var c1EchoCr = cut1.layers.add(photoEchoCrItem);
c1EchoCr.name = "C1_ZFront_CrimsonEcho";
c1EchoCr.threeDLayer = true;
c1EchoCr.motionBlur = true;
c1EchoCr.blendingMode = BlendingMode.SCREEN;
c1EchoCr.inPoint = 0.72;
c1EchoCr.outPoint = 1.48;
animProp(c1EchoCr.property("Position"), [0.72, 1.38], [[W * 0.5, H * 0.5, 22], [W * 0.5 + 78, H * 0.5 - 12, 32]], 86, 18);
animProp(c1EchoCr.property("Scale"),    [0.72, 1.38], [[109, 109, 100], [123, 123, 100]], 86, 18);
animProp(c1EchoCr.property("Opacity"),  [0.72, 0.84, 1.44], [0, 82, 0], 60, 40);

var c1EchoEm = cut1.layers.add(photoEchoEmItem);
c1EchoEm.name = "C1_ZFront_EmeraldEcho";
c1EchoEm.threeDLayer = true;
c1EchoEm.motionBlur = true;
c1EchoEm.blendingMode = BlendingMode.SCREEN;
c1EchoEm.inPoint = 0.72;
c1EchoEm.outPoint = 1.48;
animProp(c1EchoEm.property("Position"), [0.72, 1.38], [[W * 0.5, H * 0.5, 14], [W * 0.5 - 78, H * 0.5 - 14, 24]], 86, 18);
animProp(c1EchoEm.property("Scale"),    [0.72, 1.38], [[109, 109, 100], [123, 123, 100]], 86, 18);
animProp(c1EchoEm.property("Opacity"),  [0.72, 0.84, 1.44], [0, 90, 0], 60, 40);

// Z-Front (0): PRECISION CUTOUT PLAYERS (faster push-in than BG -> true 2.5D parallax depth!)
var c1FgPlayers = cut1.layers.add(photoFgItem);
c1FgPlayers.name = "C1_ZFront_PlayersCutout";
c1FgPlayers.threeDLayer = true;
c1FgPlayers.motionBlur = true;
c1FgPlayers.inPoint = 0.70;
addSoftShadow(c1FgPlayers, 95, 14, 28, 150, [0.02, 0.04, 0.12]);
animProp(c1FgPlayers.property("Position"), [0.70, 3.30], [[W * 0.5, H * 0.5, 0], [W * 0.5 - 34, H * 0.5 - 6, -48]], 24, 24);
animProp(c1FgPlayers.property("Scale"),    [0.70, 3.30], [[108, 108, 100], [120, 120, 100]], 24, 24);

// --- PHASE B: 5-SLICE DIAGONAL PHOTO ASSEMBLY FROM TOP / BOTTOM / LEFT / RIGHT (0.20s..0.74s) ---
var c1SliceRig = cut1.layers.addNull();
c1SliceRig.name = "C1_5SliceAssembly_Rig";
c1SliceRig.threeDLayer = true;
c1SliceRig.property("Anchor Point").setValue([0, 0, 0]);
c1SliceRig.property("Position").setValue([W * 0.5, H * 0.5, 0]);
c1SliceRig.property("Scale").setValue([108, 108, 100]);

var sliceSpecs = [
    { name: "C1_Slice_1_LeftTop",  xL: -220, xR: 395,  p0: [-780, -860,  220], t0: 0.20, t1: 0.58 },
    { name: "C1_Slice_2_Bottom",   xL: 395,  xR: 780,  p0: [ -90, 1120, -140], t0: 0.24, t1: 0.61 },
    { name: "C1_Slice_3_TopHero",  xL: 780,  xR: 1170, p0: [  70,-1120, -220], t0: 0.27, t1: 0.65 },
    { name: "C1_Slice_4_Bottom",   xL: 1170, xR: 1555, p0: [ -70, 1120, -120], t0: 0.31, t1: 0.68 },
    { name: "C1_Slice_5_Right",    xL: 1555, xR: 2160, p0: [ 860, -480,  180], t0: 0.34, t1: 0.72 }
];
for (var s = 0; s < sliceSpecs.length; s++) {
    var sp = sliceSpecs[s];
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
    slLyr.outPoint = 0.74;
    animProp(slLyr.property("Position"), [sp.t0, sp.t1], [sp.p0, [0, 0, 0]], 92, 10);
}

// --- PHASE A: GIANT "IIDA" TYPO-WINDOW PORTAL (0.00s..0.38s — ALSO PRE-10f HOLD FRAME!) ---
var c1PortalBg = cut1.layers.addSolid(COL_INDIGO_DEEP, "C1_Portal_Backdrop", W, H, 1.0, 0.42);
c1PortalBg.inPoint = 0.0;
c1PortalBg.outPoint = 0.34;
animProp(c1PortalBg.property("Opacity"), [0.20, 0.34], [100, 0], 40, 40);

var c1PAccentL = addSlantPoly(cut1, "C1_Portal_AccentRedL", 32, 1450, 390, COL_RED, null, 0, false, null, [185, H * 0.5]);
c1PAccentL.outPoint = 0.34;
animProp(c1PAccentL.property("Position"), [0.03, 0.32], [[185, H * 0.5], [-380, H * 0.5]], 20, 88);

var c1PAccentR = addSlantPoly(cut1, "C1_Portal_AccentGrnR", 24, 1450, 390, COL_CVN_GREEN_B, null, 0, false, null, [1735, H * 0.5]);
c1PAccentR.outPoint = 0.34;
animProp(c1PAccentR.property("Position"), [0.03, 0.32], [[1735, H * 0.5], [2320, H * 0.5]], 20, 88);

var c1PortalRig = cut1.layers.addNull();
c1PortalRig.name = "C1_TypoPortal_Rig";
c1PortalRig.threeDLayer = false;
c1PortalRig.property("Anchor Point").setValue([0, 0]);
c1PortalRig.property("Position").setValue([W * 0.5, H * 0.52]);
animProp(c1PortalRig.property("Scale"), [0.00, 0.05, 0.36], [[100, 100], [105, 105], [760, 760]], 18, 92);

var c1PortalPhoto = cut1.layers.add(photoPlateItem);
c1PortalPhoto.name = "C1_Portal_PhotoInsideIIDA";
c1PortalPhoto.motionBlur = true;
attachToParent(c1PortalPhoto, c1PortalRig, [0, -10]);
animProp(c1PortalPhoto.property("Scale"), [0.00, 0.36], [[108, 108], [136, 136]], 30, 30);
c1PortalPhoto.outPoint = 0.38;
animProp(c1PortalPhoto.property("Opacity"), [0.26, 0.38], [100, 0], 40, 40);

var c1PortalMatte = addKineticText(cut1, "C1_Portal_IIDAMatte", "IIDA", FONT_EN_HEAVY, 640, COL_WHITE, {
    is3D: false, italic: true, tracking: 28, parent: c1PortalRig, pos: [0, 12]
});
c1PortalMatte.outPoint = 0.38;
setAlphaMatte(c1PortalPhoto, c1PortalMatte);

var c1PortalStroke = addKineticText(cut1, "C1_Portal_IIDAStroke", "IIDA", FONT_EN_HEAVY, 640, null, {
    is3D: false, italic: true, tracking: 28, strokeCol: COL_WHITE, strokeW: 10, parent: c1PortalRig, pos: [0, 12]
});
c1PortalStroke.outPoint = 0.38;
animProp(c1PortalStroke.property("Opacity"), [0.24, 0.38], [95, 0], 40, 40);

var c1PortalTop = addKineticText(cut1, "C1_Portal_TopTitle", "祝！花園出場  —  全国高校ラグビー 長野県代表", FONT_JP_BLACK, 44, COL_WHITE, {
    is3D: false, italic: true, tracking: 24, pos: [W * 0.5, 165]
});
c1PortalTop.outPoint = 0.34;
animProp(c1PortalTop.property("Position"), [0.03, 0.30], [[W * 0.5, 165], [W * 0.5, 40]], 20, 88);
animProp(c1PortalTop.property("Opacity"),  [0.18, 0.32], [100, 0], 40, 40);

var c1PortalBot = addKineticText(cut1, "C1_Portal_BotSub", "106TH HANAZONO  //  IIDA HIGH SCHOOL RUGBY", FONT_EN_ITAL, 32, COL_CVN_GREEN_B, {
    is3D: false, italic: false, tracking: 65, pos: [W * 0.5, 912]
});
c1PortalBot.outPoint = 0.34;
animProp(c1PortalBot.property("Position"), [0.03, 0.30], [[W * 0.5, 912], [W * 0.5, 1040]], 20, 88);
animProp(c1PortalBot.property("Opacity"),  [0.18, 0.32], [100, 0], 40, 40);

// --- FOREGROUND HERO GRAPHICS AFTER LOCK-IN (0.74s..3.30s, ZERO player face overlap & inside 90% safe!) ---
var c1Badge = addFlipBadge3D(cut1, "C1_FlipBadge_Hanazono", 560, 108, COL_RED, COL_RED_DEEP, "祝！花園出場", FONT_JP_BLACK, 64, COL_WHITE, [430, 152, -55], null, true);
addLightSweep(c1Badge.front, 1.15, 2.10, 115, 68, -20);
animProp(c1Badge.rig.property("X Rotation"), [0.74, 1.14], [-88, 0], 90, 14);
animProp(c1Badge.rig.property("Position"),   [0.74, 1.14, 3.30], [[210, 152, -55], [430, 152, -55], [452, 152, -65]], 90, 14);
setSubtreeInOut(cut1, c1Badge.rig, 0.72, 3.8, 0.04);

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
animProp(c1SubRig.property("Position"), [0.84, 1.24, 3.30], [[-360, 248, -50], [442, 248, -50], [462, 248, -58]], 90, 14);
setSubtreeInOut(cut1, c1SubRig, 0.82, 3.8, 0.05);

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
animProp(c1TopTag.property("Position"), [0.78, 1.18], [[2380, 106], [1515, 106]], 90, 14);
setSubtreeInOut(cut1, c1TopTag, 0.76, 3.8, 0.05);

// BOTTOM HERO RIBBON (y=852 over green turf! Keeps ALL players' bodies & faces 100% open!)
var c1HeroRig = cut1.layers.addNull();
c1HeroRig.name = "C1_HeroIida_Rig";
c1HeroRig.threeDLayer = true;
c1HeroRig.property("Anchor Point").setValue([0, 0, 0]);
c1HeroRig.property("Position").setValue([W * 0.5, 852, -62]);

var c1HeroRib = addOrigamiRibbon3D(cut1, "C1_HeroWhiteRibbon", 2320, 178, COL_WHITE, COL_INDIGO_DEEP, COL_RED, [0, 0, 12], c1HeroRig);
addLightSweep(c1HeroRib.face, 1.45, 2.65, 150, 50, -20);
addSlantPoly(cut1, "C1_HeroEmeraldBar", 780, 14, 4, COL_CVN_GREEN, null, 0, true, c1HeroRig, [640, 82, 2]);

var c1YearTile = addFlipBadge3D(cut1, "C1_YearTile", 224, 112, COL_INDIGO_DEEP, COL_INDIGO_MID, null, FONT_EN_ITAL, 10, COL_WHITE, [-560, 2, -14], c1HeroRig, false);
addKineticText(cut1, "C1_Year_Top", "長野代表", FONT_JP_BLACK, 30, COL_WHITE, { is3D: true, italic: true, tracking: 14, parent: c1YearTile.rig, pos: [6, -21, -12] });
addKineticText(cut1, "C1_Year_Bot", "IIDA", FONT_EN_ITAL, 46, COL_CVN_GREEN_B, { is3D: true, italic: false, tracking: 26, parent: c1YearTile.rig, pos: [-4, 24, -12] });

var c1HeroMain = addKineticText(cut1, "C1_Txt_IidaMain", "飯田高校", FONT_JP_BLACK, 144, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 32, parent: c1HeroRig, pos: [-68, 4, -16]
});
addSoftShadow(c1HeroMain, 85, 14, 24, 145, [0.04, 0.08, 0.22]);
addLightSweep(c1HeroMain, 1.65, 2.85, 145, 62, -18);

addSlantPoly(cut1, "C1_HeroDiv", 8, 110, 16, COL_RED, null, 0, true, c1HeroRig, [295, 2, -10]);
addKineticText(cut1, "C1_Txt_Goal1", "全国の舞台へ！", FONT_JP_BLACK, 43, COL_RED, {
    is3D: true, italic: true, tracking: 10, parent: c1HeroRig, pos: [498, -22, -14]
});
addKineticText(cut1, "C1_Txt_Goal2", "ROAD TO HANAZONO", FONT_EN_ITAL, 23, COL_SLATE_DARK, {
    is3D: true, italic: false, tracking: 26, parent: c1HeroRig, pos: [488, 30, -14]
});

animProp(c1HeroRig.property("X Rotation"), [0.88, 1.32], [88, 0], 90, 14);
animProp(c1HeroRig.property("Position"),   [0.88, 1.32, 3.30], [[W * 0.5, 1020, 140], [W * 0.5 - 10, 852, -55], [W * 0.5 - 16, 852, -45]], 90, 14);
setSubtreeInOut(cut1, c1HeroRig, 0.86, 3.8, 0.04);

addShutterFlash(cut1, "C1_LockFlash", 0.72, 72, 3.8, COL_WHITE);
addSpeedStreaks(cut1, "C1_Burst", 0.66, 0.36, COL_RED, COL_CVN_GREEN_B, -280);


// ============================================================================
// 3. CUT 2 (3.30s - 8.90s / 5.60s = 168f):
//    [BEAT 0: 0.00s..0.92s] RAPID 4-BEAT FULL-SCREEN TYPO STROBE (clears TR1 Wipe @ 0.24s!)
//      -> 0.00..0.34s: Navy    "1回戦"    (ROUND 1)
//      -> 0.34..0.53s: Emerald "飯田高校" (NAGANO)
//      -> 0.53..0.72s: Crimson "VS"       (HANAZONO)
//      -> 0.72..0.92s: White   "松山聖陵" (EHIME)
//    [BEAT 1: 0.92s..2.15s] CLEAN SPLIT ARENA x UNCROPPED CENTER-HERO CUTOUT PLAYERS + UPPER MATCHUP CARD
//      -> Subtractive broadcast design: NO edge-clipped photos, NO background watermark English/kanji noise
//      -> Symmetric Deep Navy / Satin White diagonal arena split cleanly behind center VS badge
//      -> 100% opaque uncropped Iida scrum cutout centered proudly at full ~75% width (zero edge clipping, zero face overlap)
//    [BEAT 2: 2.15s..5.60s] Center players recede softly in depth -> Signature Multi-Layer 3D Lower-Third
//      -> Synced to SE3 RibbonSnap @ 5.45s (= CUT2 local 2.15s)!
//      -> "12.28 月曜/MON" + "KICK OFF 午前10:55" + "J SPORTS 4 で生中継！"
// ============================================================================
var cut2 = proj.items.addComp("CUT02_Strobe_MatchupPhotoV3", W, H, 1.0, 6.2, FPS);
cut2.parentFolder = fCuts;
cut2.motionBlur = true;
cut2.shutterAngle = 180;

cut2.layers.addSolid(COL_OFFWHITE, "C2_BG_White", W, H, 1.0, 6.2);

var cam2 = add3DCameraRig(cut2, "Cut2");
animProp(cam2.rig.property("Y Rotation"), [0.0, 0.92, 1.35, 2.08, 2.68, 5.60], [0, -8, -1.5, 2, -3, 3], 82, 24);
animProp(cam2.rig.property("X Rotation"), [0.0, 0.92, 2.08, 2.68, 5.60], [0, 2.0, 0.8, -2.0, 0.8], 78, 26);
animProp(cam2.cam.property("Position"),   [0.0, 0.92, 1.35, 2.08, 2.68, 5.60], [[0, 0, -2050], [0, 0, -2240], [0, 0, -2020], [0, 0, -1960], [0, 0, -2060], [0, 0, -1960]], 82, 24);
addImpactShake(cam2.shakeRig, 0.94, 24);

// --- BEAT 1 & 2: CLEAN SYMMETRIC MATCHUP ARENA (starts at t=0.92s right after 4-beat Strobe!) ---
// Left Split Field (Deep Navy: right diagonal edge passes cleanly behind center VS @ x=960, y=242)
var c2LeftField = addSlantPoly(cut2, "C2_SplitField_Navy", 1880, 1960, 520, COL_INDIGO_DEEP, null, 0, true, null, [-142, H * 0.5, 220]);
c2LeftField.inPoint = 0.92;
addSoftShadow(c2LeftField, 110, 22, 42, 135, [0.03, 0.06, 0.16]);
animProp(c2LeftField.property("Position"), [0.92, 1.24, 5.60], [[-720, H * 0.5, 220], [-142, H * 0.5, 220], [-142, H * 0.5, 220]], 88, 18);

// Central Blazing Crimson Diagonal Seam (passes cleanly through screen center x=960 at upper header y=242)
// Reason kept (decor 1/2): structural split boundary separating Iida Navy vs Matsuyama White matchup halves.
var c2Seam = addSlantPoly(cut2, "C2_CrimsonSeam", 42, 1960, 520, COL_RED, null, 0, true, null, [W * 0.5 - 171, H * 0.5, 150]);
c2Seam.inPoint = 0.92;
addSoftShadow(c2Seam, 95, 14, 24, 145, [0.04, 0.06, 0.16]);
animProp(c2Seam.property("Scale"),    [0.92, 1.24], [[100, 0, 100], [100, 100, 100]], 90, 14);
animProp(c2Seam.property("Position"), [0.92, 5.60], [[W * 0.5 - 171, H * 0.5, 150], [W * 0.5 - 171, H * 0.5, 150]], 86, 20);

// 100% OPAQUE UNCROPPED CENTER-HERO CUTOUT PLAYERS (width ~75%, zero edge clipping, visually centered at x=960, y=418..995)
// Recedes cleanly in center depth as Beat 2 Lower-Third unfolds at t=2.02s..2.34s (never shoved to side edge!)
var c2CenterFg = cut2.layers.add(photoFgItem);
c2CenterFg.name = "C2_Center_CutoutIidaPlayers";
c2CenterFg.threeDLayer = true;
c2CenterFg.motionBlur = true;
c2CenterFg.inPoint = 0.92;
c2CenterFg.outPoint = 2.40;
addSoftShadow(c2CenterFg, 95, 14, 28, 145, [0.02, 0.04, 0.12]);
animProp(c2CenterFg.property("Position"), [0.92, 1.30, 2.02, 2.34], [[930, 745, 120], [930, 678, -18], [930, 672, -30], [930, 725, 110]], 88, 16);
animProp(c2CenterFg.property("Scale"),    [0.92, 1.30, 2.02, 2.34], [[74, 74, 100], [80, 80, 100], [81.5, 81.5, 100], [74, 74, 100]], 88, 16);
animProp(c2CenterFg.property("Opacity"),  [0.92, 1.06, 2.02, 2.32], [0, 100, 100, 0], 45, 45);

// MATCHUP MASTER RIG (strictly centered at x=960 in upper arena y=242 -> y=274 with generous clearance above players!)
var c2MatchRig = cut2.layers.addNull();
c2MatchRig.name = "C2_Matchup_Rig";
c2MatchRig.threeDLayer = true;
c2MatchRig.property("Anchor Point").setValue([0, 0, 0]);
c2MatchRig.property("Position").setValue([W * 0.5, 242, -35]);
animProp(c2MatchRig.property("Position"), [0.92, 2.08, 2.60], [[W * 0.5, 242, -35], [W * 0.5, 242, -35], [W * 0.5, 274, -20]], 88, 16);
animProp(c2MatchRig.property("Scale"),    [0.92, 2.08, 2.60], [[88, 88, 100], [88, 88, 100], [88, 88, 100]], 88, 16);

// Left Team: 飯田高校（長野県代表）
var c2IidaRig = cut2.layers.addNull();
c2IidaRig.name = "C2_Team_Iida_Rig";
c2IidaRig.threeDLayer = true;
c2IidaRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2IidaRig, c2MatchRig, [-490, 0, 0]);

var c2IidaMain = addKineticText(cut2, "C2_Txt_Iida", "飯田高校", FONT_JP_BLACK, 146, COL_WHITE, {
    is3D: true, italic: true, tracking: 22, parent: c2IidaRig, pos: [0, -18, -8]
});
addSoftShadow(c2IidaMain, 130, 14, 24, 145, [0.01, 0.02, 0.08]);
addSlantPoly(cut2, "C2_IidaAccentLine", 550, 12, 4, COL_CVN_GREEN_B, null, 0, true, c2IidaRig, [-8, 72, -4]);
addKineticText(cut2, "C2_Txt_IidaPref", "長野県代表", FONT_JP_BOLD, 42, [0.88, 0.95, 1.0], {
    is3D: true, italic: false, tracking: 55, parent: c2IidaRig, pos: [-8, 114, -8]
});
animProp(c2IidaRig.property("Position"), [0.92, 1.30], [[-1280, 0, -280], [-490, 0, 0]], 92, 12);

// Right Team: 松山聖陵（愛媛県代表）
var c2MatsuRig = cut2.layers.addNull();
c2MatsuRig.name = "C2_Team_Matsu_Rig";
c2MatsuRig.threeDLayer = true;
c2MatsuRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2MatsuRig, c2MatchRig, [490, 0, 0]);

var c2MatsuMain = addKineticText(cut2, "C2_Txt_Matsu", "松山聖陵", FONT_JP_BLACK, 146, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 22, parent: c2MatsuRig, pos: [0, -18, -8]
});
addSoftShadow(c2MatsuMain, 65, 12, 20, 145, [0.04, 0.08, 0.22]);
addSlantPoly(cut2, "C2_MatsuAccentLine", 550, 12, 4, COL_INDIGO_MID, null, 0, true, c2MatsuRig, [8, 72, -4]);
addKineticText(cut2, "C2_Txt_MatsuPref", "愛媛県代表", FONT_JP_BOLD, 42, COL_SLATE_DARK, {
    is3D: true, italic: false, tracking: 55, parent: c2MatsuRig, pos: [8, 114, -8]
});
animProp(c2MatsuRig.property("Position"), [0.94, 1.32, 5.60], [[1280, 0, -280], [490, 0, 0], [490, 0, 0]], 92, 12);

// Center 3D Flip "VS" + "1回戦"
var c2VsBadge = addFlipBadge3D(cut2, "C2_VS_Tile", 184, 130, COL_RED, COL_RED_DEEP, "VS", FONT_EN_ITAL, 80, COL_WHITE, [0, -4, -22], c2MatchRig, false);
addLightSweep(c2VsBadge.front, 1.30, 2.05, 95, 72, -20);
animProp(c2VsBadge.rig.property("X Rotation"), [0.96, 1.34], [-90, 0], 90, 14);
animProp(c2VsBadge.rig.property("Scale"),      [0.96, 1.24, 1.36], [[50, 50, 100], [114, 114, 100], [100, 100, 100]], 88, 18);

var c2R1Badge = addFlipBadge3D(cut2, "C2_Round1_Tile", 232, 64, COL_INDIGO_DEEP, COL_INDIGO_MID, "1回戦", FONT_JP_BLACK, 40, COL_WHITE, [22, -134, -22], c2MatchRig, false);
animProp(c2R1Badge.rig.property("X Rotation"), [1.00, 1.38], [-88, 0], 90, 14);
setSubtreeInOut(cut2, c2MatchRig, 0.92, 6.2, 0.0);

// --- BEAT 0: 4-BEAT FULL-SCREEN TYPO STROBE (Card 1 clears TR1 Wipe exit @ 0.24s!) ---
function addStrobeCard(idx, tStart, tEnd, bgCol, mainStr, mainFont, mainSize, mainCol, subStr, subCol, strokeOnlySub) {
    var bg = cut2.layers.addSolid(bgCol, "C2_StrobeBG_" + idx, W, H, 1.0, tEnd - tStart + 0.02);
    bg.startTime = tStart;
    bg.inPoint = tStart;
    bg.outPoint = tEnd;

    var bSub = addKineticText(cut2, "C2_StrobeSub_" + idx, subStr, FONT_EN_HEAVY, 360, strokeOnlySub ? null : subCol, {
        is3D: false, italic: true, tracking: 35, strokeCol: strokeOnlySub ? subCol : null, strokeW: strokeOnlySub ? 6 : 0, pos: [W * 0.5, H * 0.52]
    });
    bSub.inPoint = tStart; bSub.outPoint = tEnd;
    bSub.property("Opacity").setValue(strokeOnlySub ? 55 : 24);
    animProp(bSub.property("Scale"), [tStart, tEnd], [[118, 118], [98, 98]], 20, 20);

    var mTxt = addKineticText(cut2, "C2_StrobeMain_" + idx, mainStr, mainFont, mainSize, mainCol, {
        is3D: false, italic: true, tracking: 24, pos: [W * 0.5, H * 0.50]
    });
    mTxt.inPoint = tStart; mTxt.outPoint = tEnd;
    animProp(mTxt.property("Scale"), [tStart, tStart + 0.08, tEnd], [[145, 145], [102, 102], [96, 96]], 90, 14);
}
addStrobeCard(1, 0.00, 0.34, COL_INDIGO_DEEP, "1回戦",    FONT_JP_BLACK, 260, COL_WHITE,       "ROUND 1",  COL_RED_BRIGHT, true);
addStrobeCard(2, 0.34, 0.53, COL_CVN_GREEN,   "飯田高校", FONT_JP_BLACK, 235, COL_WHITE,       "NAGANO",   COL_WHITE,      true);
addStrobeCard(3, 0.53, 0.72, COL_RED,         "VS",       FONT_EN_ITAL,  380, COL_WHITE,       "HANAZONO", COL_WHITE,      true);
addStrobeCard(4, 0.72, 0.92, COL_WHITE,       "松山聖陵", FONT_JP_BLACK, 235, COL_INDIGO_DEEP, "EHIME",    COL_INDIGO_MID, true);

// --- BEAT 2: MULTI-LAYER 3D ORIGAMI LOWER-THIRD (t=2.15s..5.60s, synced to SE3 @ 5.45s!) ---
var c2LowRig = cut2.layers.addNull();
c2LowRig.name = "C2_OrigamiLowerThird_Rig";
c2LowRig.threeDLayer = true;
c2LowRig.property("Anchor Point").setValue([0, 0, 0]);
c2LowRig.property("Position").setValue([W * 0.5, 755, -35]);

var c2TailInd = addOrigamiRibbon3D(cut2, "C2_LT_TailIndigo", 1050, 96, COL_INDIGO_DEEP, COL_INDIGO_MID, COL_RED, [-720, 128, 30], c2LowRig);
animProp(c2TailInd.rig.property("Position"), [2.15, 2.64], [[-1550, 160, 80], [-720, 128, 30]], 90, 14);

var c2ArchR = addOrigamiRibbon3D(cut2, "C2_LT_ArchRight", 1180, 92, COL_INDIGO_MID, COL_INDIGO_DEEP, null, [560, -124, 22], c2LowRig);
animProp(c2ArchR.rig.property("Position"), [2.20, 2.70], [[1550, -150, 80], [560, -124, 22]], 90, 14);
addKineticText(cut2, "C2_Txt_LiveTag", "LIVE BROADCAST", FONT_EN_ITAL, 36, COL_WHITE, {
    is3D: true, italic: false, tracking: 60, parent: c2ArchR.rig, pos: [-260, 2, -8]
});

var c2WhiteRibbon = addOrigamiRibbon3D(cut2, "C2_LT_WhiteRibbon", 1640, 212, COL_WHITE, COL_ICE_SHADOW, null, [40, 0, 0], c2LowRig);
addLightSweep(c2WhiteRibbon.face, 3.05, 4.45, 165, 50, -20);
animProp(c2WhiteRibbon.rig.property("X Rotation"), [2.15, 2.66], [86, 0], 90, 14);
animProp(c2WhiteRibbon.rig.property("Position"),   [2.15, 2.66], [[40, 140, 160], [40, 0, 0]], 90, 14);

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
animProp(c2TimeRig.property("Position"), [2.28, 2.76], [[-320, 0, -18], [-175, 0, -18]], 90, 14);

addSlantPoly(cut2, "C2_LT_Divider", 10, 148, 20, COL_RED, null, 0, true, c2LowRig, [122, 0, -12]);

var c2JsRig = cut2.layers.addNull();
c2JsRig.name = "C2_JSports4_Block_Rig";
c2JsRig.threeDLayer = true;
c2JsRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2JsRig, c2LowRig, [455, -28, -22]);
addJSports4Homage(cut2, "C2_JS4", 92, [0, 0, 0], c2JsRig, false);
addKineticText(cut2, "C2_Txt_LiveJP", "で生中継！", FONT_JP_BLACK, 54, COL_RED, {
    is3D: true, italic: true, tracking: 24, parent: c2JsRig, pos: [28, 76, -4]
});
animProp(c2JsRig.property("Position"),   [2.32, 2.82], [[680, -28, -140], [455, -28, -22]], 90, 14);
animProp(c2JsRig.property("Y Rotation"), [2.32, 2.82], [-42, 0], 90, 14);

var c2DateRig = cut2.layers.addNull();
c2DateRig.name = "C2_DateFlip_Rig";
c2DateRig.threeDLayer = true;
c2DateRig.property("Anchor Point").setValue([0, 0, 0]);
attachToParent(c2DateRig, c2LowRig, [-625, -14, -36]);

var c2DateBase = addFlipBadge3D(cut2, "C2_DateTile", 320, 236, COL_RED, COL_RED_DEEP, null, FONT_EN_ITAL, 10, COL_WHITE, [0, 0, 0], c2DateRig, false);
addLightSweep(c2DateBase.front, 2.70, 3.85, 110, 68, -20);
addKineticText(cut2, "C2_Txt_DateNum", "12.28", FONT_EN_ITAL, 100, COL_WHITE, {
    is3D: true, italic: false, tracking: 6, parent: c2DateRig, pos: [4, -22, -14]
});
addKineticText(cut2, "C2_Txt_DateDay", "月曜 / MON", FONT_JP_BLACK, 38, COL_WHITE, {
    is3D: true, italic: true, tracking: 24, parent: c2DateRig, pos: [-8, 62, -14]
});
animProp(c2DateRig.property("X Rotation"), [2.18, 2.72], [-90, 0], 90, 14);
animProp(c2DateRig.property("Y Rotation"), [2.18, 2.76], [32, -5], 88, 16);

setSubtreeInOut(cut2, c2LowRig, 2.13, 6.2, 0.04);
addShutterFlash(cut2, "C2_ClashFlash", 0.94, 68, 6.2, COL_WHITE);
addSpeedStreaks(cut2, "C2_Clash", 0.92, 0.38, COL_RED_BRIGHT, COL_CVN_GREEN_B, -320);
addSpeedStreaks(cut2, "C2_Reveal", 2.18, 0.36, COL_RED, COL_INDIGO_MID, -300);


// ============================================================================
// 4. CUT 3 (8.90s - 12.60s / 3.70s = 111f):
//    FULL-WIDE HIGH-KEY SOFT PHOTO BG (1920x1080 UNCROPPED) x MINIMALIST CENTERED 3D ORIGAMI CALL CTA
//    - Subtractive broadcast design: NO edge photo slits, NO background noise typography, NO cluttered border bars
//    - Full-width rugby scrum photo breathes cleanly across entire 1920x1080 canvas in luminous high-key soft focus
//    - Centered 3-tier CTA hierarchy inside 90% title-safe seamlessly bridges into CUT 4 Pure White Hold
// ============================================================================
var cut3 = proj.items.addComp("CUT03_CallCTA_FullWideHighKey", W, H, 1.0, 4.2, FPS);
cut3.parentFolder = fCuts;
cut3.motionBlur = true;
cut3.shutterAngle = 180;

// Base Pure White Luminous Studio Canvas
cut3.layers.addSolid(COL_WHITE, "C3_BG_PureWhite", W, H, 1.0, 4.2);

// Full-Width 1920x1080 Uncropped Scrum Photo (Soft High-Key Background with Gentle Slow Push-In)
var c3FullPhoto = cut3.layers.add(photoHeroItem);
c3FullPhoto.name = "C3_BG_FullWideScrumPhoto";
c3FullPhoto.motionBlur = true;
c3FullPhoto.property("Opacity").setValue(36);
animProp(c3FullPhoto.property("Position"), [0.00, 3.70], [[W * 0.5, H * 0.50], [W * 0.5, H * 0.495]], 20, 20);
animProp(c3FullPhoto.property("Scale"),    [0.00, 3.70], [[102, 102], [107, 107]], 20, 20);
var c3BlurFx = tryAddEffect(c3FullPhoto, "ADBE Gaussian Blur 2", "C3_SoftBlur");
if (c3BlurFx) {
    try { c3BlurFx.property(1).setValue(10); } catch (e) {}
    try { c3BlurFx.property(3).setValue(1); } catch (e) {} // Repeat Edge Pixels = ON
}

// Soft Center High-Key Halo Veil (keeps outer photo vivid while guaranteeing broadcast contrast behind centered CTA)
var c3Halo = cut3.layers.addSolid(COL_WHITE, "C3_SoftCenterVeil", W, H, 1.0, 4.2);
c3Halo.property("Opacity").setValue(54);
addPolyMask(c3Halo, "CenterSoftVeilMask", [
    [220, 145],
    [1700, 145],
    [1700, 915],
    [220, 915]
], 220);

var cam3 = add3DCameraRig(cut3, "Cut3");
animProp(cam3.rig.property("Y Rotation"), [0.0, 0.52, 3.70], [3.0, -0.6, 0.8], 84, 22);
animProp(cam3.rig.property("X Rotation"), [0.0, 0.52, 3.70], [-1.0, 0.3, -0.3], 80, 24);
animProp(cam3.cam.property("Position"),   [0.0, 0.52, 3.70], [[0, 0, -2120], [0, 0, -2040], [0, 0, -1990]], 84, 22);

// --- CENTERED 3-TIER CTA STACK (Clean Whitespace, Strict 90% Safe, Zero Visual Clutter) ---

// ROW 1 (y=268): [J SPORTS 4 homage] + "をご希望のお客様は" (centered cleanly on luminous backdrop)
var c3TopRig = cut3.layers.addNull();
c3TopRig.name = "C3_TopRow_Rig";
c3TopRig.threeDLayer = true;
c3TopRig.property("Anchor Point").setValue([0, 0, 0]);
c3TopRig.property("Position").setValue([W * 0.5, 268, -20]);
addJSports4Homage(cut3, "C3_JS4", 84, [-262, 0, 0], c3TopRig, false);
var c3ReqTxt = addKineticText(cut3, "C3_Txt_Request", "をご希望のお客様は", FONT_JP_BLACK, 54, COL_INDIGO_DEEP, {
    is3D: true, italic: true, tracking: 14, parent: c3TopRig, pos: [222, 4, -6]
});
addSoftShadow(c3ReqTxt, 40, 6, 14, 145, [1.0, 1.0, 1.0]);
animProp(c3TopRig.property("Position"),   [0.06, 0.48], [[W * 0.5, 200, -240], [W * 0.5, 268, -20]], 90, 14);
animProp(c3TopRig.property("X Rotation"), [0.06, 0.48], [-55, 0], 90, 14);

// ROW 2 (y=486): Floating Crimson 3D Origami Ribbon + "今すぐお電話ください！" (width 1340 leaves wide photo breathing room!)
var c3CtaRig = cut3.layers.addNull();
c3CtaRig.name = "C3_MainCTA_Rig";
c3CtaRig.threeDLayer = true;
c3CtaRig.property("Anchor Point").setValue([0, 0, 0]);
c3CtaRig.property("Position").setValue([W * 0.5, 486, -34]);

var c3CtaRib = addOrigamiRibbon3D(cut3, "C3_CTA_FloatingRibbon", 1340, 156, COL_RED, COL_RED_DEEP, null, [0, 0, 12], c3CtaRig);
addLightSweep(c3CtaRib.face, 0.90, 1.95, 140, 52, -20);
animProp(c3CtaRib.rig.property("X Rotation"), [0.18, 0.62], [-86, 0], 90, 14);
animProp(c3CtaRib.rig.property("Position"),   [0.18, 0.62], [[0, 40, 140], [0, 0, 12]], 90, 14);

var c3CtaTxt = addKineticText(cut3, "C3_Txt_CallNow", "今すぐお電話ください！", FONT_JP_BLACK, 82, COL_WHITE, {
    is3D: true, italic: true, tracking: 18, parent: c3CtaRig, pos: [0, 3, -14]
});
addSoftShadow(c3CtaTxt, 85, 8, 16, 145, [0.30, 0.0, 0.03]);
animProp(c3CtaTxt.property("Position"), [0.24, 0.66], [[0, 26, -14], [0, 3, -14]], 92, 12);
animProp(c3CtaTxt.property("Opacity"),  [0.24, 0.44], [0, 100], 60, 30);

// ROW 3 (y=748): Clean White Origami Shelf + FreeAccess 0800-800-2794 Vector Logo (aligns visually with CUT 4 hold!)
var c3FaRig = cut3.layers.addNull();
c3FaRig.name = "C3_FreeAccess_Rig";
c3FaRig.threeDLayer = true;
c3FaRig.property("Anchor Point").setValue([0, 0, 0]);
c3FaRig.property("Position").setValue([W * 0.5, 748, -28]);

var c3FaShelf = addOrigamiRibbon3D(cut3, "C3_FA_OrigamiShelf", 1180, 184, COL_WHITE, COL_ICE_SHADOW, COL_CVN_GREEN, [0, 0, 10], c3FaRig);
addLightSweep(c3FaShelf.face, 1.55, 2.75, 140, 36, -20);

var c3FaLogo = cut3.layers.add(pcFa);
c3FaLogo.name = "C3_FreeAccess_Vector";
c3FaLogo.threeDLayer = true;
c3FaLogo.collapseTransformation = false;
c3FaLogo.motionBlur = true;
attachToParent(c3FaLogo, c3FaRig, [-2, 6, -16]);
animProp(c3FaLogo.property("Scale"), [0.72, 1.18, 2.18, 2.46, 2.74], [[74, 74, 100], [80, 80, 100], [80, 80, 100], [84, 84, 100], [80, 80, 100]], 84, 20);

animProp(c3FaRig.property("X Rotation"), [0.62, 1.10], [86, 0], 90, 14);
animProp(c3FaRig.property("Position"),   [0.62, 1.10], [[W * 0.5, 860, 140], [W * 0.5, 748, -28]], 90, 14);
setSubtreeInOut(cut3, c3FaRig, 0.60, 4.2, 0.05);


// ============================================================================
// 5. CUT 4 (12.60s - 15.00s / 2.40s = 72f):
//    Pure White Background Centered Complete Hold: [cvn Logo] + [FreeAccess 0800-800-2794] ONLY
//    - Settles crisply by t=0.40s -> 2.00s (60f) rock-solid static hold matching Post 10f Hold!
// ============================================================================
var cut4 = proj.items.addComp("CUT04_Closing_CVN", W, H, 1.0, 3.6, FPS);
cut4.parentFolder = fCuts;

cut4.layers.addSolid(COL_WHITE, "C4_BG_PureWhite", W, H, 1.0, 3.6);

var c4Cvn = cut4.layers.add(pcCvn);
c4Cvn.name = "CVN_MainColor_Logo";
c4Cvn.collapseTransformation = true;
c4Cvn.property("Position").setValue([W * 0.5 - 4.3, 405]);
animProp(c4Cvn.property("Scale"),   [0.00, 0.36], [[94.0, 94.0], [100.14, 100.14]], 86, 16);
animProp(c4Cvn.property("Opacity"), [0.00, 0.26], [0, 100], 60, 30);

var c4Fa = cut4.layers.add(pcFa);
c4Fa.name = "FreeAccess_0800_Logo";
c4Fa.collapseTransformation = true;
c4Fa.property("Position").setValue([W * 0.5 - 2.4, 698]);
animProp(c4Fa.property("Scale"),   [0.06, 0.40], [[77.0, 77.0], [82.06, 82.06]], 86, 16);
animProp(c4Fa.property("Opacity"), [0.06, 0.30], [0, 100], 60, 30);


// ============================================================================
// 6. MAIN 15s CM BODY COMP (15s00f = 450f @ 29.97fps) + 3 INTEGRATED 3D ORIGAMI WIPES
// ============================================================================
var mainComp = proj.items.addComp("CVN_Iida_Rugby_CM_15s", W, H, 1.0, 450 * FD_EXACT, FPS);
var fd = mainComp.frameDuration;
mainComp.duration = 450 * fd;
mainComp.motionBlur = true;
mainComp.shutterAngle = 180;

var lCut1 = mainComp.layers.add(cut1); lCut1.startTime = 0.0;   lCut1.outPoint = 3.30;
var lCut2 = mainComp.layers.add(cut2); lCut2.startTime = 3.30;  lCut2.inPoint = 3.30;  lCut2.outPoint = 8.90;
var lCut3 = mainComp.layers.add(cut3); lCut3.startTime = 8.90;  lCut3.inPoint = 8.90;  lCut3.outPoint = 12.60;
var lCut4 = mainComp.layers.add(cut4); lCut4.startTime = 12.60; lCut4.inPoint = 12.60; lCut4.outPoint = 450 * fd;

function addOrigamiFullWipe(tCenter, colLead, colMid, colTrail, dirSign, idx) {
    var d = dirSign || 1;
    var p1 = addSlantPoly(mainComp, "OrigamiWipe_A_" + idx, 2500, 1550, 420, colLead, null, 0, true, null, [-1800 * d, H * 0.5, -180]);
    addSoftShadow(p1, 100, 20, 36, 145, [0.02, 0.04, 0.14]);
    p1.inPoint = tCenter - 0.18; p1.outPoint = tCenter + 0.22;
    animProp(p1.property("Position"),   [tCenter - 0.17, tCenter - 0.01, tCenter + 0.19], [[W*0.5 - 2400*d, H*0.5, -180], [W*0.5, H*0.5, -180], [W*0.5 + 2400*d, H*0.5, -180]], 45, 45);
    animProp(p1.property("Y Rotation"), [tCenter - 0.17, tCenter, tCenter + 0.19], [-28*d, 0, 26*d], 45, 45);

    var p2 = addSlantPoly(mainComp, "OrigamiWipe_B_" + idx, 1150, 1550, 420, colMid, null, 0, true, null, [-1600 * d, H * 0.5, -260]);
    p2.inPoint = tCenter - 0.13; p2.outPoint = tCenter + 0.24;
    animProp(p2.property("Position"),   [tCenter - 0.12, tCenter + 0.03, tCenter + 0.21], [[W*0.5 - 2300*d, H*0.5, -260], [W*0.5, H*0.5, -260], [W*0.5 + 2300*d, H*0.5, -260]], 45, 45);

    var p3 = addSlantPoly(mainComp, "OrigamiWipe_C_" + idx, 420, 1550, 420, colTrail, null, 0, true, null, [-1500 * d, H * 0.5, -320]);
    p3.inPoint = tCenter - 0.09; p3.outPoint = tCenter + 0.25;
    animProp(p3.property("Position"),   [tCenter - 0.08, tCenter + 0.06, tCenter + 0.23], [[W*0.5 - 2200*d, H*0.5, -320], [W*0.5, H*0.5, -320], [W*0.5 + 2200*d, H*0.5, -320]], 45, 45);
}

// 3 signature 3D origami full-screen wipes synced to SE2 (3.18s), SE4 (8.78s), SE5 (12.46s)!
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
var aepFile = new File(FINAL_DIR + "/CVN_Iida_Rugby_CM_15s.aep");
proj.save(aepFile);

try { masterComp.openInViewer(); } catch (_e) {}

app.endUndoGroup();

return JSON.stringify({
    ok: true,
    version: "15s_v3_2_center_hero_matchup_master21s",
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

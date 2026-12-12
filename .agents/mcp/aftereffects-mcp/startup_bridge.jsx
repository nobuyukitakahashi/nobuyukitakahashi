// ============================================================================
// Antigravity Adobe After Effects Startup Bridge (ES3 / ExtendScript)
// Installed into: %APPDATA%/Adobe/After Effects/<ver>/Scripts/Startup/ag_ae_mcp_bridge.jsx
// Purpose:
//   Execute MCP/CLI ExtendScript requests & clean app.quit() directly inside the
//   running AfterFX GUI process via app.scheduleTask() WITHOUT spawning secondary
//   "AfterFX.exe -r" relay processes (which leave SessionDuration=0 AppStates entries
//   and trigger false "Startup & Repair / Crash Recovery" prompts on next launch).
// ============================================================================

(function () {
    // Never activate inside headless aerender / commandLineRenderer
    try {
        if (typeof gAECommandLineRenderer !== "undefined" && gAECommandLineRenderer) {
            return;
        }
    } catch (_) {}

    if ($.global.__AG_AE_BRIDGE_INSTALLED) {
        return;
    }
    $.global.__AG_AE_BRIDGE_INSTALLED = true;

    var tmpBase = Folder.temp.fsName.replace(/\\/g, "/");
    var BRIDGE_ROOT = tmpBase + "/antigravity-ae-mcp-bridge";
    var REQ_DIR = BRIDGE_ROOT + "/requests";
    var RES_DIR = BRIDGE_ROOT + "/responses";
    var HB_PATH = BRIDGE_ROOT + "/heartbeat.json";
    var HB_TMP  = BRIDGE_ROOT + "/heartbeat.json.tmp";

    function ensureDir(p) {
        var f = new Folder(p);
        if (!f.exists) { try { f.create(); } catch (_) {} }
    }

    function escapeJsonStr(s) {
        return '"' + String(s)
            .replace(/\\/g, "\\\\")
            .replace(/"/g, '\\"')
            .replace(/\r/g, "\\r")
            .replace(/\n/g, "\\n")
            .replace(/\t/g, "\\t") + '"';
    }

    function writeAtomic(targetPath, tmpPath, content) {
        try {
            var tf = new File(tmpPath);
            tf.encoding = "UTF-8";
            tf.lineFeed = "Unix";
            if (tf.open("w")) {
                tf.write(content);
                tf.close();
                var dst = new File(targetPath);
                if (dst.exists) { try { dst.remove(); } catch (_) {} }
                tf.rename(dst.name);
            }
        } catch (_) {}
    }

    var lastHbMs = 0;
    function touchHeartbeat(force) {
        var now = (new Date()).getTime();
        if (!force && (now - lastHbMs) < 1800) {
            return;
        }
        lastHbMs = now;
        ensureDir(BRIDGE_ROOT);
        ensureDir(REQ_DIR);
        ensureDir(RES_DIR);
        var ver = "";
        try { ver = String(app.version); } catch (_) {}
        var iso = "";
        try { iso = (new Date(now)).toUTCString(); } catch (_) {}
        var payload = '{"updatedAt":' + now +
            ',"isoTime":' + escapeJsonStr(iso) +
            ',"extensionId":"ag-ae-startup-bridge"' +
            ',"aeVersion":' + escapeJsonStr(ver) + '}';
        writeAtomic(HB_PATH, HB_TMP, payload);
    }

    var busy = false;
    $.global.__agAeBridgePoll = function () {
        if (busy) { return; }
        busy = true;
        try {
            touchHeartbeat(false);
            var reqFolder = new Folder(REQ_DIR);
            if (!reqFolder.exists) { busy = false; return; }
            var files = reqFolder.getFiles("*.json");
            if (!files || files.length === 0) { busy = false; return; }

            // Process oldest request first
            files.sort(function (a, b) {
                return (a.name < b.name) ? -1 : ((a.name > b.name) ? 1 : 0);
            });

            var rf = files[0];
            var rawReq = "";
            rf.encoding = "UTF-8";
            if (rf.open("r")) {
                rawReq = rf.read();
                rf.close();
            }
            try { rf.remove(); } catch (_) {}

            if (!rawReq) { busy = false; return; }

            var reqObj = null;
            try {
                reqObj = eval("(" + rawReq + ")");
            } catch (parseErr) {
                busy = false;
                return;
            }
            if (!reqObj || !reqObj.id || typeof reqObj.script !== "string") {
                busy = false;
                return;
            }

            var reqId = String(reqObj.id);
            var rawResult = "";
            var shouldQuitAfter = (reqObj.action === "quit");
            try {
                var evalRes = eval(reqObj.script);
                rawResult = (typeof evalRes === "undefined" || evalRes === null) ? "" : String(evalRes);
            } catch (execErr) {
                rawResult = '{"ok":false,"error":' + escapeJsonStr(execErr && execErr.message ? execErr.message : String(execErr)) + '}';
            }

            var resPath = RES_DIR + "/" + reqId + ".json";
            var resTmp  = resPath + ".tmp";
            var resJson = '{"id":' + escapeJsonStr(reqId) + ',"rawResult":' + escapeJsonStr(rawResult) + '}';
            writeAtomic(resPath, resTmp, resJson);

            if (shouldQuitAfter) {
                // Remove heartbeat so MCP immediately knows AE is shutting down cleanly
                try {
                    var hbFile = new File(HB_PATH);
                    if (hbFile.exists) { hbFile.remove(); }
                } catch (_) {}
                try {
                    app.scheduleTask("app.quit();", 120, false);
                } catch (_) {
                    app.quit();
                }
            }
        } catch (_) {
        } finally {
            busy = false;
        }
    };

    ensureDir(BRIDGE_ROOT);
    ensureDir(REQ_DIR);
    ensureDir(RES_DIR);
    touchHeartbeat(true);
    try {
        app.scheduleTask("__agAeBridgePoll()", 200, true);
    } catch (_) {}
})();

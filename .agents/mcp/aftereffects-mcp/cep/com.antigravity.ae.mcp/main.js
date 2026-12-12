(function () {
  var fs = require("fs");
  var path = require("path");
  var os = require("os");

  var bridgeRoot = path.join(os.tmpdir(), "antigravity-ae-mcp-bridge");
  var reqDir = path.join(bridgeRoot, "requests");
  var resDir = path.join(bridgeRoot, "responses");
  var heartbeatPath = path.join(bridgeRoot, "heartbeat.json");

  var extId = "com.antigravity.ae.mcp.auto";
  try {
    if (window.__adobe_cep__ && typeof window.__adobe_cep__.getExtensionId === "function") {
      extId = window.__adobe_cep__.getExtensionId() || extId;
    }
  } catch (_) {}

  function ensureDirs() {
    [bridgeRoot, reqDir, resDir].forEach(function (d) {
      if (!fs.existsSync(d)) {
        fs.mkdirSync(d, { recursive: true });
      }
    });
  }

  function appendLog(msg) {
    var el = document.getElementById("log");
    if (!el) return;
    var ts = new Date().toTimeString().slice(0, 8);
    var lines = (el.textContent + "\n[" + ts + "] " + msg).split("\n");
    if (lines.length > 40) lines = lines.slice(lines.length - 40);
    el.textContent = lines.join("\n");
    el.scrollTop = el.scrollHeight;
  }

  var shuttingDown = false;
  function writeHeartbeat() {
    if (shuttingDown) return;
    try {
      ensureDirs();
      var tmp = heartbeatPath + "." + process.pid + ".tmp";
      var data = JSON.stringify({
        ok: true,
        extensionId: extId,
        pid: process.pid,
        updatedAt: Date.now(),
        isoTime: new Date().toISOString()
      });
      fs.writeFileSync(tmp, data, "utf8");
      try {
        fs.renameSync(tmp, heartbeatPath);
      } catch (_) {
        fs.writeFileSync(heartbeatPath, data, "utf8");
        try { fs.unlinkSync(tmp); } catch (_2) {}
      }
    } catch (_) {}
  }

  function evalAeScript(jsxCode, cb) {
    if (window.__adobe_cep__ && typeof window.__adobe_cep__.evalScript === "function") {
      window.__adobe_cep__.evalScript(jsxCode, cb);
    } else {
      cb(JSON.stringify({ ok: false, error: "__adobe_cep__.evalScript is unavailable." }));
    }
  }

  var processing = false;
  function pollRequests() {
    if (processing || shuttingDown) return;
    processing = true;
    try {
      ensureDirs();
      var files = fs.readdirSync(reqDir).filter(function (f) {
        return f.endsWith(".json");
      }).sort();
      if (files.length === 0) {
        processing = false;
        return;
      }

      var fileName = files[0];
      var reqPath = path.join(reqDir, fileName);
      // Atomic claim via rename so auto & panel instances never double-execute
      var claimPath = reqPath + ".claimed_" + process.pid;
      try {
        fs.renameSync(reqPath, claimPath);
      } catch (_) {
        processing = false;
        return;
      }

      var raw = fs.readFileSync(claimPath, "utf8");
      var req = JSON.parse(raw);
      try { fs.unlinkSync(claimPath); } catch (_) {}

      var isQuit = (req.action === "quit");
      appendLog("Exec: " + req.id + (isQuit ? " [QUIT]" : ""));

      evalAeScript(req.script, function (evalResult) {
        try {
          var outPath = path.join(resDir, req.id + ".json");
          var tmpOut = outPath + ".tmp";
          var payload = JSON.stringify({
            id: req.id,
            rawResult: evalResult,
            extensionId: extId,
            finishedAt: Date.now()
          });
          fs.writeFileSync(tmpOut, payload, "utf8");
          fs.renameSync(tmpOut, outPath);
          appendLog("Done: " + req.id);
        } catch (err) {
          appendLog("Write error: " + err.message);
        } finally {
          if (isQuit) {
            shuttingDown = true;
            try { if (fs.existsSync(heartbeatPath)) fs.unlinkSync(heartbeatPath); } catch (_) {}
            setTimeout(function () {
              evalAeScript('try{app.scheduleTask("app.quit();", 80, false);}catch(_){app.quit();}', function () {});
            }, 60);
          }
          processing = false;
        }
      });
    } catch (err) {
      appendLog("Poll error: " + err.message);
      processing = false;
    }
  }

  // Keep invisible extension persistent while AE runs
  try {
    if (window.__adobe_cep__ && typeof window.__adobe_cep__.dispatchEvent === "function") {
      // Standard CSInterface Persistent event
      var ev = { type: "com.adobe.Persistent", scope: "APPLICATION", appId: "", extensionId: extId, data: "" };
      window.__adobe_cep__.dispatchEvent(ev);
    }
  } catch (_) {}

  ensureDirs();
  var qEl = document.getElementById("queueDir");
  if (qEl) qEl.textContent = "Queue: " + bridgeRoot + " (" + extId + ")";
  writeHeartbeat();
  appendLog("Listening for AE MCP requests (" + extId + ")...");

  setInterval(writeHeartbeat, 1500);
  setInterval(pollRequests, 80);
})();

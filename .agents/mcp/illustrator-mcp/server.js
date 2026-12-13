#!/usr/bin/env node
/**
 * Adobe Illustrator Local MCP Server (stdio JSON-RPC 2.0)
 * Zero external npm dependencies (Node.js built-in modules only).
 * Supports both Content-Length header framing and newline-delimited JSON-RPC.
 * Supports Windows (COM Illustrator.Application via PowerShell) and macOS (osascript).
 */

const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawnSync } = require("child_process");

const PS_EXE = process.env.SystemRoot
  ? path.join(process.env.SystemRoot, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
  : "powershell.exe";

const TASKLIST_EXE = process.env.SystemRoot
  ? path.join(process.env.SystemRoot, "System32", "tasklist.exe")
  : "tasklist.exe";

// Helper: Escape any string into pure ASCII JS literal with \uXXXX escapes for non-ASCII
function toAsciiJsString(str) {
  const s = String(str == null ? "" : str);
  let out = '"';
  for (let i = 0; i < s.length; i++) {
    const code = s.charCodeAt(i);
    if (code === 0x22) out += '\\"';
    else if (code === 0x5c) out += "\\\\";
    else if (code === 0x0a) out += "\\n";
    else if (code === 0x0d) out += "\\r";
    else if (code === 0x09) out += "\\t";
    else if (code < 0x20 || code > 0x7e) {
      out += "\\u" + code.toString(16).padStart(4, "0");
    } else {
      out += s.charAt(i);
    }
  }
  out += '"';
  return out;
}

const JSX_JSON_POLYFILL = `
if (typeof JSON === "undefined") {
  JSON = {};
}
if (typeof JSON.stringify !== "function") {
  JSON.stringify = function(obj) {
    var t = typeof obj;
    if (obj === null || t === "undefined") return "null";
    if (t === "number") return isFinite(obj) ? String(obj) : "null";
    if (t === "boolean") return String(obj);
    if (t === "string") {
      return '"' + obj.replace(/\\\\/g, "\\\\\\\\")
                      .replace(/"/g, '\\\\"')
                      .replace(/\\r/g, "\\\\r")
                      .replace(/\\n/g, "\\\\n")
                      .replace(/\\t/g, "\\\\t") + '"';
    }
    if (obj instanceof Array) {
      var arr = [];
      for (var i = 0; i < obj.length; i++) {
        arr.push(JSON.stringify(obj[i]));
      }
      return "[" + arr.join(",") + "]";
    }
    if (t === "object") {
      var pairs = [];
      for (var k in obj) {
        if (obj.hasOwnProperty(k) && typeof obj[k] !== "function" && typeof obj[k] !== "undefined") {
          pairs.push(JSON.stringify(String(k)) + ":" + JSON.stringify(obj[k]));
        }
      }
      return "{" + pairs.join(",") + "}";
    }
    return '""';
  };
}
`;

/**
 * Fast Node.js native detection of Adobe Illustrator executables on Windows
 */
function findWindowsIllustratorExecutables() {
  const results = [];
  const adobeDirs = ["C:\\Program Files\\Adobe", "C:\\Program Files (x86)\\Adobe"];
  for (const baseDir of adobeDirs) {
    try {
      if (!fs.existsSync(baseDir)) continue;
      const entries = fs.readdirSync(baseDir);
      for (const entry of entries) {
        if (entry.toLowerCase().startsWith("adobe illustrator")) {
          const exePath = path.join(
            baseDir,
            entry,
            "Support Files",
            "Contents",
            "Windows",
            "Illustrator.exe"
          );
          if (fs.existsSync(exePath)) {
            const yearMatch = entry.match(/20\d{2}/);
            results.push({
              name: entry,
              path: exePath,
              releaseYear: yearMatch ? yearMatch[0] : null
            });
          }
        }
      }
    } catch (_) {}
  }
  return results;
}

/**
 * Fast process check via tasklist.exe (no PowerShell cold-start overhead)
 */
function getWindowsIllustratorProcess() {
  try {
    const proc = spawnSync(
      TASKLIST_EXE,
      ["/FI", "IMAGENAME eq Illustrator.exe", "/FO", "CSV", "/NH"],
      {
        encoding: "utf8",
        timeout: 5000,
        stdio: ["ignore", "pipe", "pipe"],
        windowsHide: true
      }
    );
    const out = (proc.stdout || "").trim();
    const lines = out.split(/\r?\n/).filter((l) => l.toLowerCase().includes("illustrator.exe"));
    if (lines.length > 0) {
      const cols = lines[0].split('","').map((s) => s.replace(/^"|"$/g, ""));
      const pid = parseInt(cols[1], 10);
      return { isRunning: true, processId: isNaN(pid) ? null : pid };
    }
  } catch (_) {}
  return { isRunning: false, processId: null };
}

/**
 * Execute ExtendScript (JSX) in Adobe Illustrator and return parsed result.
 */
function runExtendScript(jsxCode, options = {}) {
  const wrapTryCatch = options.wrap_try_catch !== false;
  const timeoutMs = options.timeout_ms || 120000;

  const tmpId = `agy_ai_${ process.pid }_${ Date.now() }_${ Math.random().toString(36).slice(2, 8) }`;
  const tmpDir = os.tmpdir();
  const jsxPath = path.join(tmpDir, `${ tmpId }.jsx`);
  const outPath = path.join(tmpDir, `${ tmpId }_out.txt`);
  const ps1Path = path.join(tmpDir, `${ tmpId }.ps1`);

  const escapedOutPath = toAsciiJsString(outPath.replace(/\\/g, "/"));

  const finalJsx = wrapTryCatch
    ? `${ JSX_JSON_POLYFILL }
(function() {
  var __resPayload = "";
  try {
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var __userFn = function() {
${ jsxCode }
    };
    var __val = __userFn();
    var __valStr = (typeof __val === "undefined") ? "null" : (typeof __val === "string" ? __val : JSON.stringify(__val));
    __resPayload = JSON.stringify({ ok: true, result: __valStr });
  } catch (e) {
    __resPayload = JSON.stringify({
      ok: false,
      error: String(e.message || e),
      name: String(e.name || "ExtendScriptError"),
      line: (typeof e.line !== "undefined") ? e.line : null,
      fileName: (typeof e.fileName !== "undefined") ? String(e.fileName) : null
    });
  }
  try {
    var __f = new File(${ escapedOutPath });
    __f.encoding = "UTF-8";
    if (__f.open("w")) {
      __f.write(__resPayload);
      __f.close();
    }
  } catch (fe) {}
  return __resPayload;
})();
`
    : jsxCode;

  // Write JSX with UTF-8 BOM (\uFEFF) so ExtendScript engine always parses UTF-8 accurately
  fs.writeFileSync(jsxPath, "\uFEFF" + finalJsx, "utf8");

  try {
    if (process.platform === "win32") {
      const psScript = `
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
try {
  if (Get-Process -Name "Illustrator" -ErrorAction SilentlyContinue) {
    try {
      $null = [System.Runtime.InteropServices.Marshal]::GetActiveObject("Illustrator.Application")
    } catch {
      Stop-Process -Name "Illustrator" -Force -ErrorAction SilentlyContinue
      Start-Sleep -Seconds 2
    }
  }
  $app = New-Object -ComObject Illustrator.Application
  $res = $app.DoJavaScriptFile(${ toAsciiJsString(jsxPath) })
  if ($null -ne $res) {
    Write-Output $res
  }
} catch {
  $errObj = @{
    ok = $false
    error = $_.Exception.Message
    source = "WindowsCOM"
  } | ConvertTo-Json -Compress
  Write-Output $errObj
  exit 1
}
`;
      fs.writeFileSync(ps1Path, "\uFEFF" + psScript, "utf8");
      const proc = spawnSync(
        PS_EXE,
        ["-NonInteractive", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1Path],
        {
          encoding: "utf8",
          timeout: timeoutMs,
          stdio: ["ignore", "pipe", "pipe"],
          windowsHide: true
        }
      );

      let rawText = "";
      if (fs.existsSync(outPath)) {
        rawText = fs.readFileSync(outPath, "utf8").replace(/^\uFEFF/, "").trim();
      }
      if (!rawText && proc.stdout) {
        rawText = proc.stdout.replace(/^\uFEFF/, "").trim();
      }

      if (!rawText) {
        return {
          ok: false,
          error: proc.stderr ? proc.stderr.trim() : "Empty response from Illustrator COM",
          exitCode: proc.status
        };
      }

      if (wrapTryCatch) {
        try {
          const parsed = JSON.parse(rawText);
          if (parsed && typeof parsed.result === "string") {
            try {
              parsed.data = JSON.parse(parsed.result);
            } catch (_) {
              parsed.data = parsed.result;
            }
          }
          return parsed;
        } catch (_) {
          return { ok: true, result: rawText, data: rawText };
        }
      }
      return { ok: true, result: rawText, data: rawText };
    } else if (process.platform === "darwin") {
      const appleScript = `tell application "Adobe Illustrator" to do javascript file POSIX file ${ toAsciiJsString(jsxPath) }`;
      const proc = spawnSync("osascript", ["-e", appleScript], {
        encoding: "utf8",
        timeout: timeoutMs,
        stdio: ["ignore", "pipe", "pipe"]
      });

      let rawText = "";
      if (fs.existsSync(outPath)) {
        rawText = fs.readFileSync(outPath, "utf8").replace(/^\uFEFF/, "").trim();
      }
      if (!rawText && proc.stdout) {
        rawText = proc.stdout.trim();
      }
      if (!rawText && proc.status !== 0) {
        return {
          ok: false,
          error: proc.stderr ? proc.stderr.trim() : "osascript execution failed",
          exitCode: proc.status
        };
      }
      if (wrapTryCatch) {
        try {
          const parsed = JSON.parse(rawText);
          if (parsed && typeof parsed.result === "string") {
            try {
              parsed.data = JSON.parse(parsed.result);
            } catch (_) {
              parsed.data = parsed.result;
            }
          }
          return parsed;
        } catch (_) {
          return { ok: true, result: rawText, data: rawText };
        }
      }
      return { ok: true, result: rawText, data: rawText };
    } else {
      return { ok: false, error: `Unsupported platform: ${ process.platform }` };
    }
  } finally {
    for (const f of [jsxPath, outPath, ps1Path]) {
      try {
        if (fs.existsSync(f)) fs.unlinkSync(f);
      } catch (_) {}
    }
  }
}

/**
 * Tool 1: get_illustrator_status
 * Uses Node.js fs and tasklist.exe first so it never hangs in headless stdio MCP mode.
 */
function getIllustratorStatus() {
  if (process.platform === "win32") {
    const executables = findWindowsIllustratorExecutables();
    const procInfo = getWindowsIllustratorProcess();

    const statusObj = {
      ok: true,
      platform: "win32",
      executables,
      comProgId: "Illustrator.Application",
      comRegistered: executables.length > 0,
      isRunning: procInfo.isRunning,
      processId: procInfo.processId,
      appVersion: null,
      openDocuments: []
    };

    // Only query COM for open documents if Illustrator is running AND has an active COM object in ROT
    if (procInfo.isRunning) {
      const checkPs = `
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
try {
  $app = [System.Runtime.InteropServices.Marshal]::GetActiveObject("Illustrator.Application")
  $docs = @()
  $count = $app.Documents.Count
  for ($i = 1; $i -le $count; $i++) {
    $d = $app.Documents.Item($i)
    $docs += @{
      name = [string]$d.Name
      colorSpace = if ([int]$d.DocumentColorSpace -eq 2) { "CMYK" } else { "RGB" }
      artboards = [int]$d.Artboards.Count
      widthPt = [double]$d.Width
      heightPt = [double]$d.Height
    }
  }
  @{ active = $true; version = [string]$app.Version; documents = $docs } | ConvertTo-Json -Depth 5 -Compress
} catch {
  @{ active = $false } | ConvertTo-Json -Compress
}
`;
      try {
        const comProc = spawnSync(
          PS_EXE,
          ["-NonInteractive", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", checkPs],
          {
            encoding: "utf8",
            timeout: 5000,
            stdio: ["ignore", "pipe", "pipe"],
            windowsHide: true
          }
        );
        const raw = (comProc.stdout || "").replace(/^\uFEFF/, "").trim();
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed.active) {
            statusObj.appVersion = parsed.version || null;
            statusObj.openDocuments = Array.isArray(parsed.documents)
              ? parsed.documents
              : parsed.documents
              ? [parsed.documents]
              : [];
          } else {
            statusObj.comNote = "Illustrator process detected in background (-Embedding standby); will re-attach on next execute/summary call.";
          }
        }
      } catch (_) {}
    }

    return statusObj;
  } else {
    // macOS
    const apps = [];
    try {
      const entries = fs.readdirSync("/Applications");
      for (const name of entries) {
        if (name.startsWith("Adobe Illustrator")) {
          apps.push(path.join("/Applications", name));
        }
      }
    } catch (_) {}
    const ps = spawnSync("pgrep", ["-x", "Adobe Illustrator"], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"]
    });
    const isRunning = ps.status === 0;
    const statusObj = {
      ok: true,
      platform: process.platform,
      executables: apps,
      isRunning,
      openDocuments: []
    };
    if (isRunning) {
      const docRes = runExtendScript(`
        var docs = [];
        for (var i = 0; i < app.documents.length; i++) {
          var d = app.documents[i];
          var cs = String(d.documentColorSpace);
          docs.push({
            name: d.name,
            colorSpace: cs.indexOf("CMYK") >= 0 ? "CMYK" : "RGB",
            artboards: d.artboards.length
          });
        }
        return JSON.stringify({ appVersion: app.version, documents: docs });
      `);
      if (docRes && docRes.ok && docRes.data) {
        statusObj.appVersion = docRes.data.appVersion;
        statusObj.openDocuments = docRes.data.documents || [];
      }
    }
    return statusObj;
  }
}

/**
 * Tool 2: execute_illustrator_jsx
 */
function executeIllustratorJsx(args = {}) {
  let code = args.script || "";
  if (args.script_path) {
    const resolved = path.resolve(args.script_path);
    if (!fs.existsSync(resolved)) {
      return { ok: false, error: `Script file not found: ${ resolved }` };
    }
    code = fs.readFileSync(resolved, "utf8").replace(/^\uFEFF/, "");
  }
  if (!code || !code.trim()) {
    return { ok: false, error: "Either 'script' or 'script_path' must be provided." };
  }
  const wrapTryCatch = args.wrap_try_catch !== false;
  return runExtendScript(code, { wrap_try_catch: wrapTryCatch });
}

/**
 * Tool 3: get_document_summary
 */
function getDocumentSummary(args = {}) {
  const filePath = args.file_path ? path.resolve(args.file_path).replace(/\\/g, "/") : "";
  const jsx = `
    var targetPath = ${ toAsciiJsString(filePath) };
    if (targetPath && targetPath.length > 0) {
      var f = new File(targetPath);
      if (!f.exists) {
        throw new Error("Target file does not exist: " + targetPath);
      }
      app.open(f);
    }
    if (app.documents.length === 0) {
      throw new Error("No active document is open in Adobe Illustrator.");
    }
    var doc = app.activeDocument;
    var fullPathStr = "";
    try { fullPathStr = doc.fullName.fsName; } catch (e) { fullPathStr = doc.name; }

    var artboards = [];
    for (var i = 0; i < doc.artboards.length; i++) {
      var ab = doc.artboards[i];
      var r = ab.artboardRect; // [left, top, right, bottom]
      artboards.push({
        index: i,
        name: ab.name,
        rect: [Number(r[0]), Number(r[1]), Number(r[2]), Number(r[3])],
        widthPt: Number(r[2] - r[0]),
        heightPt: Number(r[1] - r[3])
      });
    }

    var layers = [];
    for (var j = 0; j < doc.layers.length; j++) {
      var ly = doc.layers[j];
      layers.push({
        index: j,
        name: ly.name,
        visible: Boolean(ly.visible),
        locked: Boolean(ly.locked),
        pageItemsCount: Number(ly.pageItems.length),
        pathItemsCount: Number(ly.pathItems.length),
        textFramesCount: Number(ly.textFrames.length)
      });
    }

    var textFrames = [];
    var maxTexts = Math.min(doc.textFrames.length, 100);
    for (var k = 0; k < maxTexts; k++) {
      var tf = doc.textFrames[k];
      var fontName = "";
      var fontSize = null;
      try {
        if (tf.textRange && tf.textRange.characterAttributes) {
          fontSize = Number(tf.textRange.characterAttributes.size);
          if (tf.textRange.characterAttributes.textFont) {
            fontName = tf.textRange.characterAttributes.textFont.name;
          }
        }
      } catch (te) {}
      textFrames.push({
        index: k,
        contents: String(tf.contents || ""),
        position: [Number(tf.left), Number(tf.top)],
        fontName: fontName,
        fontSize: fontSize
      });
    }

    var swatches = [];
    var maxSwatches = Math.min(doc.swatches.length, 100);
    for (var s = 0; s < maxSwatches; s++) {
      var sw = doc.swatches[s];
      var cInfo = { name: sw.name, type: String(sw.color ? sw.color.typename : "Unknown") };
      try {
        if (sw.color && sw.color.typename === "CMYKColor") {
          cInfo.cmyk = [
            Math.round(sw.color.cyan * 100) / 100,
            Math.round(sw.color.magenta * 100) / 100,
            Math.round(sw.color.yellow * 100) / 100,
            Math.round(sw.color.black * 100) / 100
          ];
        } else if (sw.color && sw.color.typename === "RGBColor") {
          cInfo.rgb = [
            Math.round(sw.color.red),
            Math.round(sw.color.green),
            Math.round(sw.color.blue)
          ];
        }
      } catch (ce) {}
      swatches.push(cInfo);
    }

    var csStr = String(doc.documentColorSpace);
    return JSON.stringify({
      name: doc.name,
      fullPath: fullPathStr,
      colorSpace: csStr.indexOf("CMYK") >= 0 ? "CMYK" : "RGB",
      rulerUnits: String(doc.rulerUnits),
      widthPt: Number(doc.width),
      heightPt: Number(doc.height),
      artboards: artboards,
      layers: layers,
      counts: {
        pageItems: Number(doc.pageItems.length),
        pathItems: Number(doc.pathItems.length),
        compoundPathItems: Number(doc.compoundPathItems.length),
        textFrames: Number(doc.textFrames.length),
        placedItems: Number(doc.placedItems.length),
        groupItems: Number(doc.groupItems.length)
      },
      textFrames: textFrames,
      swatches: swatches
    });
  `;
  return runExtendScript(jsx, { wrap_try_catch: true });
}

/**
 * Helper to inspect PNG width & height from PNG file header (bytes 16..23)
 */
function readPngDimensions(filePath) {
  try {
    const fd = fs.openSync(filePath, "r");
    const buf = Buffer.alloc(24);
    fs.readSync(fd, buf, 0, 24, 0);
    fs.closeSync(fd);
    if (buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) {
      const width = buf.readUInt32BE(16);
      const height = buf.readUInt32BE(20);
      return { width, height };
    }
  } catch (_) {}
  return null;
}

/**
 * Tool 4: export_artboard_png
 */
function exportArtboardPng(args = {}) {
  if (!args.output_path) {
    return { ok: false, error: "'output_path' is required." };
  }
  const outResolved = path.resolve(args.output_path);
  const outDir = path.dirname(outResolved);
  if (!fs.existsSync(outDir)) {
    fs.mkdirSync(outDir, { recursive: true });
  }
  const artboardIndex = args.artboard_index != null ? Number(args.artboard_index) : 0;
  const scale = args.scale != null ? Number(args.scale) : 200;
  const transparency = args.transparency !== false;

  const tmpPng = path.join(
    os.tmpdir(),
    `agy_ai_export_${ process.pid }_${ Date.now() }.png`
  );

  const jsx = `
    if (app.documents.length === 0) {
      throw new Error("No active document is open in Adobe Illustrator.");
    }
    var doc = app.activeDocument;
    var abIdx = ${ artboardIndex };
    if (abIdx < 0 || abIdx >= doc.artboards.length) {
      throw new Error("Invalid artboard_index: " + abIdx + " (count: " + doc.artboards.length + ")");
    }
    doc.artboards.setActiveArtboardIndex(abIdx);
    var ab = doc.artboards[abIdx];
    var r = ab.artboardRect;

    var opts = new ExportOptionsPNG24();
    opts.antiAliasing = true;
    opts.artBoardClipping = true;
    opts.transparency = ${ transparency ? "true" : "false" };
    opts.horizontalScale = ${ scale };
    opts.verticalScale = ${ scale };

    var outFile = new File(${ toAsciiJsString(tmpPng.replace(/\\/g, "/")) });
    doc.exportFile(outFile, ExportType.PNG24, opts);

    return JSON.stringify({
      artboardIndex: abIdx,
      artboardName: ab.name,
      artboardWidthPt: Number(r[2] - r[0]),
      artboardHeightPt: Number(r[1] - r[3]),
      scale: ${ scale },
      transparency: ${ transparency ? "true" : "false" }
    });
  `;

  const res = runExtendScript(jsx, { wrap_try_catch: true });
  if (!res.ok) return res;

  try {
    if (!fs.existsSync(tmpPng)) {
      return { ok: false, error: "Illustrator exportFile completed but temporary PNG was not created." };
    }
    fs.copyFileSync(tmpPng, outResolved);
    fs.unlinkSync(tmpPng);
    const dims = readPngDimensions(outResolved);
    const stat = fs.statSync(outResolved);
    return {
      ok: true,
      output_path: outResolved,
      file_size_bytes: stat.size,
      dimensions_px: dims,
      export_info: res.data
    };
  } catch (e) {
    return { ok: false, error: String(e.message || e) };
  }
}

/**
 * Tool 5: save_illustrator_document
 */
function saveIllustratorDocument(args = {}) {
  if (!args.output_path) {
    return { ok: false, error: "'output_path' is required." };
  }
  const outResolved = path.resolve(args.output_path);
  const outDir = path.dirname(outResolved);
  if (!fs.existsSync(outDir)) {
    fs.mkdirSync(outDir, { recursive: true });
  }
  const ext = path.extname(outResolved).toLowerCase();
  if (![".ai", ".pdf", ".svg", ".eps"].includes(ext)) {
    return {
      ok: false,
      error: `Unsupported extension '${ ext }'. Supported: .ai, .pdf, .svg, .eps`
    };
  }
  const outlineText = Boolean(args.outline_text);
  const cmykConvert = Boolean(args.cmyk_convert);

  const tmpSave = path.join(
    os.tmpdir(),
    `agy_ai_save_${ process.pid }_${ Date.now() }${ ext }`
  );

  const jsx = `
    if (app.documents.length === 0) {
      throw new Error("No active document is open in Adobe Illustrator.");
    }
    var doc = app.activeDocument;
    if (${ cmykConvert ? "true" : "false" }) {
      try {
        app.executeMenuCommand("doc-color-cmyk");
      } catch (ce) {}
    }

    var outlinedCount = 0;
    if (${ outlineText ? "true" : "false" }) {
      for (var i = doc.textFrames.length - 1; i >= 0; i--) {
        try {
          doc.textFrames[i].createOutline();
          outlinedCount++;
        } catch (oe) {}
      }
    }

    var destFile = new File(${ toAsciiJsString(tmpSave.replace(/\\/g, "/")) });
    var ext = ${ toAsciiJsString(ext) };

    if (ext === ".ai") {
      var aiOpts = new IllustratorSaveOptions();
      aiOpts.pdfCompatible = true;
      aiOpts.embedICCProfile = true;
      aiOpts.compressed = true;
      doc.saveAs(destFile, aiOpts);
    } else if (ext === ".pdf") {
      var pdfOpts = new PDFSaveOptions();
      pdfOpts.pDFXStandard = PDFXStandard.PDFXNONE;
      pdfOpts.compatibility = PDFCompatibility.ACROBAT7;
      pdfOpts.preserveEditability = true;
      doc.saveAs(destFile, pdfOpts);
    } else if (ext === ".eps") {
      var epsOpts = new EPSSaveOptions();
      epsOpts.cmykPostScript = true;
      epsOpts.embedAllFonts = true;
      doc.saveAs(destFile, epsOpts);
    } else if (ext === ".svg") {
      var svgOpts = new ExportOptionsSVG();
      svgOpts.embedRasterImages = true;
      svgOpts.fontSubsetting = SVGFontSubsetting.None;
      svgOpts.documentEncoding = SVGDocumentEncoding.UTF8;
      doc.exportFile(destFile, ExportType.SVG, svgOpts);
    }

    return JSON.stringify({
      format: ext,
      outlinedTextFrames: outlinedCount,
      colorSpace: String(doc.documentColorSpace).indexOf("CMYK") >= 0 ? "CMYK" : "RGB",
      remainingTextFrames: Number(doc.textFrames.length)
    });
  `;

  if (args.preflight === true) {
    if (cmykConvert) {
      const convRes = runExtendScript(
        'if (app.documents.length === 0) { throw new Error("No active document is open in Adobe Illustrator."); } try { app.executeMenuCommand("doc-color-cmyk"); } catch (ce) {} return "ok";',
        { wrap_try_catch: true }
      );
      if (!convRes.ok) return convRes;
    }
    const pf = preflightIllustratorDocument({
      max_tac: args.max_tac,
      min_angle_deg: args.min_angle_deg
    });
    if (!pf.ok) return pf;
    if (pf.data && pf.data.passed === false) {
      return {
        ok: false,
        error: `Illustrator preflight blocked save (${ pf.data.errorCount } issue(s) found)`,
        preflight: pf.data
      };
    }
  }

  const res = runExtendScript(jsx, { wrap_try_catch: true });
  if (!res.ok) return res;

  try {
    if (!fs.existsSync(tmpSave)) {
      return { ok: false, error: `Illustrator save completed but temporary file (${ ext }) was not found.` };
    }
    if (args.preflight === true && (ext === ".ai" || ext === ".pdf")) {
      const maxTacVal = typeof args.max_tac === "number" && isFinite(args.max_tac) ? args.max_tac : 300;
      const savedScan = inspectRasterTargetsTac(
        [{ item: path.basename(outResolved), file: tmpSave, pos: [0, 0] }],
        maxTacVal,
        true
      );
      const savedWarns = Array.isArray(savedScan.warnings) ? savedScan.warnings : [];
      if (!savedScan.ok || savedWarns.length > 0 || savedScan.rgbItems.length > 0 || savedScan.highTacItems.length > 0) {
        try { fs.unlinkSync(tmpSave); } catch (_) {}
        return {
          ok: false,
          error: `Illustrator raster preflight blocked save (ok=${ Boolean(savedScan.ok) }, parseErrors=${ savedWarns.length }, RGB=${ savedScan.rgbItems.length }, highTAC=${ savedScan.highTacItems.length })`,
          preflight: {
            passed: false,
            maxTacLimit: maxTacVal,
            warnings: savedWarns,
            rgbColorItems: savedScan.rgbItems,
            highTacItems: savedScan.highTacItems
          }
        };
      }
    }
    fs.copyFileSync(tmpSave, outResolved);
    fs.unlinkSync(tmpSave);
    const stat = fs.statSync(outResolved);
    return {
      ok: true,
      output_path: outResolved,
      file_size_bytes: stat.size,
      save_info: res.data
    };
  } catch (e) {
    try { if (fs.existsSync(tmpSave)) fs.unlinkSync(tmpSave); } catch (_) {}
    return { ok: false, error: String(e.message || e) };
  }
}

/**
 * Deterministic CMYK TAC & RGB raster inspector for linked images (.tif/.jpg/.png/.psd)
 * and PDF-compatible documents (.ai/.pdf) via Python (Pillow + numpy + pypdf).
 */
function inspectRasterTargetsTac(targets, maxTac = 300, requireCmyk = true) {
  const cleanTargets = Array.isArray(targets) ? targets.filter((t) => t && t.file && fs.existsSync(t.file)) : [];
  if (cleanTargets.length === 0) {
    return { ok: true, inspectedCount: 0, highTacItems: [], rgbItems: [], warnings: [] };
  }
  const pyCode = [
    "import io, json, os, sys",
    "req = json.loads(sys.stdin.read())",
    "targets = req.get('targets') or []",
    "max_tac = float(req.get('maxTac', 300))",
    "req_cmyk = bool(req.get('requireCmyk', True))",
    "high_tac, rgb_items, warns = [], [], []",
    "inspected = 0",
    "try:",
    "    import numpy as np",
    "    from PIL import Image",
    "except Exception as e:",
    "    print(json.dumps({'ok': False, 'warnings': ['Python Pillow/numpy unavailable: ' + str(e)], 'inspectedCount': 0, 'highTacItems': [], 'rgbItems': []}))",
    "    sys.exit(0)",
    "def deref(v):",
    "    for _ in range(8):",
    "        if type(v).__name__ == 'IndirectObject' and hasattr(v, 'get_object'):",
    "            v = v.get_object()",
    "        else:",
    "            break",
    "    return v",
    "def classify_pdf_cs(cs_val):",
    "    c = deref(cs_val)",
    "    if isinstance(c, list) and len(c) >= 1:",
    "        head = str(deref(c[0]))",
    "        if head in ('/DeviceRGB', '/CalRGB'): return ('RGB', None)",
    "        if head == '/DeviceCMYK': return ('CMYK', None)",
    "        if head == '/ICCBased' and len(c) >= 2:",
    "            icc = deref(c[1])",
    "            n_ch = int(deref(icc.get('/N', 0)) or 0) if hasattr(icc, 'get') else 0",
    "            if n_ch == 3: return ('RGB', None)",
    "            if n_ch == 4: return ('CMYK', None)",
    "            return ('OTHER', None)",
    "        if head == '/Indexed' and len(c) >= 4:",
    "            b_kind, _ = classify_pdf_cs(c[1])",
    "            if b_kind in ('RGB', 'RGB_INDEXED'): return ('RGB_INDEXED', None)",
    "            if b_kind == 'CMYK':",
    "                hival = int(deref(c[2]))",
    "                lut_o = deref(c[3])",
    "                lut_b = lut_o.get_data() if hasattr(lut_o, 'get_data') else (bytes(lut_o) if isinstance(lut_o, (bytes, bytearray)) else str(lut_o).encode('latin1'))",
    "                return ('CMYK_INDEXED', (hival, lut_b))",
    "        return ('OTHER', None)",
    "    s = str(c or '')",
    "    if s in ('/DeviceRGB', '/CalRGB'): return ('RGB', None)",
    "    if s == '/DeviceCMYK': return ('CMYK', None)",
    "    return ('OTHER', None)",
    "def check_cmyk_arr(arr, label, role, pos):",
    "    if arr.size == 0: return",
    "    tac_u16 = arr.sum(axis=-1, dtype=np.uint16)",
    "    mx = float(tac_u16.max()) * (100.0 / 255.0)",
    "    thresh_u16 = int((max_tac + 0.05) * 255.0 / 100.0)",
    "    over = int((tac_u16 > thresh_u16).sum())",
    "    if over > 0 and len(high_tac) < 25:",
    "        high_tac.append({'item': label, 'role': role, 'tac': round(mx, 2), 'overPixels': over, 'overRatioPct': round(over * 100.0 / tac_u16.size, 3), 'pos': pos})",
    "def scan_pdf_xobjects(xobjs, base_label, pos, seen):",
    "    global inspected",
    "    xdict = deref(xobjs)",
    "    if not hasattr(xdict, 'items'): return",
    "    for name, ref in list(xdict.items()):",
    "        try:",
    "            obj = deref(ref)",
    "            oid = id(obj)",
    "            if oid in seen: continue",
    "            seen.add(oid)",
    "            sub = str(deref(obj.get('/Subtype', '')))",
    "            if sub == '/Form':",
    "                res = deref(obj.get('/Resources'))",
    "                if hasattr(res, 'get') and '/XObject' in res:",
    "                    scan_pdf_xobjects(deref(res['/XObject']), base_label, pos, seen)",
    "                continue",
    "            if sub != '/Image': continue",
    "            inspected += 1",
    "            cs_kind, cs_meta = classify_pdf_cs(obj.get('/ColorSpace'))",
    "            lbl = f'{base_label}{name}'",
    "            if req_cmyk and cs_kind in ('RGB', 'RGB_INDEXED'):",
    "                if len(rgb_items) < 25: rgb_items.append({'item': lbl, 'role': f'pdfEmbeddedRaster({cs_kind})', 'pos': pos})",
    "                continue",
    "            if cs_kind == 'CMYK_INDEXED' and cs_meta:",
    "                hival, lut_b = cs_meta",
    "                n_ent = min(hival + 1, len(lut_b) // 4)",
    "                if n_ent > 0:",
    "                    pal = np.frombuffer(lut_b[:n_ent * 4], dtype=np.uint8).reshape((n_ent, 4))",
    "                    idx_raw = obj.get_data()",
    "                    idx_arr = np.frombuffer(idx_raw, dtype=np.uint8)",
    "                    idx_arr = idx_arr[idx_arr < n_ent]",
    "                    check_cmyk_arr(pal[idx_arr] if idx_arr.size > 0 else pal, lbl, 'pdfEmbeddedRaster(CMYK_Indexed)', pos)",
    "                continue",
    "            if cs_kind == 'CMYK':",
    "                w = int(deref(obj.get('/Width', 0)))",
    "                h = int(deref(obj.get('/Height', 0)))",
    "                bpc = int(deref(obj.get('/BitsPerComponent', 8)))",
    "                dec = deref(obj.get('/Decode'))",
    "                inv = bool(dec and len(dec) >= 8 and float(deref(dec[0])) == 1.0 and float(deref(dec[1])) == 0.0)",
    "                raw = obj.get_data()",
    "                arr = None",
    "                if bpc == 8 and w > 0 and h > 0 and len(raw) == w * h * 4:",
    "                    arr = np.frombuffer(raw, dtype=np.uint8).reshape((h, w, 4))",
    "                    if inv: arr = 255 - arr",
    "                else:",
    "                    with Image.open(io.BytesIO(raw)) as pim:",
    "                        if pim.mode == 'CMYK':",
    "                            arr = np.asarray(pim, dtype=np.uint8)",
    "                            if pim.format == 'JPEG':",
    "                                if (not inv) and ('adobe' not in pim.info): arr = 255 - arr",
    "                            else:",
    "                                if inv: arr = 255 - arr",
    "                if arr is None:",
    "                    warns.append(f'{lbl}: unsupported CMYK stream encoding (len={len(raw)}, bpc={bpc})')",
    "                else:",
    "                    check_cmyk_arr(arr, lbl, 'pdfEmbeddedRaster(CMYK)', pos)",
    "        except Exception as xe:",
    "            warns.append(f'{base_label}{name}: {xe}')",
    "for t in targets:",
    "    fp = t.get('file', '')",
    "    lbl = t.get('item') or os.path.basename(fp)",
    "    pos = t.get('pos') or [0, 0]",
    "    ext = os.path.splitext(fp)[1].lower()",
    "    try:",
    "        if ext in ('.pdf', '.ai'):",
    "            import pypdf",
    "            reader = pypdf.PdfReader(fp)",
    "            seen = set()",
    "            for pi, pg in enumerate(reader.pages):",
    "                res_obj = deref(pg.get('/Resources'))",
    "                if hasattr(res_obj, 'get') and '/XObject' in res_obj:",
    "                    scan_pdf_xobjects(deref(res_obj['/XObject']), f'{lbl}[p{pi+1}]', pos, seen)",
    "        else:",
    "            inspected += 1",
    "            with Image.open(fp) as im:",
    "                if im.mode == 'CMYK':",
    "                    check_cmyk_arr(np.asarray(im, dtype=np.uint8), lbl, 'placedRaster(CMYK)', pos)",
    "                elif req_cmyk and im.mode in ('RGB', 'RGBA', 'P'):",
    "                    if len(rgb_items) < 25: rgb_items.append({'item': lbl, 'role': f'placedRaster({im.mode})', 'pos': pos})",
    "    except Exception as fe:",
    "        warns.append(f'{lbl}: {fe}')",
    "print(json.dumps({'ok': True, 'inspectedCount': inspected, 'highTacItems': high_tac, 'rgbItems': rgb_items, 'warnings': warns}))"
  ].join("\n");

  const pyBins = process.platform === "win32" ? ["python", "python3"] : ["python3", "python"];
  let lastErr = "Python runtime not available for raster TAC inspection";
  for (const bin of pyBins) {
    try {
      const proc = spawnSync(bin, ["-c", pyCode], {
        input: JSON.stringify({ targets: cleanTargets, maxTac, requireCmyk }),
        encoding: "utf8",
        timeout: 60000,
        maxBuffer: 10 * 1024 * 1024
      });
      if (proc.error) {
        if (proc.error.code === "ENOENT") continue;
        lastErr = `Python raster TAC inspection failed (${ proc.error.code || proc.error.message })`;
        break;
      }
      if (proc.status === 0 && proc.stdout && proc.stdout.trim()) {
        return JSON.parse(proc.stdout.trim());
      }
      if (proc.stderr && proc.stderr.trim()) {
        lastErr = `Python raster TAC error: ${ proc.stderr.trim().slice(0, 200) }`;
        break;
      }
    } catch (e) {
      lastErr = String(e.message || e);
      break;
    }
  }
  return {
    ok: false,
    inspectedCount: 0,
    highTacItems: [],
    rgbItems: [],
    warnings: [lastErr]
  };
}

/**
 * Tool 6: preflight_illustrator_document
 * Deterministic preflight check for CMYK colorSpace, TAC (Total Area Coverage <= max_tac%),
 * stray single-anchor points, and needle-like acute Pathfinder spikes (< min_angle_deg).
 */
function preflightIllustratorDocument(args = {}) {
  const filePath = args.file_path ? path.resolve(String(args.file_path)) : null;
  if (filePath && !fs.existsSync(filePath)) {
    return { ok: false, error: `File not found: ${ filePath }` };
  }
  const maxTac = typeof args.max_tac === "number" && isFinite(args.max_tac) ? args.max_tac : 300;
  const minAngleDeg = typeof args.min_angle_deg === "number" && isFinite(args.min_angle_deg) ? args.min_angle_deg : 6.0;
  const requireCmyk = args.require_cmyk !== false;
  const openSnippet = filePath
    ? `var __pfFile = new File(${ toAsciiJsString(filePath.replace(/\\/g, "/")) }); app.open(__pfFile);`
    : "";

  const jsx = `
    ${ openSnippet }
    if (app.documents.length === 0) {
      throw new Error("No open document in Illustrator for preflight.");
    }
    var doc = app.activeDocument;
    var maxTac = ${ Number(maxTac) };
    var minAngle = ${ Number(minAngleDeg) };
    var requireCmyk = ${ requireCmyk ? "true" : "false" };
    var cs = String(doc.documentColorSpace).indexOf("CMYK") >= 0 ? "CMYK" : "RGB";
    var errors = [];
    var warnings = [];
    var highTacItems = [];
    var rgbColorItems = [];
    var needleSpikes = [];
    var strayPoints = [];

    if (requireCmyk && cs !== "CMYK") {
      errors.push("Document colorSpace is " + cs + " (expected CMYK)");
    }

    function checkColorObj(col, role, itemLabel, pos) {
      if (!col || !col.typename) return;
      var tn = String(col.typename);
      if (tn === "NoColor") return;
      if (tn === "SpotColor" && col.spot && col.spot.color) {
        checkColorObj(col.spot.color, role + "(Spot)", itemLabel, pos);
        return;
      }
      if (tn === "GradientColor" && col.gradient && col.gradient.gradientStops) {
        var gStops = col.gradient.gradientStops;
        for (var gsIdx = 0; gsIdx < gStops.length; gsIdx++) {
          checkColorObj(gStops[gsIdx].color, role + "(GradStop#" + gsIdx + ")", itemLabel, pos);
        }
        return;
      }
      if (requireCmyk && tn === "RGBColor") {
        if (rgbColorItems.length < 25) {
          rgbColorItems.push({ item: itemLabel, role: role, pos: pos });
        }
      } else if (tn === "CMYKColor") {
        var tac = Math.round((col.cyan + col.magenta + col.yellow + col.black) * 10) / 10;
        if (tac > maxTac) {
          if (highTacItems.length < 25) {
            highTacItems.push({
              item: itemLabel,
              role: role,
              tac: tac,
              cmyk: [
                Math.round(col.cyan * 10) / 10,
                Math.round(col.magenta * 10) / 10,
                Math.round(col.yellow * 10) / 10,
                Math.round(col.black * 10) / 10
              ],
              pos: pos
            });
          }
        }
      }
    }

    var pItems = doc.pathItems;
    var inspectedPaths = 0;
    for (var i = 0; i < pItems.length; i++) {
      var pi = pItems[i];
      if (pi.hidden || pi.guides) continue;
      if (pi.layer && !pi.layer.visible) continue;
      inspectedPaths++;
      var layerName = pi.layer ? String(pi.layer.name) : "";
      var itemLabel = (layerName ? layerName + "/" : "") + (pi.name ? String(pi.name) : ("Path#" + i));
      var pos = [Math.round(pi.left * 100) / 100, Math.round(pi.top * 100) / 100];

      if (pi.filled) checkColorObj(pi.fillColor, "fill", itemLabel, pos);
      if (pi.stroked) checkColorObj(pi.strokeColor, "stroke", itemLabel, pos);

      var pts = pi.pathPoints;
      var n = pts ? pts.length : 0;
      if (n === 1 && !pi.clipping) {
        if (strayPoints.length < 25) {
          strayPoints.push({
            item: itemLabel,
            anchor: [Math.round(pts[0].anchor[0] * 100) / 100, Math.round(pts[0].anchor[1] * 100) / 100]
          });
        }
        continue;
      }
      if (n >= 3 && !pi.clipping) {
        var limit = pi.closed ? n : n - 1;
        var startIdx = pi.closed ? 0 : 1;
        for (var j = startIdx; j < limit; j++) {
          var prevPt = pts[(j - 1 + n) % n];
          var currPt = pts[j];
          var nextPt = pts[(j + 1) % n];
          var ax = currPt.anchor[0], ay = currPt.anchor[1];
          // Use incoming/outgoing control direction if handle length >= 0.15pt, else chord vector
          var inDx = currPt.leftDirection[0] - ax;
          var inDy = currPt.leftDirection[1] - ay;
          if (inDx * inDx + inDy * inDy < 0.0225) {
            inDx = prevPt.anchor[0] - ax;
            inDy = prevPt.anchor[1] - ay;
          }
          var outDx = currPt.rightDirection[0] - ax;
          var outDy = currPt.rightDirection[1] - ay;
          if (outDx * outDx + outDy * outDy < 0.0225) {
            outDx = nextPt.anchor[0] - ax;
            outDy = nextPt.anchor[1] - ay;
          }
          var len1 = Math.sqrt(inDx * inDx + inDy * inDy);
          var len2 = Math.sqrt(outDx * outDx + outDy * outDy);
          if (len1 >= 0.2 && len2 >= 0.2) {
            var cosA = (inDx * outDx + inDy * outDy) / (len1 * len2);
            if (cosA > 1) cosA = 1;
            if (cosA < -1) cosA = -1;
            var angleDeg = Math.acos(cosA) * 180.0 / Math.PI;
            if (angleDeg < minAngle) {
              if (needleSpikes.length < 25) {
                needleSpikes.push({
                  item: itemLabel,
                  pointIndex: j,
                  angleDeg: Math.round(angleDeg * 100) / 100,
                  anchor: [Math.round(ax * 100) / 100, Math.round(ay * 100) / 100]
                });
              }
            }
          }
        }
      }
    }

    var tFrames = doc.textFrames;
    var inspectedTextFrames = 0;
    for (var ti = 0; ti < tFrames.length; ti++) {
      var tf = tFrames[ti];
      if (tf.hidden) continue;
      if (tf.layer && !tf.layer.visible) continue;
      inspectedTextFrames++;
      var tfLayer = tf.layer ? String(tf.layer.name) : "";
      var tfLabel = (tfLayer ? tfLayer + "/" : "") + (tf.name ? String(tf.name) : ("Text#" + ti));
      var tfPos = [Math.round(tf.left * 100) / 100, Math.round(tf.top * 100) / 100];
      try {
        var ca = tf.textRange ? tf.textRange.characterAttributes : null;
        if (ca) {
          if (ca.fillColor) checkColorObj(ca.fillColor, "textFill", tfLabel, tfPos);
          if (ca.strokeColor) checkColorObj(ca.strokeColor, "textStroke", tfLabel, tfPos);
        }
      } catch (tfe) {}
    }

    var rItems = doc.rasterItems;
    var inspectedRasters = 0;
    var embeddedCmykRasters = 0;
    for (var riIdx = 0; riIdx < rItems.length; riIdx++) {
      var ri = rItems[riIdx];
      if (ri.hidden) continue;
      if (ri.layer && !ri.layer.visible) continue;
      inspectedRasters++;
      var riLayer = ri.layer ? String(ri.layer.name) : "";
      var riLabel = (riLayer ? riLayer + "/" : "") + (ri.name ? String(ri.name) : ("Raster#" + riIdx));
      var riPos = [Math.round(ri.left * 100) / 100, Math.round(ri.top * 100) / 100];
      var rcs = "";
      try { rcs = String(ri.imageColorSpace); } catch (rce) {}
      if (requireCmyk && rcs.indexOf("RGB") >= 0) {
        if (rgbColorItems.length < 25) {
          rgbColorItems.push({ item: riLabel, role: "embeddedRaster(RGB)", pos: riPos });
        }
      } else if (rcs.indexOf("CMYK") >= 0) {
        embeddedCmykRasters++;
      }
    }

    var plItems = doc.placedItems;
    var inspectedPlaced = 0;
    var placedTargets = [];
    for (var piIdx = 0; piIdx < plItems.length; piIdx++) {
      var pli = plItems[piIdx];
      if (pli.hidden) continue;
      if (pli.layer && !pli.layer.visible) continue;
      inspectedPlaced++;
      var pliLayer = pli.layer ? String(pli.layer.name) : "";
      var pliLabel = (pliLayer ? pliLayer + "/" : "") + (pli.name ? String(pli.name) : ("Placed#" + piIdx));
      var pliPos = [Math.round(pli.left * 100) / 100, Math.round(pli.top * 100) / 100];
      var pPath = "";
      var pExists = false;
      try {
        if (pli.file) {
          pPath = String(pli.file.fsName);
          pExists = Boolean(pli.file.exists);
        }
      } catch (ple) {}
      if (!pPath || !pExists) {
        errors.push("Missing linked placedItem file: " + pliLabel);
      } else {
        placedTargets.push({ item: pliLabel, file: pPath, pos: pliPos });
      }
    }

    var savedDocPath = "";
    try {
      if (doc.saved && doc.fullName && doc.fullName.exists) {
        savedDocPath = String(doc.fullName.fsName);
      }
    } catch (sde) {}

    if (rgbColorItems.length > 0) {
      errors.push("Found " + rgbColorItems.length + "+ RGB-colored item(s) in CMYK print check");
    }
    if (highTacItems.length > 0) {
      errors.push("Found " + highTacItems.length + "+ item(s) exceeding max TAC " + maxTac + "%");
    }
    if (needleSpikes.length > 0) {
      errors.push("Found " + needleSpikes.length + "+ acute needle spike(s) (< " + minAngle + " deg)");
    }
    if (strayPoints.length > 0) {
      warnings.push("Found " + strayPoints.length + "+ stray single-anchor point(s)");
    }

    return JSON.stringify({
      passed: errors.length === 0,
      documentName: String(doc.name),
      savedDocPath: savedDocPath,
      colorSpace: cs,
      inspectedPaths: inspectedPaths,
      inspectedTextFrames: inspectedTextFrames,
      inspectedRasters: inspectedRasters,
      embeddedCmykRasters: embeddedCmykRasters,
      inspectedPlacedItems: inspectedPlaced,
      placedTargets: placedTargets,
      maxTacLimit: maxTac,
      minAngleLimitDeg: minAngle,
      errorCount: errors.length,
      warningCount: warnings.length,
      errors: errors,
      warnings: warnings,
      highTacItems: highTacItems,
      rgbColorItems: rgbColorItems,
      needleSpikes: needleSpikes,
      strayPoints: strayPoints
    });
  `;

  const jsxRes = runExtendScript(jsx, { wrap_try_catch: true });
  if (!jsxRes.ok || !jsxRes.data) return jsxRes;

  const d = jsxRes.data;
  const rasterTargets = Array.isArray(d.placedTargets) ? d.placedTargets.slice() : [];
  const docCandidate = filePath || d.savedDocPath || "";
  if (d.embeddedCmykRasters > 0 && docCandidate && /\.(?:ai|pdf)$/i.test(docCandidate) && fs.existsSync(docCandidate)) {
    rasterTargets.push({ item: path.basename(docCandidate), file: docCandidate, pos: [0, 0] });
  } else if (d.embeddedCmykRasters > 0 && !docCandidate) {
    d.warnings.push(
      "Unsaved document contains embedded CMYK raster(s); pixel TAC will be verified upon save_illustrator_document(preflight: true)."
    );
  }
  delete d.placedTargets;

  if (rasterTargets.length > 0) {
    const rScan = inspectRasterTargetsTac(rasterTargets, maxTac, requireCmyk);
    d.inspectedRasterStreams = rScan.inspectedCount || 0;
    const scanWarns = Array.isArray(rScan.warnings) ? rScan.warnings : [];
    for (const w of scanWarns) d.warnings.push(w);
    if (!rScan.ok || scanWarns.length > 0) {
      d.errors.push(
        `Raster preflight inspection error (${ scanWarns[0] || "Python raster scanner unavailable" })`
      );
    }
    if (Array.isArray(rScan.rgbItems) && rScan.rgbItems.length > 0) {
      const prevRgbLen = d.rgbColorItems.length;
      for (const it of rScan.rgbItems) {
        if (d.rgbColorItems.length < 25) d.rgbColorItems.push(it);
      }
      if (prevRgbLen === 0) {
        d.errors.push(`Found ${ d.rgbColorItems.length }+ RGB-colored item(s) in CMYK print check`);
      }
    }
    if (Array.isArray(rScan.highTacItems) && rScan.highTacItems.length > 0) {
      const prevTacLen = d.highTacItems.length;
      for (const it of rScan.highTacItems) {
        if (d.highTacItems.length < 25) d.highTacItems.push(it);
      }
      if (prevTacLen === 0) {
        d.errors.push(`Found ${ d.highTacItems.length }+ item(s) exceeding max TAC ${ maxTac }%`);
      }
    }
    d.errorCount = d.errors.length;
    d.warningCount = d.warnings.length;
    d.passed = d.errors.length === 0;
  }

  return jsxRes;
}

const TOOLS_DEFINITION = [
  {
    name: "get_illustrator_status",
    description:
      "Check Adobe Illustrator installation, COM ProgID registration, running process status, and open documents list (name, colorSpace CMYK/RGB, artboards count).",
    inputSchema: {
      type: "object",
      properties: {},
      additionalProperties: false
    }
  },
  {
    name: "execute_illustrator_jsx",
    description:
      "Execute Adobe Illustrator ExtendScript (JSX) code or a .jsx file via COM (Windows PowerShell) or osascript (macOS) with UTF-8 protection and automatic try/catch error reporting.",
    inputSchema: {
      type: "object",
      properties: {
        script: {
          type: "string",
          description: "ExtendScript (JSX) code string to execute inside Adobe Illustrator."
        },
        script_path: {
          type: "string",
          description: "Path to a .jsx file to execute inside Adobe Illustrator."
        },
        wrap_try_catch: {
          type: "boolean",
          description: "Whether to wrap the script in a try/catch block and return structured JSON (default: true)."
        }
      },
      additionalProperties: false
    }
  },
  {
    name: "get_document_summary",
    description:
      "Get detailed structural summary of the active Illustrator document (or open a specified .ai/.svg/.pdf/.eps file first), including colorSpace (CMYK/RGB), artboards & coordinates, layers, textFrames, pathItems count, and swatches.",
    inputSchema: {
      type: "object",
      properties: {
        file_path: {
          type: "string",
          description: "Optional file path (.ai, .svg, .pdf, .eps) to open before inspecting."
        }
      },
      additionalProperties: false
    }
  },
  {
    name: "export_artboard_png",
    description:
      "Export a specified artboard of the active Illustrator document to a high-resolution PNG24 file for visual inspection (read_file).",
    inputSchema: {
      type: "object",
      properties: {
        output_path: {
          type: "string",
          description: "Destination file path for the exported PNG."
        },
        artboard_index: {
          type: "number",
          description: "0-based artboard index to export (default: 0)."
        },
        scale: {
          type: "number",
          description: "Export scale percentage (default: 200 for 200% high-res)."
        },
        transparency: {
          type: "boolean",
          description: "Whether to preserve transparent background (default: true)."
        }
      },
      required: ["output_path"],
      additionalProperties: false
    }
  },
  {
    name: "save_illustrator_document",
    description:
      "Save or export the active Illustrator document as .ai, .pdf, .svg, or .eps, with optional text outlining (createOutline) and CMYK conversion.",
    inputSchema: {
      type: "object",
      properties: {
        output_path: {
          type: "string",
          description: "Destination file path (.ai, .pdf, .svg, or .eps)."
        },
        outline_text: {
          type: "boolean",
          description: "If true, convert all text frames to outlines (createOutline) before saving (default: false)."
        },
        cmyk_convert: {
          type: "boolean",
          description: "If true, convert document color space to CMYK before saving (default: false)."
        },
        preflight: {
          type: "boolean",
          description: "If true, run CMYK TAC & needle-spike preflight (after cmyk_convert if enabled) and block saving on errors (default: false)."
        },
        max_tac: {
          type: "number",
          description: "Maximum allowed CMYK Total Area Coverage percentage when preflight is true (default: 300)."
        },
        min_angle_deg: {
          type: "number",
          description: "Minimum allowed interior vertex angle in degrees when preflight is true (default: 6)."
        }
      },
      required: ["output_path"],
      additionalProperties: false
    }
  },
  {
    name: "preflight_illustrator_document",
    description:
      "Run deterministic print/vector preflight on the active (or specified) Illustrator document: verifies CMYK colorSpace, Total Area Coverage (TAC <= max_tac%), RGB remnants, stray anchor points, and acute Pathfinder needle spikes (< min_angle_deg).",
    inputSchema: {
      type: "object",
      properties: {
        file_path: {
          type: "string",
          description: "Optional .ai/.pdf/.eps/.svg file path to open before running preflight."
        },
        max_tac: {
          type: "number",
          description: "Maximum allowed CMYK Total Area Coverage percentage (default: 300)."
        },
        min_angle_deg: {
          type: "number",
          description: "Minimum allowed interior vertex angle in degrees before flagging a needle spike (default: 6)."
        },
        require_cmyk: {
          type: "boolean",
          description: "Whether to require CMYK document colorSpace and zero RGB swatches (default: true)."
        }
      },
      additionalProperties: false
    }
  }
];

function handleToolCall(name, args) {
  switch (name) {
    case "get_illustrator_status":
      return getIllustratorStatus(args);
    case "execute_illustrator_jsx":
      return executeIllustratorJsx(args);
    case "get_document_summary":
      return getDocumentSummary(args);
    case "export_artboard_png":
      return exportArtboardPng(args);
    case "save_illustrator_document":
      return saveIllustratorDocument(args);
    case "preflight_illustrator_document":
      return preflightIllustratorDocument(args);
    default:
      return { ok: false, error: `Unknown tool: ${ name }` };
  }
}

/**
 * MCP stdio JSON-RPC 2.0 Server Loop
 * Supports both Content-Length header framing and newline-delimited JSON.
 */
function startMcpServer() {
  let framingMode = "newline";
  let buffer = Buffer.alloc(0);

  function sendResponse(obj) {
    const payload = JSON.stringify(obj);
    if (framingMode === "content-length") {
      const byteLen = Buffer.byteLength(payload, "utf8");
      process.stdout.write(`Content-Length: ${ byteLen }\r\n\r\n${ payload }`);
    } else {
      process.stdout.write(payload + "\n");
    }
  }

  function handleRpcMessage(msg) {
    if (!msg || typeof msg !== "object") return;
    const { id, method, params } = msg;

    if (method === "notifications/initialized" || method === "initialized") {
      return;
    }

    if (method === "initialize") {
      const clientProto = (params && params.protocolVersion) || "2024-11-05";
      sendResponse({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: clientProto,
          capabilities: {
            tools: {}
          },
          serverInfo: {
            name: "illustrator",
            version: "1.0.0"
          }
        }
      });
      return;
    }

    if (method === "ping") {
      sendResponse({
        jsonrpc: "2.0",
        id,
        result: {}
      });
      return;
    }

    if (method === "tools/list") {
      sendResponse({
        jsonrpc: "2.0",
        id,
        result: {
          tools: TOOLS_DEFINITION
        }
      });
      return;
    }

    if (method === "tools/call") {
      const toolName = params && params.name;
      const toolArgs = (params && params.arguments) || {};
      try {
        const res = handleToolCall(toolName, toolArgs);
        sendResponse({
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              {
                type: "text",
                text: JSON.stringify(res, null, 2)
              }
            ],
            isError: res.ok === false
          }
        });
      } catch (err) {
        sendResponse({
          jsonrpc: "2.0",
          id,
          result: {
            content: [
              {
                type: "text",
                text: JSON.stringify({ ok: false, error: String(err.message || err) }, null, 2)
              }
            ],
            isError: true
          }
        });
      }
      return;
    }

    if (typeof id !== "undefined") {
      sendResponse({
        jsonrpc: "2.0",
        id,
        error: {
          code: -32601,
          message: `Method not found: ${ method }`
        }
      });
    }
  }

  function processBuffer() {
    while (buffer.length > 0) {
      const preview = buffer.slice(0, Math.min(buffer.length, 64)).toString("utf8");
      const trimmedPreview = preview.replace(/^[\r\n\s]+/, "");
      if (trimmedPreview.length === 0) {
        buffer = Buffer.alloc(0);
        return;
      }
      const leadingWsBytes = Buffer.byteLength(preview.slice(0, preview.length - trimmedPreview.length), "utf8");
      if (leadingWsBytes > 0) {
        buffer = buffer.slice(leadingWsBytes);
      }

      const headStr = buffer.slice(0, Math.min(buffer.length, 32)).toString("utf8");
      if (/^Content-Length:/i.test(headStr)) {
        framingMode = "content-length";
        const sepIdx = buffer.indexOf("\r\n\r\n");
        const sepIdxLf = buffer.indexOf("\n\n");
        let headerEnd = -1;
        let sepLen = 4;
        if (sepIdx !== -1 && (sepIdxLf === -1 || sepIdx < sepIdxLf)) {
          headerEnd = sepIdx;
          sepLen = 4;
        } else if (sepIdxLf !== -1) {
          headerEnd = sepIdxLf;
          sepLen = 2;
        }
        if (headerEnd === -1) return;

        const headerText = buffer.slice(0, headerEnd).toString("utf8");
        const match = headerText.match(/Content-Length:\s*(\d+)/i);
        if (!match) {
          buffer = buffer.slice(headerEnd + sepLen);
          continue;
        }
        const contentLen = parseInt(match[1], 10);
        const totalNeeded = headerEnd + sepLen + contentLen;
        if (buffer.length < totalNeeded) return;

        const bodyText = buffer.slice(headerEnd + sepLen, totalNeeded).toString("utf8");
        buffer = buffer.slice(totalNeeded);
        try {
          const msg = JSON.parse(bodyText);
          handleRpcMessage(msg);
        } catch (_) {}
      } else {
        framingMode = "newline";
        const nlIdx = buffer.indexOf("\n");
        if (nlIdx === -1) {
          const candidate = buffer.toString("utf8").trim();
          if (candidate.startsWith("{") && candidate.endsWith("}")) {
            try {
              const msg = JSON.parse(candidate);
              buffer = Buffer.alloc(0);
              handleRpcMessage(msg);
              return;
            } catch (_) {}
          }
          return;
        }
        const line = buffer.slice(0, nlIdx).toString("utf8").trim();
        buffer = buffer.slice(nlIdx + 1);
        if (line.length > 0) {
          try {
            const msg = JSON.parse(line);
            handleRpcMessage(msg);
          } catch (_) {}
        }
      }
    }
  }

  process.stdin.on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    processBuffer();
  });
}

if (require.main === module) {
  startMcpServer();
}

module.exports = {
  getIllustratorStatus,
  executeIllustratorJsx,
  getDocumentSummary,
  exportArtboardPng,
  saveIllustratorDocument,
  preflightIllustratorDocument,
  inspectRasterTargetsTac,
  TOOLS_DEFINITION
};

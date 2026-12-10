import addOnUISdk from "https://new.express.adobe.com/static/add-on-sdk/sdk.js";
import { BRIDGE_CONFIG } from "./bridge-config.js";

const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const endpointMeta = document.getElementById("endpointMeta");
const btnReconnect = document.getElementById("btnReconnect");
const btnInspect = document.getElementById("btnInspect");
const logEl = document.getElementById("log");

let sandboxProxy = null;
let ws = null;
let pollActive = false;
let pollAbort = null;
let transportMode = "none";
let reconnectTimer = null;

function appendLog(msg) {
  if (!logEl) return;
  const ts = new Date().toTimeString().slice(0, 8);
  const lines = `${logEl.textContent}\n[${ts}] ${msg}`.split("\n").slice(-35);
  logEl.textContent = lines.join("\n");
  logEl.scrollTop = logEl.scrollHeight;
}

function setStatus(state, label) {
  if (statusDot) {
    statusDot.className = state === "ok" ? "dot ok" : state === "warn" ? "dot warn" : "dot";
  }
  if (statusText) statusText.textContent = label;
}

function base64ToUint8Array(b64) {
  const binary = atob(b64);
  const len = binary.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

async function blobToBase64(blob) {
  const buf = await blob.arrayBuffer();
  const bytes = new Uint8Array(buf);
  const chunkSize = 0x8000;
  const chunks = [];
  for (let i = 0; i < bytes.length; i += chunkSize) {
    chunks.push(String.fromCharCode.apply(null, bytes.subarray(i, i + chunkSize)));
  }
  return btoa(chunks.join(""));
}

async function executeCommand(cmd) {
  const action = cmd && cmd.action;
  const params = (cmd && cmd.params) || {};

  if (action === "ping") {
    return {
      ok: true,
      transport: transportMode,
      sandboxReady: Boolean(sandboxProxy),
      theme: addOnUISdk.app && addOnUISdk.app.ui ? addOnUISdk.app.ui.theme : null,
      locale: addOnUISdk.app && addOnUISdk.app.ui ? addOnUISdk.app.ui.locale : null
    };
  }

  if (action === "inspect_scene") {
    if (!sandboxProxy) throw new Error("Document Sandbox proxy is not ready.");
    return await sandboxProxy.getSceneTree(params);
  }

  if (action === "update_text") {
    if (!sandboxProxy) throw new Error("Document Sandbox proxy is not ready.");
    return await sandboxProxy.updateTextNodes(params);
  }

  if (action === "create_text") {
    if (!sandboxProxy) throw new Error("Document Sandbox proxy is not ready.");
    return await sandboxProxy.createTextNode(params);
  }

  if (action === "create_shape") {
    if (!sandboxProxy) throw new Error("Document Sandbox proxy is not ready.");
    return await sandboxProxy.createShapeNode(params);
  }

  if (action === "modify_nodes") {
    if (!sandboxProxy) throw new Error("Document Sandbox proxy is not ready.");
    return await sandboxProxy.modifyNodes(params);
  }

  if (action === "place_media") {
    const mimeType = params.mimeType || "image/png";
    const bytes = base64ToUint8Array(params.base64Data || "");
    const blob = new Blob([bytes], { type: mimeType });
    const mode = params.mode || "auto";
    const isBitmap = mimeType === "image/png" || mimeType === "image/jpeg";

    if ((mode === "sandbox" || (mode === "auto" && isBitmap)) && sandboxProxy) {
      return await sandboxProxy.placeBitmapImage({
        blob,
        mimeType,
        x: params.x,
        y: params.y,
        width: params.width,
        height: params.height,
        tag: params.tag || null
      });
    }

    const doc = addOnUISdk.app.document;
    const attrs = params.title ? { title: String(params.title) } : undefined;
    if (mimeType === "image/gif") {
      await doc.addAnimatedImage(blob, attrs);
    } else if (mimeType.startsWith("video/")) {
      await doc.addVideo(blob, attrs);
    } else if (mimeType.startsWith("audio/")) {
      await doc.addAudio(blob, attrs || { title: "AGY Audio" });
    } else {
      await doc.addImage(blob, attrs);
    }
    return { ok: true, placedVia: "addOnUISdk", mimeType, sizeBytes: bytes.length };
  }

  if (action === "export_rendition") {
    const constants = addOnUISdk.constants;
    const rangeKey = params.range === "entireDocument" ? "entireDocument" : "currentPage";
    const fmtKey = String(params.format || "png").toLowerCase();
    const formatMap = {
      png: constants.RenditionFormat.png,
      jpg: constants.RenditionFormat.jpg,
      jpeg: constants.RenditionFormat.jpg,
      pdf: constants.RenditionFormat.pdf,
      mp4: constants.RenditionFormat.mp4
    };
    const formatVal = formatMap[fmtKey] || constants.RenditionFormat.png;
    const intentVal =
      params.intent === "preview"
        ? constants.RenditionIntent.preview
        : constants.RenditionIntent.export;

    let renditions;
    try {
      renditions = await addOnUISdk.app.document.createRenditions(
        {
          range: constants.Range[rangeKey],
          format: formatVal
        },
        intentVal
      );
    } catch (err) {
      if (intentVal !== constants.RenditionIntent.preview && params.allowPreviewFallback !== false) {
        appendLog(`Export intent fallback to preview (${err.message})`);
        renditions = await addOnUISdk.app.document.createRenditions(
          {
            range: constants.Range[rangeKey],
            format: formatVal
          },
          constants.RenditionIntent.preview
        );
      } else {
        throw err;
      }
    }

    const files = [];
    for (let i = 0; i < renditions.length; i++) {
      const r = renditions[i];
      if (!r || !r.blob) continue;
      const base64 = await blobToBase64(r.blob);
      files.push({
        index: i,
        type: r.type || null,
        mimeType: r.blob.type || `application/${fmtKey}`,
        sizeBytes: r.blob.size,
        base64
      });
    }
    return { ok: true, count: files.length, files };
  }

  throw new Error(`Unsupported bridge action: ${action}`);
}

async function handleIncomingRequest(reqMsg, sendReply) {
  const id = reqMsg && reqMsg.id;
  const action = reqMsg && reqMsg.action;
  if (!id || !action) return;
  appendLog(`-> ${action} (${id.slice(0, 8)})`);
  try {
    const result = await executeCommand(reqMsg);
    await sendReply({ id, ok: true, result });
    appendLog(`<- OK ${action}`);
  } catch (err) {
    const errMsg = err && err.message ? err.message : String(err);
    appendLog(`<- ERR ${action}: ${errMsg}`);
    await sendReply({ id, ok: false, error: errMsg });
  }
}

async function startLongPollFallback() {
  if (pollActive) return;
  pollActive = true;
  transportMode = "https-poll";
  const baseUrl = `https://${BRIDGE_CONFIG.host}:${BRIDGE_CONFIG.workerPort}`;
  setStatus("ok", "Connected (HTTPS Poll)");
  appendLog(`Fallback polling active: ${baseUrl}/api/poll`);

  while (pollActive) {
    try {
      pollAbort = new AbortController();
      const resp = await fetch(`${baseUrl}/api/poll`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-AGY-Bridge-Token": BRIDGE_CONFIG.token
        },
        body: JSON.stringify({
          clientId: BRIDGE_CONFIG.clientId,
          sandboxReady: Boolean(sandboxProxy)
        }),
        signal: pollAbort.signal
      });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const data = await resp.json();
      setStatus("ok", "Connected (HTTPS Poll)");
      if (data && data.command) {
        await handleIncomingRequest(data.command, async (replyPayload) => {
          await fetch(`${baseUrl}/api/result`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-AGY-Bridge-Token": BRIDGE_CONFIG.token
            },
            body: JSON.stringify(replyPayload)
          });
        });
      }
    } catch (err) {
      if (!pollActive) break;
      setStatus("warn", "Waiting for AGY Bridge...");
      await new Promise((r) => setTimeout(r, 2500));
    }
  }
}

function stopTransports() {
  pollActive = false;
  if (pollAbort) {
    try {
      pollAbort.abort();
    } catch (_) {}
    pollAbort = null;
  }
  if (reconnectTimer) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }
  if (ws) {
    try {
      ws.onclose = null;
      ws.close();
    } catch (_) {}
    ws = null;
  }
}

function connectBridge() {
  stopTransports();
  const wsUrl = `wss://${BRIDGE_CONFIG.host}:${BRIDGE_CONFIG.workerPort}/ws?token=${encodeURIComponent(
    BRIDGE_CONFIG.token
  )}&client=${encodeURIComponent(BRIDGE_CONFIG.clientId)}`;
  if (endpointMeta) {
    endpointMeta.textContent = `Bridge: wss://${BRIDGE_CONFIG.host}:${BRIDGE_CONFIG.workerPort}`;
  }
  setStatus("warn", "Connecting to AGY...");

  let opened = false;
  try {
    ws = new WebSocket(wsUrl);
  } catch (err) {
    appendLog(`WS init blocked (${err.message}); switching to HTTPS poll.`);
    void startLongPollFallback();
    return;
  }

  ws.onopen = () => {
    opened = true;
    transportMode = "wss";
    setStatus("ok", "Connected (WSS Live)");
    appendLog("Connected to AGY Bridge via WebSocket.");
    ws.send(
      JSON.stringify({
        type: "hello",
        clientId: BRIDGE_CONFIG.clientId,
        sandboxReady: Boolean(sandboxProxy)
      })
    );
  };

  ws.onmessage = async (ev) => {
    let msg;
    try {
      msg = JSON.parse(String(ev.data || "{}"));
    } catch (_) {
      return;
    }
    if (msg.type === "command" && msg.command) {
      await handleIncomingRequest(msg.command, async (replyPayload) => {
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "result", ...replyPayload }));
        }
      });
    }
  };

  ws.onerror = () => {
    if (!opened) {
      appendLog("WSS handshake failed; trying HTTPS poll fallback.");
    }
  };

  ws.onclose = () => {
    ws = null;
    if (!opened) {
      void startLongPollFallback();
      return;
    }
    setStatus("warn", "Disconnected (retrying...)");
    reconnectTimer = setTimeout(connectBridge, 2000);
  };
}

addOnUISdk.ready.then(async () => {
  appendLog("Adobe Express Add-on UI SDK ready.");
  try {
    const { runtime } = addOnUISdk.instance;
    sandboxProxy = await runtime.apiProxy("documentSandbox");
    appendLog("Document Sandbox proxy connected.");
    if (btnInspect) btnInspect.disabled = false;
  } catch (err) {
    appendLog(`Sandbox proxy error: ${err.message}`);
  }

  if (btnReconnect) {
    btnReconnect.addEventListener("click", () => {
      appendLog("Manual reconnect requested.");
      connectBridge();
    });
  }

  if (btnInspect) {
    btnInspect.addEventListener("click", async () => {
      if (!sandboxProxy) return;
      try {
        const tree = await sandboxProxy.getSceneTree({ maxDepth: 5 });
        appendLog(
          `Page ${tree.page.width}x${tree.page.height} | nodes=${tree.totalNodes} | texts=${tree.textNodes.length}`
        );
      } catch (err) {
        appendLog(`Inspect error: ${err.message}`);
      }
    });
  }

  connectBridge();
});

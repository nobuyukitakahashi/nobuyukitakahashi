#!/usr/bin/env node
/**
 * AGY Adobe Express Local Bridge Daemon
 * Zero external npm dependencies (pure Node.js built-in modules).
 *
 * Dual-Port Split Security Model:
 * 1) Worker Port (default HTTPS/WSS 5242):
 *    - Serves Add-on iframe connections over OS-trusted TLS (`wss://localhost:5242/ws` +
 *      `https://localhost:5242/api/poll` & `/api/result` fallback).
 *    - Sends CORS + Chrome Local Network Access (`Access-Control-Allow-Private-Network: true`) +
 *      Adobe Express COEP (`Cross-Origin-Resource-Policy: cross-origin`) headers.
 *    - Authenticated via `X-AGY-Bridge-Token` / `?token=`. Cannot enqueue commands!
 * 2) Control Port (default HTTP 127.0.0.1:5243):
 *    - Loopback-only (`127.0.0.1`), NO CORS headers, rejects browser `Origin` headers (CSRF-proof).
 *    - Authenticated via `X-AGY-Control-Token` from local `session.json`.
 *    - Used exclusively by AGY `cli.js` / `server.js` MCP tools.
 */

const fs = require("fs");
const path = require("path");
const http = require("http");
const https = require("https");
const crypto = require("crypto");
const { URL } = require("url");

const WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";
const MAX_BODY_BYTES = 80 * 1024 * 1024; // 80 MiB for high-res PNG/PDF/MP4 renditions

function timingSafeMatch(expected, actual) {
  if (typeof expected !== "string" || typeof actual !== "string") return false;
  const a = Buffer.from(expected, "utf8");
  const b = Buffer.from(actual, "utf8");
  if (a.length !== b.length) return false;
  return crypto.timingSafeEqual(a, b);
}

function encodeWsFrame(opcode, payloadBuf) {
  const len = payloadBuf.length;
  let header;
  if (len < 126) {
    header = Buffer.alloc(2);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = len;
  } else if (len < 65536) {
    header = Buffer.alloc(4);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = 126;
    header.writeUInt16BE(len, 2);
  } else {
    header = Buffer.alloc(10);
    header[0] = 0x80 | (opcode & 0x0f);
    header[1] = 127;
    header.writeBigUInt64BE(BigInt(len), 2);
  }
  return Buffer.concat([header, payloadBuf]);
}

function attachWsConnection(socket, callbacks) {
  let recvBuf = Buffer.alloc(0);
  let fragOpcode = null;
  let fragChunks = [];
  let closed = false;

  function sendText(str) {
    if (closed || socket.destroyed) return false;
    const buf = Buffer.from(str, "utf8");
    socket.write(encodeWsFrame(0x01, buf));
    return true;
  }

  function closeSocket() {
    if (closed) return;
    closed = true;
    try {
      if (!socket.destroyed) {
        socket.write(encodeWsFrame(0x08, Buffer.alloc(0)));
        socket.end();
      }
    } catch (_) {}
    if (callbacks.onClose) callbacks.onClose();
  }

  socket.on("data", (chunk) => {
    recvBuf = Buffer.concat([recvBuf, chunk]);
    while (recvBuf.length >= 2) {
      const b0 = recvBuf[0];
      const b1 = recvBuf[1];
      const fin = (b0 & 0x80) !== 0;
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let payloadLen = b1 & 0x7f;
      let offset = 2;

      if (payloadLen === 126) {
        if (recvBuf.length < 4) return;
        payloadLen = recvBuf.readUInt16BE(2);
        offset = 4;
      } else if (payloadLen === 127) {
        if (recvBuf.length < 10) return;
        const bigLen = recvBuf.readBigUInt64BE(2);
        if (bigLen > BigInt(MAX_BODY_BYTES)) {
          closeSocket();
          return;
        }
        payloadLen = Number(bigLen);
        offset = 10;
      }

      const maskLen = masked ? 4 : 0;
      const totalFrameLen = offset + maskLen + payloadLen;
      if (recvBuf.length < totalFrameLen) return;

      const payload = Buffer.from(
        recvBuf.subarray(offset + maskLen, offset + maskLen + payloadLen)
      );
      if (masked) {
        const maskKey = recvBuf.subarray(offset, offset + 4);
        for (let i = 0; i < payload.length; i++) {
          payload[i] ^= maskKey[i & 3];
        }
      }
      recvBuf = recvBuf.subarray(totalFrameLen);

      if (opcode === 0x08) {
        // Close
        closeSocket();
        return;
      }
      if (opcode === 0x09) {
        // Ping -> Pong
        if (!closed && !socket.destroyed) {
          socket.write(encodeWsFrame(0x0a, payload));
        }
        continue;
      }
      if (opcode === 0x0a) {
        // Pong
        if (callbacks.onActivity) callbacks.onActivity();
        continue;
      }

      if (opcode === 0x00) {
        // Continuation
        fragChunks.push(payload);
        if (fin && fragOpcode === 0x01) {
          const full = Buffer.concat(fragChunks).toString("utf8");
          fragChunks = [];
          fragOpcode = null;
          if (callbacks.onMessage) callbacks.onMessage(full);
        } else if (fin) {
          fragChunks = [];
          fragOpcode = null;
        }
      } else if (opcode === 0x01) {
        if (fin) {
          if (callbacks.onMessage) callbacks.onMessage(payload.toString("utf8"));
        } else {
          fragOpcode = 0x01;
          fragChunks = [payload];
        }
      }
    }
  });

  socket.on("error", () => closeSocket());
  socket.on("close", () => {
    if (!closed) {
      closed = true;
      if (callbacks.onClose) callbacks.onClose();
    }
  });

  return {
    sendText,
    ping: () => {
      if (!closed && !socket.destroyed) {
        socket.write(encodeWsFrame(0x09, Buffer.from("agy")));
      }
    },
    close: closeSocket,
    isOpen: () => !closed && !socket.destroyed
  };
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > MAX_BODY_BYTES) {
        reject(new Error("Payload exceeds maximum allowed size (80 MiB)."));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      try {
        const raw = Buffer.concat(chunks).toString("utf8").trim();
        resolve(raw ? JSON.parse(raw) : {});
      } catch (err) {
        reject(new Error(`Invalid JSON body: ${err.message}`));
      }
    });
    req.on("error", reject);
  });
}

function setWorkerCorsHeaders(res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, X-AGY-Bridge-Token");
  res.setHeader("Access-Control-Allow-Private-Network", "true");
  res.setHeader("Cross-Origin-Resource-Policy", "cross-origin");
  res.setHeader("Cache-Control", "no-store");
}

function sendJson(res, statusCode, obj) {
  const body = JSON.stringify(obj);
  res.statusCode = statusCode;
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Content-Length", Buffer.byteLength(body));
  res.end(body);
}

function startBridgeServers(config) {
  const {
    certPath,
    keyPath,
    workerPort = 5242,
    controlPort = 5243,
    workerToken,
    controlToken,
    addonUrl = "https://localhost:5241"
  } = config;

  if (!workerToken || !controlToken) {
    throw new Error("Both workerToken and controlToken are required.");
  }

  const tlsOpts = {
    cert: fs.readFileSync(certPath),
    key: fs.readFileSync(keyPath)
  };

  const startedAt = Date.now();
  let activeWsClient = null;
  let lastWorkerSeenAt = 0;
  let workerMeta = { clientId: null, sandboxReady: false, transport: "none" };

  // Queue & pending inflight map
  const commandQueue = [];
  const inflight = new Map(); // id -> { resolve, reject, timer, action }
  let waitingPoller = null; // { res, timer }

  function completeInflight(id, ok, result, error) {
    const entry = inflight.get(id);
    if (!entry) return false;
    inflight.delete(id);
    clearTimeout(entry.timer);
    if (ok) {
      entry.resolve({ ok: true, id, action: entry.action, result });
    } else {
      entry.resolve({ ok: false, id, action: entry.action, error: error || "Worker command failed" });
    }
    return true;
  }

  function flushQueueToWorker() {
    if (commandQueue.length === 0) return;
    if (activeWsClient && activeWsClient.isOpen()) {
      const cmd = commandQueue.shift();
      activeWsClient.sendText(JSON.stringify({ type: "command", command: cmd }));
      return;
    }
    if (waitingPoller) {
      const poller = waitingPoller;
      waitingPoller = null;
      clearTimeout(poller.timer);
      const cmd = commandQueue.shift();
      sendJson(poller.res, 200, { ok: true, command: cmd });
    }
  }

  function enqueueCommand(action, params = {}, timeoutMs = 30000) {
    return new Promise((resolve) => {
      const isConnected =
        (activeWsClient && activeWsClient.isOpen()) ||
        Boolean(waitingPoller) ||
        Date.now() - lastWorkerSeenAt < 20000;

      if (!isConnected) {
        resolve({
          ok: false,
          action,
          error:
            "Adobe Express Add-on is not connected to AGY Bridge. Open Adobe Express (https://new.express.adobe.com), enable Add-on Development, and load https://localhost:5241."
        });
        return;
      }

      const id = crypto.randomUUID();
      const cmd = { id, action, params, createdAt: Date.now() };
      const timer = setTimeout(() => {
        inflight.delete(id);
        const qIdx = commandQueue.findIndex((c) => c.id === id);
        if (qIdx >= 0) commandQueue.splice(qIdx, 1);
        resolve({
          ok: false,
          id,
          action,
          error: `Timed out after ${timeoutMs}ms waiting for Adobe Express Add-on response.`
        });
      }, timeoutMs);

      inflight.set(id, { resolve, timer, action });
      commandQueue.push(cmd);
      flushQueueToWorker();
    });
  }

  // 1) HTTPS + WSS Worker Server (for Adobe Express Add-on iframe)
  const workerServer = https.createServer(tlsOpts, async (req, res) => {
    setWorkerCorsHeaders(res);
    if (req.method === "OPTIONS") {
      res.statusCode = 204;
      res.end();
      return;
    }

    const parsedUrl = new URL(req.url || "/", `https://localhost:${workerPort}`);
    if (req.method === "GET" && parsedUrl.pathname === "/health") {
      sendJson(res, 200, { ok: true, role: "agy-express-worker-endpoint" });
      return;
    }

    const headerToken = String(req.headers["x-agy-bridge-token"] || "");
    if (!timingSafeMatch(workerToken, headerToken)) {
      sendJson(res, 401, { ok: false, error: "Unauthorized bridge token." });
      return;
    }

    if (req.method === "POST" && parsedUrl.pathname === "/api/poll") {
      try {
        const body = await readJsonBody(req);
        lastWorkerSeenAt = Date.now();
        workerMeta = {
          clientId: body.clientId || "express-poll-client",
          sandboxReady: Boolean(body.sandboxReady),
          transport: "https-poll"
        };

        if (commandQueue.length > 0) {
          const cmd = commandQueue.shift();
          sendJson(res, 200, { ok: true, command: cmd });
          return;
        }

        if (waitingPoller) {
          clearTimeout(waitingPoller.timer);
          try {
            sendJson(waitingPoller.res, 200, { ok: true, command: null });
          } catch (_) {}
        }

        const timer = setTimeout(() => {
          if (waitingPoller && waitingPoller.res === res) {
            waitingPoller = null;
            sendJson(res, 200, { ok: true, command: null });
          }
        }, 12000);

        req.on("close", () => {
          if (waitingPoller && waitingPoller.res === res) {
            clearTimeout(waitingPoller.timer);
            waitingPoller = null;
          }
        });

        waitingPoller = { res, timer };
      } catch (err) {
        sendJson(res, 400, { ok: false, error: err.message });
      }
      return;
    }

    if (req.method === "POST" && parsedUrl.pathname === "/api/result") {
      try {
        const body = await readJsonBody(req);
        lastWorkerSeenAt = Date.now();
        completeInflight(body.id, Boolean(body.ok), body.result, body.error);
        sendJson(res, 200, { ok: true });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: err.message });
      }
      return;
    }

    sendJson(res, 404, { ok: false, error: "Not found" });
  });

  workerServer.on("upgrade", (req, socket) => {
    try {
      const parsedUrl = new URL(req.url || "/", `https://localhost:${workerPort}`);
      if (parsedUrl.pathname !== "/ws") {
        socket.write("HTTP/1.1 404 Not Found\r\n\r\n");
        socket.destroy();
        return;
      }
      const qToken = String(parsedUrl.searchParams.get("token") || "");
      if (!timingSafeMatch(workerToken, qToken)) {
        socket.write("HTTP/1.1 401 Unauthorized\r\n\r\n");
        socket.destroy();
        return;
      }
      const key = req.headers["sec-websocket-key"];
      if (!key) {
        socket.write("HTTP/1.1 400 Bad Request\r\n\r\n");
        socket.destroy();
        return;
      }

      const accept = crypto
        .createHash("sha1")
        .update(key + WS_GUID)
        .digest("base64");

      socket.write(
        [
          "HTTP/1.1 101 Switching Protocols",
          "Upgrade: websocket",
          "Connection: Upgrade",
          `Sec-WebSocket-Accept: ${accept}`,
          "\r\n"
        ].join("\r\n")
      );

      if (activeWsClient) {
        try {
          activeWsClient.close();
        } catch (_) {}
      }

      lastWorkerSeenAt = Date.now();
      workerMeta = {
        clientId: parsedUrl.searchParams.get("client") || "express-ws-client",
        sandboxReady: false,
        transport: "wss"
      };

      const wsConn = attachWsConnection(socket, {
        onActivity: () => {
          lastWorkerSeenAt = Date.now();
        },
        onMessage: (text) => {
          lastWorkerSeenAt = Date.now();
          let msg;
          try {
            msg = JSON.parse(text);
          } catch (_) {
            return;
          }
          if (msg.type === "hello") {
            workerMeta = {
              clientId: msg.clientId || workerMeta.clientId,
              sandboxReady: Boolean(msg.sandboxReady),
              transport: "wss"
            };
            flushQueueToWorker();
          } else if (msg.type === "result" && msg.id) {
            completeInflight(msg.id, Boolean(msg.ok), msg.result, msg.error);
          }
        },
        onClose: () => {
          if (activeWsClient === wsConn) {
            activeWsClient = null;
          }
        }
      });

      activeWsClient = wsConn;
      flushQueueToWorker();
    } catch (_) {
      socket.destroy();
    }
  });

  const keepAliveInterval = setInterval(() => {
    if (activeWsClient && activeWsClient.isOpen()) {
      activeWsClient.ping();
    }
  }, 15000);
  keepAliveInterval.unref();

  // 2) Loopback Control Plane Server (127.0.0.1 ONLY, no CORS, CSRF-protected)
  const controlServer = http.createServer(async (req, res) => {
    if (req.headers.origin) {
      sendJson(res, 403, { ok: false, error: "Browser Origin headers are forbidden on Control Plane." });
      return;
    }
    const ctrlHeader = String(req.headers["x-agy-control-token"] || "");
    if (!timingSafeMatch(controlToken, ctrlHeader)) {
      sendJson(res, 401, { ok: false, error: "Unauthorized control token." });
      return;
    }

    const parsedUrl = new URL(req.url || "/", `http://127.0.0.1:${controlPort}`);

    if (req.method === "GET" && parsedUrl.pathname === "/status") {
      const wsActive = Boolean(activeWsClient && activeWsClient.isOpen());
      const pollActive = Boolean(waitingPoller) || Date.now() - lastWorkerSeenAt < 20000;
      const connected = wsActive || pollActive;
      sendJson(res, 200, {
        ok: true,
        daemonPid: process.pid,
        uptimeSeconds: Math.floor((Date.now() - startedAt) / 1000),
        workerPort: workerServer.address() ? workerServer.address().port : workerPort,
        controlPort: controlServer.address() ? controlServer.address().port : controlPort,
        addonUrl,
        workerConnected: connected,
        transport: wsActive ? "wss" : pollActive ? "https-poll" : "none",
        sandboxReady: connected ? workerMeta.sandboxReady : false,
        clientId: connected ? workerMeta.clientId : null,
        lastWorkerSeenAgoMs: lastWorkerSeenAt ? Date.now() - lastWorkerSeenAt : null,
        queuedCommands: commandQueue.length,
        inflightCommands: inflight.size
      });
      return;
    }

    if (req.method === "POST" && parsedUrl.pathname === "/command") {
      try {
        const body = await readJsonBody(req);
        if (!body.action) {
          sendJson(res, 400, { ok: false, error: "Missing 'action' field." });
          return;
        }
        const timeoutMs = Math.max(1000, Math.min(180000, Number(body.timeoutMs || 30000)));
        const out = await enqueueCommand(body.action, body.params || {}, timeoutMs);
        sendJson(res, 200, out);
      } catch (err) {
        sendJson(res, 400, { ok: false, error: err.message });
      }
      return;
    }

    if (req.method === "POST" && parsedUrl.pathname === "/shutdown") {
      sendJson(res, 200, { ok: true, shuttingDown: true });
      setTimeout(() => {
        void stopServers();
      }, 80);
      return;
    }

    sendJson(res, 404, { ok: false, error: "Unknown control endpoint." });
  });

  async function stopServers() {
    clearInterval(keepAliveInterval);
    if (activeWsClient) {
      try {
        activeWsClient.close();
      } catch (_) {}
    }
    await Promise.all([
      new Promise((r) => workerServer.close(() => r())),
      new Promise((r) => controlServer.close(() => r()))
    ]);
  }

  return new Promise((resolve, reject) => {
    function isLoopback(addr) {
      if (!addr) return false;
      return addr === "127.0.0.1" || addr === "::1" || addr === "::ffff:127.0.0.1";
    }

    workerServer.on("connection", (sock) => {
      if (!isLoopback(sock.remoteAddress)) {
        sock.destroy();
      }
    });

    function onWorkerListening() {
      controlServer.once("error", reject);
      controlServer.listen(controlPort, "127.0.0.1", () => {
        resolve({
          workerServer,
          controlServer,
          workerPort: workerServer.address().port,
          controlPort: controlServer.address().port,
          stopServers
        });
      });
    }

    workerServer.once("error", (err) => {
      if (err && (err.code === "EAFNOSUPPORT" || err.code === "EADDRNOTAVAIL")) {
        workerServer.once("error", reject);
        workerServer.listen(workerPort, "127.0.0.1", onWorkerListening);
        return;
      }
      reject(err);
    });

    // Dual-stack listening (`::1` + `127.0.0.1`) gated by TCP loopback filter so `localhost` works over IPv6 & IPv4
    workerServer.listen({ port: workerPort, host: "::", ipv6Only: false }, onWorkerListening);
  });
}

// Standalone daemon entrypoint when spawned detached by cli.js / server.js
if (require.main === module) {
  const sessionFile = process.argv[2];
  if (!sessionFile || !fs.existsSync(sessionFile)) {
    console.error("Usage: node bridge-daemon.js <session.json>");
    process.exit(1);
  }
  const session = JSON.parse(fs.readFileSync(sessionFile, "utf8"));
  startBridgeServers(session)
    .then((srv) => {
      const updated = {
        ...session,
        daemonPid: process.pid,
        workerPort: srv.workerPort,
        controlPort: srv.controlPort,
        startedAt: new Date().toISOString()
      };
      fs.writeFileSync(sessionFile, JSON.stringify(updated, null, 2) + "\n", "utf8");
    })
    .catch((err) => {
      console.error("Bridge daemon startup failed:", err.message);
      process.exit(1);
    });
}

module.exports = {
  startBridgeServers
};

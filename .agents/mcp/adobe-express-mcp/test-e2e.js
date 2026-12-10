#!/usr/bin/env node
/**
 * Deterministic E2E Test Suite for Adobe Express Hybrid Local Bridge
 * Verifies:
 * 1) OpenSSL 397-day SAN localhost certificate generation
 * 2) Dual-port security gates (CSRF Origin block, token auth, COEP & Chrome LNA headers)
 * 3) RFC 6455 WebSocket (`wss://`) roundtrip including >150KB masked 64-bit frame payload & disk export
 * 4) HTTPS Long-Poll (`https://.../api/poll` & `/api/result`) automatic fallback roundtrip
 * 5) MCP stdio JSON-RPC 2.0 (`Content-Length` LSP framing) `initialize`, `tools/list`, `tools/call`
 */

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const os = require("os");
const http = require("http");
const https = require("https");
const tls = require("tls");
const crypto = require("crypto");
const { spawn } = require("child_process");

const { ensureLocalhostSsl } = require("./lib/ssl-manager.js");
const { startBridgeServers } = require("./lib/bridge-daemon.js");
const {
  inspectScene,
  setText,
  placeMedia,
  exportRendition,
  getBridgeStatus
} = require("./server.js");

function makeMaskedClientWsFrame(opcode, payloadBuf) {
  const mask = crypto.randomBytes(4);
  const len = payloadBuf.length;
  let header;
  if (len < 126) {
    header = Buffer.alloc(6);
    header[0] = 0x80 | opcode;
    header[1] = 0x80 | len;
    mask.copy(header, 2);
  } else if (len < 65536) {
    header = Buffer.alloc(8);
    header[0] = 0x80 | opcode;
    header[1] = 0x80 | 126;
    header.writeUInt16BE(len, 2);
    mask.copy(header, 4);
  } else {
    header = Buffer.alloc(14);
    header[0] = 0x80 | opcode;
    header[1] = 0x80 | 127;
    header.writeBigUInt64BE(BigInt(len), 2);
    mask.copy(header, 10);
  }
  const maskedPayload = Buffer.from(payloadBuf);
  for (let i = 0; i < maskedPayload.length; i++) {
    maskedPayload[i] ^= mask[i & 3];
  }
  return Buffer.concat([header, maskedPayload]);
}

function connectMockWssAddon(port, token, onCommand) {
  return new Promise((resolve, reject) => {
    const key = crypto.randomBytes(16).toString("base64");
    const sock = tls.connect(
      {
        host: "localhost",
        port,
        rejectUnauthorized: false
      },
      () => {
        const req = [
          `GET /ws?token=${encodeURIComponent(token)}&client=mock-express-addon HTTP/1.1`,
          `Host: localhost:${port}`,
          "Upgrade: websocket",
          "Connection: Upgrade",
          `Sec-WebSocket-Key: ${key}`,
          "Sec-WebSocket-Version: 13",
          "\r\n"
        ].join("\r\n");
        sock.write(req);
      }
    );

    let upgraded = false;
    let buf = Buffer.alloc(0);

    function sendJson(obj) {
      const frame = makeMaskedClientWsFrame(0x01, Buffer.from(JSON.stringify(obj), "utf8"));
      sock.write(frame);
    }

    sock.on("data", async (chunk) => {
      buf = Buffer.concat([buf, chunk]);
      if (!upgraded) {
        const idx = buf.indexOf("\r\n\r\n");
        if (idx < 0) return;
        const head = buf.subarray(0, idx).toString("utf8");
        buf = buf.subarray(idx + 4);
        if (!head.includes("101 Switching Protocols")) {
          reject(new Error(`WS upgrade failed: ${head.split("\r\n")[0]}`));
          sock.destroy();
          return;
        }
        upgraded = true;
        sendJson({ type: "hello", clientId: "mock-express-ws", sandboxReady: true });
        resolve({
          close: () => {
            try {
              sock.write(makeMaskedClientWsFrame(0x08, Buffer.alloc(0)));
              sock.end();
            } catch (_) {}
          }
        });
      }

      while (buf.length >= 2) {
        const b0 = buf[0];
        const b1 = buf[1];
        const opcode = b0 & 0x0f;
        let len = b1 & 0x7f;
        let offset = 2;
        if (len === 126) {
          if (buf.length < 4) return;
          len = buf.readUInt16BE(2);
          offset = 4;
        } else if (len === 127) {
          if (buf.length < 10) return;
          len = Number(buf.readBigUInt64BE(2));
          offset = 10;
        }
        if (buf.length < offset + len) return;
        const payload = buf.subarray(offset, offset + len);
        buf = buf.subarray(offset + len);

        if (opcode === 0x09) {
          sock.write(makeMaskedClientWsFrame(0x0a, payload));
        } else if (opcode === 0x01) {
          const msg = JSON.parse(payload.toString("utf8"));
          if (msg.type === "command" && msg.command) {
            const reply = await onCommand(msg.command);
            sendJson({ type: "result", id: msg.command.id, ok: true, result: reply });
          }
        }
      }
    });

    sock.on("error", reject);
  });
}

function rawHttpRequest(isHttps, options, bodyStr = null) {
  const mod = isHttps ? https : http;
  return new Promise((resolve, reject) => {
    const req = mod.request(
      { ...options, rejectUnauthorized: false },
      (res) => {
        const chunks = [];
        res.on("data", (c) => chunks.push(c));
        res.on("end", () => {
          resolve({
            statusCode: res.statusCode,
            headers: res.headers,
            body: Buffer.concat(chunks).toString("utf8")
          });
        });
      }
    );
    req.on("error", reject);
    if (bodyStr) req.write(bodyStr);
    req.end();
  });
}

async function testMcpStdio() {
  const serverPath = path.join(__dirname, "server.js");
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [serverPath], {
      stdio: ["pipe", "pipe", "pipe"]
    });

    const responses = [];
    let outBuf = Buffer.alloc(0);

    function sendLsp(obj) {
      const s = JSON.stringify(obj);
      child.stdin.write(`Content-Length: ${Buffer.byteLength(s, "utf8")}\r\n\r\n${s}`);
    }

    child.stdout.on("data", (chunk) => {
      outBuf = Buffer.concat([outBuf, chunk]);
      while (true) {
        const sep = outBuf.indexOf("\r\n\r\n");
        if (sep < 0) break;
        const header = outBuf.subarray(0, sep).toString("utf8");
        const m = header.match(/Content-Length:\s*(\d+)/i);
        if (!m) break;
        const len = Number(m[1]);
        if (outBuf.length < sep + 4 + len) break;
        const body = outBuf.subarray(sep + 4, sep + 4 + len).toString("utf8");
        outBuf = outBuf.subarray(sep + 4 + len);
        responses.push(JSON.parse(body));

        if (responses.length === 1) {
          sendLsp({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
        } else if (responses.length === 2) {
          sendLsp({
            jsonrpc: "2.0",
            id: 3,
            method: "tools/call",
            params: {
              name: "express_browser_brief",
              arguments: {
                templateQuery: "春の新作コスメ SNSバナー",
                resizeTarget: "1080x1080 Instagram",
                aiActions: ["背景削除", "生成塗りつぶし"]
              }
            }
          });
        } else if (responses.length === 3) {
          child.kill();
          resolve(responses);
        }
      }
    });

    child.on("error", reject);
    sendLsp({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
    setTimeout(() => {
      child.kill();
      reject(new Error("MCP stdio test timed out"));
    }, 8000).unref();
  });
}

async function run() {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "agy-express-e2e-"));
  try {
    // 1. SSL Generation Test
    const certDir = path.join(tmpDir, "certs");
    const ssl = ensureLocalhostSsl({
      certDir,
      registerPreferences: false,
      installTrustStore: false,
      forceRegenerate: true
    });
    assert.strictEqual(ssl.ok, true, "SSL generation should succeed");
    assert.ok(fs.existsSync(ssl.certificatePath), "Leaf+CA fullchain PEM must exist");
    assert.ok(fs.existsSync(ssl.keyPath), "Private key PEM must exist");
    assert.ok(ssl.daysLeft <= 398 && ssl.daysLeft >= 390, `Leaf daysLeft (${ssl.daysLeft}) must obey 398-day TLS limit`);
    console.log("[PASS 1/5] SSL SAN localhost generation & 397-day lifetime check");

    // 2. Start Bridge Daemon on ephemeral ports
    const workerToken = crypto.randomBytes(16).toString("hex");
    const controlToken = crypto.randomBytes(16).toString("hex");
    const srv = await startBridgeServers({
      certPath: ssl.certificatePath,
      keyPath: ssl.keyPath,
      workerPort: 0,
      controlPort: 0,
      workerToken,
      controlToken
    });

    const sessionFile = path.join(tmpDir, "session.json");
    fs.writeFileSync(
      sessionFile,
      JSON.stringify({
        runtimeDir: tmpDir,
        addonPort: 5241,
        workerPort: srv.workerPort,
        controlPort: srv.controlPort,
        workerToken,
        controlToken,
        certPath: ssl.certificatePath,
        keyPath: ssl.keyPath
      }),
      "utf8"
    );

    // Security Gate Checks
    const csrfRes = await rawHttpRequest(false, {
      hostname: "127.0.0.1",
      port: srv.controlPort,
      path: "/status",
      method: "GET",
      headers: {
        Origin: "https://evil.example.com",
        "X-AGY-Control-Token": controlToken
      }
    });
    assert.strictEqual(csrfRes.statusCode, 403, "Control plane must block browser Origin headers");

    const badCtrlAuth = await rawHttpRequest(false, {
      hostname: "127.0.0.1",
      port: srv.controlPort,
      path: "/status",
      method: "GET",
      headers: { "X-AGY-Control-Token": "wrong-token" }
    });
    assert.strictEqual(badCtrlAuth.statusCode, 401, "Control plane must reject invalid control token");

    const preflightRes = await rawHttpRequest(true, {
      hostname: "localhost",
      port: srv.workerPort,
      path: "/api/poll",
      method: "OPTIONS"
    });
    assert.strictEqual(preflightRes.statusCode, 204);
    assert.strictEqual(preflightRes.headers["access-control-allow-private-network"], "true");
    assert.strictEqual(preflightRes.headers["cross-origin-resource-policy"], "cross-origin");
    console.log("[PASS 2/5] Dual-port security gates (CSRF block, auth tokens, COEP & Chrome LNA headers)");

    // 3. WebSocket (wss://) Roundtrip + Large Binary Rendition (>150KB 64-bit WS frame)
    const samplePngBytes = Buffer.concat([
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
      crypto.randomBytes(160 * 1024)
    ]);
    const inputImgPath = path.join(tmpDir, "banana_input.png");
    fs.writeFileSync(inputImgPath, samplePngBytes);

    const mockWs = await connectMockWssAddon(srv.workerPort, workerToken, async (cmd) => {
      if (cmd.action === "inspect_scene") {
        return {
          ok: true,
          pagesCount: 1,
          page: { id: "page-1", width: 1080, height: 1080 },
          totalNodes: 4,
          textNodes: [{ textIndex: 0, id: "txt-1", text: "SUMMER SALE", hasUnavailableFonts: true }]
        };
      }
      if (cmd.action === "update_text") {
        return {
          ok: true,
          updatedCount: cmd.params.updates.length,
          updated: cmd.params.updates.map((u) => ({ id: "txt-1", text: u.text }))
        };
      }
      if (cmd.action === "place_media") {
        const decoded = Buffer.from(cmd.params.base64Data, "base64");
        assert.strictEqual(decoded.length, samplePngBytes.length, "Media bytes must arrive intact");
        return { ok: true, placedVia: "documentSandbox", node: { id: "img-1" } };
      }
      if (cmd.action === "export_rendition") {
        return {
          ok: true,
          count: 1,
          files: [
            {
              index: 0,
              mimeType: "image/png",
              sizeBytes: samplePngBytes.length,
              base64: samplePngBytes.toString("base64")
            }
          ]
        };
      }
      return { ok: true };
    });

    const st1 = await getBridgeStatus({ runtimeDir: tmpDir });
    assert.strictEqual(st1.workerConnected, true);
    assert.strictEqual(st1.transport, "wss");

    const treeRes = await inspectScene({ maxDepth: 6 }, { runtimeDir: tmpDir });
    assert.strictEqual(treeRes.ok, true);
    assert.strictEqual(treeRes.result.textNodes[0].text, "SUMMER SALE");

    const txtRes = await setText({ textIndex: 0, text: "2026春の新作フェア" }, { runtimeDir: tmpDir });
    assert.strictEqual(txtRes.ok, true);
    assert.strictEqual(txtRes.result.updated[0].text, "2026春の新作フェア");

    const mediaRes = await placeMedia({ filePath: inputImgPath, x: 50, y: 100, width: 800 }, { runtimeDir: tmpDir });
    assert.strictEqual(mediaRes.ok, true);
    assert.strictEqual(mediaRes.result.node.id, "img-1");

    const outExportPath = path.join(tmpDir, "exported_canvas.png");
    const expRes = await exportRendition({ outputPath: outExportPath, format: "png" }, { runtimeDir: tmpDir });
    assert.strictEqual(expRes.ok, true);
    assert.strictEqual(fs.readFileSync(outExportPath).equals(samplePngBytes), true, "Exported PNG bytes must match");
    console.log("[PASS 3/5] WSS full roundtrip (inspect, JP text update, 160KB media placement & rendition export)");

    // 4. HTTPS Long-Poll Fallback Roundtrip
    mockWs.close();
    await new Promise((r) => setTimeout(r, 150));

    let pollRunning = true;
    const pollLoop = (async () => {
      while (pollRunning) {
        const pollResp = await rawHttpRequest(
          true,
          {
            hostname: "localhost",
            port: srv.workerPort,
            path: "/api/poll",
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-AGY-Bridge-Token": workerToken
            }
          },
          JSON.stringify({ clientId: "mock-poll-client", sandboxReady: true })
        );
        if (!pollRunning) break;
        const parsed = JSON.parse(pollResp.body);
        if (parsed && parsed.command) {
          await rawHttpRequest(
            true,
            {
              hostname: "localhost",
              port: srv.workerPort,
              path: "/api/result",
              method: "POST",
              headers: {
                "Content-Type": "application/json",
                "X-AGY-Bridge-Token": workerToken
              }
            },
            JSON.stringify({
              id: parsed.command.id,
              ok: true,
              result: { ok: true, updatedCount: 1, transportUsed: "https-poll" }
            })
          );
        }
      }
    })();

    await new Promise((r) => setTimeout(r, 150));
    const pollCmdRes = await setText({ textIndex: 0, text: "HTTPSフォールバック成功" }, { runtimeDir: tmpDir });
    assert.strictEqual(pollCmdRes.ok, true);
    assert.strictEqual(pollCmdRes.result.transportUsed, "https-poll");
    pollRunning = false;
    await srv.stopServers();
    await pollLoop.catch(() => {});
    console.log("[PASS 4/5] HTTPS Long-Poll automatic fallback roundtrip");

    // 5. MCP Stdio JSON-RPC 2.0 Test
    const mcpResponses = await testMcpStdio();
    assert.strictEqual(mcpResponses[0].result.serverInfo.name, "adobe-express-mcp");
    assert.strictEqual(mcpResponses[1].result.tools.length, 9);
    const briefContent = JSON.parse(mcpResponses[2].result.content[0].text);
    assert.strictEqual(briefContent.ok, true);
    assert.ok(briefContent.briefMarkdown.includes("春の新作コスメ SNSバナー"));
    console.log("[PASS 5/5] MCP stdio JSON-RPC 2.0 (initialize, tools/list, tools/call)");

    console.log("\nALL 5/5 E2E TESTS PASSED.");
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

run().catch((err) => {
  console.error("E2E TEST FAILED:", err);
  process.exit(1);
});

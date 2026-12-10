/**
 * Dual-Stack Loopback Preload for @adobe/ccweb-add-on-scripts (:5241)
 * Ensures `server.listen(port, "localhost")` binds to both IPv6 (`::1`) and IPv4 (`127.0.0.1`)
 * on Windows/macOS/Linux while strictly rejecting non-loopback TCP connections,
 * and logs incoming HTTPS requests for deterministic sideload diagnostics.
 */
"use strict";

const net = require("net");
const https = require("https");

function isLoopbackAddress(addr) {
  if (!addr) return false;
  return addr === "127.0.0.1" || addr === "::1" || addr === "::ffff:127.0.0.1";
}

const origListen = net.Server.prototype.listen;
net.Server.prototype.listen = function patchedListen(...args) {
  if (
    args.length >= 2 &&
    (typeof args[0] === "number" || /^\d+$/.test(String(args[0]))) &&
    String(args[1]).toLowerCase() === "localhost"
  ) {
    const port = Number(args[0]);
    const cb = typeof args[2] === "function" ? args[2] : undefined;

    this.on("connection", (sock) => {
      if (!isLoopbackAddress(sock.remoteAddress)) {
        sock.destroy();
      }
    });

    const opts = { port, host: "::", ipv6Only: false };
    return cb ? origListen.call(this, opts, cb) : origListen.call(this, opts);
  }
  return origListen.apply(this, args);
};

const origCreateServer = https.createServer;
https.createServer = function patchedHttpsCreateServer(...args) {
  const srv = origCreateServer.apply(this, args);
  srv.on("request", (req) => {
    const origin = req.headers.origin || "-";
    const pna = req.headers["access-control-request-private-network"] || "-";
    console.log(
      `[addon-https] ${new Date().toISOString()} ${req.method} ${req.url} from=${req.socket.remoteAddress} origin=${origin} pna=${pna}`
    );
  });
  srv.on("tlsClientError", (err, tlsSocket) => {
    console.log(
      `[addon-tls-error] ${new Date().toISOString()} from=${tlsSocket && tlsSocket.remoteAddress} err=${err && err.message}`
    );
  });
  return srv;
};

import asyncio
import base64
import json
import os
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
import websockets

EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

AUDIT_JS = r"""
(() => {
  const vw = document.documentElement.clientWidth;
  const sw = document.documentElement.scrollWidth;
  const sh = document.documentElement.scrollHeight;

  const imgs = Array.from(document.images).map(img => {
    const r = img.getBoundingClientRect();
    const natRatio = img.naturalHeight ? img.naturalWidth / img.naturalHeight : 0;
    const renRatio = r.height ? r.width / r.height : 0;
    const objFit = getComputedStyle(img).objectFit;
    return {
      src: img.getAttribute('src'),
      complete: img.complete,
      natW: img.naturalWidth,
      natH: img.naturalHeight,
      renW: Math.round(r.width),
      renH: Math.round(r.height),
      objFit,
      natRatio: Number(natRatio.toFixed(4)),
      renRatio: Number(renRatio.toFixed(4)),
      ratioDiff: natRatio && renRatio ? Number(Math.abs(natRatio - renRatio).toFixed(4)) : 0
    };
  });

  const brokenImgs = imgs.filter(i => !i.complete || i.natW === 0);
  const flyerImgs = imgs.filter(i => /vol_?\d/i.test(i.src || ''));
  const croppedFlyers = flyerImgs.filter(i => i.ratioDiff > 0.03);

  // Check border-radius > 2px
  const roundedEls = [];
  document.querySelectorAll('*').forEach(el => {
    const st = getComputedStyle(el);
    const brs = [st.borderTopLeftRadius, st.borderTopRightRadius, st.borderBottomRightRadius, st.borderBottomLeftRadius];
    if (brs.some(v => parseFloat(v) > 2)) {
      roundedEls.push({ tag: el.tagName, cls: el.className, br: brs.join(' ') });
    }
  });

  // Check inline SVGs
  const inlineSvgs = document.querySelectorAll('svg').length;

  // Check typography jump ratio
  const h1 = document.querySelector('h1');
  const bodySt = getComputedStyle(document.body);
  const h1St = h1 ? getComputedStyle(h1) : null;
  const h1Px = h1St ? parseFloat(h1St.fontSize) : 0;
  const bodyPx = parseFloat(bodySt.fontSize) || 14;
  // Also find largest visible display text (for vertical-rl layouts with large numerals)
  let maxTextPx = h1Px;
  let maxTextEl = h1 ? h1.className : '';
  document.querySelectorAll('h1, h2, h3, p, span').forEach(el => {
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (fs > maxTextPx && el.getBoundingClientRect().width > 0 && el.innerText.trim().length > 0) {
      maxTextPx = fs;
      maxTextEl = `${el.tagName}.${el.className}: "${el.innerText.trim().slice(0,20)}"`;
    }
  });

  // Check Japanese single-character orphan lines inside visible text blocks (headings & paragraphs)
  const orphans = [];
  const cjkRe = /[\u3040-\u30ff\u4e00-\u9faf]/;
  document.querySelectorAll('h1, h2, h3, p, dd, li').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (getComputedStyle(el).writingMode.includes('vertical')) return;
    // Inspect direct text nodes using Range.getClientRects
    el.childNodes.forEach(node => {
      if (node.nodeType !== Node.TEXT_NODE) return;
      const txt = node.nodeValue || '';
      if (!txt.trim() || !cjkRe.test(txt)) return;
      const range = document.createRange();
      range.selectNodeContents(node);
      const rects = Array.from(range.getClientRects()).filter(rc => rc.width > 1 && rc.height > 1);
      if (rects.length < 2) return;
      const lines = [];
      rects.forEach(rc => {
        const last = lines[lines.length - 1];
        if (!last || Math.abs(rc.top - last.top) > rc.height * 0.45) {
          lines.push({ top: rc.top, width: rc.width, height: rc.height });
        } else {
          last.width += rc.width;
        }
      });
      if (lines.length >= 2) {
        const lastLine = lines[lines.length - 1];
        const fs = parseFloat(getComputedStyle(el).fontSize) || 14;
        if (lastLine.width <= fs * 1.45) {
          orphans.push({ tag: el.tagName, cls: el.className, text: txt.trim().slice(0, 40), lastLineW: Math.round(lastLine.width), fs });
        }
      }
    });
  });

  // Check WCAG contrast on key selectors
  function parseRgb(str) {
    const m = (str || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] !== undefined ? Number(m[4]) : 1];
  }
  function lum([r, g, b]) {
    const c = [r, g, b].map(v => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function effBg(el) {
    let cur = el;
    while (cur && cur !== document.documentElement) {
      const rgb = parseRgb(getComputedStyle(cur).backgroundColor);
      if (rgb && rgb[3] > 0.85) return rgb;
      cur = cur.parentElement;
    }
    return parseRgb(getComputedStyle(document.body).backgroundColor) || [255, 255, 255, 1];
  }
  function contrastRatio(el) {
    const fg = parseRgb(getComputedStyle(el).color);
    const bg = effBg(el);
    if (!fg || !bg) return null;
    const l1 = lum(fg), l2 = lum(bg);
    return Number(((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)).toFixed(2));
  }

  const bodyContrast = contrastRatio(document.body);
  const h1Contrast = h1 ? contrastRatio(h1) : null;
  const mutedSample = document.querySelector('.kicker, .hero-lead-small, .spec-desc, .next-prose, .next-copy');
  const mutedContrast = mutedSample ? contrastRatio(mutedSample) : null;

  // Check palt + negative letter-spacing on bold JP
  const boldPaltIssues = [];
  document.querySelectorAll('*').forEach(el => {
    const st = getComputedStyle(el);
    const fw = parseInt(st.fontWeight || '400', 10);
    const ffs = st.fontFeatureSettings || '';
    const ls = parseFloat(st.letterSpacing) || 0;
    if (fw >= 800 && ffs.includes('palt') && ls < -0.5 && /[\u3040-\u9faf]/.test(el.textContent || '')) {
      boldPaltIssues.push({ tag: el.tagName, cls: el.className, fw, ffs, ls });
    }
  });

  // Check all 11 sponsors present
  const sponsorKeywords = ['飯田信用金庫', '飯田まちづくりカンパニー', '飯田まちづくり電力', '木下建設', '神稲建設', '長野県信用組合', 'ホンカ・ジャパン', '三六組', '南信州新聞社', '吉川建設', '八十二長野銀行'];
  const bodyText = document.body.innerText;
  const missingSponsors = sponsorKeywords.filter(k => !bodyText.includes(k));
  // Check rendered uppercase CVN occurrences (including CSS text-transform: uppercase!)
  const uppercaseCvnMatches = bodyText.match(/CVN/g) || [];
  const uppercaseCvnCount = uppercaseCvnMatches.length;

  return {
    vw, sw, sh,
    overflowPx: Math.max(0, sw - vw),
    h1Px, maxTextPx, maxTextEl, bodyPx,
    h1JumpRatio: Number((h1Px / bodyPx).toFixed(2)),
    maxJumpRatio: Number((maxTextPx / bodyPx).toFixed(2)),
    h1Font: h1St ? h1St.fontFamily : '',
    bodyFont: bodySt.fontFamily,
    totalImgs: imgs.length,
    brokenImgCount: brokenImgs.length,
    brokenImgs,
    flyerCount: flyerImgs.length,
    croppedFlyerCount: croppedFlyers.length,
    croppedFlyers,
    flyerRatios: flyerImgs.map(f => ({ src: f.src, natRatio: f.natRatio, renRatio: f.renRatio, diff: f.ratioDiff, renW: f.renW, renH: f.renH })),
    roundedCount: roundedEls.length,
    roundedEls: roundedEls.slice(0, 5),
    inlineSvgCount: inlineSvgs,
    orphanCount: orphans.length,
    orphans: orphans.slice(0, 10),
    boldPaltIssues,
    missingSponsors,
    uppercaseCvnCount,
    contrast: { body: bodyContrast, h1: h1Contrast, muted: mutedContrast },
    fontsLoaded: Array.from(document.fonts || []).filter(f => f.status === 'loaded').map(f => f.family + ':' + f.weight).slice(0, 20),
  };
})();
"""


async def cdp_call(ws, method, params=None, msg_id=1):
    await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        data = json.loads(await ws.recv())
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(f"CDP {method}: {data['error']}")
            return data.get("result", {})


def find_browser():
    for p in EDGE_PATHS:
        if os.path.exists(p):
            return p
    raise RuntimeError("No Edge/Chrome found")


async def run_all():
    scratch = Path(r"C:\Users\nobuy\.gemini\antigravity\brain\8a00571a-3597-4a5a-83e7-68072674b018\scratch")
    art = Path(r"C:\Users\nobuy\.gemini\antigravity\brain\8a00571a-3597-4a5a-83e7-68072674b018")
    candidates = [
        ("a", "candidate_a_nocturne.html"),
        ("b", "candidate_b_playbill.html"),
        ("c", "candidate_c_swiss.html"),
    ]

    browser = find_browser()
    profile_dir = tempfile.mkdtemp(prefix="cvn_mock_cdp_")
    port = 9337
    proc = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1440,960",
            "--lang=ja-JP",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    report = {}
    try:
        page_ws = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                    tabs = [t for t in json.loads(r.read().decode("utf-8")) if t.get("type") == "page"]
                    if tabs:
                        page_ws = tabs[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.25)
        if not page_ws:
            raise RuntimeError("Cannot connect to Edge CDP")

        c = 0
        def nid():
            nonlocal c
            c += 1
            return c

        async with websockets.connect(page_ws, max_size=80 * 1024 * 1024) as ws:
            await cdp_call(ws, "Page.enable", {}, nid())
            await cdp_call(ws, "Runtime.enable", {}, nid())

            for key, fname in candidates:
                url = (scratch / fname).resolve().as_uri()
                # 1. Desktop 1440x960 hero + full + audit
                await cdp_call(ws, "Emulation.setDeviceMetricsOverride", {
                    "width": 1440, "height": 960, "deviceScaleFactor": 1, "mobile": False
                }, nid())
                await cdp_call(ws, "Page.navigate", {"url": url}, nid())
                await asyncio.sleep(1.5)
                await cdp_call(ws, "Runtime.evaluate", {
                    "expression": """new Promise(async r => {
                      if (document.readyState !== 'complete') await new Promise(ok => window.addEventListener('load', ok, {once:true}));
                      try { await Promise.race([document.fonts.ready, new Promise(ok => setTimeout(ok, 8000))]); } catch(e){}
                      await Promise.all(Array.from(document.images).map(i => i.complete ? 0 : new Promise(ok => { i.onload=ok; i.onerror=ok; })));
                      setTimeout(r, 600);
                    })""",
                    "awaitPromise": True, "returnByValue": True
                }, nid())

                # Hero 1440x960
                hero_shot = await cdp_call(ws, "Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False}, nid())
                hero_out = art / f"candidate_{key}_hero.png"
                hero_out.write_bytes(base64.b64decode(hero_shot["data"]))

                # Full page 1440px
                metrics = await cdp_call(ws, "Page.getLayoutMetrics", {}, nid())
                cs = metrics.get("cssContentSize") or metrics.get("contentSize")
                full_h = min(int(cs["height"]), 9000)
                full_shot = await cdp_call(ws, "Page.captureScreenshot", {
                    "format": "png",
                    "captureBeyondViewport": True,
                    "clip": {"x": 0, "y": 0, "width": 1440, "height": full_h, "scale": 1}
                }, nid())
                full_out = art / f"candidate_{key}_full.png"
                full_out.write_bytes(base64.b64decode(full_shot["data"]))

                # Audit PC DOM
                pc_res = await cdp_call(ws, "Runtime.evaluate", {"expression": AUDIT_JS, "returnByValue": True}, nid())
                pc_audit = pc_res.get("result", {}).get("value", {})

                # 2. Mobile 390x844 overflow check
                await cdp_call(ws, "Emulation.setDeviceMetricsOverride", {
                    "width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True
                }, nid())
                await asyncio.sleep(0.5)
                sp_res = await cdp_call(ws, "Runtime.evaluate", {"expression": AUDIT_JS, "returnByValue": True}, nid())
                sp_audit = sp_res.get("result", {}).get("value", {})

                report[key] = {"file": fname, "hero_png": str(hero_out), "full_png": str(full_out), "pc": pc_audit, "sp": sp_audit}
                print(f"[{key.upper()}] PC ov={pc_audit.get('overflowPx')}px, fullH={full_h}, jump={pc_audit.get('h1JumpRatio')}x (max {pc_audit.get('maxJumpRatio')}x), broken={pc_audit.get('brokenImgCount')}, crop={pc_audit.get('croppedFlyerCount')}, round={pc_audit.get('roundedCount')}, svg={pc_audit.get('inlineSvgCount')}, orphans={pc_audit.get('orphanCount')}, missSp={len(pc_audit.get('missingSponsors', []))}, upperCVN={pc_audit.get('uppercaseCvnCount')}, SP ov={sp_audit.get('overflowPx')}px, SP orphans={sp_audit.get('orphanCount')}")

        (scratch / "dom_audit_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Saved report -> scratch/dom_audit_report.json")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(run_all())

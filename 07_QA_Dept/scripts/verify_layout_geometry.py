#!/usr/bin/env python3
"""
Deterministic Layout, Print, Web & SVG Geometry Verifier (07_QA_Dept)
- Runs headless Microsoft Edge (--headless=new --dump-dom) or static SVG/CSS audits
- Detects page overflow, horizontal scroll, SVG text-to-text BBox collisions,
  out-of-bounds SVG elements, and AI-slop style anti-patterns before qa-verifier.
- Zero external Python dependencies (Python 3.9+ stdlib).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF]"
)
GRADIENT_RE = re.compile(r"(?:linear|radial|conic)-gradient\s*\(", re.IGNORECASE)
SHADOW_RE = re.compile(r"box-shadow\s*:\s*(?!none\b)[^;]+", re.IGNORECASE)
ABS_LOCAL_URL_RE = re.compile(r'(?:src|href)\s*=\s*["\'](?:[A-Za-z]:\\|file:///)', re.IGNORECASE)


def find_edge_or_chrome() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    for cmd in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def static_slop_audit(text: str, mode: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    abs_hits = ABS_LOCAL_URL_RE.findall(text)
    if abs_hits:
        errors.append(f"Hardcoded absolute local path in src/href ({len(abs_hits)} hit(s))")

    if mode == "print":
        if GRADIENT_RE.search(text):
            errors.append("Print Anti-Slop violation: CSS gradient detected")
        if SHADOW_RE.search(text):
            warnings.append("Print Anti-Slop warning: box-shadow detected (prefer 1px border or tint)")
        emojis = EMOJI_RE.findall(text)
        if emojis:
            errors.append(f"Print Anti-Slop violation: emoji detected ({len(emojis)} char(s))")
    elif mode in ("web", "editorial"):
        if re.search(r"linear-gradient\([^)]*(?:#[6789a-f][0-9a-f]{2}[89a-f]|purple|violet|fuchsia|cyan)", text, re.IGNORECASE):
            msg = "Anti-Slop violation: neon purple/cyan gradient pattern detected"
            if mode == "editorial":
                errors.append(msg)
            else:
                warnings.append(msg)
    return errors, warnings


MEASURE_JS = r"""
(function() {
  const result = {
    viewport: { w: window.innerWidth, h: window.innerHeight },
    docScroll: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight },
    horizontalOverflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
    pageOverflows: [],
    contentRightOverflows: [],
    svgIssues: [],
    typographyIssues: [],
    footerIssues: [],
    tableIssues: [],
    editorialIssues: [],
    ctaWrapIssues: []
  };

  const pages = document.querySelectorAll('.page, section.page, [data-page]');
  pages.forEach((el, idx) => {
    const ovY = Math.round(el.scrollHeight - el.clientHeight);
    const ovX = Math.round(el.scrollWidth - el.clientWidth);
    if (ovY > 2 || ovX > 2) {
      result.pageOverflows.push({
        pageIndex: idx + 1,
        overflowY: ovY,
        overflowX: ovX,
        clientH: el.clientHeight,
        scrollH: el.scrollHeight
      });
    }

    // Detect child blocks (e.g. nowrap .header-right) bleeding past page content right margin
    const pRect = el.getBoundingClientRect();
    if (pRect.width > 0 && pRect.height > 0) {
      const cs = window.getComputedStyle(el);
      const padLeft = parseFloat(cs.paddingLeft) || 0;
      const padRight = parseFloat(cs.paddingRight) || 0;
      const contentRight = pRect.right - padRight;
      let worstBleed = null;

      if (padRight >= 12) {
        const blocks = el.querySelectorAll(
          'header, .header, [class*="header"], table, .data-table, footer, .footer, [class*="box"], [class*="right"]'
        );
        blocks.forEach((bEl) => {
          if (bEl.closest('.cover, .hero, .full-bleed, [class*="bleed"], svg')) return;
          const bRect = bEl.getBoundingClientRect();
          if (bRect.width <= 0 || bRect.height <= 0) return;
          // Skip intentional full-bleed banners spanning edge-to-edge across the page
          if (
            bRect.left <= pRect.left + Math.max(4, padLeft * 0.25) &&
            bRect.right >= pRect.right - Math.max(4, padRight * 0.25)
          ) {
            return;
          }
          let maxTextRight = 0;
          const tw = document.createTreeWalker(bEl, NodeFilter.SHOW_TEXT, null);
          const rg = document.createRange();
          let tn;
          while ((tn = tw.nextNode())) {
            if (!(tn.nodeValue || '').trim()) continue;
            rg.selectNodeContents(tn);
            const tr = rg.getBoundingClientRect();
            if (tr.width > 0 && tr.right > maxTextRight) maxTextRight = tr.right;
          }
          const effRight = maxTextRight > 0 ? maxTextRight : bRect.right;
          const bleedPx = Math.round(effRight - contentRight);
          if (bleedPx > 4 && (!worstBleed || bleedPx > worstBleed.bleedPx)) {
            const cls = typeof bEl.className === 'string' && bEl.className.trim() ? '.' + bEl.className.trim().split(/\s+/)[0] : '';
            worstBleed = {
              pageIndex: idx + 1,
              tag: bEl.tagName.toLowerCase() + cls,
              bleedPx: bleedPx,
              sample: (bEl.textContent || '').replace(/\s+/g, ' ').trim().slice(-28)
            };
          }
        });
      }

      const headers = el.querySelectorAll('header, .header, [class*="header"]');
      headers.forEach((hEl) => {
        if (hEl.closest('.cover, .hero, .full-bleed, [class*="bleed"], svg')) return;
        const hOvX = Math.round(hEl.scrollWidth - hEl.clientWidth);
        if (hOvX > 3 && (!worstBleed || hOvX > worstBleed.bleedPx)) {
          const cls = typeof hEl.className === 'string' && hEl.className.trim() ? '.' + hEl.className.trim().split(/\s+/)[0] : '';
          worstBleed = {
            pageIndex: idx + 1,
            tag: hEl.tagName.toLowerCase() + cls,
            bleedPx: hOvX,
            sample: (hEl.textContent || '').replace(/\s+/g, ' ').trim().slice(-28)
          };
        }
      });

      if (worstBleed) {
        result.contentRightOverflows.push(worstBleed);
      }
    }
  });

  const svgs = document.querySelectorAll('svg');
  svgs.forEach((svg, sIdx) => {
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const vbW = vb && vb.width ? vb.width : svg.getBoundingClientRect().width;
    const vbH = vb && vb.height ? vb.height : svg.getBoundingClientRect().height;
    const texts = Array.from(svg.querySelectorAll('text'));
    const boxes = [];
    texts.forEach((t) => {
      try {
        const b = t.getBBox();
        if (b.width <= 0 || b.height <= 0) return;
        const label = (t.textContent || '').trim().slice(0, 32);
        if (vbW > 0 && vbH > 0) {
          if (b.x < -1 || b.y < -1 || b.x + b.width > vbW + 1 || b.y + b.height > vbH + 1) {
            result.svgIssues.push({
              svgIndex: sIdx,
              type: 'out_of_bounds',
              label,
              box: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) },
              viewBox: { w: Math.round(vbW), h: Math.round(vbH) }
            });
          }
        }
        boxes.push({ label, b });
      } catch (e) {}
    });
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i].b;
        const b = boxes[j].b;
        const interX = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
        const interY = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
        if (interX > 2 && interY > 2) {
          result.svgIssues.push({
            svgIndex: sIdx,
            type: 'text_collision',
            labels: [boxes[i].label, boxes[j].label],
            overlapPx: { x: Math.round(interX), y: Math.round(interY) }
          });
        }
      }
    }
  });

  // Visual line-wrap measurement for print headings & 1-char paragraph widows (e.g. "す。")
  function measureRenderedLines(el) {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    const range = document.createRange();
    const lines = [];
    let curTop = null;
    let curTol = 6;
    let curChars = '';
    let node;
    while ((node = walker.nextNode())) {
      const val = node.nodeValue || '';
      for (let i = 0; i < val.length; i++) {
        const ch = val[i];
        if (/\s/.test(ch)) continue;
        range.setStart(node, i);
        range.setEnd(node, i + 1);
        const r = range.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        if (curTop === null || Math.abs(r.top - curTop) > curTol) {
          if (curChars) lines.push(curChars);
          curTop = r.top;
          curTol = Math.max(5, r.height * 0.55);
          curChars = ch;
        } else {
          curChars += ch;
        }
      }
    }
    if (curChars) lines.push(curChars);
    return lines;
  }

  function hasOverlayOrPhotoBg(node) {
    let cur = node;
    for (let depth = 0; cur && cur !== document.body && depth < 4; depth++) {
      if (cur.matches && cur.matches('.hero, .cover, .on-photo, [class*="overlay"], [class*="hero"], [class*="cover"], [class*="on-photo"]')) {
        return true;
      }
      try {
        const bg = window.getComputedStyle(cur).backgroundImage || '';
        if (bg && bg !== 'none' && bg.indexOf('url(') !== -1) return true;
      } catch (e) {}
      cur = cur.parentElement;
    }
    return false;
  }

  const typoTargets = document.querySelectorAll('h1, h2, h3, .chap-header, p, li');
  typoTargets.forEach((el) => {
    if (el.querySelector('br') || el.closest('svg, code, pre')) return;
    const rawTxt = (el.textContent || '').replace(/\s+/g, '');
    if (rawTxt.length < 4 || rawTxt.length > 600) return;
    const tag = el.tagName.toLowerCase();
    const isHeading = tag === 'h1' || tag === 'h2' || tag === 'h3' || el.classList.contains('chap-header');
    if (!isHeading && rawTxt.length < 16) return;
    const lines = measureRenderedLines(el);
    if (lines.length < 2) return;
    const lastLine = lines[lines.length - 1];
    if (isHeading) {
      const onOverlay = hasOverlayOrPhotoBg(el);
      if (el.classList.contains('chap-header') || onOverlay || lastLine.length <= 3) {
        result.typographyIssues.push({
          type: onOverlay ? 'overlay_heading_wrap' : 'heading_runt_wrap',
          severity: (el.classList.contains('chap-header') || onOverlay || lastLine.length <= 2) ? 'error' : 'warn',
          tag: el.classList.contains('chap-header') ? tag + '.chap-header' : (onOverlay ? tag + '[overlay]' : tag),
          lineCount: lines.length,
          lastLine: lastLine,
          sample: rawTxt.slice(0, 32)
        });
      }
    } else if (/^.[。、．，）)」』】\]｝}]?$/u.test(lastLine)) {
      result.typographyIssues.push({
        type: 'widow_1char',
        severity: 'error',
        tag: tag,
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt.slice(-22)
      });
    }
  });

  // Table header (th) & first-column short label 1-2 char runt wrap check
  const tableLabelCells = document.querySelectorAll('table th, table tr > td:first-child');
  tableLabelCells.forEach((cell) => {
    if (cell.querySelector('br, ul, ol, p, div') || cell.closest('svg, code, pre')) return;
    const rawTxt = (cell.textContent || '').replace(/\s+/g, '');
    const isTh = cell.tagName.toLowerCase() === 'th';
    if (rawTxt.length < 2 || rawTxt.length > (isTh ? 14 : 10)) return;
    const lines = measureRenderedLines(cell);
    if (lines.length < 2) return;
    const lastLine = lines[lines.length - 1];
    if (lastLine.length === 1 || (isTh && lastLine.length <= 2 && rawTxt.length <= 8)) {
      result.typographyIssues.push({
        type: 'table_label_runt_wrap',
        severity: 'error',
        tag: cell.tagName.toLowerCase() + ':first-col',
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt
      });
    }
  });

  // Leaf box / telop / legal / table-cell 1-2 char trailing widow check (e.g. .telop-legal, .se-box)
  const leafBoxTargets = document.querySelectorAll(
    'td, [class*="telop"], [class*="legal"], [class*="box"], [class*="note"], figcaption'
  );
  leafBoxTargets.forEach((el) => {
    if (el.matches('th, tr > td:first-child')) return;
    if (el.querySelector('br, p, div, ul, ol, table, h1, h2, h3, h4') || el.closest('svg, code, pre')) return;
    const rawTxt = (el.textContent || '').replace(/\s+/g, '');
    if (rawTxt.length < 8 || rawTxt.length > 300) return;
    const lines = measureRenderedLines(el);
    if (lines.length < 2) return;
    const lastLine = lines[lines.length - 1];
    const cls = typeof el.className === 'string' ? el.className.trim() : '';
    const tagDesc = el.tagName.toLowerCase() + (cls ? '.' + cls.split(/\s+/)[0] : '');
    const isStrictSlot = /(?:telop|legal|se-box|caption|callout)/i.test(cls);
    if (/^.[。、．，）)」』】\]｝}]?$/u.test(lastLine)) {
      result.typographyIssues.push({
        type: 'widow_1char',
        severity: 'error',
        tag: tagDesc,
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt.slice(-22)
      });
    } else if (
      isStrictSlot &&
      lines.length === 2 &&
      lines[0].length >= 10 &&
      /^.{1,2}[。、．，）)」』】\]｝}]?$/u.test(lastLine)
    ) {
      result.typographyIssues.push({
        type: 'slot_2char_runt_wrap',
        severity: 'error',
        tag: tagDesc,
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt.slice(-22)
      });
    }
  });

  // Cross-page footer consistency check (detects stale titles / entity typos across multi-page print decks)
  if (pages.length >= 2) {
    const normFooters = [];
    pages.forEach((pEl, idx) => {
      const fEl = pEl.querySelector('footer, .footer, .page-footer, [class*="footer"]');
      if (!fEl) return;
      const cleaned = (fEl.textContent || '')
        .replace(/\s+/g, ' ')
        .replace(/(?:Page|P\.?)\s*\d+(?:\s*\/\s*\d+)?/gi, '')
        .replace(/\b\d+\s*\/\s*\d+\b/g, '')
        .replace(/[-—–]\s*\d+\s*[-—–]/g, '')
        .trim();
      if (cleaned.length >= 6) {
        normFooters.push({ page: idx + 1, text: cleaned });
      }
    });
    if (normFooters.length >= 2) {
      const baseText = normFooters[0].text;
      normFooters.slice(1).forEach((item) => {
        // Ignore pure trailing page-number differences
        const a = baseText.replace(/\d+$/g, '').trim();
        const b = item.text.replace(/\d+$/g, '').trim();
        if (a && b && a !== b) {
          result.footerIssues.push({
            pageA: normFooters[0].page,
            pageB: item.page,
            footerA: baseText.slice(0, 60),
            footerB: item.text.slice(0, 60)
          });
        }
      });
    }
  }

  // Table 2D rowspan/colspan matrix integrity & spanned-cell horizontal rule bleed detection
  const tables = document.querySelectorAll('table');
  tables.forEach((tbl, tIdx) => {
    if (tbl.closest('svg')) return;
    const rows = Array.from(tbl.rows || []);
    if (rows.length < 2) return;
    const occ = [];
    const rowLogicalCols = [];
    const spannedCells = [];
    let overlapDetected = false;

    rows.forEach((tr, rIdx) => {
      if (!occ[rIdx]) occ[rIdx] = [];
      let cIdx = 0;
      const cells = Array.from(tr.children).filter((ch) => ch.tagName === 'TD' || ch.tagName === 'TH');
      cells.forEach((cell) => {
        while (occ[rIdx][cIdx]) cIdx++;
        const rs = Math.max(1, parseInt(cell.getAttribute('rowspan') || '1', 10) || 1);
        const cs = Math.max(1, parseInt(cell.getAttribute('colspan') || '1', 10) || 1);
        for (let dr = 0; dr < rs; dr++) {
          const rr = rIdx + dr;
          if (!occ[rr]) occ[rr] = [];
          for (let dc = 0; dc < cs; dc++) {
            const cc = cIdx + dc;
            if (occ[rr][cc] && !overlapDetected) {
              overlapDetected = true;
              result.tableIssues.push({
                tableIndex: tIdx + 1,
                type: 'cell_span_collision',
                row: rr + 1,
                col: cc + 1,
                sample: (cell.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28)
              });
            }
            occ[rr][cc] = cell;
          }
        }
        if (rs >= 2) {
          spannedCells.push({ cell, startRow: rIdx, endRow: rIdx + rs - 1 });
        }
        cIdx += cs;
      });
      // Count highest occupied column index + 1 for this row
      let maxCol = occ[rIdx].length;
      while (maxCol > 0 && !occ[rIdx][maxCol - 1]) maxCol--;
      rowLogicalCols.push({ row: rIdx + 1, cols: maxCol, rawCells: cells.length });
    });

    if (rowLogicalCols.length >= 2) {
      const expectedCols = rowLogicalCols[0].cols;
      if (expectedCols >= 2) {
        const mismatch = rowLogicalCols.find((rc) => rc.cols !== expectedCols);
        if (mismatch) {
          result.tableIssues.push({
            tableIndex: tIdx + 1,
            type: 'column_count_mismatch',
            expectedCols: expectedCols,
            actualCols: mismatch.cols,
            row: mismatch.row
          });
        }
      }
    }

    // Check horizontal divider / rule elements bleeding across spanned cells
    const tblRect = tbl.getBoundingClientRect();
    if (tblRect.width > 0 && tblRect.height > 0 && spannedCells.length > 0) {
      const ruleCandidates = Array.from(
        tbl.parentElement
          ? tbl.parentElement.querySelectorAll('hr, [class*="line"], [class*="rule"], [class*="divider"], [class*="border"]')
          : []
      ).filter((el) => !tbl.contains(el) || el.tagName === 'HR');

      spannedCells.forEach(({ cell, startRow, endRow }) => {
        const cr = cell.getBoundingClientRect();
        if (cr.width < 20 || cr.height < 32) return;
        const innerTop = cr.top + 4;
        const innerBottom = cr.bottom - 4;
        for (const rEl of ruleCandidates) {
          const rr = rEl.getBoundingClientRect();
          if (rr.width <= 0 || rr.height > 6) continue;
          const lineY = rr.top + rr.height * 0.5;
          const overlapW = Math.min(cr.right, rr.right) - Math.max(cr.left, rr.left);
          if (lineY > innerTop && lineY < innerBottom && overlapW >= cr.width * 0.5) {
            result.tableIssues.push({
              tableIndex: tIdx + 1,
              type: 'spanned_cell_line_bleed',
              rowRange: (startRow + 1) + '-' + (endRow + 1),
              lineY: Math.round(lineY),
              sample: (cell.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28)
            });
            break;
          }
        }
      });
    }
  });

  // CSS Grid / positioned timetable span horizontal rule bleed detection
  const spanBlocks = document.querySelectorAll('[data-rowspan], [class*="span-"], [style*="grid-row"]');
  if (spanBlocks.length > 0) {
    const allHorizLines = Array.from(
      document.querySelectorAll('hr, [class*="hour-line"], [class*="time-line"], [class*="grid-line"], [class*="divider"]')
    );
    spanBlocks.forEach((sb) => {
      if (sb.tagName === 'TD' || sb.tagName === 'TH' || sb.closest('svg')) return;
      const sr = sb.getBoundingClientRect();
      if (sr.width < 24 || sr.height < 48) return;
      const sbZ = parseInt(window.getComputedStyle(sb).zIndex || '0', 10) || 0;
      const sbBg = window.getComputedStyle(sb).backgroundColor || '';
      const hasOpaqueBg = sbBg && sbBg !== 'transparent' && !/rgba\([^)]*,\s*0(?:\.0+)?\s*\)/.test(sbBg);
      for (const hl of allHorizLines) {
        if (sb.contains(hl)) continue;
        const hr = hl.getBoundingClientRect();
        const hlCs = window.getComputedStyle(hl);
        const bTop = parseFloat(hlCs.borderTopWidth) || 0;
        const bBot = parseFloat(hlCs.borderBottomWidth) || 0;
        const isThinLine = hr.height <= 6 || (bTop >= 1 && hr.height >= 16) || (bBot >= 1 && hr.height >= 16);
        if (!isThinLine || hr.width < sr.width * 0.5) continue;
        const lineY = hr.height <= 6 ? hr.top + hr.height * 0.5 : (bTop >= 1 ? hr.top : hr.bottom);
        const overlapW = Math.min(sr.right, hr.right) - Math.max(sr.left, hr.left);
        if (lineY > sr.top + 5 && lineY < sr.bottom - 5 && overlapW >= sr.width * 0.5) {
          const hlZ = parseInt(hlCs.zIndex || '0', 10) || 0;
          const bleedsOver = !hasOpaqueBg || hlZ > sbZ || (hlZ === sbZ && Boolean(sb.compareDocumentPosition(hl) & Node.DOCUMENT_POSITION_FOLLOWING));
          if (bleedsOver) {
            result.tableIssues.push({
              tableIndex: 0,
              type: 'spanned_cell_line_bleed',
              rowRange: 'grid-span',
              lineY: Math.round(lineY),
              sample: (sb.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28)
            });
            break;
          }
        }
      }
    });
  }

  // Editorial & Anti-Slop quantitative geometry checks (jump ratio, uniform bordered cards, image aspect/slit)
  let maxHeadingPx = 0;
  const bodySizes = [];
  document.querySelectorAll('h1, h2, .hero-title, [class*="display"], [class*="hero"]').forEach((h) => {
    if (h.closest('svg')) return;
    const txt = (h.textContent || '').trim();
    if (!txt) return;
    const fs = parseFloat(window.getComputedStyle(h).fontSize) || 0;
    if (fs > maxHeadingPx) maxHeadingPx = fs;
  });
  document.querySelectorAll('p, li').forEach((p) => {
    if (p.closest('svg, header, footer, nav')) return;
    const txt = (p.textContent || '').replace(/\s+/g, '');
    if (txt.length < 12) return;
    const fs = parseFloat(window.getComputedStyle(p).fontSize) || 0;
    if (fs > 0) bodySizes.push(fs);
  });
  if (maxHeadingPx > 0 && bodySizes.length > 0) {
    bodySizes.sort((a, b) => a - b);
    const medBody = bodySizes[Math.floor(bodySizes.length / 2)];
    const jumpRatio = medBody > 0 ? +(maxHeadingPx / medBody).toFixed(2) : 0;
    if (jumpRatio > 0 && jumpRatio < 2.5) {
      result.editorialIssues.push({
        type: 'low_jump_ratio',
        jumpRatio: jumpRatio,
        headingPx: Math.round(maxHeadingPx),
        bodyPx: Math.round(medBody)
      });
    }
  }

  // Detect uniform 3+ column bordered rounded card rows
  let uniformCardRows = 0;
  document.querySelectorAll('section, div, ul').forEach((container) => {
    if (container.closest('svg, nav, header, footer')) return;
    const kids = Array.from(container.children).filter((k) => {
      const r = k.getBoundingClientRect();
      return r.width >= 140 && r.height >= 80;
    });
    if (kids.length < 3) return;
    const firstR = kids[0].getBoundingClientRect();
    const sameRow = kids.filter((k) => {
      const r = k.getBoundingClientRect();
      return Math.abs(r.top - firstR.top) <= 8 && Math.abs(r.width - firstR.width) <= 16;
    });
    if (sameRow.length >= 3) {
      const borderedRounded = sameRow.filter((k) => {
        const cs = window.getComputedStyle(k);
        const bw = Math.max(parseFloat(cs.borderTopWidth) || 0, parseFloat(cs.borderLeftWidth) || 0);
        const br = parseFloat(cs.borderTopLeftRadius) || 0;
        const hasShadow = cs.boxShadow && cs.boxShadow !== 'none';
        return (bw >= 1 || hasShadow) && br >= 6;
      });
      if (borderedRounded.length >= 3) {
        uniformCardRows++;
      }
    }
  });
  if (uniformCardRows > 0) {
    result.editorialIssues.push({
      type: 'uniform_bordered_cards',
      count: uniformCardRows
    });
  }

  // Detect image aspect-ratio distortion & <40% narrow vertical slit cropping of landscape photos
  const vw = Math.max(320, window.innerWidth || 1200);
  document.querySelectorAll('img').forEach((img, iIdx) => {
    const nw = img.naturalWidth || 0;
    const nh = img.naturalHeight || 0;
    const r = img.getBoundingClientRect();
    if (nw < 80 || nh < 80 || r.width < 48 || r.height < 48) return;
    const cs = window.getComputedStyle(img);
    const fit = (cs.objectFit || 'fill').toLowerCase();
    const natRatio = nw / nh;
    const renRatio = r.width / r.height;
    if (fit === 'fill' && Math.abs(natRatio - renRatio) / natRatio > 0.15) {
      result.editorialIssues.push({
        type: 'image_aspect_distortion',
        imgIndex: iIdx + 1,
        natural: nw + 'x' + nh,
        rendered: Math.round(r.width) + 'x' + Math.round(r.height)
      });
    }
    if (nw >= 360 && natRatio >= 1.35 && r.width < vw * 0.4 && renRatio <= 0.9) {
      result.editorialIssues.push({
        type: 'photo_narrow_slit_crop',
        imgIndex: iIdx + 1,
        widthPct: Math.round((r.width / vw) * 100),
        natural: nw + 'x' + nh,
        rendered: Math.round(r.width) + 'x' + Math.round(r.height)
      });
    }
  });

  // Responsive CTA button / action link wrap & 1-2 char trailing runt check (e.g. SP 390x844 CTA 1-char overflow)
  const ctaTargets = document.querySelectorAll(
    'button, [role="button"], a.btn, a.cta, a.button, [class*="btn-"], [class*="-btn"], [class*="cta-"], [class*="-cta"], .btn, .cta, .cta-button'
  );
  ctaTargets.forEach((el) => {
    if (el.closest('svg, code, pre') || el.querySelector('br, div, p, ul, ol, table')) return;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;
    const rawTxt = (el.textContent || '').replace(/\s+/g, '');
    if (rawTxt.length < 3 || rawTxt.length > 26) return;
    const lines = measureRenderedLines(el);
    if (lines.length < 2) return;
    const lastLine = lines[lines.length - 1];
    const cls = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : '';
    const tagDesc = el.tagName.toLowerCase() + cls;
    if (/^.{1,2}[。、．，・▶▸→＞>≫!！?？）)」』】\]｝}]?$/u.test(lastLine)) {
      result.ctaWrapIssues.push({
        type: 'cta_runt_wrap',
        tag: tagDesc,
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt
      });
    } else if (vw <= 480 && rawTxt.length <= 18) {
      result.ctaWrapIssues.push({
        type: 'cta_multiline_wrap',
        tag: tagDesc,
        lineCount: lines.length,
        lastLine: lastLine,
        sample: rawTxt
      });
    }
  });

  const pre = document.createElement('script');
  pre.id = '__AGY_GEOMETRY_REPORT__';
  pre.type = 'application/json';
  pre.textContent = JSON.stringify(result);
  document.body.appendChild(pre);
  if (window.parent && window.parent !== window) {
    try { window.parent.postMessage({ __agy_geom__: result }, '*'); } catch (e) {}
  }
})();
"""


def run_browser_measure(browser_bin: str, input_path: Path, width: int, height: int, screenshot_out: Path | None) -> dict[str, Any]:
    raw_text = input_path.read_text(encoding="utf-8", errors="replace")
    is_svg = input_path.suffix.lower() == ".svg"

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / "audit_harness.html"
        base_href = input_path.parent.resolve().as_uri().rstrip("/") + "/"
        if is_svg:
            wrapped = (
                "<!doctype html><html><head><meta charset='utf-8'>"
                f"<base href='{base_href}'><style>body{{margin:0;padding:0;background:#fff;}}</style></head>"
                f"<body>{raw_text}<script>{MEASURE_JS}</script></body></html>"
            )
        else:
            if "<head" in raw_text.lower():
                injected_base = re.sub(
                    r"(<head[^>]*>)",
                    lambda m: f"{m.group(1)}<base href='{base_href}'>",
                    raw_text,
                    count=1,
                    flags=re.IGNORECASE,
                )
            else:
                injected_base = f"<head><base href='{base_href}'></head>" + raw_text
            if "</body>" in injected_base.lower():
                wrapped = re.sub(
                    r"</body>",
                    lambda _: f"<script>{MEASURE_JS}</script></body>",
                    injected_base,
                    count=1,
                    flags=re.IGNORECASE,
                )
            else:
                wrapped = injected_base + f"<script>{MEASURE_JS}</script>"
        tmp_html.write_text(wrapped, encoding="utf-8")
        if width < 600:
            # Windows Edge/Chrome clamps outer --window-size width to >=504px; wrap in an exact-dimension iframe so @media (max-width: 480px) & 390x844 SP rules fire accurately
            outer_html = Path(tmpdir) / "audit_outer_viewport.html"
            outer_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'></head><body style='margin:0;padding:0;overflow:hidden'>"
                "<script>window.addEventListener('message', function(e) {"
                "if (e && e.data && e.data.__agy_geom__) {"
                "var old = document.getElementById('__AGY_GEOMETRY_REPORT__'); if (old) old.remove();"
                "var s = document.createElement('script'); s.id = '__AGY_GEOMETRY_REPORT__'; s.type = 'application/json';"
                "s.textContent = JSON.stringify(e.data.__agy_geom__); document.body.appendChild(s);"
                "}});</script>"
                f"<iframe src='{tmp_html.resolve().as_uri()}' style='width:{width}px;height:{height}px;border:0;display:block'></iframe>"
                "</body></html>",
                encoding="utf-8",
            )
            url = outer_html.resolve().as_uri()
            win_w, win_h = max(800, width + 120), max(1000, height + 160)
        else:
            url = tmp_html.resolve().as_uri()
            win_w, win_h = width, height

        cmd = [
            browser_bin,
            "--headless=new",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--virtual-time-budget=3000",
            f"--window-size={win_w},{win_h}",
            "--dump-dom",
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        m = re.search(r'<script[^>]*id="__AGY_GEOMETRY_REPORT__"[^>]*>(.*?)</script>', proc.stdout, re.DOTALL)
        if not m:
            return {"error": f"Geometry probe not found in DOM (rc={proc.returncode})", "stderr": proc.stderr[:300]}
        report = json.loads(m.group(1))

        if screenshot_out is not None:
            screenshot_out.parent.mkdir(parents=True, exist_ok=True)
            sc_cmd = [
                browser_bin,
                "--headless=new",
                "--disable-gpu-sandbox",
                "--no-first-run",
                "--virtual-time-budget=3000",
                f"--window-size={width},{height}",
                f"--screenshot={str(screenshot_out.resolve())}",
                input_path.resolve().as_uri(),
            ]
            subprocess.run(sc_cmd, capture_output=True, text=True, timeout=30)
            report["screenshot"] = str(screenshot_out.resolve())
        return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify HTML/PDF/SVG layout geometry and anti-slop rules")
    parser.add_argument("--input", required=True, help="Target .html or .svg file")
    parser.add_argument("--mode", choices=["print", "web", "editorial", "diagram"], default="print")
    parser.add_argument("--screenshot", default="", help="Optional PNG path for visual audit")
    args = parser.parse_args()

    target = Path(args.input).expanduser().resolve()
    if not target.exists():
        print(json.dumps({"status": "FAIL", "errors": [f"Input not found: {target}"]}, ensure_ascii=False))
        return 1

    raw_text = target.read_text(encoding="utf-8", errors="replace")
    errors, warnings = static_slop_audit(raw_text, args.mode)

    browser_bin = find_edge_or_chrome()
    measurements: list[dict[str, Any]] = []
    if not browser_bin:
        warnings.append("Headless Edge/Chrome not found; skipped runtime DOM/BBox measurement")
    else:
        if args.mode in ("web", "editorial"):
            viewports = [(1440, 900), (768, 1024), (390, 844)]
        elif args.mode == "diagram":
            viewports = [(1280, 900)]
        else:
            viewports = [(1123, 1587)]  # ~A4 @ 96-135dpi

        for idx, (w, h) in enumerate(viewports):
            sc_path = Path(args.screenshot) if (args.screenshot and idx == 0) else None
            rep = run_browser_measure(browser_bin, target, w, h, sc_path)
            measurements.append(rep)
            if "error" in rep:
                errors.append(rep["error"])
                continue
            if args.mode in ("web", "editorial") and rep.get("horizontalOverflowPx", 0) > 1:
                errors.append(f"Web horizontal overflow at {w}x{h}: +{rep['horizontalOverflowPx']}px")
            if args.mode in ("web", "editorial"):
                for ci in rep.get("ctaWrapIssues", []):
                    if ci["type"] == "cta_runt_wrap":
                        errors.append(
                            f"Responsive CTA button 1-2 char runt wrap at {w}x{h} in <{ci['tag']}> "
                            f"({ci['lineCount']} lines): lastLine='{ci['lastLine']}' ('{ci['sample']}')"
                        )
                    elif ci["type"] == "cta_multiline_wrap":
                        warnings.append(
                            f"Responsive CTA button multi-line wrap at {w}x{h} in <{ci['tag']}> "
                            f"({ci['lineCount']} lines): '{ci['sample']}'"
                        )
            if idx == 0:
                for ti in rep.get("tableIssues", []):
                    if ti["type"] == "cell_span_collision":
                        errors.append(
                            f"Table#{ti['tableIndex']} rowspan/colspan collision at row {ti['row']}, col {ti['col']} ('{ti['sample']}')"
                        )
                    elif ti["type"] == "column_count_mismatch":
                        errors.append(
                            f"Table#{ti['tableIndex']} logical column count mismatch at row {ti['row']}: "
                            f"expected {ti['expectedCols']}, got {ti['actualCols']} (check forgotten/extra <td> under rowspan)"
                        )
                    elif ti["type"] == "spanned_cell_line_bleed":
                        errors.append(
                            f"Spanned cell horizontal line bleed (rows {ti['rowRange']}, y={ti['lineY']}px) across '{ti['sample']}'"
                        )
                for ei in rep.get("editorialIssues", []):
                    if ei["type"] == "image_aspect_distortion":
                        errors.append(
                            f"Image#{ei['imgIndex']} aspect-ratio distortion without object-fit: natural {ei['natural']} vs rendered {ei['rendered']}"
                        )
                    elif ei["type"] == "photo_narrow_slit_crop":
                        msg = (
                            f"Anti-Slop narrow slit photo crop on Image#{ei['imgIndex']}: {ei['widthPct']}% width (<40%) "
                            f"with portrait crop ({ei['rendered']} from landscape {ei['natural']})"
                        )
                        if args.mode == "editorial":
                            errors.append(msg)
                        else:
                            warnings.append(msg)
                    elif ei["type"] == "low_jump_ratio" and args.mode == "editorial":
                        errors.append(
                            f"Editorial Anti-Slop low jump ratio: {ei['jumpRatio']}x (<2.5x; heading={ei['headingPx']}px, body={ei['bodyPx']}px)"
                        )
                    elif ei["type"] == "uniform_bordered_cards":
                        if args.mode == "editorial":
                            errors.append(
                                f"Editorial Anti-Slop uniform 3+ column bordered rounded card grid detected ({ei['count']} row(s))"
                            )
                        elif args.mode == "web" and ei["count"] >= 2:
                            warnings.append(
                                f"Web Anti-Slop warning: {ei['count']} uniform 3+ column bordered card rows detected"
                            )
            for po in rep.get("pageOverflows", []):
                errors.append(
                    f"Print page {po['pageIndex']} overflow: +Y={po['overflowY']}px, +X={po['overflowX']}px"
                )
            for si in rep.get("svgIssues", []):
                if si["type"] == "text_collision":
                    errors.append(f"SVG#{si['svgIndex']} text collision: {si['labels']} ({si['overlapPx']})")
                elif si["type"] == "out_of_bounds":
                    errors.append(f"SVG#{si['svgIndex']} out_of_bounds: '{si['label']}' box={si['box']} viewBox={si['viewBox']}")
            if args.mode == "print":
                for cro in rep.get("contentRightOverflows", []):
                    errors.append(
                        f"Print page {cro['pageIndex']} content-right margin bleed in <{cro['tag']}>: "
                        f"+{cro['bleedPx']}px ('...{cro['sample']}')"
                    )
                for ti in rep.get("typographyIssues", []):
                    if ti["type"] == "widow_1char":
                        errors.append(
                            f"Print 1-char widow line in <{ti['tag']}>: lastLine='{ti['lastLine']}' (...{ti['sample']})"
                        )
                    elif ti["type"] == "table_label_runt_wrap":
                        errors.append(
                            f"Print table label runt wrap in <{ti['tag']}> ({ti['lineCount']} lines): "
                            f"lastLine='{ti['lastLine']}' ('{ti['sample']}')"
                        )
                    elif ti["type"] == "slot_2char_runt_wrap":
                        errors.append(
                            f"Print slot/legal 1-2 char runt wrap in <{ti['tag']}> ({ti['lineCount']} lines): "
                            f"lastLine='{ti['lastLine']}' (...{ti['sample']})"
                        )
                    elif ti["type"] in ("heading_runt_wrap", "overlay_heading_wrap"):
                        msg = (
                            f"Print heading wrap in <{ti['tag']}> ({ti['lineCount']} lines): "
                            f"lastLine='{ti['lastLine']}' ('{ti['sample']}')"
                        )
                        if ti.get("severity") == "error":
                            errors.append(msg)
                        else:
                            warnings.append(msg)
                for fi in rep.get("footerIssues", []):
                    errors.append(
                        f"Print cross-page footer mismatch (Page {fi['pageA']} vs Page {fi['pageB']}): "
                        f"'{fi['footerA']}' != '{fi['footerB']}'"
                    )

    result = {
        "status": "PASS" if not errors else "FAIL",
        "mode": args.mode,
        "input": str(target),
        "errors": errors,
        "warnings": warnings,
        "measurements": measurements,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

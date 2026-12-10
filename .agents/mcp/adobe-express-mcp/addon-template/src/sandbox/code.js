import addOnSandboxSdk from "add-on-sdk-document-sandbox";
import { editor, colorUtils, fonts } from "express-document-sdk";

const { runtime } = addOnSandboxSdk.instance;

const FALLBACK_JP_POSTSCRIPT_FONTS = [
  "SourceHanSansJP-Bold",
  "SourceHanSansJP-Regular",
  "SourceHanSans-Bold",
  "SourceHanSans-Regular",
  "KozGoPr6N-Regular",
  "HiraginoSans-W6",
  "HiraginoSans-W3",
  "SourceSans3-Regular",
  "ArialMT"
];

function safeRead(fn, fallback = null) {
  try {
    const val = fn();
    return val === undefined ? fallback : val;
  } catch (_) {
    return fallback;
  }
}

function serializeRect(rect) {
  if (!rect) return null;
  return {
    x: Math.round(Number(rect.x || 0) * 100) / 100,
    y: Math.round(Number(rect.y || 0) * 100) / 100,
    width: Math.round(Number(rect.width || 0) * 100) / 100,
    height: Math.round(Number(rect.height || 0) * 100) / 100
  };
}

function getChildrenArray(node) {
  const iter = safeRead(() => node.allChildren, null) || safeRead(() => node.children, null);
  if (!iter) return [];
  try {
    return Array.from(iter);
  } catch (_) {
    return [];
  }
}

function isTextNode(node) {
  const fc = safeRead(() => node.fullContent, null);
  return Boolean(fc && typeof safeRead(() => fc.text, null) === "string");
}

function collectScene(rootNode, maxDepth = 8, includeTextStyles = false) {
  const textNodes = [];
  let totalNodes = 0;

  function visit(node, depth) {
    if (!node) return null;
    totalNodes++;
    const id = safeRead(() => node.id, "");
    const type = String(safeRead(() => node.type, "Unknown"));
    const bounds = serializeRect(safeRead(() => node.boundsInParent, null));
    const translation = safeRead(() => {
      const t = node.translation;
      return t ? { x: Math.round(t.x * 100) / 100, y: Math.round(t.y * 100) / 100 } : null;
    }, null);
    const opacity = safeRead(() => node.opacity, undefined);
    const locked = safeRead(() => node.locked, undefined);
    const tag = safeRead(() => node.addOnData && node.addOnData.getItem("agyTag"), null);

    const info = { id, type };
    if (bounds) info.bounds = bounds;
    if (translation) info.translation = translation;
    if (opacity !== undefined && opacity !== null) info.opacity = opacity;
    if (locked !== undefined && locked !== null) info.locked = Boolean(locked);
    if (tag) info.tag = tag;

    if (isTextNode(node)) {
      const fc = node.fullContent;
      const textVal = safeRead(() => fc.text, "");
      const unavailableFonts = Boolean(safeRead(() => fc.hasUnavailableFonts(), false));
      const textEntry = {
        id,
        type,
        text: textVal,
        bounds,
        translation,
        locked: Boolean(locked),
        hasUnavailableFonts: unavailableFonts
      };
      if (includeTextStyles) {
        const ranges = safeRead(() => fc.characterStyleRanges, []);
        if (ranges && ranges.length > 0) {
          const first = ranges[0];
          textEntry.firstStyle = {
            fontSize: safeRead(() => first.fontSize, null),
            fontPostscriptName: safeRead(() => first.font && first.font.postscriptName, null),
            fontFamily: safeRead(() => first.font && first.font.family, null),
            fontAvailable: safeRead(() => first.font && first.font.availableForEditing, null)
          };
        }
      }
      textNodes.push({ ref: node, meta: textEntry });
      info.text = textVal;
      info.hasUnavailableFonts = unavailableFonts;
    }

    if (depth < maxDepth) {
      const kids = getChildrenArray(node);
      if (kids.length > 0) {
        info.children = kids.map((child) => visit(child, depth + 1)).filter(Boolean);
      }
    }
    return info;
  }

  const tree = visit(rootNode, 0);

  // Assign deterministic reading-order textIndex (top-to-bottom, left-to-right)
  textNodes.sort((a, b) => {
    const ay = a.meta.bounds ? a.meta.bounds.y : 0;
    const by = b.meta.bounds ? b.meta.bounds.y : 0;
    if (Math.abs(ay - by) > 8) return ay - by;
    const ax = a.meta.bounds ? a.meta.bounds.x : 0;
    const bx = b.meta.bounds ? b.meta.bounds.x : 0;
    return ax - bx;
  });

  const orderedTextMeta = textNodes.map((item, idx) => ({
    textIndex: idx,
    ...item.meta
  }));

  return { tree, totalNodes, textNodes, orderedTextMeta };
}

function findNodeMap(rootNode) {
  const byId = new Map();
  function walk(node) {
    if (!node) return;
    const id = safeRead(() => node.id, null);
    if (id) byId.set(id, node);
    for (const child of getChildrenArray(node)) {
      walk(child);
    }
  }
  walk(rootNode);
  return byId;
}

async function resolveEditableFont(preferredPostscriptName) {
  const candidates = [];
  if (preferredPostscriptName) candidates.push(preferredPostscriptName);
  for (const fb of FALLBACK_JP_POSTSCRIPT_FONTS) {
    if (!candidates.includes(fb)) candidates.push(fb);
  }
  for (const psName of candidates) {
    try {
      const f = await fonts.fromPostscriptName(psName);
      if (f) return f;
    } catch (_) {}
  }
  return null;
}

function start() {
  const sandboxApi = {
    getSceneTree: (options = {}) => {
      const maxDepth = Number(options.maxDepth ?? 8);
      const includeTextStyles = Boolean(options.includeTextStyles ?? true);
      const currentPage = editor.context.currentPage;
      const pagesCount = safeRead(() => Array.from(editor.documentRoot.pages).length, 1);
      const selectionIds = safeRead(
        () => editor.context.selection.map((n) => n.id),
        []
      );

      const collected = collectScene(currentPage, maxDepth, includeTextStyles);
      return {
        ok: true,
        pagesCount,
        page: {
          id: safeRead(() => currentPage.id, ""),
          width: safeRead(() => currentPage.width, null),
          height: safeRead(() => currentPage.height, null)
        },
        selectionIds,
        totalNodes: collected.totalNodes,
        textNodes: collected.orderedTextMeta,
        tree: collected.tree
      };
    },

    updateTextNodes: async (params = {}) => {
      const updates = Array.isArray(params.updates) ? params.updates : [params];
      const currentPage = editor.context.currentPage;
      const collected = collectScene(currentPage, 12, false);
      const ordered = collected.textNodes;

      // Determine which targets match and whether any font resolution is needed
      const plan = [];
      for (const upd of updates) {
        if (!upd || typeof upd !== "object") continue;
        const matched = [];
        for (let idx = 0; idx < ordered.length; idx++) {
          const entry = ordered[idx];
          const curText = entry.meta.text || "";
          let hit = false;
          if (upd.id && entry.meta.id === upd.id) {
            hit = true;
          } else if (upd.textIndex !== undefined && Number(upd.textIndex) === idx) {
            hit = true;
          } else if (upd.matchText && curText.includes(String(upd.matchText))) {
            hit = true;
          } else if (upd.regex) {
            const re = new RegExp(String(upd.regex), upd.regexFlags || "");
            if (re.test(curText)) hit = true;
          }
          if (hit) {
            matched.push({ idx, node: entry.ref, meta: entry.meta });
            if (!upd.matchAll && (upd.id || upd.textIndex !== undefined)) break;
          }
        }
        plan.push({ upd, matched });
      }

      const fontRequests = new Map();
      for (const item of plan) {
        const wantPs = item.upd.fontPostscriptName || null;
        const needsFallback = item.matched.some((m) => m.meta.hasUnavailableFonts);
        if (wantPs || needsFallback) {
          const key = wantPs || "__AUTO_FALLBACK__";
          if (!fontRequests.has(key)) fontRequests.set(key, wantPs);
        }
      }

      const applied = [];
      const warnings = [];

      await editor.keepContentActiveDuringAsync(
        currentPage,
        async () => {
          const resolved = {};
          for (const [key, psName] of fontRequests.entries()) {
            resolved[key] = await resolveEditableFont(psName);
          }
          return resolved;
        },
        (resolvedFonts) => {
          for (const item of plan) {
            const { upd, matched } = item;
            if (matched.length === 0) {
              warnings.push(`No TextNode matched selector: ${JSON.stringify(upd)}`);
              continue;
            }
            for (const target of matched) {
              const node = target.node;
              const fc = node.fullContent;
              if (Boolean(safeRead(() => node.locked, false)) && upd.unlockIfLocked !== false) {
                safeRead(() => {
                  node.locked = false;
                });
              }

              const wantPs = upd.fontPostscriptName || null;
              const fontKey = wantPs || ( safeRead(() => fc.hasUnavailableFonts(), false) ? "__AUTO_FALLBACK__" : null );
              if (fontKey && resolvedFonts[fontKey]) {
                fc.applyCharacterStyles({ font: resolvedFonts[fontKey] });
              }

              if (upd.text !== undefined) {
                let nextText = String(upd.text);
                if (upd.replaceSubstring && upd.matchText) {
                  nextText = String(fc.text).split(String(upd.matchText)).join(nextText);
                }
                fc.text = nextText;
              }

              const charStyles = {};
              if (upd.fontSize !== undefined) charStyles.fontSize = Number(upd.fontSize);
              if (upd.colorHex) charStyles.color = colorUtils.fromHex(String(upd.colorHex));
              if (upd.letterSpacing !== undefined) charStyles.letterSpacing = Number(upd.letterSpacing);
              if (Object.keys(charStyles).length > 0) {
                fc.applyCharacterStyles(charStyles);
              }

              if (upd.lineSpacing !== undefined) {
                fc.applyParagraphStyles({ lineSpacing: Number(upd.lineSpacing) });
              }

              if (upd.x !== undefined || upd.y !== undefined) {
                const curBounds = safeRead(() => node.boundsInParent, { x: 0, y: 0 });
                const targetPos = {
                  x: upd.x !== undefined ? Number(upd.x) : curBounds.x,
                  y: upd.y !== undefined ? Number(upd.y) : curBounds.y
                };
                const localBounds = safeRead(() => node.boundsLocal, null);
                if (localBounds && typeof node.setPositionInParent === "function") {
                  node.setPositionInParent(targetPos, localBounds.topLeft || { x: localBounds.x, y: localBounds.y });
                } else {
                  node.translation = targetPos;
                }
              }

              if (upd.opacity !== undefined) {
                node.opacity = Number(upd.opacity);
              }

              applied.push({
                id: node.id,
                textIndex: target.idx,
                text: safeRead(() => fc.text, ""),
                bounds: serializeRect(safeRead(() => node.boundsInParent, null))
              });
            }
          }
        }
      );

      return { ok: true, updatedCount: applied.length, updated: applied, warnings };
    },

    createTextNode: async (params = {}) => {
      const content = String(params.text ?? "New Text");
      const parent = editor.context.insertionParent;
      let createdMeta = null;

      await editor.keepContentActiveDuringAsync(
        parent,
        async () => {
          if (params.fontPostscriptName) {
            return await resolveEditableFont(params.fontPostscriptName);
          }
          return null;
        },
        (resolvedFont) => {
          const textNode = editor.createText(content);
          parent.children.append(textNode);

          const charStyles = {};
          if (resolvedFont) charStyles.font = resolvedFont;
          if (params.fontSize !== undefined) charStyles.fontSize = Number(params.fontSize);
          if (params.colorHex) charStyles.color = colorUtils.fromHex(String(params.colorHex));
          if (Object.keys(charStyles).length > 0) {
            textNode.fullContent.applyCharacterStyles(charStyles);
          }

          if (params.x !== undefined || params.y !== undefined) {
            const pos = { x: Number(params.x ?? 40), y: Number(params.y ?? 40) };
            const lb = safeRead(() => textNode.boundsLocal, null);
            if (lb && typeof textNode.setPositionInParent === "function") {
              textNode.setPositionInParent(pos, { x: lb.x, y: lb.y });
            } else {
              textNode.translation = pos;
            }
          }
          if (params.tag) {
            safeRead(() => textNode.addOnData.setItem("agyTag", String(params.tag)));
          }
          createdMeta = {
            id: textNode.id,
            text: textNode.fullContent.text,
            bounds: serializeRect(safeRead(() => textNode.boundsInParent, null))
          };
        }
      );

      return { ok: true, node: createdMeta };
    },

    createShapeNode: (params = {}) => {
      const shapeType = String(params.shapeType || "rectangle").toLowerCase();
      const parent = editor.context.insertionParent;
      let node;
      if (shapeType === "ellipse") {
        node = editor.createEllipse();
        node.rx = Number(params.width ?? 200) / 2;
        node.ry = Number(params.height ?? 200) / 2;
      } else {
        node = editor.createRectangle();
        node.width = Number(params.width ?? 240);
        node.height = Number(params.height ?? 140);
      }

      if (params.fillHex) {
        node.fill = editor.makeColorFill(colorUtils.fromHex(String(params.fillHex)));
      }
      if (params.strokeHex) {
        node.stroke = editor.makeStroke({
          color: colorUtils.fromHex(String(params.strokeHex)),
          width: Number(params.strokeWidth ?? 2)
        });
      }
      if (params.opacity !== undefined) {
        node.opacity = Number(params.opacity);
      }
      node.translation = {
        x: Number(params.x ?? 40),
        y: Number(params.y ?? 40)
      };
      if (params.tag) {
        safeRead(() => node.addOnData.setItem("agyTag", String(params.tag)));
      }
      parent.children.append(node);

      return {
        ok: true,
        node: {
          id: node.id,
          type: String(node.type),
          bounds: serializeRect(safeRead(() => node.boundsInParent, null))
        }
      };
    },

    placeBitmapImage: async (params = {}) => {
      const blob = params.blob;
      if (!blob) throw new Error("Missing image Blob for placeBitmapImage.");
      let placed = null;

      const applyPlacement = (bitmapImage) => {
        const parent = editor.context.insertionParent;
        const bmpW = Number(bitmapImage.width || 512);
        const bmpH = Number(bitmapImage.height || 512);
        const aspect = bmpH / (bmpW || 1);
        const opts = {};
        if (params.width !== undefined) {
          const targetW = Number(params.width);
          opts.initialSize = {
            width: targetW,
            height: Math.max(1, Math.round(targetW * aspect * 100) / 100)
          };
        } else if (params.height !== undefined) {
          const targetH = Number(params.height);
          opts.initialSize = {
            width: Math.max(1, Math.round((targetH / (aspect || 1)) * 100) / 100),
            height: targetH
          };
        }

        const mediaContainer = editor.createImageContainer(bitmapImage, opts);
        if (params.x !== undefined || params.y !== undefined) {
          mediaContainer.translation = {
            x: Number(params.x ?? 0),
            y: Number(params.y ?? 0)
          };
        }
        if (params.opacity !== undefined) {
          mediaContainer.opacity = Number(params.opacity);
        }
        if (params.tag) {
          safeRead(() => mediaContainer.addOnData.setItem("agyTag", String(params.tag)));
        }
        parent.children.append(mediaContainer);
        placed = {
          id: mediaContainer.id,
          type: String(mediaContainer.type),
          naturalSize: { width: bmpW, height: bmpH },
          bounds: serializeRect(safeRead(() => mediaContainer.boundsInParent, null))
        };
      };

      const pagesObj = safeRead(() => editor.documentRoot && editor.documentRoot.pages, null);
      if (pagesObj && typeof pagesObj.visitPages === "function") {
        await pagesObj.visitPages([editor.context.currentPage], async () => {
          const bitmapImage = await editor.loadBitmapImage(blob);
          applyPlacement(bitmapImage);
        });
      } else {
        const bitmapImage = await editor.loadBitmapImage(blob);
        if (typeof editor.queueAsyncEdit === "function") {
          await editor.queueAsyncEdit(() => applyPlacement(bitmapImage));
        } else {
          applyPlacement(bitmapImage);
        }
      }

      return { ok: true, placedVia: "documentSandbox", node: placed };
    },

    modifyNodes: (params = {}) => {
      const ops = Array.isArray(params.operations) ? params.operations : [params];
      const currentPage = editor.context.currentPage;
      const byId = findNodeMap(currentPage);
      const results = [];

      for (const op of ops) {
        const node = byId.get(op.id);
        if (!node) {
          results.push({ id: op.id, ok: false, error: "Node not found on current page" });
          continue;
        }
        if (op.locked !== undefined) {
          node.locked = Boolean(op.locked);
        }
        if (op.action === "delete") {
          node.removeFromParent();
          results.push({ id: op.id, ok: true, deleted: true });
          continue;
        }
        if (op.x !== undefined || op.y !== undefined) {
          const cur = safeRead(() => node.translation, { x: 0, y: 0 });
          node.translation = {
            x: op.x !== undefined ? Number(op.x) : cur.x,
            y: op.y !== undefined ? Number(op.y) : cur.y
          };
        }
        if (op.opacity !== undefined) {
          node.opacity = Number(op.opacity);
        }
        if (op.rotationDegrees !== undefined && typeof node.setRotationInParent === "function") {
          const lb = safeRead(() => node.boundsLocal, { x: 0, y: 0, width: 0, height: 0 });
          node.setRotationInParent(Number(op.rotationDegrees), {
            x: lb.x + lb.width / 2,
            y: lb.y + lb.height / 2
          });
        }
        results.push({
          id: op.id,
          ok: true,
          bounds: serializeRect(safeRead(() => node.boundsInParent, null))
        });
      }

      return { ok: true, results };
    }
  };

  runtime.exposeApi(sandboxApi);
}

start();

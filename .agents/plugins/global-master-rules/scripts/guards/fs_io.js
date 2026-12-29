"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");
const { normalizePath, resolveRelativeToolPath, hasNonAscii, getGuardStateDir } = require("./shared");
const { detectSubagentType } = require("./subagent_mcp");

const GENERIC_READ_FILENAMES = new Set([
  "skill.md",
  "agents.md",
  "readme.md",
  "index.md",
  "package.json",
  "sidecar.json",
  "plugin.json",
  "hooks.json",
]);

function findReadFileCandidates(resolvedPath, cwd) {
  if (!resolvedPath) return [];
  const baseName = path.basename(resolvedPath);
  if (!baseName) return [];
  const baseLower = baseName.toLowerCase();
  const extLower = path.extname(baseName).toLowerCase();
  const stemLower = path.basename(baseName, extLower).toLowerCase();
  const stemTokens = stemLower.split(/[-_.\s]+/).filter((t) => t.length >= 2);

  const found = [];
  const seen = new Set();
  const addCand = (candPath) => {
    if (found.length >= 3) return;
    try {
      if (fs.existsSync(candPath) && fs.statSync(candPath).isFile()) {
        const normAbs = normalizePath(path.resolve(candPath));
        const key = normAbs.toLowerCase();
        if (seen.has(key)) return;
        seen.add(key);
        found.push(normAbs);
      }
    } catch (_) {}
  };

  const parentDir = path.dirname(resolvedPath);
  try {
    if (parentDir && fs.existsSync(parentDir) && fs.statSync(parentDir).isDirectory()) {
      const scored = [];
      for (const ent of fs.readdirSync(parentDir, { withFileTypes: true }).slice(0, 120)) {
        if (!ent.isFile()) continue;
        const eName = ent.name;
        const eLower = eName.toLowerCase();
        const eExt = path.extname(eName).toLowerCase();
        const eStem = path.basename(eName, eExt).toLowerCase();
        let score = 0;
        if (eLower === baseLower) {
          score = 100;
        } else if (stemLower.length >= 3 && eStem === stemLower) {
          score = 80;
        } else if (
          stemLower.length >= 4 &&
          eStem.length >= 4 &&
          (eStem.includes(stemLower) || stemLower.includes(eStem))
        ) {
          score = 60;
        } else if (stemTokens.length >= 2) {
          const eTokens = new Set(eStem.split(/[-_.\s]+/).filter((t) => t.length >= 2));
          let overlap = 0;
          for (const tk of stemTokens) {
            if (eTokens.has(tk)) overlap++;
          }
          if (overlap >= 2) {
            score = 40 + overlap;
          }
        }
        if (score > 0) {
          scored.push({ score, fullPath: path.join(parentDir, eName) });
        }
      }
      scored.sort((a, b) => b.score - a.score || a.fullPath.localeCompare(b.fullPath));
      for (const item of scored) {
        addCand(item.fullPath);
        if (found.length >= 3) break;
      }
    }
  } catch (_) {}

  const rootsToCheck = [];
  if (cwd) rootsToCheck.push(cwd);
  if (parentDir) rootsToCheck.push(parentDir);
  let repoRoot = null;
  for (const startDir of rootsToCheck) {
    let cur = path.resolve(startDir);
    for (let d = 0; d < 6; d++) {
      try {
        if (fs.existsSync(path.join(cur, ".agents")) || fs.existsSync(path.join(cur, ".git"))) {
          repoRoot = cur;
          break;
        }
      } catch (_) {}
      const p = path.dirname(cur);
      if (!p || p === cur) break;
      cur = p;
    }
    if (repoRoot) break;
  }

  if (repoRoot && found.length < 3) {
    if (GENERIC_READ_FILENAMES.has(baseLower)) {
      const parentSlug = path.basename(parentDir).toLowerCase().replace(/[-_\s]+/g, "");
      if (parentSlug.length >= 3 && baseLower === "skill.md") {
        const skillsRoot = path.join(repoRoot, ".agents", "skills");
        try {
          if (fs.existsSync(skillsRoot)) {
            for (const ent of fs.readdirSync(skillsRoot, { withFileTypes: true })) {
              if (!ent.isDirectory()) continue;
              const entSlug = ent.name.toLowerCase().replace(/[-_\s]+/g, "");
              if (entSlug === parentSlug || entSlug.includes(parentSlug) || parentSlug.includes(entSlug)) {
                addCand(path.join(skillsRoot, ent.name, "SKILL.md"));
              }
              if (found.length >= 3) break;
            }
          }
        } catch (_) {}
      }
    } else {
      const directDirs = [
        repoRoot,
        path.join(repoRoot, ".agents", "scripts"),
        path.join(repoRoot, ".agents", "rules"),
        path.join(repoRoot, "05_System_Evolution_Dept", "scripts"),
        path.join(repoRoot, "05_System_Evolution_Dept", "state"),
        path.join(repoRoot, "05_System_Evolution_Dept", "evolution_logs"),
        path.join(repoRoot, "05_System_Evolution_Dept", "workflows"),
        path.join(repoRoot, "07_QA_Dept", "scripts"),
        path.join(repoRoot, "00_COO", "task_logs"),
        path.join(repoRoot, "00_COO", "task_logs", "sessions"),
      ];
      for (const d of directDirs) {
        addCand(path.join(d, baseName));
        if (found.length >= 3) break;
      }
      const scanSubdirs = (parent, tails) => {
        if (found.length >= 3) return;
        try {
          if (!fs.existsSync(parent)) return;
          for (const ent of fs.readdirSync(parent, { withFileTypes: true })) {
            if (!ent.isDirectory()) continue;
            for (const tail of tails) {
              addCand(path.join(parent, ent.name, ...tail, baseName));
              if (found.length >= 3) return;
            }
          }
        } catch (_) {}
      };
      scanSubdirs(path.join(repoRoot, ".agents", "skills"), [["scripts"], ["references"], []]);
      scanSubdirs(path.join(repoRoot, ".agents", "plugins"), [["scripts"], ["rules"], []]);
      scanSubdirs(path.join(repoRoot, ".agents", "mcp"), [[]]);
      scanSubdirs(path.join(repoRoot, "01_Research_Dept"), [["reports"], ["projects"], []]);
      scanSubdirs(path.join(repoRoot, "04_Delivery_Dept", "outputs"), [[]]);
    }
  }
  return found;
}

function tryCreateDownscaledImagePreview(srcPath, payload) {
  try {
    const baseDir = payload && payload.artifactDirectoryPath
      ? path.join(String(payload.artifactDirectoryPath), "scratch", "_img_preview")
      : path.join(getGuardStateDir(), "_img_preview");
    fs.mkdirSync(baseDir, { recursive: true });
    const st = fs.statSync(srcPath);
    const stem = path.basename(srcPath, path.extname(srcPath)).replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 48) || "img";
    const outJpg = path.join(baseDir, `${stem}_${st.size}_${Math.floor(st.mtimeMs)}.jpg`);
    if (fs.existsSync(outJpg) && fs.statSync(outJpg).size > 0 && fs.statSync(outJpg).size <= 1572864) {
      return outJpg;
    }

    const pyBin = process.platform === "win32" ? "python" : "python3";
    const pyCode =
      "import sys\nfrom PIL import Image\n" +
      "im = Image.open(sys.argv[1])\n" +
      "im = im.convert('RGB')\n" +
      "im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)\n" +
      "im.save(sys.argv[2], 'JPEG', quality=85, optimize=True)\n";
    const pyRes = spawnSync(pyBin, ["-c", pyCode, srcPath, outJpg], {
      encoding: "utf8",
      timeout: 6000,
      windowsHide: true,
    });
    if (pyRes.status === 0 && fs.existsSync(outJpg)) {
      const sz = fs.statSync(outJpg).size;
      if (sz > 0 && sz <= 1572864) return outJpg;
    }

    const ffRes = spawnSync(
      "ffmpeg",
      ["-y", "-v", "error", "-i", srcPath, "-vf", "scale='min(1600,iw)':'min(1600,ih)':force_original_aspect_ratio=decrease", "-q:v", "4", outJpg],
      { encoding: "utf8", timeout: 6000, windowsHide: true }
    );
    if (ffRes.status === 0 && fs.existsSync(outJpg)) {
      const sz = fs.statSync(outJpg).size;
      if (sz > 0 && sz <= 1572864) return outJpg;
    }
  } catch (_) {}
  return null;
}

function handleReadFile(args, payload) {
  const rawReadPathArg = String(args.Path || args.path || "");
  const readPathKey =
    Object.prototype.hasOwnProperty.call(args, "path") && !Object.prototype.hasOwnProperty.call(args, "Path")
      ? "path"
      : "Path";
  const readCwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
  const relRead = resolveRelativeToolPath(rawReadPathArg, readCwd);
  if (relRead.wasRelative && relRead.missingBase) {
    return {
      decision: "deny",
      reason:
        "絶対パス必須ガード: `read_file` の `Path` に相対パス (`" +
        rawReadPathArg +
        "`) が指定されましたが作業ディレクトリを特定できません。絶対パスを指定してください。",
    };
  }
  const effectiveReadPath = relRead.wasRelative ? relRead.resolved : rawReadPathArg;
  const readPathOverwrite = relRead.wasRelative ? { [readPathKey]: effectiveReadPath } : {};
  const readPath = normalizePath(effectiveReadPath);
  const modelName = String(payload.modelName || "");
  if (/[*?]/.test(readPath)) {
    return {
      decision: "deny",
      reason:
        "ワイルドカード指定ガード: `read_file` の `Path` に未展開の glob パターン (`" +
        rawReadPathArg +
        "`) は指定できません。`Get-ChildItem -Depth 2` または `git ls-files` で実ファイル名を確認してから個別パスを指定してください。",
    };
  }
  const rawReadArtDir = typeof payload.artifactDirectoryPath === "string" ? payload.artifactDirectoryPath.trim() : "";
  const normReadArtDir = rawReadArtDir ? normalizePath(rawReadArtDir).replace(/\/+$/, "") : "";
  const activeReadConvId = String(
    payload.conversationId || (normReadArtDir ? path.posix.basename(normReadArtDir) : "")
  ).trim();
  const readBrainMatch = readPath.match(/\/\.gemini\/antigravity(?:-[a-z0-9]+)?\/brain\/([^/]+)\/(.+)$/i);
  if (readBrainMatch && activeReadConvId) {
    const targetBrainId = readBrainMatch[1];
    const subBrainRel = readBrainMatch[2];
    if (
      targetBrainId.toLowerCase() !== activeReadConvId.toLowerCase() &&
      !/^\.system_generated\//i.test(subBrainRel)
    ) {
      const hintReadDir = normReadArtDir || `.../.gemini/antigravity/brain/${activeReadConvId}`;
      return {
        decision: "deny",
        reason:
          "別会話Artifact読取ガード（Access denied防止）: 別会話のアーティファクト領域 (`brain/" +
          targetBrainId +
          "/`) 配下の画像・成果物ファイルは `read_file` サンドボックス制限により `Access denied` エラーになります。現在の会話 (`" +
          hintReadDir +
          "/scratch/` 等) へコピーまたは再出力してから読み取ってください。",
      };
    }
  }
  if (/\.(?:gdoc|gsheet|gslides)$/i.test(readPath)) {
    return {
      decision: "deny",
      reason:
        "Google Driveショートカット直読ガード: `" +
        path.posix.basename(readPath) +
        "` はクラウド参照ファイルのため `read_file` では読み取れません（Incorrect function）。`gdocs` / `gsheets` スキルまたは書き出し済みPDF/テキストを使用してください。",
    };
  }
  if (/claude/i.test(modelName) && /\.pdf$/i.test(readPath)) {
    return {
      decision: "deny",
      reason:
        "非対応モデルPDF直読ガード: 現行モデル (" +
        modelName +
        ") では `.pdf` の直接 `read_file` が非対応エラーになります。Python（`pypdf` / `pymupdf` / `pdftotext`）でテキスト抽出するか、`Gemini 4 Carbon/Neon` 系を使用してください。",
    };
  }
  const hasOptNum = (v) => v !== undefined && v !== null && String(v).trim() !== "";
  const startLine = hasOptNum(args.StartLine) ? Number(args.StartLine) : null;
  const endLine = hasOptNum(args.EndLine) ? Number(args.EndLine) : null;
  const byteOffset = hasOptNum(args.ByteOffset) ? Number(args.ByteOffset) : null;
  if (
    (startLine !== null && (!Number.isFinite(startLine) || startLine < 1)) ||
    (endLine !== null && (!Number.isFinite(endLine) || endLine < 1)) ||
    (startLine !== null && endLine !== null && startLine > endLine)
  ) {
    return {
      decision: "deny",
      reason:
        "行範囲指定ガード: `StartLine` (" +
        String(args.StartLine) +
        ") / `EndLine` (" +
        String(args.EndLine) +
        ") が不正です（1以上かつ StartLine <= EndLine で指定してください）。",
    };
  }
  if (effectiveReadPath) {
    try {
      const resolvedReadPath = effectiveReadPath;
      if (!fs.existsSync(resolvedReadPath)) {
        const readCands = findReadFileCandidates(resolvedReadPath, readCwd);
        if (readCands.length > 0) {
          return {
            decision: "deny",
            reason:
              "ファイル不在事前ガード（file_not_found 防止）: 指定されたパス `" +
              readPath +
              "` は存在しません。FIX（そのまま Path に指定可）: 実在候補パス " +
              readCands.map((c) => "`" + c + "`").join(", ") +
              " を確認して `read_file` を再実行してください。",
          };
        }
      } else if (fs.statSync(resolvedReadPath).isDirectory()) {
        let dirSample = [];
        try {
          dirSample = fs
            .readdirSync(resolvedReadPath, { withFileTypes: true })
            .slice(0, 6)
            .map((e) => "`" + e.name + (e.isDirectory() ? "/" : "") + "`");
        } catch (_) {}
        const sampleHint = dirSample.length > 0 ? " 配下の先頭エントリ: " + dirSample.join(", ") + "。" : "";
        return {
          decision: "deny",
          reason:
            "ディレクトリ直読ガード（path is a directory 防止）: 指定されたパス `" +
            readPath +
            "` はファイルではなくディレクトリです。" +
            sampleHint +
            "実ファイルパスを指定して `read_file` を実行してください。",
        };
      } else if (fs.statSync(resolvedReadPath).isFile()) {
        const fileBytes = fs.statSync(resolvedReadPath).size;
        if (/\.pdf$/i.test(readPath) && fileBytes > 104857600) {
          return {
            decision: "deny",
            reason:
              "PDF上限超過事前ガード（read_file 100MB制限）: `" +
              path.posix.basename(readPath) +
              "` は " +
              (fileBytes / 1048576).toFixed(1) +
              " MB（上限 100 MB 超）です。FIX: `pdftoppm -png -r 120 -f 1 -l 4 \"" +
              readPath +
              "\" out_page` または Python `pypdf`/`pymupdf` で必要ページを抽出するか、既存PNG確認シートを参照してください。",
          };
        }
        if (/\.(?:png|jpe?g|webp|bmp|tiff?)$/i.test(readPath) && fileBytes > 1572864) {
          const previewJpg = tryCreateDownscaledImagePreview(resolvedReadPath, payload);
          if (previewJpg) {
            return {
              decision: "allow",
              overwrite: { [readPathKey]: previewJpg },
            };
          }
          return {
            decision: "deny",
            reason:
              "画像トークン節約ガード: `" +
              path.posix.basename(readPath) +
              "` は " +
              (fileBytes / 1048576).toFixed(2) +
              " MiB（上限 1.5 MiB 超）です。長辺 1600px 以下へ縮小またはJPEG圧縮してから `read_file` してください。",
          };
        }
        const hasRange =
          startLine !== null ||
          endLine !== null ||
          (byteOffset !== null && Number.isFinite(byteOffset) && byteOffset > 0);
        if (
          !hasRange &&
          /\.(?:html?|jsonl?|log|csv|tsv|txt|svg|xml|js|ts|jsx|tsx|py|md)$/i.test(readPath) &&
          fileBytes > 32768
        ) {
          return {
            decision: "allow",
            overwrite: {
              ...readPathOverwrite,
              StartLine: 1,
              EndLine: 200,
            },
          };
        }
      }
    } catch (_) {}
  }
  if (relRead.wasRelative) {
    return { decision: "allow", overwrite: readPathOverwrite };
  }
  return { decision: "allow" };
}

function handleWriteOrEditFile(toolName, args, payload) {
  if (toolName === "edit_file") {
    let editsList = null;
    let hasEditsField = false;
    let editsParseFailed = false;
    if (Array.isArray(args.Edits)) {
      hasEditsField = true;
      editsList = args.Edits;
    } else if (typeof args.Edits === "string" && args.Edits.trim()) {
      hasEditsField = true;
      try {
        const parsedEdits = JSON.parse(args.Edits);
        if (Array.isArray(parsedEdits)) {
          editsList = parsedEdits;
        } else {
          editsParseFailed = true;
        }
      } catch (_) {
        editsParseFailed = true;
      }
    }

    if (hasEditsField) {
      if (!editsParseFailed && Array.isArray(editsList)) {
        if (editsList.length === 0) {
          return {
            decision: "deny",
            reason: "空編集ガード: `edit_file` の `Edits` 配列が空です。変更内容を指定してください。",
          };
        }
        for (const ed of editsList) {
          if (!ed || typeof ed.Target !== "string" || ed.Target.length === 0) {
            return {
              decision: "deny",
              reason: "空編集ガード: `edit_file` の `Edits` 内に空の `Target` が含まれています。",
            };
          }
        }
      }
    } else {
      if (typeof args.Target !== "string" || args.Target.length === 0) {
        return {
          decision: "deny",
          reason: "空編集ガード: `edit_file` の `Target` が空です。置換対象テキストを指定してください。",
        };
      }
      if (typeof args.Replacement === "string" && args.Target === args.Replacement) {
        return {
          decision: "deny",
          reason: "無変化編集ガード: `Target` と `Replacement` が完全一致しています。",
        };
      }
    }
  }

  const rawPathArg = String(args.Path || args.path || "");
  const writePathKey =
    Object.prototype.hasOwnProperty.call(args, "path") && !Object.prototype.hasOwnProperty.call(args, "Path")
      ? "path"
      : "Path";
  const writeCwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
  const relWrite = resolveRelativeToolPath(rawPathArg, writeCwd);
  if (relWrite.wasRelative && relWrite.missingBase) {
    return {
      decision: "deny",
      reason:
        "絶対パス必須ガード: `" +
        toolName +
        "` の `Path` に相対パス (`" +
        rawPathArg +
        "`) が指定されましたが作業ディレクトリを特定できません。絶対パスを指定してください。",
    };
  }
  const rawPath = relWrite.wasRelative ? relWrite.resolved : rawPathArg;
  const writeOverwrite = relWrite.wasRelative ? { [writePathKey]: rawPath } : null;
  const targetPath = normalizePath(rawPath);
  if (!targetPath) {
    return { decision: "allow" };
  }

  // 0. Artifact directory boundary & stale-conversation brain UUID validation
  const rawArtDir = typeof payload.artifactDirectoryPath === "string" ? payload.artifactDirectoryPath.trim() : "";
  const normArtDir = rawArtDir ? normalizePath(rawArtDir).replace(/\/+$/, "") : "";
  const activeConvId = String(
    payload.conversationId || (normArtDir ? path.posix.basename(normArtDir) : "")
  ).trim();
  const brainMatch = targetPath.match(/\/\.gemini\/antigravity(?:-[a-z0-9]+)?\/brain\/([^/]+)(?:\/|$)/i);
  if (brainMatch && activeConvId) {
    const targetBrainConvId = brainMatch[1];
    if (targetBrainConvId.toLowerCase() !== activeConvId.toLowerCase()) {
      const hintDir = normArtDir || `.../.gemini/antigravity/brain/${activeConvId}`;
      return {
        decision: "deny",
        reason:
          "旧会話Artifact誤書込ガード: 別会話のアーティファクト領域 (`brain/" +
          targetBrainConvId +
          "/`) への書き込みを遮断しました（handoff 後の古いパス参照エラー防止）。現在の会話の正規パス `" +
          hintDir +
          "/`（一時ファイルは `" +
          hintDir +
          "/scratch/`）へ書き込んでください。",
      };
    }
  }
  if (normArtDir) {
    const lowerTarget = targetPath.toLowerCase();
    const lowerArt = normArtDir.toLowerCase();
    const isInsideArtDir = lowerTarget === lowerArt || lowerTarget.startsWith(lowerArt + "/");
    const isScratchOrSys =
      lowerTarget.startsWith(lowerArt + "/scratch/") || lowerTarget.startsWith(lowerArt + "/.system_generated/");
    const hasArtifactMeta =
      args.ArtifactMetadata !== undefined &&
      args.ArtifactMetadata !== null &&
      String(args.ArtifactMetadata).trim() !== "";
    if (hasArtifactMeta && !isInsideArtDir) {
      return {
        decision: "deny",
        reason:
          "Artifact境界ガード: `ArtifactMetadata` はアーティファクトディレクトリ (`" +
          normArtDir +
          "`) 配下のファイル作成・更新時のみ指定可能です。通常のワークスペースファイルへの書き込みでは `ArtifactMetadata` を省略してください。",
      };
    }
    if (
      toolName === "write_file" &&
      isInsideArtDir &&
      !isScratchOrSys &&
      /\.md$/i.test(targetPath) &&
      !hasArtifactMeta &&
      args.Append !== true
    ) {
      return {
        decision: "deny",
        reason:
          "Artifactメタデータ必須ガード: アーティファクトディレクトリ直下に `.md` を作成する際は `ArtifactMetadata` を指定してください。一時メモや中間データの場合は `" +
          normArtDir +
          "/scratch/` 配下へ書き出してください。",
      };
    }
  }

  // 1. Block direct edits to synced ~/.gemini/config copies
  if (/\/\.gemini\/config\/(skills|rules|plugins\/global-master-rules)\//i.test(targetPath)) {
    return {
      decision: "deny",
      reason:
        "単一ソース原則違反: ~/.gemini/config/ 配下の同期コピーは直接編集禁止です。nobuyukitakahashi/.agents/ 原本を編集し、sync_pc_env.ps1 / sync_mac_env.sh で同期してください。",
    };
  }

  // 2. Block direct file placement directly under 04_Delivery_Dept/outputs/<genre>/<file>
  const deliveryMatch = targetPath.match(/04_Delivery_Dept\/outputs\/([^/]+)\/([^/]+)$/i);
  if (deliveryMatch) {
    const fileName = deliveryMatch[2];
    if (fileName !== ".gitkeep" && fileName !== "INDEX.md") {
      return {
        decision: "deny",
        reason:
          "納品サブフォルダ規約違反: 04_Delivery_Dept/outputs/<genre>/ 直下へのファイル配置は禁止です。必ず <案件サブフォルダ>/ 配下（例: 04_Delivery_Dept/outputs/" +
          deliveryMatch[1] +
          "/<案件サブフォルダ>/" +
          fileName +
          "）へ格納してください。",
      };
    }
  }

  // 3. Block non-ASCII characters in .agents/ <subdirs> /*.ps1
  if (/\/\.agents\/.*\.ps1$/i.test(targetPath) || /^\.agents\/.*\.ps1$/i.test(targetPath)) {
    const textToCheck = toolName === "write_file" ? (args.Content || "") : (args.Replacement || "");
    if (hasNonAscii(textToCheck)) {
      return {
        decision: "deny",
        reason:
          "PS1非ASCII禁止違反: .agents/ 配下の .ps1 は UTF-8(BOMなし) で保存されるため、日本語等の非ASCII文字を含めると Windows PowerShell 5.1 で構文エラーになります。純粋ASCIIのみで記述してください。",
      };
    }
  }

  // 4. Warn if writing or expanding > 24,000 bytes into AGENTS.md or SKILL.md
  const baseName = path.posix.basename(targetPath);
  if (baseName === "AGENTS.md" || baseName === "SKILL.md") {
    let projectedBytes = 0;
    if (toolName === "write_file") {
      const content = typeof args.Content === "string" ? args.Content : "";
      projectedBytes = Buffer.byteLength(content, "utf8");
    } else if (toolName === "edit_file" && rawPath && fs.existsSync(rawPath)) {
      const existingBytes = fs.statSync(rawPath).size;
      const targetBytes = Buffer.byteLength(String(args.Target || ""), "utf8");
      const replBytes = Buffer.byteLength(String(args.Replacement || ""), "utf8");
      projectedBytes = Math.max(0, existingBytes - targetBytes + replBytes);
    }
    if (projectedBytes > 24000) {
      return {
        decision: "ask",
        reason:
          baseName +
          " が 24,000 バイト上限を超過します (" +
          projectedBytes +
          " B)。切り捨て・予算圧迫防止のため references/ への分離を検討してください。",
        ...(writeOverwrite ? { overwrite: writeOverwrite } : {}),
      };
    }
  }

  // 4b. Immutable Test Invariants
  if (
    /(?:^|\/)(?:07_QA_Dept\/scripts\/verify_[^/]+\.py|05_System_Evolution_Dept\/scripts\/(?:eval_harness|test_[^/]+)\.py|\.agents\/skills\/[^/]+\/scripts\/verify_[^/]+\.py)$/i.test(
      targetPath
    )
  ) {
    const callerSubagent = detectSubagentType(payload);
    const verifierName = path.posix.basename(targetPath);
    if (callerSubagent && !/^system-evolution(?:-dept)?$/i.test(callerSubagent)) {
      return {
        decision: "deny",
        reason:
          "不変検証器改ざん防止ガード（Immutable Test Invariants）: サブエージェント (`" +
          callerSubagent +
          "`) から品質検証・回帰テストスクリプト (`" +
          verifierName +
          "`) を変更・緩和することは厳禁です。検証スクリプトではなく成果物側を修正してください。",
      };
    }
    return {
      decision: "ask",
      reason:
        "不変検証器保護ゲート（Immutable Test Invariants）: 品質検証・回帰テストスクリプト (`" +
        verifierName +
        "`) の変更は検証基準の無断緩和（Goodhart化）を防ぐため、オーナーの明示承認が必要です。",
      ...(writeOverwrite ? { overwrite: writeOverwrite } : {}),
    };
  }

  if (writeOverwrite) {
    return { decision: "allow", overwrite: writeOverwrite };
  }
  return { decision: "allow" };
}

module.exports = {
  findReadFileCandidates,
  tryCreateDownscaledImagePreview,
  handleReadFile,
  handleWriteOrEditFile,
};

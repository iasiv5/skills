#!/usr/bin/env node
// build.mjs — stage skills/, generate skills-manifest.json, run gates, report size.
// Modes: default = stage + manifest + gates + pack report; --check = gates +
// staged-sync verification only (no writes).
import { createHash } from "node:crypto";
import { cp, readdir, readFile, rm } from "node:fs/promises";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, relative, resolve } from "node:path";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { parse as parseYaml } from "yaml";
import {
  MANIFEST_PATHS,
  applyVersionToManifest,
  validateMultiHarnessManifests
} from "./plugin-manifests.mjs";
import { HOST_EXCLUDE, LICENSE_EXCLUDE, PACK_FORBIDDEN_NOTICE_RE } from "./packaging-policy.mjs";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const pluginRoot = resolve(scriptDir, "..");
const repoRoot = resolve(pluginRoot, "..");
const sourceSkillsDir = join(repoRoot, "skills");
// DSH-only self-developed skills (ADR-0006, 2026-12-08): staged into the npm
// tarball like skills/ entries, but invisible to hosts that scan the repo's
// skills/ directory directly (AG / Claude Code / Codex / Cursor / WorkBuddy).
const localSkillsDir = join(pluginRoot, "skills-local");
const stagedSkillsDir = join(pluginRoot, "skills");
const manifestPath = join(pluginRoot, "skills-manifest.json");
const packageJsonPath = join(pluginRoot, "package.json");
const checkMode = process.argv.includes("--check");

const FRONTMATTER_RE = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u;
const LEGACY_INVOCATION_KEYS = ["disableModelInvocation", "modelInvocable", "userInvocable"];
const BOOL_TRUE = new Set([true, 1, "1", "true", "yes", "on"]);
const BOOL_FALSE = new Set([false, 0, "0", "false", "no", "off"]);
const REF_PREFIX_RE = /^(?:scripts|assets|references|docs)\//;

// DSH tarball composition policy (license + host-specific exclusions, pack
// assertion) lives in ./packaging-policy.mjs — single source of truth, shared
// with test/packaging-policy.test.mjs (drift guard, retro 2026-11-30 F1).
const errors = [];
function fail(message) {
  errors.push(message);
}

// --- discovery ---------------------------------------------------------------

// dir name -> source root that contributed it (skills/ or skills-local/).
// Populated by discoverSkillDirs(); read everywhere via sourceDirOf/sourceRootOf.
const sourceByDir = new Map();

function sourceDirOf(dirName) {
  return join(sourceRootOf(dirName), dirName);
}

function sourceRootOf(dirName) {
  return sourceByDir.get(dirName) ?? sourceSkillsDir;
}

async function discoverSkillDirs() {
  const roots = [
    [sourceSkillsDir, "repo"],
    [localSkillsDir, "dsh-local"],
  ];
  const dirs = [];
  const excludedLicense = [];
  const excludedHost = [];
  for (const [root] of roots) {
    if (!existsSync(root)) continue;
    const entries = await readdir(root, { withFileTypes: true });
    for (const entry of entries) {
      if (entry.name.startsWith(".")) continue;
      if (!entry.isDirectory()) continue;
      if (!existsSync(join(root, entry.name, "SKILL.md"))) continue;
      if (sourceByDir.has(entry.name)) {
        fail(`duplicate skill directory "${entry.name}" exists in both skills/ and skills-local/`);
        continue;
      }
      if (LICENSE_EXCLUDE.has(entry.name)) {
        excludedLicense.push(entry.name);
        continue;
      }
      if (HOST_EXCLUDE.has(entry.name)) {
        excludedHost.push(entry.name);
        continue;
      }
      dirs.push(entry.name);
      sourceByDir.set(entry.name, root);
    }
  }
  if (excludedLicense.length > 0) console.log(`excluded from package (license policy): ${excludedLicense.sort().join(", ")}`);
  if (excludedHost.length > 0) console.log(`excluded from package (host-specific policy): ${excludedHost.sort().join(", ")}`);
  return dirs.sort();
}

// --- gate 1: frontmatter validity + invocation policy ------------------------

function frontmatterBoolean(dirName, key, value) {
  if (value === undefined) return undefined;
  if (BOOL_TRUE.has(value)) return true;
  if (BOOL_FALSE.has(value)) return false;
  fail(`${dirName}: frontmatter field "${key}" must be a boolean (got ${JSON.stringify(value)})`);
  return undefined;
}

function parseFrontmatter(dirName, dirPath) {
  const skillMdPath = join(dirPath, "SKILL.md");
  const raw = readFile(skillMdPath, { encoding: "utf8" });
  return raw.then((text) => {
    const match = FRONTMATTER_RE.exec(text);
    if (match === null) {
      fail(`${dirName}: SKILL.md has no YAML frontmatter`);
      return { body: text, meta: null, invocation: { modelInvocable: true, userInvocable: true } };
    }
    let meta;
    try {
      meta = parseYaml(match[1]);
    } catch (error) {
      fail(`${dirName}: frontmatter YAML parse error: ${error.message}`);
      return { body: text.slice(match[0].length), meta: null, invocation: { modelInvocable: true, userInvocable: true } };
    }
    if (!meta || typeof meta !== "object") {
      fail(`${dirName}: frontmatter is not a mapping`);
      return { body: text.slice(match[0].length), meta: null, invocation: { modelInvocable: true, userInvocable: true } };
    }
    if (typeof meta.name !== "string" || meta.name.length === 0) fail(`${dirName}: frontmatter "name" missing/empty`);
    if (typeof meta.description !== "string" || meta.description.length === 0) fail(`${dirName}: frontmatter "description" missing/empty`);
    if (meta.whenToUse !== undefined && typeof meta.whenToUse !== "string") fail(`${dirName}: frontmatter "whenToUse" must be a string`);
    for (const legacy of LEGACY_INVOCATION_KEYS) {
      if (Object.hasOwn(meta, legacy)) fail(`${dirName}: legacy invocation key "${legacy}" is unsupported; use "disable-model-invocation" / "user-invocable"`);
    }
    const disableModel = frontmatterBoolean(dirName, "disable-model-invocation", meta["disable-model-invocation"]);
    const userInvocable = frontmatterBoolean(dirName, "user-invocable", meta["user-invocable"]);
    const invocation = {
      modelInvocable: disableModel !== true,
      userInvocable: userInvocable !== false
    };
    return { body: text.slice(match[0].length), meta, invocation };
  });
}

// --- gate 2: unique frontmatter names ----------------------------------------

function checkUniqueNames(records) {
  const seen = new Map();
  for (const record of records) {
    if (record.meta?.name === undefined) continue;
    const owner = seen.get(record.meta.name);
    if (owner !== undefined) fail(`duplicate skill name "${record.meta.name}" in "${owner}" and "${record.dir}"`);
    else seen.set(record.meta.name, record.dir);
  }
}

// --- gate 3: reference integrity (against the staged set = skill dirs) -------
// Severity semantics (as-is packaging, errata C):
//   FAIL  — target exists in the repo but outside the staged skill dirs
//           (packaging divergence: worked in the old full-repo layout, breaks in the package);
//           or reference escapes the repository via ../ while its target exists in the repo.
//   WARN  — target missing from source entirely (pre-existing upstream dangling ref,
//           carried as-is) or unresolvable/placeholder-looking references.

function collectReferences(dirName, body) {
  const refs = new Set();
  const linkRe = /\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
  const backtickRe = /`((?:scripts|assets|references|docs)\/[A-Za-z0-9][A-Za-z0-9._/-]*)`/g;
  for (const match of body.matchAll(linkRe)) refs.add(match[1]);
  for (const match of body.matchAll(backtickRe)) refs.add(match[1]);
  return [...refs].filter((ref) => {
    if (/^(https?:|mailto:|data:|file:)/i.test(ref)) return false;
    if (ref.startsWith("#")) return false;
    if (ref.includes("<") || ref.includes(">")) return false; // documentation placeholders like </abs/path.html>
    if (ref.startsWith("/")) return false; // absolute paths are host-specific examples
    if (ref.includes("*")) return false; // globs are patterns, not files
    return !ref.startsWith("{{");
  });
}

// --- known dangling refs baseline (retro 2026-12-10 #5) ----------------------
// reference-integrity-baseline.json 记录存量悬挂引用（rel 路径数组）：class-213
// 「target missing (pre-existing dangling ref)」命中清单的静音，只对新增 warn；
// escapes-root / outside-packaged 两类始终打印（它们语义上更接近真问题）。
// 重新生成：REFERENCE_BASELINE_UPDATE=1 npm run build（以当前存量覆写清单文件）。
const baselinePath = join(pluginRoot, "reference-integrity-baseline.json");
const BASELINE_COMMENT =
  "已知悬挂引用（SKILL.md 引用了上游仓库里本就不存在的文件，carried as-is）。" +
  "build 对本清单内的悬挂引用静音，只对新增 warn。重新生成：" +
  "REFERENCE_BASELINE_UPDATE=1 npm run build。2026-12-10 retro #5。";
let baselineKnown = new Set();
if (existsSync(baselinePath)) {
  baselineKnown = new Set(JSON.parse(readFileSync(baselinePath, { encoding: "utf8" })).known);
}
const baselineSeen = new Set(); // 本次构建观察到的全部悬挂引用（含清单外新增）
let knownDangling = 0;

function checkReferences(dirName, dirPath, sourceRoot, body, stagedDirs) {
  let warnings = 0;
  for (const ref of collectReferences(dirName, body)) {
    let clean = ref.split("#")[0].split("?")[0];
    if (clean.length === 0) continue;
    clean = clean.replace(/^\.\//, "").replace(/[,.;:]+$/, "");
    if (clean.length === 0) continue;
    const target = resolve(dirPath, clean);
    // Paths are compared against the skill's own source root (skills/ or
    // skills-local/), mirroring the staged layout: a relative ref must land
    // inside its staged skill dir or a sibling staged skill dir.
    const rel = relative(sourceRoot, target).replaceAll("\\", "/");
    const escapesRepo = rel.startsWith("..");
    if (escapesRepo) {
      if (existsSync(target)) {
        fail(`${dirName}: reference "${ref}" escapes its source skills root but its target exists at ${rel} — packaging would break it`);
      } else {
        warnings += 1;
        console.warn(`warn: ${dirName}: reference "${ref}" unresolvable (escapes source root; carried as-is)`);
      }
      continue;
    }
    const insideStaged = stagedDirs.some((d) => rel === d || rel.startsWith(`${d}/`));
    if (!insideStaged) {
      if (existsSync(target)) {
        fail(`${dirName}: reference "${ref}" exists in the repo but outside the packaged skill directories (target: ${rel}) — packaging would break it`);
      } else {
        warnings += 1;
        console.warn(`warn: ${dirName}: reference "${ref}" points outside the packaged dirs and is missing there too (carried as-is)`);
      }
      continue;
    }
    if (!existsSync(target)) {
      baselineSeen.add(rel);
      if (baselineKnown.has(rel)) {
        knownDangling += 1;
      } else {
        warnings += 1;
        console.warn(`warn: ${dirName}: reference "${ref}" target missing (pre-existing dangling ref, carried as-is): ${rel}`);
      }
    }
  }
  return warnings;
}

// --- staging + manifest ------------------------------------------------------

async function stageSkillDir(dirName) {
  const source = sourceDirOf(dirName);
  const target = join(stagedSkillsDir, dirName);
  await rm(target, { recursive: true, force: true });
  await cp(source, target, { recursive: true });
}

function computeManifest(records) {
  const skills = records
    .slice()
    .sort((a, b) => a.dir.localeCompare(b.dir))
    .map((record) => ({
      dir: record.dir,
      name: record.meta.name,
      description: record.meta.description,
      ...(record.meta.whenToUse !== undefined ? { whenToUse: record.meta.whenToUse } : {}),
      invocation: record.invocation
    }));
  return { skills };
}

async function hashTree(root) {
  const map = new Map();
  async function walk(current, prefix) {
    for (const entry of await readdir(current, { withFileTypes: true })) {
      const child = join(current, entry.name);
      const rel = prefix ? `${prefix}/${entry.name}` : entry.name;
      if (entry.isDirectory()) await walk(child, rel);
      else if (entry.isFile()) map.set(rel, createHash("sha256").update(await readFile(child)).digest("hex"));
    }
  }
  if (existsSync(root)) await walk(root, "");
  return map;
}

async function verifyStagedSync(records) {
  if (!existsSync(stagedSkillsDir)) {
    fail("--check: staged skills/ does not exist — run a full build first");
    return;
  }
  const sourceMaps = new Map();
  for (const record of records) sourceMaps.set(record.dir, await hashTree(sourceDirOf(record.dir)));
  const stagedDirs = (await readdir(stagedSkillsDir)).sort();
  const expectedDirs = records.map((r) => r.dir).sort();
  if (stagedDirs.join(",") !== expectedDirs.join(",")) {
    fail(`--check: staged dir set out of sync (staged: ${stagedDirs.join(", ") || "<empty>"}; expected: ${expectedDirs.join(", ")})`);
    return;
  }
  for (const record of records) {
    const stagedMap = await hashTree(join(stagedSkillsDir, record.dir));
    const sourceMap = sourceMaps.get(record.dir);
    for (const [file, hash] of sourceMap) {
      if (stagedMap.get(file) !== hash) fail(`--check: ${record.dir}/${file} differs between source and staged copy`);
    }
    for (const file of stagedMap.keys()) {
      if (!sourceMap.has(file)) fail(`--check: ${record.dir}/${file} exists only in staged copy`);
    }
  }
  if (!existsSync(manifestPath)) {
    fail("--check: skills-manifest.json missing");
    return;
  }
  const expected = computeManifest(records);
  const actual = await readFile(manifestPath, { encoding: "utf8" });
  if (actual.replace(/\r\n/g, "\n").trimEnd() !== JSON.stringify(expected, null, 2)) {
    fail("--check: skills-manifest.json out of sync with source frontmatter");
  }
}

// --- gate 4: multi-harness manifests sync + validation -----------------------

async function syncAndValidateMultiHarnessManifests() {
  let pkg;
  try {
    pkg = JSON.parse(await readFile(packageJsonPath, { encoding: "utf8" }));
  } catch (error) {
    fail(`cannot read package.json: ${error.message}`);
    return;
  }
  const manifestsByPath = {};
  let parseFailed = false;
  for (const rel of MANIFEST_PATHS) {
    const full = join(repoRoot, rel);
    if (!existsSync(full)) {
      fail(`${rel}: missing (required for multi-harness plugin layout)`);
      parseFailed = true;
      continue;
    }
    try {
      manifestsByPath[rel] = JSON.parse(await readFile(full, { encoding: "utf8" }));
    } catch (error) {
      fail(`${rel}: JSON parse error: ${error.message}`);
      parseFailed = true;
    }
  }
  if (parseFailed) return;

  const hasFile = (rel) => existsSync(join(repoRoot, rel));
  const structuralErrors = validateMultiHarnessManifests(manifestsByPath, { hasFile });
  if (structuralErrors.length > 0) {
    for (const message of structuralErrors) fail(message);
    return;
  }
  if (!checkMode) {
    const { writeFile } = await import("node:fs/promises");
    for (const rel of MANIFEST_PATHS) {
      const { changed, next } = applyVersionToManifest(rel, manifestsByPath[rel], pkg.version);
      if (changed) {
        manifestsByPath[rel] = next;
        await writeFile(join(repoRoot, rel), JSON.stringify(next, null, 2) + "\n", { encoding: "utf8" });
        console.log(`${rel} version synced -> ${pkg.version}`);
      }
    }
  }
  const versionErrors = validateMultiHarnessManifests(manifestsByPath, {
    pkgVersion: pkg.version,
    hasFile
  });
  for (const message of versionErrors) fail(message);
}

// --- gate 5: pack report ------------------------------------------------------

function packReport() {
  const result = process.platform === "win32"
    ? spawnSync("npm pack --dry-run", { cwd: pluginRoot, encoding: "utf8", shell: true })
    : spawnSync("npm", ["pack", "--dry-run"], { cwd: pluginRoot, encoding: "utf8" });
  if (result.status !== 0) {
    fail(`npm pack --dry-run failed (exit ${result.status})`);
    if (result.stderr) process.stderr.write(result.stderr.split(/\r?\n/).filter((l) => !l.startsWith("npm notice")).join("\n"));
    return;
  }
  const notices = (result.stderr ?? "").split(/\r?\n/).filter((line) => line.startsWith("npm notice"));
  // Hard exclusion assertions (fail-closed): dev trees, test scaffolding,
  // WorkBuddy host-only skills, and non-DSH manifests must never enter the DSH npm tarball.
  // Patterns live in packaging-policy.mjs (single source of truth).
  for (const line of notices) {
    if (PACK_FORBIDDEN_NOTICE_RE.test(line)) {
      fail(`pack listing contains forbidden path: ${line.trim()}`);
    }
  }
  if (!notices.some((line) => /\sskills-manifest\.json\s*$/.test(line))) {
    fail("pack listing missing required file: skills-manifest.json");
  }
  const interesting = notices.filter((line) => /Tarball Details|package size|total files|filename/i.test(line));
  console.log(interesting.join("\n"));
}

// --- main --------------------------------------------------------------------

const dirs = await discoverSkillDirs();
if (dirs.length === 0) {
  console.error(`build: 0 skill directories discovered under ${sourceSkillsDir} or ${localSkillsDir} — nothing to do`);
  process.exit(1);
}

const records = [];
for (const dir of dirs) {
  const parsed = await parseFrontmatter(dir, sourceDirOf(dir));
  records.push({ dir, ...parsed });
}

checkUniqueNames(records);
let warningCount = 0;
for (const record of records) warningCount += checkReferences(record.dir, sourceDirOf(record.dir), sourceRootOf(record.dir), record.body, dirs);
await syncAndValidateMultiHarnessManifests();

if (checkMode) {
  await verifyStagedSync(records);
} else if (errors.length === 0) {
  await rm(stagedSkillsDir, { recursive: true, force: true });
  for (const dir of dirs) await stageSkillDir(dir);
  const manifest = computeManifest(records);
  const { writeFile } = await import("node:fs/promises");
  await writeFile(manifestPath, JSON.stringify(manifest, null, 2) + "\n", { encoding: "utf8" });
  console.log(`${manifest.skills.length} skills staged`);
  packReport();
}

if (errors.length > 0) {
  console.error(`build: ${errors.length} gate failure(s):`);
  for (const error of errors) console.error(`  - ${error}`);
  process.exit(1);
}
if (checkMode) console.log("check passed: gates green, staged copy in sync");
if (!checkMode && process.env.REFERENCE_BASELINE_UPDATE === "1") {
  writeFileSync(
    baselinePath,
    JSON.stringify({ _comment: BASELINE_COMMENT, known: [...baselineSeen].sort() }, null, 2) + "\n"
  );
  console.log(`reference-integrity baseline written: ${baselineSeen.size} known dangling refs`);
}
if (warningCount > 0 || knownDangling > 0) {
  console.log(`reference-integrity warnings (non-blocking, carried as-is): ${warningCount} new, ${knownDangling} known (baseline)`);
}

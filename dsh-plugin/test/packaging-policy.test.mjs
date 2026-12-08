// packaging-policy.test.mjs — drift guard for the DSH tarball composition
// policy (retro 2026-11-30 F1) plus CI validation of host-specific wb-* skills
// and .your-skill-collection.json inventory sync (ADR-0005, 2026-12-01).
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { readdir, readFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parse as parseYaml } from "yaml";
import {
  HOST_EXCLUDE,
  HOST_EXCLUDE_NON_WB,
  LICENSE_EXCLUDE,
  PACK_FORBIDDEN_NOTICE_RE
} from "../scripts/packaging-policy.mjs";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const repoSkillsDir = join(repoRoot, "skills");
const collectionPath = join(repoRoot, ".your-skill-collection.json");
const FRONTMATTER_RE = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u;

test("HOST_EXCLUDE mirrors every wb-* skill directory in the repo (both directions)", async () => {
  const entries = await readdir(repoSkillsDir, { withFileTypes: true });
  const repoWb = entries
    .filter((e) => e.isDirectory() && /^wb-/.test(e.name))
    .map((e) => e.name)
    .sort();
  const policyWb = [...HOST_EXCLUDE].filter((n) => /^wb-/.test(n)).sort();
  assert.deepEqual(
    policyWb,
    repoWb,
    "HOST_EXCLUDE and the repo's wb-* directories drifted apart — update scripts/packaging-policy.mjs together with skills/"
  );
});

test("HOST_EXCLUDE entries stay in policy namespaces and are disjoint from LICENSE_EXCLUDE", () => {
  assert.ok(HOST_EXCLUDE.size > 0, "HOST_EXCLUDE must not be emptied silently");
  for (const name of HOST_EXCLUDE) {
    assert.ok(
      /^wb-/.test(name) || HOST_EXCLUDE_NON_WB.has(name),
      `HOST_EXCLUDE entry "${name}" is outside the host-specific namespace (wb-*) and the DSH-redundant allowlist (HOST_EXCLUDE_NON_WB)`
    );
    assert.ok(!LICENSE_EXCLUDE.has(name), `"${name}" must not sit in both exclusion sets`);
  }
  for (const name of HOST_EXCLUDE_NON_WB) {
    assert.ok(HOST_EXCLUDE.has(name), `HOST_EXCLUDE_NON_WB entry "${name}" must be folded into HOST_EXCLUDE`);
  }
});

test("pack assertion is prefix-based: any wb-* or skills-local tarball path fails, regular skills pass", () => {
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 8.2kB skills/wb-2d3d-mix-sketch/SKILL.md"),
    "pack assertion must reject staged wb-* content"
  );
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 0.4kB skills/wb-newyorker-cartoon/references/x.png"),
    "pack assertion must reject wb-* by prefix, not by exact name"
  );
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 2.0kB skills-local/x-article-archive/SKILL.md"),
    "pack assertion must reject the raw skills-local source dir (only its staged copy under skills/ may ship)"
  );
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 0.5kB plugin.json"),
    "pack assertion must keep rejecting the root plugin.json"
  );
  assert.ok(
    !PACK_FORBIDDEN_NOTICE_RE.test("npm notice 3.1kB skills/answer-me-with-html/SKILL.md"),
    "pack assertion must not reject regular packaged skills"
  );
  assert.ok(
    !PACK_FORBIDDEN_NOTICE_RE.test("npm notice 3.0kB skills/x-article-archive/SKILL.md"),
    "pack assertion must not reject staged DSH-only skills (their staged path is skills/<name>)"
  );
});

test("HOST_EXCLUDE (wb-*) skills pass frontmatter, LF, and relative reference integrity checks", async () => {
  const linkRe = /\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
  const backtickRe = /`((?:scripts|assets|references|docs)\/[A-Za-z0-9][A-Za-z0-9._/-]*)`/g;

  for (const dirName of HOST_EXCLUDE) {
    const skillDir = join(repoSkillsDir, dirName);
    const skillMdPath = join(skillDir, "SKILL.md");
    assert.ok(existsSync(skillMdPath), `${dirName}: SKILL.md missing`);

    const raw = await readFile(skillMdPath, "utf8");
    assert.ok(!raw.includes("\r"), `${dirName}: SKILL.md must use LF line endings`);

    const match = FRONTMATTER_RE.exec(raw);
    assert.ok(match !== null, `${dirName}: missing YAML frontmatter`);
    const meta = parseYaml(match[1]);
    assert.equal(meta?.name, dirName, `${dirName}: frontmatter name must match directory name`);
    assert.ok(typeof meta?.description === "string" && meta.description.trim().length > 0, `${dirName}: description required`);
    if (/^wb-/.test(dirName)) {
      assert.ok(typeof meta?.display_name === "string" && meta.display_name.trim().length > 0, `${dirName}: display_name required`);
      assert.equal(meta?.["disable-model-invocation"], true, `${dirName}: host-specific skill must set disable-model-invocation: true`);
    }
    // DSH-redundant upstream skills (HOST_EXCLUDE_NON_WB) keep their upstream
    // frontmatter as-is — no wb-* conventions are imposed on them.

    const body = raw.slice(match[0].length);
    const refs = new Set();
    for (const m of body.matchAll(linkRe)) refs.add(m[1]);
    for (const m of body.matchAll(backtickRe)) refs.add(m[1]);
    for (const ref of refs) {
      if (/^(https?:|mailto:|data:|file:|#)/i.test(ref)) continue;
      const clean = ref.split("#")[0].split("?")[0].replace(/^\.\//, "");
      if (clean.length === 0) continue;
      const target = resolve(skillDir, clean);
      assert.ok(existsSync(target), `${dirName}: referenced file "${ref}" does not exist at ${target}`);
    }
  }
});

test(".your-skill-collection.json mirrors skills/ directories with zero drift and marks wb-* as local level 2", async () => {
  const raw = await readFile(collectionPath, "utf8");
  const collection = JSON.parse(raw);
  const registered = [
    ...Object.keys(collection.skills ?? {}),
    ...Object.keys(collection.local ?? {})
  ].sort();

  const entries = await readdir(repoSkillsDir, { withFileTypes: true });
  const repoDirs = entries
    .filter((e) => e.isDirectory() && !e.name.startsWith("."))
    .map((e) => e.name)
    .sort();

  assert.deepEqual(
    registered,
    repoDirs,
    ".your-skill-collection.json (skills ∪ local) drifted from skills/ directories"
  );

  for (const name of HOST_EXCLUDE) {
    if (/^wb-/.test(name)) {
      assert.ok(Object.hasOwn(collection.local ?? {}, name), `${name} must be registered under .your-skill-collection.json local`);
      assert.equal(collection.local[name]?.level, 2, `${name} must be level 2 (user-invoked) in .your-skill-collection.json`);
    } else {
      // DSH-redundant upstream skills stay registered under the upstream
      // skills section at level 1 (other hosts still consume them).
      assert.ok(Object.hasOwn(collection.skills ?? {}, name), `${name} must stay registered under .your-skill-collection.json skills`);
      assert.equal(collection.skills[name]?.level, 1, `${name} must stay level 1 (model-invocable) in .your-skill-collection.json`);
    }
  }
});

import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import {
  MANIFEST_PATHS,
  applyVersionToManifest,
  readManifestVersions,
  validateAgManifest,
  validateMultiHarnessManifests
} from "../scripts/plugin-manifests.mjs";

const pluginRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = resolve(pluginRoot, "..");

function validManifestSet(version = "1.3.8") {
  return {
    "plugin.json": {
      name: "iasiv5-skills",
      displayName: "iasiv5 Skills",
      version,
      description: "Universal skill bundle.",
      logo: "dsh-plugin/icon.svg",
      suggestedPrompts: ["Prompt 1", "Prompt 2", "Prompt 3"],
      author: { name: "iasiv5", url: "https://github.com/iasiv5" },
      homepage: "https://github.com/iasiv5/skills",
      repository: { type: "git", url: "https://github.com/iasiv5/skills.git" }
    },
    ".claude-plugin/plugin.json": {
      name: "iasiv5-skills",
      version,
      description: "Claude plugin.",
      author: { name: "iasiv5" },
      repository: "https://github.com/iasiv5/skills"
    },
    ".claude-plugin/marketplace.json": {
      name: "iasiv5-skills",
      owner: { name: "iasiv5" },
      metadata: { description: "Claude marketplace.", version },
      plugins: [{ name: "iasiv5-skills", description: "Claude plugin.", version, source: "./" }]
    },
    ".codex-plugin/plugin.json": {
      name: "iasiv5-skills",
      version,
      description: "Codex plugin.",
      author: { name: "iasiv5" },
      skills: "./skills",
      repository: "https://github.com/iasiv5/skills"
    },
    ".agents/plugins/marketplace.json": {
      name: "iasiv5-skills",
      interface: { displayName: "iasiv5 Skills" },
      plugins: [{ name: "iasiv5-skills", version, description: "Codex marketplace.", source: { source: "local", path: "./" } }]
    },
    ".cursor-plugin/plugin.json": {
      name: "iasiv5-skills",
      version,
      description: "Cursor plugin.",
      author: { name: "iasiv5" },
      skills: "./skills",
      repository: "https://github.com/iasiv5/skills"
    }
  };
}

const fakeHasFile = (rel) => rel === "dsh-plugin/icon.svg" || rel === "skills";

test("valid 6-file multi-harness manifest set passes with zero errors", () => {
  assert.deepEqual(
    validateMultiHarnessManifests(validManifestSet("1.3.8"), { pkgVersion: "1.3.8", hasFile: fakeHasFile }),
    []
  );
});

test("root plugin.json rejects unknown top-level keys and invalid logo paths", () => {
  const bad = validManifestSet()["plugin.json"];
  bad.$schema = "https://example.com/schema.json";
  bad.logo = "https://example.com/icon.svg";
  const errs = validateAgManifest(bad, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
  assert.ok(errs.some((e) => /unsupported top-level key "\$schema"/.test(e)));
  assert.ok(errs.some((e) => /"logo" must be a plugin-relative POSIX path/.test(e)));
});

test("codex and cursor manifests must point skills to ./skills", () => {
  const set = validManifestSet();
  set[".codex-plugin/plugin.json"].skills = ".";
  set[".cursor-plugin/plugin.json"].skills = "wrong";
  const errs = validateMultiHarnessManifests(set, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
  assert.ok(errs.some((e) => /\.codex-plugin\/plugin\.json.*"skills"/.test(e)));
  assert.ok(errs.some((e) => /\.cursor-plugin\/plugin\.json.*"skills"/.test(e)));
});

test("version mismatch in any manifest (including marketplace nested version) fails", () => {
  const set = validManifestSet("1.3.8");
  set[".claude-plugin/marketplace.json"].metadata.version = "1.3.7";
  set[".agents/plugins/marketplace.json"].plugins[0].version = "1.3.6";
  const errs = validateMultiHarnessManifests(set, { pkgVersion: "1.3.8", hasFile: fakeHasFile });
  assert.equal(errs.length, 2);
  assert.ok(errs.some((e) => /metadata\.version/.test(e)));
  assert.ok(errs.some((e) => /\.agents\/plugins\/marketplace\.json/.test(e)));
});

test("structural validation without pkgVersion ignores version mismatch but still catches bad keys", () => {
  const set = validManifestSet("1.3.7");
  assert.deepEqual(validateMultiHarnessManifests(set, { hasFile: fakeHasFile }), []);
  set["plugin.json"].extraKey = true;
  const errs = validateMultiHarnessManifests(set, { hasFile: fakeHasFile });
  assert.equal(errs.length, 1);
  assert.match(errs[0], /unsupported top-level key "extraKey"/);
});

test("applyVersionToManifest updates every version slot cleanly and reports changed flag", () => {
  const set = validManifestSet("1.3.8");
  for (const rel of MANIFEST_PATHS) {
    const same = applyVersionToManifest(rel, set[rel], "1.3.8");
    assert.equal(same.changed, false);
    const bumped = applyVersionToManifest(rel, set[rel], "1.4.0");
    assert.equal(bumped.changed, true);
    assert.deepEqual(
      readManifestVersions(rel, bumped.next),
      rel === ".claude-plugin/marketplace.json" ? ["1.4.0", "1.4.0"] : ["1.4.0"]
    );
  }
});

test("real repo 6 manifests and dsh-plugin/package.json satisfy all invariants", () => {
  const pkg = JSON.parse(readFileSync(join(pluginRoot, "package.json"), "utf8"));
  assert.ok(!pkg.files.includes("plugin.json"), 'DSH npm package files must not include "plugin.json"');
  assert.ok(!pkg.keywords.includes("ag-plugin"), 'DSH npm package keywords must not include "ag-plugin"');
  const manifestsByPath = {};
  for (const rel of MANIFEST_PATHS) {
    manifestsByPath[rel] = JSON.parse(readFileSync(join(repoRoot, rel), "utf8"));
  }
  const errs = validateMultiHarnessManifests(manifestsByPath, {
    pkgVersion: pkg.version,
    hasFile: (rel) => existsSync(join(repoRoot, rel))
  });
  assert.deepEqual(errs, []);
});

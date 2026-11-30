// packaging-policy.test.mjs — drift guard for the DSH tarball composition
// policy (retro 2026-11-30 F1). The policy is single-sourced in
// scripts/packaging-policy.mjs; these tests fail when repo content and policy
// drift apart (a new ag-wb-* skill missing from HOST_EXCLUDE, a stale policy
// name pointing at a removed skill, or a weakened pack assertion), not when
// the policy is merely edited on purpose.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  HOST_EXCLUDE,
  LICENSE_EXCLUDE,
  PACK_FORBIDDEN_NOTICE_RE
} from "../scripts/packaging-policy.mjs";

const repoSkillsDir = resolve(dirname(fileURLToPath(import.meta.url)), "../../skills");

test("HOST_EXCLUDE mirrors every ag-wb-* skill directory in the repo (both directions)", async () => {
  const entries = await readdir(repoSkillsDir, { withFileTypes: true });
  const repoAgWb = entries
    .filter((e) => e.isDirectory() && /^ag-wb-/.test(e.name))
    .map((e) => e.name)
    .sort();
  const policyAgWb = [...HOST_EXCLUDE].filter((n) => /^ag-wb-/.test(n)).sort();
  assert.deepEqual(
    policyAgWb,
    repoAgWb,
    "HOST_EXCLUDE and the repo's ag-wb-* directories drifted apart — update scripts/packaging-policy.mjs together with skills/"
  );
});

test("HOST_EXCLUDE entries are ag-wb-prefixed and disjoint from LICENSE_EXCLUDE", () => {
  assert.ok(HOST_EXCLUDE.size > 0, "HOST_EXCLUDE must not be emptied silently");
  for (const name of HOST_EXCLUDE) {
    assert.match(name, /^ag-wb-/, `HOST_EXCLUDE entry "${name}" is outside the host-specific namespace`);
    assert.ok(!LICENSE_EXCLUDE.has(name), `"${name}" must not sit in both exclusion sets`);
  }
});

test("pack assertion is prefix-based: any ag-wb-* tarball path fails, regular skills pass", () => {
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 8.2kB skills/ag-wb-2d3d-mix-sketch/SKILL.md"),
    "pack assertion must reject staged ag-wb-* content"
  );
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 0.4kB skills/ag-wb-newyorker-cartoon/references/x.png"),
    "pack assertion must reject ag-wb-* by prefix, not by exact name"
  );
  assert.ok(
    PACK_FORBIDDEN_NOTICE_RE.test("npm notice 0.5kB plugin.json"),
    "pack assertion must keep rejecting the root plugin.json"
  );
  assert.ok(
    !PACK_FORBIDDEN_NOTICE_RE.test("npm notice 3.1kB skills/answer-me-with-html/SKILL.md"),
    "pack assertion must not reject regular packaged skills"
  );
});

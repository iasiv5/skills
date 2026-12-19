// model-invocation-guard.test.mjs — 专用 skill 的 disable-model-invocation: true 守卫
// 背景（retro 2026-12-20）：WorkBuddy 5.13.2 在 2026-12-11 跑一次性迁移
// （.model_invocation_to_override_migration.json），把本地 13 个 skill 的这行从 SKILL.md 删掉、
// 改存它自己的数据库，但 13 个全部没落库。c9b860b 把迁移后的 wb-newyorker-cartoon 推了上去，
// b49dbb7 才修回。这个文件让同类漂移在 CI 里直接红，而不是靠人眼发现。
//
// 两档：
//   REQUIRED — 主人定的硬规矩，缺了就 fail
//   WATCH    — 本来就带这行的 skill，缺了只报告；上游同步若改成别的写法，不该挡住 CI
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const skillsDir = join(repoRoot, "skills");

const REQUIRED = ["wb-2d3d-mix-sketch", "wb-graphic-recording", "wb-newyorker-cartoon", "wb-engineering-slides"];
const WATCH = [
  "brainstorming", "cleanup", "eli5", "grill-with-docs", "handoff",
  "improve-codebase-architecture", "retro", "teach", "wechat-draft"
];

function frontmatter(skill) {
  const p = join(skillsDir, skill, "SKILL.md");
  if (!existsSync(p)) return { missing: true, text: "" };
  const src = readFileSync(p, "utf8");
  const lines = src.split("\n");
  if (lines[0].trim() !== "---") return { missing: false, text: "" };
  const end = lines.findIndex((l, i) => i > 0 && l.trim() === "---");
  return { missing: false, text: end < 0 ? "" : lines.slice(1, end).join("\n") };
}

const hasFlag = (fm) => /^disable-model-invocation:\s*true\s*$/m.test(fm);

test("WorkBuddy-dedicated skills keep `disable-model-invocation: true` (REQUIRED)", () => {
  const broken = [];
  for (const skill of REQUIRED) {
    const fm = frontmatter(skill);
    if (fm.missing) { broken.push(`  ${skill}: SKILL.md 不存在`); continue; }
    if (!fm.text) { broken.push(`  ${skill}: 没有 frontmatter`); continue; }
    if (!hasFlag(fm.text)) broken.push(`  ${skill}: frontmatter 缺 \`disable-model-invocation: true\``);
  }
  assert.equal(broken.length, 0, [
    "专用 skill 丢了 disable-model-invocation，模型会自动调用它们：",
    ...broken,
    "修复：在 SKILL.md frontmatter 末尾加 `disable-model-invocation: true`（和另外三个 wb 同一格式）。",
    "若是 WorkBuddy 迁移又删了：本地 `git checkout HEAD -- skills/<name>/SKILL.md`，别把迁移后的版本推上来。"
  ].join("\n"));
});

test("skills that originally carried the flag still carry it (WATCH, informational)", () => {
  const missing = WATCH.filter((skill) => {
    const fm = frontmatter(skill);
    return !fm.missing && fm.text && !hasFlag(fm.text);
  });
  if (missing.length) {
    console.log(`[watch] 以下 skill 原本带 disable-model-invocation，现在没有（不拦 CI，请确认是否为上游有意改动）：`);
    for (const s of missing) console.log(`  - ${s}`);
  }
  assert.ok(true);
});

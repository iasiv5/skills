#!/usr/bin/env node
// format-collection.mjs — .your-skill-collection.json 的「一行一 skill」对齐格式
// 生成器 + 漂移守护（retro 2026-12-10 #4；2026-12-09 f28e5f8 曾误展开为全展开式）。
// 用法：
//   node scripts/format-collection.mjs           # 原地重排（语义等价校验后落盘）
//   node scripts/format-collection.mjs --check   # 只校验不落盘；漂移时 exit 1（npm test 接线）
// 格式规则（与 2026-12-10 恢复的手写版逐字节一致）：
//   - levels：2 空格缩进，一行一键
//   - skills/local：4 空格缩进，名字前缀对齐，条目对象压一行 `{ "k": v, ... }`
//     `{` 所在列 = 本段最长前缀长度 + 5
//   - 数组值内联单行；skip 每元素一行（4 空格缩进）
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const path = join(repoRoot, ".your-skill-collection.json");
const data = JSON.parse(readFileSync(path, "utf8"));

const j = (v) => JSON.stringify(v);
function inline(v) {
  if (v === null || ["string", "number", "boolean"].includes(typeof v)) return j(v);
  if (Array.isArray(v)) return v.length === 0 ? "[]" : `[${v.map(inline).join(", ")}]`;
  return `{ ${Object.entries(v).map(([k, x]) => `${j(k)}: ${inline(x)}`).join(", ")} }`;
}
function alignedSection(entries) {
  const names = Object.keys(entries);
  if (names.length === 0) return "";
  const prefixes = names.map((n) => `    ${j(n)}:`);
  const col = Math.max(...prefixes.map((p) => p.length)) + 5;
  return names
    .map((n, i) => {
      const pre = `    ${j(n)}:`;
      return pre + " ".repeat(col - pre.length) + inline(entries[n]) + (i < names.length - 1 ? "," : "");
    })
    .join("\n");
}

const out = ["{"];
const lvKeys = Object.keys(data.levels);
out.push('  "levels": {');
out.push(lvKeys.map((k, i) => `    ${j(k)}: ${j(data.levels[k])}` + (i < lvKeys.length - 1 ? "," : "")).join("\n"));
out.push("  },");
out.push('  "skills": {');
out.push(alignedSection(data.skills));
out.push("  },");
out.push('  "local": {');
out.push(alignedSection(data.local));
out.push("  },");
out.push('  "skip": [');
out.push((data.skip ?? []).map((e, i, a) => `    ${j(e)}` + (i < a.length - 1 ? "," : "")).join("\n"));
out.push("  ]");
out.push("}");
const text = out.join("\n") + "\n";

// 语义等价校验：键序与值深度不变才允许落盘/判绿
if (JSON.stringify(JSON.parse(text)) !== JSON.stringify(data)) {
  console.error("fatal: 重排结果与原文语义不等价（键序或值变化），拒绝落盘");
  process.exit(1);
}

if (process.argv.includes("--check")) {
  const current = readFileSync(path, "utf8");
  if (current !== text) {
    console.error("format drift: .your-skill-collection.json 偏离一行一 skill 对齐格式");
    console.error("修复：cd dsh-plugin && node scripts/format-collection.mjs");
    process.exit(1);
  }
  console.log("format check ok: 一行一 skill 对齐格式");
} else {
  writeFileSync(path, text);
  console.log("OK: .your-skill-collection.json 已按一行一 skill 对齐格式重排（语义等价校验通过）");
}

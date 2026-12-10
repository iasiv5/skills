// update-skills.test.mjs — update.sh read_skills 字段对齐回归（retro 2026-12-10 #1）
// 历史 bug：read_skills 用 tab 分隔输出，bash 的 IFS 空白把连续 tab 合并，无 subdir
// 条目的空 payload 被吞、sparse_json 的 "[]" 错位成 payload，4 个整仓条目误报
// 「子目录不存在: []」并自动回滚（2026-12-10 实录）。修复 = 分隔符换 US(\x1f)。
// 本测试从 update.sh 原文 awk 提取 read_skills（含内联 python），对 fixture 断言：
// 字段数恒为 5、无 subdir 条目 payload 保持空字段、subdir/files/sparse 互不串位。
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";

const pluginDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const updateSh = resolve(pluginDir, "..", "update.sh");

const FIXTURE = {
  levels: { "1": "auto", "2": "manual" },
  skills: {
    "whole-repo": { level: 1, repo: "owner/whole" },
    "with-subdir": { level: 1, repo: "owner/nested", subdir: "skills/x" },
    "files-mode": {
      level: 1,
      repo: "owner/big",
      sparse: ["codex-skills/a", "tools"],
      files: [{ src: "codex-skills/a/SKILL.md", dest: "SKILL.md" }]
    },
    "skipped-one": { level: 1, repo: "owner/skip" },
    mine: { level: 1, repo: "owner/local" }
  },
  local: { mine: { level: 1 } },
  skip: ["skipped-one"]
};

// 从 update.sh 提取 read_skills 函数定义（起于 `^read_skills() {`，止于首个独行 `}`）
const EXTRACT = String.raw`awk '/^read_skills\(\) \{/{f=1} f{print} f&&/^\}$/{exit}'`;

function readEntries(filter) {
  const tmp = mkdtempSync(join(tmpdir(), "update-sh-read-skills-"));
  writeFileSync(join(tmp, ".your-skill-collection.json"), JSON.stringify(FIXTURE));
  try {
    const script = [
      "set -eu",
      `eval "$(${EXTRACT} ${JSON.stringify(updateSh)})"`,
      `FILTER=${JSON.stringify(filter)}`,
      `PYTHON_DIR=${JSON.stringify(tmp)}`,
      "read_skills"
    ].join("\n");
    const out = execFileSync("bash", ["-c", script], { encoding: "utf8" });
    return out
      .split("\n")
      .filter((line) => line.length > 0)
      .map((line) => line.split("\x1f"));
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

test("whole-repo entries keep an empty payload as its own US-separated field", () => {
  const rows = readEntries("");
  const whole = rows.find((r) => r[0] === "whole-repo");
  assert.ok(whole, "whole-repo entry missing from read_skills output");
  assert.equal(whole.length, 5, "field count drifted — historical IFS-collapse bug shape");
  assert.equal(whole[2], "subdir");
  assert.equal(whole[3], "", "empty subdir must stay an empty field (was collapsing into '[]' shift)");
  assert.equal(whole[4], "[]");
});

test("subdir, files and sparse payloads stay aligned to their own columns", () => {
  const rows = readEntries("");
  for (const r of rows) assert.equal(r.length, 5, `entry ${r[0]} does not have exactly 5 fields`);
  const sub = rows.find((r) => r[0] === "with-subdir");
  assert.equal(sub[3], "skills/x");
  const files = rows.find((r) => r[0] === "files-mode");
  assert.equal(files[2], "files");
  const payload = JSON.parse(files[3]);
  assert.equal(payload.length, 1);
  assert.equal(payload[0].src, "codex-skills/a/SKILL.md");
  assert.deepEqual(JSON.parse(files[4]), ["codex-skills/a", "tools"]);
});

test("skip and local entries are excluded; filter narrows to a single entry", () => {
  const names = readEntries("").map((r) => r[0]).sort();
  assert.deepEqual(names, ["files-mode", "whole-repo", "with-subdir"]);
  const filtered = readEntries("whole-repo");
  assert.deepEqual(filtered.map((r) => r[0]), ["whole-repo"]);
});

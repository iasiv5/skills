// collection-format.test.mjs — .your-skill-collection.json 一行一 skill 对齐格式
// 漂移守护（retro 2026-12-10 #4；f28e5f8 曾把它误展开成全展开式，一天后才被发现）。
// 守护器 = scripts/format-collection.mjs --check（与生成器同一实现，不会双源漂移）。
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const pluginDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");

test(".your-skill-collection.json stays in the aligned one-line-per-skill format", () => {
  const r = spawnSync(process.execPath, [join(pluginDir, "scripts", "format-collection.mjs"), "--check"], {
    encoding: "utf8"
  });
  assert.equal(
    r.status,
    0,
    `format drift in .your-skill-collection.json:\n${r.stdout}${r.stderr}\n修复：cd dsh-plugin && node scripts/format-collection.mjs`
  );
});

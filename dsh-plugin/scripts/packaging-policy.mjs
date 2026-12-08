// packaging-policy.mjs — DSH tarball composition policy, single source of truth.
// Imported by build.mjs (discovery exclusions + pack assertions) and
// test/packaging-policy.test.mjs (drift guard, retro 2026-11-30 F1).

// License-driven packaging exclusions (owner decisions D4/D5, 2026-11-01):
//   remotion-best-practices — upstream ships no content license
//     (remotion-dev/skills). Its remotion-license subskill (synced at upstream
//     4.0.541) documents the Remotion *software* license (remotion.pro), not a
//     license for the skills content, so the exclusion stands.
// docx / pdf / xlsx were excluded under the same policy until upstream
//   (anthropics/skills) relicensed them to Apache-2.0 (LICENSE.txt replaced,
//   2026-11 sync; owner re-decision 2026-11-08): redistribution is now allowed,
//   so they are packaged again.
// Audit record: ~/.dsh-research/dsh-skills-plan-review/license-audit-2026-11.md
export const LICENSE_EXCLUDE = new Set(["remotion-best-practices"]);

// Host-specific packaging exclusions (owner decision, 2026-11-30; narrowed to
// WorkBuddy-only wb-* in ADR-0005, 2026-12-01): the four wb-* skills depend on
// WorkBuddy's built-in ImageGen tool. They stay in skills/ for WorkBuddy to
// consume directly, but are NOT packaged into the DSH npm tarball.
//
// DSH-redundant upstream skills (owner decision, 2026-12-08; recorded in
// ADR-0006): DSH sessions ship official office-docx / office-xlsx (bundled
// dsh-skill-office), so packaging anthropic docx / xlsx duplicated their
// trigger domain in every DSH catalog at ~500 chars each — and both upstream
// descriptions exceed the 500-char catalog cap and were injected mid-sentence
// truncated. They stay in skills/ for hosts without bundled office skills
// (AG / Claude Code / Codex / Cursor). pdf keeps packaging (no official
// counterpart). Reverse of ADR-0005: here repo-yes, tarball-no.
export const HOST_EXCLUDE_NON_WB = new Set(["docx", "xlsx"]);

export const HOST_EXCLUDE = new Set([
  "wb-2d3d-mix-sketch",
  "wb-engineering-slides",
  "wb-graphic-recording",
  "wb-newyorker-cartoon",
  ...HOST_EXCLUDE_NON_WB,
]);

// Fail-closed pack assertion over `npm pack --dry-run` notice lines (retro
// 2026-11-30 F1): any tarball path matching this pattern fails the build.
// dev trees, test scaffolding, and non-DSH manifests must never enter the DSH
// npm tarball; the skills/wb- alternative is prefix-based on purpose, so a
// future wb-* skill that HOST_EXCLUDE misses is still caught here, and
// skills-local/ catches the raw DSH-only source dir (only its staged copy
// under skills/ may ship).
export const PACK_FORBIDDEN_NOTICE_RE =
  /npm notice\s+(?:\S+\s+)?(node_modules\/|test\/|scripts\/|\.github\/|\.claude-plugin\/|\.codex-plugin\/|\.cursor-plugin\/|\.agents\/|skills\/wb-|skills-local\/|plugin\.json\s*$)/;
